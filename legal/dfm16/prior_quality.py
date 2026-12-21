"""Join native targets to reviewed conversations, preserving exact assistant prefixes."""
import hashlib
import json
from collections import Counter

import orjson

from build import DATA, HERE, ROOT, label, load, require, sha
from release_quality import checked_rows


def signature(messages,tools,index):
    return hashlib.sha256(orjson.dumps([messages,tools,index],option=orjson.OPT_SORT_KEYS)).digest()


def main():
    dyna = DATA/'dfm16/dyna-refresh-v2-20261130'
    legacy = ROOT/'logs/dfm16/dyna-audit-sample-20261027'
    sources = [('instructions',dyna/'novel-audit-inputs',dyna/'audit'),
               ('legacy',legacy/'inputs',legacy/'audit')]
    for name in ('Sprotin_parallel','fo_en_synthetic'):
        folder = DATA/'dfm16/faroese-parallel-v1'/name/'inputs'
        sources.append(('faroese',folder,folder/'audit'))
    accepted = {}
    manifests = {}
    receipts = hashlib.sha256()
    for kind,folder,audit in sources:
        manifest = folder/'manifest.json'
        manifests[label(manifest)] = sha(manifest)
        for chunk in load(manifest)['chunks']:
            path = audit/chunk['job_id']/'receipt.json'
            receipts.update(bytes.fromhex(sha(path)))
            receipt = load(path)
            require(receipt['input_sha256']==chunk['sha256'] and
                    receipt['model']=='google/gemma-4-26B-A4B-it','review scope mismatch')
            votes = {r['audit_id'] for r in checked_rows(path.with_name('results.jsonl'),receipt['results_sha256'])
                     if r['status']=='reviewed' and (r.get('review') or {}).get('decision')=='accept'}
            for row in checked_rows(folder/chunk['input'],chunk['sha256']):
                if row['audit_id'] not in votes:
                    continue
                votes.remove(row['audit_id'])
                messages = row['messages']
                indices = row.get('eligible_target_message_indices',[len(messages)-1])
                for i in indices:
                    require(messages[i]['role']=='assistant','invalid accepted target')
                    key = f"{kind}:{row['audit_id']}:{i}"
                    value = signature(messages[:i+1],row.get('tools') or [],i)
                    require(key not in accepted or accepted[key]==value,'ambiguous accepted ID')
                    accepted[key] = value
            require(not votes,'unmatched accepted vote')
    previous = load(HERE/'release-quality.json')
    prior = {s['directory'] for s in previous['shards'] if s['counts'].get('other_review_path')}
    shards = []
    for shard in load(HERE/'example-receipt.json')['shards']:
        if shard['directory'] not in prior:
            continue
        counts = Counter()
        for row in checked_rows(ROOT/shard['source'],shard['sha256']):
            key = row['id']
            require(accepted[key]==signature(row['messages'],row['tools'],row['target_message_index'])
                    and 0<row['native_tokens']<=4096,'native target mismatch')
            counts[key.split(':',1)[0]] += 1
        require(sum(counts.values())==shard['rows'],'row count mismatch')
        shards.append(dict(directory=shard['directory'],counts=counts))
    print(json.dumps(dict(backing=previous['backing'],example_receipt_sha256=previous['example_receipt_sha256'],
                          manifests=manifests,ordered_review_receipts_sha256=receipts.hexdigest(),
                          shards=shards),separators=(',',':')))


if __name__ == '__main__':
    main()
