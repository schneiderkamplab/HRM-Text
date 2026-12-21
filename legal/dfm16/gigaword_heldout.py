"""Find complete held-out Gigaword article/headline pairs co-occurring in FLAN examples."""
import gzip
from pathlib import Path
import sys
import zipfile

import ahocorasick
import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha


def normalize(s):
    return ' '.join(s.split())


def main(archive):
    scope=load(HERE/'flan-gigaword-scope.json')
    require(sha(archive)==scope['upstream_archive']['sha256'],'archive identity changed')
    articles={}
    with zipfile.ZipFile(archive) as z:
        for split in ('dev','test'):
            with z.open(f'org_data/{split}.src.txt') as src,z.open(f'org_data/{split}.tgt.txt') as tgt:
                for i,(a,b) in enumerate(zip(src,tgt,strict=True)):
                    article,headline=(normalize(s.decode().replace('<unk>', 'UNK') if split=='dev' else s.decode()) for s in (a,b))
                    if len(article)>=40 and len(headline)>=12 and headline not in article:
                        articles.setdefault(article,[]).append((headline,split,i))
    automaton=ahocorasick.Automaton()
    for article in articles:
        automaton.add_word(article,article)
    automaton.make_automaton()
    rows=[]
    for loc,(base,end) in scope['extents'].items():
        file=DATA/'downloads/datasets/sapient_cleaned/data_clustered/flan'/loc.removeprefix('flan__')
        starts=np.load(DATA/'tokenized_dfm11'/loc/'inst_start.npy',mmap_mode='r')
        k=0
        for batch in pq.ParquetFile(file).iter_batches(batch_size=4096,columns=['instruction','response']):
            for prompt,answer in zip(*(col.to_pylist() for col in batch.columns),strict=True):
                fields=(normalize(prompt),normalize(answer))
                seen={a for text in fields for _,a in automaton.iter(text)}
                hits=sorted({(split,i) for a in seen for h,split,i in articles[a] if any(h in t for t in fields)})
                if hits:
                    rows.append([loc,k,base+int(starts[k]),base+int(starts[k+1]) if k+1<len(starts) else end,hits])
                k+=1
        require(k==len(starts),'native row count differs')
        print(loc,k,len(rows),flush=True)
    with gzip.open(HERE/'flan-gigaword-heldout.json.gz','wb') as stream:
        stream.write(orjson.dumps(dict(archive_sha256=sha(archive),scope_sha256=sha(HERE/'flan-gigaword-scope.json'),
             method='Complete article (>=40 characters) and corresponding headline (>=12 characters, absent from article) within one stored row. Whitespace collapsed; the development reference uses the TFDS 1.2.0 builder replacement of <unk> with UNK.',rows=rows)))


if __name__=='__main__':
    main(Path(sys.argv[1]))
