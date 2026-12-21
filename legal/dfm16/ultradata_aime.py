"""Check the 2024 and 2025 AIME transcriptions against every accepted UltraData user turn."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read
import ultradata_benchmark_questions as benchmark


REFERENCES = [
    ('2024.parquet','HuggingFaceH4/aime_2024','2fe88a2f1091d5048c0f36abc874fb997b3dd99a',
     'data/train-00000-of-00001.parquet','26139847601a5037c237d5928b195e7260ca8074cf4f264b794af42847f79ccf',30),
    ('2025-I.jsonl','opencompass/AIME2025','a6ad95f611d72cf628a80b58bd0432ef6638f958',
     'aime2025-I.jsonl','b91b3c96f05d9635d2a0692b124ebe023c1ff59cb19c074275e6c4b349d0659e',15),
    ('2025-II.jsonl','opencompass/AIME2025','a6ad95f611d72cf628a80b58bd0432ef6638f958',
     'aime2025-II.jsonl','16a2dcfbbf9db1b11f8a69a3ba5e4cac73e3641b19a37e2307e9c12240bbed5e',15),
]


def main(root):
    source = 'ultradata-query-sources.json.gz'
    problems = defaultdict(list)
    originals = {}
    for name,repo,rev,published,checksum,n in REFERENCES:
        path = root/name
        require(sha(path)==checksum,'AIME edition changed')
        if path.suffix=='.parquet':
            questions = pq.read_table(path,columns=['problem']).column(0).to_pylist()
        else:
            questions = [orjson.loads(line)['question'] for line in path.read_bytes().splitlines()]
        require(len(questions)==n,'AIME question count changed')
        originals[repo,published] = questions
        for i,question in enumerate(questions):
            problems[question].append([repo,published,i])
    with ProcessPoolExecutor(5,initializer=set_problems,initargs=(problems,)) as pool:
        shards = list(pool.map(benchmark.compare,read(source)['shards']))
    counts = Counter()
    for shard in shards:
        counts.update(shard['counts'])
    require(len(shards)==300 and sum(s['rows'] for s in shards)==8595404,'UltraData coverage mismatch')
    dst = HERE/'ultradata-aime.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(references=REFERENCES,source_sha256=sha(HERE/source),counts=counts,shards=shards)))
    tmp.replace(dst)
    from ultradata_benchmark_ranges import write_ranges
    write_ranges(dst.name,originals,HERE/'ultradata-aime-ranges.json.gz')
    print(counts)


def set_problems(problems):
    benchmark.problems = problems


if __name__=='__main__':
    main(Path(sys.argv[1]))
