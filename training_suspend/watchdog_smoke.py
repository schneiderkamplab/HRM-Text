"""Isolated XXS CUDA offload + timed-out GPU eval + scheduler restore campaign."""
import argparse
import os
from pathlib import Path
import subprocess
import signal
import sys
import threading
import time

from .protocol import atomic_write,read_json,process_identity,validate_process,matches
from .smoke import make_data,assert_state_equal
from .supervisor import stop_owned,remember_owned


def main():
    for signum in (signal.SIGTERM,signal.SIGINT):
        signal.signal(signum,lambda *_,number=signum:sys.exit(128+number))
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--settings',type=Path,required=True)
    p.add_argument('--gpus',required=True)
    p.add_argument('--pause-seconds',type=int,default=300)
    args=p.parse_args();root=args.output.resolve();root.mkdir(exist_ok=False)
    gpus=tuple(int(g) for g in args.gpus.split(','))
    if len(gpus)!=2:raise RuntimeError('This bounded fixture requires exactly two explicitly selected GPUs')
    from .controller import CudaBackend
    backend=CudaBackend(read_json(args.settings)['cuda_checkpoint'])
    from .smoke_safety import require_dedicated_gpus
    require_dedicated_gpus(gpus,backend)
    mapping=dict(line.strip().split(', ') for line in subprocess.check_output(
        ['nvidia-smi','--query-gpu=index,uuid','--format=csv,noheader'],text=True).splitlines())
    free=backend.free()
    if any(free[mapping[str(g)]]<8192 for g in gpus):raise RuntimeError('Insufficient test GPU headroom')
    peers=[process_identity(pid) for pid,gpu in backend.memory() if gpu in {mapping[str(g)] for g in gpus}]
    if peers:
        raise RuntimeError('CUDA offload/restore fault testing requires dedicated empty GPUs; shared-GPU tests are prohibited')
    production_config=Path('/var/tmp/hrm-weekend-watchdog/config.json')
    if production_config.exists():
        from eval_scheduler.recovery_processes import alive
        for value in read_json(production_config).get('control_roots',[]):
            receipt=Path(value)/'launcher.json'
            if receipt.exists() and alive(read_json(receipt)['identity']):
                raise RuntimeError('A managed production trainer is alive on this node; CUDA fault campaign is prohibited, including while offloaded')
    atomic_write(root/'production-peers.json',peers)
    make_data(root/'data')
    os.environ.update(CUDA_VISIBLE_DEVICES=args.gpus,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',
                      WANDB_MODE='disabled',WANDB_DISABLED='true',TMPDIR=str(root/'tmp'))
    (root/'tmp').mkdir()
    base=[sys.executable,'-m','torch.distributed.run','--standalone','--nproc_per_node=2','pretrain.py',
        'arch/size@arch=XXS',f'data.path={root/"data"}','epochs=1','global_batch_size=256',
        'gradient_accumulation_steps=2','distributed_strategy=fsdp','fsdp_reshard_after_forward=false',
        'fsdp_accumulation_sync_mode=no_sync','max_steps=6','training_total_steps=6',
        'checkpoint_step_interval=2','checkpoint_format=sharded','log_interval=1','lr=1e-4',
        'lr_warmup_steps=0','arch.bp_warmup_ratio=0','arch.bp_max_steps=5','compile_train_batch=false',
        'run_name=weekend-watchdog-smoke','dataloader_prefetch_factor=1']
    with (root/'baseline.log').open('w') as log:
        baseline=subprocess.Popen(base+[f'checkpoint_path={root/"baseline"}'],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        baseline.launch_identity=process_identity(baseline.pid)
        deadline=time.monotonic()+300
        try:
            while baseline.poll() is None:
                remember_owned(baseline)
                if time.monotonic()>deadline:raise TimeoutError('Baseline training deadline')
                time.sleep(.2)
            if baseline.returncode:raise RuntimeError('Baseline training failed; see baseline.log')
        finally:stop_owned(baseline)
    import shutil
    checkpoint=root/'checkpoints'
    shutil.copytree(root/'baseline',checkpoint,ignore=shutil.ignore_patterns('*step_4*','*step_6*'))
    control=root/'control';plan=root/'plan';plan.mkdir();state=root/'watchdog';state.mkdir()
    settings={**read_json(args.settings),'min_free_mib':8192,'allow_existing_peers':True}
    atomic_write(root/'settings.json',settings)
    from eval_scheduler.model import Job,Action,JobStatus
    from eval_scheduler.store import SQLiteJobStore
    from eval_scheduler.database_runner import DatabaseRunner
    from eval_scheduler.cpu_budget import CpuBudget
    from eval_scheduler.cooperative_training import run_boundary
    from eval_scheduler import runtime
    from eval_scheduler.watchdog import DEFAULTS,advance,probe
    from eval_scheduler.watchdog_actions import tick
    co=dict(control_root=str(control),python=sys.executable,cuda_checkpoint=settings['cuda_checkpoint'],
        launcher_settings=str(root/'settings.json'),side_smoke=True,command=base+[
            f'checkpoint_path={checkpoint}','suspend_after_steps=[4]'])
    md=dict(ckpt_path=str(checkpoint),ckpt_tag='step_4',stop_after_step=4,resume_from_tag='step_2',
            workdir=str(Path.cwd()),cooperative_training=co)
    jobs=[Job('train4',Action.TRAIN_UNTIL_STEP,'test','train4',metadata=md),
          Job('stalled',Action.EVAL_DFM,'test','stalled',deps=('train4',),log_dir=str(root/'eval'),
              metadata=dict(external_model='test',ckpt_path=str(checkpoint),ckpt_tag='step_4')),
          Job('publication',Action.REPORT,'test','publication',deps=('train4',)),
          Job('merge',Action.MERGE_DFM,'test','merge',deps=('stalled',)),
          Job('train6',Action.TRAIN_UNTIL_STEP,'test','train6',deps=('stalled',),deps_mode='terminal',
              metadata={**md,'ckpt_tag':'step_6','stop_after_step':6,'resume_from_tag':'step_4',
                        'cooperative_training':{**co,'final_boundary':True}}),
          Job('later',Action.EVAL_DFM,'test','later',deps=('train6',),metadata={'external_model':'test'})]
    store=SQLiteJobStore(root/'jobs.sqlite');store.import_jobs(jobs)
    atomic_write(plan/'database.json',dict(database=str(store.path)))
    class Pool:
        def close_all(self):pass
        def reopen(self):pass
        def configured_job(self,job):return job
        def snapshot_state(self):return {'slots':{}}
    published=threading.Event();errors=[];results=[]
    def execute(job,*_):
        if job.action==Action.TRAIN_UNTIL_STEP:
            result=run_boundary(job,gpus)
            if job.job_id=='train6':published.set()
            return result
        if job.job_id=='publication':
            if not published.wait(600):raise TimeoutError('Test publication deadline')
            atomic_write(root/'publication.json',dict(completed=True));return 0
        if job.job_id=='stalled':
            # Normal scheduler clients intentionally hide GPUs. This isolated
            # process also stands in for their GPU server, so choose its one
            # explicitly reserved test device before importing torch.
            code="import os;os.environ['CUDA_VISIBLE_DEVICES']="+repr(str(gpus[0]))+";import torch,time;from pathlib import Path;x=torch.ones(1024,device='cuda');Path("+repr(str(root/'eval-gpu-ready'))+").write_text('ready');time.sleep(600)"
            return runtime.run_command([sys.executable,'-c',code],log_path=root/'eval/client.log')
        return 0
    runner=DatabaseRunner(plan,store,list(gpus),Pool(),cpu_budget=CpuBudget(total_cores=8,reserve_cores=0),
                          execute=execute,headroom=lambda *_:True,poll_interval=.1,event=lambda message:print(message,flush=True))
    def run():
        try:results.append(runner.run())
        except BaseException as error:errors.append(repr(error))
    thread=threading.Thread(target=run);thread.start()
    cfg={**DEFAULTS,'state_dir':str(state),'plan_dir':str(plan),'database':str(store.path),
         'repo_root':str(Path.cwd()),'control_roots':[str(control)],'pause_seconds':args.pause_seconds,
         'poll_seconds':2,'runner_command':[],'runner_environment':{},'mode':'recover'}
    config=state/'config.json';atomic_write(config,cfg);health={};deadline=time.monotonic()+900
    try:
        while thread.is_alive() or health.get('action_pending'):
            if time.monotonic()>deadline:raise TimeoutError('Isolated campaign deadline')
            with store._transaction() as db:
                failed=db.execute("SELECT job_id FROM jobs WHERE status='failed' AND job_id IN ('train4','train6')").fetchall()
            if failed:raise RuntimeError('Test training failed; ending campaign and preserving evidence')
            sample=probe(cfg) if (plan/'runtime.json').exists() else dict(phase='unknown',error='starting')
            health=advance(health,sample,time.time(),cfg)
            # This fixture admits only the deadline action; no production roots
            # or scheduler restarts are in its configuration.
            health['actions_required']=[a for a in health['actions_required'] if a=='defer_evaluation']
            health=tick(config,cfg,health,sample)
            atomic_write(state/'health.json',health)
            if errors:raise RuntimeError(errors)
            time.sleep(2)
        states={j.job_id:j.status for j in store.load_jobs()}
        assert states['stalled']==JobStatus.FAILED and states['merge']==JobStatus.PENDING
        assert all(states[k]==JobStatus.DONE for k in ('train4','train6','later','publication'))
        assert (root/'eval-gpu-ready').exists()
        active=Path(read_json(control/'active.json')['control_dir']);ready=read_json(active/'suspend_ready.json')
        assert matches(read_json(active/'resumed.json'),ready)
        assert health['last_action']['status']=='completed'
        for identity in peers:validate_process(identity)
        import torch
        from torch.distributed.checkpoint.format_utils import dcp_to_torch_save
        for name,directory in [('baseline',root/'baseline'),('resumed',checkpoint)]:
            dcp_to_torch_save(directory/'fsdp2_step_6',root/(name+'.pt'))
        assert_state_equal(torch.load(root/'baseline.pt',weights_only=False),torch.load(root/'resumed.pt',weights_only=False))
        atomic_write(root/'result.json',dict(complete=True,parity='exact model, optimizer and EMA',
            deadline=health['last_action'],states={k:v.value for k,v in states.items()},production_peers_unchanged=True))
    finally:
        published.set();runner.request_stop()
        if control.exists():atomic_write(control/'stop.request','Isolated test cleanup\n')
        thread.join(90)
        if thread.is_alive():raise RuntimeError('Test scheduler failed to drain; inspect owned test processes')


if __name__=='__main__':main()
