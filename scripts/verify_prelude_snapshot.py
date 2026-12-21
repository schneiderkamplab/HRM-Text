"""CPU snapshot mapping verification, optionally full-size HF forward parity."""
import argparse
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import torch
from safetensors import safe_open
from models.prelude import PreludeModel,PreludeHead


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--snapshot',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--full-logits',action='store_true')
    p.add_argument('--threads',type=int,default=16)
    a=p.parse_args();torch.set_num_threads(a.threads)
    start=time.monotonic()
    c=json.loads((a.snapshot/'config.json').read_text())
    expected={'num_hidden_layers':36,'hidden_size':4096,'intermediate_size':12288,
              'num_attention_heads':32,'num_key_value_heads':8,'head_dim':128,
              'vocab_size':262145,'tie_word_embeddings':False}
    for k,v in expected.items():
        if c[k]!=v:raise ValueError(f'Pinned Prelude config changed: {k}')
    with torch.device('meta'):
        model=PreludeHead(PreludeModel({'hf_config':c}),{})
    shapes={model.hf_key(k):tuple(v.shape) for k,v in model.state_dict().items()}
    with safe_open(a.snapshot/'model.safetensors',framework='pt',device='cpu') as f:
        actual={k:tuple(f.get_slice(k).get_shape()) for k in f.keys()}
    if shapes!=actual:raise ValueError('Incomplete or incompatible HF mapping')
    result={'snapshot':str(a.snapshot),'parameters':sum(p.numel() for p in model.parameters()),
            'tensor_count':len(shapes),'all_parameter_names_and_shapes_match':True,'full_logits':False}
    if a.full_logits:
        from transformers import Qwen3ForCausalLM
        model.to_empty(device='cpu')
        # to_empty also clears nonpersistent buffers; reconstruct RoPE constants.
        theta=c.get('rope_parameters',{}).get('rope_theta',c['rope_theta'])
        model.model.inv_freq.copy_(1/theta**(torch.arange(0,c['head_dim'],2).float()/c['head_dim']))
        model.import_hf(a.snapshot);model.eval()
        hf=Qwen3ForCausalLM.from_pretrained(a.snapshot,dtype=torch.float32,local_files_only=True,attn_implementation='eager').eval()
        ids=torch.tensor([1,3,1234,4])
        with torch.no_grad():
            actual=model(None,dict(inputs=ids,position_ids=torch.arange(len(ids)),
                cu_seqlens=torch.tensor([0,len(ids)],dtype=torch.int32),numseqs=torch.tensor(1)))[1]
            expected=hf(ids[None]).logits[0]
        error=(actual-expected).abs()
        torch.testing.assert_close(actual,expected,atol=2e-4,rtol=2e-4)
        result.update(full_logits=True,max_logit_absolute_error=error.max().item(),mean_logit_absolute_error=error.mean().item())
    result['seconds']=time.monotonic()-start
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2),flush=True)

if __name__=='__main__':main()
