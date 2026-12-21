import copy
import json
from pathlib import Path

import pytest

from eval_scheduler.watchdog import advance, DEFAULTS, configuration, bounded_probe


def sample(n=1, **kw):
    return dict(phase='training', phase_id='run', counters={'step': n}, **kw)


def test_recovery_requires_explicit_protocol_and_validated_environment(tmp_path):
    import sys
    cfg=dict(mode='recover',state_dir='/var/tmp/watchdog-test',plan_dir=str(tmp_path),
        database=str(tmp_path/'db'),repo_root=str(Path.cwd()),control_roots=[],
        runner_command=[sys.executable,'-m','eval_scheduler','run','--backend','sqlite','--persistent-vllm'],
        runner_environment=dict(PATH='/usr/bin',TMPDIR='/var/tmp/test/runner',
                                EVAL_SCHEDULER_TMP_ROOT='/var/tmp/test/clients'))
    path=tmp_path/'config.json'
    path.write_text(json.dumps(cfg))
    with pytest.raises(ValueError,match='recovery_protocol'):configuration(path)
    cfg['recovery_protocol']=1;path.write_text(json.dumps(cfg))
    assert configuration(path)['mode']=='recover'
    cfg['runner_environment']['TMPDIR']='/var/tmp/../tmp/shared'
    path.write_text(json.dumps(cfg))
    with pytest.raises(ValueError,match='scratch'):configuration(path)
    cfg['runner_environment']['TMPDIR']='/var/tmp/test/runner'
    cfg['runner_command'].remove('--persistent-vllm');path.write_text(json.dumps(cfg))
    with pytest.raises(ValueError,match='persistent'):configuration(path)


def test_busy_process_is_not_progress():
    state = advance({}, sample(), 0, DEFAULTS)
    state = advance(state, sample(), 300, DEFAULTS)
    assert state['actions_required'] == ['diagnose']
    state = advance(state, sample(), 600, DEFAULTS)
    assert state['actions_required'] == ['recover_training']


def test_deadline_survives_restart_and_progress():
    s = sample(pause=dict(identity='generation1', started_at=0))
    state = advance({}, s, 100, DEFAULTS)
    state = json.loads(json.dumps(state))
    s['counters']['step'] = 20
    state = advance(state, s, 3601, DEFAULTS)
    assert state['pause']['deadline'] == 3600
    assert 'defer_evaluation' in state['actions_required']
    s['pause']['started_at'] = 3599
    assert advance(state, s, 3602, DEFAULTS)['pause']['deadline'] == 3600


@pytest.mark.parametrize('field,value', [('waiting','user hold'), ('waiting','external GPU'), ('error','storage timeout')])
def test_hold_unknown_never_authorizes_recovery(field, value):
    state = advance({}, sample(), 0, DEFAULTS)
    state = advance(state, sample(**{field: value}), 1000, DEFAULTS)
    assert state['actions_required'] == (['diagnose'] if field=='error' else [])


def test_repeated_probe_errors_are_diagnosed_without_authorizing_mutation():
    failed=dict(phase='unknown',error='Bounded probe timed out',counters={})
    state=advance({},failed,0,DEFAULTS)
    for timestamp in (60,120,180,240):
        state=advance(state,failed,timestamp,DEFAULTS)
        assert not state['actions_required']
    state=advance(state,failed,300,DEFAULTS)
    assert state['actions_required']==['diagnose']
    state=advance(state,failed,660,DEFAULTS)
    assert not state['actions_required'] and state['incident']['attempts']==0


def test_ambiguous_pause_never_gets_fresh_clock():
    state = advance({}, sample(pause={'identity':'x'}), 4000, DEFAULTS)
    assert state['error']
    assert 'pause' not in state
    assert not state['actions_required']


def test_incident_requires_sustained_progress():
    state = advance({}, sample(), 0, DEFAULTS)
    state = advance(state, sample(), 600, DEFAULTS)
    for t in range(660, 1261, 60):
        state = advance(state, sample(t), t, DEFAULTS)
    assert state['incident'] is None
    assert state['last_incident']['status'] == 'closed'


def test_counter_reset_is_not_progress():
    state = advance({}, sample(100), 0, DEFAULTS)
    state = advance(state, sample(1), 600, DEFAULTS)
    assert state['last_useful_progress'] == 0


def test_budget_and_backoff():
    state = advance({}, sample(), 0, DEFAULTS)
    state = advance(state, sample(), 600, DEFAULTS)
    incident = state['phases']['run']['incident']
    incident.update(attempts=1, last_attempt=600)
    assert not advance(state, sample(), 660, DEFAULTS)['actions_required']
    assert advance(state, sample(), 720, DEFAULTS)['actions_required'] == ['recover_training']
    incident['attempts'] = 2
    state = advance(state, sample(), 720, DEFAULTS)
    assert not state['actions_required']
    assert state['incident']['status'] == 'exhausted'


def test_timeout_is_bounded(tmp_path):
    # A subprocess interpreter that deliberately blocks before importing anything.
    import sys
    from unittest.mock import patch
    script = tmp_path/'sleep'
    script.write_text('#!/bin/sh\nexec sleep 10\n')
    script.chmod(0o755)
    with patch.object(sys, 'executable', str(script)):
        result = bounded_probe(tmp_path/'unused', {**DEFAULTS, 'probe_timeout': .1})
    assert 'timed out' in result['error']


def test_owned_fence_preserves_user_lock(tmp_path):
    from eval_scheduler.store import SQLiteJobStore
    from eval_scheduler.watchdog_recovery import owned_fence
    store = SQLiteJobStore(tmp_path/'db')
    store.set_admin_lock(True)
    with pytest.raises(RuntimeError, match='Unexplained'):
        owned_fence(store, 'weekend')
    store.set_admin_lock(False)
    owned_fence(store, 'weekend')
    owned_fence(store, 'weekend')  # Crash continuation is idempotent.
    with pytest.raises(RuntimeError):
        owned_fence(store, 'somebody-else', False)
    assert store.get_admin_lock()
    owned_fence(store, 'weekend', False)
    assert not store.get_admin_lock()


def test_interrupted_claim_replay_is_atomic_and_preserves_retry_budget(tmp_path):
    from eval_scheduler.store import SQLiteJobStore
    from eval_scheduler.model import Job, Action, JobStatus
    from eval_scheduler.watchdog_recovery import owned_fence, reconcile_interrupted, runner_lifetime
    store = SQLiteJobStore(tmp_path/'db')
    store.import_jobs([Job('a', Action.REPORT, 'test', 'a')])
    claim = store.claim_jobs(['a'])['a']
    claims = [dict(job_id='a', token=claim.token)]
    owned_fence(store, 'test')
    with pytest.raises(RuntimeError):
        reconcile_interrupted(store, claims, verified_dead=[], owner='test')
    with runner_lifetime(store):
        with pytest.raises(BlockingIOError):
            reconcile_interrupted(store, claims, verified_dead=[claim.token], owner='test')
    assert store.attempt_token('a') == claim.token
    reconcile_interrupted(store, claims, verified_dead=[claim.token], owner='test')
    assert store.load_jobs()[0].status == JobStatus.PENDING
    assert store.load_jobs()[0].attempt == 0
    assert not store.finish('a', claim.token, {'status':JobStatus.DONE})


def test_reattach_surviving_trainer_never_requeues(tmp_path):
    import os
    from eval_scheduler.model import Job, Action, JobStatus
    from eval_scheduler.store import SQLiteJobStore
    from eval_scheduler.watchdog_recovery import reattachment_claims, runner_lifetime
    from training_suspend.protocol import process_identity, atomic_write, exclusive
    root = tmp_path/'control'; active = root/'attempt'/'active'; active.mkdir(parents=True)
    identity = process_identity(os.getpid())
    atomic_write(root/'launcher.json', {'identity':identity})
    atomic_write(root/'supervisor.json', {'owner':identity})
    atomic_write(root/'active.json', {'control_dir':str(active)})
    atomic_write(active/'managed.json', {'supervisor_root':str(root)})
    store = SQLiteJobStore(tmp_path/'db')
    store.import_jobs([Job('train', Action.TRAIN_UNTIL_STEP, 'test', 't', metadata={
        'cooperative_training':{'control_root':str(root)}})])
    claim = store.claim_jobs(['train'])['train']
    receipt = dict(job_id='train', token=claim.token, control_root=str(root), launcher=identity,
                   supervisor=identity, active=str(active))
    document = dict(database=str(store.path), claims={'train':receipt})
    atomic_write(tmp_path/'watchdog-reattach.json', document)
    with runner_lifetime(store):
        adopted = reattachment_claims(store, tmp_path, store.load_jobs())
        assert adopted[0].token == claim.token
        assert store.load_jobs()[0].status == JobStatus.RUNNING
        with exclusive(root/'boundary.lock'):
            with pytest.raises(BlockingIOError):
                reattachment_claims(store, tmp_path, store.load_jobs())
        receipt['token'] = 'stale'
        atomic_write(tmp_path/'watchdog-reattach.json', document)
        with pytest.raises(RuntimeError, match='token'):
            reattachment_claims(store, tmp_path, store.load_jobs())


def test_pid_reuse_rejected(tmp_path):
    from training_suspend.protocol import process_identity, validate_process
    identity = process_identity()
    identity['start_ticks'] = str(int(identity['start_ticks'])+1)
    with pytest.raises(RuntimeError):
        validate_process(identity)


def test_real_worker_stall_termination_preserves_unrelated_process():
    import subprocess
    from training_suspend.protocol import process_identity
    from eval_scheduler.watchdog_recovery import snapshot_tree, terminate_verified
    worker = subprocess.Popen(['sleep','60'])
    unrelated = subprocess.Popen(['sleep','60'])
    try:
        identities = snapshot_tree(process_identity(worker.pid), protected=[process_identity(unrelated.pid)])
        terminate_verified(identities, protected=[process_identity(unrelated.pid)], wait_seconds=.5)
        worker.wait(timeout=1)
        assert unrelated.poll() is None
    finally:
        for proc in (worker, unrelated):
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=2)


def test_deadline_deferral_releases_training_without_publishing_partial_average(tmp_path):
    from eval_scheduler.store import SQLiteJobStore
    from eval_scheduler.model import Job, Action, JobStatus
    from eval_scheduler.watchdog_recovery import owned_fence, defer_evaluations
    store = SQLiteJobStore(tmp_path/'db')
    jobs = [Job('eval', Action.EVAL_DFM, 'test', 'eval', metadata={'external_model':'test'}),
            Job('merge', Action.MERGE_DFM, 'test', 'merge', deps=('eval',)),
            Job('average', Action.AVERAGE, 'test', 'average', deps=('merge',)),
            Job('train', Action.TRAIN_UNTIL_STEP, 'test', 'train', deps=('eval',), deps_mode='terminal')]
    store.import_jobs(jobs)
    artifact = tmp_path/'partial-results'; artifact.write_text('preserve me')
    owned_fence(store, 'test')
    assert defer_evaluations(store, ['eval'], owner='test', manifest_path=tmp_path/'repair.json', pause_identity='pause1') == ['eval']
    owned_fence(store, 'test', False)
    assert [j.job_id for j in store.ready_jobs()] == ['train']
    assert store.load_jobs()[0].status == JobStatus.FAILED
    assert store.load_jobs()[-1].status == JobStatus.PENDING
    assert artifact.read_text() == 'preserve me'
    assert json.loads((tmp_path/'repair.json').read_text())['status'] == 'committed'


def test_scheduler_death_does_not_prove_worker_death(tmp_path):
    import os
    import signal
    import subprocess
    import sys
    import time
    from training_suspend.protocol import process_identity, validate_process
    from eval_scheduler.watchdog_recovery import snapshot_tree, terminate_verified
    marker = tmp_path/'worker-pid'
    code = ('import subprocess,time,pathlib; p=subprocess.Popen(["sleep","60"]); '
            f'pathlib.Path({str(marker)!r}).write_text(str(p.pid)); time.sleep(60)')
    scheduler = subprocess.Popen([sys.executable,'-c',code])
    identities = []
    try:
        deadline = time.monotonic()+5
        while not marker.exists() and time.monotonic()<deadline:
            time.sleep(.01)
        worker_identity = process_identity(int(marker.read_text()))
        identities = snapshot_tree(process_identity(scheduler.pid))
        scheduler.kill(); scheduler.wait(timeout=2)
        validate_process(worker_identity)  # Worker outlived the scheduler.
        terminate_verified(identities, wait_seconds=.5)
        with pytest.raises((OSError, RuntimeError)):
            validate_process(worker_identity)
    finally:
        if scheduler.poll() is None:
            scheduler.kill(); scheduler.wait(timeout=2)
        if identities:
            terminate_verified(identities, wait_seconds=.5)


def test_unkillable_worker_aborts_replay(monkeypatch):
    from types import SimpleNamespace
    from eval_scheduler import watchdog_recovery as recovery
    import psutil
    monkeypatch.setattr(recovery, 'validate_process', lambda identity: None)
    monkeypatch.setattr(psutil, 'Process', lambda pid: SimpleNamespace(send_signal=lambda sig: None))
    with pytest.raises(RuntimeError, match='survived'):
        recovery.terminate_verified([{'pid':99999999}], wait_seconds=.01)


def test_leaving_hold_starts_new_observation_window():
    state = advance({}, sample(), 0, DEFAULTS)
    state = advance(state, sample(waiting='user hold'), 600, DEFAULTS)
    state = advance(state, sample(), 1200, DEFAULTS)
    assert state['actions_required'] == []
    assert state['last_useful_progress'] == 0


def test_final_pause_probe_retains_checkpoint_clock_until_gpu_terminal(tmp_path):
    from eval_scheduler.watchdog import probe
    from eval_scheduler.store import SQLiteJobStore
    from eval_scheduler.model import Action,Job,JobStatus
    from training_suspend.protocol import atomic_write,process_identity
    root=tmp_path/'control';root.mkdir()
    store=SQLiteJobStore(tmp_path/'db')
    metadata=dict(external_model='test',ckpt_path=str(tmp_path/'ckpt'),ckpt_tag='step_10')
    store.import_jobs([Job('eval',Action.EVAL_DFM,'test','eval',metadata=metadata),
                       Job('cpu',Action.REPORT,'test','cpu',metadata=metadata)])
    pause=dict(identity='final10',started_at=100,final_boundary=True,control_root=str(root),
               checkpoint=str(tmp_path/'ckpt/checkpoint_state_step_10.json'),step=10,
               ckpt_path=metadata['ckpt_path'],ckpt_tag='step_10')
    atomic_write(root/'evaluation-pause.json',pause)
    atomic_write(tmp_path/'database.json',dict(database=str(store.path)))
    atomic_write(tmp_path/'runtime.json',dict(process_identity=process_identity()))
    cfg=dict(plan_dir=str(tmp_path),database=str(store.path),control_roots=[str(root)])
    observed=probe(cfg)
    assert observed['phase']=='evaluation' and observed['pause']==pause
    claim=store.claim_jobs(['eval'])['eval']
    store.finish('eval',claim.token,{'status':JobStatus.FAILED})
    assert 'pause' not in probe(cfg)


def test_legacy_probe_never_accepts_reused_runner_pid(tmp_path):
    from eval_scheduler.watchdog import probe
    from eval_scheduler.store import SQLiteJobStore
    from training_suspend.protocol import atomic_write,process_identity
    store=SQLiteJobStore(tmp_path/'db');identity=process_identity()
    atomic_write(tmp_path/'database.json',dict(database=str(store.path)))
    atomic_write(tmp_path/'runtime.json',dict(pid=identity['pid']))
    cfg=dict(plan_dir=str(tmp_path),database=str(store.path),control_roots=[],
             initial_runner_identity={**identity,'start_ticks':'0'})
    assert not probe(cfg)['scheduler_alive']


def test_runnable_idle_scheduler_is_not_hidden_as_intentional_wait(tmp_path):
    import time
    from eval_scheduler.watchdog import probe
    from eval_scheduler.store import SQLiteJobStore
    from eval_scheduler.model import Job,Action
    from training_suspend.protocol import atomic_write,process_identity
    store=SQLiteJobStore(tmp_path/'db')
    store.import_jobs([Job('work',Action.REPORT,'test','work')])
    atomic_write(tmp_path/'database.json',dict(database=str(store.path)))
    runtime=dict(process_identity=process_identity(),startup_progress={'validated_jobs':1})
    atomic_write(tmp_path/'runtime.json',runtime)
    cfg=dict(DEFAULTS,plan_dir=str(tmp_path),database=str(store.path),control_roots=[])
    observed=probe(cfg)
    assert observed['phase']=='scheduler' and not observed['waiting']
    state=advance({},observed,0,DEFAULTS)
    assert 'recover_scheduler' in advance(state,observed,600,DEFAULTS)['actions_required']
    atomic_write(tmp_path/'runtime.json',{**runtime,'admission_wait':dict(
        reason='insufficient_gpu_headroom',checked_at=time.time(),free_mib=10,required_mib=100)})
    assert probe(cfg)['waiting'].startswith('external GPU occupancy')
    # Observation must also work against the old live-runner schema, read-only.
    with store._transaction(write=True) as db:db.execute('DROP TABLE publication_retry')
    assert probe(cfg)['waiting'].startswith('external GPU occupancy')


def test_publication_retry_is_legitimate_idle_wait(tmp_path):
    from eval_scheduler.watchdog import probe
    from eval_scheduler.store import SQLiteJobStore
    from eval_scheduler.model import Job,Action,JobStatus
    from training_suspend.protocol import atomic_write,process_identity
    store=SQLiteJobStore(tmp_path/'db')
    store.import_jobs([Job('publish',Action.AVERAGE,'test','publish',metadata={'wandb_run_id':'run'})])
    claim=store.claim_jobs(['publish'])['publish']
    store.finish('publish',claim.token,dict(status=JobStatus.PENDING,attempt=1))
    atomic_write(tmp_path/'database.json',dict(database=str(store.path)))
    atomic_write(tmp_path/'runtime.json',dict(process_identity=process_identity()))
    observed=probe(dict(DEFAULTS,plan_dir=str(tmp_path),database=str(store.path),control_roots=[]))
    assert observed['waiting']=='publication retry backoff'


def test_confirmed_trainer_exit_recovers_without_stall_delay():
    state = advance({}, sample(trainer_exited=True), 0, DEFAULTS)
    assert state['actions_required'] == ['diagnose', 'recover_training']


def test_confirmed_exit_still_respects_explicit_pause():
    state = advance({}, sample(trainer_exited=True, waiting='user pause'), 0, DEFAULTS)
    assert state['actions_required'] == []


def test_recovered_training_can_close_incident_after_configured_progress_window():
    state = advance({}, sample(trainer_exited=True), 0, DEFAULTS)
    for timestamp, step in [(60,2),(120,3),(180,4)]:
        state=advance(state,sample(step,recovery_healthy_seconds=120),timestamp,DEFAULTS)
    assert state['incident'] is None
    assert state['last_incident']['status']=='closed'


def test_retired_disk_handoff_requires_exact_owned_stop(tmp_path):
    from eval_scheduler.watchdog import retired_disk_handoff
    from training_suspend.protocol import atomic_write
    ready=dict(job_id='launch',generation=8,step=750000,ranks=[])
    assert not retired_disk_handoff(tmp_path,ready)
    atomic_write(tmp_path/'disk_handoff.owner.json',ready)
    (tmp_path/'hold').write_text('Scheduled model switch; resume from disk\n')
    (tmp_path/'stop.request').write_text('Scheduled model switch\n')
    assert retired_disk_handoff(tmp_path,ready)
    assert not retired_disk_handoff(tmp_path,{**ready,'generation':9})
    (tmp_path/'hold').write_text('User pause\n')
    assert not retired_disk_handoff(tmp_path,ready)
