"""Group verified seed passages by publisher source URL and seed license."""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path

import orjson

from build import HERE, load, require, sha


def main(summary_path, output):
    summary = load(summary_path)
    credits = defaultdict(Counter)
    for stem, expected in summary['shard_receipts'].items():
        receipt = HERE / (stem + '-passages.json')
        records = receipt.with_suffix('.jsonl.gz')
        require(sha(receipt) == expected and sha(records) == load(receipt)['records_sha256'],
                'passage evidence changed')
        with gzip.open(records) as stream:
            for row in map(orjson.loads, stream):
                credit = credits[row['source'], row['seed_license']]
                credit['passages'] += 1
                credit['tokens'] += row['end'] - row['start']
    require(sum(c['passages'] for c in credits.values()) == summary['counts']['located'] and
            sum(c['tokens'] for c in credits.values()) == summary['counts']['covering_tokens'] and
            len({url for url, _ in credits}) == summary['source_urls'], 'source totals disagree')
    temporary = output.with_suffix('.partial')
    with temporary.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as writer:
        for (url, label), counts in sorted(credits.items()):
            writer.write(orjson.dumps(dict(source=url, seed_license=label, **counts)) + b'\n')
    temporary.replace(output)
    print(json.dumps(dict(summary_sha256=sha(summary_path), backing=summary['backing'],
                          shards=summary['shards_verified'], source_license_pairs=len(credits),
                          records_sha256=sha(output)), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('summary', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    main(args.summary, args.output)
