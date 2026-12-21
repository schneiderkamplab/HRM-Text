"""Locate every credited SYNTH interval lacking a historical section match."""
from collections import Counter
import gzip

import orjson

from build import HERE, load, require, sha


def main():
    matches = HERE / 'synth-wikipedia-section-matches.jsonl.gz'
    receipt = load(HERE / 'synth-wikipedia-section-matches.json')
    require(sha(matches) == receipt['matches_sha256'], 'historical matches changed')
    with gzip.open(matches) as stream:
        known = {(r['url'], r['sha256']) for r in map(orjson.loads, stream)}
    catalogue = load(HERE / 'synth-catalogue-summary-500.json')
    target = HERE / 'synth-wikipedia-unmatched-ranges.jsonl.gz'
    temporary = target.with_suffix('.partial')
    counts = Counter()
    with gzip.open(temporary, 'wb') as output:
        for stem, hashes in sorted(catalogue['receipts'].items()):
            for suffix, expected in zip(('cross-sources', 'listed-candidates'), hashes, strict=True):
                path = HERE / 'synth-full-catalogue' / f'{stem}-{suffix}.json'
                data = path.with_suffix('.jsonl.gz')
                require(sha(path) == expected and sha(data) == load(path)['records_sha256'],
                        'publisher ledger changed')
                with gzip.open(data) as stream:
                    for row in map(orjson.loads, stream):
                        key = row['url'], row['source_text_sha256']
                        matched = key in known
                        counts[matched, 'blocks'] += 1
                        counts[matched, 'tokens'] += row['end'] - row['start']
                        if not matched:
                            output.write(orjson.dumps(dict(row, ledger=stem, basis=suffix)) + b'\n')
    require(all(counts[True, field] == receipt[field] for field in ('blocks', 'tokens')),
            'matched totals differ')
    require(counts[False, 'blocks'] == 6488 and counts[False, 'tokens'] == 2160570,
            'unexpected unmatched extent')
    temporary.replace(target)
    print(counts, sha(target), flush=True)


if __name__ == '__main__':
    main()
