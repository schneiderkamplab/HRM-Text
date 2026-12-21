import json,re,sys,time
from pathlib import Path
import yaml
ROOT=Path.cwd();sys.path.insert(0,str(ROOT))
from training_suspend.protocol import read_json,atomic_write,validate_process
remote='/work/mimir/' in str(ROOT);out=ROOT/'logs/repairs'/('mimir-cross-sqrt-20261126' if remote else 'dfm-cross-sqrt-fullbp-20261126');r=read_json(out/'preflight.json');root=Path(r['control_root']);active=Path(read_json(root/'active.json')['control_dir'])
launch=read_json(active/'launch.json');assert len(launch['ranks'])==8
for rank in launch['ranks']:validate_process(rank)
config=yaml.safe_load((Path(r['checkpoint_root'])/'all_config.yaml').read_text())
assert config['lr_auto'] and config['lr_auto_scaling']=='sqrt' and config['arch']['recurrent_cross_attention'] and config['arch']['H_cycles']==3 and config['arch']['L_cycles']==5 and config['arch']['bp_max_steps']==18
assert config['arch']['bp_min_steps']==(2 if remote else 18)
assert (config['arch']['bp_warmup_ratio']>0) if remote else config['arch']['bp_warmup_ratio']==0
assert config['gradient_accumulation_steps']==1 and config['epochs']==3 and config['lr_warmup_steps']==5000
with (root/'training.log').open('rb') as f:f.seek(max(0,f.seek(0,2)-200000));tail=f.read().decode(errors='replace')
steps=re.findall(r'(\d+)/1139289',tail);assert steps and int(steps[-1])>=100
speeds=re.findall(r'([\d.]+)it/s',tail);memory=re.findall(r'max_allocated=([\d.]+) MiB',tail)
checkpoint_steps=[int(read_json(p)['step']) for p in Path(r['checkpoint_root']).glob('checkpoint_state_*.json')]
policy=read_json(root/'watchdog-policy.json') if (root/'watchdog-policy.json').exists() else None
contract=read_json(root/'recovery-contract.json') if (root/'recovery-contract.json').exists() else None
if contract:
 if 'epoch_data' not in contract:
  from training_suspend.recovery import contract_data_matches,data_identity
  assert contract_data_matches(config,contract)
  expanded=dict(contract,epoch_data={str(e):data_identity(config,e) for e in range(1,4)})
  assert read_json(root/'recovery-contract.json')==contract
  atomic_write(out/'recovery-contract.before-epoch-pins.json',contract)
  atomic_write(root/'recovery-contract.json',expanded);contract=expanded
 assert len(contract['epoch_data'])==3
 assert policy['enabled']
 policy['recovery_healthy_seconds']=120;atomic_write(root/'watchdog-policy.json',policy)
receipt=dict(time=time.time(),run=r['run'],optimizer_step=int(steps[-1]),last_tqdm_updates_per_second=float(speeds[-1]) if speeds else None,max_logged_allocated_mib=max(map(float,memory)) if memory else None,live_ranks=8,bp_min_steps=config['arch']['bp_min_steps'],bp_max_steps=18,lr_auto_scaling='sqrt',checkpoint_completed_step=max(checkpoint_steps,default=0),recovery_enrolled=bool(contract),three_epoch_data_pins=bool(contract))
atomic_write(out/'progress-verified.json',receipt);print(json.dumps(receipt),flush=True)
