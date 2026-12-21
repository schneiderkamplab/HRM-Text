"""Reconcile available publisher retrieval prompts and count outstanding native rows."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from build import HERE, load, require, sha


def run(number,cache):
    stem=f'synth-{number:03d}'
    prior=load(HERE/(stem+'.json'))
    out=HERE/(stem+'-retrieval.json')
    index=out.with_suffix('.jsonl.gz')
    if out.exists():
        saved=load(out)
        if saved['prior_matches_sha256']==prior['records_sha256'] and saved['records_sha256']==sha(index):
            return
    path=cache/f'synth_{number:03d}.parquet'
    if number==1 and not path.exists():
        original=Path('/var/tmp/dfm16-pleias-synth-001.parquet')
        if original.exists():
            path=original
    if not path.exists() or sha(path)!=prior['source_sha256']:
        temp=path.with_suffix('.download')
        subprocess.run(['curl','-fsSL','--retry','4','--retry-all-errors','-o',str(temp),prior['source_url']],check=True)
        require(sha(temp)==prior['source_sha256'],'download digest mismatch')
        temp.replace(path)
    result=subprocess.check_output([sys.executable,str(HERE/'synth_retrieval.py'),str(path),str(number)],
                                   env=dict(os.environ,RAYON_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1'))
    report=json.loads(result)
    require(report['scanned']+prior['matched_rows']==prior['native_rows'],'retrieval scan coverage mismatch')
    out.with_suffix('.partial').write_bytes(result)
    out.with_suffix('.partial').replace(out)
    print(number,report['counts'],flush=True)


def main(cache,producer_pid):
    cache.mkdir(parents=True,exist_ok=True)
    done=set()
    with ThreadPoolExecutor(max_workers=4) as pool:
        while len(done)<500:
            ready=[i for i in range(1,501) if i not in done and (HERE/f'synth-{i:03d}.json').exists()]
            if ready:
                list(pool.map(lambda n:run(n,cache),ready))
                done.update(ready)
            elif producer_pid and Path(f'/proc/{producer_pid}/cmdline').exists() and b'synth_replay_all.py' in Path(f'/proc/{producer_pid}/cmdline').read_bytes():
                time.sleep(5)
            else:
                raise RuntimeError(f'missing upstream receipts for {500-len(done)} shards')


if __name__=='__main__':
    main(Path(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else None)
