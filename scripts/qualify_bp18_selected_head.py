"""Disposable eight-rank continuation at full BP18; never logs to W&B."""
import os,json,time,argparse
from pathlib import Path
import torch
import torch.distributed as dist
from pretrain import PretrainConfig,init_train,load_train_checkpoint,move_batch_to_device,train_accumulated_batches,update_lr,update_auto_module_rates
from models.accelerator import set_accelerator_type
from models.common import prepare_prefixlm_batch,wrap_tensor
import yaml

def main():
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--steps',type=int,default=520);p.add_argument('--warmup-transition',action='store_true');a=p.parse_args()
 cfg=yaml.safe_load(a.config.read_text());cfg['arch']['target_head_only']=True
 cfg.update(resume_checkpoint_tag='ephemeral_step_49500',resume_checkpoint_path=cfg['checkpoint_path'],checkpoint_path=str(a.output/'disposable-checkpoints'),suspend_after_steps=[],suspend_control_dir=None)
 config=PretrainConfig(**cfg);rank=int(os.environ['RANK']);world=int(os.environ['WORLD_SIZE']);torch.set_num_threads(4);torch.cuda.set_device(int(os.environ['LOCAL_RANK']));dist.init_process_group('nccl');device=torch.device('cuda',int(os.environ['LOCAL_RANK']));set_accelerator_type(config.accelerator_type);torch.manual_seed(config.seed)
 state,loader,meta=init_train(config,rank,world,device);resume=load_train_checkpoint(config,state,rank,32768)
 assert resume and state.step==49500 and state.carry is None and world==8 and config.gradient_accumulation_steps==1 and config.lr_auto
 loader.dataset.set_epoch(resume.start_epoch-1)
 if resume.start_row_cursor is not None:loader.dataset.set_start_row_cursor(resume.start_row_cursor)
 else:loader.dataset.set_start_batch(resume.skip_batches)
 state.model.train();iterator=iter(loader);torch.cuda.reset_peak_memory_stats();observations=[]
 for i in range(a.steps):
  torch.cuda.synchronize();dist.barrier();started=time.perf_counter();raw,info=next(iterator);resume_info=info.pop('resume_info',None)
  supervised=int((raw['labels']!=-100).sum());tokens=raw['labels'].numel()
  batch=prepare_prefixlm_batch(move_batch_to_device(raw,device)|{k:wrap_tensor(torch.tensor(v)) for k,v in info.items()})
  state.step+=1;bp=2+int(min(1,state.step/50000)*16) if a.warmup_transition else 18
  lr=update_lr(config,state);update_auto_module_rates(config,state.model,state.optim,bp)
  metrics,skipped=train_accumulated_batches(config,rank,state,[batch],True,bp_steps=bp)
  torch.cuda.synchronize();elapsed=time.perf_counter()-started
  assert not skipped and torch.isfinite(metrics['loss'][0]),'Nonfinite/skipped step'
  row=dict(step=state.step,seconds=elapsed,loss_sum=float(metrics['loss'][0]),loss_count=float(metrics['loss'][1]),bp_steps=bp,supervised=supervised,tokens=tokens,lr=lr,peak_allocated=torch.cuda.max_memory_allocated(),peak_reserved=torch.cuda.max_memory_reserved(),free=torch.cuda.mem_get_info()[0],resume_info=resume_info)
  observations.append(row)
  with (a.output/f'rank{rank}.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
  if rank==0 and (i%20==0 or i+1==a.steps):print(json.dumps(row),flush=True)
 (a.output/f'rank{rank}.json').write_text(json.dumps(dict(status='passed',rank=rank,steps=a.steps,start_step=49500,end_step=state.step,observations=observations),indent=2)+'\n')
 dist.barrier();dist.destroy_process_group()
if __name__=='__main__':main()
