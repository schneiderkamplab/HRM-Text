"""Verify the complete seed catalogue against pinned publisher and row-replay receipts."""
import json
from pathlib import Path
import sqlite3
import sys

from build import HERE, load, require, sha


def main(database):
    manifest = HERE / 'synth-publisher-manifest.json'
    files = load(manifest)['files']
    with sqlite3.connect(f'{database.resolve().as_uri()}?mode=ro', uri=True) as db:
        db.execute('BEGIN')
        shards = list(db.execute('SELECT shard, sha, rows FROM shards ORDER BY shard'))
        require(len(files) == len(shards) == 500, 'incomplete catalogue')
        for n, digest, rows in shards:
            receipt = load(HERE / f'synth-{n:03d}.json')
            require(digest == files[f'synth_{n:03d}.parquet'] == receipt['source_sha256']
                    and rows == receipt['upstream_rows'], 'publisher binding mismatch')
        invalid = db.execute('''SELECT count(*) FROM seeds LEFT JOIN shards ON seeds.shard=shards.shard
                                WHERE shards.shard IS NULL OR publisher_row < 0 OR publisher_row >= rows
                                OR length(digest) != 32 OR url IS NULL OR url = '' ''').fetchone()[0]
        require(invalid == 0, 'invalid seed reference')
        multiplicity = dict(db.execute('''SELECT n, count(*) FROM
            (SELECT digest, count(DISTINCT url) AS n FROM seeds GROUP BY digest) GROUP BY n'''))
        labels = dict(db.execute('SELECT license, count(*) FROM seeds GROUP BY license'))
    print(json.dumps(dict(manifest_sha256=sha(manifest), shards=len(shards),
                          publisher_rows=sum(r[2] for r in shards), seed_license_counts=labels, urls_per_digest=multiplicity), indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
