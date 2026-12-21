"""Build a resumable full-text digest catalogue from verified publisher SYNTH shards."""
import argparse
from pathlib import Path
import sqlite3
import time

import pyarrow.parquet as pq

from build import HERE, load, require, sha
from synth_retrieval_sources import digest


def add(db,number,path,blob):
    require(sha(path)==blob,'publisher hash mismatch')
    source=pq.ParquetFile(path)
    i=0
    with db:
        for batch in source.iter_batches(batch_size=4096,columns=['query_seed_text','query_seed_url','seed_license']):
            entries=[]
            for row in batch.to_pylist():
                if row['query_seed_text'] and row['query_seed_url']:
                    entries.append((digest(row['query_seed_text']),row['query_seed_url'],row['seed_license'] or '',number,i))
                i+=1
            db.executemany('INSERT OR IGNORE INTO seeds VALUES (?,?,?,?,?)',entries)
        require(i==source.metadata.num_rows,'incomplete publisher scan')
        db.execute('INSERT INTO shards VALUES (?,?,?)',(number,blob,i))
    print(number,i,flush=True)


def main(cache,database,follow):
    db=sqlite3.connect(database)
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('CREATE TABLE IF NOT EXISTS seeds (digest BLOB, url TEXT, license TEXT, shard INTEGER, publisher_row INTEGER, PRIMARY KEY(digest,url,license)) WITHOUT ROWID')
    db.execute('CREATE TABLE IF NOT EXISTS shards (shard INTEGER PRIMARY KEY, sha TEXT, rows INTEGER)')
    while True:
        done=dict(db.execute('SELECT shard,sha FROM shards'))
        progress=False
        for n in range(1,501):
            receipt=HERE/f'synth-{n:03d}.json'
            if not receipt.exists():
                continue
            blob=load(receipt)['source_sha256']
            if n in done:
                require(done[n]==blob,'previously indexed publisher shard changed')
                continue
            path=cache/f'synth_{n:03d}.parquet'
            if n==1 and not path.exists():
                path=Path('/var/tmp/dfm16-pleias-synth-001.parquet')
            if path.exists():
                add(db,n,path,blob)
                progress=True
        if not follow or db.execute('SELECT count(*) FROM shards').fetchone()[0]==500:
            break
        if not progress:
            time.sleep(10)
    db.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('cache',type=Path)
    parser.add_argument('database',type=Path)
    parser.add_argument('--follow',action='store_true')
    args=parser.parse_args()
    main(args.cache,args.database,args.follow)
