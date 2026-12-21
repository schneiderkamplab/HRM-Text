"""Locate author-designated PubMedQA test PMIDs in the frozen DFM16 shards."""
import json
import sys
from pathlib import Path

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA, ROOT, load, require, sha


def main(reference):
    gold = load(reference)
    digest = sha(reference)
    require(digest == '939fe566f09017d13b1ca64d2ddfee0bc2374b366048152997669cccedc44d51', 'reference changed')
    source = next(s for s in load(ROOT/'config/dfm16_decision_sources.json')['sources']
                  if s['repo_id'] == 'qiaojin/PubMedQA')
    matches = {}
    digests = {}
    for file in source['files']:
        name = file['path']
        path = Path(source['local_snapshot'])/name
        digests[name] = sha(path)
        require(digests[name] == file['sha256'], 'source changed')
        for i, row in enumerate(pq.read_table(path, columns=['pubid', 'final_decision']).to_pylist()):
            pmid = str(row['pubid'])
            if pmid in gold:
                matches[name, i] = pmid
                require(row['final_decision'] == gold[pmid], 'source target differs')
    folder = DATA/'dfm16/decisions-v1'/source['name']
    ranges = []
    scanned = 0
    for path in sorted((folder/'input/direct').glob('*.jsonl')):
        native = folder/'tokenized/direct'/path.name
        starts = np.load(native/'inst_start.npy')
        ends = np.load(native/'resp_start.npy') + np.load(native/'resp_len.npy')
        with path.open('rb') as stream:
            for i, (line, start, end) in enumerate(zip(stream, starts, ends, strict=True)):
                row = orjson.loads(line)
                prov = row['provenance']
                require(digests[prov['source_file']] == prov['source_file_sha256'], 'source locator')
                pmid = matches.get((prov['source_file'], prov['source_row']))
                scanned += 1
                if pmid:
                    require(row['messages'][-1]['content'].split('. ', 1)[1] == gold[pmid], 'converted target differs')
                    ranges.append(dict(shard=path.name, example=i, start=int(start), end=int(end), pmid=pmid))
    receipt = dict(reference='https://raw.githubusercontent.com/pubmedqa/pubmedqa/1cbae8e92f72f20c8d3747cbb3bf5bc53554d997/data/test_ground_truth.json',
                   sha256=digest, acquired_file_digests=digests, author_test_ids=len(gold),
                   acquired_matching_rows=len(matches), scanned_examples=scanned,
                   retained_distinct_pmids=len({r['pmid'] for r in ranges}),
                   retained_tokens=sum(r['end']-r['start'] for r in ranges), ranges=ranges)
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
