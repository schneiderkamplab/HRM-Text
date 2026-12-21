import threading


def test_controller_failure_preserves_boundary_evidence_without_new_launch(tmp_path):
    import subprocess
    from training_suspend.protocol import atomic_write, read_json, process_identity
    from eval_scheduler.cooperative_training import retain_failed_boundary
    assert not retain_failed_boundary(tmp_path,'training',100)
    proc=subprocess.Popen(['sleep','60'])
    identity=process_identity(proc.pid)
    atomic_write(tmp_path/'launcher.json',dict(identity=identity))
    atomic_write(tmp_path/'watchdog-policy.json',dict(enabled=True))
    proc.terminate();proc.wait(timeout=2)
    assert retain_failed_boundary(tmp_path,'training',100)
    record=read_json(tmp_path/'boundary-recovery-required.json')
    assert record['owners']['launcher']['identity']==identity
    assert retain_failed_boundary(tmp_path,'training',100)
    assert read_json(tmp_path/'boundary-recovery-required.json')==record
    # Retention neither clears a user hold nor authorizes another launch.
    (tmp_path/'hold').write_text('user pause')
    assert retain_failed_boundary(tmp_path,'training',100)
    assert (tmp_path/'hold').read_text()=='user pause'

from eval_scheduler.model import Action, JobStatus
from test_database_runner import setup, job


def test_real_boundary_retains_sqlite_claim_after_controller_death(tmp_path, monkeypatch):
    import subprocess
    import sys
    import time
    from training_suspend.protocol import atomic_write, process_identity
    from eval_scheduler.cooperative_training import run_boundary
    from eval_scheduler import runtime
    root=tmp_path/'control';root.mkdir()
    proc=subprocess.Popen(['sleep','60'])
    atomic_write(root/'launcher.json',dict(identity=process_identity(proc.pid)))
    atomic_write(root/'watchdog-policy.json',dict(enabled=True))
    complete=threading.Event();entered=threading.Event();later=threading.Event()
    monkeypatch.setattr(runtime,'training_checkpoint_ready',lambda *_:(complete.is_set(),'test checkpoint'))
    first=job('first',Action.TRAIN_UNTIL_STEP,log_dir=str(tmp_path/'logs'),metadata={
        'stop_after_step':100,'cooperative_training':{'control_root':str(root),
        'python':sys.executable,'cuda_checkpoint':'unused'}})
    second=job('second',Action.TRAIN_UNTIL_STEP,deps=('first',),metadata={'dependency_mode':'terminal'})
    def execute(current,*_):
        if current.job_id=='first':
            entered.set()
            return run_boundary(current,[])
        later.set();return 0
    runner,store,_=setup(tmp_path,[first,second],execute)
    thread=threading.Thread(target=runner.run);thread.start()
    try:
        assert entered.wait(3)
        # The symlink is created before the boundary loop enters. Keep the
        # disposable controller alive until that loop owns its lifetime lock.
        deadline=time.monotonic()+3
        while not (root/'boundary.lock').exists():
            assert time.monotonic()<deadline;time.sleep(.01)
        time.sleep(.1)
        proc.terminate();proc.wait(timeout=2)
        deadline=time.monotonic()+4
        while not (root/'boundary-recovery-required.json').exists():
            assert time.monotonic()<deadline;time.sleep(.02)
        rows={j.job_id:j for j in store.load_jobs()}
        assert rows['first'].status==JobStatus.RUNNING
        assert rows['second'].status==JobStatus.PENDING and not later.is_set()
    finally:
        complete.set()
        if proc.poll() is None:proc.kill();proc.wait(timeout=2)
        thread.join(5)
    assert not thread.is_alive() and later.is_set()


def test_training_not_blocked_by_running_publication(tmp_path):
    publishing = threading.Event()
    trained = threading.Event()

    def execute(current, *args):
        if current.job_id == 'publish':
            publishing.set()
            assert trained.wait(3), 'CPU publication blocked training'
        elif current.job_id == 'eval':
            assert publishing.wait(3)
        elif current.job_id == 'train':
            trained.set()
        return 0

    jobs = [job('publish'), job('eval', Action.EVAL_DFM),
            job('teardown', Action.TEARDOWN_EVAL, deps=('eval',)),
            job('train', Action.TRAIN_UNTIL_STEP, deps=('eval',))]
    runner, store, _ = setup(tmp_path, jobs, execute)
    assert runner.run() == 'done'
    assert all(j.status == JobStatus.DONE for j in store.load_jobs())


def test_explicit_user_hold_is_distinct_from_scheduler_hold(tmp_path):
    from eval_scheduler.cooperative_training import user_held
    active = tmp_path / 'active'
    active.mkdir()
    assert not user_held(tmp_path, active)
    (tmp_path / 'hold').write_text('Explicit user hold: wait for my resume command')
    assert user_held(tmp_path, active)
    (tmp_path / 'hold').write_text('scheduler owns evaluation interval\n')
    assert not user_held(tmp_path, active)
    (active / 'hold').write_text('manual pause')
    assert user_held(tmp_path, active)


def test_disk_handoff_requires_offload_and_never_stops_resumed_trainer(tmp_path):
    import json
    import pytest
    from eval_scheduler.cooperative_training import disk_handoff
    active=tmp_path/'active';active.mkdir()
    (tmp_path/'active.json').write_text(json.dumps({'control_dir':str(active)}))
    state=tmp_path/'checkpoint.json';state.write_text(json.dumps({'step':150000,'checkpoint_kind':'regular'}))
    ready={'job_id':'test','generation':1,'step':150000,'checkpoint':str(state),'ranks':[]}
    (active/'suspend_ready.json').write_text(json.dumps(ready))
    generation=active/'generation_000001';generation.mkdir()
    settings={'control_root':str(tmp_path),'step':150000}
    with pytest.raises(FileNotFoundError):disk_handoff(settings)
    assert not (tmp_path/'stop.request').exists()
    (generation/'offloaded.json').write_text(json.dumps(ready))
    (active/'resumed.json').write_text(json.dumps(ready))
    with pytest.raises(RuntimeError,match='already resumed'):disk_handoff(settings)
    assert not (tmp_path/'stop.request').exists()


def test_disk_handoff_stops_only_verified_suspended_predecessor(tmp_path,monkeypatch):
    import json
    import training_suspend.protocol as protocol
    from eval_scheduler.cooperative_training import disk_handoff
    active=tmp_path/'active';active.mkdir()
    (tmp_path/'active.json').write_text(json.dumps({'control_dir':str(active)}))
    (tmp_path/'launcher.json').write_text(json.dumps({'identity':{'pid':99999999}}))
    state=tmp_path/'checkpoint.json';state.write_text(json.dumps({'step':150000,'checkpoint_kind':'regular'}))
    ready={'job_id':'test','generation':1,'step':150000,'checkpoint':str(state),'ranks':[]}
    (active/'suspend_ready.json').write_text(json.dumps(ready))
    generation=active/'generation_000001';generation.mkdir()
    (generation/'offloaded.json').write_text(json.dumps(ready))
    def gone(identity):raise ProcessLookupError()
    monkeypatch.setattr(protocol,'validate_process',gone)
    disk_handoff({'control_root':str(tmp_path),'step':150000})
    assert (tmp_path/'stop.request').exists()
    assert (tmp_path/'hold').exists()


def test_recovered_old_boundary_offloads_actual_later_checkpoint(tmp_path, monkeypatch):
    import os,sys
    from training_suspend.protocol import atomic_write,process_identity,read_json
    from eval_scheduler import runtime,cooperative_training
    from eval_scheduler.evaluation_pause import record_handoff
    root=tmp_path/'control';root.mkdir();active=root/'active';active.mkdir()
    atomic_write(root/'launcher.json',{'identity':process_identity(os.getpid())})
    atomic_write(root/'active.json',{'control_dir':str(active)})
    ckpt=tmp_path/'checkpoint_state_step_450.json';atomic_write(ckpt,{'step':450,'tag':'step_450'})
    ready={'job_id':'test','generation':1,'step':450,'checkpoint':str(ckpt),'ready_at':1.0,'ranks':[]}
    atomic_write(active/'suspend_ready.json',ready)
    j=job('old400',Action.TRAIN_UNTIL_STEP,log_dir=str(tmp_path/'logs'),metadata={
        'stop_after_step':400,'ckpt_tag':'step_400','ckpt_path':str(tmp_path),'cooperative_training':{
        'control_root':str(root),'python':sys.executable,'cuda_checkpoint':'unused'}})
    checked=[]
    monkeypatch.setattr(runtime,'training_checkpoint_ready',lambda j,s:(checked.append(s) or j.metadata['ckpt_tag']==f'step_{s}',''))
    def offload(*a,**kw):
        from types import SimpleNamespace
        atomic_write(active/'generation_000001'/'offloaded.json',ready)
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(cooperative_training.subprocess,'run',offload)
    assert cooperative_training.run_boundary(j,[])==0
    assert 400 in checked and 450 in checked
    assert read_json(root/'hold.owner.json')['step']==450
    receipt=record_handoff(j)
    assert receipt['step']==450 and receipt['ckpt_tag']=='step_450'
    assert receipt['started_at']==1.0
