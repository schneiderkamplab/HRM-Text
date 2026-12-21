"""Verify retained OpenScience questions, reasoning, and answers against the pinned Parquet."""
import hashlib
import json
from contextlib import ExitStack
from pathlib import Path

import orjson
import pyarrow.parquet as pq

from build import DATA, ROOT, load, require, sha


def main():
    source = next(r for r in load(ROOT/'config/dfm16_decision_sources.json')['sources']
                  if r['repo_id']=='nvidia/OpenScienceReasoning-2')
    file, = source['files']
    raw = Path(source['local_snapshot'])/file['path']
    require(sha(raw)==file['sha256']==file['lfs_sha256'],'upstream payload changed')
    directory = DATA/'dfm16/decisions-v1'/source['name']
    conversion = load(directory/'conversion.json')
    rejected = {r['row'] for line in (directory/'rejected.jsonl').read_bytes().splitlines()
                if (r:=orjson.loads(line))['reason']=='duplicate_in_additions'}
    paths = sorted((directory/'input/thinking').glob('*.jsonl'))
    count = scanned = 0
    with ExitStack() as stack:
        streams = [stack.enter_context(p.open('rb')) for p in paths]
        for batch in pq.ParquetFile(raw).iter_batches(batch_size=256,columns=['input','output']):
            for row in batch.to_pylist():
                index = scanned
                scanned += 1
                if index in rejected:
                    continue
                stored = orjson.loads(streams[count%len(paths)].readline())
                prov = stored['provenance']
                require((prov['repo_id'],prov['revision'],prov['source_file_sha256'],prov['source_row'],
                         prov['source_license'])==(source['repo_id'],source['revision'],file['sha256'],
                         index,'cc-by-4.0'),'source identity mismatch')
                trace, closing, answer = row['output'].strip().partition('</think>')
                require(trace.startswith('<think>') and closing,'unexpected source output format')
                require(stored['messages']==[dict(role='user',content=row['input'].strip()),
                        dict(role='assistant',reasoning_content=trace[7:].strip(),content=answer.strip())],
                        'retained messages mismatch')
                count += 1
        require(all(not stream.read(1) for stream in streams),'unmatched converted examples')
    require(scanned==conversion['counts']['source_rows'] and count==conversion['counts']['thinking']
            and len(rejected)==scanned-count,'incomplete row reconciliation')
    print(json.dumps(dict(repo=source['repo_id'],revision=source['revision'],parquet_sha256=file['sha256'],
                          conversion_sha256=sha(directory/'conversion.json'),source_rows=scanned,
                          matched_rows=count,duplicate_rows_omitted=len(rejected),shards=len(paths)),indent=2))


if __name__=='__main__':
    main()
