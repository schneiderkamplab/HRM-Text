"""Real CPU processes/SQLite/controller protocol; CUDA backend alone is simulated."""
import os
from pathlib import Path
import pickle
import subprocess
import sys
import threading
import time
from types import SimpleNamespace

import pytest

from training_suspend.protocol import atomic_write,read_json,process_identity,validate_process,matches
from training_suspend.controller import Controller
from eval_scheduler.model import Job,Action,JobStatus
from eval_scheduler.store import SQLiteJobStore
from eval_scheduler.database_runner import DatabaseRunner
from eval_scheduler.cpu_budget import CpuBudget
from eval_scheduler.evaluation_pause import record_hold,release_hold
from eval_scheduler.watchdog_actions import training_release
from eval_scheduler.watchdog import probe,DEFAULTS
from eval_scheduler import runtime,deadline


def wait_for(predicate,seconds=8):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if predicate():return
        time.sleep(.02)
    raise AssertionError('Isolated campaign did not progress')


def test_interrupted_deadline_cancels_stall_restores_and_preserves_publication(tmp_path,monkeypatch):
    control=tmp_path/'control';active=control/'attempt'/'active';active.mkdir(parents=True)
    generation=active/'generation_000001';generation.mkdir()
    cpu_code="""import sys,time
from pathlib import Path
from training_suspend.protocol import atomic_write,read_json
root=Path(sys.argv[1]);active=Path(sys.argv[2]);pid=__import__('os').getpid()
while not (active/'generation_000001'/f'resume.{pid}').exists():time.sleep(.01)
ready=read_json(active/'suspend_ready.json');atomic_write(active/'resumed.json',ready)
for step in range(11,10000):
 with (root/'training.log').open('a') as log:log.write(f'{step}/10000 [00:01<00:10, 1.00it/s]\\n')
 time.sleep(.03)
"""
    trainer=subprocess.Popen([sys.executable,'-c',cpu_code,str(control),str(active)],start_new_session=True)
    identity=process_identity(trainer.pid);rank={**identity,'rank':0}
    atomic_write(control/'launcher.json',dict(identity=identity))
    atomic_write(control/'active.json',dict(control_dir=str(active)))
    atomic_write(active/'managed.json',dict(supervisor_root=str(control)))
    atomic_write(active/'launch.json',dict(job_id='cpu-trainer',ranks=[rank]))
    checkpoint=tmp_path/'checkpoint';payload=checkpoint/'fsdp2_step_10';payload.mkdir(parents=True)
    (payload/'data').write_bytes(b'preserve checkpoint')
    (payload/'.metadata').write_bytes(pickle.dumps(SimpleNamespace(storage_data={0:SimpleNamespace(
        relative_path='data',offset=0,length=len(b'preserve checkpoint'))})))
    state=checkpoint/'checkpoint_state_step_10.json';atomic_write(state,dict(step=10,tag='step_10'))
    ready=dict(job_id='cpu-trainer',generation=1,step=10,ready_at=time.time()-51,
               ranks=[rank],checkpoint=str(state))
    atomic_write(active/'suspend_ready.json',ready)
    atomic_write(generation/f'ready.{trainer.pid}.json',{**ready,**rank})
    atomic_write(generation/'offload.json',{**ready,'needed_mib':{'simulated':1},
        'allocations':[dict(pid=trainer.pid,gpu='simulated',mib=1)],'existing_peers':[]})
    atomic_write(generation/'offloaded.json',ready)
    record_hold(control,active,ready,'train10')
    (control/'training.log').write_text('10/10000 [00:01<00:10, 1.00it/s]\n')
    partial=tmp_path/'partial-results.json';partial.write_text('{"completed_examples":7}')
    gpu_identity=tmp_path/'eval-worker.json'
    metadata=dict(external_model='simulated',ckpt_path=str(checkpoint),ckpt_tag='step_10')
    jobs=[Job('stalled',Action.EVAL_DFM,'test','stalled',metadata=metadata,log_dir=str(tmp_path/'eval')),
        Job('publication',Action.REPORT,'test','publication'),
        Job('incomplete-average',Action.AVERAGE,'test','average',deps=('stalled',)),
        Job('train20',Action.TRAIN_UNTIL_STEP,'test','train',deps=('stalled',),deps_mode='terminal',
            metadata=dict(stop_after_step=20,cooperative_training={'control_root':str(control)})),
        Job('later-evaluation',Action.EVAL_DFM,'test','later',deps=('train20',),metadata={'external_model':'simulated'})]
    store=SQLiteJobStore(tmp_path/'jobs.sqlite');store.import_jobs(jobs)
    atomic_write(tmp_path/'database.json',dict(database=str(store.path)))
    cfg={**DEFAULTS,'database':str(store.path),'plan_dir':str(tmp_path),'state_dir':str(tmp_path/'watchdog'),
         'control_roots':[str(control)],'pause_seconds':60}
    config=tmp_path/'config.json';atomic_write(config,cfg)
    publication_started=threading.Event();finish=threading.Event();restored=threading.Event()
    class Backend:
        current='checkpointed'
        def state(self,pid):return self.current
        def action(self,pid,action):self.current={'restore':'locked','unlock':'running'}[action]
        def free(self):return {'simulated':10000}
        def memory(self):return {}
    class Pool:
        def snapshot_state(self):return dict(slots={})
        def close_all(self):pass
        def reopen(self):pass
        def configured_job(self,job):return job
    def execute(job,*_):
        if job.job_id=='stalled':
            code='import sys,time; from training_suspend.protocol import atomic_write,process_identity; atomic_write(sys.argv[1],process_identity()); time.sleep(60)'
            return runtime.run_command([sys.executable,'-c',code,str(gpu_identity)],log_path=Path(job.log_dir)/'eval.log')
        if job.job_id=='publication':publication_started.set();assert finish.wait(15)
        if job.job_id=='train20':
            with pytest.raises((OSError,RuntimeError)):validate_process(read_json(gpu_identity))
            assert not finish.is_set() and release_hold(control,active,ready)
            Controller(active,Backend()).restore()
            restored.set();assert finish.wait(15)
        return 0
    budget=CpuBudget(total_cores=min(8,len(os.sched_getaffinity(0))),reserve_cores=0)
    runner=DatabaseRunner(tmp_path,store,[0],Pool(),execute=execute,cpu_budget=budget,
                          headroom=lambda *_:True,poll_interval=.01)
    results=[];thread=threading.Thread(target=lambda:results.append(runner.run()));thread.start()
    try:
        assert publication_started.wait(5);wait_for(gpu_identity.exists)
        sample=probe(cfg);pause=sample['pause'];publication_token=store.attempt_token('publication')
        real_prepare=deadline.prepare_deferral
        def interrupt(*args,**kwargs):
            real_prepare(*args,**kwargs);raise InterruptedError('watchdog crash after committed cancellation')
        with monkeypatch.context() as patch:
            patch.setattr(deadline,'prepare_deferral',interrupt)
            with pytest.raises(InterruptedError):deadline.enforce_deadline(config,pause,'campaign')
        assert store.get_admin_lock()
        # Reconstructing the caller with a bogus fresh clock cannot extend it.
        result=deadline.enforce_deadline(config,{**pause,'started_at':time.time()},'campaign')
        assert result['phase']=='released' and result['pause']['started_at']==pause['started_at']
        assert restored.wait(4)
        release=training_release(cfg,pause,sleep_fn=lambda _:time.sleep(.05))
        assert release['optimizer_step']>10
        assert time.time()<pause['started_at']+60
        assert matches(read_json(active/'resumed.json'),ready)
        assert read_json(generation/'watchdog-deadline.json')['deadline']==pause['started_at']+60
        assert store.attempt_token('publication')==publication_token
        assert partial.read_text()=='{"completed_examples":7}'
        finish.set();thread.join(5)
        assert not thread.is_alive()
        statuses={job.job_id:job.status for job in store.load_jobs()}
        assert statuses['stalled']==JobStatus.FAILED and statuses['incomplete-average']==JobStatus.PENDING
        assert all(statuses[key]==JobStatus.DONE for key in ('train20','publication','later-evaluation'))
        atomic_write(tmp_path/'acceptance-evidence.json',dict(simulated_cuda=True,training_release=release,
            pause=pause,statuses=statuses,deadline_preserved=True,partial_results_preserved=True))
    finally:
        finish.set()
        if thread.is_alive():runner.request_stop();thread.join(8)
        trainer.terminate();trainer.wait(timeout=2)
