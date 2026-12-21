import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from eval_scheduler.cluster_protocol import ClusterClient, ClusterProtocolError, start_cluster_server
from eval_scheduler.distributed_pool import DistributedServerPool, EvalWorkerService, RemoteEvalNode
from eval_scheduler.model import Action, Job, JobStatus
from eval_scheduler.database_runner import DatabaseRunner
from eval_scheduler.cpu_budget import CpuBudget
from eval_scheduler.store import SQLiteJobStore
from eval_scheduler import runtime


class Pool:
    gpus=(0,1,2,3,4,5,6,7)
    def __init__(self):self.drained=False
    def close_all(self,timeout=None):self.drained=True
    def reopen(self):assert self.drained;self.drained=False
    def shutdown(self,timeout=None):self.close_all()
    def configured_job(self,j):return j
    def preflight(self,j):return j
    def snapshot_state(self):return dict(slots={g:{} for g in self.gpus},totals=dict(clients=0,capacity=8))


@pytest.fixture
def service(tmp_path):
    calls=[]
    def execute(j,*args):calls.append(j.job_id);return 0
    s=EvalWorkerService(Pool(),tmp_path,'node1',execute=execute)
    server,thread=start_cluster_server(s,host='127.0.0.1',port=0,token='secret')
    c=ClusterClient(f'http://127.0.0.1:{server.server_port}','secret',timeout=2)
    remote=RemoteEvalNode('node1',c,'owner',poll_interval=.005,timeout=2)
    remote.close_all();remote.reopen()
    yield s,remote,c,calls
    s.executor.shutdown();server.shutdown();server.server_close();thread.join()


def job(name='eval',**kwargs):
    return Job(name,Action.EVAL_STANDARD,'test',name,metadata={'external_model':'fake'},**kwargs)


def test_authenticated_idempotent_claim_and_fencing(service):
    s,r,c,calls=service;j=job()
    assert r.execute(j,'claim-one')==0
    assert r.execute(j,'claim-one')==0
    assert calls==['eval']
    with pytest.raises(ClusterProtocolError):r.request('/v1/submit',token='claim-one',job=job('different').to_row())
    with pytest.raises(ClusterProtocolError):c.request('/v1/reopen',dict(owner='owner',generation='stale'))
    with pytest.raises(ClusterProtocolError):ClusterClient(c.base_url,'wrong').request('/v1/state')
    with pytest.raises(ClusterProtocolError):c.request('/v1/bind',dict(owner='another'))


def test_busy_remote_refuses_exclusive_work_then_drains(service):
    s,r,c,calls=service;entered=threading.Event();release=threading.Event()
    def execute(*_):entered.set();assert release.wait(3);return 0
    s.execute=execute
    with ThreadPoolExecutor() as ex:
        f=ex.submit(r.execute,job(),'busy');assert entered.wait(2)
        with pytest.raises(RuntimeError,match='active'):r.close_all()
        release.set();assert f.result()==0
    r.close_all();assert s.pool.drained
    assert not s.accepting
    r.reopen();assert s.accepting


def test_lost_submit_response_is_idempotently_recoverable(service):
    s,r,c,calls=service;original=c.request;lost=[False]
    def request(path,payload=None):
        result=original(path,payload)
        if path=='/v1/submit' and not lost[0]:lost[0]=True;raise ClusterProtocolError('response lost')
        return result
    c.request=request
    with pytest.raises(ClusterProtocolError):r.execute(job(),'same-token')
    assert r.uncertain
    assert r.execute(job(),'same-token')==0
    r.close_all();assert not r.uncertain;assert calls==['eval']


def test_worker_restart_fails_closed(service):
    s,r,c,calls=service;s.generation='new-worker'
    with pytest.raises(ClusterProtocolError):r.close_all()
    assert r.uncertain


def test_completed_execution_error_does_not_poison_remote_admission(service):
    s,r,c,calls=service
    def fail(*args):
        raise RuntimeError('judge port already in use')
    s.execute=fail
    assert r.execute(job(), 'failed-claim') == 72
    assert not r.uncertain
    # Idempotent submit of the completed failure also returns its known status.
    assert r.execute(job(), 'failed-claim') == 72
    s.execute=lambda *args: 0
    assert r.execute(job('next'), 'next-claim') == 0
    r.close_all()
    assert not r.uncertain


def test_train_eval_train_uses_both_nodes_and_one_sqlite_owner(tmp_path,service,monkeypatch):
    s,r,c,calls=service
    # The fixture started accepting. Drain it for the initial training lease.
    local=Pool();pool=DistributedServerPool(local,[r],node_id='node0')
    events=[];lock=threading.Lock();both=threading.Barrier(2,timeout=3)
    def eval_remote(j,*_):
        with lock:events.append(('node1',j.job_id))
        both.wait();return 0
    s.execute=eval_remote
    def execute(j,gpu,p,gpus):
        if j.action==Action.EVAL_STANDARD:
            with lock:events.append(('node0',j.job_id))
            both.wait();return 0
        if j.action==Action.TRAIN_UNTIL_STEP:
            assert local.drained and s.pool.drained
            assert not s.accepting
            with lock:events.append(('train',j.job_id))
        return 0
    monkeypatch.setattr(runtime,'run_job',execute)
    jobs=[Job('train1',Action.TRAIN_UNTIL_STEP,'training','first'),
          job('eval1',deps=('train1',)),job('eval2',deps=('train1',)),
          Job('train2',Action.TRAIN_UNTIL_STEP,'training','next',deps=('eval1','eval2'),deps_mode='terminal')]
    store=SQLiteJobStore(tmp_path/'db.sqlite');store.import_jobs(jobs)
    runner=DatabaseRunner(tmp_path,store,[0,1],pool,cpu_budget=CpuBudget(8,0),execute=execute,
                          headroom=lambda *_:True,poll_interval=.01)
    try:
        assert runner.run()=='done'
        assert all(j.status==JobStatus.DONE for j in store.load_jobs())
        assert events[0]==('train','train1') and events[-1]==('train','train2')
        assert {n for n,j in events if j.startswith('eval')}=={'node0','node1'}
        assert len(pool.snapshot_state()['slots'])==16
    finally:pool.shutdown()


def test_foreign_gpu_process_prevents_drain(service):
    s,r,c,calls=service
    s.drained_guard=lambda:(_ for _ in ()).throw(RuntimeError('foreign GPU process'))
    with pytest.raises(RuntimeError,match='foreign'):r.close_all()


def test_transient_reset_reuses_submission_token(service):
    from eval_scheduler.cluster_protocol import ClusterTransportError
    s,r,c,calls=service;original=c.request;lost=[False]
    def request(path,payload=None):
        value=original(path,payload)
        if path=='/v1/submit' and not lost[0]:
            lost[0]=True
            raise ClusterTransportError('response lost after accepted submit')
        return value
    c.request=request
    assert r.execute(job(),'same-token-after-reset')==0
    assert calls==['eval'] and not r.uncertain


def test_uncertain_pool_defers_without_failing_new_jobs(service):
    from eval_scheduler.shared_pool import ServerCapacityTimeout
    s,r,c,calls=service;pool=DistributedServerPool(Pool(),[r])
    r.uncertain=True
    try:
        with pytest.raises(ServerCapacityTimeout):pool.execute_client(job(),'never-submitted')
        assert calls==[]
    finally:pool.shutdown()


def test_burst_of_64_remote_claims_completes_once_each(service):
    s,r,c,calls=service
    with ThreadPoolExecutor(max_workers=64) as executor:
        outcomes=list(executor.map(lambda i:r.execute(job(f'eval-{i}'),f'burst-{i}'),range(64)))
    assert outcomes==[0]*64
    assert sorted(calls)==sorted(f'eval-{i}' for i in range(64))
    assert not r.uncertain
    r.close_all()


def test_coordinator_restart_opens_fresh_worker_without_export_row(service):
    s,r,c,calls=service;r.close_all();assert not s.accepting
    pool=DistributedServerPool(Pool(),[r])
    try:
        assert s.accepting
        assert r.execute(job(),'first-after-coordinator-restart')==0
    finally:pool.shutdown()


def test_reconcile_idle_uncertain_worker(service):
    s,r,c,calls=service
    r.uncertain=True
    assert r.reconcile()
    assert not r.uncertain and s.accepting
    assert r.execute(job(),'after-recovery')==0


def test_reconcile_never_accepts_replacement_worker(service):
    s,r,c,calls=service
    r.uncertain=True
    s.generation='replacement'
    with pytest.raises(ClusterProtocolError):r.reconcile()
    assert r.uncertain


def test_reconcile_does_not_drain_active_claim(service):
    s,r,c,calls=service
    s.records['busy']=dict(state='running',job_id='busy')
    r.uncertain=True
    assert not r.reconcile()
    assert r.uncertain
    s.records.clear()


def test_monitor_recovers_uncertainty_without_coordinator_restart(service):
    s,r,c,calls=service
    pool=DistributedServerPool(Pool(),[r])
    try:
        r.uncertain=True
        deadline=time.monotonic()+5
        while r.uncertain and time.monotonic()<deadline:time.sleep(.02)
        assert not r.uncertain
        assert s.accepting
    finally:pool.shutdown()


def test_timed_out_eval_releases_terminal_training_dependency(tmp_path,service,monkeypatch):
    s,r,c,calls=service
    pool=DistributedServerPool(Pool(),[r])
    events=[]
    def execute(j,*args):
        events.append(j.job_id)
        if j.action==Action.EVAL_STANDARD:return 124
        assert pool.local.drained and s.pool.drained
        return 0
    monkeypatch.setattr(runtime,'run_job',execute)
    store=SQLiteJobStore(tmp_path/'db.sqlite')
    store.import_jobs([job('stuck',max_retries=5),
        Job('resume',Action.TRAIN_UNTIL_STEP,'training','next',deps=('stuck',),deps_mode='terminal')])
    runner=DatabaseRunner(tmp_path,store,[0,1],pool,cpu_budget=CpuBudget(8,0),execute=execute,
                          headroom=lambda *_:True,poll_interval=.01)
    try:
        assert runner.run()=='done'
        states={j.job_id:j.status for j in store.load_jobs()}
        assert states=={'stuck':JobStatus.FAILED,'resume':JobStatus.DONE}
        assert events==['stuck','resume']
    finally:pool.shutdown()


def test_uncertain_admission_deferral_has_finite_budget(service):
    s,r,c,calls=service
    pool=DistributedServerPool(Pool(),[r])
    try:
        r.uncertain=True
        pool.capacity_wait['waiting']=time.monotonic()-301
        with pytest.raises(RuntimeError,match='five minutes'):
            pool.execute_client(job('waiting'),'never-submitted')
        assert calls==[]
    finally:
        r.uncertain=False
        pool.shutdown()
