"""Find archived section bodies when the complete publisher seed did not match."""
from collections import Counter, defaultdict
import gzip
from pathlib import Path
import sys

import orjson

from build import HERE, require, sha
from synth_retrieval_sources import digest
from synth_wikipedia_section_matches import section_texts


def main(seeds, cache):
    ranges = HERE / 'synth-wikipedia-unmatched-ranges.jsonl.gz'
    coverage = defaultdict(Counter)
    with gzip.open(ranges) as stream:
        for record in map(orjson.loads, stream):
            scope = coverage[record['url'], record['source_text_sha256']]
            scope['blocks'] += 1
            scope['tokens'] += record['end'] - record['start']
    targets = defaultdict(lambda: defaultdict(list))
    found_seeds = set()
    with seeds.open('rb') as stream:
        for url, key, text in map(orjson.loads, stream):
            require(digest(text).hex() == key, 'publisher digest mismatch')
            found_seeds.add((url, key))
            heading, separator, body = text.strip().partition('\n\n')
            if separator and body and '\n' not in heading:
                targets[url][body].append((key, heading))
    require(found_seeds == coverage.keys(), 'incomplete publisher seeds')
    found = defaultdict(list)
    for member in sorted(cache.glob('*.jsonl.gz')):
        with gzip.open(member) as stream:
            for page in map(orjson.loads, stream):
                url = page['url']
                if url not in targets:
                    continue
                for section, mode, text in section_texts(page):
                    if mode != 'paragraphs':
                        continue
                    for key, heading in targets[url].get(text, []):
                        found[url, key].append([page['version']['identifier'], section, heading])
    rows = [dict(url=u, seed_sha256=k, witnesses=w, **coverage[u, k]) for (u, k), w in sorted(found.items())]
    totals = sum((coverage[k] for k in found), Counter())
    result = dict(ranges_sha256=sha(ranges), comparator='Complete archived section body equals publisher seed after removal of its first heading and blank line.', totals=totals, rows=rows)
    (HERE / 'synth-wikipedia-unmatched-body-witnesses.json').write_bytes(orjson.dumps(result, option=orjson.OPT_INDENT_2))
    print(len(rows), totals)


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
