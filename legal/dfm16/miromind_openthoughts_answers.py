"""Look up complete MiroMind reasoning and final answers independent of question formatting."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read
from miromind_trace_sources import key, parts
from ultradata_miromind import digest


def main(miro, thoughts):
    source = 'miromind-trace-sources.json.gz'
    native = 'ultradata-miromind.json.gz'
    files = [f for f in read(source)['files'] if f['label']=='OpenThoughts']
    answers = defaultdict(list)
    for file_id,meta in enumerate(files):
        path = thoughts/Path(meta['path']).name
        require(sha(path)==meta['sha256'],'OpenThoughts digest mismatch')
        i = 0
        for batch in pq.ParquetFile(path).iter_batches(columns=['domain','problem','deepseek_reasoning','deepseek_solution'],batch_size=256):
            for row in batch.to_pylist():
                if row['domain']=='math':
                    reason,final = row['deepseek_reasoning'],row['deepseek_solution']
                    if isinstance(reason,str) and isinstance(final,str) and reason.strip() and final.strip():
                        answers[key('',reason.strip(),final.strip())].append((file_id,i,digest(row['problem'])))
                i += 1
        require(i==meta['rows'],'OpenThoughts coverage mismatch')
    found = []
    counts = Counter()
    for file_id,meta in enumerate(read(native)['archive']):
        path = miro/Path(meta['path']).name
        require(sha(path)==meta['sha256'],'MiroMind digest mismatch')
        i = 0
        for batch in pq.ParquetFile(path).iter_batches(columns=['question','response'],batch_size=512):
            for row in batch.to_pylist():
                trace = parts(row['response'])
                hits = answers.get(key('',*trace)) if trace else None
                if hits:
                    text = row['question']
                    q = digest(text)
                    body = digest(text.removeprefix('Return your final response within \\boxed{}. '))
                    category = 'response_only'
                    if any(h[2]==q for h in hits):
                        category = 'complete_pair'
                    elif any(h[2]==body for h in hits):
                        category = 'complete_problem_after_instruction'
                    counts[category] += 1
                    found.append([file_id,i,category,[h[:2] for h in hits]])
                i += 1
        require(i==meta['rows'],'MiroMind coverage mismatch')
    dst = HERE/'miromind-openthoughts-answers.json.gz'
    temp = dst.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(dict(files=files,native_sha256=sha(HERE/native),source_sha256=sha(HERE/source),
                                  counts=counts,matches=found)))
    temp.replace(dst)
    print(counts)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
