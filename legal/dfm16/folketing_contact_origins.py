"""Reconcile native address-shaped byte spans to source documents without persisting values."""
from collections import Counter, defaultdict
import gzip

import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, ROOT, load, require, sha
from folketing_contact_check import EMAIL


def read(name):
    return orjson.loads(gzip.open(HERE/name,'rb').read())


def main():
    source_name = 'folketing-contact-candidates.json.gz'
    native_name = 'folketing-native-contact-candidates.json.gz'
    source,native = read(source_name),read(native_name)
    controls = load(HERE/'folketing-source-controls.json')
    require(controls['source_sha256']==source['source_sha256'],'source hash differs')
    path = ROOT/load(ROOT/load(HERE/'folketing-evidence.json')['acquisition'])['parquet']
    p = pq.ParquetFile(path)
    positions = dict(source['rows'])
    exact = defaultdict(set)
    offset = 0
    for i in range(p.num_row_groups):
        end = offset+p.metadata.row_group(i).num_rows
        keys = [k for k in positions if offset<=k<end]
        if keys:
            group = p.read_row_group(i,columns=['indhold']).column(0)
            for k in keys:
                data = group[k-offset].as_py().encode()
                for a,b in positions[k]:
                    require(EMAIL.fullmatch(data[a:b]) is not None,'source bytes differ')
                    exact[data[a:b]].add(k)
        offset=end
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    indices = {}
    counts = Counter()
    rows = []
    for r in native['ranges']:
        lo,hi,loc = r['start'],r['end'],r['locator']
        if loc not in indices:
            root = DATA/'tokenized_dfm11'/loc
            indices[loc] = [np.load(root/(k+'.npy')) for k in ('inst_start','resp_start')]
        a,c = indices[loc]
        mid = lo+int(c[r['row']]-a[r['row']])
        prompt = tok.decode(backing[lo:mid].tolist(),skip_special_tokens=False).encode()
        response = tok.decode(backing[mid:hi].tolist(),skip_special_tokens=False).encode()
        data = prompt+response
        refs = []
        for start,end in r['byte_spans']:
            value = data[start:end]
            require(EMAIL.fullmatch(value) is not None,'native bytes differ')
            role = 'prompt' if end<=len(prompt) else 'response'
            require(role=='prompt' or start>=len(prompt),'address crosses response boundary')
            src = sorted(exact.get(value,()))
            refs.append([start,end,role,src])
            counts[role]+=1
            counts['exact_source_value']+=bool(src)
        rows.append(dict(start=lo,end=hi,locator=loc,refs=refs))
    out = dict(source_sha256=sha(HERE/source_name),native_sha256=sha(HERE/native_name),backing=native['backing'],counts=counts,ranges=rows)
    with (HERE/'folketing-contact-origins.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(out))
    print(counts)


if __name__ == '__main__':
    main()
