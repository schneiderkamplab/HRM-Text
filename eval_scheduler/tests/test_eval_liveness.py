from eval_scheduler.eval_liveness import ProgressClock
from eval_scheduler.database_runner import completion_updates
from eval_scheduler.model import Job, Action, JobStatus


def clock():
    return ProgressClock(0, startup_seconds=600, idle_seconds=300, max_seconds=3600)


def test_startup_grace_then_fail_even_without_metrics():
    c=clock()
    assert c.check(599,{}) is None
    assert 'no inference progress' in c.check(600,{})


def test_real_progress_extends_idle_deadline_but_not_hard_limit():
    c=clock()
    assert c.check(100,{'tokens':100}) is None
    assert c.check(590,{'tokens':101}) is None
    assert c.check(600,{'tokens':101}) is None
    assert 'no inference progress' in c.check(890,{'tokens':101})
    assert 'wall-clock' in c.check(3600,{'tokens':9999})


def test_new_server_and_counter_reset_do_not_fake_progress():
    c=clock()
    c.check(100,{'old':100})
    assert 'no inference progress' in c.check(600,{'new':999999,'old':0})


def test_timeout_is_terminal_even_with_retries():
    j=Job('j',Action.EVAL_STANDARD,'test','test',max_retries=5)
    assert completion_updates(j,124)['status']==JobStatus.FAILED


def test_guard_cancels_owned_subprocess_and_records_exact_token(tmp_path):
    import json
    import sys
    import pytest
    from eval_scheduler.eval_liveness import evaluation_guard
    from eval_scheduler.ownership import process_owner, JobCancelled
    from eval_scheduler.runtime import run_command
    (tmp_path/'eval-liveness.json').write_text(json.dumps(dict(startup_seconds=.01,idle_seconds=.01,max_seconds=.02)))
    class Pool:
        def snapshot_state(self):return {'slots':{}}
    j=Job('j',Action.EVAL_STANDARD,'test','test')
    cancel=tmp_path/'watchdog-cancel'/'claim.json'
    with pytest.raises(JobCancelled):
        with process_owner(tmp_path/'owners',job_id='j',token='claim',cancel_path=str(cancel)):
            with evaluation_guard(tmp_path,j,'claim',Pool()):
                run_command([sys.executable,'-c','import time; time.sleep(120)'],log_path=tmp_path/'child.log')
    record=json.loads(cancel.read_text())
    assert record['job_id']=='j' and record['token']=='claim'
    assert record['owner']=='eval-liveness'
