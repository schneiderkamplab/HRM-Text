"""Verify the complete retained question inside a pinned KodCode source field."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip

import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from logics_query_ranges import write_ranges
from miromind_query_origins import read
from ultradata_kodcode import LABEL


def main():
    source = 'kodcode-residual-text.json.gz'
    native = read(source)
    raw = defaultdict(list)
    for entry in native['matches']:
        f,i,field,start,end = entry['matches']['retained_in_reference']
        raw[f].append((i,field,start,end,entry['inputs']))
    texts = defaultdict(dict)
    shape = Counter()
    for f,entries in raw.items():
        meta = native['files'][f]
        repo = meta['repository']
        folder = 'base' if repo=='KodCode/KodCode-V1' else repo.rsplit('-',1)[-1]
        p = Path('/var/tmp/dfm16-kodcode-'+folder)/Path(meta['path']).name
        require(sha(p)==meta['sha256'],'KodCode source file changed')
        cols = {'question':'question','original_instruction':'metadata','user_message':'conversations'}
        table = pq.read_table(p,columns=sorted({cols[field] for _,field,_,_,_ in entries}))
        for i,field,start,end,inputs in entries:
            value = table.column(cols[field])[i].as_py()
            if field=='original_instruction':
                value = value[field]
            if field=='user_message':
                value, = [m['value'] for m in value if m['from']=='human']
            require(0<=start<end<=len(value),'invalid source bounds')
            shape['ends_at_source_end' if end==len(value) else 'interior'] += len(inputs)
            for loc,row in inputs:
                require(row not in texts[loc],'ambiguous retained locator')
                texts[loc][row] = value[start:end]
    rows = read('ultradata-kodcode.json.gz')['shards']
    accepted = {s['directory']:s for s in read('ultradata-query-sources.json.gz')['shards']}
    inputs = []
    for shard in rows:
        loc = shard['directory']
        expected = texts.get(loc,{})
        require(set(expected)=={i for i,refs in shard['matches'] if not refs},'incomplete SFT residual coverage')
        if expected:
            path = Path(accepted[loc]['source'])
            require(sha(path)==accepted[loc]['sha256'],'accepted file changed')
            seen = set()
            with path.open('rb') as f:
                for i,line in enumerate(f):
                    if i in expected:
                        qs = [m['content'] for m in orjson.loads(line)['messages'] if m['role']=='user']
                        require(qs==[expected[i]],'retained question differs from exact source substring')
                        seen.add(i)
            require(seen==set(expected),'retained rows missing')
        inputs.append((loc,[(i,'already_matched' if groups else 'matched') for i,groups in shard['matches']]))
    require(sum(shape.values())==4229,'residual count changed')
    write_ranges(inputs,source,'kodcode-sft-editions.json',LABEL,118597603,HERE/'kodcode-excerpt-ranges.json.gz')
    print(shape)


if __name__=='__main__':
    main()
