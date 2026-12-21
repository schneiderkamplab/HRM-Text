"""Find archived Wikipedia witnesses for one SYNTH source-block token."""
import gzip
import re

import orjson

from build import HERE, load, require, sha


def records(path):
    with gzip.open(path) as stream:
        yield from map(orjson.loads, stream)


def historical_witnesses(span, offset, backing):
    matched = re.fullmatch(r'SYNTH__synth_(\d{3})\.parquet', span['locator'])
    if span['stage'] != 'dfm11' or not matched:
        return None
    stem = 'synth-' + matched[1]
    catalogue = load(HERE / 'synth-catalogue-summary-500.json')
    for suffix, expected in zip(('cross-sources', 'listed-candidates'), catalogue['receipts'][stem], strict=True):
        receipt = HERE / 'synth-full-catalogue' / f'{stem}-{suffix}.json'
        meta = load(receipt)
        if meta['backing'] != backing:
            return None
        data = receipt.with_suffix('.jsonl.gz')
        require(sha(receipt) == expected and sha(data) == meta['records_sha256'], 'SYNTH evidence changed')
        for row in records(data):
            if row['start'] <= offset < row['end']:
                return credited(row)
    path = HERE / 'synth-ambiguous-revision-matches-complete.json.gz'
    with gzip.open(path) as stream:
        candidates = orjson.loads(stream.read())
    for row in candidates['rows']:
        if row['shard'] == stem and row['start'] <= offset < row['end']:
            result = dict(row, evidence=path.name)
            if not any(w[1] for w in row['historical_matches']):
                extra = load(HERE / 'synth-ambiguous-eight-body-check.json')
                result['listed_body_witnesses'] = next(r['listed_body_witnesses'] for r in extra['rows']
                                                      if r['start'] == row['start'])
            return result
    return None


def credited(row):
    url, digest = row['url'], row['source_text_sha256']
    files = [('synth-wikipedia-unmatched-body-witnesses.json', 'seed_sha256', 'section body'),
             ('synth-wikipedia-residual-paragraph-witnesses.json', 'digest', 'ordered body paragraphs')]
    for filename, field, scope in files:
        for record in load(HERE / filename)['rows']:
            if record['url'] == url and record[field] == digest:
                witnesses = record['witnesses']
                revisions = ([w[0] for w in witnesses] if scope == 'section body' else
                             [w['revision'] for w in witnesses if 'ordered_body_paths' in w])
                break
        else:
            continue
        break
    else:
        filename = 'synth-wikipedia-section-matches.jsonl.gz'
        scope = 'complete text after trimming outer whitespace'
        record = next(r for r in records(HERE / filename) if r['url'] == url and r['sha256'] == digest)
        revisions = [w[0] for w in record['witnesses']]
    return dict(row, match_scope=scope, evidence=filename,
                revision_permalinks=[f'https://en.wikipedia.org/w/index.php?oldid={r}' for r in sorted(set(revisions))])
