"""Trace UltraData KodCode questions to base rows, original instructions and publisher filter findings."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path
import gzip
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from miromind_query_origins import read
from ultradata_kodcode import LABEL
from ultradata_logics import accepted
from ultradata_miromind import digest


def main(root):
    source = 'ultradata-query-sources.json.gz'
    native = 'ultradata-kodcode.json.gz'
    sft = {s['directory']:s for s in read(native)['shards']}
    retained = [s for s in read(source)['shards'] if LABEL in s['upstream_counts']]
    with ProcessPoolExecutor(4) as pool:
        shards = dict(pool.map(partial(accepted,target_label=LABEL),retained))
    wanted = {q for rows in shards.values() for _,q,_,_ in rows}
    edition = HERE/'kodcode-base-edition.json'
    hits = defaultdict(list)
    files = []
    for f,meta in enumerate(load(edition)['files']):
        path = root/Path(meta['path']).name
        require(sha(path)==meta['sha256'],'base file digest mismatch')
        table = pq.ParquetFile(path)
        fields = ['question','question_id','metadata','subset','filter_reason','benchmark_instruction','benchmark_task_id']
        i = 0
        for batch in table.iter_batches(columns=fields,batch_size=512):
            for row in batch.to_pylist():
                forms = [(row['question'],'question')]
                original = (row['metadata'] or {}).get('original_instruction')
                if original and original!=row['question']:
                    forms.append((original,'original_instruction'))
                for text,kind in forms:
                    if not isinstance(text,str):
                        continue
                    q = digest(text)
                    if q in wanted:
                        hits[q].append([f,i,kind,row['question_id'],row['subset'],row['filter_reason'],
                                        row['benchmark_task_id'] if text==row['benchmark_instruction'] else None])
                i += 1
        require(i==table.metadata.num_rows,'base rows missing')
        files.append(dict(path=meta['path'],rows=i,sha256=meta['sha256']))
    counts = Counter()
    evidence = []
    for loc,rows in shards.items():
        local = []
        for (i,q,_,_),(j,sft_refs) in zip(rows,sft[loc]['matches'],strict=True):
            require(i==j,'SFT inputs misaligned')
            refs = hits.get(q,[])
            counts['inputs'] += 1
            counts['matched'] += bool(refs)
            counts['previously_unmatched'] += not sft_refs
            counts['new_matches'] += bool(refs and not sft_refs)
            local.append([i,refs,bool(sft_refs)])
        evidence.append(dict(directory=loc,matches=local))
    dst = HERE/'kodcode-base-queries.json.gz'
    temp = dst.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(dict(edition_sha256=sha(edition),source_sha256=sha(HERE/source),sft_sha256=sha(HERE/native),
                                  files=files,counts=counts,shards=evidence)))
    temp.replace(dst)
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
