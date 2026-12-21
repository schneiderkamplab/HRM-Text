"""Reconcile each native contact span to byte offsets inside its own source document and window."""
from collections import Counter, defaultdict
import gzip
import sys

import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, HERE, ROOT, load, require, sha
from folketing_contact_check import EMAIL

sys.path.insert(0,str(ROOT/'scripts'))
from prepare_dfm10_folketing_tasks import clean_text,split_windows


def spans(text):
    by_value = defaultdict(list)
    for m in EMAIL.finditer(text):
        if len(m.group().split(b'@')[0])<=64:
            by_value[m.group()].append(list(m.span()))
    return by_value


def main():
    case = HERE/'folketing-original-contacts.json'
    source_cases = load(case)
    controls = load(HERE/'folketing-source-controls.json')
    require(controls['source_sha256']==source_cases['source_sha256'],'original digest mismatch')
    selected = {}
    for r in source_cases['ranges']:
        coord, = r['source_windows']
        doc,j,scope,ok = coord
        require(ok and scope=='prompt_and_target','unverified source identification')
        selected[r['start']] = doc,j
    manifest = load(ROOT/load(HERE/'folketing-evidence.json')['acquisition'])
    p = pq.ParquetFile(ROOT/manifest['parquet'])
    coords = set(selected.values())
    docs = {d for d,j in coords}
    raw_index,window_index = {},{}
    offset = 0
    for i in range(p.num_row_groups):
        end = offset+p.metadata.row_group(i).num_rows
        keys = [k for k in docs if offset<=k<end]
        if keys:
            group = p.read_row_group(i,columns=['indhold'])['indhold']
            for doc in keys:
                text = group[doc-offset].as_py()
                raw_index[doc] = spans(text.encode())
                for j,chunk in enumerate(split_windows(clean_text(text),manifest['max_chars'])):
                    if (doc,j) in coords:
                        window_index[doc,j] = spans(chunk.encode())
        offset=end
    native_file = HERE/'folketing-contact-origins.json.gz'
    native = orjson.loads(gzip.open(native_file).read())
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    records = []
    summary = Counter()
    for r in native['ranges']:
        doc,j = selected[r['start']]
        text = tok.decode(backing[r['start']:r['end']].tolist(),skip_special_tokens=False).encode()
        matches = []
        for a,b,role,globally in r['refs']:
            value = text[a:b]
            raw = raw_index[doc].get(value,[])
            local = window_index[doc,j].get(value,[])
            require(bool(raw)==(doc in globally),'source register mismatch')
            matches.append(dict(native=[a,b],role=role,document_candidates=raw,window_candidates=local))
            summary.update(matches=1,in_document=int(bool(raw)),in_window=int(bool(local)),unique_in_document=int(len(raw)==1),unique_in_window=int(len(local)==1))
        records.append(dict(start=r['start'],end=r['end'],doc=doc,chunk=j,matches=matches))
    out = dict(native_sha256=sha(native_file),cases_sha256=sha(case),counts=summary,ranges=records)
    with (HERE/'folketing-contact-offsets.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(out))
    print(summary)


if __name__ == '__main__':
    main()
