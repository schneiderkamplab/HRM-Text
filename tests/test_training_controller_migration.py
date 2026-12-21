"""Isolated CPU trainer + dedicated Redis; no production process signals."""
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time

import psutil
import pytest

from training_suspend.protocol import atomic_write,read_json,process_identity,exclusive
from training_suspend import migration
from training_suspend.adoption import ExistingProcess
from eval_scheduler.store import SQLiteJobStore
from eval_scheduler.watchdog_recovery import owned_fence


def wait_for(predicate,timeout=8):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if predicate():return
        time.sleep(.02)
    raise AssertionError('Timed out waiting for controller ownership')


@pytest.fixture
def resources(tmp_path,monkeypatch):
    import shutil
    redis=shutil.which('redis-server') or next((p for p in ['/work/dfm/tmp/nccl-shim-tools/bin/redis-server',str(Path.cwd()/'logs/deployment/node2-20261117/cuda-runtime/bin/redis-server')] if Path(p).exists()),'redis-server')
    if not Path(redis).exists():pytest.skip('Dedicated test Redis unavailable')
    root=tmp_path/'control';active=root/'attempt/active';active.mkdir(parents=True)
    atomic_write(active/'managed.json',dict(supervisor_root=str(root)))
    libc=Path('/lib/x86_64-linux-gnu/libc.so.6')
    if not libc.exists():pytest.skip('Linux CPU fixture needs libc')
    settings=tmp_path/'settings.json'
    atomic_write(settings,dict(redis_server=redis,shim_library=str(libc),nccl_library=str(libc),cuda_checkpoint='unused'))
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    atomic_write(root/'kvs.txt',f'127.0.0.1:{port}\n')
    trainer_code="""import time,sys
from pathlib import Path
from training_suspend.protocol import atomic_write
n=0
while True:
 n+=1;atomic_write(Path(sys.argv[1])/'progress.json',{'step':n});time.sleep(.02)
"""
    supervisor_code=f'''import subprocess,sys,time
from pathlib import Path
from training_suspend.protocol import atomic_write,exclusive,process_identity
root=Path(sys.argv[1]);active=root/'attempt/active'
with exclusive(root/'supervisor.lock'):
 trainer=subprocess.Popen([sys.executable,'-c',{trainer_code!r},str(root)])
 identity=process_identity(trainer.pid)
 atomic_write(root/'supervisor.json',dict(owner=process_identity(),launcher=identity,attempt=0,attempt_root=str(root/'attempt'),command=['fake-trainer']))
 atomic_write(root/'active.json',dict(control_dir=str(active)))
 atomic_write(active/'launch.json',dict(ranks=[dict(identity,rank=0)]))
 trainer.wait()
'''
    outer_code=f'''import subprocess,sys,time
from pathlib import Path
from training_suspend.protocol import atomic_write,exclusive,process_identity
root=Path(sys.argv[1])
with exclusive(root/'launcher.lock'):
 redis=subprocess.Popen([{redis!r},'--bind','127.0.0.1','--port',{str(port)!r},'--save','','--appendonly','no'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 supervisor=subprocess.Popen([sys.executable,'-c',{supervisor_code!r},str(root)])
 atomic_write(root/'launcher.json',dict(identity=process_identity()))
 try:supervisor.wait()
 finally:redis.terminate();redis.wait()
'''
    outer=subprocess.Popen([sys.executable,'-c',outer_code,str(root)])
    wait_for(lambda:(active/'launch.json').exists() and (root/'progress.json').exists())
    store=SQLiteJobStore(tmp_path/'db');owned_fence(store,'test-migration')
    original_capture=migration.capture;original_cmdline=psutil.Process.cmdline
    supervisor_wrapper='import training_suspend.supervisor as s;s.gpu_uuids=lambda:set();s.main()'
    launcher_wrapper=f'''import sys,subprocess
import training_suspend.launcher as launcher
original=subprocess.Popen
def spawn(argv,*args,**kwargs):
 if len(argv)>2 and argv[1:3]==['-m','training_suspend.supervisor']:
  argv=[argv[0],'-c',{supervisor_wrapper!r},*argv[3:]]
 return original(argv,*args,**kwargs)
subprocess.Popen=spawn
launcher.main()
'''
    args=['--settings',str(settings),'--control-root',str(root),'--','fake-trainer']
    def capture(value):
        current=read_json(root/'launcher.json')['identity']['pid']
        existing_argv=original_cmdline(psutil.Process(current))
        adoption_args=(['--adopt',existing_argv[existing_argv.index('--adopt')+1]]
                       if '--adopt' in existing_argv else [])
        split=args.index('--')
        normalized=[*args[:split],*adoption_args,*args[split:]]
        with monkeypatch.context() as patch:
            patch.setattr(psutil.Process,'cmdline',lambda self:[sys.executable,'-m','training_suspend.launcher',*normalized] if self.pid==current else original_cmdline(self))
            doc,env=original_capture(value)
        # Use real production launcher/supervisor with only GPU discovery stubbed.
        doc['argv']=[sys.executable,'-c',launcher_wrapper,*args]
        return doc,env
    monkeypatch.setattr(migration,'capture',capture)
    doc,_=capture(root)
    try:yield root,tmp_path/'operation',store,doc
    finally:
        identities=[doc['old_launcher'],doc['old_supervisor'],doc['trainer'],doc['redis']]
        for name,field in [('launcher.json','identity'),('supervisor.json','owner')]:
            if (root/name).exists():identities.append(read_json(root/name)[field])
        for identity in identities:
            if migration.alive(identity):migration.signal_owner(identity,signal.SIGKILL)
        outer.wait(timeout=3)


def test_real_resource_transfer_preserves_trainer_redis_and_progress(resources):
    root,operation,store,before=resources
    start=read_json(root/'progress.json')['step']
    result=migration.migrate(root,operation,store,'test-migration')
    assert result['phase']=='adopted'
    assert result['new_launcher']!=before['old_launcher']
    assert result['new_supervisor']!=before['old_supervisor']
    assert migration.alive(before['trainer']) and migration.alive(before['redis'])
    assert read_json(root/'supervisor.json')['launcher']==before['trainer']
    wait_for(lambda:read_json(root/'progress.json')['step']>start+10)
    with pytest.raises(BlockingIOError),exclusive(root/'supervisor.lock'):pass
    with pytest.raises(BlockingIOError),exclusive(root/'launcher.lock'):pass
    host,port=before['kvs'].strip().split(':')
    with socket.create_connection((host,int(port)),timeout=1) as sock:
        sock.sendall(b'*1\r\n$4\r\nPING\r\n');assert sock.recv(1024).startswith(b'+PONG')
    assert migration.migrate(root,operation,store,'test-migration')['new_launcher']==result['new_launcher']


def test_repeated_controller_upgrade_preserves_already_adopted_resources(resources):
    root,operation,store,before=resources
    first=migration.migrate(root,operation,store,'test-migration')
    second=migration.migrate(root,operation.parent/'second-transfer',store,'test-migration')
    assert second['phase']=='adopted' and second['new_launcher']!=first['new_launcher']
    assert migration.alive(before['trainer']) and migration.alive(before['redis'])
    assert read_json(root/'supervisor.json')['launcher']==before['trainer']


def test_adopted_supervisor_survives_disposable_trainer_failure(resources):
    root,operation,store,before=resources
    atomic_write(root/'watchdog-policy.json',dict(enabled=True,state_dir=str(root/'watchdog')))
    result=migration.migrate(root,operation,store,'test-migration')
    migration.signal_owner(before['trainer'],signal.SIGKILL)
    wait_for(lambda:(root/'trainer-exited.json').exists(),timeout=12)
    receipt=read_json(root/'trainer-exited.json')
    assert receipt['launcher']==before['trainer']
    assert receipt['supervisor']==result['new_supervisor']
    assert receipt['returncode']!=0
    assert migration.alive(result['new_supervisor'])
    assert migration.alive(result['new_launcher']) and migration.alive(before['redis'])
    with pytest.raises(BlockingIOError),exclusive(root/'supervisor.lock'):pass
    # No request/proof: retain ownership without silently starting another trainer.
    assert read_json(root/'supervisor.json')['launcher']==before['trainer']


def test_resource_launcher_replaces_dead_supervisor_without_restarting_trainer(resources):
    root,operation,store,before=resources
    watcher=root/'watchdog';watcher.mkdir()
    atomic_write(watcher/'owner.json',process_identity())
    atomic_write(root/'watchdog-policy.json',dict(enabled=True,state_dir=str(watcher)))
    result=migration.migrate(root,operation,store,'test-migration')
    old_supervisor=result['new_supervisor']
    start=read_json(root/'progress.json')['step']
    migration.signal_owner(old_supervisor,signal.SIGKILL)
    wait_for(lambda:(root/'supervisor-exited.json').exists())
    assert migration.alive(result['new_launcher']) and migration.alive(before['redis'])
    wait_for(lambda:read_json(root/'progress.json')['step']>start+10)
    atomic_write(root/'supervisor-recovery.request.json',dict(request_id='replace1',incident='incident1',
        issuer=process_identity(),watchdog_state_dir=str(watcher),
        launcher=result['new_launcher'],supervisor=old_supervisor))
    receipt=root/'supervisor-recovery/replace1.json'
    wait_for(lambda:receipt.exists() and read_json(receipt)['status'] in ('adopted','rejected'),timeout=12)
    record=read_json(receipt)
    assert record['status']=='adopted',record
    assert record['replacement']!=old_supervisor and migration.alive(record['replacement'])
    assert read_json(root/'supervisor.json')['launcher']==before['trainer']
    assert migration.alive(before['redis'])
    after=read_json(root/'progress.json')['step']
    wait_for(lambda:read_json(root/'progress.json')['step']>after+10)
    with pytest.raises(BlockingIOError),exclusive(root/'supervisor.lock'):pass
    assert read_json(root/'supervisor-recovery/budget.json')['incident1']['attempts']==1


@pytest.mark.parametrize('phase',['frozen','parents_stopped','launching'])
def test_migration_helper_crash_preserves_resources_and_resumes(resources,monkeypatch,phase):
    root,operation,store,before=resources
    original=migration.atomic_write;triggered=[]
    class Crash(BaseException):pass
    def write(path,value):
        original(path,value)
        if Path(path).name=='migration.json' and value['phase']==phase and not triggered:
            triggered.append(1);raise Crash()
    with monkeypatch.context() as patch:
        patch.setattr(migration,'atomic_write',write)
        with pytest.raises(Crash):migration.migrate(root,operation,store,'test-migration')
    assert migration.alive(before['trainer']) and migration.alive(before['redis'])
    assert migration.migrate(root,operation,store,'test-migration')['phase']=='adopted'


def test_user_hold_preserves_all_resources(resources):
    root,operation,store,before=resources
    (Path(before['active'])/'hold').write_text('user pause')
    with pytest.raises(RuntimeError,match='hold'):
        migration.migrate(root,operation,store,'test-migration')
    assert all(migration.alive(before[k]) for k in ('old_launcher','old_supervisor','trainer','redis'))


def test_adopted_process_rejects_pid_reuse(monkeypatch):
    import training_suspend.adoption as adoption
    identity=process_identity();handle=ExistingProcess(identity)
    monkeypatch.setattr(adoption,'validate_process',lambda _:(_ for _ in ()).throw(RuntimeError('reused')))
    assert handle.poll()==255
    with pytest.raises(RuntimeError):handle.terminate()


def test_scheduler_recovery_upgrades_controller_then_adopts_same_training_claim(resources,tmp_path):
    from eval_scheduler.model import Job,Action,JobStatus
    from eval_scheduler.recovery_engine import recover_scheduler
    root,operation,store,before=resources
    owned_fence(store,'test-migration',False)
    store.import_jobs([Job('train',Action.TRAIN_UNTIL_STEP,'test','train',metadata={'cooperative_training':{'control_root':str(root)}})])
    plan=tmp_path/'plan';plan.mkdir();state=tmp_path/'watchdog';state.mkdir()
    code='''import sys,time
from pathlib import Path
from training_suspend.protocol import atomic_write,process_identity,exclusive
from eval_scheduler.store import SQLiteJobStore
plan=Path(sys.argv[1]);store=SQLiteJobStore(sys.argv[2])
with exclusive(str(store.path)+'.runner.lock'):
 claim=store.claim_jobs(['train'])['train']
 atomic_write(plan/'runtime.json',dict(database=str(store.path),pid=__import__('os').getpid(),process_identity=process_identity(),watchdog_protocol=1,updated_at=time.time()))
 while True:time.sleep(1)
'''
    scheduler=subprocess.Popen([sys.executable,'-c',code,str(plan),str(store.path)])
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
 assert 'training-recovery-v1' in read_json(root/'supervisor.json')['capabilities']
 validate_process(read_json(root/'supervisor.json')['launcher'])
 (plan/'useful-progress').write_text('boundary completed')
 return 0
runner=DatabaseRunner(plan,store,[0],Pool(),cpu_budget=CpuBudget(total_cores=1,reserve_cores=0),execute=execute,poll_interval=.01)
assert runner.run()=='done'
'''
    try:
        wait_for(lambda:(plan/'runtime.json').exists())
        token=store.attempt_token('train')
        cfg=dict(database=str(store.path),plan_dir=str(plan),state_dir=str(state),repo_root=str(Path.cwd()),
             control_roots=[str(root)],upgrade_training_supervisors=True,
             runner_command=[sys.executable,'-c',replacement,str(plan),str(root),str(store.path)],runner_environment={})
        config=state/'config.json';atomic_write(config,cfg)
        result=recover_scheduler(config,'upgrade1')
        wait_for(lambda:(plan/'useful-progress').exists())
        wait_for(lambda:store.load_jobs()[0].status==JobStatus.DONE)
        assert recover_scheduler(config,'upgrade1')['phase']=='complete'
        receipt=read_json(plan/'watchdog-reattach.json')['claims']['train']
        assert receipt['token']==token and receipt['launcher']!=before['old_launcher']
        assert migration.alive(before['trainer']) and migration.alive(before['redis'])
        assert not store.get_admin_lock()
    finally:
        if scheduler.poll() is None:scheduler.kill()
        scheduler.wait(timeout=3)
