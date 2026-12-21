"""Assemble verified Prelude shards; certify packing only after GPU qualification."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from retokenize_prelude_epoch import digest, verify, save


def assemble(root,output):
    manifest=root/'conversion-manifest.json';m=json.loads(manifest.read_text());pin=digest(manifest)
    shards=[];expected=0;tokens=0;counts=Counter();lengths=Counter()
    for p in sorted((root/'shards').iterdir()):
        if not (p/'complete.json').exists():continue
        r=verify(p,pin)
        if r['start']!=expected or r['rows']!=r['end']-r['start']:
            raise ValueError('Shard row coverage gap/overlap')
        expected=r['end'];tokens+=r['stored_tokens'];shards.append((p,r))
        for k,v in r['counts'].items():counts[k]=max(counts[k],v) if k=='max_seq_len' else counts[k]+v
        lengths.update(r['length_bucket_upper_bounds'])
    if expected!=m['rows']:raise ValueError(f'Incomplete epoch: {expected}/{m["rows"]} rows')
    output.mkdir(parents=True,exist_ok=False);epoch=output/'epoch_0';epoch.mkdir()
    arrays={k:np.lib.format.open_memmap(epoch/(k+'.npy'),mode='w+',dtype=np.int64,shape=(expected,))
            for k in ('inst_start','inst_len','resp_start','resp_len','category_id')}
    token_store=np.lib.format.open_memmap(output/'tokens.npy',mode='w+',dtype=np.int32,shape=(tokens,))
    offset=0
    for p,r in shards:
        values=np.load(p/'tokens.npy',mmap_mode='r')
        for a in range(0,len(values),4_000_000):token_store[offset+a:offset+min(a+4_000_000,len(values))]=values[a:a+4_000_000]
        for k,out in arrays.items():
            v=np.load(p/(k+'.npy'),mmap_mode='r')
            out[r['start']:r['end']]=v+offset if k.endswith('_start') else v
        offset+=len(values)
    token_store.flush()
    for out in arrays.values():out.flush()
    metadata={'tokenizer_info':{'tokenizer_path':str(Path(m['tokenizer'])/'tokenizer.json'),
              'chat_template_path':str(Path(m['tokenizer'])/'chat_template.jinja'),'vocab_size':262145},
              'vocab_size':None,'exact_vocab_size':True,'max_seq_len':counts['max_seq_len'],
              'total_length':counts['input_tokens'],'source_rows':expected,
              'conversion_manifest_sha256':pin,'length_bucket_upper_bounds':dict(lengths),
              'training_ready':False,'qualification_required':True}
    save(output/'metadata.json',metadata)
    save(output/'assembly.json',{'manifest_sha256':pin,'rows':expected,'counts':dict(counts),
         'files':{str(p.relative_to(output)):digest(p) for p in [output/'tokens.npy',*epoch.iterdir()]}})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();assemble(a.root,a.output)
