"""Check rStar retained message text against complete held-out coding statements."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import hashlib
import sys

import ahocorasick
import orjson

from build import HERE, load, require, sha
from miromind_query_origins import read
from ultradata_code_origins import original_questions


def main(root):
    edition = HERE/'code-original-editions.json'
    groups = defaultdict(list)
    for f,meta in enumerate(load(edition)):
        split = Path(meta['path']).stem.partition('-')[0]
        if split in ('test','valid','validation'):
            for j,text in enumerate(original_questions(root,meta)):
                if text and any(c.isalnum() for c in text):
                    groups[text].append([f,j])
    index = ahocorasick.Automaton()
    for text,refs in groups.items():
        index.add_word(text,(len(text),refs))
    index.make_automaton()
    source = 'ultradata-query-sources.json.gz'
    native = 'ultradata-rstar.json.gz'
    retained = {s['directory']:s for s in read(source)['shards']}
    counts = Counter()
    matches = []
    inputs = 0
    for s in read(native)['shards']:
        selected = {i for i,*_ in s['matches']}
        meta = retained[s['directory']]
        require(len(selected)==meta['upstream_counts']['rStar-Coder'],'rStar membership changed')
        checksum = hashlib.sha256()
        with Path(meta['source']).open('rb') as stream:
            for i,line in enumerate(stream):
                checksum.update(line)
                if i not in selected:
                    continue
                inputs += 1
                for j,m in enumerate(orjson.loads(line)['messages']):
                    counts[m['role']] += 1
                    for field in ('content','reasoning_content'):
                        text = m.get(field)
                        if text is None:
                            continue
                        require(isinstance(text,str),'unexpected structured content')
                        for end,(length,refs) in index.iter(text):
                            matches.append([s['directory'],i,j,m['role'],field,end+1-length,end+1,refs])
        require(checksum.hexdigest()==meta['sha256'],'source changed')
    require(inputs==325025,'incomplete input scan')
    result = dict(editions_sha256=sha(edition),native_sha256=sha(HERE/native),source_sha256=sha(HERE/source),
                  inputs=inputs,messages=counts,distinct_statements=len(groups),matches=matches)
    dst = HERE/'rstar-retained-benchmarks.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(result))
    tmp.replace(dst)
    print(inputs,counts,len(matches))


if __name__=='__main__':
    main(Path(sys.argv[1]))
