"""Attribute retrieval blocks for every shard using the completed 500-shard seed catalogue."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from pathlib import Path
import sqlite3
import time

from build import HERE, load, require, sha
from synth_cross_shard import main as match


def ready(database):
    with sqlite3.connect(f'{database.resolve().as_uri()}?mode=ro',uri=True) as db:
        return db.execute('SELECT count(*) FROM shards').fetchone()[0]==500


def run(args):
    n,cache,database,output=args
    stem=f'synth-{n:03d}'
    path=cache/f'synth_{n:03d}.parquet'
    if n==1 and not path.exists():
        path=Path('/var/tmp/dfm16-pleias-synth-001.parquet')
    for listed in (False,True):
        kind='listed-candidates' if listed else 'cross-sources'
        receipt=output/(stem+'-'+kind+'.json')
        index=receipt.with_suffix('.jsonl.gz')
        if receipt.exists():
            r=load(receipt)
            if len(r['publisher_blobs'])==500 and sha(index)==r['records_sha256']:
                continue
        temp=receipt.with_suffix('.partial')
        with temp.open('w') as stream,redirect_stdout(stream):
            match(path,database,n,listed,output)
        require(len(load(temp)['publisher_blobs'])==500,'partial catalogue')
        temp.replace(receipt)
    return n


def main(cache,database,output,follow):
    output.mkdir(exist_ok=True,parents=True)
    while not ready(database) or not all((HERE/f'synth-{n:03d}-retrieval.json').exists() for n in range(1,501)):
        if not follow:
            raise ValueError('full publisher catalogue and all retrieval receipts are required')
        time.sleep(20)
    with ProcessPoolExecutor(max_workers=3) as pool:
        for n in pool.map(run,((n,cache,database,output) for n in range(1,501))):
            print(n,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for arg in ('cache','database','output'):
        parser.add_argument(arg,type=Path)
    parser.add_argument('--follow',action='store_true')
    args=parser.parse_args()
    main(args.cache,args.database,args.output,args.follow)
