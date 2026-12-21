"""Scheduler-owned single-node qualification gate and exact disk continuation."""
import argparse,fcntl,hashlib,json,os,signal,subprocess,sys,time
from pathlib import Path
R=Path(__file__).resolve().parent
# Installed beside training.yaml; source script is copied there by preparation.
ROOT=Path('/work/mimir/HRM-Text');PY='/home/ucloud/miniforge3/envs/hrm/bin/python'
sys.path[:0]=[str(R/'code'),str(ROOT)]


def run(command,env,log,timeout):
 with log.open('w') as stream:
  child=subprocess.Popen(command,env=env,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
  try:
   status=child.wait(timeout=timeout)
   if status:raise RuntimeError(f'GPU qualification failed ({status}): {log}')
  finally:
   if child.poll() is None:
    os.killpg(child.pid,signal.SIGTERM)
    try:child.wait(timeout=20)
    except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=20)


def main():
 import yaml
 from scripts.stop_training_at_complete_checkpoint import complete
 from training_suspend.protocol import atomic_write
 manifest=json.loads((R/'migration.json').read_text())
 owner=Path(manifest['ownership_file'])
 assert json.loads(owner.read_text())['owner']==str(R),'Prelude ownership transferred elsewhere'
 source_metadata=Path(manifest['source_checkpoint'])/('fsdp2_'+manifest['source_tag'])/'.metadata'
 assert hashlib.sha256(source_metadata.read_bytes()).hexdigest()==manifest['source_metadata_sha256'],'Source checkpoint metadata changed'
 # A shared lifetime lock prevents another instance starting the same logical run.
 lock=owner.with_suffix('.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);os.set_inheritable(lock.fileno(),True)
 args=sys.argv[1:];cfg=yaml.safe_load((R/'training.yaml').read_text())
 env=dict(os.environ,PYTHONPATH=f'{R}/code:{ROOT}',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',TORCHINDUCTOR_COMPILE_THREADS='2',WANDB_ENTITY='peter-sk-sdu')
 hashes={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [R/'training.yaml',R/'launch.py',*sorted((R/'code').rglob('*.py'))]}
 hashes['source_fingerprints']=hashlib.sha256(Path(manifest['source_fingerprints']).read_bytes()).hexdigest()
 hashes['migration.json']=hashlib.sha256((R/'migration.json').read_bytes()).hexdigest()
 qualification=R/'qualification';qualification.mkdir(exist_ok=True);receipt=qualification/'passed.json'
 if not receipt.exists() or json.loads(receipt.read_text()).get('hashes')!=hashes:
  assert not subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader'],text=True).strip(),'Qualification requires GPUs free of other processes'
  qenv=env|{'WANDB_MODE':'disabled','WANDB_DISABLED':'true'}
  command=[PY,'-m','torch.distributed.run','--standalone','--nproc_per_node=8',str(R/'code/scripts/qualify_prelude_topology_gpu.py'),'--config',str(R/'training.yaml'),'--output',str(qualification),'--shard',manifest['qualification_shard'],'--fingerprints',manifest['source_fingerprints']]
  run(command,qenv,qualification/'fit.log',1200)
  run(command+['--reload'],qenv,qualification/'restart.log',900)
  for rank in range(8):
   for kind in ['fit','restart']:
    assert json.loads((qualification/f'{kind}-passed-rank{rank}.json').read_text())['passed']
  atomic_write(receipt,dict(passed=True,hashes=hashes,time=time.time(),source_step=71000,disposable_updates=7))
 # Always choose complete saved state, never the disposable qualification branch.
 checkpoint=Path(cfg['checkpoint_path']);chosen=None
 if checkpoint.exists():
  for p in sorted(checkpoint.glob('checkpoint_state_*step_*.json'),key=lambda p:int(json.loads(p.read_text())['step']),reverse=True):
   tag=p.stem.removeprefix('checkpoint_state_')
   if complete(checkpoint,tag):chosen=(checkpoint,tag);break
 if chosen is None:chosen=(Path(cfg['resume_checkpoint_path']),cfg['resume_checkpoint_tag'])
 assert complete(*chosen)
 source,tag=chosen
 keys={'resume_checkpoint_path','resume_checkpoint_tag','resume_step','resume_epoch','resume_batch_in_epoch'}
 overrides=[v for v in args if v.split('=',1)[0].lstrip('+') not in keys]
 overrides += [f'resume_checkpoint_path={source}',f'resume_checkpoint_tag={tag}','resume_step=null','resume_epoch=null','resume_batch_in_epoch=null']
 # One CPU backup worker; its nonblocking lock makes repeated launches harmless.
 with (R/'backup.log').open('a') as log:
  subprocess.Popen([PY,str(R/'backup_checkpoints.py')],stdout=log,stderr=subprocess.STDOUT,env=env|{'CUDA_VISIBLE_DEVICES':''},start_new_session=True)
 command=[PY,'-m','torch.distributed.run','--standalone','--nproc_per_node=8',str(R/'code/pretrain.py'),'--config-path',str(R),'--config-name','training',*overrides]
 atomic_write(R/'last-launch.json',dict(command=command,checkpoint=str(source),tag=tag,time=time.time()))
 os.execvpe(PY,command,env)
if __name__=='__main__':main()
