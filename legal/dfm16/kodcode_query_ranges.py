"""Reconcile KodCode publisher matches to their physical input and answer spans."""
from build import HERE
from logics_query_ranges import write_ranges
from miromind_query_origins import read
from ultradata_kodcode import LABEL


if __name__=='__main__':
    source = 'ultradata-kodcode.json.gz'
    native = read(source)
    inputs = [(s['directory'],[(i,'matched' if groups else 'unmatched') for i,groups in s['matches']])
              for s in native['shards']]
    write_ranges(inputs,source,'kodcode-sft-editions.json',LABEL,118597603,HERE/'kodcode-query-ranges.json.gz')
