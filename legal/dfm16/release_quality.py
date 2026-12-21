"""Reconcile native quality decisions against prepared targets and acceptance journals."""
import hashlib
import json
import sqlite3
from collections import Counter
from pathlib import Path

import orjson

from build import HERE, RELEASE, ROOT, load, require, sha


def target(row):
    fields = [row['messages'],row['tools'],row['target_message_index'],row['audit']['audit_id']]
    return hashlib.sha256(orjson.dumps(fields,option=orjson.OPT_SORT_KEYS)).digest()


def checked_rows(path, expected):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for line in stream:
            digest.update(line)
            yield orjson.loads(line)
    require(digest.hexdigest()==expected, f'changed input {path}')


def main():
    candidates = {}
    manifests = {}
    for group in ('main','dyna'):
        manifest = RELEASE/(group+'-prepared.json')
        manifests[group] = sha(manifest)
        for rec in load(manifest)['reports']:
            path = Path(rec['audit_receipt'])
            require(sha(path)==rec['audit_receipt_sha256'],'changed review receipt')
            receipt = load(path)
            accepted = {v['audit_id']:(v['policy'],v['attempt']) for v in
                        checked_rows(path.with_name('results.jsonl'),receipt['results_sha256'])
                        if v['status']=='reviewed' and (v.get('review') or {}).get('decision')=='accept'}
            for row in checked_rows(rec['path'],rec['sha256']):
                a = row['audit']
                require(a['decision']=='accept' and a['model']==receipt['model'] and
                        a['input_sha256']==receipt['input_sha256'] and
                        a['results_sha256']==receipt['results_sha256'] and
                        accepted[a['audit_id']]==(a['policy'],a['attempt']), 'independent vote mismatch')
                require(row['id'] not in candidates, 'duplicate prepared ID')
                candidates[row['id']] = (group,target(row))
    primary = RELEASE/'primary-accepts.sqlite'
    digest = sha(primary)
    require(digest==load(RELEASE/'primary-accepts.json')['database_sha256'],'primary index changed')
    examples = HERE/'example-receipt.json'
    receipt = load(examples)
    shards = []
    with sqlite3.connect(primary.as_uri()+'?mode=ro',uri=True) as db:
        for shard in receipt['shards']:
            counts = Counter()
            for row in checked_rows(ROOT/shard['source'],shard['sha256']):
                key = row['id']
                if key not in candidates:
                    counts['other_review_path'] += 1
                    continue
                group,expected = candidates[key]
                require(target(row)==expected and 0<row['native_tokens']<=4096,'native target mismatch')
                if group=='main':
                    a = row['audit']['primary_review']
                    vote = db.execute('select receipt,journal from accepts join receipts using(receipt) where id=?',(key,)).fetchone()
                    require(a['decision']=='accept' and (a['receipt_sha256'],a['results_sha256'])==vote,
                            'primary vote mismatch')
                counts[group] += 1
            require(sum(counts.values())==shard['rows'],'row count mismatch')
            shards.append(dict(directory=shard['directory'],counts=counts))
    print(json.dumps(dict(backing=receipt['backing'],example_receipt_sha256=sha(examples),
                          primary_sha256=digest,prepared=manifests,shards=shards),separators=(',',':')))


if __name__ == '__main__':
    main()
