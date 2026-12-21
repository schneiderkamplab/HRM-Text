"""Reconcile KodCode-labeled retained queries to both publisher SFT editions."""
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
from ultradata_logics import accepted
from ultradata_miromind import digest

LABEL = 'KodCode-V1-SFT'


def main(roots):
    references = HERE/'kodcode-sft-editions.json'
    source = 'ultradata-query-sources.json.gz'
    retained = [s for s in read(source)['shards'] if LABEL in s['upstream_counts']]
    with ProcessPoolExecutor(4) as pool:
        shards = dict(pool.map(partial(accepted,target_label=LABEL),retained))
    wanted = {q for rows in shards.values() for i,q,r,a in rows}
    refs = defaultdict(dict)
    files = []
    for root,edition in zip(roots,load(references),strict=True):
        for meta in edition['files']:
            path = root/Path(meta['path']).name
            require(sha(path)==meta['sha256'],'KodCode archive digest mismatch')
            p = pq.ParquetFile(path)
            file_id = len(files)
            i = 0
            for batch in p.iter_batches(columns=['question_id','question','subset','conversations'],batch_size=256):
                for row in batch.to_pylist():
                    prompts = {row['question']}
                    users = [m['value'] for m in row['conversations'] if m['from']=='human']
                    if len(users)==1:
                        prompts.add(users[0])
                    for prompt in prompts:
                        if prompt:
                            q = digest(prompt)
                            if q in wanted:
                                group = (edition['repository'],path.name.partition('-')[0],row['subset'])
                                refs[q].setdefault(group,[file_id,i,row['question_id']])
                    i += 1
            require(i==p.metadata.num_rows,'KodCode file incomplete')
            files.append(dict(repository=edition['repository'],path=meta['path'],rows=i,sha256=meta['sha256']))
    counts = Counter()
    groups = {}
    evidence = []
    for loc,rows in shards.items():
        local = []
        for i,q,_,_ in rows:
            matches = [[groups.setdefault(g,len(groups)),ref] for g,ref in sorted(refs.get(q,{}).items())]
            counts['inputs'] += 1
            counts['matched'] += bool(matches)
            local.append([i,matches])
        evidence.append(dict(directory=loc,matches=local))
    dst = HERE/'ultradata-kodcode.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(editions_sha256=sha(references),source_sha256=sha(HERE/source),files=files,groups=list(groups),counts=counts,shards=evidence)))
    tmp.replace(dst)
    print(counts)


if __name__=='__main__':
    main(list(map(Path,sys.argv[1:])))
