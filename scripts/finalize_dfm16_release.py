"""Write selected HF packages, ordinary tokenizer inputs and source receipts."""
from collections import Counter,defaultdict
from contextlib import ExitStack
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import fcntl
import os
import subprocess
import sqlite3
from contextlib import closing
import sys
import time

import numpy as np
from dfm12.io import atomic,file_hash,load,rows,write_json
from scripts.package_dfm16_reservoirs import EXPORT,STAGE,finish,public,write_part
from scripts.prepare_dfm16_reviewed_release import BASE,RELEASE
from scripts.check_dfm16_release_overlap import OUT

TRAIN=RELEASE/'training-inputs'
TOKEN=RELEASE/'tokenized'
BASELINE=Path('data/sampled_dfm16').resolve()
MIX=Path('data/sampled_dfm16_release_v1_20261205').resolve()
FO_TERMS='The source card credits Barbara Scalvini and Iben Nyholm Debess (2024). It points to GPT-SW3, developed by AI Sweden, RISE and WASP, and its research-use terms. Separate local research package; public redistribution permission needs confirmation.'
SPROTIN='Attribution: Jonhard Mikkelsen (2021), Sprotin sentences, https://github.com/Sprotin/translations. MIT as declared by the pinned source card.'


def spool(prefix_only=False):
    report=RELEASE/('package-prefix-inputs.json' if prefix_only else 'package-inputs.json')
    if report.exists():return load(report)
    decision_set='accepted-prefix' if prefix_only else 'accepted-only'
    allows=OUT/decision_set/'decisions/remaining-candidates.jsonl'
    allowed={r[0] for r in rows(allows)}
    count=Counter();origins=defaultdict(set);totals=Counter()
    groups = ('prior','main') if prefix_only else ('prior','main','dyna')
    prefix = RELEASE/'package-prefix-inputs.json'
    if not prefix_only and prefix.exists():
        saved = load(prefix)
        prefix_selection = OUT/'accepted-prefix/decisions/remaining-candidates.jsonl'
        assert saved['allowlist_sha256'] == file_hash(prefix_selection)
        for key, _ in rows(prefix_selection):
            allowed.remove(key)
        count.update(saved['rows'])
        totals.update(saved['tokens'])
        origins.update({k:set(v) for k,v in saved['sources'].items()})
        groups = ('dyna',)
    prefix_names = set(count)
    sources={}
    primary_index = RELEASE/'primary-accepts.sqlite'
    if not (RELEASE/'primary-accepts.json').exists():
        subprocess.run([sys.executable, '-m', 'scripts.index_dfm16_primary_reviews'], check=True)
    assert file_hash(primary_index) == load(RELEASE/'primary-accepts.json')['database_sha256']
    with ExitStack() as stack:
        primary = stack.enter_context(closing(sqlite3.connect(primary_index.as_uri()+'?mode=ro', uri=True)))
        for group in groups:
            for rec in load(RELEASE/f'{group}-prepared.json')['reports']:
                assert file_hash(rec['path'])==rec['sha256']
                for r in rows(rec['path']):
                    identity=r['id'];existing=identity.startswith('curriculum:')
                    if not existing and identity not in allowed:continue
                    if not existing:allowed.remove(identity)
                    if group == 'main':
                        vote = primary.execute('select receipt,journal from accepts join receipts using(receipt) where id=?', (identity,)).fetchone()
                        if vote is None:
                            raise ValueError(f'Missing primary acceptance for {identity}')
                        r['audit']['primary_review'] = dict(model='google/gemma-4-26B-A4B-it',
                            decision='accept', receipt_sha256=vote[0], results_sha256=vote[1])
                    prov=r['provenance'];name=r['source'];repo=prov.get('repo_id') or prov.get('repo') or prov.get('generator')
                    if identity.startswith('parallel:'):
                        original=json.loads(next(m['content'] for m in r['messages'] if m['role']=='user'))
                        src=original['source_span'];target=r['messages'][-1]['content']
                        assert src and target.strip() and src in original['context']
                        prov=dict(prov,alignment=dict(source_text=src,target_text=target,source_language=original['source_language'],target_language='en',method='one reviewed translation of the exact source span',source_offsets=prov['source_offsets']))
                        r['provenance']=prov
                    if name in prefix_names:
                        raise ValueError(f'Capped Dyna and prefix unexpectedly share a package name: {name}')
                    origins[name].add(repo)
                    idx=count[name]//2048
                    if count[name]%2048==0:
                        if name in sources:sources[name].close()
                        filename=TRAIN/f'{name}--{idx:05}.jsonl'
                        filename.parent.mkdir(parents=True,exist_ok=True)
                        sources[name]=stack.enter_context(filename.open('w'))
                    sources[name].write(json.dumps(r,ensure_ascii=False)+'\n')
                    count[name]+=1;totals[name]+=r['native_tokens']
    assert not allowed,f'{len(allowed)} admitted IDs missing from release inputs'
    obj=dict(rows=dict(count),tokens=dict(totals),sources={k:sorted(v) for k,v in origins.items()},allowlist_sha256=file_hash(allows))
    write_json(report,obj)
    return obj


def pack_shard(f):
    name,index=f.stem.rsplit('--',1)
    def items():
        for r in rows(f):
            yield public(r['id'],r['language'],r['task'],r['messages'],r['tools'],r['provenance'],r['audit'],r['target_message_index'],r['native_tokens'])
    if (EXPORT/name/'metadata/manifest.json').exists():
        old=load(EXPORT/name/'metadata/manifest.json')['files'][int(index)]
        assert file_hash(EXPORT/name/old['file'])==old['sha256']
        return name,old
    return name,write_part(name,int(index),items())


def pack(prefix_only=False):
    with (RELEASE/'.package-export.lock').open('a') as lockfile:
        fcntl.flock(lockfile, fcntl.LOCK_EX)
        return pack_selected(prefix_only)


def pack_selected(prefix_only):
    info=load(RELEASE/'package-prefix-inputs.json') if prefix_only else spool()
    groups=defaultdict(list)
    shards=[p for p in sorted(TRAIN.glob('*.jsonl')) if p.stem.rsplit('--',1)[0] in info['rows']]
    with ProcessPoolExecutor(32) as pool:
        for name,part in pool.map(pack_shard,shards,chunksize=2):
            groups[name].append(part)
    packages=list(load(RELEASE/'reservoir-packages.json')['packages'])
    for name in sorted(groups):
        note='Complete selected conversations retain their provenance, tools and target message index. Selection includes the recorded automated reviews and source-specific overlap decisions.'
        if 'executable-curriculum' in name:note='Locally generated, executable decision curriculum already included in the original DFM16 mix.'
        if 'sprotin-parallel' in name:note+=' '+SPROTIN
        if 'fo-en-synthetic' in name:note+=' '+FO_TERMS
        if 'itu-fo-da' in name:note+=' Selected Dimmalætting pairs from The ITU Faroese Pairs Dataset (2022), by Leon Derczynski, Annika Solveig Hedegaard Isfeldt and Signhild Djurhuus. Original row IDs are in provenance. [Dataset paper](https://arxiv.org/abs/2206.08727) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).'
        if 'mmg-fo' in name:note+=' Fróðskaparrit excerpts from Setur/MMG-2026 under CC BY 4.0; original TEI attribution is included per row.'
        record=finish(name,groups[name],info['sources'][name],note)
        assert record['rows']==info['rows'][name] and record['tokens']==info['tokens'][name]
        packages.append(record)
    manifest=dict(packages=packages,rows=sum(r['rows'] for r in packages),tokens=sum(r['tokens'] for r in packages),public_upload_pending_terms=[p['hf_repo_id'] for p in packages if 'fo-en-synthetic' in p['name']],uploaded=False)
    if set(groups) != set(info['rows']):
        raise ValueError('Package shards do not cover the selected sources')
    destination = RELEASE/'prefix-packages.json' if prefix_only else EXPORT/'manifest.json'
    write_json(destination,manifest)


def tokenize_inputs():
    meta=load(BASELINE/'metadata.json')['tokenizer_info']
    tokenizer=str(Path(meta['tokenizer_path']).resolve());template=str(BASELINE/'chat_template.jinja')
    command=[sys.executable,'-m','scripts.tokenize_chat_template',str(TRAIN),'-o',str(TOKEN),'--tokenizer-path',tokenizer,'--chat-template',template,'--workers','128']
    subprocess.run(command,check=True,env={**os.environ,'TOKENIZERS_PARALLELISM':'false','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'})
    return tokenizer,template


def source_receipts():
    info=load(RELEASE/'package-inputs.json')
    tokenizer,template=tokenize_inputs()
    prepared=[]
    def save(name,path,n,t,cat):
        target=RELEASE/'source-receipts'/(name+'.json')
        write_json(target,dict(repo_id=name,tokenized_path=str(path),rows=n,tokens=int(t),repeat=1,category=cat,template_sha256=file_hash(template),tokenizer_sha256=tokhash))
        prepared.append(str(target))
    tokhash=file_hash(tokenizer)
    for s in load(BASE/'prepared-overlap/novel-summary.json')['sources']:
        repo=s['repo_id'];save(repo,Path(s['tokenized_path']),s['rows'],s['tokens'],0 if repo=='allenai/atomic' else 1)
    for name,n in info['rows'].items():
        if name=='dfm16-executable-curriculum-r1':continue
        root=RELEASE/'tokenized-by-source'/name;root.mkdir(parents=True,exist_ok=True)
        total=ntok=0
        for f in sorted(TRAIN.glob(name+'--*.jsonl')):
            part=TOKEN/f.name;assert (part/'inst_len.npy').is_file(),part
            dest=root/part.name
            dest.mkdir(exist_ok=True)
            for field in ('tokens','inst_start','inst_len','resp_start','resp_len'):
                sym=dest/(field+'.npy')
                if not sym.exists():sym.symlink_to((part/sym.name).resolve())
            a,b=(np.load(part/(k+'.npy'),mmap_mode='r').astype('int64') for k in ('inst_len','resp_len'))
            assert np.all((b>0)&(a+b<=4096))
            total+=len(a);ntok+=int((a+b).sum())
        assert (n,info['tokens'][name])==(total,ntok),(name,total,ntok,n,info['tokens'][name])
        cat=1 if any(t in name for t in ('synlogic','cipher','calendar','structured','dolci','arc-training')) else 2
        save(name,root,n,ntok,cat)
    write_json(RELEASE/'integration.json',dict(base=str(BASELINE),sources=prepared,target=str(MIX),template=template,tokenizer=tokenizer))
    return prepared


def integrate():
    src=source_receipts()
    cmd=[sys.executable,'-m','scripts.sample_dfm16','--base',str(BASELINE),'--output',str(MIX),'--extend-existing-dfm16']
    copy_receipt = RELEASE/'inherited-token-copy/copy.json'
    if copy_receipt.exists():cmd += ['--prepared-token-copy',str(copy_receipt)]
    for p in src:cmd+=['--additional-source',p]
    if not (MIX/'ready.json').exists():subprocess.run(cmd,check=True)
    ready=load(MIX/'ready.json')
    assert ready['base']==str(BASELINE) and len(ready['additions'])==len(src)
    write_json(RELEASE/'integration-complete.json',dict(ready=str(MIX/'ready.json'),sha256=file_hash(MIX/'ready.json'),epochs=ready['epochs']))


def release_report():
    upload = load(RELEASE/'upload-plan.json')
    mix = load(MIX/'ready.json')
    completion = load(RELEASE/'integration-complete.json')
    assert completion['sha256'] == file_hash(MIX/'ready.json')
    packages = load(EXPORT/'manifest.json')
    staged = upload['packages'] + upload['pending_terms']
    assert {r['repo_id'] for r in staged} == {r['hf_repo_id'] for r in packages['packages']}
    assert sum(r['rows'] for r in staged) == packages['rows']
    assert sum(r['tokens'] for r in staged) == packages['tokens']
    baseline = {e['epoch']: e for e in load(BASELINE/'ready.json')['epochs']}
    audit_root = BASE/'dyna-raw/capped-audit-v1'
    audit = load(audit_root/'released.json')
    audit_size = load(audit_root/'preparation.json')['rows']
    assert sum(audit['audit_counts'].values()) == audit_size
    selected = {v[0] for v in rows(OUT/'accepted-only/decisions/remaining-candidates.jsonl')}
    sources = defaultdict(Counter)
    for chunk in load(audit_root/'inputs/manifest.json')['chunks']:
        directory = audit_root/'results'/chunk['job_id']
        receipt = load(directory/'receipt.json')
        assert receipt['results_sha256'] == file_hash(directory/'results.jsonl')
        votes = {r['audit_id']: r for r in rows(directory/'results.jsonl')}
        for row in rows(audit_root/'inputs'/chunk['input']):
            provenance = row['provenance']
            key = (provenance['repo_id'], str(provenance.get('component') or ''))
            vote = votes.pop(row['audit_id'])
            decision = (vote.get('review') or {}).get('decision') if vote['status']=='reviewed' else None
            sources[key][decision or 'unresolved'] += 1
            if row['id'] in selected:
                assert decision == 'accept'
                sources[key]['integrated'] += 1
        assert not votes
    audit_totals = Counter()
    for counts in sources.values():
        audit_totals.update({k:v for k,v in counts.items() if k != 'integrated'})
    assert dict(audit_totals) == audit['audit_counts']
    write_json(RELEASE/'dyna-audit-by-source.json',
               [dict(repo_id=repo, component=component, counts=counts) for (repo,component),counts in sorted(sources.items())])
    with atomic(RELEASE/'release-report.md') as out:
        out.write('# DFM16 local release\n\n')
        out.write(f"{len(staged):,} local HF packages contain {packages['rows']:,} assistant targets and {int(packages['tokens']):,} native tokens. ")
        out.write(f"{len(upload['packages']):,} packages are listed for upload and {len(upload['pending_terms']):,} await clarification of source terms.\n\n")
        out.write('| Epoch | Inherited tokens | Added tokens | Total tokens | Total targets |\n|---:|---:|---:|---:|---:|\n')
        for epoch in mix['epochs']:
            old = baseline[epoch['epoch']]
            assert old['tokens'] == epoch['inherited_tokens']
            assert epoch['tokens'] == old['tokens'] + epoch['added_tokens']
            out.write(f"| {epoch['epoch']} | {old['tokens']:,} | {epoch['added_tokens']:,} | {epoch['tokens']:,} | {epoch['rows']:,} |\n")
        out.write('\nThe capped Dyna and Faroese audit reviewed ' + f'{audit_size:,} candidates. ')
        out.write(', '.join(f'{v:,} {k}' for k,v in sorted(audit['audit_counts'].items()))+'.\n\n')
        out.write('[Local upload plan](upload-plan.json) · [Overlap decisions](overlap/accepted-only/decisions/summary.json) · [Dyna and Faroese verdicts by source](dyna-audit-by-source.json) · [Integrated sample receipt](integration-complete.json) · [Inherited sources](inherited-additions.json)\n')


if __name__=='__main__':
    with (RELEASE/'.release-writer.lock').open('a') as lockfile:
        fcntl.flock(lockfile, fcntl.LOCK_EX)
        if sys.argv[1:] == ['--prepare-prefix']:
            if not (RELEASE/'package-inputs.json').exists():
                spool(prefix_only=True)
                tokenize_inputs()
        elif not sys.argv[1:]:
            pack()
            subprocess.run([sys.executable, '-m', 'scripts.verify_dfm16_packages'], check=True)
            integrate()
            release_report()
        else:
            raise SystemExit('Expected --prepare-prefix or no arguments')
