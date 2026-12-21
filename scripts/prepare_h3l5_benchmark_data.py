"""Retokenize a deterministic subset of admitted DFM11 training examples."""
import hashlib,json,os
from pathlib import Path
import numpy as np
from tokenizers import Tokenizer
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'data/benchmarks/h3l5-daen-20261124'
def main():
    os.environ['TOKENIZERS_PARALLELISM']='false'
    OUT.mkdir(parents=True,exist_ok=False)
    src=ROOT/'data/sampled_dfm11';meta=json.loads((src/'metadata.json').read_text())
    old=Tokenizer.from_file(meta['tokenizer_info']['tokenizer_path'])
    tokenizer=ROOT/'data_io/trained_tokenizers/mimir_mini_en_da/tokenizer.json';new=Tokenizer.from_file(str(tokenizer))
    assert new.get_vocab_size()==65536
    a={k:np.load(src/'epoch_0'/(k+'.npy'),mmap_mode='r') for k in ['inst_start','inst_len','resp_start','resp_len']}
    tokens=np.load(src/'tokens.npy',mmap_mode='r');rng=np.random.default_rng(20261124)
    indices={k:[] for k in a}; chunks=[]; selected=[];seen=set();total=0;offset=0
    while total<26_600_000:
        rows=rng.integers(0,len(a['inst_start']),size=256);texts=[];valid=[]
        for row in rows:
            row=int(row)
            if row in seen:continue
            seen.add(row);valid.append(row)
            for part in ['inst','resp']:
                start=int(a[part+'_start'][row]);length=int(a[part+'_len'][row])
                texts.append(old.decode(tokens[start:start+length].tolist(),skip_special_tokens=False))
        encoded=new.encode_batch(texts,add_special_tokens=False)
        for i,row in enumerate(valid):
            inst,resp=encoded[2*i].ids,encoded[2*i+1].ids
            n=len(inst)+len(resp)
            if not inst or not resp or not 32<=n<=4097:continue
            for part,ids in [('inst',inst),('resp',resp)]:
                indices[part+'_start'].append(offset);indices[part+'_len'].append(len(ids));chunks.append(np.asarray(ids,dtype=np.uint32));offset+=len(ids)
            total+=n-1;selected.append(row)
            if total>=26_600_000:break
        if len(selected)//1000!=(len(selected)-len(valid))//1000:print(json.dumps(dict(rows=len(selected),usable_tokens=total)),flush=True)
    np.save(OUT/'tokens.npy',np.concatenate(chunks));(OUT/'epoch_0').mkdir()
    for k,v in indices.items():np.save(OUT/'epoch_0'/(k+'.npy'),np.asarray(v,dtype=np.int64))
    metadata=dict(tokenizer_info={**meta['tokenizer_info'],'tokenizer_path':str(tokenizer),'vocab_size':65536},vocab_size=None,max_seq_len=max(np.array(indices['inst_len'])+indices['resp_len']).item(),total_length=total)
    (OUT/'metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
    receipt=dict(source=str(src),source_metadata_sha256=hashlib.sha256((src/'metadata.json').read_bytes()).hexdigest(),tokenizer_sha256=hashlib.sha256(tokenizer.read_bytes()).hexdigest(),seed=20261124,rows=len(selected),usable_tokens=total,stored_tokens=offset,source_rows=selected,policy='Existing admitted DFM11 training mixture; decode preserving special tokens, retokenize prompt/response separately; omit empty or >4097-token rows. No language filtering or new raw sources.',files={str(p.relative_to(OUT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.rglob('*') if p.is_file()})
    (OUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:receipt[k] for k in ['rows','usable_tokens','stored_tokens']}),flush=True)
if __name__=='__main__':main()
