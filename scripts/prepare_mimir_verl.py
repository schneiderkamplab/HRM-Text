"""CPU-only baseline/evidence preparation. Does not install, schedule or launch RL."""
import argparse,hashlib,json,shutil,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import torch
from safetensors.torch import load_file,save_file
from transformers import AutoConfig,AutoModelForCausalLM
from post_training.mimir_verl.weights import split_weights,pack_weights
from scripts.stop_training_at_complete_checkpoint import complete


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        while block:=f.read(8*1024*1024):h.update(block)
    return h.hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=ROOT/'logs/analysis/mimir-verl-preparation-20261127');args=ap.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    source=Path('/work/dfm/euroeval-runs/mimir-v1.8-3800000-validation/model')
    upstream=ROOT/'logs/deployment/verl-mimir-20261127/verl'
    revision=subprocess.check_output(['git','-C',str(upstream),'rev-parse','HEAD'],text=True).strip()
    assert revision=='f4fb2b63fd00af9bf4c9f584c336436e3cdbc72c'
    target=out/'baseline-hf-split'
    if target.exists():raise RuntimeError('Refusing to overwrite prepared baseline')
    target.mkdir()
    pins={p.name:dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size) for p in source.iterdir() if p.is_file()}
    for name in ('config.json','tokenizer.json','tokenizer_config.json','chat_template.jinja'):
        shutil.copy2(source/name,target/name)
    cfg=AutoConfig.from_pretrained(source,local_files_only=True)
    assert cfg.prefix_lm and cfg.max_position_embeddings==4096
    assert cfg.num_key_value_heads==cfg.num_attention_heads
    state=load_file(source/'model.safetensors',device='cpu');split=split_weights(state)
    packed=pack_weights(split);assert state.keys()==packed.keys()
    assert all(torch.equal(v,packed[k]) for k,v in state.items())
    del packed
    with torch.device('meta'):model=AutoModelForCausalLM.from_config(cfg)
    expected=model.state_dict();assert expected.keys()==split.keys(),(expected.keys()-split.keys(),split.keys()-expected.keys())
    assert all(expected[k].shape==v.shape for k,v in split.items())
    save_file(split,target/'model.safetensors',metadata={'format':'pt'})
    split_sha=sha(target/'model.safetensors')
    print('Baseline weights split; all tensors round-trip exactly',flush=True)
    evidence=out/'evidence';evidence.mkdir(exist_ok=True);evidence_pins={}
    for name in ('post-training-campaign-audit.json','regeneration-paired-comparison.json','regeneration-findings.json'):
        p=Path('/work/dfm/smarteval/artifacts')/name;shutil.copy2(p,evidence/name);evidence_pins[name]=sha(evidence/name)
    native=ROOT/'incoming/mimir-xl-20261015/checkpoints/dfm15/XL-from-dfm14-epoch1';tag='step_3800000'
    native_state=native/f'checkpoint_state_{tag}.json';assert complete(native,tag)
    fork=ROOT/'logs/deployment/dfm15-daen-cross-20261124'
    files=[fork/'transformers/src/transformers/models/hrm_text/modeling_hrm_text.py',fork/'vllm/vllm/model_executor/models/hrm_text.py',Path('/work/dfm/Mimir/provenance/forks.json'),Path('/work/dfm/Mimir/patches/vllm.patch')]
    import transformers
    manifest=dict(schema='mimir-verl-preparation-v1',created_at=time.time(),status='cpu_prepared_not_rl_qualified',
        baseline=dict(source=str(source),pins=pins,hf_split=str(target),hf_split_sha256=split_sha,tensor_count=len(split),
            tensor_roundtrip_exact=True,context=4096,architecture=cfg.to_dict()),
        native_candidate=dict(path=str(native),tag=tag,complete=True,state_sha256=sha(native_state),
            matching_export_tensor_provenance='not independently reconstructed from native EMA; RL baseline is pinned evaluated export'),
        upstream=dict(url='https://github.com/verl-project/verl',revision=revision,version=(upstream/'verl/version/version').read_text().strip()),
        serving=dict(primary='existing custom vLLM HrmText implementation',fork_files={str(p):sha(p) for p in files},
            llama_cpp='optional offline regression only; not initial on-policy rollout backend'),
        environment=dict(cpu_test_transformers=transformers.__version__,cpu_test_torch=torch.__version__,
            verl_transformers_requirement='>=5.5.3,!=5.6.0,<5.19',dependency_compatible=False,
            resolution='isolated fork port/version qualification required; never replace live environments'),
        evidence=dict(files=evidence_pins,result_ids=['b3aa8d49f01e48109740d77ce9e65a54','7897177f551149ae93fe6dbb7a652eaa']),
        gates={k:False for k in ['selected_sft_parent','reviewed_training_development_confirmation_data','reviewed_reward_discrepancy_ledger',
            'isolated_dependency_resolution','verl_v1_prompt_boundary_plumbing','actor_reference_rollout_logprob_parity',
            'vllm_live_weight_update_and_cache_reset','distributed_gradients_shared_weights','rl_optimizer_rng_dataloader_resume',
            'scheduler_resource_and_checkpoint_plan']})
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Prepared',out/'manifest.json',flush=True)

if __name__=='__main__':main()
