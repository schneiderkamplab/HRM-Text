"""Compose pinned veRL config on CPU and report outstanding launch gates."""
import argparse,json,sys
from pathlib import Path
from hydra import compose,initialize_config_dir
from omegaconf import OmegaConf
ROOT=Path(__file__).resolve().parents[1]

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--require-launch-ready',action='store_true');args=ap.parse_args()
    out=ROOT/'logs/analysis/mimir-verl-preparation-20261127'
    root=ROOT/'logs/deployment/verl-mimir-20261127/verl/verl/trainer/config'
    with initialize_config_dir(config_dir=str(root),version_base=None):
        cfg=compose(config_name='ppo_trainer',overrides=[f'hydra.searchpath=[file://{root}]'])
    OmegaConf.set_struct(cfg,True)
    # These two dictionaries are explicit upstream extension points.
    OmegaConf.set_struct(cfg.actor_rollout_ref.model.override_config,False)
    OmegaConf.set_struct(cfg.data.apply_chat_template_kwargs,False)
    cfg=OmegaConf.merge(cfg,OmegaConf.load(ROOT/'config/post_training/mimir_verl_grpo.yaml'))
    # OmegaConf.merge ignores MISSING overrides: do not inherit upstream sample data/model!
    for key in ['actor_rollout_ref.model.path','data.train_files','data.val_files']:
        OmegaConf.update(cfg,key,'???',merge=False)
    assert cfg.data.max_prompt_length+cfg.data.max_response_length<=4096
    assert not cfg.actor_rollout_ref.model.use_remove_padding
    assert not cfg.actor_rollout_ref.rollout.enable_chunked_prefill
    assert not cfg.actor_rollout_ref.rollout.enable_prefix_caching
    OmegaConf.save(cfg,out/'composed-grpo.yaml')
    manifest=json.loads((out/'manifest.json').read_text())
    missing=[key for key,value in manifest['gates'].items() if value is not True]
    report=dict(config_schema_composed=True,launch_ready=not missing,missing_gates=missing,
                note='CPU config composition is not a veRL runtime or GPU qualification')
    (out/'readiness.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    if args.require_launch_ready and missing:sys.exit(2)

if __name__=='__main__':main()
