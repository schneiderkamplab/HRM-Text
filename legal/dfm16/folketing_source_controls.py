"""Verify the acquired parliamentary delivery and summarize source-declared privacy controls."""
from collections import Counter
import gzip
from hashlib import file_digest
from pathlib import Path
import zipfile

import orjson
import pyarrow.parquet as pq

from build import HERE, ROOT, load, require, sha


def main():
    receipt = load(HERE/'folketing-evidence.json')
    acquisition = ROOT/receipt['acquisition']
    manifest = load(acquisition)
    archive, parquet = [ROOT/manifest[k] for k in ('archive','parquet')]
    digest = sha(parquet)
    with zipfile.ZipFile(archive) as z:
        require(z.namelist()==[parquet.name],'delivery changed')
        with z.open(parquet.name) as member:
            require(file_digest(member,'sha256').hexdigest()==digest,'extracted source differs')
    columns = ['identifikator','skaber','type','pseudonymiseret','pseudonymiseringsmetode']
    register = []
    counts = {k:Counter() for k in columns[1:]}
    for batch in pq.ParquetFile(parquet).iter_batches(columns=columns):
        for row in batch.to_pylist():
            register.append(row['identifikator'])
            for k in counts:
                counts[k][row[k]]+=1
    require(all(register) and len(register)==len(set(register))==manifest['stats']['documents_seen'],'ambiguous document IDs')
    ids = HERE/'folketing-source-document-ids.json.gz'
    with ids.open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(register))
    out = dict(doi=receipt['doi'],acquisition_sha256=sha(acquisition),archive_sha256=sha(archive),
               source_sha256=digest,ids_sha256=sha(ids),documents=len(register),publisher_metadata=counts)
    (HERE/'folketing-source-controls.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2)+b'\n')
    print(len(register),digest)


if __name__ == '__main__':
    main()
