"""Measure accepted prompt overlap by source ID, normalized text and rendered instruction."""
import hashlib,json,unicodedata
from collections import defaultdict, Counter
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from dfm12.io import load,rows,file_hash,write_json
from scripts.prepare_dfm16_generation_round import renderer
from scripts.tokenize_chat_template import render
BASE=Path('data/dfm16/open-work-v1-20261130')
CAP=BASE/'multisynt-capped-v1-20261204'
OUT=BASE/'overlap-provenance/MT-Reasoning-Prompts'
def signature(a):
    return (len(a),int(a[len(a)//3]),int(a[len(a)//2]),int(a[2*len(a)//3]))
def targets():
    families=defaultdict(list);texts=defaultdict(list);targets=defaultdict(dict);r=renderer();total=0
    for p in sorted(CAP.glob('files/*/receipt.json')):
        rec=load(p)
        if not rec['generation_chunks']:continue
        for c in rec['audit_chunks']:
            root=BASE/'prepared-audits/capped-MT-Reasoning-Prompts/results'/c['job_id']
            rr=load(root/'receipt.json')
            assert file_hash(c['input'])==rr['input_sha256']==c['sha256'] and file_hash(root/'results.jsonl')==rr['results_sha256']
            ok={x['audit_id'] for x in rows(root/'results.jsonl') if x.get('review',{}).get('decision')=='accept'}
            for x in rows(c['input']):
                if x['audit_id'] not in ok:continue
                total+=1;key=x['audit_id'];lang=x['language']
                families[x['provenance']['source_id']].append((lang,key))
                norm=' '.join(unicodedata.normalize('NFKC',x['messages'][0]['content']).casefold().split())
                texts[(lang,norm)].append(key)
                for thought in [False,True]:
                    a=np.asarray(r.tokenizer.encode(render(r.template,x['messages'],[],True,thought),add_special_tokens=False).ids,dtype='<u4')
                    targets[signature(a)].setdefault(hashlib.sha256(a.tobytes()).hexdigest(),set()).add(key)
    repeated={k:v for k,v in families.items() if len(v)>1}
    write_json(OUT/'repeated-families.json',repeated)
    write_json(OUT/'repeated-text.json',[v for v in texts.values() if len(v)>1])
    write_json(OUT/'within-selection.json',dict(accepted=total,distinct_ids=len(families),repeat_id_groups=len(repeated),extra_id_occurrences=total-len(families),cross_language_id_groups=sum(len(set(l for l,_ in v))>1 for v in repeated.values()),same_language_normalized_text_extra=total-len(texts)))
    return targets
def init(groups):
    global G,L
    G=groups;L=np.array(sorted({k[0] for k in G}),dtype='int64')
def scan(path):
    p=Path(path);hits=[]
    try:
        t=np.load(p/'tokens.npy',mmap_mode='r')
        roots=[p] if (p/'inst_len.npy').exists() else sorted(p.glob('epoch_*'))
        if not roots:raise ValueError('missing instruction indices')
        for q in roots:
            lens=np.load(q/'inst_len.npy',mmap_mode='r');starts=np.load(q/'inst_start.npy',mmap_mode='r')
            for lo in range(0,len(lens),100000):
                lengths=lens[lo:lo+100000];ix=np.flatnonzero(np.isin(lengths,L));n=lengths[ix].astype('int64');s=starts[lo+ix].astype('int64')
                for i,st,sig in zip(ix,s,zip(n,t[s+n//3],t[s+n//2],t[s+2*n//3])):
                    if sig in G:
                        h=hashlib.sha256(t[st:st+sig[0]].astype('<u4',copy=False).tobytes()).hexdigest()
                        if h in G[sig]:hits.append(dict(index=int(lo+i),indices=str(q),ids=sorted(G[sig][h])))
        return dict(path=path,hits=hits)
    except Exception as e:return dict(path=path,error=str(e))
if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    groups=targets()
    paths=sorted(set(load('data/dfm16/dyna-refresh-v2-20261130/inherited-source-pools.json')['paths']+load(BASE/'prepared-overlap/source-pools.json')['paths']))
    from multiprocessing import get_context
    counts=Counter();matched=set()
    with ProcessPoolExecutor(max_workers=32,mp_context=get_context('fork'),initializer=init,initargs=(groups,)) as pool,(OUT/'pool-findings.jsonl').open('w') as stream:
        for i,result in enumerate(pool.map(scan,paths,chunksize=8),1):
            counts['errors']+=int('error' in result)
            if result.get('hits') or 'error' in result:
                stream.write(json.dumps(result)+'\n');stream.flush()
                for hit in result.get('hits',[]):matched.update(hit['ids'])
            if i%100==0 or i==len(paths):write_json(OUT/'scan-status.json',dict(checked=i,total=len(paths),matched_prompt_ids=len(matched),errors=counts['errors']))
