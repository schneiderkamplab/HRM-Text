"""Owned cooperative production pause, bounded disposable pilot, finally resume."""
import json, os, re, signal, subprocess, sys, time, traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));os.chdir(ROOT)
from training_suspend.protocol import read_json,atomic_write,matches,submit,validate_process
from training_suspend.controller import Controller,CudaBackend
CONTROL=ROOT/'logs/repairs/micro-dfm-migration-20261130/control'
OUT=ROOT/'logs/repairs/prelude-dfm15-sft-20261130'/os.environ.get('PRELUDE_WINDOW_NAME','gpu-window')
LOG=ROOT/'logs/repairs/micro-dfm-migration-20261130/runs/bxattn-sqrt-dfm15daen-step_500000-train-after-paper450k/train_until_step_500000.log'
HOLD='User-authorized Prelude 32K qualification window; run_prelude_gpu_window owns this hold\n'
PYTHON='/home/ucloud/miniforge3/envs/hrm/bin/python'
def status(stage,**kw):
    atomic_write(OUT/'status.json',dict(stage=stage,time=time.time(),**kw));print(stage,kw,flush=True)
def step():
    with LOG.open('rb') as f:
        f.seek(max(0,LOG.stat().st_size-100000));s=f.read().decode(errors='replace')
    return int(re.findall(r'(\d+)/1139289',s)[-1])
def run(mode,name,steps,extra=()):
    dest=OUT/name;dest.mkdir(exist_ok=True)
    env=dict(os.environ,PATH='/home/ucloud/miniforge3/envs/hrm/bin:'+os.environ['PATH'],PYTHONPATH=str(ROOT),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',TORCHINDUCTOR_COMPILE_THREADS='2')
    cmd=[PYTHON,'-m','torch.distributed.run','--standalone','--nproc_per_node=8','scripts/qualify_prelude_gpu.py','--output',str(dest),'--mode',mode,'--steps',str(steps),*extra]
    with (dest/('restart.log' if '--resume' in extra else 'run.log')).open('w') as log:
        proc=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        status('qualifying',mode=mode,name=name,pid=proc.pid,steps=steps,extra=list(extra))
        try:return proc.wait(timeout=1800)
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(timeout=30)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    active=Path(read_json(CONTROL/'active.json')['control_dir']);launch=read_json(active/'launch.json')
    for rank in launch['ranks']:validate_process(rank)
    assert not (active/'hold').exists() and not (CONTROL/'hold').exists(),'Existing hold; preserve it'
    start=step();target=((start+149)//50)*50;assert target<500000
    ready=None
    with (CONTROL/'hold').open('x') as f:f.write(HOLD)
    try:
        submit(active,[target]);status('suspension_requested',start_step=start,target=target)
        deadline=time.monotonic()+900
        while time.monotonic()<deadline:
            assert read_json(CONTROL/'active.json')['control_dir']==str(active)
            p=active/'suspend_ready.json'
            if p.exists():
                candidate=read_json(p)
                if candidate['step']==target and not matches(read_json(active/'resumed.json'),candidate):ready=candidate;break
            time.sleep(2)
        if ready is None:raise TimeoutError('Suspension not acknowledged')
        status('offloading',step=target)
        Controller(active,CudaBackend('/home/ucloud/miniforge3/envs/cuda-checkpoint-test/bin/cuda-checkpoint')).offload(lease_seconds=7200)
        atomic_write(OUT/'production-suspension.json',ready)
        status('offloaded',step=target)
        rc=1 if os.environ.get('PRELUDE_SKIP_NONE') else run('none','fit-none',3);mode='none'
        if rc:
            mode='full';rc=run('full','fit-full',3)
        if rc:raise RuntimeError('Both 32K fit candidates failed; inspect logs')
        assert run(mode,'pilot',50,['--save'])==0,'Pilot first half failed'
        assert run(mode,'pilot',50,['--resume'])==0,'Pilot restart failed'
        atomic_write(OUT/'qualification.json',dict(status='passed',mode=mode,steps=100,global_tokens=262144,context=32768))
    except BaseException:
        atomic_write(OUT/'error.json',dict(error=traceback.format_exc()));traceback.print_exc()
    finally:
        if (CONTROL/'hold').exists() and (CONTROL/'hold').read_text()==HOLD:
            (CONTROL/'hold').unlink()
            if ready is not None:
                generation=active/f"generation_{ready['generation']:06d}"
                atomic_write(generation/'restore.request',ready)
                status('restore_requested',step=ready['step'])
                deadline=time.monotonic()+1200
                while time.monotonic()<deadline:
                    if matches(read_json(active/'resumed.json'),ready) and step()>ready['step']:
                        for rank in ready['ranks']:validate_process(rank)
                        atomic_write(OUT/'production-resume.json',dict(ready=ready,current_step=step(),memory_resume=not (generation/'disk_fallback.json').exists()))
                        status('resumed',step=step());return
                    time.sleep(3)
                status('resume_requires_investigation',step=ready['step'])
if __name__=='__main__':main()
