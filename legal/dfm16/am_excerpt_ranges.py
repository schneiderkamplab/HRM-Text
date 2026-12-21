"""Reproduce the full retained text in each distilled-only AM coding prompt match."""
from collections import defaultdict
from pathlib import Path
import orjson

from build import HERE, require, sha
from logics_query_ranges import write_ranges
from miromind_query_origins import read
from ultradata_am_thinking import LABEL


def main():
    source = 'am-residual-queries.json.gz'
    native = read(source)
    raw = defaultdict(list)
    for entry in native['matches']:
        if set(entry['refs'])=={'distilled'}:
            file_id,i,j,a,b = entry['refs']['distilled']
            raw[file_id].append((i,j,a,b,entry['inputs']))
    texts = defaultdict(dict)
    for f,entries in raw.items():
        meta = native['files'][f]
        path = Path('/var/tmp/dfm16-am-distilled')/meta['path']
        require(meta['repository']=='a-m-team/AM-Thinking-v1-Distilled' and sha(path)==meta['sha256'],'distilled source mismatch')
        rows = defaultdict(list)
        for i,j,a,b,inputs in entries:
            rows[i].append((j,a,b,inputs))
        with path.open('rb') as fh:
            for i,line in enumerate(fh):
                if i not in rows:
                    continue
                msgs = orjson.loads(line)['conversations']
                for j,a,b,inputs in rows[i]:
                    m = msgs[j]
                    require(m['from']=='human' and 0<=a<b<=len(m['value']),'invalid native bounds')
                    for loc,idx in inputs:
                        require(idx not in texts[loc],'ambiguous source locator')
                        texts[loc][idx] = m['value'][a:b]
    accepted = {s['directory']:s for s in read('ultradata-query-sources.json.gz')['shards']}
    inputs = []
    count = 0
    for s in read('ultradata-am-thinking.json.gz')['shards']:
        loc = s['directory']
        expected = texts.get(loc,{})
        if expected:
            path = Path(accepted[loc]['source'])
            require(sha(path)==accepted[loc]['sha256'],'accepted file changed')
            seen = set()
            with path.open('rb') as f:
                for i,line in enumerate(f):
                    if i in expected:
                        qs = [m['content'] for m in orjson.loads(line)['messages'] if m['role']=='user']
                        require(qs==[expected[i]],'full question mismatch')
                        seen.add(i)
            require(seen==set(expected),'retained rows missing')
            count += len(seen)
        labels = []
        for i,refs in s['matches']:
            require(not (i in expected and refs),'already matched native query')
            labels.append((i,'matched' if i in expected else 'other'))
        inputs.append((loc,labels))
    require(count==3559,'residual count changed')
    write_ranges(inputs,source,'am-thinking-editions.json',LABEL,50775159,HERE/'am-excerpt-ranges.json.gz')


if __name__=='__main__':
    main()
