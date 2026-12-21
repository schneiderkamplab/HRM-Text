"""Bounded-memory structural validation and source-boundary token identity probes."""
import hashlib,json
from pathlib import Path
import numpy as np
import yaml
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data/sampled_dfm15_daen'
EVIDENCE=ROOT/'logs/data/dfm15-daen-three-epochs-20261124'

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(16*1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def validate():
    meta=json.loads((DATA/'metadata.json').read_text());tokens=np.load(DATA/'tokens.npy',mmap_mode='r')
    assert tokens.ndim==1 and tokens.dtype==np.int32
    assert meta['max_seq_len']==4097 and meta['tokenizer_info']['vocab_size']==65536
    source=ROOT/'data/dfm15-daen/source-pool-v2'
    assert meta['tokenizer_info']==json.loads((source/'tokenized/tokenizer_info.json').read_text())
    prefixes=yaml.safe_load((source/'prefix_config.yaml').read_text());offset=0;tasks=0
    for path in sorted((source/'tokenized').iterdir()):
        if not path.is_dir() or not any(path.name.startswith(p['prefix']) for p in prefixes):continue
        original=np.load(path/'tokens.npy',mmap_mode='r');n=len(original)
        for start in sorted({0,max(0,n//2-32),max(0,n-64)}):
            a=original[start:min(n,start+64)];b=tokens[offset+start:offset+min(n,start+64)]
            assert np.array_equal(a,b),path
            assert not len(b) or (int(b.min())>=0 and int(b.max())<65536)
        offset+=n;tasks+=1
    assert offset==len(tokens)
    epochs=[]
    for epoch in range(3):
        folder=DATA/f'epoch_{epoch}';arrays={k:np.load(folder/f'{k}.npy',mmap_mode='r') for k in ['inst_start','inst_len','resp_start','resp_len']}
        n=len(arrays['inst_start']);assert all(a.shape==(n,) and a.dtype==np.int64 for a in arrays.values())
        total=0;target=0;maximum=0
        for start in range(0,n,1000000):
            a={k:v[start:start+1000000] for k,v in arrays.items()}
            assert np.all(a['inst_len']>=0) and np.all(a['resp_len']>=1)
            lens=a['inst_len']+a['resp_len'];assert np.all(lens<=4097)
            for kind in ['inst','resp']:
                assert np.all(a[kind+'_start']>=0)
                assert np.all(a[kind+'_start']+a[kind+'_len']<=len(tokens))
            total+=int(lens.sum());target+=int(a['resp_len'].sum());maximum=max(maximum,int(lens.max()))
        epochs.append(dict(epoch_index=epoch,rows=n,stored_sampled_tokens=total,target_tokens=target,max_length=maximum,
            index_sha256={k:digest(folder/f'{k}.npy') for k in arrays}))
    assert round(sum(e['stored_sampled_tokens'] for e in epochs)/3)==meta['total_length']
    assert len({e['index_sha256']['inst_start'] for e in epochs})==3
    result=dict(status='passed',epochs=epochs,source_tasks=tasks,backing_tokens=len(tokens),token_validation='First/middle/last up to 64 tokens per source; not a full backing-array content hash',
        tokenizer_sha256=digest(Path(meta['tokenizer_info']['tokenizer_path'])),metadata_sha256=digest(DATA/'metadata.json'))
    (EVIDENCE/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':validate()
