"""Take over the existing owned Prelude window without cycling production."""
import os,json,signal,subprocess,time,traceback,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));os.chdir(ROOT)
os.environ['PRELUDE_WINDOW_NAME']='gpu-window-explicit'
from scripts.run_prelude_gpu_window import CONTROL,OUT,HOLD,PYTHON,status,step
from training_suspend.protocol import read_json,atomic_write,matches,validate_process
OWN='User-authorized Prelude selective-checkpoint comparison; same 15-minute window\n'
def main():
    active=Path(read_json(CONTROL/'active.json')['control_dir']);ready=read_json(OUT/'production-suspension.json')
    generation=active/f"generation_{ready['generation']:06d}"
    assert matches(read_json(generation/'offloaded.json'),ready)
    assert (CONTROL/'hold').read_text()==HOLD
    # Transfer ownership before stopping only our disposable orchestration/jobs.
    (CONTROL/'hold').write_text(OWN)
    deadline=(OUT/'production-suspension.json').stat().st_mtime+780
    proc=None
    try:
        old=read_json(OUT/'orchestrator.json')['pid'];args=Path(f'/proc/{old}/cmdline').read_bytes()
        assert b'run_prelude_gpu_window.py' in args
        os.kill(old,signal.SIGTERM)
        current=read_json(OUT/'status.json');pid=current['pid']
        assert b'qualify_prelude_gpu.py' in Path(f'/proc/{pid}/cmdline').read_bytes()
        os.killpg(pid,signal.SIGTERM)
        while Path(f'/proc/{pid}').exists():
            # Reparented zombies cannot retain a CUDA context.
            if Path(f'/proc/{pid}/stat').read_text().split()[2]=='Z':break
            time.sleep(.5)
        status('selective_window_owned',deadline=deadline,production_step=ready['step'])
        def run(name,steps,extra=()):
            nonlocal proc
            dest=OUT/name;dest.mkdir(exist_ok=True)
            env=dict(os.environ,PATH='/home/ucloud/miniforge3/envs/hrm/bin:'+os.environ['PATH'],PYTHONPATH=str(ROOT),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',TORCHINDUCTOR_COMPILE_THREADS='2')
            command=[PYTHON,'-m','torch.distributed.run','--standalone','--nproc_per_node=8','scripts/qualify_prelude_gpu.py','--output',str(dest),'--mode','alternating','--steps',str(steps),*extra]
            with (dest/('restart.log' if '--resume' in extra else 'run.log')).open('w') as log:
                proc=subprocess.Popen(command,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                status('qualifying',name=name,mode='alternating',pid=proc.pid,deadline=deadline,steps=steps,extra=list(extra))
                rc=proc.wait(timeout=max(1,deadline-time.time()))
                assert rc==0,(name,rc)
                proc=None
        run('fit-alternating',3)
        run('pilot-alternating',50,['--save'])
        run('pilot-alternating',50,['--resume'])
        atomic_write(OUT/'qualification.json',dict(status='passed',mode='alternating',steps=100,context=32768,global_tokens=262144))
    except BaseException:
        atomic_write(OUT/'selective-error.json',dict(error=traceback.format_exc()));traceback.print_exc()
    finally:
        if proc is not None and proc.poll() is None:
            os.killpg(proc.pid,signal.SIGTERM)
            try:proc.wait(timeout=20)
            except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        if (CONTROL/'hold').exists() and (CONTROL/'hold').read_text()==OWN:
            (CONTROL/'hold').unlink();atomic_write(generation/'restore.request',ready)
            status('restore_requested',step=ready['step'])
            end=time.time()+1200
            while time.time()<end:
                if matches(read_json(active/'resumed.json'),ready) and step()>ready['step']:
                    for rank in ready['ranks']:validate_process(rank)
                    atomic_write(OUT/'production-resume.json',dict(ready=ready,current_step=step(),memory_resume=not (generation/'disk_fallback.json').exists()))
                    status('resumed',step=step());return
                time.sleep(3)
            status('resume_requires_investigation')
if __name__=='__main__':main()
