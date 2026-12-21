"""Find verbatim prompt relationships for currently unresolved KodCode inputs."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import sys

import ahocorasick
import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from miromind_query_origins import read


def main(roots):
    src = 'ultradata-kodcode.json.gz'
    native = read(src)
    accepted = {s['directory']:s for s in read('ultradata-query-sources.json.gz')['shards']}
    texts = defaultdict(list)
    for shard in native['shards']:
        desired = {i for i,groups in shard['matches'] if not groups}
        if not desired:
            continue
        meta = accepted[shard['directory']]
        path = Path(meta['source'])
        require(sha(path)==meta['sha256'],'input changed')
        with path.open('rb') as f:
            for i,line in enumerate(f):
                if i in desired:
                    q, = [m['content'] for m in orjson.loads(line)['messages'] if m['role']=='user']
                    texts[q].append((shard['directory'],i))
    prompts = list(texts)
    index = ahocorasick.Automaton()
    prefixes = defaultdict(set)
    for i,q in enumerate(prompts):
        require(bool(q),'empty retained prompt')
        index.add_word(q,i)
        for start in range(max(0,len(q)-47)):
            prefixes[q[start:start+48]].add(i)
    index.make_automaton()
    normalized = defaultdict(list)
    for i,q in enumerate(prompts):
        normalized[q.replace('\r\n','\n').strip()].append(i)
    evidence = defaultdict(dict)
    editions = load(HERE/'kodcode-sft-editions.json')+[load(HERE/'kodcode-base-edition.json')]
    files = []
    for root,edition in zip(roots,editions,strict=True):
        for meta in edition['files']:
            path = root/Path(meta['path']).name
            require(sha(path)==meta['sha256'],'publisher digest mismatch')
            p = pq.ParquetFile(path)
            file_id = len(files)
            cols = ['question','metadata']
            if 'conversations' in p.schema_arrow.names:
                cols.append('conversations')
            n = 0
            for batch in p.iter_batches(columns=cols,batch_size=256):
                for row in batch.to_pylist():
                    forms = {'question':row['question'],'original_instruction':(row['metadata'] or {}).get('original_instruction')}
                    users = [m['value'] for m in row.get('conversations',[]) if m['from']=='human']
                    if len(users)==1:
                        forms['user_message'] = users[0]
                    visited = set()
                    for field,value in forms.items():
                        if not isinstance(value,str) or not value or value in visited:
                            continue
                        visited.add(value)
                        for i in normalized.get(value.replace('\r\n','\n').strip(),[]):
                            evidence[i].setdefault('normalized_full',[file_id,n,field])
                        for end,i in index.iter(value):
                            evidence[i].setdefault('retained_in_reference',[file_id,n,field,end+1-len(prompts[i]),end+1])
                        if len(value)>=48:
                            for i in prefixes.get(value[:48],()):
                                start = prompts[i].find(value)
                                if start!=-1:
                                    evidence[i].setdefault('reference_in_retained',[file_id,n,field,start,start+len(value)])
                    n += 1
            require(n==p.metadata.num_rows,'publisher coverage mismatch')
            files.append(dict(path=meta['path'],sha256=meta['sha256'],repository=edition['repository'],rows=n))
    counts = Counter()
    result = []
    for i,q in enumerate(prompts):
        matches = evidence.get(i,{})
        counts['+'.join(sorted(matches)) or 'unresolved'] += len(texts[q])
        if matches:
            result.append(dict(inputs=texts[q],matches=matches))
    require(sum(counts.values())==4229,'residual coverage mismatch')
    dst = HERE/'kodcode-residual-text.json.gz'
    temp = dst.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(dict(sft_sha256=sha(HERE/src),files=files,counts=counts,matches=result)))
    temp.replace(dst)
    print(counts)


if __name__=='__main__':
    main(list(map(Path,sys.argv[1:])))
