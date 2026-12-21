"""Reconcile both directional OPUS conversions with the original acquisition by source row."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import sys

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, ROOT, load, require, sha


sys.path.insert(0,str(ROOT))
from scripts.filter_opus_da_en import normalize_text


def fingerprint(da,en,corpus):
    return sha256(orjson.dumps([da,en,corpus])).digest()


def legacy_pairs(path):
    for batch in pq.ParquetFile(path).iter_batches(batch_size=16384):
        instructions,answers = (batch.column(n).to_pylist() for n in ('instruction','response'))
        require(len(instructions)%2==0,'unpaired legacy conversion')
        yield from zip(instructions[::2],answers[::2],instructions[1::2],answers[1::2],strict=True)


def main():
    raw = DATA/'downloads/datasets/opus/opus_da_en.jsonl.gz'
    legacy = DATA/'converted_sources/opus/opus_da_en.parquet'
    manifest = load(DATA/'opus_da_en_quality/source_shards/manifest.json')
    n = manifest['pairs']
    forward = 'Translate this Danish text to English:\n\n'
    reverse = 'Translate this English text to Danish:\n\n'
    skipped = []
    repaired = {}
    counts = Counter()
    with tempfile.TemporaryDirectory(dir='/var/tmp',prefix='dfm16-opus-source-') as scratch:
        digests = np.memmap(Path(scratch)/'hashes',mode='w+',dtype='V32',shape=(n,))
        originals = legacy_pairs(legacy)
        with gzip.open(raw) as stream:
            for i,line in enumerate(stream):
                try:
                    row = orjson.loads(line)
                except orjson.JSONDecodeError:
                    row = json.loads(line,strict=False)
                da,en,corpus = (str(row.get(k) or '').strip() for k in ('da','en','source'))
                digests[i] = fingerprint(normalize_text(da),normalize_text(en),corpus)
                if not da or not en:
                    skipped.append(i)
                    continue
                note = '\n\nSource: OPUS '+corpus if corpus else ''
                require(next(originals)==(forward+da+note,en,reverse+en+note,da),'legacy acquisition mismatch at '+str(i))
                counts[corpus] += 1
        require(i+1==n and next(originals,None) is None,'legacy length mismatch')
        seen = np.zeros(n,dtype=bool)
        for path in sorted((DATA/'converted_sources/opus_da_en_repaired').glob('part-*.parquet')):
            checked = 0
            for batch in pq.ParquetFile(path).iter_batches(batch_size=16384):
                inst,answer,source,coords,corpora = (batch.column(k).to_pylist() for k in
                                                     ('instruction','response','source_id','source_row','opus_source'))
                require(len(inst)%2==0,'unpaired repair')
                for j in range(0,len(inst),2):
                    idx = coords[j]
                    da,en = answer[j+1],answer[j]
                    require(idx==coords[j+1] and 0<=idx<n and not seen[idx] and corpora[j]==corpora[j+1] and
                            source[j]==source[j+1]=='schneiderkamplab/opus-da-en-permissive' and
                            inst[j]==forward+da and inst[j+1]==reverse+en and
                            digests[idx].tobytes()==fingerprint(da,en,corpora[j]),'repair mismatch at '+str(idx))
                    seen[idx]=True
                    checked+=1
            repaired[path.name]=dict(sha256=sha(path),pairs=checked)
        require(not np.any(seen[skipped]),'repair uses skipped raw rows')
    out = dict(repair_normalization_sha256=sha(ROOT/'scripts/filter_opus_da_en.py'),raw_sha256=sha(raw),raw_pairs=n,legacy_sha256=sha(legacy),legacy_pairs=sum(counts.values()),
               legacy_by_corpus=counts,skipped_raw_rows=skipped,repair_pairs=int(seen.sum()),repaired=repaired)
    (HERE/'opus-acquisition-check.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2)+b'\n')
    print(n,len(skipped),int(seen.sum()))


if __name__ == '__main__':
    main()
