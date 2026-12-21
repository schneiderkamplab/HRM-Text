"""Owned Qwen audit replicas, started only with all GPUs free and no training owner."""
import os,sys
from pathlib import Path
from dfm12 import diagnostic_server as d
from scripts.watch_dfm16_open_work_servers import owners
from scripts.serve_dfm13_tp8_headroom import remember
from scripts.dfm13_repo_bulk_interlude import session_cleanup
MODEL='Qwen/Qwen3.6-35B-A3B'
PATH=Path('/work/dfm/.home/.cache/huggingface/hub/models--Qwen--Qwen3.6-35B-A3B/snapshots/995ad96eacd98c81ed38be0c5b274b04031597b0')
if os.environ.get('DFM16_JUDGE_MODEL')=='Qwen/Qwen4-35B-A3B':
 MODEL='Qwen/Qwen4-35B-A3B'
 PATH=PATH.parents[2]/'models--Qwen--Qwen4-35B-A3B'/'snapshots/849378c8db0d4537b7c6731738147378729d8920'
def main():
 if os.environ.get('DFM16_AUDIT_GPUS'):
  from scripts.dfm16_audit_gpu_ownership import occupied, free_devices
  if occupied():raise RuntimeError('Training/scheduler owns selected GPUs')
 elif owners():raise RuntimeError('Training/scheduler owns GPU lifecycle')
 assert (PATH/'config.json').is_file()
 d.TOKENIZER_DIR=PATH;d.AUDIT_ENV=Path('/work/dfm/.home/dfm16-qwen4-runtime' if MODEL.startswith('Qwen/Qwen4-') else '/home/ucloud/miniforge3/envs/audit')
 root=Path(sys.argv[sys.argv.index('--root')+1]).resolve()
 original=d.command_env
 def command_env(memory,owner):
  command,env=original(memory,owner)
  if MODEL.startswith('Qwen/Qwen4-'):
   toolkit=Path('/home/ucloud/miniforge3/envs/audit')
   env['CUDA_HOME']=str(toolkit)
   env['PATH']=os.pathsep.join([str(d.AUDIT_ENV/'bin'),str(toolkit/'bin'),str(toolkit/'nvvm/bin'),env['PATH']])
   command += ['--trust-remote-code','--disable-flashinfer-autotune','--kv-cache-dtype','nvfp4','--attention-config.indexer_kv_dtype','fp8']
  cache=Path('data/dfm16/open-work-v1-20261130/independent-judge-comparison-v1').resolve()/MODEL.split('/')[-1]/'runtime-cache'/memory['devices'][0]['uuid']
  for key,folder in [('VLLM_CACHE_ROOT','vllm'),('TORCHINDUCTOR_CACHE_DIR','inductor'),('TRITON_CACHE_DIR','triton'),('CUDA_CACHE_PATH','cuda')]:
   path=cache/folder;path.mkdir(parents=True,exist_ok=True);env[key]=str(path)
  return command,env
 d.command_env=command_env
 def own(record):
  record.setdefault('created_at',min(p['create_time'] for p in record['owned']))
  return remember(record)
 def cleanup(directory,record):own(record);return session_cleanup(directory,record)
 d.remember=own;d.cleanup=cleanup
 from scripts import serve_dfm13_shared as server
 sys.argv += ['--model-id',MODEL,'--source-model-id',MODEL,'--tool-parser','none','--reasoning-parser','qwen4' if MODEL.startswith('Qwen/Qwen4-') else 'qwen3','--client-concurrency','128','--safetensors-load-strategy','prefetch']
 if os.environ.get('DFM16_AUDIT_GPUS'):server.available=free_devices
 server.main()
if __name__=='__main__':main()
