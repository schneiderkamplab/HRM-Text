"""Build the post-release LumiOpen addendum using frozen DFM16 overlap and audit tooling."""
import hashlib
import json
import os
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from dfm12.io import atomic, digest, file_hash, load, lock, rows, write_json
from scripts import check_dfm16_release_overlap as overlap
from scripts import reconcile_dfm16_sampler_hits as eligibility
from scripts.prepare_dfm16_generation_round import renderer, Writer
from scripts.tokenize_chat_template import examples_from_messages, render, tokenize_example

REVIEW=Path('data/dfm16/lumiopen-review-20261207').resolve()
ROOT=Path('data/dfm16/lumiopen-addendum-20261207').resolve()
BASE=Path('data/sampled_dfm16_release_v1_20261205').resolve()
SCAN=ROOT/'overlap'
MODEL='Qwen/Qwen3.6-35B-A3B'


def split_poro():
    from huggingface_hub import hf_hub_download
    p=load(REVIEW/'downloaded.json')[0]
    assert p['file']=='train.jsonl' and file_hash(p['path'])==p['sha256']
    test=hf_hub_download(p['repo'],'test.jsonl',revision=p['revision'],repo_type='dataset')
    held={digest(unit) for row in rows(test) for m in row['messages'] if m['role']=='user' for unit in overlap.instruction_units(m['content'])}
    write_json(ROOT/'poro-heldout.json',dict(sha256=file_hash(test),units=sorted(held)))
    w=Writer(ROOT/'poro-train','SFT')
    selected=Counter()
    for i,r in enumerate(rows(p['path'])):
        if r['lang']=='fin':continue
        prov=dict(repo_id=p['repo'],revision=p['revision'],file=p['file'],source_sha256=p['sha256'],row=i,component=r['source'])
        lang={'eng':'en','xling':'en-fi'}[r['lang']]
        w.add(dict(messages=r['messages'],language=lang,provenance=prov))
        selected[r['source']]+=1
    w.finish();write_json(ROOT/'poro-train-counts.json',dict(selected))
    return w.chunks


def initialize():
    global rend,bench,held
    rend=renderer();bench=set(load(overlap.BENCH)['hashes']);held=set(load(ROOT/'poro-heldout.json')['units'])


def native_signatures(messages,target,tools=()):
    sig=set()
    for thinking in (False,True):
        prompt=render(rend.template,messages[:target],list(tools),True,thinking)
        arr=np.array(rend.tokenizer.encode(prompt,add_special_tokens=False).ids,dtype='<u4')
        sig.add((*overlap.inherited.signature(arr),hashlib.sha256(arr.tobytes()).hexdigest()))
    return sig


def stage(job):
    source,pin,is_math=job
    out=ROOT/'candidates'/(pin+'.jsonl')
    report=out.with_suffix('.receipt.json')
    if report.exists():
        r=load(report);assert r['input']==pin and file_hash(out)==r['sha256']
        return r
    assert file_hash(source)==pin
    counts=Counter()
    with atomic(out) as f, atomic(SCAN/'fingerprints'/(pin+'.jsonl')) as fp:
        for row in rows(source):
            msgs=row['messages'];prov=row['provenance'];lang=row['language']
            if is_math:targets=[row['target_message_index']]
            else:targets=[i for i,m in enumerate(msgs) if m['role']=='assistant']
            for target in targets:
                if is_math:
                    r=row.copy()
                else:
                    conv=msgs[:target+1]
                    examples=list(examples_from_messages(conv,[],target))
                    if len(examples)!=1:counts['invalid_target']+=1;continue
                    pair=tokenize_example(rend.tokenizer,rend.template,examples[0],False,max_seq_len=None)
                    if not pair or not pair[1] or sum(map(len,pair))>4096:
                        counts['length_or_empty']+=1;continue
                    key=digest([prov,target])
                    r=dict(id=key,audit_id=key,language=lang,messages=conv,provenance=prov,target_message_index=target,enable_thinking=False,native_tokens=sum(map(len,pair)),audit_context=dict(component=prov['component']))
                sig=native_signatures(msgs,target)
                users=[m['content'] for m in msgs[:target] if m['role']=='user']
                if is_math:
                    users.extend(m['content'] for m in r['audit_context']['english_reference'] if m['role']=='user')
                units={u for text in users for u in overlap.instruction_units(text)}
                hit=any(hashlib.sha256(u.encode()).hexdigest() in bench or digest(u) in held for u in units)
                r['task']=('Verify Finnish problem, reasoning, equations and final answer against the English original, including mathematical correctness.' if is_math else 'Review instruction following, correctness, fluency and the complete target. For bilingual tasks verify translation fidelity.')
                f.write(json.dumps(r,ensure_ascii=False)+'\n')
                fp.write(json.dumps([r['id'],prov['repo_id'],lang,None,'',hit,sorted(sig)])+'\n')
                counts['candidate']+=1
    r=dict(input=pin,path=str(out),sha256=file_hash(out),counts=dict(counts));write_json(report,r)
    return r


def prepare():
    ROOT.mkdir(exist_ok=True)
    split_manifest=ROOT/'poro-train/manifest.json'
    if not (ROOT/'poro-train-counts.json').exists():split_poro()
    poro=load(split_manifest)['chunks']
    jobs=[(str(ROOT/'poro-train'/c['input']),c['sha256'],False) for c in poro]
    jobs.extend((c['path'],c['output_sha256'],True) for c in load(REVIEW/'math-candidate-manifest.json')['reports'])
    with ProcessPoolExecutor(48,initializer=initialize) as pool:
        reports=list(pool.map(stage,jobs,chunksize=1))
    write_json(ROOT/'candidates.json',reports)
    screen(ROOT, SCAN, BASE, reports)


def screen(ROOT, SCAN, BASE, reports):
    paths,confirmed=overlap.pools()
    additions=load('data/dfm16/release-v1-20261205/integration.json')['sources']
    for receipt in additions:
        directory=Path(load(receipt)['tokenized_path'])
        confirmed.update(str(p.parent) for p in directory.rglob('inst_len.npy'))
    confirmed.add(str(BASE))
    overlap.OUT=SCAN
    selected=[(r['path'],r['input']) for r in reports]
    if not (SCAN/'status.json').exists() or load(SCAN/'status.json')['phase']!='complete':
        overlap.scan_all(selected,sorted(set(paths)|confirmed))
    eligibility.OUT=SCAN;eligibility.DEST=SCAN/'decisions';eligibility.DEST.mkdir(exist_ok=True)
    eligibility.reconcile(confirmed_pools=confirmed)
    allow={key for key,_ in rows(eligibility.DEST/'remaining-candidates.jsonl')}
    writer=Writer(ROOT/'inputs','instruction')
    for rec in reports:
        for row in rows(rec['path']):
            if row['id'] in allow:
                writer.add(row);allow.remove(row['id'])
    assert not allow
    n=writer.finish('ready_for_gpu_audit')
    from scripts.prepare_dfm16_dyna import publish_audit_manifest
    publish_audit_manifest(writer.path,writer.chunks)
    write_json(ROOT/'screened.json',dict(audit_rows=n,manifest_sha256=file_hash(ROOT/'inputs/manifest.json')))


def run(ROOT,prepare,integrate):
    os.environ['DFM16_AUDIT_GPUS'] = '0,1,2,3,4,5,6,7'
    os.environ['DFM_REPLICA_COUNT'] = '8'
    from scripts.dfm16_audit_gpu_ownership import occupied,free_devices
    from scripts.run_dfm16_independent_audits import serve_audit,REPLICAS
    ROOT.mkdir(exist_ok=True)
    def status(phase,**details):write_json(ROOT/'status.json',dict(phase=phase,pid=os.getpid(),judge_gpus=list(range(8)),replicas=REPLICAS,**details))
    with lock(ROOT/'.lock'):
        if not (ROOT/'screened.json').exists():
            status('cpu_preparation_and_overlap');prepare()
        if not (ROOT/'audited.json').exists():
            from audit_pipeline.__main__ import verify
            verify('audit',ROOT/'inputs',ROOT/'results',MODEL)
            status('waiting_for_judge_gpus')
            while occupied() or not free_devices(REPLICAS)[0]:time.sleep(10)
            serve_audit(ROOT,MODEL,status)
            result=load(ROOT/'results/pipeline/state.json')
            assert result['phase']=='complete' and sum(result['counts'].values())==load(ROOT/'screened.json')['audit_rows']
            write_json(ROOT/'audited.json',result)
        status('integrating')
        integrate()
        status('complete')

def main():
    from scripts.finalize_dfm16_lumiopen import integrate
    run(ROOT,prepare,integrate)


if __name__=='__main__':main()
