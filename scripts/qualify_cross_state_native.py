"""Bounded native FA4/FSDP/checkpoint qualification; never suspends production."""
import argparse,json,os,subprocess,sys
from pathlib import Path
import numpy as np
import torch
import torch.distributed as dist
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def owners():
    pids=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True).split()
    return {p:Path(f'/proc/{p}/stat').read_text().rsplit(')',1)[1].split()[19] for p in pids}


def main(config_path,out):
    from pretrain import PretrainConfig,TrainState,create_model_and_carry,train_accumulated_batches,compute_train_extra_args,update_lr,save_sharded_train_state,load_sharded_train_state
    from models.module_learning_rates import update_auto_module_rates
    from dataset_new import V1DatasetMeta
    from models.common import wrap_tensor,prepare_prefixlm_batch
    from models.flash_attention_prefixlm_v2 import compute_aux_seq_tensors_scalars
    before=owners();torch.cuda.set_device(0);free,total=torch.cuda.mem_get_info()
    if free<6*1024**3:raise ValueError('Insufficient bounded qualification headroom')
    torch.cuda.set_per_process_memory_fraction(1024**3/total);torch.set_num_threads(2)
    device=torch.device('cuda',0);dist.init_process_group('nccl',device_id=device)
    try:
        out.mkdir(parents=True,exist_ok=False);cfg=yaml.safe_load(config_path.read_text())
        cfg.update(global_batch_size=128,gradient_accumulation_steps=1,training_total_steps=32,
            checkpoint_path=str(out/'checkpoint'),resume_checkpoint_path=str(out/'checkpoint'),
            resume_checkpoint_tag=None,fsdp_wrap_policy='single_unit',compile_train_batch=True,
            checkpoint_step_interval=None,ephemeral_checkpoint_step_interval=None)
        cfg['arch'].update(hidden_size=128,num_heads=2,n_layers=2,expansion=2)
        config=PretrainConfig.model_validate(cfg);meta=V1DatasetMeta(vocab_size=256,max_seq_len=128,total_length=4096)
        def build():
            torch.manual_seed(23);model,carry,optim=create_model_and_carry(config,meta,128,device)
            return TrainState(model,carry,optim,0,32,torch.bfloat16,False)
        a=build();b=build()
        def batch(step):
            gen=torch.Generator().manual_seed(90+step);raw=torch.randint(1,256,(2,65),generator=gen,dtype=torch.int32)
            labels=raw[:,1:].clone();labels[:,:15]=-100
            arrays,scalars=compute_aux_seq_tensors_scalars(np.array([16,16],np.int32),np.array([48,48],np.int32),128)
            data=dict(inputs=raw[:,:-1].reshape(-1).cuda(),labels=labels.reshape(-1).cuda(),position_ids=torch.arange(64,dtype=torch.int32).repeat(2).cuda())
            data.update({k:torch.from_numpy(v).cuda() for k,v in arrays.items()});data.update({k:wrap_tensor(torch.tensor(v)) for k,v in scalars.items()})
            return prepare_prefixlm_batch(data)
        rows=[]
        def step(state,n):
            state.step=n;update_lr(config,state);extra=compute_train_extra_args(state.model,state);update_auto_module_rates(config,state.model,state.optim,extra['bp_steps'])
            metrics,skipped=train_accumulated_batches(config,0,state,[batch(n)],True,zero_grad_after_step=False,**extra)
            if skipped:raise ValueError('Skipped update')
            for name,p in state.model.named_parameters():
                if p.dtype!=torch.float32 or not torch.isfinite(p.to_local()).all():raise ValueError('Invalid native master '+name)
                if 'cross_injection' in name and (p.grad is None or not torch.isfinite(p.grad.to_local()).all()):raise ValueError('Missing cross-state gradient '+name)
            return dict(update=n,bp_steps=extra['bp_steps'],loss=float(metrics['loss'][0]/metrics['loss'][1]))
        for n in range(1,6):rows.append(step(a,n))
        Path(config.checkpoint_path).mkdir();save_sharded_train_state(config,a,'step_5');load_sharded_train_state(config,b,'step_5')
        x,y=step(a,6),step(b,6);assert x==y,(x,y)
        for (name,p),(other,q) in zip(a.model.named_parameters(),b.model.named_parameters()):
            assert name==other;torch.testing.assert_close(p.to_local(),q.to_local(),rtol=0,atol=0)
            for key,v in a.optim.state[p].items():
                z=b.optim.state[q][key]
                if torch.is_tensor(v):torch.testing.assert_close(v.to_local() if hasattr(v,'to_local') else v,z.to_local() if hasattr(z,'to_local') else z,rtol=0,atol=0)
        after=owners()
        if any(after.get(p)!=v for p,v in before.items()):raise ValueError('Existing production owner changed')
        (out/'result.json').write_text(json.dumps(dict(status='passed',updates=rows,restart=x,
            exact_restart=True,lr_auto=config.lr_auto,peak_bytes=torch.cuda.max_memory_allocated(),
            production_owners_before=before,production_owners_after=after),indent=2)+'\n')
    finally:dist.destroy_process_group()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('config',type=Path);p.add_argument('output',type=Path);a=p.parse_args();main(a.config,a.output)
