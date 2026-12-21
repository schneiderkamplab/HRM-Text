import threading
import time

from eval_scheduler.model import Action,JobStatus
from eval_scheduler.store import SQLiteJobStore
from eval_scheduler.publication_retry import retry_delay
from test_database_runner import setup,job


def test_publication_backoff_is_durable_and_does_not_gate_gpu_jobs(tmp_path,monkeypatch):
    import eval_scheduler.store as store_module
    now=[1000.]
    monkeypatch.setattr(store_module.time,'time',lambda:now[0])
    writer=job('publish',Action.AVERAGE,max_retries=2,metadata={'wandb_run_id':'run'})
    gpu=job('gpu',Action.EVAL_DFM)
    store=SQLiteJobStore(tmp_path/'jobs.sqlite');store.import_jobs([writer,gpu])
    claim=store.claim_jobs(['publish'])['publish']
    assert store.finish('publish',claim.token,{'status':JobStatus.PENDING,'attempt':1})
    store=SQLiteJobStore(store.path)
    assert [j.job_id for j in store.ready_jobs()]==['gpu']
    assert not store.claim_jobs(['publish'])
    assert store.next_publication_retry()==1030
    now[0]=1030
    claim=store.claim_jobs(['publish'])['publish']
    assert store.finish('publish',claim.token,{'status':JobStatus.DONE})
    assert store.next_publication_retry() is None
    assert retry_delay(100)==300


def test_runner_releases_cpu_and_continues_gpu_during_publication_backoff(tmp_path,monkeypatch):
    import eval_scheduler.publication_retry as retry
    monkeypatch.setattr(retry,'retry_delay',lambda _: .2)
    failed=threading.Event();gpu_done=threading.Event();calls=[]
    def execute(current,*_):
        calls.append(current.job_id)
        if current.job_id=='publish':
            if calls.count('publish')==1:
                failed.set();return 1
            assert gpu_done.is_set()
        else:
            assert failed.wait(2);gpu_done.set()
        return 0
    writer=job('publish',Action.AVERAGE,max_retries=1,metadata={'wandb_run_id':'run'})
    runner,store,_=setup(tmp_path,[writer,job('gpu',Action.EVAL_DFM)],execute)
    assert runner.run()=='done'
    assert calls==['publish','gpu','publish']
    assert runner.cpu_budget.available_cores==runner.cpu_budget.capacity
    assert all(j.status==JobStatus.DONE for j in store.load_jobs())


def test_exhausted_publication_is_not_automatically_requeued(tmp_path):
    store=SQLiteJobStore(tmp_path/'jobs.sqlite')
    store.import_jobs([job('publish',Action.AVERAGE,metadata={'wandb_run_id':'run'})])
    claim=store.claim_jobs(['publish'])['publish']
    store.finish('publish',claim.token,{'status':JobStatus.FAILED,'attempt':1})
    assert not store.ready_jobs() and store.next_publication_retry() is None
