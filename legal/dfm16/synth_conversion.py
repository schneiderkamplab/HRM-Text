"""Audit available seed attribution fields in every retained Sapient SYNTH shard."""
from collections import Counter
import gzip
import json

import orjson
import pyarrow.compute as pc
import pyarrow.parquet as pq

from build import DATA, HERE, load, require


def main():
    locators = Counter()
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'"locator":"SYNTH__' in line:
                r = orjson.loads(line)
                locators[r['locator']] += r['end']-r['start']
    require(locators,'missing SYNTH ranges')
    root = DATA/'downloads/datasets/sapient_cleaned/data_clustered/SYNTH'
    fields = Counter()
    total_conditions = Counter()
    shards = {}
    for locator,tokens in sorted(locators.items()):
        name = locator.removeprefix('SYNTH__')
        table = pq.ParquetFile(root/name)
        rows = table.metadata.num_rows
        fields[tuple(table.schema_arrow.names)] += rows
        counts = Counter()
        for batch in table.iter_batches(columns=['condition']):
            for item in pc.value_counts(batch.column(0)).to_pylist():
                counts[item['values']] += item['counts']
        require(sum(counts.values())==rows,'condition count mismatch')
        total_conditions.update(counts)
        shards[name] = dict(rows=rows,stored_tokens=tokens,conditions=counts)
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],shard_count=len(shards),
                          rows=sum(fields.values()),stored_tokens=sum(locators.values()),
                          schemas=[dict(fields=k,rows=v) for k,v in fields.items()],
                          conditions=total_conditions,shards=shards),indent=2))


if __name__=='__main__':
    main()
