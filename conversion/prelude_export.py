"""Strict CPU export of native Prelude checkpoints to standard HF Qwen3."""
import json
from pathlib import Path
import torch
import torch.distributed.checkpoint as dcp
from safetensors.torch import save_file
from transformers import AutoTokenizer
from models.prelude import PreludeModel, PreludeHead
from simple_inference_engine import resolve_checkpoint_tag


def export_checkpoint(ckpt_path, epoch, tag, out_dir, cfg, tokenizer_path, config_only=False):
    if cfg.get('qualification_loop', 'off') != 'off':
        raise ValueError('A loop-aware export is required')
    ckpt_path,out_dir=Path(ckpt_path),Path(out_dir)
    tokenizer_path=Path(tokenizer_path)
    tokenizer=AutoTokenizer.from_pretrained(tokenizer_path.parent if tokenizer_path.is_file() else tokenizer_path,
                                          local_files_only=True)
    with torch.device('meta'):
        model=PreludeHead(PreludeModel(cfg),{'hf_import':False})
    config=dict(model.model.config)
    config["prefix_lm"] = False
    if len(tokenizer)!=config['vocab_size']:
        raise ValueError('Export tokenizer vocabulary does not match Prelude checkpoint')
    if out_dir.exists() and any(p.name not in ('phase_progress.json',) for p in out_dir.iterdir()):
        raise ValueError('Refusing to overwrite an existing Prelude export')
    out_dir.mkdir(parents=True,exist_ok=True)
    (out_dir/'config.json').write_text(json.dumps(config,indent=2)+'\n')
    tokenizer.save_pretrained(out_dir)
    stops=[tokenizer.convert_tokens_to_ids(t) for t in ('<eos>','<turn|>','<|tool_response>')]
    (out_dir/'generation_config.json').write_text(json.dumps({'bos_token_id':tokenizer.bos_token_id,
        'pad_token_id':tokenizer.pad_token_id,'eos_token_id':stops},indent=2)+'\n')
    if config_only:return
    resolved,fmt=resolve_checkpoint_tag(str(ckpt_path),epoch,tag)
    if fmt=='unsharded':
        checkpoint=torch.load(ckpt_path/f'unsharded_{resolved}.pt',map_location='cpu',weights_only=False,mmap=True)
        state=checkpoint['model']
    else:
        path=ckpt_path/f'fsdp2_{resolved}'
        metadata=dcp.FileSystemReader(path).read_metadata()
        keys={k.removeprefix('model.') for k in metadata.state_dict_metadata if k.startswith('model.')}
        if keys!=set(model.state_dict()):
            raise ValueError('DCP model parameter inventory mismatch')
        state={k:torch.empty(v.shape,dtype=torch.float32) for k,v in model.state_dict().items()}
        dcp.load({'model':state},checkpoint_id=path,no_dist=True)
    model.load_state_dict(state,strict=True,assign=True)
    hf_state={k:v.detach().cpu().contiguous() for k,v in model.hf_state_dict().items()}
    from conversion.convert_to_hf import validate_hf_state
    validate_hf_state(out_dir,hf_state)
    save_file(hf_state,out_dir/'model.safetensors')
