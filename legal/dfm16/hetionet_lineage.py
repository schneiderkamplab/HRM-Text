"""Recover graph grants and source labels for every retained Hetionet message pair."""
import gzip
import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, ROOT, load, require, sha


def main():
    directory = DATA/'dfm16/hetionet'
    acquisition = DATA/'downloads/datasets/dfm16_synth_kg_text_hetionet'
    source = acquisition/'data/train.parquet'
    revision,digest,*_ = (acquisition/'.cache/huggingface/download/data/train.parquet.metadata').read_text().splitlines()
    require(sha(source)==digest and revision==load(directory/'prepared.json')['revision'],'acquisition mismatch')
    table = pq.read_table(source,columns=['messages','sources','licenses','generator_model','split'])
    tokenizer = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        extents = {}
        for span in map(json.loads,stream):
            if span['component']=='77e49638153b8220d0e3e7ca':
                name = span['locator']
                if name in extents:
                    require(extents[name][1]==span['start'],'disjoint shard')
                    extents[name][1]=span['end']
                else:
                    extents[name]=[span['start'],span['end']]
    groups = {}
    ranges = []
    pos = 0
    for name,(lo,hi) in sorted(extents.items()):
        folder = ROOT/name
        a,b,c,d,payload = [np.load(folder/(k+'.npy'),mmap_mode='r') for k in
                           ('inst_start','inst_len','resp_start','resp_len','tokens')]
        require(np.array_equal(payload,backing[lo:hi]) and a[0]==0 and c[-1]+d[-1]==hi-lo and
                np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'native index mismatch')
        chunk = table.slice(pos,len(a))
        require(chunk.select(['messages']).equals(pq.read_table(directory/'input'/folder.name)),
                'conversion mismatch')
        last = None
        for row,start,target,end in zip(chunk.to_pylist(),a,c,c+d,strict=True):
            user,answer=row['messages']
            require(user['role']=='user' and answer['role']=='assistant' and row['split']=='train' and
                    tokenizer.decode(payload[start:target].tolist(),False)=='<bos><|turn>user\n'+user['content']+'<turn|>\n<|turn>model\n' and
                    tokenizer.decode(payload[target:end].tolist(),False)==answer['content']+'<turn|>\n',
                    'stored message mismatch')
            key = (tuple(row['licenses']),tuple(row['sources']),row['generator_model'])
            group = groups.setdefault(key,len(groups))
            if group==last:
                ranges[-1][1]=lo+int(end)
            else:
                ranges.append([lo+int(start),lo+int(end),group])
            last=group
        pos+=len(a)
    require(pos==len(table)==439906,'incomplete acquisition join')
    path=HERE/'hetionet-ranges.npy'
    np.save(path,np.array(ranges,dtype='<u8'))
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],revision=revision,source_sha256=digest,
                          rows=pos,ranges_sha256=sha(path),groups=[dict(licenses=g[0],sources=g[1],teacher=g[2])
                          for g in groups]),indent=2))


if __name__=='__main__':
    main()
