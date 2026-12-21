"""Real disposable processes and SQLite; no production workers or GPUs."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time

import pytest

from eval_scheduler.model import Action, Job, JobStatus
from eval_scheduler.store import SQLiteJobStore
from eval_scheduler.deadline import prepare_deferral
from eval_scheduler.watchdog_recovery import owned_fence
from eval_scheduler.recovery_engine import recover_scheduler
from eval_scheduler.recovery_processes import alive, drain
from training_suspend.protocol import atomic_write,read_json,process_identity


def wait_for(predicate,timeout=8):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if predicate():return
        time.sleep(.02)
    raise AssertionError('Timed out waiting for simulated work')


@pytest.mark.parametrize('full_operation',[False,True])
def test_deadline_cancels_gpu_only_preserves_cpu_and_later_blocks(tmp_path,full_operation):
    from eval_scheduler.database_runner import DatabaseRunner
    from eval_scheduler.cpu_budget import CpuBudget
    from eval_scheduler import runtime
    class Pool:
        def snapshot_state(self):return {'accepting':True,'slots':{}}
        def close_all(self):pass
        def reopen(self):pass
        def configured_job(self,job):return job
    import pickle
    from types import SimpleNamespace
    from eval_scheduler.deadline import enforce_deadline
    ckpt=tmp_path/'ckpt';payload=ckpt/'fsdp2_step_10';payload.mkdir(parents=True)
    (payload/'data').write_bytes(b'abcdefgh')
    (payload/'.metadata').write_bytes(pickle.dumps(SimpleNamespace(storage_data={0:SimpleNamespace(relative_path='data',offset=0,length=8)})))
    checkpoint=ckpt/'checkpoint_state_step_10.json';atomic_write(checkpoint,dict(step=10,tag='step_10'))
    metadata=dict(external_model='test',ckpt_path=str(ckpt),ckpt_tag='step_10')
    jobs=[Job('gpu',Action.EVAL_DFM,'test','gpu',metadata=metadata,log_dir=str(tmp_path/'gpu')),
          Job('publication',Action.REPORT,'test','publication'),
          Job('merge',Action.MERGE_DFM,'test','merge',deps=('gpu',)),
          Job('train',Action.TRAIN_UNTIL_STEP,'test','train',deps=('gpu',),deps_mode='terminal'),
          Job('later',Action.EVAL_DFM,'test','later',deps=('train',),metadata={'external_model':'test'})]
    store=SQLiteJobStore(tmp_path/'jobs.sqlite');store.import_jobs(jobs)
    cpu_started=threading.Event();cpu_release=threading.Event();train_started=threading.Event()
    def execute(job,*_):
        if job.job_id=='gpu':
            return runtime.run_command([sys.executable,'-c','import time;time.sleep(60)'],log_path=Path(job.log_dir)/'eval.log')
        if job.job_id=='publication':
            cpu_started.set();assert cpu_release.wait(15)
        if job.job_id=='train':
            assert not cpu_release.is_set();train_started.set()
        return 0
    budget=CpuBudget(total_cores=min(8,len(os.sched_getaffinity(0))),reserve_cores=0)
    runner=DatabaseRunner(tmp_path,store,[0],Pool(),execute=execute,cpu_budget=budget,
                          headroom=lambda *_:True,poll_interval=.01)
    results=[];thread=threading.Thread(target=lambda:results.append(runner.run()));thread.start()
    try:
        assert cpu_started.wait(5)
        wait_for(lambda:(tmp_path/'gpu/eval.log').exists())
        cpu_token=store.attempt_token('publication');gpu_token=store.attempt_token('gpu')
        if full_operation:
            cfg=dict(database=str(store.path),plan_dir=str(tmp_path),state_dir=str(tmp_path/'state'),
                     pause_seconds=2,control_roots=[])
            config=tmp_path/'config.json';atomic_write(config,cfg)
            pause=dict(identity='pause',started_at=time.time()-3,control_root=str(tmp_path/'control'),
                       checkpoint=str(checkpoint),step=10,ckpt_path=str(ckpt),ckpt_tag='step_10')
            assert enforce_deadline(config,pause,'timeout1')['phase']=='released'
            repair=read_json(tmp_path/'state/deadlines/timeout1/repair.json')
            assert repair['jobs'][0]['token']==gpu_token
            assert checkpoint.exists() and (payload/'data').read_bytes()==b'abcdefgh'
        else:
            owned_fence(store,'test')
            prepare_deferral(store,['gpu'],owner='test',pause_identity='pause',manifest_path=tmp_path/'repair.json',plan_dir=tmp_path)
            assert store.attempt_token('gpu')==gpu_token
            wait_for(lambda:store.attempt_token('gpu') is None)
            owned_fence(store,'test',False)
        assert store.attempt_token('publication')==cpu_token
        assert train_started.wait(5)
        cpu_release.set();thread.join(8)
        assert not thread.is_alive()
        states={j.job_id:j for j in store.load_jobs()}
        assert states['gpu'].status==JobStatus.FAILED and states['gpu'].attempt==0
        assert states['publication'].status==states['train'].status==states['later'].status==JobStatus.DONE
        assert states['merge'].status==JobStatus.PENDING
        assert results==['blocked']
    finally:
        cpu_release.set()
        if thread.is_alive():runner.request_stop();thread.join(8)


@pytest.fixture
def crashed_scheduler(tmp_path):
    from training_suspend.protocol import validate_process
    plan=tmp_path/'plan';plan.mkdir();state=tmp_path/'state';state.mkdir()
    store=SQLiteJobStore(tmp_path/'jobs.sqlite')
    store.import_jobs([Job('work',Action.REPORT,'test','work')])
    atomic_write(plan/'database.json',{'database':str(store.path)})
    code='''import sys,time,subprocess
from pathlib import Path
from training_suspend.protocol import atomic_write,process_identity,exclusive
from eval_scheduler.store import SQLiteJobStore
from eval_scheduler.ownership import process_owner,spawn
plan=Path(sys.argv[1]);store=SQLiteJobStore(sys.argv[2])
with exclusive(str(store.path)+'.runner.lock'):
 c=store.claim_jobs(['work'])['work']
 with process_owner(plan/'owners'/'jobs'/c.token,job_id='work',token=c.token):
  worker=spawn([sys.executable,'-c','import time;time.sleep(90)'])
 atomic_write(plan/'worker.json',process_identity(worker.pid))
 atomic_write(plan/'runtime.json',dict(database=str(store.path),pid=__import__('os').getpid(),process_identity=process_identity(),watchdog_protocol=1,updated_at=time.time()))
 while True:time.sleep(1)
'''
    proc=subprocess.Popen([sys.executable,'-c',code,str(plan),str(store.path)])
    wait_for(lambda:(plan/'worker.json').exists())
    identity=process_identity(proc.pid);worker=read_json(plan/'worker.json')
    replacement='''import sys,time
from pathlib import Path
from training_suspend.protocol import atomic_write,process_identity,exclusive
from eval_scheduler.store import SQLiteJobStore
from eval_scheduler.model import JobStatus
plan=Path(sys.argv[1]);store=SQLiteJobStore(sys.argv[2])
with exclusive(str(store.path)+'.runner.lock'):
 atomic_write(plan/'runtime.json',dict(database=str(store.path),pid=__import__('os').getpid(),process_identity=process_identity(),watchdog_protocol=1,updated_at=time.time()))
 for key,claim in store.claim_jobs(['work']).items():
  (plan/'useful-result.txt').write_text(str(sum(range(100))))
  assert store.finish(key,claim.token,{'status':JobStatus.DONE})
 time.sleep(60)
'''
    cfg=dict(database=str(store.path),plan_dir=str(plan),state_dir=str(state),repo_root=str(Path.cwd()),
             control_roots=[],runner_command=[sys.executable,'-c',replacement,str(plan),str(store.path)],
             runner_environment={},initial_runner_identity=identity)
    config=state/'config.json';atomic_write(config,cfg)
    yield config,store,proc,worker,plan,state
    if proc.poll() is None:proc.kill()
    proc.wait(timeout=2)
    for path in (state/'operations').glob('*/launcher.json') if (state/'operations').exists() else []:
        child=read_json(path)['identity']
        if alive(child):os.kill(child['pid'],signal.SIGKILL)
    drain(plan,identity,recorded=[worker],timeout=.2)


def test_dead_scheduler_worker_drained_then_useful_work_resumes(crashed_scheduler):
    config,store,proc,worker,plan,state=crashed_scheduler
    old_token=store.attempt_token('work');proc.kill();proc.wait(timeout=2)
    assert alive(worker)
    document=recover_scheduler(config,'incident1')
    assert document['phase'] in ('started','complete')
    wait_for(lambda:(plan/'useful-result.txt').exists())
    document=recover_scheduler(config,'incident1')
    assert document['phase']=='complete' and not alive(worker)
    assert (plan/'useful-result.txt').read_text()=='4950'
    assert store.load_jobs()[0].status==JobStatus.DONE and store.load_jobs()[0].attempt==0
    assert not store.finish('work',old_token,{'status':JobStatus.DONE})
    assert not store.get_admin_lock()


def test_live_scheduler_reconciliation_and_idempotent_journal(crashed_scheduler):
    config,store,proc,worker,plan,state=crashed_scheduler
    recover_scheduler(config,'migration1')
    wait_for(lambda:(plan/'useful-result.txt').exists())
    first=recover_scheduler(config,'migration1')
    second=recover_scheduler(config,'migration1')
    assert first['replacement']==second['replacement']
    assert first['phase']==second['phase']=='complete'


def test_explicit_stop_preserves_every_process(crashed_scheduler):
    config,store,proc,worker,plan,state=crashed_scheduler
    atomic_write(plan/'stop.request',{'user':'paused'})
    with pytest.raises(RuntimeError,match='stop'):
        recover_scheduler(config,'blocked1')
    assert proc.poll() is None and alive(worker)
    assert not store.get_admin_lock()


def test_recovery_handoff_requires_exact_owned_fence(tmp_path,monkeypatch):
    from eval_scheduler.database_runner import DatabaseRunner
    from eval_scheduler.cpu_budget import CpuBudget
    store=SQLiteJobStore(tmp_path/'db')
    runner=DatabaseRunner(tmp_path,store,[0],object(),cpu_budget=CpuBudget(total_cores=1,reserve_cores=0),execute=lambda *_:0)
    atomic_write(tmp_path/'recovery-exit.json',dict(owner='op',runner=runner._process_identity))
    # Missing fence table is not authorization to exit.
    assert runner.request_recovery_handoff() is False
    owned_fence(store,'op')
    atomic_write(tmp_path/'recovery-exit.json',dict(owner='wrong',runner=runner._process_identity))
    assert runner.request_recovery_handoff() is False
    atomic_write(tmp_path/'recovery-exit.json',dict(owner='op',runner=runner._process_identity))
    class Exited(BaseException):pass
    monkeypatch.setattr(os,'_exit',lambda code:(_ for _ in ()).throw(Exited(code)))
    with pytest.raises(Exited):runner.request_recovery_handoff()
    assert (tmp_path/'recovery-exit.ack.json').exists()
    assert not (tmp_path/'stop.request').exists()
    atomic_write(tmp_path/'stop.request',{'user':'paused'})
    assert runner.request_recovery_handoff() is False


def test_live_training_claim_is_adopted_without_duplicate_launch(tmp_path):
    from eval_scheduler.database_runner import DatabaseRunner
    from eval_scheduler.cpu_budget import CpuBudget
    root=tmp_path/'trainer';active=root/'attempt'/'active';active.mkdir(parents=True)
    trainer=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'])
    identity=process_identity(trainer.pid)
    atomic_write(root/'launcher.json',{'identity':identity})
    atomic_write(root/'supervisor.json',{'owner':identity,'launcher':identity})
    atomic_write(root/'active.json',{'control_dir':str(active)})
    atomic_write(active/'managed.json',{'supervisor_root':str(root)})
    atomic_write(active/'launch.json',{'ranks':[identity]})
    store=SQLiteJobStore(tmp_path/'db')
    job=Job('train',Action.TRAIN_UNTIL_STEP,'test','train',metadata={'cooperative_training':{'control_root':str(root)}})
    store.import_jobs([job]);claim=store.claim_jobs(['train'])['train']
    receipt=dict(job_id='train',token=claim.token,control_root=str(root),launcher=identity,supervisor=identity,active=str(active))
    atomic_write(tmp_path/'watchdog-reattach.json',dict(database=str(store.path),claims={'train':receipt}))
    class Pool:
        def close_all(self):pass
        def reopen(self):pass
        def snapshot_state(self):return {'slots':{}}
    calls=[]
    def execute(job,*_):
        assert job.metadata['watchdog_reattach']['token']==claim.token
        assert alive(identity);calls.append(job.job_id)
        (tmp_path/'training-progress').write_text('optimizer step advanced')
        return 0
    try:
        runner=DatabaseRunner(tmp_path,store,[0],Pool(),cpu_budget=CpuBudget(total_cores=1,reserve_cores=0),execute=execute)
        assert runner.run()=='done'
        assert calls==['train'] and alive(identity)
        assert store.load_jobs()[0].status==JobStatus.DONE
        assert not store.finish('train',claim.token,{'status':JobStatus.DONE})
    finally:trainer.terminate();trainer.wait(timeout=2)


@pytest.mark.parametrize('phase',['captured','launching'])
def test_recovery_journal_survives_helper_crash(crashed_scheduler,monkeypatch,phase):
    from eval_scheduler import recovery_engine as engine
    config,store,proc,worker,plan,state=crashed_scheduler
    original=engine.atomic_write;crashed=[]
    class HelperCrash(BaseException):pass
    def interrupt(path,value):
        original(path,value)
        if Path(path).name=='operation.json' and isinstance(value,dict) and value.get('phase')==phase and not crashed:
            crashed.append(1);raise HelperCrash()
    with monkeypatch.context() as scoped:
        scoped.setattr(engine,'atomic_write',interrupt)
        with pytest.raises(HelperCrash):engine.recover_scheduler(config,'crashresume')
    assert store.get_admin_lock()
    engine.recover_scheduler(config,'crashresume')
    wait_for(lambda:(plan/'useful-result.txt').exists())
    assert engine.recover_scheduler(config,'crashresume')['phase']=='complete'
    assert not alive(worker) and not store.get_admin_lock()


def test_ambiguous_process_access_prohibits_replay(tmp_path,monkeypatch):
    from types import SimpleNamespace
    from eval_scheduler import recovery_processes as processes
    import psutil
    own=process_identity()
    candidate=SimpleNamespace(pid=own['pid']+100000,info={'uids':SimpleNamespace(real=os.getuid())})
    def denied():raise psutil.AccessDenied(candidate.pid)
    candidate.environ=denied
    monkeypatch.setattr(processes.psutil,'process_iter',lambda *_:[candidate])
    monkeypatch.setattr(processes,'process_identity',lambda pid:{**own,'pid':pid})
    monkeypatch.setattr(processes,'validate_process',lambda _:None)
    monkeypatch.setattr(processes,'alive',lambda value:value['pid']==candidate.pid)
    with pytest.raises(RuntimeError,match='Cannot establish process ownership'):
        processes.discover(tmp_path,own)


def test_engine_reattaches_surviving_managed_trainer_end_to_end(tmp_path):
    plan=tmp_path/'plan';plan.mkdir();state=tmp_path/'state';state.mkdir()
    root=tmp_path/'trainer';active=root/'attempt/active';active.mkdir(parents=True)
    store=SQLiteJobStore(tmp_path/'db')
    store.import_jobs([Job('train',Action.TRAIN_UNTIL_STEP,'test','train',
        metadata={'cooperative_training':{'control_root':str(root)}})])
    code='''import sys,time
from pathlib import Path
from training_suspend.protocol import atomic_write,process_identity,exclusive
from eval_scheduler.store import SQLiteJobStore
from eval_scheduler.ownership import process_owner,spawn
plan,root=map(Path,sys.argv[1:3]);store=SQLiteJobStore(sys.argv[3]);active=root/'attempt/active'
with exclusive(str(store.path)+'.runner.lock'),exclusive(root/'boundary.lock'):
 claim=store.claim_jobs(['train'])['train']
 with process_owner(plan/'owners/jobs'/claim.token,job_id='train',token=claim.token):
  trainer=spawn([sys.executable,'-c','import time;time.sleep(90)'])
 identity=process_identity(trainer.pid)
 atomic_write(root/'launcher.json',dict(identity=identity))
 atomic_write(root/'supervisor.json',dict(owner=identity,launcher=identity))
 atomic_write(root/'active.json',dict(control_dir=str(active)))
 atomic_write(active/'managed.json',dict(supervisor_root=str(root)))
 atomic_write(active/'launch.json',dict(ranks=[identity]))
 atomic_write(plan/'runtime.json',dict(database=str(store.path),pid=__import__('os').getpid(),process_identity=process_identity(),watchdog_protocol=1,updated_at=time.time()))
 while True:time.sleep(1)
'''
    parent=subprocess.Popen([sys.executable,'-c',code,str(plan),str(root),str(store.path)])
    replacement='''import sys
from pathlib import Path
from training_suspend.protocol import read_json,validate_process
from eval_scheduler.store import SQLiteJobStore
from eval_scheduler.database_runner import DatabaseRunner
from eval_scheduler.cpu_budget import CpuBudget
plan,root=map(Path,sys.argv[1:3]);store=SQLiteJobStore(sys.argv[3])
class Pool:
 def close_all(self):pass
 def reopen(self):pass
 def snapshot_state(self):return {'slots':{}}
def execute(job,*args):
 assert job.metadata['watchdog_reattach']['token']==store.attempt_token('train')
 validate_process(read_json(root/'launcher.json')['identity'])
 (plan/'useful-training-progress').write_text('step 11')
 return 0
runner=DatabaseRunner(plan,store,[0],Pool(),cpu_budget=CpuBudget(total_cores=1,reserve_cores=0),execute=execute,poll_interval=.01)
assert runner.run()=='done'
'''
    trainer=None
    try:
        wait_for(lambda:(plan/'runtime.json').exists())
        trainer=read_json(root/'launcher.json')['identity']
        token=store.attempt_token('train')
        cfg=dict(database=str(store.path),plan_dir=str(plan),state_dir=str(state),repo_root=str(Path.cwd()),
                 control_roots=[str(root)],runner_command=[sys.executable,'-c',replacement,str(plan),str(root),str(store.path)],
                 runner_environment={},initial_runner_identity=process_identity(parent.pid))
        config=state/'config.json';atomic_write(config,cfg)
        parent.kill();parent.wait(timeout=2)
        assert alive(trainer)
        recover_scheduler(config,'survivor1')
        wait_for(lambda:(plan/'useful-training-progress').exists())
        wait_for(lambda:store.load_jobs()[0].status==JobStatus.DONE)
        assert recover_scheduler(config,'survivor1')['phase']=='complete'
        assert alive(trainer)
        receipt=read_json(plan/'watchdog-reattach.json')['claims']['train']
        assert receipt['token']==token and receipt['launcher']==trainer
        assert not store.get_admin_lock()
    finally:
        if parent.poll() is None:parent.kill()
        parent.wait(timeout=2)
        if trainer and alive(trainer):os.kill(trainer['pid'],signal.SIGKILL)


def test_unrelated_ancestry_is_proof_but_init_or_runner_ancestor_is_not(monkeypatch):
    from types import SimpleNamespace
    from eval_scheduler import recovery_processes as p
    identities={8:dict(pid=8,start_ticks='50'),9:dict(pid=9,start_ticks='100'),10:dict(pid=10,start_ticks='150')}
    monkeypatch.setattr(p,'process_identity',lambda pid:identities[pid])
    process=SimpleNamespace(parents=lambda:[SimpleNamespace(pid=10),SimpleNamespace(pid=8)])
    runner=dict(pid=20,start_ticks='120')
    assert p.unrelated_ancestry(process,runner,[])
    assert not p.unrelated_ancestry(process,runner,[identities[8]])
    assert not p.unrelated_ancestry(process,runner,None)
    process.parents=lambda:[SimpleNamespace(pid=1)]
    assert not p.unrelated_ancestry(process,runner,[])


def test_watchdog_dispatch_survives_restart_and_recovers_real_worker(crashed_scheduler):
    from eval_scheduler.watchdog import advance,DEFAULTS
    from eval_scheduler.watchdog_actions import tick
    config,store,proc,worker,plan,root=crashed_scheduler
    cfg={**DEFAULTS,**read_json(config)}
    proc.kill();proc.wait(timeout=2)
    sample=dict(phase='scheduler',phase_id='scheduler',counters={})
    state=advance({},sample,time.time()-601,cfg)
    state=advance(state,sample,time.time(),cfg)
    state=tick(config,cfg,state,sample)
    identity=state['action_pending']['id']
    # Simulate a watchdog restart while its detached action helper keeps running.
    state=json.loads(json.dumps(state))
    state=tick(config,cfg,state,sample)
    assert state['action_pending']['id']==identity
    result=root/'actions'/identity/'result.json'
    wait_for(result.exists,timeout=12)
    assert read_json(result)['status']=='completed'
    tick(config,cfg,state,sample)
    assert state['action_pending'] is None
    assert (plan/'useful-result.txt').read_text()=='4950' and not alive(worker)
    assert read_json(root/'actions/budgets.json')[state['incident']['id']]['attempts']==1
    assert not store.get_admin_lock()


def test_detached_automatic_service_restarts_observer_and_recovers_scheduler(crashed_scheduler):
    """Exercise configuration, bounded probes, supervisor and real action helpers."""
    import tempfile
    config,store,proc,worker,plan,original_state=crashed_scheduler
    with tempfile.TemporaryDirectory(prefix='hrm-watchdog-campaign-',dir='/var/tmp') as directory:
        root=Path(directory);cfg=read_json(config)
        cfg.update(mode='recover',recovery_protocol=1,state_dir=str(root),poll_seconds=.1,
            diagnose_seconds=.3,recover_seconds=.6,healthy_seconds=1,backoff_seconds=.2,
            runner_command=cfg['runner_command']+['--backend','sqlite','--persistent-vllm'],
            runner_environment=dict(PATH=os.environ['PATH'],TMPDIR=str(root/'runner'),
                                    EVAL_SCHEDULER_TMP_ROOT=str(root/'clients')))
        config=root/'config.json';atomic_write(config,cfg)
        service=subprocess.Popen([sys.executable,'-m','eval_scheduler.watchdog','supervise',str(config)],
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        try:
            wait_for(lambda:(root/'owner.json').exists())
            old=read_json(root/'owner.json');os.kill(old['pid'],signal.SIGKILL)
            wait_for(lambda:read_json(root/'owner.json')!=old,timeout=8)
            assert service.poll() is None
            proc.kill();proc.wait(timeout=2)
            wait_for(lambda:(plan/'useful-result.txt').exists(),timeout=15)
            wait_for(lambda:(read_json(root/'health.json').get('last_action') or {}).get('status')=='completed',timeout=8)
            health=read_json(root/'health.json')
            assert health['mode']=='recover' and not alive(worker)
            assert store.load_jobs()[0].status==JobStatus.DONE and not store.get_admin_lock()
            assert (plan/'useful-result.txt').read_text()=='4950'
            atomic_write(original_state/'automatic-service-evidence.json',dict(
                observer_restarted=True,useful_result=4950,health=health))
        finally:
            (root/'disable').write_text('isolated campaign complete')
            for path in (root/'owner.json',root/'actions/current.json'):
                if not path.exists():continue
                record=read_json(path)
                if path.name=='current.json':
                    owner=root/'actions'/record['id']/'owner.json'
                    if not owner.exists():continue
                    record=read_json(owner)
                if alive(record):os.kill(record['pid'],signal.SIGKILL)
            for path in (root/'operations').glob('*/launcher.json') if (root/'operations').exists() else []:
                identity=read_json(path)['identity']
                if alive(identity):os.kill(identity['pid'],signal.SIGKILL)
            if service.poll() is None:service.terminate()
            service.wait(timeout=3)
