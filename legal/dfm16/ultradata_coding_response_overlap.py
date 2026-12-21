"""Find complete held-out coding statements in assistant content and reasoning across UltraData."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import hashlib
import sys

import ahocorasick
import orjson

from build import HERE, load, require, sha
from miromind_query_origins import read
from ultradata_code_origins import original_questions


def scan(shard):
    changes = dict(shard['source_label_runs'])
    matches = []
    counts = Counter()
    checksum = hashlib.sha256()
    rows = 0
    with Path(shard['source']).open('rb') as stream:
        for i,line in enumerate(stream):
            checksum.update(line)
            if i in changes:
                label = changes[i]
            rows += 1
            hits = []
            for j,m in enumerate(orjson.loads(line)['messages']):
                if m['role']!='assistant':
                    continue
                for field in ('content','reasoning_content'):
                    text = m.get(field)
                    if not text:
                        continue
                    require(isinstance(text,str),'unexpected structured assistant field')
                    counts[field] += 1
                    for end,(length,refs) in index.iter(text):
                        hits.append([j,field,end+1-length,end+1,refs])
            if hits:
                matches.append([i,label,hits])
    require(rows==shard['rows'] and checksum.hexdigest()==shard['sha256'],'retained shard changed')
    return dict(directory=shard['directory'],rows=rows,fields=counts,matches=matches)


def main(root):
    edition = HERE/'code-original-editions.json'
    groups = defaultdict(list)
    for f,meta in enumerate(load(edition)):
        if Path(meta['path']).stem.partition('-')[0] in ('test','valid','validation'):
            for j,q in enumerate(original_questions(root,meta)):
                if q and any(ch.isalnum() for ch in q):
                    groups[q].append([f,j])
    write_overlap(groups,HERE/'ultradata-coding-response-overlap.json.gz',dict(editions_sha256=sha(edition)))


def write_overlap(groups,dst,evidence):
    global index
    index = ahocorasick.Automaton()
    for q,refs in groups.items():
        index.add_word(q,(len(q),refs))
    index.make_automaton()
    source = 'ultradata-query-sources.json.gz'
    retained = read(source)
    with ProcessPoolExecutor(4) as pool:
        shards = list(pool.map(scan,retained['shards']))
    require(sum(s['rows'] for s in shards)==retained['retained_inputs'],'incomplete scan')
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(**evidence,source_sha256=sha(HERE/source),
                                      distinct_statements=len(groups),shards=shards)))
    tmp.replace(dst)
    print(sum(len(s['matches']) for s in shards),'inputs with matches')


if __name__=='__main__':
    main(Path(sys.argv[1]))
