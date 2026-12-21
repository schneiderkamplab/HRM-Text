"""Fingerprint the original delivery windows and the deterministic prefix task at each source coordinate."""
from hashlib import sha256
from pathlib import Path
import sys
import tempfile

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import HERE, ROOT, load, require, sha

sys.path.insert(0,str(ROOT/'scripts'))
from prepare_dfm10_folketing_tasks import TASKS, clean_text, rows_for_chunk, split_windows, usable_document


def main():
    manifest = load(ROOT/load(HERE/'folketing-evidence.json')['acquisition'])
    source = ROOT/manifest['parquet']
    controls = load(HERE/'folketing-source-controls.json')
    require(sha(source)==controls['source_sha256'],'source changed')
    count = manifest['stats']['source_windows']
    offsets = [0]
    with tempfile.TemporaryDirectory(prefix='dfm16-folketing-windows-',dir='/var/tmp') as tmp:
        folder = Path(tmp)
        hashes = np.lib.format.open_memmap(folder/'window.npy',mode='w+',dtype='V32',shape=(count,))
        prefix = np.lib.format.open_memmap(folder/'prefix.npy',mode='w+',dtype='V32',shape=(count,))
        n = 0
        for batch in pq.ParquetFile(source).iter_batches(columns=['identifikator','indhold'],batch_size=128):
            for row in batch.to_pylist():
                text = clean_text(row['indhold'])
                if usable_document(text):
                    name = clean_text(row['identifikator'])
                    for j,chunk in enumerate(split_windows(text,manifest['max_chars'])):
                        hashes[n] = sha256(chunk.encode()).digest()
                        kind,task = next(rows_for_chunk(chunk,f'{name}:{j}',manifest['seed'],{}))
                        require(kind==TASKS[0],'prefix task absent')
                        prompt,answer = [m['content'] for m in task['messages']]
                        p = prompt.encode()
                        prefix[n] = sha256(len(p).to_bytes(8,'little')+p+answer.encode()).digest()
                        n+=1
                offsets.append(n)
        require(n==count and len(offsets)==controls['documents']+1,'window inventory changed')
        dest = HERE/'folketing-original-windows.npz'
        with tempfile.NamedTemporaryFile(dir=HERE,suffix='.npz',delete=False) as out:
            np.savez(out,doc_offsets=np.asarray(offsets,dtype=np.int64),window_sha256=hashes,prefix_sha256=prefix)
        Path(out.name).replace(dest)
    report = dict(source_sha256=controls['source_sha256'],acquisition_sha256=controls['acquisition_sha256'],
                  conversion_sha256=sha(ROOT/'scripts/prepare_dfm10_folketing_tasks.py'),windows=n,
                  documents=len(offsets)-1,used_documents=int(np.count_nonzero(np.diff(offsets))),index_sha256=sha(dest))
    (HERE/'folketing-original-windows.json').write_bytes(orjson.dumps(report,option=orjson.OPT_INDENT_2)+b'\n')
    print(report)


if __name__ == '__main__':
    main()
