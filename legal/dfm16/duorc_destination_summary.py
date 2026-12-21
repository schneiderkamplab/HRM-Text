"""Join contemporary destinations, historical film identities, and retained passage counts."""
from collections import Counter, defaultdict
import gzip
import json

import numpy as np

from build import HERE, load, require, sha


def main():
    register = HERE / 'duorc-wikipedia-article-register.jsonl.gz'
    lookup = HERE / 'duorc-wikipedia-page-resolution.json'
    identities = load(HERE / 'duorc-cmu-page-identities.json')
    resolved = load(lookup)
    with gzip.open(register) as stream:
        entries = [json.loads(line) for line in stream]
    pages = resolved['pages']
    require(resolved['register_sha256'] == sha(register) == identities['register_sha256'], 'register changed')
    ids = [row['page_id'] for row in entries]
    history = {row['page_id']: row for row in identities['historical_pages']}
    require(len(ids) == len(set(ids)) and set(ids) == set(history) and
            ids == [row['page_id'] for row in pages], 'inconsistent page coverage')
    passages = defaultdict(Counter)
    receipt = load(HERE / 'duorc-cmu-complete/duorc-cmu.json')
    spans = HERE / 'duorc-cmu-complete/duorc-cmu.npy'
    index = HERE / 'duorc-targets.json'
    require(sha(spans) == receipt['ranges_sha256'] and sha(index) == receipt['duorc_index_sha256'],
            'CMU passage evidence changed')
    records = load(index)['publisher_rows']
    for start, end, record in np.load(spans):
        page = int(records[record][4])
        passages[page].update(cmu_responses=1, cmu_tokens=int(end-start))
    require(passages.keys() <= set(ids), 'CMU page outside register')
    totals = defaultdict(Counter)
    exceptions = []
    for row, page in zip(entries, pages, strict=True):
        status = 'missing' if page['missing'] else 'redirect' if page['redirect'] else 'article'
        require(status == 'missing' or page['namespace'] == 0 and page['revision'] and page['url'],
                'unclassified destination')
        pid = row['page_id']
        counts = Counter({k:v for k,v in row.items() if k.endswith(('_responses','_tokens'))})
        counts.update(passages.get(pid, {}))
        totals[status].update(counts)
        totals[status]['pages'] += 1
        if status != 'article':
            exceptions.append(dict(status=status, historical_identity=history[pid], destination=page,
                                   retained_counts=counts))
    combined = sum(totals.values(), Counter())
    story = load(HERE / 'duorc-all-story-targets.json')
    for origin, key in [('wiki_plot', 'wiki_only'), ('wiki_plot+imdb_plot', 'dual')]:
        for unit in ('responses', 'tokens'):
            require(combined[key+'_'+unit] == story[unit][origin], 'native coverage mismatch')
    require(combined['cmu_responses'] == receipt['responses'] and combined['cmu_tokens'] == receipt['tokens'],
            'CMU coverage mismatch')
    result = dict(register_sha256=sha(register), resolution_sha256=sha(lookup),
                  cmu_ranges_sha256=sha(spans), totals=totals, exceptions=exceptions)
    (HERE / 'duorc-destination-summary.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(totals))


if __name__ == '__main__':
    main()
