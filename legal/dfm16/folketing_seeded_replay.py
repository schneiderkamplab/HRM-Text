"""Reproduce the full seeded user prompt and answer for every acquired parliamentary transformation."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import gzip
import os
from pathlib import Path
import sys
import tempfile

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA,HERE,ROOT,load,require,sha

sys.path.insert(0,str(ROOT/'scripts'))
from prepare_dfm10_folketing_tasks import TASKS,clean_text,rows_for_chunk,split_windows


def message_digest(messages):
    require([m['role'] for m in messages]==['user','assistant'],'unexpected role')
    prompt,answer = [m['content'].encode() for m in messages]
    return sha256(len(prompt).to_bytes(8,'little')+prompt+answer).digest()


def shard_replay(args):
    group,doc_base,parquet,table_path,offset_path,seed,max_chars = args
    source = pq.ParquetFile(parquet)
    offsets = np.load(offset_path,mmap_mode='r')
    fingerprints = np.load(table_path,mmap_mode='r')
    counts = Counter()
    failures = []
    for i,r in enumerate(source.read_row_group(group,columns=['identifikator','indhold']).to_pylist(),doc_base):
        lo,hi = map(int,offsets[i:i+2])
        if lo==hi:
            continue
        chunks = split_windows(clean_text(r['indhold']),max_chars)
        n = 0
        for n,chunk in enumerate(chunks,1):
            pos = lo+n-1
            require(pos<hi,'source window overflow')
            if not np.any(fingerprints[pos].view(np.uint8)):
                continue
            expected = dict(rows_for_chunk(chunk,f"{clean_text(r['identifikator'])}:{n-1}",seed,{}))
            for k,task in enumerate(TASKS):
                recorded = fingerprints[pos,k].tobytes()
                if recorded==bytes(32):
                    continue
                counts[task]+=1
                if task not in expected or message_digest(expected[task]['messages'])!=recorded:
                    failures.append([i,n-1,k])
        require(lo+n==hi,'source window count differs')
    return group,counts,failures


def main():
    os.nice(10)
    inventory = HERE/'folketing-acquired-document-coverage.json'
    roots = load(inventory)
    manifest = load(ROOT/load(HERE/'folketing-evidence.json')['acquisition'])
    source = ROOT/manifest['parquet']
    windows = HERE/'folketing-original-windows.json'
    original = load(windows)
    require(sha(source)==original['source_sha256'],'source changed')
    offset_file = HERE/'folketing-original-windows.npz'
    require(sha(offset_file)==original['index_sha256'],'source window index changed')
    with np.load(offset_file) as table:
        offsets = table['doc_offsets']
    conflicts = set()
    acquired = Counter()
    with tempfile.TemporaryDirectory(prefix='dfm16-folketing-replay-',dir='/var/tmp') as tmp:
        folder = Path(tmp)
        local_offsets = folder/'offsets.npy'
        np.save(local_offsets,offsets)
        table_path = folder/'hashes.npy'
        fingerprints = np.lib.format.open_memmap(table_path,mode='w+',dtype='V32',shape=(int(offsets[-1]),len(TASKS)))
        for loc,digest in roots['shards'].items():
            report_file = HERE/'folketing-document-origins'/(loc+'.json')
            require(sha(report_file)==digest,'acquisition join changed')
            report = load(report_file)
            family,_,filename = loc.split('__')
            repaired = family.startswith('dfm11-')
            task = family.removeprefix('dfm11-')
            k = TASKS.index(task)
            path = DATA/('converted_dfm11_hub' if repaired else 'dfm10_folketing_transform_sources_audited')/family/'data'/filename
            require(sha(path)==report['source_sha256'],'acquired shard changed')
            with gzip.open(path) as f:
                for line in f:
                    r = orjson.loads(line)
                    item = r['metadata'] if repaired else r
                    i = item['metadata']['source_row']
                    j = int(item['source_id'].rsplit(':',1)[1])
                    require(0<=j<offsets[i+1]-offsets[i],'invalid coordinate')
                    pos = offsets[i]+j
                    h = message_digest(r['messages'])
                    prior = fingerprints[pos,k].tobytes()
                    if prior!=bytes(32) and prior!=h:
                        conflicts.add((i,j,k))
                    fingerprints[pos,k] = h
                    acquired[task]+=1
        fingerprints.flush()
        pf = pq.ParquetFile(source)
        base = 0
        calls = []
        for g in range(pf.num_row_groups):
            calls.append((g,base,source,table_path,local_offsets,manifest['seed'],manifest['max_chars']))
            base+=pf.metadata.row_group(g).num_rows
        counts = Counter()
        failures = []
        with ProcessPoolExecutor(max_workers=6) as pool:
            for g,summary,problems in pool.map(shard_replay,calls):
                counts.update(summary)
                failures.extend(problems)
                if (g+1)%100==0:
                    print('Verified row groups',g+1,'of',len(calls),flush=True)
    require(sum(acquired.values())==roots['summary']['acquired'],'acquisition coverage changed')
    out = dict(backing=roots['backing'],original_sha256=sha(windows),acquired_join_sha256=sha(inventory),
               converter_sha256=sha(ROOT/'scripts/prepare_dfm10_folketing_tasks.py'),acquired_rows=acquired,
               compared_task_windows=counts,conflicting_acquired_coordinates=sorted(conflicts),mismatches=failures)
    with gzip.open(HERE/'folketing-seeded-replay.json.gz','wb') as f:
        f.write(orjson.dumps(out))
    print(counts,len(failures),len(conflicts))


if __name__ == '__main__':
    main()
