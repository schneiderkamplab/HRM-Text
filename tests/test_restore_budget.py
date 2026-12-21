import json
from pathlib import Path
import subprocess
import sys
import time

import pytest

from training_suspend.protocol import atomic_write,process_identity,validate_process
from training_suspend.restore_budget import record,limits
from training_suspend.supervisor import run_restore_controller,ControllerDrainError


def test_restore_deadline_cannot_refresh_on_restart(tmp_path):
    ready=dict(job_id='trainer',generation=1,step=10)
    atomic_write(tmp_path/'suspend_ready.json',ready)
    pause=dict(identity=f'{tmp_path}:1',step=10,started_at=100)
    record(tmp_path,pause,3700,'watchdog-deadline:one')
    record(tmp_path,{**pause,'started_at':500},4100,'watchdog-deadline:one')
    restore,ack,deadline=limits(tmp_path,900,120,now=3400)
    assert (restore,ack,deadline)==(100,50,3700)
    assert restore+ack<deadline-3400
    with pytest.raises(TimeoutError):limits(tmp_path,900,120,now=3700)
    with pytest.raises(RuntimeError,match='ownership'):
        record(tmp_path,pause,3700,'another-owner')


def test_restore_budget_rejects_wrong_suspension(tmp_path):
    atomic_write(tmp_path/'suspend_ready.json',dict(job_id='trainer',generation=2,step=20))
    with pytest.raises(RuntimeError,match='suspension'):
        record(tmp_path,dict(identity=f'{tmp_path}:1',step=10,started_at=0),3600,'owner')


def test_restore_timeout_drains_surviving_descendant_and_preserves_peer(tmp_path):
    output=tmp_path/'child.json'
    code="""import subprocess,sys,time
from training_suspend.protocol import atomic_write,process_identity
child=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'],start_new_session=True)
atomic_write(sys.argv[1],process_identity(child.pid))
time.sleep(60)
"""
    peer=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'])
    try:
        with pytest.raises(subprocess.TimeoutExpired):
            run_restore_controller([sys.executable,'-c',code,str(output)],.5)
        identity=json.loads(output.read_text())
        with pytest.raises((OSError,RuntimeError)):validate_process(identity)
        assert peer.poll() is None
    finally:peer.terminate();peer.wait(timeout=2)


def test_unkillable_restore_helper_is_not_a_disk_fallback_trigger(monkeypatch):
    import training_suspend.supervisor as supervisor
    real_stop=supervisor.stop_owned;children=[]
    real_popen=subprocess.Popen
    def spawn(*a,**kw):
        child=real_popen(*a,**kw);children.append(child);return child
    monkeypatch.setattr(supervisor.subprocess,'Popen',spawn)
    monkeypatch.setattr(supervisor,'stop_owned',lambda *_:(_ for _ in ()).throw(RuntimeError('unkillable')))
    try:
        with pytest.raises(ControllerDrainError,match='unkillable'):
            run_restore_controller([sys.executable,'-c','import time;time.sleep(60)'],.1)
    finally:
        for child in children:real_stop(child)


def test_fallback_budget_is_durable_and_user_hold_requires_owned_receipt(tmp_path):
    from training_suspend.supervisor import fallback_admitted,fallback_user_held
    active=tmp_path/'active';active.mkdir()
    ready=dict(job_id='trainer',generation=1,step=10)
    atomic_write(tmp_path/'watchdog-policy.json',dict(enabled=True))
    assert fallback_admitted(tmp_path,10,now=1000)
    assert not fallback_admitted(tmp_path,10,now=1100)
    assert fallback_admitted(tmp_path,10,now=1120)
    assert not fallback_admitted(tmp_path,10,now=1300)
    assert (tmp_path/'disk-fallback-blocked.json').exists()
    (tmp_path/'hold').write_text('scheduler owns evaluation interval\n')
    assert fallback_user_held(tmp_path,active,ready)
    atomic_write(tmp_path/'hold.owner.json',{**ready,'active':str(active),'kind':'scheduler_evaluation'})
    assert not fallback_user_held(tmp_path,active,ready)
    (active/'hold').write_text('explicit user pause')
    assert fallback_user_held(tmp_path,active,ready)
