"""Look up frozen native ranges for registered parliamentary document IDs and retain ambiguous matches."""
import argparse
import gzip

import numpy as np
import orjson

from build import BACK, DATA, HERE, load, require, sha
from pathlib import Path


def main(request, destination):
    names = load(request)
    require(isinstance(names,list) and names and all(isinstance(k,str) and k for k in names),'expected a JSON list of document IDs')
    ids_file = HERE/'folketing-source-document-ids.json.gz'
    coverage_file = HERE/'folketing-acquired-document-coverage.json'
    claims = load(coverage_file)
    require(sha(ids_file)==claims['source_register_sha256'],'register differs')
    ids = orjson.loads(gzip.open(ids_file).read())
    lookup = {name:i for i,name in enumerate(ids)}
    unknown = set(names)-lookup.keys()
    require(not unknown,f'{len(unknown)} input document identifiers are absent from this delivery')
    selected = {lookup[name] for name in names}
    rows = []
    for loc,h in claims['shards'].items():
        p = HERE/'folketing-document-origins'/(loc+'.json')
        require(sha(p)==h,'shard receipt differs')
        report = load(p)
        archive = p.with_suffix('.npz')
        require(sha(archive)==report['index_sha256'],'document index differs')
        with np.load(archive) as f:
            coords = f['document_chunk']
        targets = set(np.flatnonzero(np.isin(coords[:,0],list(selected))).tolist())
        for i,alternatives in report['additional_candidates'].items():
            if any(d in selected for d,_ in alternatives):
                targets.add(int(i))
        a,c,d = [np.load(DATA/'tokenized_dfm11'/loc/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
        for i in sorted(targets):
            candidates = sorted({tuple(coords[i].tolist()),*(tuple(pair) for pair in report['additional_candidates'].get(str(i),()))})
            begin,finish = report['base']+int(a[i]),report['base']+int(c[i])+int(d[i])
            rows.append([begin,finish,loc,i,candidates])
    rows.sort()
    require(all(x[1]<=y[0] for x,y in zip(rows,rows[1:])),'native ranges overlap')
    out = dict(input_sha256=sha(request),source_register_sha256=sha(ids_file),coverage_sha256=sha(coverage_file),
               backing=claims['backing'],document_rows=sorted(selected),native_examples=len(rows),
               tokens=sum(b-a for a,b,*_ in rows),shared_with_other_documents=sum(any(doc not in selected for doc,_ in r[-1]) for r in rows),
               ranges=rows)
    with destination.open('xb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(out))
    print({k:v for k,v in out.items() if k not in ('ranges','document_rows')})


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('document_ids',type=Path)
    args.add_argument('output',type=Path)
    params = args.parse_args()
    main(params.document_ids,params.output)
