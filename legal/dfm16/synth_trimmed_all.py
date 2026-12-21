"""Resolve residual native rows in each verified SYNTH retrieval shard."""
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
    retrieval=HERE/(stem+'-retrieval.json')
    out=HERE/(stem+'-trimmed.json')
    parent=sha(retrieval)
    if out.exists() and load(out)['retrieval_sha256']==parent:
        return
    result=json.loads(subprocess.check_output([sys.executable,str(HERE/'synth_trimmed.py'),str(cache),str(number)],
                      env=dict(os.environ,OPENBLAS_NUM_THREADS='1',RAYON_NUM_THREADS='1')))
    meta=load(retrieval)
    residual=meta['scanned']-meta['counts'].get('matched_rows',0)
    require(residual>=len(result['matches']),'unexpected residual count')
    result.update(retrieval_sha256=parent,unmatched=residual-len(result['matches']))
    out.with_suffix('.partial').write_text(json.dumps(result,indent=2)+'\n')
    out.with_suffix('.partial').replace(out)
    print(number,len(result['matches']),result['unmatched'],flush=True)


def main(cache):
    done=set()
    with ThreadPoolExecutor(max_workers=3) as pool:
        while len(done)<500:
            ready=[i for i in range(1,501) if i not in done and (HERE/f'synth-{i:03d}-retrieval.json').exists()]
            if ready:
                list(pool.map(lambda n:run(n,cache),ready))
                done.update(ready)
            else:
                time.sleep(10)


if __name__=='__main__':
    main(Path(sys.argv[1]))
