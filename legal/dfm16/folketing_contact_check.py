"""Locate residual email-like strings in parliamentary source documents without storing addresses."""
from collections import Counter
import gzip
from pathlib import Path
import re

import orjson
import pyarrow.parquet as pq

from build import HERE, ROOT, load, require, sha


EMAIL = re.compile(rb"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,24}\b")


def main():
    manifest = load(ROOT/load(HERE/'folketing-evidence.json')['acquisition'])
    source = ROOT/manifest['parquet']
    findings = []
    row = 0
    counts = Counter()
    for batch in pq.ParquetFile(source).iter_batches(columns=['indhold'],batch_size=128):
        for cell in batch.column(0):
            buf = cell.as_buffer() if cell.is_valid else None
            if buf is not None:
                text = buf.to_pybytes()
                if b'@' in text:
                    counts['documents_with_at_sign']+=1
                    # Search around each at sign so long passages without an address cost one linear pass.
                    spans = set()
                    for at in re.finditer(b'@',text):
                        start = max(0,at.start()-65)
                        end = min(len(text),at.end()+255)
                        for m in EMAIL.finditer(text,start,end):
                            if m.start()<=at.start()<m.end() and len(m.group().split(b'@')[0])<=64:
                                spans.add(m.span())
                    if spans:
                        findings.append([row,sorted(spans)])
                        counts['documents_with_email_pattern']+=1
                        counts['matches']+=len(spans)
            row+=1
    require(row==manifest['stats']['documents_seen'],'source coverage mismatch')
    dest = HERE/'folketing-contact-candidates.json.gz'
    with dest.open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(dict(source_sha256=sha(source),documents=row,counts=counts,rows=findings)))
    print(row,counts)


if __name__ == '__main__':
    main()
