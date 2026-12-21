"""Index primary acceptance receipts by the identity passed to the independent judge."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sqlite3

from dfm12.io import file_hash, load, rows, write_json
from scripts.prepare_dfm16_reviewed_release import BASE, MAIN, RELEASE


def verified_accepts(job):
    campaign, path, sha = job
    receipt = load(path)
    journal = path.with_name('results.jsonl')
    assert file_hash(path) == sha and file_hash(journal) == receipt['results_sha256']
    assert receipt['model'] == 'google/gemma-4-26B-A4B-it'
    accepts = [campaign+':'+r['audit_id'] for r in rows(journal)
               if (r.get('review') or {}).get('decision') == 'accept']
    return sha, accepts, receipt['results_sha256']


def main():
    database = RELEASE/'primary-accepts.sqlite'
    temporary = database.with_suffix('.building')
    temporary.unlink(missing_ok=True)
    jobs = []
    plan = load(MAIN/'preparation.json')
    for campaign in plan['counts']:
        if campaign == 'atlas':
            atlas = BASE/'atlas/full-dolci-eu-with-fo-nn'
            assert file_hash(atlas/'manifest.json') == plan['atlas_primary_manifest']
            root = (atlas/'accepted/verified-input/audit').resolve(strict=True)
            for c in load(atlas/'manifest.json')['chunks']:
                path = root/c['job_id']/'receipt.json'
                assert load(path)['input_sha256'] == c['sha256']
                jobs.append((campaign,path,file_hash(path)))
        else:
            pins = load(MAIN/'staged'/campaign/'preparation.json')['primary_receipts']
            jobs.extend((campaign,Path(p['path']),p['sha256']) for p in pins)
    assert {sha for campaign,_,sha in jobs if campaign!='atlas'} == {p['sha256'] for p in plan['primary_receipts']}
    with sqlite3.connect(temporary) as db, ProcessPoolExecutor(32) as pool:
        db.execute('create table accepts(id text primary key, receipt text not null) without rowid')
        db.execute('create table receipts(receipt text primary key, journal text not null) without rowid')
        for sha, accepts, journal in pool.map(verified_accepts,jobs,chunksize=4):
            db.execute('insert into receipts values(?,?)',(sha,journal))
            db.executemany('insert into accepts values(?,?)',((key,sha) for key in accepts))
        count = db.execute('select count(*) from accepts').fetchone()[0]
    temporary.replace(database)
    write_json(RELEASE/'primary-accepts.json',dict(receipts=len(jobs),indexed_accepts=count,
               database_sha256=file_hash(database),preparation_sha256=file_hash(MAIN/'preparation.json')))


if __name__ == '__main__':
    main()
