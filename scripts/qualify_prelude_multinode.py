"""Disposable 16K/rank Prelude fit test; no production checkpoint writes."""
import argparse, datetime, hashlib, json, os, socket, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import torch
import torch.distributed as dist
from torch.distributed.fsdp import FSDPModule
from dataset_new import V1DatasetMeta
from models.accelerator import set_accelerator_type
from models.common import wrap_tensor,prepare_prefixlm_batch
from models.flash_attention_prefixlm_v2 import compute_aux_seq_tensors_scalars
from pretrain import PretrainConfig,TrainState,create_model_and_carry,train_accumulated_batches,update_lr

def make_batches(shard,rank,device,n,max_sample_tokens=None):
 max_sample_tokens=max_sample_tokens or n
 assert 0<max_sample_tokens<=n and n%max_sample_tokens==0
 receipt=json.loads((shard/'complete.json').read_text());arrays={}
 for name,digest in receipt['files'].items():
  path=shard/name;assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,name
  arrays[name[:-4]]=np.load(path,mmap_mode='r')
 def pack(sequences):
  x=[];y=[];lengths=[]
  for inputs,labels in sequences:
   assert len(inputs)==len(labels);x.extend(inputs);y.extend(labels);lengths.append(len(inputs))
  assert len(x)==n
  tensors,scalars=compute_aux_seq_tensors_scalars(np.zeros(len(lengths),np.int32),np.array(lengths,np.int32),n)
  b={k:torch.from_numpy(v).to(device) for k,v in tensors.items()};b.update({k:wrap_tensor(torch.tensor(v)) for k,v in scalars.items()})
  b.update(inputs=torch.tensor(x,device=device),labels=torch.tensor(y,device=device),position_ids=torch.cat([torch.arange(k,device=device) for k in lengths]))
  return prepare_prefixlm_batch(b),dict(samples=len(lengths),max_sample_tokens=max(lengths),supervised_tokens=sum(v!=-100 for v in y))
 rng=np.random.default_rng(123+rank);ids=rng.integers(100,10000,n+1).tolist();ids[-1]=2
 seq=[];used=0;row=rank*500
 while used<n:
  il=int(arrays['inst_len'][row]);rl=int(arrays['resp_len'][row]);length=il+rl-1
  if 0<length<=min(max_sample_tokens,n-used):
   a=int(arrays['inst_start'][row]);r=int(arrays['resp_start'][row]);tokens=np.concatenate((arrays['tokens'][a:a+il],arrays['tokens'][r:r+rl])).tolist()
   seq.append((tokens[:-1],[-100]*(il-1)+tokens[il:]));used+=length
  row+=1
  if n-used<32 and used<n:seq.append(([2]*(n-used),[-100]*(n-used)));used=n
 packed={'real':pack(seq),'long':pack([(ids[i:i+max_sample_tokens],ids[i+1:i+max_sample_tokens+1]) for i in range(0,n,max_sample_tokens)]),'dense':pack([(ids[i:i+1024],ids[i+1:i+1025]) for i in range(0,n,1024)])}
 return {k:v[0] for k,v in packed.items()},{k:v[1] for k,v in packed.items()}

def main():
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--shard',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--steps',type=int,default=30);p.add_argument('--max-sample-tokens',type=int,default=16384);p.add_argument('--hf-init',type=Path,help='Initialize disposable model from an evaluated HF export');p.add_argument('--passes',type=int,choices=[2,4],default=2);p.add_argument('--loop', choices=['off','plain','injected'], default='off');p.add_argument('--alpha',type=float,default=1.0);a=p.parse_args()
 rank=int(os.environ['RANK']);world=int(os.environ['WORLD_SIZE']);local=int(os.environ['LOCAL_RANK']);assert world in (8,16)
 torch.set_num_threads(2);torch.cuda.set_device(local);dist.init_process_group('nccl',timeout=datetime.timedelta(seconds=600));device=torch.device('cuda',local);set_accelerator_type('sm100');torch.manual_seed(42)
 cfg=json.loads(a.config.read_text());cfg['arch'].update(qualification_loop=a.loop,qualification_middle_passes=a.passes,qualification_alpha=a.alpha);
 if a.hf_init:
  cfg['arch'].update(hf_snapshot=str(a.hf_init.resolve()),hf_import=True);cfg['resume_checkpoint_path']=None
 config=PretrainConfig(**cfg);gas=config.gradient_accumulation_steps;n=config.global_batch_size//(world*gas)
 assert n==16384 and world*gas==16 and config.fsdp_reshard_after_forward is False
 assert config.fsdp_shard_degree in (None,8) and config.data.target_only and config.arch.attn_type=='causal'
 a.output.mkdir(parents=True,exist_ok=True)
 # Collective sanity and topology evidence precede allocating the full model.
 probe=torch.tensor(float(rank+1),device=device);dist.all_reduce(probe);assert probe.item()==world*(world+1)/2
 meta=V1DatasetMeta(tokenizer_info={},vocab_size=262145,exact_vocab_size=True,max_seq_len=n,total_length=config.global_batch_size*config.training_total_steps)
 model,carry,opt=create_model_and_carry(config,meta,n,device)
 units=[m for m in model.modules() if isinstance(m,FSDPModule)];checkpointed=[i for i,b in enumerate(model.model.layers) if getattr(b,'_v2_checkpoint_installed',False)]
 reshard=[m._get_fsdp_state()._fsdp_param_group._reshard_after_forward for m in units]
 expected={"prelude_eight_middle":[i for i in range(12,24) if i%3!=2],"full":list(range(36)), "prelude_middle":list(range(12,24)), "prelude_half_middle":list(range(12,24,2)), "none":[], "every_sixth":list(range(0,36,6)), "alternating":list(range(0,36,2))}[config.activation_checkpointing]
 assert len(units)==37 and checkpointed==expected and not any(reshard)
 mesh_proofs=[]
 for module in units:
  info=module._get_fsdp_state()._fsdp_param_group.mesh_info
  shard_ranks=dist.get_process_group_ranks(info.shard_process_group)
  replica_ranks=dist.get_process_group_ranks(info.replicate_process_group) if hasattr(info,'replicate_process_group') else [rank]
  if config.fsdp_shard_degree==8:
   assert shard_ranks==list(range((rank//8)*8,(rank//8+1)*8))
   assert replica_ranks==list(range(rank%8,world,8))
  else:assert shard_ranks==list(range(world))
  mesh_proofs.append(dict(shard_ranks=shard_ranks,replica_ranks=replica_ranks))
 assert all(p.dtype==torch.float32 for p in model.parameters())
 proof=dict(rank=rank,world_size=world,host=socket.gethostname(),local_rank=local,config=config.model_dump(),fsdp_units=len(units),mesh_groups=mesh_proofs,reshard_after_forward=reshard,checkpointed_transformer_blocks=checkpointed,master_dtype='float32',use_cuda_autocast=False)
 (a.output/f'configuration-rank{rank}.json').write_text(json.dumps(proof,indent=2,default=str)+'\n')
 # Match production FSDP: BF16 via the mixed precision policy, no outer autocast.
 state=TrainState(model,carry,opt,0,config.training_total_steps,torch.bfloat16,False)
 packs=[make_batches(a.shard,rank+j*world,device,n,a.max_sample_tokens) for j in range(gas)];shapes={k:dict(samples=sum(s[k]["samples"] for _,s in packs),max_sample_tokens=max(s[k]["max_sample_tokens"] for _,s in packs),supervised_tokens=sum(s[k]["supervised_tokens"] for _,s in packs)) for k in packs[0][1]};model.train()
 (a.output/f'packs-rank{rank}.json').write_text(json.dumps(shapes,indent=2)+'\n')
 for i in range(a.steps):
  kind=('real','long','dense')[i%3];dist.barrier();torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats();start=time.perf_counter()
  state.step+=1;lr=update_lr(config,state);metrics,skipped=train_accumulated_batches(config,rank,state,[data[kind] for data,_ in packs],use_compiled=True)
  torch.cuda.synchronize();seconds=time.perf_counter()-start
  assert not skipped and torch.isfinite(metrics['loss'][0]) and torch.isfinite(metrics['grad_norm'][0])
  assert all(t.dtype==torch.float32 for v in opt.state.values() for t in v.values() if isinstance(t,torch.Tensor) and t.is_floating_point())
  row=dict(rank=rank,step=state.step,kind=kind,seconds=seconds,lr=lr,loss_sum=float(metrics['loss'][0]),loss_count=float(metrics['loss'][1]),grad_norm=float(metrics['grad_norm'][0]),peak_allocated=torch.cuda.max_memory_allocated(),peak_reserved=torch.cuda.max_memory_reserved(),free=torch.cuda.mem_get_info()[0],**shapes[kind])
  with (a.output/f'rank{rank}.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
  slow=torch.tensor(seconds,device=device);dist.all_reduce(slow,op=dist.ReduceOp.MAX)
  if rank==0:print(json.dumps({**row,'slowest_rank_seconds':slow.item()}),flush=True)
 (a.output/f'complete-rank{rank}.json').write_text(json.dumps(dict(step=state.step,host=socket.gethostname(),rank=rank))+'\n');dist.barrier();dist.destroy_process_group()
if __name__=='__main__':main()
