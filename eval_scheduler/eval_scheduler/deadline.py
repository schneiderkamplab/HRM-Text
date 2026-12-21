"""Token-preserving evaluation deferral while a coordinator remains alive."""
from pathlib import Path
import json
import time

from training_suspend.protocol import atomic_write, read_json
from .model import Action

EVALUATION = frozenset({Action.EXPORT_HF, Action.EVAL_STANDARD, Action.EVAL_DFM,
    Action.EVAL_DFM_IFEVAL, Action.EVAL_EUROEVAL, Action.EVAL_EUROEVAL_BATCHED_IFEVAL})


def table(db):
    db.execute('CREATE TABLE IF NOT EXISTS watchdog_deferred(job_id TEXT PRIMARY KEY, pause_identity TEXT, owner TEXT, manifest_path TEXT, deferred_at REAL)')


def is_deferred(store, job_id):
    with store._transaction() as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='watchdog_deferred'").fetchone():
            return False
        return db.execute('SELECT 1 FROM watchdog_deferred WHERE job_id=?', (job_id,)).fetchone() is not None


def prepare_deferral(store, job_ids, *, owner, pause_identity, manifest_path, plan_dir):
    """Commit intent before cancellation; do not change any running claim token.

    finish() remains the coordinator's responsibility. Its final success is
    retained; its interrupted/retry result becomes a deferred failure without
    consuming an ordinary task retry. Pending jobs are failed immediately.
    """
    manifest_path, plan_dir = Path(manifest_path), Path(plan_dir)
    with store._transaction(write=True) as db:
        fence = db.execute('SELECT owner FROM watchdog_fence WHERE singleton=1').fetchone()
        if not fence or fence[0] != owner or not db.execute('SELECT locked FROM administration WHERE singleton=1').fetchone()[0]:
            raise RuntimeError('Deferral requires an owned dispatch fence')
        table(db)
        rows = []
        for job_id in sorted(set(job_ids)):
            row = db.execute('SELECT * FROM jobs WHERE job_id=?', (job_id,)).fetchone()
            if row is None or Action(json.loads(row['definition'])['action']) not in EVALUATION:
                raise RuntimeError('Only evaluation GPU jobs may be deferred')
            if row['status'] not in ('pending','running'):
                continue # A prior checkpoint cleanup owns its terminal receipt.
            old = db.execute('SELECT owner,pause_identity FROM watchdog_deferred WHERE job_id=?', (job_id,)).fetchone()
            if old and (old[0] != owner or old[1] != pause_identity):
                raise RuntimeError('Job belongs to another deferral operation')
            if row['status'] in ('pending','running'):
                rows.append(dict(row))
        document = dict(schema_version=1, owner=owner, pause_identity=pause_identity,
            database=str(store.path), created_at=time.time(), state='prepared',
            reason='evaluation pause deadline', jobs=rows)
        if manifest_path.exists():
            previous = read_json(manifest_path)
            if (previous['owner'],previous['pause_identity'],previous['database']) != (owner,pause_identity,str(store.path)):
                raise RuntimeError('Repair manifest identity mismatch')
            known = {r['job_id']:r for r in previous['jobs']}
            for row in rows:
                known.setdefault(row['job_id'],row)
            document.update(created_at=previous['created_at'], jobs=list(known.values()))
        atomic_write(manifest_path, document)
        for row in rows:
            db.execute('INSERT OR IGNORE INTO watchdog_deferred VALUES (?,?,?,?,?)',
                (row['job_id'],pause_identity,owner,str(manifest_path),time.time()))
            if row['status']=='pending':
                db.execute("UPDATE jobs SET status='failed' WHERE job_id=? AND status='pending'", (row['job_id'],))
    # A crash before these files is safe: rerun the committed operation to publish
    # missing exact-token cancellations; original claims are still authoritative.
    running = []
    with store._transaction() as db:
        for item in document['jobs']:
            row = db.execute('SELECT job_id,status,token FROM jobs WHERE job_id=?', (item['job_id'],)).fetchone()
            if row['status']=='running':
                if row['token'] != item['token']:
                    raise RuntimeError('Claim changed after deferral intent')
                request = dict(owner=owner,job_id=row['job_id'],token=row['token'],reason='evaluation deadline')
                atomic_write(plan_dir/'watchdog-cancel'/(row['token']+'.json'), request)
                running.append(request)
    atomic_write(manifest_path, {**document,'state':'committed'})
    return running


def select_block(store, pause):
    """Select only GPU work bound to this exact checkpoint, never later blocks."""
    from .store import _job
    checkpoint=Path(pause['checkpoint'])
    state=read_json(checkpoint)
    if state['step']!=pause['step'] or state.get('tag')!=pause['ckpt_tag']:
        raise RuntimeError('Pause checkpoint identity mismatch')
    if str(checkpoint.parent)!=pause['ckpt_path']:
        raise RuntimeError('Pause checkpoint directory mismatch')
    from scripts.stop_training_at_complete_checkpoint import complete
    if not complete(checkpoint.parent,pause['ckpt_tag']):
        raise RuntimeError('Incomplete checkpoint payload; cannot release training')
    with store._transaction() as db:
        rows=db.execute("SELECT * FROM jobs WHERE json_extract(json_extract(definition,'$.metadata_json'),'$.ckpt_path')=? "
                        "AND json_extract(json_extract(definition,'$.metadata_json'),'$.ckpt_tag')=?",
                        (pause['ckpt_path'],pause['ckpt_tag'])).fetchall()
    jobs=[_job(row) for row in rows]
    if not jobs:raise RuntimeError('Pause has no matching evaluation block')
    # A real checkpoint wait remains a safety prerequisite, not a timeout victim.
    waits=[j for j in jobs if j.action==Action.WAIT_CHECKPOINT]
    if any(j.status.value!='done' for j in waits):
        from .runtime import checkpoint_ready
        if any(not checkpoint_ready(j)[0] for j in waits):
            raise RuntimeError('Checkpoint prerequisite is incomplete; cannot release training')
    if pause.get('checkpoint_limits'):
        from .checkpoint_windows import window_jobs
        with store._transaction() as db:
            selected=[job for job,_ in window_jobs(db,pause)]
        scope=pause.get('checkpoint_scope')
        if scope:
            from .checkpoint_windows import key
            if scope['identity']!=key(scope['ckpt_path'],scope['ckpt_tag']):
                raise RuntimeError('Checkpoint deadline scope identity mismatch')
            selected=[j for j in selected if (j.metadata['ckpt_path'],j.metadata['ckpt_tag']) ==
                      (scope['ckpt_path'],scope['ckpt_tag'])]
            if not selected:raise RuntimeError('Checkpoint scope is not assigned to this evaluation window')
        return [j.job_id for j in selected]
    return [j.job_id for j in jobs if j.action in EVALUATION]


def enforce_deadline(config_path, pause, operation_id, *, now=None, wait_seconds=30):
    """One bounded cancellation cycle. The coordinator owns server drain/restore.

    CPU publishers remain running and keep their claim tokens. A nonresponsive
    coordinator requires the separate, journaled crash-recovery path; this
    operation never silently recovers live claims or launches a second runner.
    """
    from .store import SQLiteJobStore
    from .watchdog_recovery import owned_fence
    from .recovery_engine import scheduler_identity
    from .recovery_processes import alive, discover, drain, protected_trainers
    from training_suspend.protocol import exclusive
    cfg=read_json(config_path);plan=Path(cfg['plan_dir']);root=Path(cfg['state_dir'])
    if not operation_id.isalnum():raise ValueError('Invalid deadline operation ID')
    if (plan/'stop.request').exists():raise RuntimeError('User stop prohibits deadline recovery')
    operation=root/'deadlines'/operation_id;operation.mkdir(parents=True,exist_ok=True)
    journal=operation/'operation.json'
    if journal.exists():
        original=read_json(journal)
        if original['pause']['identity']!=pause['identity']:
            raise RuntimeError('Deadline operation identity mismatch')
        pause=original['pause']
    timestamp=time.time() if now is None else now
    allowance=pause.get('window_deadline',float(pause['started_at'])+cfg.get('pause_seconds',3600))-float(pause['started_at'])
    reserve=min(cfg.get('cleanup_seconds',900),allowance/4)
    scope=pause.get('checkpoint_scope')
    cleanup=scope['cleanup_at'] if scope else float(pause['started_at'])+allowance-reserve
    if timestamp<cleanup:
        raise RuntimeError('Evaluation deadline has not elapsed')
    control=Path(pause['control_root'])
    active_path=control/'active.json'
    if active_path.exists():
        active=Path(read_json(active_path)['control_dir'])
        hold=control/'hold'
        if (active/'hold').exists() or (control/'stop.request').exists() or (hold.exists() and hold.read_text()!='scheduler owns evaluation interval\n'):
            raise RuntimeError('Explicit training hold prohibits deadline recovery')
    with exclusive(operation/'deadline.lock'):
        store=SQLiteJobStore(cfg['database']);owner='watchdog-deadline:'+operation_id
        journal=operation/'operation.json'
        if journal.exists():
            document=read_json(journal)
            if document['pause']['identity']!=pause['identity'] or document['database']!=str(store.path):
                raise RuntimeError('Deadline operation identity mismatch')
            if document['phase']=='released':return document
            # The first receipt is authoritative, even if a later caller supplies
            # a refreshed start timestamp after a watchdog restart.
            pause=document['pause']
        else:
            runtime=read_json(plan/'runtime.json');runner=scheduler_identity(cfg,runtime)
            if not runtime.get('watchdog_protocol')==1:
                raise RuntimeError('Coordinator does not implement token-preserving cancellation')
            targets=select_block(store,pause)
            document=dict(id=operation_id,pause=pause,database=str(store.path),owner=owner,
                phase='intent',created_at=timestamp,targets=targets,runner=runner,
                runner_ancestors=runtime.get('ancestor_identities'))
            atomic_write(journal,document)
        if document['phase']=='intent':
            owned_fence(store,owner)
            if not pause.get('final_boundary') and active_path.exists():
                from training_suspend.restore_budget import record
                import hashlib
                budget_owner=('watchdog-window:'+hashlib.sha256(pause['identity'].encode()).hexdigest()[:24]
                              if pause.get('checkpoint_limits') else owner)
                record(active,pause,float(pause['started_at'])+allowance,budget_owner)
            document['phase']='fenced';atomic_write(journal,document)
        if document['phase']=='fenced':
            deferred_identity=pause['identity']+(':'+scope['identity'] if scope else '')
            requests=prepare_deferral(store,document['targets'],owner=owner,pause_identity=deferred_identity,
                manifest_path=operation/'repair.json',plan_dir=plan)
            document.update(phase='cancelling',requests=requests);atomic_write(journal,document)
        if document['phase']=='cancelling':
            tokens={r['token'] for r in document['requests']}
            end=time.monotonic()+wait_seconds
            while True:
                with store._transaction() as db:
                    states={key:db.execute('SELECT status,token FROM jobs WHERE job_id=?',(key,)).fetchone()
                            for key in document['targets']}
                remaining=[key for key,row in states.items() if row['status']=='running']
                if not remaining:break
                if not alive(document['runner']):
                    document['needs_scheduler_recovery']=True;document['phase']='recovering_scheduler';atomic_write(journal,document)
                    break
                if time.monotonic()>=end:
                    document['needs_scheduler_recovery']=True;document['phase']='recovering_scheduler';atomic_write(journal,document)
                    break
                time.sleep(.1)
            if document['phase']=='cancelling':
                protected=protected_trainers(cfg['control_roots'])
                if tokens and discover(plan,document['runner'],protected=protected,tokens=tokens,runner_ancestors=document.get('runner_ancestors')):
                    # Clean up a client's surviving descendants before releasing GPUs.
                    drain(plan,document['runner'],protected=protected,tokens=tokens,timeout=5,runner_ancestors=document.get('runner_ancestors'))
                if (plan/'stop.request').exists():raise RuntimeError('User stop appeared during cancellation')
                owned_fence(store,owner,False)
                document.update(phase='released',released_at=time.time())
                atomic_write(journal,document)
        if document['phase']=='recovering_scheduler':
            from .recovery_engine import recover_scheduler
            child=recover_scheduler(config_path,operation_id+'scheduler',inherited_fence=owner)
            document['scheduler_operation']=child['id']
            if child['phase'] in ('started','complete'):
                document.update(phase='released',released_at=time.time())
            atomic_write(journal,document)
        return document
