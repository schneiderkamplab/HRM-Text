"""Measure frozen epoch references to the verified Natural Instructions matches."""
import argparse
import gzip
import json

import numpy as np
import orjson

from build import BACK, HERE, load, require, sha


def main(multirc=False,multinews=False,wikibio=False,duorc=False):
    definitions={}
    for mode in (() if multirc or multinews or wikibio or duorc else ('benchmark','noncommercial')):
        name=HERE/f'flan-ni-{mode}.jsonl.gz'
        receipt=load(HERE/f'flan-ni-{mode}.json')
        require(sha(name)==receipt['records_sha256'],'matching receipt changed')
        with gzip.open(name) as stream:
            bounds=np.array([(r['start'],r['end']) for r in map(orjson.loads,stream)],dtype=np.int64)
        low,high=bounds.T
        require(np.all(low[1:]>=high[:-1]),'overlapping rows')
        definitions[mode]=(low,high)
    if multirc:
        full=load(HERE/'flan-multirc.json')
        instances=load(HERE/'flan-ni-multirc.json')
        rows={}
        dev=[]
        for path,receipt in [(HERE/'flan-multirc-ranges.jsonl.gz',full),(HERE/'flan-ni-multirc.jsonl.gz',instances)]:
            require(sha(path)==receipt['records_sha256'],'MultiRC evidence mismatch')
            with gzip.open(path) as stream:
                for r in map(orjson.loads,stream):
                    require(rows.setdefault(r['start'],r['end'])==r['end'],'inconsistent MultiRC boundary')
                    if any(full['matched_passages'][p]=='dev' for p in r.get('passages',[])):
                        dev.append((r['start'],r['end']))
        sg=HERE/'multirc-superglue.jsonl.gz'
        require(sha(sg)==load(HERE/'multirc-superglue.json')['records_sha256'],'SuperGLUE match receipt changed')
        with gzip.open(sg) as stream:
            validation=[(r['start'],r['end']) for r in map(orjson.loads,stream)]
        for label,pairs in [('multirc',rows.items()),('multirc_dev_passage',dev),('multirc_validation_answer',validation)]:
            low,high=np.asarray(sorted(pairs),dtype=np.int64).T
            require(np.all(low[1:]>=high[:-1]),'overlapping MultiRC ranges')
            definitions[label]=(low,high)
    if multinews:
        path=HERE/'flan-multinews-ranges.jsonl.gz'
        require(sha(path)==load(HERE/'flan-multinews.json')['records_sha256'],'Multi-News receipt changed')
        with gzip.open(path) as f:
            news=list(map(orjson.loads,f))
        additional=HERE/'multinews-remaining-ranges.jsonl.gz'
        require(sha(additional)==load(HERE/'multinews-remaining.json')['records_sha256'],'additional Multi-News matches changed')
        with gzip.open(additional) as f:
            news.extend(map(orjson.loads,f))
        news.sort(key=lambda r:r['start'])
        for mode,allowed in [('all',{'train','validation','test'}),('held_out',{'validation','test'})]:
            low,high=np.asarray([(r['start'],r['end']) for r in news if r['split'] in allowed],dtype=np.int64).T
            require(np.all(low[1:]>=high[:-1]),'overlapping Multi-News ranges')
            definitions['multinews_'+mode]=(low,high)
    if wikibio:
        path=HERE/'wikibio-targets.npy'
        require(sha(path)==load(HERE/'wikibio-targets.json')['ranges_sha256'],'WikiBio index changed')
        ranges=np.load(path,mmap_mode='r')
        low,high=ranges[:,:2].astype(np.int64).T
        require(np.all(low[1:]>=high[:-1]),'overlapping WikiBio ranges')
        definitions['wikibio_article_target']=(low,high)
    if duorc:
        path=HERE/'duorc-targets.npy'
        index=load(HERE/'duorc-targets.json')
        require(sha(path)==index['ranges_sha256'],'DuoRC index changed')
        ranges=np.load(path,mmap_mode='r')
        origins=np.asarray(['+'.join(row[3]) for row in index['publisher_rows']])[ranges[:,2]]
        for origin in np.unique(origins):
            low,high=ranges[origins==origin,:2].astype(np.int64).T
            require(np.all(low[1:]>=high[:-1]),'overlapping DuoRC responses')
            definitions['duorc_'+origin]=(low,high)
        qa=load(HERE/'duorc-heldout-qa.json')
        require(qa['ranges_sha256']==index['ranges_sha256'] and
                qa['source_index_sha256']==sha(HERE/'duorc-targets.json'),'DuoRC QA source mismatch')
        for split in ('dev','test'):
            bounds=sorted((start,end) for start,_,end,_,hits in qa['matches']
                          if any(file.endswith('_'+split) for file,_ in hits))
            low,high=np.asarray(bounds,dtype=np.int64).T
            require(np.all(low[1:]>=high[:-1]),'overlapping DuoRC QA examples')
            definitions['duorc_heldout_qa_'+split]=(low,high)
    print(json.dumps(dict(validated_sha256=sha(BACK/'validated.json'),
                          backing=load(HERE/'backing.json')['digest'],epochs=exposure(definitions)),indent=2))


def exposure(definitions):
    results=[]
    for epoch in load(BACK/'validated.json')['epochs']:
        folder=BACK/f"epoch_{epoch['epoch']}"
        arrays=[np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(all(len(a)==epoch['rows'] for a in arrays),'incomplete epoch')
        for mode,(low,high) in definitions.items():
            tokens=occurrences=0
            seen=np.zeros(len(low),dtype=bool)
            for i in range(0,epoch['rows'],1_000_000):
                covered=np.zeros(len(arrays[0][i:i+1_000_000]),dtype=bool)
                for starts,lengths in zip(arrays[::2],arrays[1::2]):
                    start=starts[i:i+1_000_000].astype(np.int64)
                    stop=start+lengths[i:i+1_000_000]
                    pos=np.flatnonzero((start<high[-1]) & (stop>low[0]) & (stop>start))
                    j=np.searchsorted(high,start[pos],side='right')
                    hit=stop[pos]>low[j]
                    pos,j=pos[hit],j[hit]
                    require(np.all(start[pos]>=low[j]) and np.all(stop[pos]<=high[j]),'cross-example selection')
                    tokens+=int((stop[pos]-start[pos]).sum())
                    covered[pos]=True
                    seen[j]=True
                occurrences+=int(covered.sum())
            results.append(dict(epoch=epoch['epoch'],mode=mode,occurrences=occurrences,tokens=tokens,distinct_native_rows=int(seen.sum())))
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--multirc',action='store_true')
    parser.add_argument('--multinews',action='store_true')
    parser.add_argument('--wikibio',action='store_true')
    parser.add_argument('--duorc',action='store_true')
    args=parser.parse_args()
    main(args.multirc,args.multinews,args.wikibio,args.duorc)
