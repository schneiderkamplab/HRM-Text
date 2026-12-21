"""Cross-check the source/target sides of new translation spans against earlier text."""
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import re
import unicodedata
import pyarrow.parquet as pq
from dfm12.io import atomic,load,rows,write_json
from scripts.prepare_dfm16_reviewed_release import RELEASE


def key(t):
    return hashlib.sha256(' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',t).casefold())).encode()).digest()


def sides(messages):
    for m in messages:
        v=m.get('content')
        if not isinstance(v,str) or not v.strip():continue
        if m['role']=='user':
            yield v
            if '\n' in v:yield v.split('\n',1)[1]
            if '\n\n' in v:yield v.split('\n\n',1)[1]
        elif m['role']=='assistant':yield v


def read_hist(path):
    hits=set();count=0
    for r in rows(path):
        m=r.get('messages')
        if r.get('messages_json'):m=json.loads(r['messages_json'])
        texts=list(sides(m or []))
        if r.get('reference'):texts.append(r['reference'])
        for t in texts:
            k=key(t)
            if k in selected:hits.add(k)
        count+=1
    return str(path),count,hits


def main():
    global selected
    selected={}
    for group in ('main','prior'):
        for r in load(RELEASE/f'{group}-prepared.json')['reports']:
            for row in rows(r['path']):
                i=row['id']
                if i.startswith('parallel:'):
                    u=next(m['content'] for m in row['messages'] if m['role']=='user')
                    src=json.loads(u)['source_span']
                elif i.startswith('faroese:'):
                    src=row['messages'][0]['content'].split('\n\n',1)[-1]
                else:continue
                for text in (src,row['messages'][-1]['content']):
                    selected.setdefault(key(text),[]).append(i)
    paths=list(Path('data/dfm15/dyna-instruct').glob('*/input/*.jsonl'))
    paths+=list(Path('data/dfm16/open-work-v1-20261130/faroese-source-review-v1').glob('inherited-opus-*.gz'))
    for lang in ('fo','is','mt','en'):
        paths+=list(Path('exports_dfm14').glob(f'dfm14-{lang}-translation*/data/*.parquet'))
    paths+=list(Path('data/faroese-rl/corpus-v2').glob('*references*.jsonl'))
    hits=set();reports=[]
    from multiprocessing import get_context
    with ProcessPoolExecutor(32,mp_context=get_context('fork')) as pool:
        for path,n,hh in pool.map(read_hist,paths,chunksize=4):
            reports.append(dict(path=path,rows=n,matched_sides=len(hh)));hits.update(hh)
    ids={i for h in hits for i in selected[h]}
    dest=RELEASE/'overlap/parallel-sides.jsonl'
    with atomic(dest) as f:
        for i in sorted(ids):f.write(json.dumps(i)+'\n')
    write_json(RELEASE/'overlap/parallel-sides-summary.json',dict(references=reports,candidates_with_previously_seen_sides=len(ids),matched_sides=len(hits)))


if __name__=='__main__':main()
