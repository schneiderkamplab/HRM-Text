"""Disposable full-checkpoint eight-GPU GAS2 load, fit and disk-restart proof."""
import argparse, datetime, json, os, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import torch
import torch.distributed as dist
import yaml
from dataset_new import V1DatasetMeta
from models.accelerator import set_accelerator_type
from pretrain import PretrainConfig,TrainState,create_model_and_carry,load_train_checkpoint,train_accumulated_batches,update_lr,save_train_checkpoint
from scripts.qualify_prelude_multinode import make_batches
from scripts.prelude_checkpoint_fingerprint import local_hashes


def main():
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--shard',type=Path,required=True);p.add_argument('--fingerprints',type=Path,required=True);p.add_argument('--reload',action='store_true');a=p.parse_args()
 rank=int(os.environ['RANK']);local=int(os.environ['LOCAL_RANK']);assert int(os.environ['WORLD_SIZE'])==8
 torch.set_num_threads(2);torch.cuda.set_device(local);dist.init_process_group('nccl',timeout=datetime.timedelta(seconds=600));device=torch.device('cuda',local);set_accelerator_type('sm100')
 raw=yaml.safe_load(a.config.read_text());raw['checkpoint_path']=str(a.output/'checkpoint');raw['suspend_control_dir']=None;raw['suspend_after_steps']=[];raw['wandb_run_id']=None
 if a.reload:raw.update(resume_checkpoint_path=str(a.output/'checkpoint'),resume_checkpoint_tag='step_71006')
 config=PretrainConfig(**raw);assert config.gradient_accumulation_steps==2 and config.global_batch_size==262144 and config.prelude_packing_world_size==16
 a.output.mkdir(parents=True,exist_ok=True)
 if not a.reload:
  from scripts.check_prelude_distributed_parity import check
  check(raw,a.output,device)
 meta=V1DatasetMeta(tokenizer_info={},vocab_size=262145,exact_vocab_size=True,max_seq_len=16384,total_length=262144*534406)
 model,carry,opt=create_model_and_carry(config,meta,16384,device);state=TrainState(model,carry,opt,0,534406,torch.bfloat16,False)
 resumed=load_train_checkpoint(config,state,rank,16384);assert state.step==(71006 if a.reload else 71000)
 actual=local_hashes(model,opt)
 expected=json.loads((a.output/f'after-rank{rank}.json' if a.reload else a.fingerprints).read_text())
 assert actual and all(expected.get(k)==v for k,v in actual.items()),'Loaded model/AdamW tensors differ from saved bytes'
 assert len([k for k in actual if k.startswith('model.')])==399
 dist.barrier()
 # Keep all qualification checkpoints isolated from the production row cursor.
 if rank==0:(a.output/'checkpoint').mkdir(exist_ok=True)
 dist.barrier()
 batches=[];shapes=[]
 for virtual_rank in [rank,rank+8]:
  b,s=make_batches(a.shard,virtual_rank,device,16384,16384);batches.append(b);shapes.append(s)
 model.train()
 for i in range(1 if a.reload else 6):
  kind=('real','long','dense')[i%3];dist.barrier();torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats();start=time.monotonic()
  state.step+=1;lr=update_lr(config,state);metrics,skipped=train_accumulated_batches(config,rank,state,[b[kind] for b in batches],use_compiled=True)
  torch.cuda.synchronize();assert not skipped and torch.isfinite(metrics['loss'][0]) and torch.isfinite(metrics['grad_norm'][0])
  row=dict(step=state.step,kind=kind,seconds=time.monotonic()-start,lr=lr,loss=float(metrics['loss'][0]/metrics['loss'][1]),grad_norm=float(metrics['grad_norm'][0]),peak_allocated=torch.cuda.max_memory_allocated(),peak_reserved=torch.cuda.max_memory_reserved())
  with (a.output/f'{"reload" if a.reload else "fit"}-rank{rank}.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
 if not a.reload:
  save_train_checkpoint(config,state,'step_71006',1,12,rank,local_batch_size=16384,batch_in_epoch_exact=False,resume_info=dict(global_row_start=54246542,global_row_end=54246542,global_numseq=0,global_batch_totlen=0))
  (a.output/f'after-rank{rank}.json').write_text(json.dumps(local_hashes(model,opt)))
 (a.output/f'{"restart" if a.reload else "fit"}-passed-rank{rank}.json').write_text(json.dumps(dict(passed=True,step=state.step,loaded_tensor_chunks=len(actual))))
 dist.barrier();dist.destroy_process_group()
if __name__=='__main__':main()
