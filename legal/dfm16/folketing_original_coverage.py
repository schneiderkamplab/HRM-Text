"""Reconcile native acquisition joins to original parliamentary windows for every candidate document."""
from hashlib import sha256
import gzip

import numpy as np
import orjson

from build import BACK, DATA, HERE, load, require, sha


def main():
    directory = HERE/'folketing-document-origins'
    source = HERE/'folketing-original-windows.npz'
    receipt = load(HERE/'folketing-original-windows.json')
    require(sha(source)==receipt['index_sha256'],'original window index changed')
    with np.load(source) as table:
        offsets = table['doc_offsets']
        windows = table['window_sha256']
        prefixes = table['prefix_sha256']
    native_report = load(HERE/'folketing-source-controls.json')
    require(receipt['source_sha256']==native_report['source_sha256'],'source mismatch')
    ids = orjson.loads(gzip.open(HERE/'folketing-source-document-ids.json.gz').read())
    stats = {}
    exceptions = {}
    files = sorted(directory.glob('*.json'))
    require(len(files)==16,'incomplete acquisition join')
    for path in files:
        r = load(path)
        loc = r['locator']
        family,_,filename = loc.split('__')
        repaired = family.startswith('dfm11-')
        prefix_task = 'prefix-continuation' in family
        raw = DATA/('converted_dfm11_hub' if repaired else 'dfm10_folketing_transform_sources_audited')/family/'data'/filename
        require(sha(raw)==r['source_sha256'],'acquisition shard changed')
        invalid = set()
        visited = np.zeros(len(windows),dtype=bool)
        with gzip.open(raw) as stream:
            for line in stream:
                row = orjson.loads(line)
                m = row['metadata'] if repaired else row
                doc = m['metadata']['source_row']
                name,chunk = m['source_id'].rsplit(':',1)
                j = int(chunk)
                require(name==ids[doc] and 0<=j<offsets[doc+1]-offsets[doc],'source window out of range')
                pos = int(offsets[doc])+j
                visited[pos] = True
                p,a = [x['content'].encode() for x in row['messages']]
                digest = sha256(len(p).to_bytes(8,'little')+p+a).digest() if prefix_task else sha256(a).digest()
                if digest!=(prefixes if prefix_task else windows)[pos].tobytes():
                    invalid.add(pos)
        index = path.with_suffix('.npz')
        require(sha(index)==r['index_sha256'],'native acquisition join changed')
        with np.load(index) as f:
            pairs = f['document_chunk']
        valid = pairs[:,0]>=0
        pos = offsets[pairs[:,0]]+pairs[:,1]
        valid &= visited[pos] & ~np.isin(pos,list(invalid))
        for i,alternatives in r['additional_candidates'].items():
            for doc,j in alternatives:
                pos = int(offsets[doc])+j
                valid[int(i)] &= visited[pos] and pos not in invalid
        before,end,n = [np.load(DATA/'tokenized_dfm11'/loc/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
        stats[loc] = dict(join_sha256=sha(path),original_verified_examples=int(valid.sum()),
                          original_verified_tokens=int((end[valid].astype(np.int64)+n[valid]-before[valid]).sum()),
                          total=len(valid),acquired_windows_with_discrepancies=len(invalid))
        exceptions[loc] = np.flatnonzero(~valid).tolist()
        print(loc,stats[loc],flush=True)
    out = dict(backing=load(HERE/'backing.json')['digest'],original_receipt_sha256=sha(HERE/'folketing-original-windows.json'),
               locators=stats,unresolved_native_indices=exceptions)
    with gzip.open(HERE/'folketing-original-coverage.json.gz','wb') as stream:
        stream.write(orjson.dumps(out))


if __name__ == '__main__':
    main()
