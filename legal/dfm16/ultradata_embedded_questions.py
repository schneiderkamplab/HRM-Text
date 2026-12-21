"""Find complete verbatim benchmark problems embedded in longer UltraData user messages."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
from pathlib import Path
import sys

import ahocorasick
import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, require, sha
from miromind_query_origins import read
from ultradata_aime import REFERENCES


def scan(shard):
    runs = iter(shard['source_label_runs'])
    change = next(runs,None)
    checksum = hashlib.sha256()
    matches = []
    total = 0
    with Path(shard['source']).open('rb') as f:
        for i,line in enumerate(f):
            checksum.update(line)
            if change and change[0]==i:
                label = change[1]
                change = next(runs,None)
            hits = []
            for j,m in enumerate(orjson.loads(line)['messages']):
                if m['role']=='user':
                    for end,(length,refs) in index.iter(m['content']):
                        hits.append([j,[end+1-length,end+1],refs])
            if hits:
                matches.append([i,label,hits])
            total += 1
    require(total==shard['rows'] and checksum.hexdigest()==shard['sha256'],'accepted input changed')
    return dict(directory=shard['directory'],rows=total,matches=matches)


def main(root):
    source = 'ultradata-query-sources.json.gz'
    benchmark = 'ultradata-numina-queries.json.gz'
    refs = defaultdict(list)
    originals = {}
    for name,metas in read(benchmark)['benchmarks'].items():
        for meta in metas:
            path = DATA/'downloads/datasets'/name/meta['file']
            if not path.name.startswith('test-'):
                continue
            require(sha(path)==meta['sha256'],'benchmark changed')
            col = 'question' if name=='gsm8k' else 'problem'
            originals[name,meta['file']] = pq.read_table(path,columns=[col]).column(0).to_pylist()
            for i,q in enumerate(originals[name,meta['file']]):
                refs[q].append((name,meta['file'],i))
    for name,repo,rev,published,checksum,n in REFERENCES:
        path = root/name
        require(sha(path)==checksum,'AIME edition changed')
        if path.suffix=='.parquet':
            questions = pq.read_table(path,columns=['problem']).column(0).to_pylist()
        else:
            questions = [orjson.loads(line)['question'] for line in path.read_bytes().splitlines()]
        require(len(questions)==n,'AIME edition incomplete')
        originals[repo,published] = questions
        for i,q in enumerate(questions):
            refs[q].append((repo,published,i))
    shards,labels = scan_sources(refs,source)
    dst = HERE/'ultradata-embedded-questions.json.gz'
    temp = dst.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(dict(source_sha256=sha(HERE/source),benchmark_sha256=sha(HERE/benchmark),aime=REFERENCES,counts=labels,shards=shards)))
    temp.replace(dst)
    from ultradata_benchmark_ranges import write_ranges
    write_ranges(dst.name,originals,HERE/'ultradata-embedded-ranges.json.gz')
    print(labels)


def scan_sources(refs,source):
    global index
    index = ahocorasick.Automaton()
    for q,entries in refs.items():
        require(bool(q),'empty benchmark problem')
        index.add_word(q,(len(q),entries))
    index.make_automaton()
    with ProcessPoolExecutor(5) as pool:
        shards = list(pool.map(scan,read(source)['shards']))
    require(len(shards)==300 and sum(s['rows'] for s in shards)==8595404,'UltraData coverage mismatch')
    labels = Counter(label for s in shards for _,label,_ in s['matches'])
    return shards,labels


if __name__=='__main__':
    main(Path(sys.argv[1]))
