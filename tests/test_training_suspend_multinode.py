import json
from pathlib import Path
import pytest
from training_suspend.multinode import MultiNodeController
from training_suspend.controller import RestoreDeferred
from training_suspend.protocol import atomic_write,rank_receipt


class Backend:
    hosts={'node0':'ssh0','node1':'ssh1'}
    def __init__(self):
        self.states={i:'running' for i in range(4)};self.events=[];self.foreign=False;self.fail=None;self.ram=10**12
    def snapshot(self,host,*_):
        ranks=range(2) if host=='node0' else range(2,4)
        allocations=[dict(pid=100+i%2,gpu=f'{host}-gpu{i%2}',mib=0 if self.states[i]=='checkpointed' else 1000) for i in ranks]
        if self.foreign:allocations.append(dict(pid=999,gpu=f'{host}-gpu0',mib=2000))
        return dict(states={str(i):self.states[i] for i in ranks},allocations=allocations,
                    free_mib={f'{host}-gpu{i}':10000 for i in range(2)},host_available_bytes=self.ram)
    def action(self,rank,root,token,action):
        i=rank['rank'];self.events.append((action,i))
        if self.fail==(action,i):raise RuntimeError('injected node failure')
        self.states[i]={'lock':'locked','checkpoint':'checkpointed','restore':'locked','unlock':'running'}[action]
        return dict(state=self.states[i])


def case(tmp_path):
    root=tmp_path;directory=root/'generation_000001';directory.mkdir();(root/'controller.lock').touch()
    # Deliberately duplicate PIDs across hosts, as container namespaces permit.
    ranks=[dict(rank=i,pid=100+i%2,host='node0' if i<2 else 'node1',start_ticks='10',boot_id='boot',cuda_job=[1,2]) for i in range(4)]
    token=dict(job_id='job',generation=1,step=10)
    ready=dict(token,ranks=ranks)
    atomic_write(root/'launch.json',dict(job_id='job',ranks=ranks,multinode=True))
    atomic_write(root/'suspend_ready.json',ready)
    for rank in ranks:atomic_write(directory/(rank_receipt('ready',rank,True)+'.json'),dict(token,**rank))
    backend=Backend();return MultiNodeController(root,backend),backend,directory


def test_global_barriers_and_duplicate_pid_namespaces(tmp_path):
    c,b,d=case(tmp_path);c.offload();c.restore()
    assert [a for a,i in b.events]==['lock']*4+['checkpoint']*4+['restore']*4+['unlock']*4
    assert len(list(d.glob('resume.rank_*')))==4
    for i in range(4):assert json.loads((d/f'resume.rank_{i}').read_text())['rank']==i


def test_partial_offload_never_admits_evals_and_can_restore(tmp_path):
    c,b,d=case(tmp_path);b.fail=('checkpoint',2)
    with pytest.raises(RuntimeError,match='injected'):c.offload()
    assert not (d/'offloaded.json').exists()
    assert not list(d.glob('resume.*'))
    b.fail=None;c.restore();assert set(b.states.values())=={'running'}


def test_partial_restore_never_releases_any_rank(tmp_path):
    c,b,d=case(tmp_path);c.offload();b.fail=('restore',2)
    with pytest.raises(RuntimeError):c.restore()
    assert not list(d.glob('resume.*'))
    assert not any(a=='unlock' for a,i in b.events)
    b.fail=None;c.restore();assert set(b.states.values())=={'running'}


def test_hold_and_foreign_work_defer_restore(tmp_path):
    c,b,d=case(tmp_path);c.offload();(tmp_path/'hold').touch()
    with pytest.raises(RestoreDeferred):c.restore()
    (tmp_path/'hold').unlink();b.foreign=True
    with pytest.raises(RestoreDeferred):c.restore()
    assert not list(d.glob('resume.*'))


def test_ram_and_readiness_fail_before_mutation(tmp_path):
    c,b,d=case(tmp_path);b.ram=1
    with pytest.raises(RuntimeError,match='RAM'):c.offload()
    assert not b.events
    b.ram=10**12
    p=d/'ready.rank_3.json';v=json.loads(p.read_text());v['start_ticks']='reused';atomic_write(p,v)
    with pytest.raises(RuntimeError,match='readiness'):c.offload()
    assert not b.events


def test_unoffloaded_cancel_uses_global_receipts(tmp_path):
    c,b,d=case(tmp_path);c.restore()
    assert len(list(d.glob('resume.rank_*')))==4
    assert not b.events


def test_scheduler_reuses_session_across_two_boundaries(tmp_path,monkeypatch):
    import threading,time
    from eval_scheduler.multinode_training import run_boundary
    from eval_scheduler.model import Job,Action
    from eval_scheduler import runtime
    from training_suspend.protocol import process_identity
    root=tmp_path/'session';active=root/'launches/job';active.mkdir(parents=True)
    controller,backend,directory=case(active)
    launch=json.loads((active/'launch.json').read_text());launch['session_id']='session';atomic_write(active/'launch.json',launch)
    atomic_write(root/'session.json',dict(session_id='session',launcher=process_identity()))
    atomic_write(tmp_path/'qualified.json',dict(passed=True,scope='XXL-wide-full-state'))
    atomic_write(tmp_path/'settings.json',dict(hosts=backend.hosts))
    md=dict(stop_after_step=10,cooperative_training=dict(multinode=True,control_root=str(root),
            qualified_receipt=str(tmp_path/'qualified.json'),settings_file=str(tmp_path/'settings.json')))
    j=Job('first',Action.TRAIN_UNTIL_STEP,'training','first',metadata=md)
    monkeypatch.setattr(runtime,'training_checkpoint_ready',lambda *_:(True,'synthetic checkpoint'))
    assert run_boundary(j,[0,1],backend=backend,poll_seconds=.005)==0
    assert (directory/'offloaded.json').exists()
    def advance_hook():
        deadline=time.monotonic()+3
        while not (directory/'resume.rank_3').exists():
            assert time.monotonic()<deadline;time.sleep(.005)
        ready=json.loads((active/'suspend_ready.json').read_text())
        atomic_write(active/'resumed.json',ready)
        time.sleep(.03)
        ready.update(generation=2,step=20)
        gen=active/'generation_000002';gen.mkdir()
        for rank in ready['ranks']:atomic_write(gen/(rank_receipt('ready',rank,True)+'.json'),dict(ready,**rank))
        atomic_write(active/'suspend_ready.json',ready)
    thread=threading.Thread(target=advance_hook);thread.start()
    try:assert run_boundary(j.with_updates(metadata={**md,'stop_after_step':20}),[0,1],backend=backend,poll_seconds=.005)==0
    finally:thread.join(timeout=3)
    assert not thread.is_alive()
    assert (active/'generation_000002/offloaded.json').exists()
    assert [a for a,i in backend.events].count('checkpoint')==8
    assert [a for a,i in backend.events].count('restore')==4


def test_tiny_smoke_cannot_enable_full_size_production(tmp_path):
    from eval_scheduler.multinode_training import run_boundary
    from eval_scheduler.model import Job,Action
    atomic_write(tmp_path/'qualification.json',dict(passed=True,scope='tiny recurrent HSDP'))
    j=Job('train',Action.TRAIN_UNTIL_STEP,'training','train',metadata=dict(cooperative_training=dict(
        control_root=str(tmp_path/'session'),qualified_receipt=str(tmp_path/'qualification.json'))))
    with pytest.raises(RuntimeError,match='Full-size'):run_boundary(j,[0])
