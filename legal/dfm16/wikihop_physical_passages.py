"""Verify title-linked WikiHop support texts inside decoded physical training prompts."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import sys

import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, HERE, load, require, sha
from miromind_query_origins import read
from wikihop_passage_titles import key


def main(catalogue):
    parents = read(catalogue)
    matches = parents['matches']
    spec, = [s for s in load(HERE/'wikihop-source.json')['shards'] if '/train/' in s['path']]
    path = Path('/var/tmp/dfm16-wikihop/train.parquet')
    require(sha(path)==spec['sha256'] and parents['wikihop_sha256']==sha(HERE/'wikihop-source.json'),'source changed')
    candidates = defaultdict(dict)
    for batch in pq.ParquetFile(path).iter_batches(columns=['id','supports'],batch_size=1024):
        for row in batch.to_pylist():
            for doc in row['supports']:
                h = key(doc).hex()
                if h in matches:
                    candidates[row['id']][h] = ' '.join(doc.split())
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    records = []
    summary = Counter()
    seen = set()
    indices = {}
    for stem in ('zero-shot','no-options-residual','options-residual','few-shot'):
        p = HERE/('wikihop-'+stem+'.jsonl.gz')
        meta = load(HERE/('wikihop-'+stem+'.json'))
        indices[p.name] = sha(p)
        require(indices[p.name]==meta['records_sha256'],'native reference index changed')
        with gzip.open(p,'rb') as stream:
            for line in stream:
                start,mid,end,refs = orjson.loads(line)
                require(start not in seen,'duplicate physical target')
                seen.add(start)
                ids = {x[1] for group in refs for x in group} if stem=='few-shot' else {x[1] for x in refs}
                possible = {h:text for uid in ids if uid in candidates for h,text in candidates[uid].items()}
                if not possible:
                    continue
                text = ' '.join(tok.decode(backing[start:mid].tolist(),skip_special_tokens=False).split())
                visible = sorted(h for h,doc in possible.items() if doc in text)
                if visible:
                    records.append([start,mid,end,visible])
                    summary.update(examples=1,example_tokens=end-start)
    require(len(seen)==746540+168389,'incomplete physical target coverage')
    dst = HERE/catalogue.replace('passages.json.gz','physical-passages.json.gz')
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(catalogue_sha256=sha(HERE/catalogue),indices=indices,
                                      backing=load(HERE/'inventory/receipt.json')['backing'],summary=summary,ranges=records)))
    tmp.replace(dst)
    print(summary)


if __name__=='__main__':
    main(sys.argv[1])
