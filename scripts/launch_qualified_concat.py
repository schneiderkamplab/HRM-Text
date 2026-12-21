"""Scheduler-owned qualification before the fresh concatenated-attention run."""
import argparse,hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.launch_qualified_sandwich import run
from training_suspend.protocol import atomic_write

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--config',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('command',nargs=argparse.REMAINDER);a=ap.parse_args();command=a.command[1:] if a.command[:1]==['--'] else a.command
 out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);base=a.config.resolve().parent;code=base/'code';serving=base/'serving'
 files=[a.config,Path(__file__),code/'scripts/qualify_concat_serving.py',code/'pretrain.py',code/'models/cross_state_injection.py',code/'models/baselines/hrm_nocarry_bp_warmup.py',serving/'transformers/src/transformers/models/mimir2/modeling_mimir2.py',serving/'vllm/vllm/model_executor/models/mimir2.py']
 hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files};receipt=out/'passed.json'
 if not receipt.exists() or json.loads(receipt.read_text()).get('hashes')!=hashes:
  from training_suspend.controller import CudaBackend
  if CudaBackend('/home/ucloud/miniforge3/envs/cuda-checkpoint-test/bin/cuda-checkpoint').memory():raise RuntimeError('Qualification requires scheduler-owned empty GPUs')
  env={**os.environ,'WANDB_MODE':'disabled','WANDB_DISABLED':'true','OMP_NUM_THREADS':'2','VLLM_USE_FLASHINFER_SAMPLER':'0','FLASHINFER_DISABLE_VERSION_CHECK':'1','VLLM_WORKER_MULTIPROC_METHOD':'spawn','PYTHONPATH':':'.join(map(str,[code,serving/'deps',serving/'transformers/src',serving/'vllm',ROOT]))}
  for k in ['LD_PRELOAD','TRAINING_SUSPEND_NCCL_SHIM','NCCL_CHECKPOINT_KVS_PATH']:env.pop(k,None)
  gpus=env.get('CUDA_VISIBLE_DEVICES','0,1,2,3,4,5,6,7').split(',');single={**env,'CUDA_VISIBLE_DEVICES':gpus[0]}
  # No CUDA checkpoint/offload fault tests. Native DCP save/reload is exercised.
  run([sys.executable,'-m','torch.distributed.run','--standalone','--nproc_per_node=1',str(code/'scripts/qualify_cross_state_native.py'),str(a.config.resolve()),str(out/'native')],single,out/'native.log',1200)
  run([sys.executable,str(code/'scripts/qualify_concat_serving.py'),'--output',str(out/'serving')],single,out/'serving.log',1200)
  smoke=out/'full-size';smoke.mkdir(exist_ok=True)
  run([sys.executable,'-m','torch.distributed.run','--standalone',f'--nproc_per_node={len(gpus)}',str(code/'pretrain.py'),'--config-path',str(base),'--config-name',a.config.stem,f'checkpoint_path={smoke}','run_name=concat-fullbp-qualification','wandb_run_id=null','stop_after_step=2','suspend_after_steps=[]','suspend_control_dir=null','arch.bp_min_steps=18','arch.bp_warmup_ratio=0','log_interval=1','memory_log_interval=1'],env,out/'full-size.log',1800)
  from scripts.stop_training_at_complete_checkpoint import complete
  assert complete(smoke,'step_2'),'Missing full-size DCP checkpoint'
  assert json.loads((out/'native/result.json').read_text())['status']=='passed'
  assert json.loads((out/'serving/parity.json').read_text())['passed']
  atomic_write(receipt,dict(passed=True,hashes=hashes,time=time.time(),full_size_bp=18,full_size_updates=2))
 os.execvpe(command[0],command,os.environ)
if __name__=='__main__':
 try:main()
 except Exception as error:
  from scripts.concat_qualification_fallback import publish
  output=Path(sys.argv[sys.argv.index('--output')+1])
  publish(output,error)
  raise
