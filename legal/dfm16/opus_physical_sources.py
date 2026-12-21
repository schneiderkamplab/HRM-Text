"""Measure OPUS corpus labels and token ranges for original and repaired English–Danish translations."""
from collections import Counter
import gzip

import numpy as np
import orjson
import pyarrow.compute as pc
import pyarrow.parquet as pq

from build import BACK, DATA, HERE, load, require, sha


def main():
    locators = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        for line in f:
            if b'"locator":"opus__' in line or b'"locator":"opus_da_en_repaired__' in line:
                r = orjson.loads(line)
                lo,hi = locators.get(r['locator'],(r['start'],r['start']))
                require(hi==r['start'],'fragmented OPUS span')
                locators[r['locator']] = lo,r['end']
    require(len(locators)==65,'incomplete OPUS inventory')
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    records = {}
    for loc,(base,end) in sorted(locators.items()):
        family,name = loc.split('__',1)
        directory = DATA/'tokenized_dfm11'/loc
        start,mid,il,rl,tokens = (np.load(directory/(k+'.npy'),mmap_mode='r')
                                   for k in ('inst_start','resp_start','inst_len','resp_len','tokens'))
        require(len(tokens)==end-base and start[0]==0 and int(mid[-1])+int(rl[-1])==len(tokens),'native extent mismatch')
        for lo in range(0,len(tokens),1<<22):
            hi = min(lo+(1<<22),len(tokens))
            require(np.array_equal(tokens[lo:hi],backing[base+lo:base+hi]),'OPUS token backing mismatch')
        source = DATA/'converted_sources'/family/name
        pqfile = pq.ParquetFile(source)
        require(pqfile.metadata.num_rows==len(start),'source row count differs')
        legacy = family=='opus'
        offset = 0
        runs = []
        counts = Counter()
        for batch in pqfile.iter_batches(batch_size=65536,columns=['instruction'] if legacy else ['opus_source','source_row']):
            n = len(batch)
            hi = offset+n
            require(np.all(start[offset:hi]+il[offset:hi]==mid[offset:hi]) and
                    np.all(mid[offset:hi-1]+rl[offset:hi-1]==start[offset+1:hi]) and
                    (hi==len(start) or mid[hi-1]+rl[hi-1]==start[hi]),'noncontiguous native samples')
            labels = pc.extract_regex(batch.column(0),r'\n\nSource: OPUS (?P<label>[^\n]+)$').field('label') if legacy else batch.column(0)
            require(labels.null_count==0 and n%2==0 and offset%2==0,'missing source label or unpaired batch')
            for pos,label in enumerate(labels.to_pylist()):
                if pos%2==0:
                    previous=label
                else:
                    require(previous==label,'direction labels differ')
                if not runs or runs[-1][2]!=label:
                    native_row=offset+pos
                    runs.append([native_row,base+int(start[native_row]),label])
            if not legacy:
                ids = batch.column(1).to_numpy()
                require(np.array_equal(ids[::2],ids[1::2]),'repair directions refer to different source rows')
            offset = hi
        require(offset==len(start),'incomplete parquet')
        token_counts = Counter()
        for (i,t,label),(j,u,_) in zip(runs,[*runs[1:],[offset,end,None]],strict=True):
            counts[label] += j-i
            token_counts[label] += u-t
        records[loc] = dict(start=base,end=end,rows=offset,source_sha256=sha(source),runs=runs,
                            rows_by_corpus=counts,tokens_by_corpus=token_counts)
        print(loc,len(runs),flush=True)
    converted = DATA/'converted_sources/opus_da_en_repaired/manifest.json'
    repaired = sum((Counter(r['rows_by_corpus']) for k,r in records.items() if k.startswith('opus_da_en_repaired__')),Counter())
    require(repaired=={k:2*v for k,v in load(converted)['accepted_pairs_by_opus_source'].items()},'repair manifest differs')
    result = dict(backing=load(HERE/'backing.json')['digest'],repair_manifest_sha256=sha(converted),locators=records)
    (HERE/'opus-physical-sources.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')


if __name__ == '__main__':
    main()
