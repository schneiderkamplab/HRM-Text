"""Fingerprint release candidates and compare with eligible DFM reservoirs."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import chain
import hashlib
import json
from multiprocessing import get_context
from pathlib import Path

import numpy as np
from dfm12.io import atomic, file_hash, load, rows, write_json
from scripts import investigate_dfm16_prompt_overlap as inherited
from scripts import reconcile_dfm16_sampler_hits as eligibility
from scripts import prepare_dfm16_reviewed_release as release
from scripts.check_dfm16_atlas_multisynt_overlap import norm
from scripts.decontaminate_mimir_grounded_500k_exact import instruction_units
from scripts.tokenize_chat_template import render

OUT=release.RELEASE/'overlap'
BENCH=Path('data/dfm14/release-v1/benchmark-hashes.json')
REF=Path('data/faroese-rl/corpus-v2/development-references.jsonl')
DYNA=release.BASE/'dyna-raw/capped-audit-v1'


def init():
    global rend, benchmark,fo_hold
    rend=inherited.renderer()
    benchmark=set(load(BENCH)['hashes'])
    fo_hold={norm(r['reference']) for r in rows(REF)}
    from scripts.prepare_dfm16_faroese_parallel import ROOT,SOURCES,read
    fo_hold.update(norm(r[k]) for r in read(ROOT/'Sprotin_parallel/raw'/SOURCES['Sprotin_parallel']/'test.csv') for k in ('Faroese','English'))


def fingerprint(job):
    source,pin=job
    path=OUT/'fingerprints'/(pin+'.jsonl')
    if path.exists():return str(path)
    assert file_hash(source)==pin
    with atomic(path) as output:
        for r in rows(source):
            key=r['id'];prov=r['provenance'];lang=r['language'];msgs=r['messages'];tools=r.get('tools') or []
            idx=r.get('target_message_index',len(msgs)-1)
            assert msgs[idx]['role']=='assistant'
            sig=set()
            for think in (False,True):
                text=render(rend.template,msgs[:idx],tools,True,think)
                arr=np.array(rend.tokenizer.encode(text,add_special_tokens=False).ids,dtype='<u4')
                sig.add((*inherited.signature(arr),hashlib.sha256(arr.tobytes()).hexdigest()))
            source_text=None
            users=[m['content'] for m in msgs if m['role']=='user' and isinstance(m.get('content'),str)]
            check=list(users)
            if key.startswith('parallel:'):
                payload=json.loads(users[-1]);source_text=payload['source_span']
                assert isinstance(source_text,str) and source_text and payload['source_language']==lang
                if source_text not in payload['context']: raise ValueError(f'Source/context mismatch for {key}')
                offsets=prov['source_offsets']
                if len(source_text)!=offsets[1]-offsets[0]:raise ValueError(f'Source offsets mismatch for {key}')
                check.append(source_text)
            elif key.startswith('faroese:'):
                source_text=users[-1].split('\n\n',1)[-1];check.append(source_text)
            elif 'document_text_sha256' in prov:
                check.append(r.get('audit_context',{}).get('original',''))
            isbench=any(hashlib.sha256(u.encode()).hexdigest() in benchmark for text in check for u in instruction_units(text))
            if lang=='fo' or key.startswith('faroese:'):
                isbench |= any(norm(t) in fo_hold for t in check+[msgs[idx].get('content') or ''])
            # Translation pairs from different source wrappers retain one representative per source side.
            if source_text:
                text='dfm16-aligned-source\x00'+lang+'\x00'+norm(source_text)
                sig.add((0,0,0,0,hashlib.sha256(text.encode()).hexdigest()))
            family=prov.get('document_text_sha256')
            if family:sig.add((0,0,0,0,hashlib.sha256(('dfm16-dyna-document\x00'+family).encode()).hexdigest()))
            repo=prov.get('repo_id') or prov.get('repo') or prov.get('generator')
            if not repo:raise ValueError(f'Missing source for {key}')
            output.write(json.dumps([key,repo,lang,family,'',bool(isbench),sorted(sig)])+'\n')
    return str(path)


def jobs_for(group):
    if group=='dyna':
        return [(str(DYNA/'inputs'/c['input']),c['sha256']) for c in load(DYNA/'inputs/manifest.json')['chunks']]
    report=load(release.RELEASE/f'{group}-prepared.json')
    return [(r['path'],r['sha256']) for r in report['reports'] if not Path(r['path']).name.startswith('curriculum-')]


def fingerprint_group(group):
    jobs=jobs_for(group)
    with ProcessPoolExecutor(32,initializer=init) as pool:list(pool.map(fingerprint,jobs,chunksize=4))
    write_json(OUT/(group+'-inputs.json'),jobs)


def pools():
    old=load('data/dfm16/dyna-refresh-v2-20261130/inherited-source-pools.json')['paths']
    prepared=load(release.BASE/'prepared-overlap/novel-summary.json')['sources']
    additional={p['path'] for s in prepared for p in s['parts']}
    # The previously assembled DFM16 epochs also contain the first fifteen additions.
    additional.add(str(Path('data/sampled_dfm16').resolve()))
    return sorted(set(old)|additional),additional


def folded(length, first, middle, last):
    return (((length*1000003+first)*1000033+middle)*1000037+last) & ((1<<27)-1)


def scan_pool(path):
    # A vectorized bit filter narrows the expensive SHA-256 checks. Every hit
    # still requires equality of the exact four-field signature and token bytes.
    pool = Path(path)
    hits = []
    try:
        backing = np.load(pool/'tokens.npy',mmap_mode='r')
        indices = [pool] if (pool/'inst_len.npy').is_file() else sorted(pool.glob('epoch_*'))
        if not indices:raise ValueError('Missing source indices')
        for q in indices:
            lens = np.load(q/'inst_len.npy',mmap_mode='r')
            starts = np.load(q/'inst_start.npy',mmap_mode='r')
            for offset in range(0,len(lens),100000):
                n=lens[offset:offset+100000].astype('int64')
                selected=np.flatnonzero((n>0)&(n<=max_length))
                s=starts[offset:offset+100000][selected].astype('int64');k=n[selected]
                a=backing[s+k//3].astype('int64');b=backing[s+k//2].astype('int64');c=backing[s+2*k//3].astype('int64')
                for i in np.flatnonzero(buckets[folded(k,a,b,c)]):
                    sig=int(k[i]),int(a[i]),int(b[i]),int(c[i])
                    if sig not in inherited.G:continue
                    h=hashlib.sha256(backing[s[i]:s[i]+k[i]].astype('<u4',copy=False).tobytes()).hexdigest()
                    ids=inherited.G[sig].get(h)
                    if ids:hits.append(dict(index=offset+int(selected[i]),indices=str(q),ids=sorted(ids)))
        return dict(path=path,hits=hits)
    except Exception as exc:return dict(path=path,error=repr(exc))


def scan_all(jobs=None, paths=None):
    if jobs is None:
        jobs=list(chain.from_iterable(load(OUT/(g+'-inputs.json')) for g in ('prior','main','dyna')))
    # Empty chunks can have the same digest and contribute zero rows.
    jobs=list(dict((pin,(src,pin)) for src,pin in jobs).values())
    write_json(OUT/'inputs.json',jobs)
    groups=defaultdict(dict);n=0
    with atomic(OUT/'benchmark-hits.jsonl') as stream:
        for _,pin in jobs:
            for k,repo,lang,fam,conv,bench,sigs in rows(OUT/'fingerprints'/(pin+'.jsonl')):
                n+=1
                if bench:stream.write(json.dumps([k,'normalized_exact','benchmark_or_heldout'])+'\n')
                for *signature,h in sigs:
                    if signature[0]:groups[tuple(signature)].setdefault(h,set()).add(k)
    if paths is None:
        paths,_=pools()
    global buckets,max_length
    inherited.init(groups)
    max_length=max(k[0] for k in groups)
    buckets=np.zeros(1<<27,dtype=bool)
    for key in groups:buckets[folded(*key)]=True
    with ProcessPoolExecutor(96,mp_context=get_context('fork')) as pool,atomic(OUT/'pool-findings.jsonl') as stream:
        errors=0
        for i,r in enumerate(pool.map(scan_pool,paths,chunksize=2),1):
            if r.get('hits') or r.get('error'):stream.write(json.dumps(r)+'\n')
            errors+=int('error' in r)
            if i%100==0 or i==len(paths):write_json(OUT/'status.json',dict(phase='pool_scan',rows=n,checked=i,total=len(paths),errors=errors))
    if errors:raise RuntimeError('Pool scan errors; inspect findings')
    write_json(OUT/'status.json',dict(phase='complete',rows=n,checked=len(paths),errors=0))


def prepare_classification():
    assert load(OUT/'status.json')['phase'] == 'complete'
    dest = OUT/'accepted-only/decisions'
    dest.mkdir(parents=True, exist_ok=True)
    eligibility.OUT = OUT
    eligibility.DEST = dest
    eligible, uncertain, counts = eligibility.classify_pool_hits(pools()[1])
    write_json(OUT/'inherited-classification.json', dict(
        findings_sha256=file_hash(OUT/'pool-findings.jsonl'),
        eligible=sorted(eligible), uncertain=sorted(uncertain), counts=counts))


def decide(prefix_only=False):
    # Resolve duplicate ownership only among candidates with accepted final verdicts.
    dyna=set() if prefix_only else {r['id'] for rep in load(release.RELEASE/'dyna-prepared.json')['reports'] for r in rows(rep['path'])}
    previous=load(OUT/'inputs.json')
    dyna_inputs={pin for _,pin in load(OUT/'dyna-inputs.json')}
    dest=OUT/('accepted-prefix' if prefix_only else 'accepted-only');dest.mkdir(exist_ok=True)
    (dest/'fingerprints').mkdir(exist_ok=True)
    side_holds=set(rows(OUT/'parallel-sides.jsonl'))
    total=0;selected=[]
    for src,pin in previous:
        if prefix_only and pin in dyna_inputs:continue
        inp=OUT/'fingerprints'/(pin+'.jsonl')
        path=dest/'fingerprints'/(pin+'.jsonl')
        with atomic(path) as stream:
            for r in rows(inp):
                if r[0] in side_holds or (pin in dyna_inputs and r[0] not in dyna):continue
                total+=1
                stream.write(json.dumps(r)+'\n')
        selected.append((src,pin))
    for name in ('pool-findings.jsonl','benchmark-hits.jsonl'):
        if not (dest/name).exists():(dest/name).symlink_to((OUT/name).resolve())
    write_json(dest/'inputs.json',selected);write_json(dest/'status.json',dict(phase='complete',rows=total))
    eligibility.OUT=dest;eligibility.DEST=dest/'decisions';eligibility.DEST.mkdir(exist_ok=True)
    cache = OUT/'inherited-classification.json'
    classified = None
    if cache.exists():
        saved = load(cache)
        assert saved['findings_sha256'] == file_hash(OUT/'pool-findings.jsonl')
        classified = set(saved['eligible']), set(saved['uncertain']), saved['counts']
    eligibility.reconcile(confirmed_pools=pools()[1], classified=classified)


if __name__=='__main__':
    import sys
    OUT.mkdir(parents=True,exist_ok=True)
    action=sys.argv[1]
    if action=='scan':scan_all()
    elif action=='prefix':decide(prefix_only=True)
    elif action=='classify':prepare_classification()
    elif action=='decide':decide()
    else:fingerprint_group(action)
