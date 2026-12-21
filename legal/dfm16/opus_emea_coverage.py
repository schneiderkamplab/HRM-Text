"""Measure physical scope of numbered EMEA source matches and preserve aggregate-only exceptions."""
from collections import Counter
import gzip

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha


def main():
    numbered_file = HERE/'opus-emea-numbered-release.json'
    physical_file = HERE/'opus-physical-sources.json'
    acquisition_file = HERE/'opus-acquisition-check.json'
    numbered = load(numbered_file)
    acquisition = load(acquisition_file)
    scope = load(physical_file)
    source = DATA/'downloads/datasets/opus/opus_da_en.jsonl.gz'
    require(acquisition['raw_sha256']==sha(source)==load(HERE/'opus-elrc-emea-release.json')['acquisition_sha256'],'source mismatch')
    corpus = 'ELRC-EMEA'
    coords = []
    with gzip.open(source) as stream:
        for i,line in enumerate(stream):
            if b'ELRC-EMEA' in line and orjson.loads(line)['source']==corpus:
                coords.append(i)
    require(len(coords)==numbered['aggregate_rows'],'aggregate coordinate count differs')
    indices = sorted(set(numbered['unmatched_aggregate_rows']+numbered['ambiguous_duplicate_rows']))
    exception = {coords[j]:j for j in indices}
    missing = np.asarray(acquisition['skipped_raw_rows'])
    require(not set(exception).intersection(missing.tolist()),'unexpected skipped EMEA exception')
    by_loc = {}
    counts = Counter()
    for loc,record in scope['locators'].items():
        family,name=loc.split('__',1)
        directory=DATA/'tokenized_dfm11'/loc
        start,mid,rl = [np.load(directory/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
        if family=='opus':
            rows=[(2*(coord-int(missing.searchsorted(coord)))+direction,coord) for coord in exception for direction in (0,1)]
        else:
            path=DATA/'converted_sources'/family/name
            require(sha(path)==acquisition['repaired'][name]['sha256']==record['source_sha256'],'conversion differs')
            raw = pq.read_table(path,columns=['source_row']).column(0).to_numpy()
            rows = [(i,int(raw[i])) for i in np.flatnonzero(np.isin(raw,list(exception)))]
        intervals=[]
        for i,coord in sorted(rows):
            lo,hi=record['start']+int(start[i]),record['start']+int(mid[i]+rl[i])
            runs = record['runs']
            pos=int(np.searchsorted([r[0] for r in runs],i,side='right'))-1
            require(runs[pos][2]==corpus,'exception outside EMEA')
            intervals.append(dict(start=lo,end=hi,raw_row=coord,release_row=exception[coord]))
        total=record['tokens_by_corpus'].get(corpus,0)
        excluded=sum(r['end']-r['start'] for r in intervals)
        by_loc[loc]=dict(tokens=total,numbered_match_tokens=total-excluded,exceptions=intervals)
        counts.update(tokens=total,numbered_match_tokens=total-excluded,exception_tokens=excluded,exception_examples=len(rows))
    result=dict(backing=scope['backing'],physical_sha256=sha(physical_file),acquisition_sha256=sha(acquisition_file),
                numbered_sha256=sha(numbered_file),counts=counts,locators=by_loc)
    (HERE/'opus-emea-numbered-coverage.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(counts)


if __name__=='__main__':
    main()
