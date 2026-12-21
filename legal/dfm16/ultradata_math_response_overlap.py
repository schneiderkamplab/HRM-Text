"""Find complete held-out math questions in UltraData answers and reasoning."""
from collections import defaultdict
from pathlib import Path

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read
from ultradata_aime import REFERENCES
from ultradata_benchmark_ranges import original_questions
from ultradata_coding_response_overlap import write_overlap


def references():
    originals = original_questions()
    for name,repo,rev,published,checksum,n in REFERENCES:
        p = Path('/var/tmp/dfm16-aime')/name
        require(sha(p)==checksum,'AIME edition mismatch')
        if p.suffix=='.parquet':
            questions = pq.read_table(p,columns=['problem']).column(0).to_pylist()
        else:
            questions = [orjson.loads(line)['question'] for line in p.read_bytes().splitlines()]
        require(len(questions)==n,'AIME row count mismatch')
        originals[repo,published] = questions
    meta, = [f for f in read('ultradata-numina-cot.json.gz')['files'] if Path(f['path']).name.startswith('test-')]
    p = Path('/var/tmp/dfm16-numina-cot')/Path(meta['path']).name
    require(sha(p)==meta['sha256'],'Numina test split mismatch')
    originals['AI-MO/NuminaMath-CoT',meta['path']] = pq.read_table(p,columns=['problem']).column(0).to_pylist()
    return originals


def main():
    groups = defaultdict(list)
    for (repo,path),questions in references().items():
        for i,q in enumerate(questions):
            require(bool(q and q.strip()),'empty question')
            groups[q].append([repo,path,i])
    write_overlap(groups,HERE/'ultradata-math-response-overlap.json.gz',
                  dict(aime=REFERENCES,numina_sha256=sha(HERE/'ultradata-numina-cot.json.gz'),
                       benchmarks_sha256=sha(HERE/'ultradata-numina-queries.json.gz')))


if __name__=='__main__':
    main()
