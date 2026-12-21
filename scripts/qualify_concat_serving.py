"""Actual vLLM cached decode against native CPU reference, isolated scheduler GPU."""
import argparse,json,sys,types
from pathlib import Path
import torch
from safetensors.torch import save_file
from models.accelerator import set_accelerator_type
from models.baselines.hrm_nocarry_bp_warmup import HierarchicalReasoningModel
from models.lm_head import LMHead
from conversion.convert_to_hf import build_hf_config,convert_state_dict

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 torch.manual_seed(191);torch.set_num_threads(2);set_accelerator_type('cpu')
 cfg=dict(hidden_size=128,num_heads=2,n_layers=2,half_layers=True,expansion=2,norm_type='pre',norm_eps=1e-6,init_type='lecun_normal',pos_emb_type='rope',rope_theta=10000,max_seq_len=128,H_cycles=3,L_cycles=5,bp_min_steps=2,bp_max_steps=18,bp_warmup_ratio=.2,fwd_bwd_dtype='float32',recurrent_cross_attention=True,recurrent_concat_attention=True,vocab_size=64,attn_type='prefixlm')
 native=LMHead(HierarchicalReasoningModel(cfg),cfg).eval()
 # CPU uses the same exact packed PrefixLM visibility as native GPU qualification.
 import models.layers
 def reference(q,k,v,causal,cu_seqlens,prefix_lens,**kw):
  mask=torch.zeros(q.shape[0],q.shape[0],dtype=torch.bool)
  for n in range(len(prefix_lens)):
   start,end=map(int,cu_seqlens[n:n+2]);prefix=int(prefix_lens[n])
   for i in range(start,end):mask[i,start:start+prefix if i<start+prefix else i+1]=True
  return torch.nn.functional.scaled_dot_product_attention(q.transpose(0,1),k.transpose(0,1),v.transpose(0,1),attn_mask=mask).transpose(0,1)
 models.layers.flash_attn_varlen_prefixlm=reference
 tok=types.SimpleNamespace(pad_token_id=0,bos_token_id=1,eos_token_id=2);hfcfg=build_hf_config(cfg,tok);hfcfg['dtype']='bfloat16'
 export=a.output/'tiny';export.mkdir(exist_ok=True);(export/'config.json').write_text(json.dumps(hfcfg));weights,_=convert_state_dict(native.state_dict(),cfg);save_file(weights,export/'model.safetensors')
 from vllm import LLM,SamplingParams
 llm=LLM(model=str(export),skip_tokenizer_init=True,enforce_eager=True,dtype='bfloat16',max_model_len=128,max_logprobs=64,max_num_seqs=4,max_num_batched_tokens=512,gpu_memory_utilization=.03,kv_cache_memory_bytes=128*1024*1024,enable_prefix_caching=False,enable_chunked_prefill=False,compilation_config={'mode':0})
 prompts=[[1,2,3],[1,7,8,2,3],[1,4,5,6]];errors=[]
 results=llm.generate([{'prompt_token_ids':p} for p in prompts],SamplingParams(temperature=0,max_tokens=3,ignore_eos=True,logprobs=64))
 for prompt,result in zip(prompts,results):
  generated=list(result.outputs[0].token_ids)
  for step,lp in enumerate(result.outputs[0].logprobs):
   ids=torch.tensor(prompt+generated[:step]);n=len(ids)
   with torch.no_grad():
    hidden=native.model(None,native.embed_tokens(ids),bp_steps=18,cu_seqlens=torch.tensor([0,n]),prefix_lens=torch.tensor([len(prompt)]),position_ids=torch.arange(n))[1]
    expected=native.lm_head(hidden)[-1].log_softmax(-1)
   actual=torch.tensor([lp[i].logprob for i in range(64)]);error=float((expected-actual).abs().max());errors.append(error)
   assert error<.05,(step,error)
   assert generated[step]==int(expected.argmax())
 (a.output/'parity.json').write_text(json.dumps(dict(passed=True,max_logprob_error=max(errors),tokens_checked=len(errors))))
if __name__=='__main__':main()
