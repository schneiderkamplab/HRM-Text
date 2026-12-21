"""Resolve contact positions through the original text cleaning and exact adjacent context."""
from collections import Counter
import gzip
import re
import sys

import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, HERE, ROOT, load, require, sha

sys.path.insert(0,str(ROOT/'scripts'))
from prepare_dfm10_folketing_tasks import clean_text,split_windows


def clean(s):
    return re.sub(r'\n{3,}','\n\n',clean_text(s)).strip()


def main():
    source = HERE/'folketing-contact-offsets.json.gz'
    claim = orjson.loads(gzip.open(source).read())
    by_doc = {}
    for r in claim['ranges']:
        by_doc.setdefault(r['doc'],[]).append(r)
    manifest = load(ROOT/load(HERE/'folketing-evidence.json')['acquisition'])
    p = pq.ParquetFile(ROOT/manifest['parquet'])
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    results = []
    summary = Counter()
    offset = 0
    for i in range(p.num_row_groups):
        end = offset+p.metadata.row_group(i).num_rows
        keys = [k for k in by_doc if offset<=k<end]
        if keys:
            group = p.read_row_group(i,columns=['indhold'])['indhold']
            for doc in keys:
                raw = group[doc-offset].as_py()
                source_bytes = raw.encode()
                cleaned = clean(raw).encode()
                cursor = 0
                windows = {}
                for j,chunk in enumerate(split_windows(clean_text(raw),manifest['max_chars'])):
                    content = chunk.encode()
                    a = cleaned.index(content,cursor)
                    windows[j] = a,content
                    cursor = a+len(content)
                raw_map = {}
                for row in by_doc[doc]:
                    for m in row['matches']:
                        for a,b in m['document_candidates']:
                            if (a,b) not in raw_map:
                                prefix = source_bytes[:a].decode()
                                expected = clean(prefix+'\uffff').removesuffix('\uffff').encode()
                                pos = len(expected)
                                require(cleaned[pos:pos+b-a]==source_bytes[a:b],'cleaned source position changed')
                                raw_map[a,b] = pos
                for row in by_doc[doc]:
                    text = tok.decode(backing[row['start']:row['end']].tolist(),skip_special_tokens=False).encode()
                    base,window = windows[row['chunk']]
                    final = []
                    for m in row['matches']:
                        a,b = m['native']
                        options = m['window_candidates']
                        if len(options)>1:
                            supported = []
                            for left,right in options:
                                lmatch = left>=32 and a>=32 and window[left-32:left]==text[a-32:a]
                                rmatch = len(window)-right>=32 and len(text)-b>=32 and window[right:right+32]==text[b:b+32]
                                if lmatch or rmatch:
                                    supported.append([left,right])
                            if len(supported)==1:
                                options = supported
                        allowed = {base+x for x,y in options}
                        raw_options = [v for v in m['document_candidates'] if raw_map[tuple(v)] in allowed]
                        require(len(raw_options)==len(options),'raw window alignment mismatch')
                        summary['unique' if len(options)==1 else 'ambiguous' if options else 'no_exact_value']+=1
                        final.append(dict(native=m['native'],role=m['role'],raw_positions=raw_options))
                    results.append(dict(start=row['start'],end=row['end'],doc=doc,chunk=row['chunk'],matches=final))
        offset=end
    out = dict(offsets_sha256=sha(source),counts=summary,ranges=results)
    with (HERE/'folketing-contact-positions.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(out))
    print(summary)


if __name__ == '__main__':
    main()
