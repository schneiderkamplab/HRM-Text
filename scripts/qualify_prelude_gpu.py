"""Disposable Prelude fit/pilot; no scheduler publication or production weights."""
import argparse, hashlib, json, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import torch
import torch.distributed as dist
from dataset_new import V1DatasetMeta
from models.accelerator import set_accelerator_type
from models.common import wrap_tensor, prepare_prefixlm_batch
from models.flash_attention_prefixlm_v2 import compute_aux_seq_tensors_scalars
from pretrain import (PretrainConfig, TrainState, create_model_and_carry, train_accumulated_batches,
                      update_lr, save_train_checkpoint, load_train_checkpoint)


def batches(rank, device):
    n = 32768
    shard = Path('data/experiments/prelude-dfm15-epoch0-safe256/shards/000000000000-000000050000')
    receipt = json.loads((shard/'complete.json').read_text())
    arrays = {}
    for name, digest in receipt['files'].items():
        assert hashlib.sha256((shard/name).read_bytes()).hexdigest() == digest, name
        arrays[name[:-4]] = np.load(shard/name, mmap_mode='r')
    def pack(sequences):
        ids, labels, lengths = [], [], []
        for x,y in sequences:
            ids.extend(x); labels.extend(y); lengths.append(len(x))
        assert len(ids) == n
        tensors, scalars = compute_aux_seq_tensors_scalars(np.zeros(len(lengths),np.int32), np.array(lengths,np.int32),n)
        b = {k:torch.from_numpy(v).to(device) for k,v in tensors.items()}
        b.update({k:wrap_tensor(torch.tensor(v)) for k,v in scalars.items()})
        b.update(inputs=torch.tensor(ids,device=device),labels=torch.tensor(labels,device=device),
                 position_ids=torch.cat([torch.arange(k,device=device) for k in lengths]))
        return prepare_prefixlm_batch(b)
    rng=np.random.default_rng(123+rank)
    ids=rng.integers(100,10000,n+1).tolist();ids[-1]=2
    long=pack([(ids[:-1],[-100]*16383+ids[16384:])])
    dense=pack([(ids[i:i+1024],ids[i+1:i+1025]) for i in range(0,n,1024)])
    seq=[]; used=0; row=rank*500
    while used<n:
        il=int(arrays['inst_len'][row]);rl=int(arrays['resp_len'][row]);length=il+rl-1
        if 0<length<=n-used:
            a=int(arrays['inst_start'][row]);r=int(arrays['resp_start'][row])
            x=np.concatenate((arrays['tokens'][a:a+il],arrays['tokens'][r:r+rl])).tolist()
            seq.append((x[:-1],[-100]*(il-1)+x[il:]));used+=length
        row+=1
        if n-used<32:
            seq.append(([2]*(n-used),[-100]*(n-used)));used=n
    return {'real':pack(seq),'long':long,'dense':dense}


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--mode',choices=['none','full','alternating','every_sixth','every_twelfth'],required=True)
    p.add_argument('--reshard',action='store_true');p.add_argument('--cycle-cases',action='store_true');p.add_argument('--steps',type=int,default=3);p.add_argument('--save',action='store_true');p.add_argument('--resume',action='store_true');a=p.parse_args()
    rank=int(os.environ['RANK']);world=int(os.environ['WORLD_SIZE']);assert world==8
    torch.set_num_threads(2);torch.cuda.set_device(int(os.environ['LOCAL_RANK']));dist.init_process_group('nccl')
    device=torch.device('cuda',int(os.environ['LOCAL_RANK']));set_accelerator_type('sm100');torch.manual_seed(42)
    cfg=json.loads(Path('config/experiments/prelude_dfm15_qualification.json').read_text())['recipe']
    cfg.update(activation_checkpointing=a.mode,training_total_steps=10000,checkpoint_path=str(a.output/'checkpoints'))
    if a.reshard:cfg['fsdp_reshard_after_forward']=True
    if a.resume:cfg.update(resume_checkpoint_path=cfg['checkpoint_path'],resume_checkpoint_tag='step_50')
    config=PretrainConfig(**cfg);a.output.mkdir(parents=True,exist_ok=True);Path(config.checkpoint_path).mkdir(exist_ok=True)
    meta=V1DatasetMeta(tokenizer_info={},vocab_size=262145,exact_vocab_size=True,max_seq_len=32768,total_length=262144*10000)
    model,carry,opt=create_model_and_carry(config,meta,32768,device)
    if rank == 0:
        from torch.distributed.fsdp import FSDPModule
        proof=dict(config=config.model_dump(),checkpointed_blocks=[i for i,b in enumerate(model.model.layers) if getattr(b,'_v2_checkpoint_installed',False)],fsdp_units=sum(isinstance(m,FSDPModule) for m in model.modules()))
        (a.output/'configuration.json').write_text(json.dumps(proof,indent=2,default=str))
    state=TrainState(model,carry,opt,0,10000,torch.bfloat16,True)
    if a.resume:
        restored=load_train_checkpoint(config,state,rank,32768);assert restored and state.step==50
    data=batches(rank,device);model.train();torch.cuda.reset_peak_memory_stats()
    for i in range(a.steps):
        kind=('real','long','dense')[i%3] if a.steps<=3 or a.cycle_cases else ('long' if i%25==1 else 'dense' if i%25==2 else 'real')
        dist.barrier();torch.cuda.synchronize();start=time.perf_counter()
        state.step+=1;lr=update_lr(config,state)
        metrics,skipped=train_accumulated_batches(config,rank,state,[data[kind]],use_compiled=True)
        torch.cuda.synchronize();elapsed=time.perf_counter()-start
        assert not skipped and torch.isfinite(metrics['loss'][0])
        row=dict(step=state.step,kind=kind,seconds=elapsed,lr=lr,loss_sum=float(metrics['loss'][0]),loss_count=float(metrics['loss'][1]),grad_norm=float(metrics['grad_norm'][0]),peak_allocated=torch.cuda.max_memory_allocated(),peak_reserved=torch.cuda.max_memory_reserved(),free=torch.cuda.mem_get_info()[0])
        if a.resume and i == 0:
            expected=json.loads((a.output/f'expected-restart-rank{rank}.json').read_text())
            assert row['step']==expected['step'] and row['lr']==expected['lr']
            assert abs(row['loss_sum']/row['loss_count']-expected['loss'])<1e-5, (row,expected)
            assert abs(row['grad_norm']-expected['grad_norm'])<max(1e-4,abs(expected['grad_norm'])*.02), (row,expected)
        with (a.output/f'rank{rank}.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
        if rank==0:print(json.dumps(row),flush=True)
    if a.save:
        save_train_checkpoint(config,state,'step_50',0,50,rank,local_batch_size=32768)
        # One disposable uninterrupted reference update; restart repeats it.
        state.step+=1;lr=update_lr(config,state)
        metrics,skipped=train_accumulated_batches(config,rank,state,[data['real']],use_compiled=True)
        assert not skipped
        (a.output/f'expected-restart-rank{rank}.json').write_text(json.dumps(dict(step=state.step,lr=lr,loss=float(metrics['loss'][0]/metrics['loss'][1]),grad_norm=float(metrics['grad_norm'][0]))))
        state.step-=1
    if a.resume:
        from scripts.check_prelude_distributed_parity import check
        check(cfg,a.output,device)
    (a.output/f'complete-{state.step}-rank{rank}.json').write_text(json.dumps(dict(step=state.step,mode=a.mode,restarted=a.resume)))
    dist.barrier();dist.destroy_process_group()
if __name__=='__main__':main()
