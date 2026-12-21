"""Replay the 500 pinned SYNTH publisher blobs with bounded temporary storage."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import requests

from build import HERE, load, require, sha

REV = '0d6813a2966662c39f22f0b9af28a0c1c9f7a437'
SCRATCH = Path('/var/tmp/dfm16-synth-replay')


def process(entry):
    filename = entry['path']
    n = int(filename[6:9])
    digest = entry['lfs']['oid']
    receipt = HERE/f'synth-{n:03d}.json'
    records = HERE/f'synth-{n:03d}-seed-rows.jsonl.gz'
    if receipt.exists():
        r = load(receipt)
        if r.get('replay_version')==2 and r['source_sha256']==digest and sha(records)==r['records_sha256']:
            return
    local = SCRATCH/filename
    if n==1 and Path('/var/tmp/dfm16-pleias-synth-001.parquet').exists():
        local = Path('/var/tmp/dfm16-pleias-synth-001.parquet')
    url = f'https://huggingface.co/datasets/PleIAs/SYNTH/resolve/{REV}/{filename}'
    for attempt in range(4):
        try:
            if not local.exists() or sha(local)!=digest:
                with requests.get(url,stream=True,timeout=(20,120)) as response:
                    response.raise_for_status()
                    with local.open('wb') as f:
                        for chunk in response.iter_content(2**20):
                            f.write(chunk)
            require(sha(local)==digest,'publisher download hash mismatch')
            break
        except (requests.RequestException,ValueError):
            if attempt==3:
                raise
            time.sleep(2**attempt)
    result = subprocess.check_output([sys.executable,str(HERE/'synth_shard_sources.py'),str(local),str(n),digest],
                                     env=dict(os.environ,RAYON_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1'))
    report = dict(json.loads(result),source_url=url,replay_version=2)
    receipt.with_suffix('.partial').write_text(json.dumps(report,indent=2)+'\n')
    receipt.with_suffix('.partial').replace(receipt)
    if local.parent==SCRATCH:
        local.unlink()
    print(n,report['matched_rows'],report['matched_tokens'],flush=True)


def main():
    SCRATCH.mkdir(exist_ok=True)
    response = requests.get(f'https://huggingface.co/api/datasets/PleIAs/SYNTH/tree/{REV}',params={'limit':1000},timeout=30)
    response.raise_for_status()
    entries = [item for item in response.json() if item['path'].endswith('.parquet')]
    require({x['path'] for x in entries}=={f'synth_{n:03d}.parquet' for n in range(1,501)},'publisher tree mismatch')
    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(process,entries))


if __name__=='__main__':
    main()
