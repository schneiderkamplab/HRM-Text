"""Prepare, audit and integrate Finnish Silo with one native representation per ID."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import hashlib
import json
import os
import shutil
import sqlite3

from huggingface_hub import snapshot_download
from dfm12.io import atomic, digest, file_hash, load, rows, write_json
from scripts import dfm16_lumiopen_addendum as pipeline
from scripts.finalize_dfm16_lumiopen import integrate
from scripts.tokenize_chat_template import examples_from_messages, tokenize_example

ROOT = Path('data/dfm16/silo-finnish-20261208').resolve()
BASE = Path('data/sampled_dfm16_dolci_icelandic_v1_20261208').resolve()
SAMPLE = BASE.parent/'sampled_dfm16_silo_finnish_v1_20261208'
PARENT = 'LumiOpen/Silo-SFT-v1'
FIN = PARENT+'-Finnish'
PINS = {PARENT:'0ae61151b1156102efe6809fdd304f20c56b710b', FIN:'b2457e3b71ebee59fcc7413777b25142d0c71692'}
TASK = ('Assess whether the Finnish request and answer faithfully preserve the parent task, facts, '
        'constraints, code and identifiers. Check fluent Finnish and independently verify correctness. '
        'For a thinking target, check the English reasoning solves the actual Finnish request and supports '
        'the final answer. For a direct target, require a self-contained answer with any requested explanation.')


def parts(messages):
    if [m.get('role') for m in messages] != ['user','assistant']:
        return None
    prompt, content = (m.get('content') for m in messages)
    if not isinstance(prompt,str) or not prompt.strip() or not isinstance(content,str):
        return None
    if not content.startswith('<think>') or content.count('<think>')!=1 or content.count('</think>')!=1:
        return None
    trace,answer=content[len('<think>'):].split('</think>')
    if trace.strip() and answer.strip():
        return prompt,trace.strip(),answer.strip()


def select(rend,prompt,trace,answer):
    for thinking in (True,False):
        msg={'role':'assistant','content':answer}
        if thinking:
            msg['reasoning_content']=trace
        history=[dict(role='user',content=prompt),msg]
        ex,=examples_from_messages(history,[],1)
        pair=tokenize_example(rend.tokenizer,rend.template,ex,thinking,max_seq_len=None)
        if not pair or not pair[1]:
            return None
        n=sum(map(len,pair))
        if n<=4096:
            return history,thinking,n
    return None


def index_shard(job):
    repo,path=job
    pin=file_hash(path)
    assert pin==path.resolve().name, path
    db=ROOT/'indices'/(pin+'.sqlite')
    db.parent.mkdir(exist_ok=True)
    if not db.exists():
        tmp=db.with_suffix('.partial')
        tmp.unlink(missing_ok=True)
        with sqlite3.connect(tmp) as c, path.open('rb') as f:
            c.execute('create table loc (id text primary key, off integer, size integer) without rowid')
            off=0
            key='id' if repo==FIN else 'prompt_id'
            for line in f:
                identity=json.loads(line)[key]
                c.execute('insert into loc values(?,?,?) on conflict(id) do update set off=-1',(identity,off,len(line)))
                off+=len(line)
            c.commit()
        tmp.replace(db)
    return dict(repo=repo,path=str(path),pin=pin,index=str(db))


def build_index(inventory):
    dest=ROOT/'lookup.sqlite'
    if dest.exists():return
    tmp=dest.with_suffix('.partial')
    tmp.unlink(missing_ok=True)
    with sqlite3.connect(tmp) as c:
        for i,r in enumerate(inventory):
            table='fi' if r['repo']==FIN else 'parent'
            c.execute(f'create table if not exists {table} (id text primary key, shard integer, off integer, size integer) without rowid')
            c.execute('attach ? as part',(r['index'],))
            c.execute(f'insert into {table} select id,?,off,size from part.loc where true on conflict(id) do update set off=-1',(i,))
            c.commit()
            c.execute('detach part')
    tmp.replace(dest)


def initialize(inventory):
    global db,parents,bench
    pipeline.rend=pipeline.renderer()
    db=sqlite3.connect((ROOT/'lookup.sqlite').as_uri()+'?mode=ro&immutable=1',uri=True)
    parents={i:(r,os.open(r['path'],os.O_RDONLY)) for i,r in enumerate(inventory) if r['repo']==PARENT}
    bench=set(load(pipeline.overlap.BENCH)['hashes'])


def stage(r):
    pin=r['pin']
    out=ROOT/'candidates'/(pin+'.jsonl')
    fp=ROOT/'overlap/fingerprints'/(pin+'.jsonl')
    receipt=out.with_suffix('.receipt.json')
    if receipt.exists():
        rec=load(receipt)
        assert rec['sha256']==file_hash(out) and rec['fingerprints_sha256']==file_hash(fp)
        return rec
    counts=Counter()
    with atomic(out) as dest,atomic(fp) as hashes:
        for i,row in enumerate(rows(r['path'])):
            counts['input']+=1
            id_=row['id']
            loc=db.execute('select p.shard,p.off,p.size from parent p join fi f using(id) where p.id=? and p.off>=0 and f.off>=0',(id_,)).fetchone()
            if loc is None:
                counts['ambiguous_or_missing_id']+=1
                continue
            shard,off,size=loc
            parent,fd=parents[shard]
            orig=json.loads(os.pread(fd,size,off))
            assert orig['prompt_id']==id_
            fi,en=parts(row['messages']),parts(orig['messages'])
            if fi is None or en is None or fi[1]!=en[1] or row.get('source')!=orig.get('source'):
                counts['malformed_or_mismatched_pair']+=1
                continue
            chosen=select(pipeline.rend,*fi)
            if chosen is None:
                counts['unrenderable_or_outside_context']+=1
                continue
            history,thinking,n=chosen
            counts['thinking' if thinking else 'direct']+=1
            hit=any(hashlib.sha256(u.encode()).hexdigest() in bench for prompt in (fi[0],en[0]) for u in pipeline.overlap.instruction_units(prompt))
            key=digest([FIN,PINS[FIN],id_])
            prov=dict(repo_id=FIN,revision=PINS[FIN],source_id=id_,source_sha256=pin,file=Path(r['path']).name,row=i,
                      component='silo-finnish',source_family=orig['source'],domain=orig.get('domain'),
                      original=dict(repo_id=PARENT,revision=PINS[PARENT],source_sha256=parent['pin'],id=id_,
                                    file=Path(parent['path']).name,byte_offset=off))
            record=dict(id=key,audit_id=key,language='fi',messages=history,task=TASK,target_message_index=1,
                        enable_thinking=thinking,native_tokens=n,provenance=prov,
                        audit_context=dict(original_language=orig.get('language'),original_prompt=en[0],original_final_answer=en[2]))
            dest.write(json.dumps(record,ensure_ascii=False)+'\n')
            hashes.write(json.dumps([key,FIN,'fi',id_,'',hit,sorted(pipeline.native_signatures(history,1))])+'\n')
    rec=dict(input=pin,path=str(out),sha256=file_hash(out),fingerprints_sha256=file_hash(fp),counts=counts)
    write_json(receipt,rec)
    return rec


def prepare():
    jobs=[]
    for repo,rev in PINS.items():
        folder=Path(snapshot_download(repo,revision=rev,repo_type='dataset',allow_patterns=['data/train-*.jsonl','README.md']))
        shutil.copyfile(folder/'README.md',ROOT/(repo.split('/')[-1]+'.md'))
        paths=sorted(folder.glob('data/train-*.jsonl'))
        assert len(paths)==(28 if repo==FIN else 32)
        jobs.extend((repo,p) for p in paths)
    with ProcessPoolExecutor(32) as pool:
        inventory=list(pool.map(index_shard,jobs))
    write_json(ROOT/'inventory.json',inventory)
    build_index(inventory)
    with ProcessPoolExecutor(28,initializer=initialize,initargs=(inventory,)) as pool:
        reports=list(pool.map(stage,[r for r in inventory if r['repo']==FIN]))
    c=Counter()
    for r in reports:c.update(r['counts'])
    assert c['input']==4754134
    write_json(ROOT/'length-profile.json',dict(c))
    write_json(ROOT/'candidates.json',reports)
    pipeline.screen(ROOT,ROOT/'overlap',BASE,reports)


def finalize():
    integrate(ROOT,BASE,SAMPLE,ROOT,'dfm16-lumiopen-silo-finnish-{mode}-r1','Silo-SFT-v1-Finnish.md')


if __name__=='__main__':
    pipeline.run(ROOT,prepare,finalize)
