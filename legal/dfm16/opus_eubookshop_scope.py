"""Resolve bilingual commercial-exception imprints to native examples and token intervals."""
import argparse
import gzip

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha


def main(imprints, output):
    origins = HERE / 'opus-document-origins.json.gz'
    physical = HERE / 'opus-physical-sources.json'
    acquisition = HERE / 'opus-acquisition-check.json'
    source = orjson.loads(gzip.open(origins).read())
    require(source['physical_sha256'] == sha(physical) and source['acquisition_sha256'] == sha(acquisition),
            'physical evidence changed')
    docs = source['corpora']['EUbookshop']
    evidence = load(imprints)
    if 'parent_sha256' in evidence:
        parent = HERE / 'opus-eubookshop-additional-imprints.json'
        require(evidence['parent_sha256'] == sha(parent) and
                evidence['archive_sha256'] == docs['release_sha256'], 'context evidence differs')
        selected = {int(doc) for doc,v in evidence['documents'].items() if v['danish_finding']=='commercial_exception'}
    else:
        require(evidence['release_sha256'] == docs['release_sha256'], 'release differs')
        selected = {int(doc) for doc,v in evidence['documents'].items()
                    if v['imprints'] and all(r['danish_exception_matched'] for r in v['imprints'])}
    starts, ids = np.asarray(docs['release_row_runs']).T
    locators = load(physical)['locators']
    legacy = locators['opus__opus_da_en.parquet']
    first, = [r[0] // 2 for r in legacy['runs'] if r[2] == 'EUbookshop']
    skips = np.asarray(load(acquisition)['skipped_raw_rows'])
    raw_first = first + np.searchsorted(skips - np.arange(len(skips)), first, side='right')
    pairs = legacy['rows_by_corpus']['EUbookshop'] // 2
    require(pairs == load(HERE / 'opus-source-summary.json')['sources']['EUbookshop']['acquired_pairs']
            and not np.any((skips >= raw_first) & (skips < raw_first + pairs)), 'noncontiguous source')
    totals = {}
    ranges = []
    for loc, record in locators.items():
        family, filename = loc.split('__', 1)
        root = DATA / 'tokenized_dfm11' / loc
        inst, resp = (np.load(root / (key + '.npy'), mmap_mode='r') for key in ('inst_len', 'resp_len'))
        counts, weights = totals.setdefault(family, (np.zeros(len(ids), dtype=np.int64),
                                                     np.zeros(len(ids), dtype=np.int64)))
        for run, nxt in zip(record['runs'], [*record['runs'][1:], [record['rows'], record['end'], None]], strict=True):
            a, offset, corpus = run
            if corpus != 'EUbookshop':
                continue
            b = nxt[0]
            if family == 'opus':
                coords = np.arange(a, b) // 2 - first
            else:
                col = pq.read_table(DATA / 'converted_sources' / family / filename, columns=['source_row']).column(0)
                coords = col.slice(a, b-a).to_numpy() - raw_first
            require(np.all((coords >= 0) & (coords < pairs)), 'row outside source')
            subjects = ids[np.searchsorted(starts, coords, side='right') - 1]
            bounds = np.r_[0, np.flatnonzero(np.diff(subjects)) + 1, len(coords)]
            edges = np.r_[offset, offset + np.cumsum(inst[a:b] + resp[a:b], dtype=np.int64)]
            require(edges[-1] == nxt[1], 'physical run length differs')
            for left, right in zip(bounds[:-1], bounds[1:]):
                doc = int(subjects[left])
                counts[doc] += right-left
                weights[doc] += edges[right]-edges[left]
                if doc in selected:
                    ranges.append([loc, doc, int(a+left), int(a+right), int(edges[left]), int(edges[right])])
    for family, (counts, weights) in totals.items():
        expected = docs['physical_by_document'][family]
        require(counts.tolist() == expected['rows'] and weights.tolist() == expected['tokens'], 'document totals differ')
    ranges.sort(key=lambda r:r[4])
    require(all(a[5] <= b[4] for a,b in zip(ranges,ranges[1:])), 'overlapping ranges')
    report = dict(origins_sha256=sha(origins), imprints_sha256=sha(imprints),
                  columns=['locator','document','first_example','end_example','first_token','end_token'],
                  ranges=ranges, examples=sum(r[3]-r[2] for r in ranges), tokens=sum(r[5]-r[4] for r in ranges))
    with output.open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as out:
            out.write(orjson.dumps(report))
    print(len(selected), len(ranges), report['examples'], report['tokens'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--reviewed', action='store_true', help='map commercial exceptions from the individual Danish review')
    group.add_argument('--additional', action='store_true', help='map the supplementary imprint register')
    args = parser.parse_args()
    if args.reviewed:
        main(HERE / 'opus-eubookshop-danish-notice-context.json', HERE / 'opus-eubookshop-reviewed-scope.json.gz')
    elif args.additional:
        main(HERE / 'opus-eubookshop-additional-imprints.json', HERE / 'opus-eubookshop-additional-scope.json.gz')
    else:
        main(HERE / 'opus-eubookshop-commercial-exceptions.json', HERE / 'opus-eubookshop-bilingual-scope.json.gz')
