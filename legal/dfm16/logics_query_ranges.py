"""Reconcile confirmed and unresolved Logics inputs to their parent physical intervals."""
import gzip

import orjson

from build import HERE, load, require, sha
from cascade_source_ranges import locate_inputs
from miromind_query_origins import read
from ultradata_logics import LABEL


def coalesce(spans):
    result = []
    for a,b in sorted(spans):
        require(not result or result[-1][1]<=a,'overlapping physical ranges')
        if result and result[-1][1]==a:
            result[-1][1] = b
        else:
            result.append([a,b])
    return result


def main():
    source = 'ultradata-logics.json.gz'
    native = read(source)
    inputs = []
    for shard in native['shards']:
        labels = []
        for i,groups,refs in shard['matches']:
            labels.append((i,'matched' if groups else 'unmatched'))
        inputs.append((shard['directory'],labels))
    write_ranges(inputs,source,'ultradata-logics-reference.json',LABEL,255525437,HERE/'logics-query-ranges.json.gz')


def write_ranges(inputs,source,reference,label,expected_tokens,dst):
    ranges,total,omitted = locate_inputs(inputs)
    parent = 'ultradata-source-ranges.json.gz'
    spans = [(a,b) for a,b,name in read(parent)['ranges'] if name==label]
    require(coalesce(spans)==coalesce([(a,b) for a,b,_ in ranges]),'parent interval mismatch')
    require(sum(total.values())==expected_tokens,'token coverage changed')
    out = dict(backing=load(HERE/'inventory/receipt.json')['backing'],source_sha256=sha(HERE/source),
               reference_sha256=sha(HERE/reference),parent_sha256=sha(HERE/parent),
               tokens=total,omitted_tokens=omitted,locators=[loc for loc,_ in inputs],
               target_ranges=sorted([a,b] for a,b,g in ranges if g=='matched'),ranges=coalesce([(a,b) for a,b,g in ranges if g=='matched']))
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(out))
    tmp.replace(dst)
    print(total,len(out['ranges']))


if __name__=='__main__':
    main()
