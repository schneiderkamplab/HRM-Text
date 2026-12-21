"""Small exact Qwen3 reference for the production BF16/FA4/FSDP path."""
import json
import numpy as np
import torch
import torch.distributed as dist
from transformers import Qwen3Config, Qwen3ForCausalLM
from torch.distributed.checkpoint.state_dict import set_model_state_dict, StateDictOptions
from dataset_new import V1DatasetMeta
from pretrain import PretrainConfig, TrainState, create_model_and_carry, train_accumulated_batches
from models.common import wrap_tensor, prepare_prefixlm_batch
from models.flash_attention_prefixlm_v2 import compute_aux_seq_tensors_scalars


def check(recipe, destination, device):
    rank=dist.get_rank();world=dist.get_world_size();torch.manual_seed(731)
    hc=Qwen3Config(vocab_size=257,hidden_size=128,intermediate_size=256,num_hidden_layers=2,
                  num_attention_heads=2,num_key_value_heads=1,head_dim=64,rms_norm_eps=1e-6,
                  rope_theta=20000000,tie_word_embeddings=False,attention_dropout=0)
    hc._attn_implementation='eager'
    reference=Qwen3ForCausalLM(hc).float()
    gas=recipe.get('gradient_accumulation_steps',1)
    cfg=dict(recipe);cfg.update(arch=dict(name='prelude@PreludeModel',head='prelude@PreludeHead',hf_config=hc.to_dict(),hf_import=False,head_chunk_size=16,attn_type='causal'),activation_checkpointing='full',global_batch_size=world*16*gas,gradient_clip_norm=1e9)
    config=PretrainConfig(**cfg)
    meta=V1DatasetMeta(tokenizer_info={},vocab_size=257,exact_vocab_size=True,max_seq_len=16,total_length=world*16)
    model,carry,opt=create_model_and_carry(config,meta,16,device)
    weights={('embed_tokens.weight' if k=='model.embed_tokens.weight' else k):v for k,v in reference.state_dict().items()}
    set_model_state_dict(model,weights,options=StateDictOptions(full_state_dict=True,broadcast_from_rank0=True))
    ids=(torch.arange(world*gas*16).reshape(world*gas,16)*7+3)%257
    labels=(ids+7)%257
    for r in range(world*gas):labels[r,:(r%14)+1]=-100
    logits=reference(ids).logits
    loss=torch.nn.functional.cross_entropy(logits.flatten(0,1),labels.flatten())
    loss.backward()
    tensors,scalars=compute_aux_seq_tensors_scalars(np.zeros(1,np.int32),np.array([16],np.int32),16)
    batch={k:torch.from_numpy(v).to(device) for k,v in tensors.items()}
    batch.update({k:wrap_tensor(torch.tensor(v)) for k,v in scalars.items()})
    batch.update(inputs=ids[rank].to(device),labels=labels[rank].to(device),position_ids=torch.arange(16,device=device))
    batch=prepare_prefixlm_batch(batch)
    with torch.no_grad(),torch.autocast('cuda',dtype=torch.bfloat16):
        actual=model(carry=None,batch={k:v for k,v in batch.items() if k!='labels'})[1].float().cpu()
    torch.testing.assert_close(actual,logits[rank].detach(),atol=.01,rtol=.04)
    state=TrainState(model,carry,opt,0,10000,torch.bfloat16,True)
    batches=[batch]
    for i in range(1,gas):
        batches.append(batch|{'inputs':ids[rank+i*world].to(device),'labels':labels[rank+i*world].to(device)})
    metrics,skipped=train_accumulated_batches(config,rank,state,batches,use_compiled=False,zero_grad_after_step=False)
    assert not skipped
    loss_pair=torch.stack([metrics['loss'][0],metrics['loss'][1].float()]);dist.all_reduce(loss_pair)
    actual_loss=float(loss_pair[0]/loss_pair[1]);assert abs(actual_loss-float(loss.detach()))<.01
    error=0.;norm=0.;worst=0.
    expected=dict(reference.named_parameters())
    for name,p in model.named_parameters():
        assert p.dtype==torch.float32 and p.grad.dtype==torch.float32
        gradient=p.grad.full_tensor().cpu()
        target=expected['model.embed_tokens.weight' if name=='embed_tokens.weight' else name].grad
        delta=(gradient-target).square().sum().item();base=target.square().sum().item()
        error+=delta;norm+=base;worst=max(worst,(delta/max(base,1e-20))**.5)
    relative=(error/norm)**.5
    assert relative<.04,(relative,worst)
    assert all(v['exp_avg'].dtype==torch.float32 and v['exp_avg_sq'].dtype==torch.float32 for v in opt.state.values())
    report=dict(status='passed',world_size=world,logits_max_abs=float((actual-logits[rank].detach()).abs().max()),loss_actual=actual_loss,loss_reference=float(loss.detach()),gradient_relative_l2=relative,worst_parameter_relative_l2=worst,master_and_optimizer_dtype='float32',compute='bfloat16',attention='FA4 causal')
    (destination/f'distributed-parity-rank{rank}.json').write_text(json.dumps(report,indent=2))
    del model,opt,state,reference
    torch.cuda.empty_cache()
