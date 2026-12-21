"""Summarize every retained Terminal trajectory's provenance metadata by converted shard."""
from collections import Counter
import json
from pathlib import Path

import pyarrow.parquet as pq

from build import DATA, load, sha


def main():
    directory = DATA/'converted_sources/nemotron_terminal_corpus_native'
    manifest = directory/'manifest.json'
    result = {}
    for entry in load(manifest)['files']:
        counts = Counter()
        for batch in pq.ParquetFile(directory/entry['output_file']).iter_batches(columns=['upstream_metadata']):
            for value in batch.column(0).to_pylist():
                row = json.loads(value)
                counts[row.get('model',''),row.get('model_provider',''),row.get('source','')] += 1
        if sum(counts.values()) != entry['rows']:
            raise ValueError(entry['output_file'])
        result[entry['source_file']] = [dict(model=m,provider=p,source=s,trajectories=n)
                                        for (m,p,s),n in sorted(counts.items())]
    print(json.dumps(dict(manifest_sha256=sha(manifest),files=result),indent=2,sort_keys=True))


if __name__ == '__main__':
    main()
