"""Fail-closed recovery primitives; callers must hold the runner lifetime lock.

These primitives do not discover, kill or restart production workers. A durable
operation records the exact claim set and process identities before any mutation.
"""
from contextlib import contextmanager
import fcntl
import json
from pathlib import Path
import time
import uuid

from .model import Action, JobStatus
from .store import Claim
from training_suspend.protocol import read_json, validate_process, exclusive


@contextmanager
def runner_lifetime(store, timeout=0):
    with Path(str(store.path)+'.runner.lock').open('a') as handle:
        deadline=time.monotonic()+timeout
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic()>=deadline:raise
                time.sleep(.05)
        yield


def owned_fence(store, owner, acquire=True):
    """Atomically pair the existing dispatch bit with a durable owner record.

    An unexplained lock cannot be adopted based on age. Legacy administrators
    must not clear/reacquire a watchdog fence; ownership conflicts fail closed.
    """
    if not owner:
        raise ValueError('Fence owner required')
    with store._transaction(write=True) as db:
        db.execute('CREATE TABLE IF NOT EXISTS watchdog_fence(singleton INTEGER PRIMARY KEY CHECK(singleton=1), owner TEXT NOT NULL, created_at REAL NOT NULL)')
        existing = db.execute('SELECT owner FROM watchdog_fence WHERE singleton=1').fetchone()
        locked = bool(db.execute('SELECT locked FROM administration WHERE singleton=1').fetchone()[0])
        if acquire:
            if existing and existing[0] != owner or locked and not existing:
                raise RuntimeError('Unexplained or differently owned administrative fence')
            if existing and not locked:
                raise RuntimeError('Fence ownership changed outside watchdog')
            db.execute('INSERT OR IGNORE INTO watchdog_fence VALUES (1,?,?)', (owner,time.time()))
            db.execute('UPDATE administration SET locked=1 WHERE singleton=1')
        else:
            if not existing or existing[0] != owner or not locked:
                raise RuntimeError('Refusing to release an unowned fence')
            db.execute('UPDATE administration SET locked=0 WHERE singleton=1')
            db.execute('DELETE FROM watchdog_fence WHERE singleton=1')


def validate_reattachment(job, receipt):
    """Validate the trainer without ever converting its claim to a fresh launch."""
    if job.action != Action.TRAIN_UNTIL_STEP:
        raise ValueError('Only managed training can be reattached')
    settings = job.metadata.get('cooperative_training', {})
    root = Path(settings['control_root']).resolve()
    if root != Path(receipt['control_root']).resolve():
        raise RuntimeError('Trainer control-root identity mismatch')
    if receipt['job_id'] != job.job_id:
        raise RuntimeError('Training row identity mismatch')
    launcher = read_json(root/'launcher.json')['identity']
    if launcher != receipt['launcher']:
        raise RuntimeError('Launcher changed since recovery snapshot')
    validate_process(launcher)
    supervisor = read_json(root/'supervisor.json')['owner']
    if supervisor != receipt['supervisor']:
        raise RuntimeError('Supervisor changed since recovery snapshot')
    validate_process(supervisor)
    active = Path(read_json(root/'active.json')['control_dir']).resolve()
    if not active.is_relative_to(root) or str(active) != receipt['active']:
        raise RuntimeError('Active training identity mismatch')
    if Path(read_json(active/'managed.json')['supervisor_root']).resolve() != root:
        raise RuntimeError('Trainer managed-root mismatch')
    # The old scheduler must no longer own the boundary before transfer.
    with exclusive(root/'boundary.lock'):
        pass
    return root


def reattachment_claims(store, plan_dir, jobs):
    running = [j for j in jobs if j.status == JobStatus.RUNNING]
    if not running:
        return []
    path = Path(plan_dir)/'watchdog-reattach.json'
    if not path.exists():
        raise RuntimeError('Unreconciled running claims: explicit owner recovery required')
    document = read_json(path)
    if Path(document['database']).resolve() != store.path:
        raise RuntimeError('Reattachment database mismatch')
    receipts = document['claims']
    if len(running) != 1 or set(receipts) != {j.job_id for j in running}:
        raise RuntimeError('Reattachment cannot replay other surviving workers')
    claims = []
    for job in running:
        receipt = receipts[job.job_id]
        token = store.attempt_token(job.job_id)
        if receipt['token'] != token:
            raise RuntimeError('Stale reattachment claim token')
        validate_reattachment(job, receipt)
        metadata = {**job.metadata, 'watchdog_reattach': receipt}
        claims.append(Claim(job.with_updates(metadata=metadata), token))
    return claims


def reconcile_interrupted(store, claims, *, verified_dead, owner):
    """Token-fenced, all-or-nothing replay; ordinary task retries stay untouched.

    verified_dead is an exact claim-token set from a completed worker drain,
    never an inference from scheduler death. Training is explicitly excluded.
    """
    if set(verified_dead) != {c['token'] for c in claims}:
        raise RuntimeError('Every interrupted claim requires verified worker drain')
    with runner_lifetime(store), store._transaction(write=True) as db:
        fence = db.execute('SELECT owner FROM watchdog_fence WHERE singleton=1').fetchone()
        if not fence or fence[0] != owner:
            raise RuntimeError('Recovery fence is not owned')
        checked = []
        for claim in claims:
            row = db.execute('SELECT * FROM jobs WHERE job_id=?', (claim['job_id'],)).fetchone()
            if row is None or row['status'] != 'running' or row['token'] != claim['token']:
                raise RuntimeError('Claim changed during recovery')
            if json.loads(row['definition'])['action'] == 'train_until_step':
                raise RuntimeError('Live training must use explicit reattachment')
            checked.append(row)
        db.execute('CREATE TABLE IF NOT EXISTS watchdog_replays(token TEXT PRIMARY KEY, job_id TEXT, owner TEXT, recovered_at REAL)')
        for row in checked:
            db.execute('INSERT INTO watchdog_replays VALUES (?,?,?,?)', (row['token'],row['job_id'],owner,time.time()))
            db.execute("UPDATE jobs SET status='pending',token=NULL WHERE job_id=? AND token=?", (row['job_id'],row['token']))


def snapshot_tree(identity, protected=()):
    """Capture exact descendants before signaling; no command-name ownership."""
    import psutil
    from training_suspend.protocol import process_identity
    validate_process(identity)
    protected_pids = set()
    for entry in protected:
        validate_process(entry)
        protected_pids.add(entry['pid'])
        protected_pids.update(p.pid for p in psutil.Process(entry['pid']).children(recursive=True))
    processes = [psutil.Process(identity['pid']), *psutil.Process(identity['pid']).children(recursive=True)]
    identities = []
    for process in processes:
        if process.pid in protected_pids:
            continue
        try:
            identities.append(process_identity(process.pid))
        except (OSError, RuntimeError):
            pass
    return identities


def terminate_verified(identities, protected=(), *, wait_seconds=10):
    """Bounded TERM/KILL with PID reuse checks. Returns only after all are gone.

    The caller must persist identities first and fence dispatch. A missing
    identity is not permission to signal a process group or unrelated workload.
    """
    import os
    import signal
    import psutil
    forbidden = {p['pid'] for p in protected} | {os.getpid()}
    if any(p['pid'] in forbidden for p in identities):
        raise RuntimeError('Protected process in termination set')
    def live():
        result = []
        for entry in identities:
            try:
                validate_process(entry)
                result.append(entry)
            except (OSError, RuntimeError):
                pass
        return result
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for entry in live():
            try:
                proc = psutil.Process(entry['pid'])
                validate_process(entry)
                proc.send_signal(sig)
            except (OSError, RuntimeError, psutil.NoSuchProcess):
                pass
        deadline = time.monotonic()+wait_seconds
        while live() and time.monotonic() < deadline:
            time.sleep(.05)
        if not live():
            return
    raise RuntimeError('Owned workers survived; no claims may be replayed')


def defer_evaluations(store, job_ids, *, owner, manifest_path, pause_identity):
    """Fail a reconciled block's unfinished GPU work, retaining all artifacts.

    No running claims may remain in the target set. Dependencies keep incomplete
    aggregates blocked; terminal training gates can advance. No success is forged.
    The durable intent precedes the transaction and permits crash reconciliation.
    """
    from training_suspend.protocol import atomic_write
    allowed = {Action.EXPORT_HF, Action.EVAL_STANDARD, Action.EVAL_DFM,
               Action.EVAL_DFM_IFEVAL, Action.EVAL_EUROEVAL, Action.EVAL_EUROEVAL_BATCHED_IFEVAL}
    job_ids = set(job_ids)
    with runner_lifetime(store), store._transaction(write=True) as db:
        fence = db.execute('SELECT owner FROM watchdog_fence WHERE singleton=1').fetchone()
        if not fence or fence[0] != owner:
            raise RuntimeError('Deferral fence not owned')
        db.execute('CREATE TABLE IF NOT EXISTS watchdog_deferred(job_id TEXT PRIMARY KEY, pause_identity TEXT, owner TEXT, manifest_path TEXT, deferred_at REAL)')
        manifest_path = Path(manifest_path)
        if manifest_path.exists():
            old = read_json(manifest_path)
            if old['owner'] != owner or old['pause_identity'] != pause_identity or old['database'] != str(store.path):
                raise RuntimeError('Existing repair manifest belongs to another operation')
            original_ids = {j['job_id'] for j in old['jobs']}
            if not original_ids.issubset(job_ids):
                raise RuntimeError('Repair operation target changed')
            committed = {row[0] for row in db.execute(
                'SELECT job_id FROM watchdog_deferred WHERE owner=? AND pause_identity=? AND manifest_path=?',
                (owner, pause_identity, str(manifest_path)))}
            if committed == original_ids and committed:
                atomic_write(manifest_path, {**old, 'status':'committed'})
                return sorted(committed)
            if committed:
                raise RuntimeError('Partial deferral journal; manual reconciliation required')
        rows = []
        for key in sorted(job_ids):
            row = db.execute('SELECT * FROM jobs WHERE job_id=?', (key,)).fetchone()
            if row is None or Action(json.loads(row['definition'])['action']) not in allowed:
                raise RuntimeError('Deferral includes non-evaluation or unknown job')
            if row['status'] == 'running':
                raise RuntimeError('Deferral requires verified worker drain and claim reconciliation')
            if row['status'] == 'pending':
                rows.append(row)
        document = dict(schema_version=1, owner=owner, pause_identity=pause_identity,
            created_at=time.time(), status='prepared', reason='evaluation pause deadline',
            database=str(store.path), jobs=[dict(job_id=r['job_id'], definition=json.loads(r['definition']),
                prior_status=r['status'], attempt=r['attempt'], log_dir=r['log_dir']) for r in rows])
        atomic_write(manifest_path, document)
        db.execute('CREATE TABLE IF NOT EXISTS watchdog_deferred(job_id TEXT PRIMARY KEY, pause_identity TEXT, owner TEXT, manifest_path TEXT, deferred_at REAL)')
        for row in rows:
            db.execute('INSERT INTO watchdog_deferred VALUES (?,?,?,?,?)',
                       (row['job_id'],pause_identity,owner,str(manifest_path),time.time()))
            db.execute("UPDATE jobs SET status='failed' WHERE job_id=? AND status='pending'", (row['job_id'],))
    atomic_write(manifest_path, {**document, 'status':'committed'})
    return [r['job_id'] for r in rows]
