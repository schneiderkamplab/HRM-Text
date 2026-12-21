"""Verify native MiroMind answer matches by Prime Intellect math task ID and exact question."""
from collections import Counter
from pathlib import Path
import gzip
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read
from ultradata_miromind import digest


def main(miro, prime, tasks):
    source = 'miromind-synthetic-math.json.gz'
    native = 'ultradata-miromind.json.gz'
    register = read(source)
    questions = {}
    for entry in register['archive']:
        path = tasks/Path(entry['path']).name
        require(sha(path)==entry['sha256'],'math task archive digest mismatch')
        table = pq.ParquetFile(path)
        total = 0
        for batch in table.iter_batches(columns=['problem_id','prompt']):
            for problem_id,prompt in zip(*(col.to_pylist() for col in batch.columns)):
                q = digest(prompt)
                require(questions.setdefault(problem_id,q)==q,'ambiguous original problem id')
                total += 1
        require(total==entry['rows'],'math task rows missing')
    pairs = {}
    entries = orjson.loads((prime/'tree.json').read_bytes())
    require(len(entries)==17,'incomplete SFT archive')
    archive = []
    layouts = Counter()
    for file_id,entry in enumerate(entries):
        path = prime/Path(entry['path']).name
        require(sha(path)==entry['lfs']['oid'],'SFT archive digest mismatch')
        table = pq.ParquetFile(path)
        i = 0
        for batch in table.iter_batches(columns=['task_type','problem_id','messages'],batch_size=256):
            for row in batch.to_pylist():
                problem_id = row['problem_id']
                if row['task_type']=='verifiable_math' and problem_id in questions:
                    msgs = row['messages']
                    require([m['role'] for m in msgs]==['user','assistant'],'unexpected SFT conversation layout')
                    q = questions[problem_id]
                    prompt = msgs[0]['content']
                    if digest(prompt)==q:
                        layout = 'complete_prompt'
                    elif digest(prompt.rsplit('\n\n',1)[0])==q:
                        layout = 'complete_task_before_last_paragraph'
                    else:
                        layout = 'unverified_prompt'
                    layouts[layout] += 1
                    if layout!='unverified_prompt':
                        pairs.setdefault(q+digest(msgs[1]['content']),(file_id,i,problem_id))
                i += 1
        require(i==table.metadata.num_rows,'SFT archive coverage mismatch')
        archive.append(dict(path=entry['path'],rows=i,sha256=entry['lfs']['oid']))
    native_matches = []
    native_queries = set()
    for file_id,meta in enumerate(read(native)['archive']):
        path = miro/Path(meta['path']).name
        require(sha(path)==meta['sha256'],'MiroMind digest mismatch')
        table = pq.ParquetFile(path)
        i = 0
        for batch in table.iter_batches(columns=['question','response'],batch_size=512):
            for question,answer in zip(*(col.to_pylist() for col in batch.columns)):
                q = digest(question)
                ref = pairs.get(q+digest(answer))
                if ref:
                    native_matches.append([file_id,i,ref])
                    native_queries.add(q)
                i += 1
        require(i==meta['rows'],'MiroMind coverage mismatch')
    accepted = sum(register['matches'][q.hex()][0] for q in native_queries if q.hex() in register['matches'])
    dst = HERE/'miromind-synthetic-answers.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(revision='e8d30e75e8da4fdb176b7aa0c345eb88a8bbf2e8',archive=archive,
            task_register_sha256=sha(HERE/source),native_sha256=sha(HERE/native),layouts=layouts,
            native_matches=native_matches,distinct_queries=len(native_queries),retained_inputs_with_matching_query=accepted)))
    tmp.replace(dst)
    print(layouts,len(native_matches),len(native_queries),accepted)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
