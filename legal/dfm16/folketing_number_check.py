"""Count date-valid Danish personal-number patterns and nearby labels without retaining the numbers."""
from collections import Counter
import datetime
import gzip
import re

import orjson
import pyarrow.compute as pc
import pyarrow.parquet as pq

from build import HERE, ROOT, load, require, sha


def main():
    source = ROOT/load(ROOT/load(HERE/'folketing-evidence.json')['acquisition'])['parquet']
    rx = re.compile(rb'(?<![0-9])([0-9]{6})-([0-9]{4})(?![0-9])')
    label = re.compile(rb'(?i)\b(?:cpr(?:[. -]?(?:nr|nummer))?|personnummer)\b')
    counts = Counter()
    rows = []
    base = 0
    for batch in pq.ParquetFile(source).iter_batches(columns=['indhold'],batch_size=128):
        column = batch.column(0)
        candidates = pc.indices_nonzero(pc.match_substring_regex(column,pattern=r'[0-9]{6}-[0-9]{4}'))
        for index in candidates.to_pylist():
            hits = []
            text = column[index].as_buffer().to_pybytes()
            for match in rx.finditer(text):
                date,serial = match.groups()
                day,month,year = [int(date[i:i+2]) for i in (0,2,4)]
                try:
                    datetime.date(2000+year,month,day)
                except ValueError:
                    continue
                checksum = sum(int(chr(n))*w for n,w in zip(date+serial,(4,3,2,7,6,5,4,3,2,1),strict=True))%11==0
                nearby = bool(label.search(text,max(0,match.start()-64),min(len(text),match.end()+64)))
                hits.append([match.start(),match.end(),checksum,nearby])
                counts.update(date_valid=1,checksum_valid=checksum,label_nearby=nearby,both=checksum and nearby)
            if hits:
                rows.append([base+index,hits])
        base+=len(column)
    controls = load(HERE/'folketing-source-controls.json')
    require(base==controls['documents'] and sha(source)==controls['source_sha256'],'source scope mismatch')
    out = dict(source_sha256=controls['source_sha256'],documents=base,matched_documents=len(rows),counts=counts,rows=rows)
    with (HERE/'folketing-number-candidates.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(out))
    print(len(rows),counts)


if __name__ == '__main__':
    main()
