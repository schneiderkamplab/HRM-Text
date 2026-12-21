"""Scheduler-owned first-launch qualification; then exec the managed trainer."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def run(command, env, log, timeout):
    with log.open('w') as stream:
        p=subprocess.Popen(command,env=env,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            if p.wait(timeout=timeout):raise RuntimeError(f'Qualification failed: {log}')
        finally:
            if p.poll() is None:
                os.killpg(p.pid,signal.SIGTERM)
                try:p.wait(timeout=20)
                except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=20)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--config',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True);ap.add_argument('command',nargs=argparse.REMAINDER)
    args=ap.parse_args();command=args.command[1:] if args.command[:1]==['--'] else args.command
    assert command
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    files=[args.config,Path(__file__),Path('models/baselines/sandwich.py'),Path('models/cross_state_injection.py'),
           Path('evaluation/vllm_plugins/sandwich_vllm.py'),Path('conversion/convert_to_hf.py'),Path('scripts/smoke_sandwich.py')]
    hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    receipt=out/'passed.json'
    if not receipt.exists() or json.loads(receipt.read_text()).get('hashes')!=hashes:
        from training_suspend.controller import CudaBackend
        gpus=[int(x) for x in os.environ.get('CUDA_VISIBLE_DEVICES','0,1,2,3,4,5,6,7').split(',')]
        # No CUDA offload/fault test here. Scheduler owns all GPUs; no other
        # GPU process may coexist with training/serving qualification.
        backend=CudaBackend('/home/ucloud/miniforge3/envs/cuda-checkpoint-test/bin/cuda-checkpoint')
        if backend.memory():raise RuntimeError('Qualification requires empty GPUs')
        env={**os.environ,'WANDB_MODE':'disabled','WANDB_DISABLED':'true','OMP_NUM_THREADS':'2',
             'VLLM_USE_FLASHINFER_SAMPLER':'0','FLASHINFER_DISABLE_VERSION_CHECK':'1',
             'VLLM_WORKER_MULTIPROC_METHOD':'spawn','VLLM_PLUGINS':'transformer48_adapter',
             'PYTHONPATH':str(Path('evaluation/vllm_plugins').resolve())+':'+str(Path.cwd())}
        for k in ['LD_PRELOAD','TRAINING_SUSPEND_NCCL_SHIM','NCCL_CHECKPOINT_KVS_PATH']:
            env.pop(k,None)
        single={**env,'CUDA_VISIBLE_DEVICES':str(gpus[0])}
        for mode in ['training','serving']:
            cmd=[sys.executable,'scripts/smoke_sandwich.py','--delayed','--output',str(out/'tiny')]
            if mode=='training':cmd.append('--training')
            run(cmd,single,out/f'{mode}.log',600)
        # The actual B configuration, full batch and full backpropagation; two
        # updates only. Preserve its underlying LR schedule and sampled data.
        smoke=out/'full-size';smoke.mkdir(exist_ok=True)
        run([sys.executable,'-m','torch.distributed.run','--standalone',f'--nproc_per_node={len(gpus)}',
             'pretrain.py','--config-path',str(args.config.resolve().parent),'--config-name',args.config.stem,
             f'checkpoint_path={smoke}',f'run_name=sandwich-delayed-qualification',
             'wandb_run_id=null','stop_after_step=2','suspend_after_steps=[]','suspend_control_dir=null',
             'log_interval=1','memory_log_interval=1'],env,out/'full-size.log',1800)
        from scripts.stop_training_at_complete_checkpoint import complete
        assert complete(smoke,'step_2'),'Full-size checkpoint incomplete'
        assert json.loads((out/'tiny/parity.json').read_text())['passed']
        assert json.loads((out/'tiny/training-smoke.json').read_text())['passed']
        from training_suspend.protocol import atomic_write
        atomic_write(receipt,dict(passed=True,hashes=hashes,time=time.time(),full_size_updates=2))
    os.execvpe(command[0],command,os.environ)


if __name__=='__main__':main()
