"""Verify retained OpenMath-labeled question and response pairs against the original release."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
from pathlib import Path

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from ultradata_openmath_queries import LABEL, SOURCE
from ultradata_query_sources import query_digest


def answer_hash(text):
    return hashlib.sha256(text.encode()).digest()


def accepted_shard(shard):
    runs = shard['source_label_runs']
    run = 0
    pairs = Counter()
    digest = hashlib.sha256()
    with Path(shard['source']).open('rb') as f:
        for i,line in enumerate(f):
            digest.update(line)
            if run+1<len(runs) and i==runs[run+1][0]:
                run += 1
            if runs[run][1]!=LABEL:
                continue
            row = orjson.loads(line)
            answers = [m for m in row['messages'] if m['role']=='assistant']
            require(len(answers)==1,'ambiguous assistant target')
            key = bytes.fromhex(query_digest(row))+answer_hash(answers[0]['content'])
            pairs[key] += 1
    require(digest.hexdigest()==shard['sha256'] and sum(pairs.values())==shard['upstream_counts'].get(LABEL,0),
            'retained shard changed')
    return pairs


def check_file(args):
    name,entry = args
    path = SOURCE/'data'/name
    require(sha(path)==entry['sha256'],'OpenMath reference changed')
    table = pq.ParquetFile(path)
    matches = {}
    row = 0
    for batch in table.iter_batches(columns=['problem','generated_solution'],batch_size=4096):
        for question,answer in zip(*(col.to_pylist() for col in batch.columns)):
            q = hashlib.sha256(orjson.dumps([question])).digest()
            if q in queries:
                key = q+answer_hash(answer)
                if key in wanted and key not in matches:
                    matches[key] = row
            row += 1
    require(row==table.metadata.num_rows,'upstream row count changed')
    return name,matches


if __name__=='__main__':
    source = HERE/'ultradata-query-sources.json.gz'
    problems = HERE/'ultradata-openmath-queries.json.gz'
    with gzip.open(problems,'rb') as f:
        reference = orjson.loads(f.read())
    with gzip.open(source,'rb') as f:
        shards = orjson.loads(f.read())['shards']
    require(sha(source)==reference['ultradata_sha256'],'query binding changed')
    with ProcessPoolExecutor(6) as pool:
        wanted = Counter()
        for counter in pool.map(accepted_shard,shards):
            wanted.update(counter)
    queries = {k[:32] for k in wanted}
    require(len(queries)==reference['matched_distinct'] and sum(wanted.values())==1572427,'query coverage changed')
    seen = {}
    with ProcessPoolExecutor(6) as pool:
        for name,matches in pool.map(check_file,reference['upstream'].items()):
            for key,row in matches.items():
                seen.setdefault(key,[name,row])
    totals = Counter()
    for key,n in wanted.items():
        labels = '+'.join(sorted(reference['query_matches'][key[:32].hex()]))
        totals[labels+('/exact_pair' if key in seen else '/question_only')] += n
    dst = HERE/'ultradata-openmath-answer-matches.json.gz'
    temp = dst.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(dict(reference_sha256=sha(problems),totals=totals,distinct_pairs=len(wanted),
                                  exact_pairs={k.hex():v for k,v in seen.items()}),option=orjson.OPT_SORT_KEYS))
    temp.replace(dst)
    print(totals)
