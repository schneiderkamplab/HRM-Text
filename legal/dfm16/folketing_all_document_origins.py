"""Join all parliamentary targets to acquired document/chunk IDs by full message digests."""
from collections import Counter
import gzip
from hashlib import sha256
from pathlib import Path
import re
import sys
import tempfile

import numba
import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


@numba.njit
def expand(ids, positions, data):
    offsets = np.empty(len(ids)+1,np.int64)
    offsets[0] = 0
    for i,k in enumerate(ids):
        offsets[i+1] = offsets[i]+positions[k+1]-positions[k]
    result = np.empty(offsets[-1],np.uint8)
    for i,k in enumerate(ids):
        for j in range(positions[k+1]-positions[k]):
            result[offsets[i]+j] = data[positions[k]+j]
    return offsets,result


def decoder_bytes(path):
    tok = Tokenizer.from_file(str(path))
    require(load(path)['decoder']=={'type':'Sequence','decoders':[{'type':'Replace','pattern':{'String':'▁'},'content':' '},{'type':'ByteFallback'},{'type':'Fuse'}]},'unexpected decoder')
    table = []
    for i in range(tok.get_vocab_size()):
        piece = tok.id_to_token(i)
        if re.fullmatch(r'<0x[0-9A-Fa-f]{2}>',piece):
            table.append(bytes.fromhex(piece[3:5]))
        else:
            table.append(piece.replace('▁',' ').encode())
    positions = np.cumsum([0]+[len(v) for v in table],dtype=np.int64)
    return tok,positions,np.frombuffer(b''.join(table),dtype=np.uint8)


def key(prompt,answer):
    digest = sha256(len(prompt).to_bytes(8,'little'))
    digest.update(prompt)
    digest.update(answer)
    return digest.digest()


def run(loc,base,finish,ids,decoder,backing,out):
    family,_,filename = loc.split('__')
    repaired = family.startswith('dfm11-')
    source = DATA/('converted_dfm11_hub' if repaired else 'dfm10_folketing_transform_sources_audited')/family/'data'/filename
    root = DATA/'tokenized_dfm11'/loc
    a,c,d = [np.load(root/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
    require(source.stat().st_size==load(root/'metadata.json')['source_size'] and a[0]==0 and int(c[-1])+int(d[-1])==finish-base and np.array_equal(a[1:],c[:-1]+d[:-1]),'source or native boundary mismatch')
    tok,positions,table = decoder
    keys = np.empty(len(a),dtype='V32')
    for first in range(0,len(a),1024):
        stop = min(first+1024,len(a))
        origin = int(a[first])
        end = int(c[stop-1])+int(d[stop-1])
        block = backing[base+origin:base+end]
        offsets,data = expand(block,positions,table)
        view = memoryview(data)
        for i in range(first,stop):
            lo,mid,hi = offsets[[int(a[i])-origin,int(c[i])-origin,int(c[i])+int(d[i])-origin]]
            p,r = view[lo:mid],view[mid:hi]
            if i%100000==0 or i==len(a)-1:
                require(bytes(p)==tok.decode(block[int(a[i])-origin:int(c[i])-origin].tolist(),skip_special_tokens=False).encode()
                        and bytes(r)==tok.decode(block[int(c[i])-origin:int(c[i])+int(d[i])-origin].tolist(),skip_special_tokens=False).encode(),'token byte reconstruction differs')
            keys[i] = key(p,r)
    order = np.argsort(keys)
    sorted_keys = keys[order]
    docs = np.full((len(a),2),-1,dtype=np.int32)
    ambiguous = {}
    seen = 0
    def join(batch):
        nonlocal seen
        hashes = np.asarray([k for k,_,_ in batch],dtype='V32')
        left = np.searchsorted(sorted_keys,hashes,'left')
        right = np.searchsorted(sorted_keys,hashes,'right')
        for j in np.flatnonzero(right>left):
            _,doc,chunk = batch[j]
            for i in order[left[j]:right[j]]:
                if docs[i,0]<0:
                    docs[i] = doc,chunk
                elif tuple(docs[i])!=(doc,chunk):
                    ambiguous.setdefault(int(i),set()).add((doc,chunk))
        seen+=len(batch)
    batch = []
    with gzip.open(source,'rb') as f:
        for line in f:
            row = orjson.loads(line)
            item = row['metadata'] if repaired else row
            doc = item['metadata']['source_row']
            name,chunk = item['source_id'].rsplit(':',1)
            require(0<=doc<len(ids) and name==item['metadata']['document_id']==ids[doc],'source ID mismatch')
            m = row['messages']
            require([v['role'] for v in m]==['user','assistant'],'unexpected chat structure')
            p = ('<bos><|turn>user\n'+m[0]['content']+'<turn|>\n<|turn>model\n').encode()
            r = (m[1]['content']+'<turn|>\n').encode()
            batch.append((key(p,r),doc,int(chunk)))
            if len(batch)==8192:
                join(batch)
                batch.clear()
    if batch:
        join(batch)
    ok = docs[:,0]>=0
    artifact = out/(loc+'.npz')
    np.savez_compressed(artifact,document_chunk=docs)
    report = dict(locator=loc,base=base,end=finish,acquired=seen,native=len(a),matched=int(ok.sum()),
                  matched_tokens=int((c[ok].astype(np.int64)+d[ok]-a[ok]).sum()),source_sha256=sha(source),index_sha256=sha(artifact),
                  additional_candidates={str(i):sorted(v) for i,v in ambiguous.items()})
    (out/(loc+'.json')).write_bytes(orjson.dumps(report))
    print(loc,seen,len(a),report['matched'],len(ambiguous),flush=True)


def main():
    source_ids = HERE/'folketing-source-document-ids.json.gz'
    controls = load(HERE/'folketing-source-controls.json')
    require(controls['ids_sha256']==sha(source_ids),'document register changed')
    ids = orjson.loads(gzip.open(source_ids).read())
    bounds = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        for line in f:
            if b'folketing' in line:
                r = orjson.loads(line)
                lo,hi = bounds.get(r['locator'],(r['start'],r['start']))
                require(hi==r['start'],'fragmented locator')
                bounds[r['locator']] = lo,r['end']
    require(len(bounds)==16,'locator inventory changed')
    decoder = decoder_bytes(Path(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path']))
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    out = HERE/'folketing-document-origins'
    out.mkdir(exist_ok=True)
    for loc,(base,end) in bounds.items():
        run(loc,base,end,ids,decoder,backing,out)


if __name__ == '__main__':
    main()
