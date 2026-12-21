"""Compare complete native MiroMind reasoning and final text to two publisher archives."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import sys

import ijson
import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read
from ultradata_miromind import digest


def parts(answer):
    if answer.startswith('<think>') and answer.count('</think>')==1:
        reasoning,final = answer[7:].split('</think>')
        return reasoning.strip(),final.strip()
    return None


def key(question, reasoning, final):
    return digest(orjson.dumps([question,reasoning,final]).decode())


def main(miro, light, thoughts):
    sources = [('Light-R1',light,2,'f939e79f82f0c7c14cbb871ee0b75f8f7226ad73'),
               ('OpenThoughts',thoughts,12,'bd093c3994fd54d2390985b66988ddf282a55eb6')]
    queries,pairs = defaultdict(dict),defaultdict(dict)
    files = []
    for label,root,n,rev in sources:
        entries = orjson.loads((root/'tree.json').read_bytes())
        require(len(entries)==n,'source coverage changed')
        for entry in entries:
            path = root/Path(entry['path']).name
            require(sha(path)==entry['lfs']['oid'],'publisher digest mismatch')
            file_id = len(files)
            total = 0
            if label=='Light-R1':
                with path.open('rb') as f:
                    for i,row in enumerate(ijson.items(f,'item')):
                        msgs = row['conversations']
                        total += 1
                        if [m['from'] for m in msgs]!=['user','assistant']:
                            continue
                        q,a = [m['value'] for m in msgs]
                        queries[digest(q)].setdefault(label,(file_id,i))
                        trace = parts(a)
                        if trace:
                            pairs[key(q,*trace)].setdefault(label,(file_id,i))
            else:
                for batch in pq.ParquetFile(path).iter_batches(columns=['domain','problem','deepseek_reasoning','deepseek_solution'],batch_size=256):
                    for row in batch.to_pylist():
                        i,total = total,total+1
                        if row['domain']!='math':
                            continue
                        q = row['problem']
                        queries[digest(q)].setdefault(label,(file_id,i))
                        if all(isinstance(row[k],str) for k in ('deepseek_reasoning','deepseek_solution')):
                            pairs[key(q,row['deepseek_reasoning'].strip(),row['deepseek_solution'].strip())].setdefault(label,(file_id,i))
            files.append(dict(label=label,revision=rev,path=entry['path'],sha256=entry['lfs']['oid'],rows=total))
    source = 'ultradata-miromind.json.gz'
    native = read(source)
    used = Counter(tuple(ref) for s in native['shards'] for _,_,ref in s['matches'])
    hits = []
    counts = Counter()
    retained = Counter()
    for file_id,meta in enumerate(native['archive']):
        path = miro/Path(meta['path']).name
        require(sha(path)==meta['sha256'],'MiroMind digest mismatch')
        i = 0
        for batch in pq.ParquetFile(path).iter_batches(columns=['question','response'],batch_size=512):
            for row in batch.to_pylist():
                q = row['question']
                query_hits = queries.get(digest(q),{})
                retained['+'.join(sorted(query_hits)) or 'unmatched'] += used.get((file_id,i),0)
                trace = parts(row['response'])
                pair_hits = pairs.get(key(q,*trace),{}) if trace and query_hits else {}
                if pair_hits:
                    hits.append((file_id,i,pair_hits))
                counts['+'.join(sorted(pair_hits)) or 'unmatched'] += 1
                i += 1
        require(i==meta['rows'],'native rows missing')
    require(sum(retained.values())==688326,'retained inputs missing')
    dst = HERE/'miromind-trace-sources.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(files=files,native_sha256=sha(HERE/source),native_pairs=hits,
                                  native_counts=counts,retained_question_counts=retained)))
    tmp.replace(dst)
    print(counts,retained)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
