"""Check which candidate article revisions reproduce each ambiguous SYNTH block."""
from collections import defaultdict, Counter
import gzip
from pathlib import Path
import sys

import orjson

from build import HERE, load, require, sha
from synth_wikipedia_section_matches import section_texts
from synth_retrieval_sources import digest


def main(cache):
    source=HERE/'synth-unassigned-candidates-500.jsonl.gz'
    require(sha(source)==load(HERE/'synth-unassigned-candidates-500.json')['records_sha256'],'source changed')
    with gzip.open(source) as stream:
        rows=list(map(orjson.loads,stream))
    wanted=defaultdict(set)
    for row in rows:
        for c in row['candidates']:
            wanted[c['url']].add(row['source_text_sha256'])
    seen=defaultdict(list)
    matches=defaultdict(list)
    files=sorted(cache.glob('*.jsonl.gz'))
    for file in files:
        with gzip.open(file) as stream:
            for line in stream:
                page=orjson.loads(line)
                url=page['url']
                if url not in wanted:
                    continue
                rev=page['version']['identifier']
                seen[url].append(rev)
                found=set()
                for section,mode,text in section_texts(page):
                    key=digest(text).hex()
                    if key in wanted[url] and key not in found:
                        matches[url,key].append([rev,section,mode])
                        found.add(key)
    counts=Counter()
    for row in rows:
        hits=[]
        for c in row['candidates']:
            url=c['url']
            for witness in matches[url,row['source_text_sha256']]:
                hits.append([url,c['listed'],*witness])
        row['historical_matches']=hits
        row['unseen_listed']=[c['url'] for c in row['candidates'] if c['listed'] and c['url'] not in seen]
        n=len({h[0] for h in hits if h[1]})
        status='multiple listed witnesses' if n>1 else 'single listed witness' if n else 'no listed witness'
        counts[status]+=1
    out=dict(archive_sha256=load(HERE/'synth-structured-wikipedia-candidate.json')['verified_archive']['sha256'],
             input_sha256=sha(source),members=[p.name for p in files],counts=counts,rows=rows)
    suffix='complete' if len(files)==38 else 'partial'
    with gzip.open(HERE/f'synth-ambiguous-revision-matches-{suffix}.json.gz','wb') as stream:
        stream.write(orjson.dumps(out))
    print(len(files),counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
