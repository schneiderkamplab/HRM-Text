"""Verify completed native SYNTH indexes and count examples with exact seed passages."""
from collections import Counter
import gzip
import json
from urllib.parse import urlsplit

import orjson

from build import HERE, load, require, sha


def main():
    conversion = load(HERE/'synth-conversion.json')
    totals = Counter()
    licenses = Counter()
    model_rows,model_tokens = Counter(),Counter()
    passage_sources = Counter()
    shards = {}
    for path in sorted(HERE.glob('synth-[0-9][0-9][0-9].json')):
        receipt = load(path)
        if receipt.get('replay_version')!=2:
            continue
        name = receipt['locator'].removeprefix('SYNTH__')
        converted = conversion['shards'][name]
        require(receipt['backing']==conversion['backing'] and receipt['native_rows']==converted['rows'],'shard binding mismatch')
        index = path.with_name(path.stem+'-seed-rows.jsonl.gz')
        require(sha(index)==receipt['records_sha256'],'index digest mismatch')
        counts = Counter()
        last = 0
        with gzip.open(index) as stream:
            for line in stream:
                row = orjson.loads(line)
                start,end = row['start'],row['end']
                require(last<=start<end,'overlapping stored rows')
                last = end
                counts['matched_rows']+=1
                counts['matched_tokens']+=end-start
                licenses[row['seed_license']]+=1
                model_rows[row['model']]+=1
                model_tokens[row['model']]+=end-start
                if row.get('query_seed_witness') or row.get('answer_seed_witness'):
                    url = row['query_seed_url']
                    host = urlsplit(url).hostname if isinstance(url,str) else None
                    passage_sources[host or '(missing host)']+=1
                    counts['rows_with_seed_passage']+=1
                    counts['tokens_in_rows_with_seed_passage']+=end-start
        for key in ('matched_rows','matched_tokens'):
            require(counts[key]==receipt[key],'count mismatch')
        totals.update(counts)
        shards[name] = dict(counts,receipt_sha256=sha(path))
    print(json.dumps(dict(backing=conversion['backing'],shards_verified=len(shards),totals=totals,
                          model_rows=model_rows,model_tokens=model_tokens,seed_labels=licenses,passage_source_hosts=passage_sources,shards=shards),indent=2))


if __name__=='__main__':
    main()
