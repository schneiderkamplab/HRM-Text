"""Find complete SWE-bench development statements in repaired native first user turns."""
from collections import defaultdict
import argparse
import json
from pathlib import Path

import pyarrow.parquet as pq

from build import BACK, HERE, load, require, sha
from terminal_swe_native import scan


def main(directory,repair=True,split="dev"):
    sources=load(HERE/'terminal-swe-source-matches.json')['publisher_files']
    spec=next(r for r in sources if r['name'].startswith('SWE-bench_'+split+'-'))
    p=directory/spec['name']
    require(sha(p)==spec['sha256'],'development source changed')
    texts=defaultdict(list)
    for row in pq.read_table(p,columns=['instance_id','problem_statement']).to_pylist():
        texts[' '.join(row['problem_statement'].split())].append((spec['name'],row['instance_id']))
    counts,scanned,out=scan(texts,'terminal-swe-'+split+('-repair' if repair else '-all'),lambda _:True,repair=repair)
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],publisher_file=spec,scanned=scanned,
                          counts=counts,records_sha256=sha(out)),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--original',action='store_true')
    parser.add_argument('--split',choices=['dev','test'],default='dev')
    args=parser.parse_args()
    main(args.directory,not args.original,args.split)
