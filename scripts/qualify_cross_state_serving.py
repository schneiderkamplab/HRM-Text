"""Bounded native cross-state prefill/decode and packed-mask qualification."""
import argparse,json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import torch
import torch.distributed as dist
import yaml
from scripts.qualify_cross_state_native import owners


def main(config_path,checkpoint,output):
    from pretrain import PretrainConfig,TrainState,create_model_and_carry,load_sharded_train_state
    from dataset_new import V1DatasetMeta
    from models.common import wrap_tensor,prepare_prefixlm_batch
    from models.flash_attention_prefixlm_v2 import compute_aux_seq_tensors_scalars
    before=owners();torch.cuda.set_device(0);free,total=torch.cuda.mem_get_info()
    if free<6*1024**3:raise ValueError('Insufficient qualification headroom')
    torch.cuda.set_per_process_memory_fraction(1024**3/total);torch.set_num_threads(2)
    device=torch.device('cuda',0);dist.init_process_group('nccl',device_id=device)
    try:
        cfg=yaml.safe_load(config_path.read_text());cfg.update(global_batch_size=128,gradient_accumulation_steps=1,training_total_steps=32,resume_checkpoint_path=str(checkpoint),fsdp_wrap_policy='single_unit')
        cfg['arch'].update(hidden_size=128,num_heads=2,n_layers=2,expansion=2)
        config=PretrainConfig.model_validate(cfg);meta=V1DatasetMeta(vocab_size=256,max_seq_len=128,total_length=4096)
        model,carry,optim=create_model_and_carry(config,meta,128,device);state=TrainState(model,carry,optim,5,32,torch.bfloat16,False)
        load_sharded_train_state(config,state,'step_5');model.eval();torch.manual_seed(32)
        ids=torch.randint(1,256,(16,),device=device,dtype=torch.int32)
        def packed(tokens,lengths,prefixes):
            arrays,scalars=compute_aux_seq_tensors_scalars(np.array(prefixes,np.int32),np.array([n-p for n,p in zip(lengths,prefixes)],np.int32),len(tokens))
            data=dict(inputs=tokens,position_ids=torch.cat([torch.arange(n,device=device,dtype=torch.int32) for n in lengths]))
            data.update({k:torch.from_numpy(v).to(device) for k,v in arrays.items()});data.update({k:wrap_tensor(torch.tensor(v)) for k,v in scalars.items()})
            return prepare_prefixlm_batch(data)
        with torch.no_grad():
            reference=model(None,packed(ids,[8,8],[4,4]),bp_steps=8)[1]
            changed=ids.clone();changed[7:]=(changed[7:]+23)%255+1
            altered=model(None,packed(changed,[8,8],[4,4]),bp_steps=8)[1]
            torch.testing.assert_close(reference[:7],altered[:7],rtol=0,atol=0)
            cache=model.create_cache(max_batch_size=1,max_seq_len=16,dtype=torch.bfloat16,device=device)
            model(None,dict(inputs=ids[:4].unsqueeze(0),position_ids=torch.arange(4,device=device),cache=cache,cache_lengths=torch.zeros(1,device=device,dtype=torch.int32)),bp_steps=8)
            errors=[]
            for pos in range(4,8):
                actual=model(None,dict(inputs=ids[pos:pos+1].unsqueeze(0),position_ids=torch.tensor([[pos]],device=device),cache=cache,cache_lengths=torch.tensor([pos],device=device,dtype=torch.int32)),bp_steps=8)[1][0,0]
                expected=reference[pos];rel=float((actual.float()-expected.float()).norm()/expected.float().norm())
                if not torch.isfinite(actual).all() or rel>.02:raise ValueError('Native cached decoding differs from packed execution: '+str(rel))
                errors.append(rel)
        after=owners()
        if any(after.get(p)!=v for p,v in before.items()):raise ValueError('Production owner changed')
        output.write_text(json.dumps(dict(status='passed',packed_future_and_cross_example_isolation='exact',decode_relative_l2=errors,peak_bytes=torch.cuda.max_memory_allocated(),production_owners_before=before,production_owners_after=after),indent=2)+'\n')
    finally:dist.destroy_process_group()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('config',type=Path);p.add_argument('checkpoint',type=Path);p.add_argument('output',type=Path);a=p.parse_args();main(a.config,a.checkpoint,a.output)
