"""Join retained PubMedQA article identifiers to NLM's dated PMC identifier table."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
import orjson
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as csv
import pyarrow.parquet as pq

from build import DATA, ROOT, load, require, sha, write_rows


def main(table, output):
    source = next(s for s in load(ROOT/'config/dfm16_decision_sources.json')['sources']
                  if s['repo_id']=='qiaojin/PubMedQA')
    ids = {}
    for entry in source['files']:
        path = Path(source['local_snapshot'])/entry['path']
        require(sha(path)==entry['sha256'],'acquisition digest mismatch')
        ids[entry['path']] = pq.read_table(path,columns=['pubid'])['pubid'].to_pylist()
    folder = DATA/'dfm16/decisions-v1'/source['name']
    counts, tokens = Counter(), Counter()
    for path in sorted((folder/'input/direct').glob('*.jsonl')):
        native = folder/'tokenized/direct'/path.name
        sizes = np.load(native/'inst_len.npy') + np.load(native/'resp_len.npy')
        with path.open('rb') as stream:
            for line,size in zip(stream,sizes,strict=True):
                prov = orjson.loads(line)['provenance']
                pmid = ids[prov['source_file']][prov['source_row']]
                counts[pmid] += 1
                tokens[pmid] += int(size)
    matches = {}
    opts = csv.ConvertOptions(include_columns=['PMID','PMCID','DOI','Release Date'],
                              column_types={k:'string' for k in ['PMID','PMCID','DOI','Release Date']})
    lookup = pa.array([str(k) for k in counts])
    for batch in csv.open_csv(str(table),convert_options=opts):
        rows = batch.filter(pc.is_in(batch['PMID'],value_set=lookup)).to_pylist()
        for row in rows:
            matches.setdefault(int(row['PMID']),[]).append(row)
    target=output/'pubmedqa-pmc-ids.jsonl.gz'
    write_rows(target,(dict(pmid=k,retained_rows=counts[k],retained_tokens=tokens[k],records=v)
                       for k,v in sorted(matches.items())))
    print(json.dumps(dict(source='https://ftp.ncbi.nlm.nih.gov/pub/pmc/PMC-ids.csv.gz',
                          snapshot_date='2026-12-05',source_sha256=sha(table),matches_sha256=sha(target),
                          retained_pmids=len(counts),matched_pmids=len(matches),
                          matched_rows=sum(counts[k] for k in matches),matched_tokens=sum(tokens[k] for k in matches)),
                     indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('table',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    main(args.table,args.output)
