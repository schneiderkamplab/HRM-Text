"""CPU-only exact-generation rejection and persistent supervisor budgets."""
import subprocess
from types import SimpleNamespace

import pytest

from training_suspend.protocol import atomic_write,read_json,process_identity
from training_suspend.supervisor_recovery import capture,replace_requested


@pytest.fixture
def resources(tmp_path):
    trainer=subprocess.Popen(['sleep','60']);redis=subprocess.Popen(['sleep','60'])
    old=subprocess.Popen(['sleep','60']);old_identity=process_identity(old.pid)
    old.terminate();old.wait(timeout=2)
    root=tmp_path/'root';active=root/'attempt'/'active';active.mkdir(parents=True)
    watcher=root/'watchdog';watcher.mkdir()
    identity=process_identity();trainer_identity=process_identity(trainer.pid)
    atomic_write(root/'launcher.json',dict(identity=identity))
    atomic_write(root/'supervisor.json',dict(owner=old_identity,launcher=trainer_identity,
        command=['unused'],attempt=0,attempt_root=str(active.parent)))
    atomic_write(root/'active.json',dict(control_dir=str(active)))
    atomic_write(active/'managed.json',dict(supervisor_root=str(root)))
    atomic_write(active/'launch.json',dict(ranks=[dict(trainer_identity,rank=0)]))
    atomic_write(root/'watchdog-policy.json',dict(enabled=True,state_dir=str(watcher)))
    atomic_write(watcher/'owner.json',identity)
    (root/'kvs.txt').write_text('127.0.0.1:1\n')
    request=dict(request_id='request1',incident='incident1',issuer=identity,
        watchdog_state_dir=str(watcher),launcher=identity,supervisor=old_identity)
    atomic_write(root/'supervisor-recovery.request.json',request)
    try:yield root,redis,old,trainer,request
    finally:
        for child in (trainer,redis):
            if child.poll() is None:child.kill()
            child.wait(timeout=2)


def test_failed_replacements_use_persistent_two_attempt_budget(resources):
    root,redis,old,trainer,request=resources
    calls=[]
    def fail(journal):calls.append(journal);raise RuntimeError('injected spawn failure')
    assert replace_requested(root,redis,old,fail,now=1000) is None
    assert len(calls)==1 and trainer.poll() is None and redis.poll() is None
    # Immutable consumed requests cannot be replayed, even after backoff.
    assert replace_requested(root,redis,old,fail,now=1300) is None
    assert len(calls)==1
    atomic_write(root/'supervisor-recovery.request.json',{**request,'request_id':'request2'})
    replace_requested(root,redis,old,fail,now=1100)
    assert len(calls)==1
    replace_requested(root,redis,old,fail,now=1200)
    assert len(calls)==2
    atomic_write(root/'supervisor-recovery.request.json',{**request,'request_id':'request3'})
    replace_requested(root,redis,old,fail,now=1400)
    assert len(calls)==2
    assert read_json(root/'supervisor-recovery/request3.json')['status']=='exhausted'


def test_hold_and_generation_mismatch_never_spawn(resources):
    root,redis,old,trainer,request=resources
    def forbidden(*_):raise AssertionError('must not spawn')
    (root/'hold').write_text('user pause')
    with pytest.raises(RuntimeError,match='hold'):replace_requested(root,redis,old,forbidden)
    (root/'hold').unlink()
    atomic_write(root/'supervisor-recovery.request.json',{**request,'supervisor':process_identity()})
    with pytest.raises(RuntimeError,match='generation'):replace_requested(root,redis,old,forbidden)
    assert trainer.poll() is None and redis.poll() is None


def test_live_or_unowned_training_generation_is_rejected(resources):
    root,redis,old,trainer,_=resources
    owner=read_json(root/'supervisor.json')
    atomic_write(root/'supervisor.json',{**owner,'owner':process_identity()})
    with pytest.raises(RuntimeError,match='still alive'):
        capture(root,redis,process_identity()['pid'])
    atomic_write(root/'supervisor.json',owner)
    active=read_json(root/'active.json')['control_dir']
    from pathlib import Path
    atomic_write(Path(active)/'launch.json',dict(ranks=[process_identity(redis.pid)]))
    with pytest.raises(RuntimeError,match='Rank ownership'):capture(root,redis,old.pid)


@pytest.mark.parametrize('after_commit',[False,True])
def test_receipt_failure_never_stops_adopted_resources(resources,monkeypatch,after_commit):
    import training_suspend.supervisor_recovery as recovery
    root,redis,old,trainer,request=resources
    before=read_json(root/'supervisor.json')
    class Child:
        pid=process_identity()['pid']
        returncode=None
        stopped=False
        def poll(self):return self.returncode
        def terminate(self):self.stopped=True;self.returncode=1
        def wait(self,timeout):return self.returncode
    child=Child()
    def spawn(journal):
        atomic_write(root/'supervisor.json',{**before,'owner':process_identity()})
        return child
    original=recovery.atomic_write
    def write(path,value):
        if value.get('status')=='adopted' and after_commit:
            raise OSError('receipt filesystem failure after commit')
        if value.get('phase')=='adopted' and not after_commit:
            raise OSError('journal filesystem failure before commit')
        original(path,value)
    monkeypatch.setattr(recovery,'atomic_write',write)
    result=replace_requested(root,redis,old,spawn,now=1000)
    if after_commit:
        assert result is child and not child.stopped
    else:
        assert result is None and child.stopped
        assert read_json(root/'supervisor.json')==before
    assert trainer.poll() is None and redis.poll() is None
