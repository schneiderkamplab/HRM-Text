"""Bounded 6/3/0 checkpoint comparison with all FSDP units resharded."""
import os,json,signal,subprocess,time,traceback,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));os.chdir(ROOT)
os.environ['PRELUDE_WINDOW_NAME']='gpu-window-reshard630'
from scripts.run_prelude_gpu_window import CONTROL,OUT,PYTHON,status,step
from training_suspend.protocol import read_json,atomic_write,matches,validate_process,submit
from training_suspend.controller import Controller,CudaBackend
HOLD='User-authorized Prelude 6/3/0 checkpoint resharding comparison; bounded 15-minute window\n'

def main():
    OUT.mkdir(exist_ok=True)
    active=Path(read_json(CONTROL/'active.json')['control_dir']);launch=read_json(active/'launch.json')
    for rank in launch['ranks']:validate_process(rank)
    assert not (CONTROL/'hold').exists() and not (active/'hold').exists()
    target=((step()+149)//50)*50;assert target<500000
    ready=None;proc=None;results=[]
    with (CONTROL/'hold').open('x') as f:f.write(HOLD)
    try:
        submit(active,[target]);status('suspension_requested',target=target)
        end=time.time()+900
        while time.time()<end:
            assert read_json(CONTROL/'active.json')['control_dir']==str(active)
            candidate=read_json(active/'suspend_ready.json')
            if candidate['step']==target and not matches(read_json(active/'resumed.json'),candidate):ready=candidate;break
            time.sleep(2)
        assert ready is not None,'Suspension timed out'
        deadline=time.time()+780
        status('offloading',step=target,deadline=deadline)
        Controller(active,CudaBackend('/home/ucloud/miniforge3/envs/cuda-checkpoint-test/bin/cuda-checkpoint')).offload(lease_seconds=1200)
        atomic_write(OUT/'production-suspension.json',ready)
        for count,mode in ((6,'every_sixth'),(3,'every_twelfth'),(0,'none')):
            dest=OUT/f'checkpoint-{count}';dest.mkdir(exist_ok=True)
            env=dict(os.environ,PATH='/home/ucloud/miniforge3/envs/hrm/bin:'+os.environ['PATH'],PYTHONPATH=str(ROOT),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',TORCHINDUCTOR_COMPILE_THREADS='2')
            cmd=[PYTHON,'-m','torch.distributed.run','--standalone','--nproc_per_node=8','scripts/qualify_prelude_gpu.py','--output',str(dest),'--mode',mode,'--steps','9','--cycle-cases','--reshard']
            atomic_write(dest/'command.json',dict(command=cmd,source_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['pretrain.py','models/prelude.py','models/activation_checkpointing.py','scripts/qualify_prelude_gpu.py']}))
            with (dest/'run.log').open('w') as log:
                proc=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                status('qualifying',checkpointed_blocks=count,pid=proc.pid,deadline=deadline)
                rc=proc.wait(timeout=max(1,deadline-time.time()))
            results.append(dict(checkpointed_blocks=count,exit_code=rc));atomic_write(OUT/'results.json',results);proc=None
    except BaseException:
        atomic_write(OUT/'error.json',dict(error=traceback.format_exc()));traceback.print_exc()
    finally:
        if proc is not None and proc.poll() is None:
            os.killpg(proc.pid,signal.SIGTERM)
            try:proc.wait(timeout=20)
            except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        if (CONTROL/'hold').exists() and (CONTROL/'hold').read_text()==HOLD:
            (CONTROL/'hold').unlink()
            if ready:
                generation=active/f"generation_{ready['generation']:06d}"
                atomic_write(generation/'restore.request',ready);status('restore_requested',step=ready['step'])
                end=time.time()+1200
                while time.time()<end:
                    if matches(read_json(active/'resumed.json'),ready) and step()>ready['step']:
                        for rank in ready['ranks']:validate_process(rank)
                        atomic_write(OUT/'production-resume.json',dict(ready=ready,current_step=step(),memory_resume=not (generation/'disk_fallback.json').exists()))
                        status('resumed',step=step());return
                    time.sleep(3)
                status('resume_requires_investigation')
if __name__=='__main__':main()
