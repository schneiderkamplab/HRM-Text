"""Journaled scheduler crash recovery. Training is protected and reattached.

Automatic admission is owned by watchdog.py. This module also supports an
explicit live reconciliation during deployment. It never launches a trainer.
"""
from __future__ import annotations

import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from training_suspend.protocol import atomic_write, read_json, exclusive, process_identity
from .model import Action, JobStatus
from .store import SQLiteJobStore, _job
from .watchdog_recovery import owned_fence, runner_lifetime, validate_reattachment
from .recovery_processes import alive, discover, drain, protected_trainers, signal_exact, ancestor_identities


def running(store):
    with store._transaction() as db:
        return [dict(job_id=r['job_id'], token=r['token'], definition=r['definition'])
                for r in db.execute("SELECT * FROM jobs WHERE status='running' ORDER BY position")]


def job_for(store, job_id):
    with store._transaction() as db:
        return _job(db.execute('SELECT * FROM jobs WHERE job_id=?',(job_id,)).fetchone())


def trainer_receipt(store, claim):
    job=job_for(store,claim['job_id'])
    root=Path(job.metadata['cooperative_training']['control_root']).resolve()
    return dict(job_id=job.job_id,token=claim['token'],control_root=str(root),
        launcher=read_json(root/'launcher.json')['identity'],
        supervisor=read_json(root/'supervisor.json')['owner'],
        active=read_json(root/'active.json')['control_dir'])


def scheduler_identity(cfg, runtime):
    if runtime.get('process_identity'):
        return runtime['process_identity']
    legacy=cfg['initial_runner_identity']
    if legacy['pid']!=runtime['pid'] or not alive(legacy):
        raise RuntimeError('Dead legacy scheduler lacks verified process-generation ownership')
    return legacy


def preserve_user_stop(plan, document):
    path=Path(plan)/'stop.request'
    if not path.exists():return
    # SIGTERM's known stop is owned only when intent was recorded before signaling.
    if document.get('signal_stop_intent') and path.read_text()=='{"source":"database_runner"}\n':
        return
    raise RuntimeError('Explicit or unexplained scheduler stop; recovery paused')


def _recover_scheduler(config_path, operation_id, inherited_fence=None):
    """Resume this exact durable operation after a helper/watchdog crash."""
    if not operation_id.isalnum():raise ValueError('Invalid operation ID')
    cfg=read_json(config_path); plan=Path(cfg['plan_dir']); root=Path(cfg['state_dir'])
    operation=root/'operations'/operation_id;operation.mkdir(parents=True,exist_ok=True)
    store=SQLiteJobStore(cfg['database']);owner=inherited_fence or 'watchdog:'+operation_id
    with exclusive(operation/'operation.lock'):
        path=operation/'operation.json'
        if path.exists():
            document=read_json(path)
            if inherited_fence is not None and document['owner']!=inherited_fence:
                raise RuntimeError('Recovery fence delegation mismatch')
            owner=document['owner']
            if document['database']!=str(store.path) or document['plan_dir']!=str(plan):
                raise RuntimeError('Recovery operation identity mismatch')
        else:
            if (plan/'stop.request').exists():raise RuntimeError('Explicit scheduler stop')
            runtime=read_json(plan/'runtime.json')
            if Path(runtime['database']).resolve()!=store.path:
                raise RuntimeError('Runtime snapshot belongs to a different database')
            identity=scheduler_identity(cfg,runtime)
            document=dict(id=operation_id,database=str(store.path),plan_dir=str(plan),
                owner=owner,phase='intent',created_at=time.time(),runner=identity,
                runner_ancestors=runtime.get('ancestor_identities',ancestor_identities(identity) if alive(identity) else None),
                modern_ownership=runtime.get('watchdog_protocol')==1,
                cooperative_handoff=bool(runtime.get('cooperative_handoff')))
            atomic_write(path,document)
        if document['phase']=='complete':return document
        preserve_user_stop(plan,document)
        runner=document['runner']
        if runner['pid']==os.getpid():
            raise RuntimeError('Cannot recover the current helper process as a scheduler')
        if document['phase']=='intent':
            owned_fence(store,owner)
            store.backup(operation/'before.sqlite')
            document.update(phase='fenced');atomic_write(path,document)
        if document['phase']=='fenced':
            protected=protected_trainers(cfg['control_roots'])
            document.update(protected=protected)
            atomic_write(path,document)
            if not document['modern_ownership']:
                if not alive(runner):
                    raise RuntimeError('Legacy scheduler died before a complete ownership snapshot')
                signal_exact(runner,signal.SIGSTOP)
                time.sleep(.05)
            preserve_user_stop(plan,document)
            claims=running(store)
            receipts={c['job_id']:trainer_receipt(store,c) for c in claims
                      if job_for(store,c['job_id']).action==Action.TRAIN_UNTIL_STEP}
            if len(receipts)>1:raise RuntimeError('Multiple managed training claims')
            identities=discover(plan,runner,protected=protected,runner_ancestors=document.get('runner_ancestors'))
            document.update(phase='captured',claims=claims,protected=protected,
                            processes=identities,trainers=receipts)
            atomic_write(path,document)
        if document['phase']=='captured':
            preserve_user_stop(plan,document)
            # Coordinator death alone is never worker-drain evidence.
            if alive(runner) and document.get('cooperative_handoff'):
                request=dict(owner=owner,operation=operation_id,runner=runner)
                atomic_write(plan/'recovery-exit.json',request)
                signal_exact(runner,signal.SIGUSR1)
                deadline=time.monotonic()+2
                while alive(runner) and time.monotonic()<deadline:time.sleep(.05)
            if alive(runner):signal_exact(runner,signal.SIGKILL)
            deadline=time.monotonic()+10
            while alive(runner) and time.monotonic()<deadline:time.sleep(.1)
            if alive(runner):raise RuntimeError('Coordinator did not exit; no claim transfer allowed')
            proof=drain(plan,runner,protected=document['protected'],recorded=document['processes'],runner_ancestors=document.get('runner_ancestors'))
            document.update(phase='drained',drained_processes=proof);atomic_write(path,document)
        if document['phase']=='drained':
            if cfg.get('upgrade_training_supervisors'):
                from training_suspend.migration import migrate
                import hashlib
                for job_id,receipt in list(document['trainers'].items()):
                    control=Path(receipt['control_root'])
                    upgrade=operation/('controller-'+hashlib.sha256(str(control).encode()).hexdigest()[:16])
                    supervisor=read_json(control/'supervisor.json')
                    required=cfg.get('required_training_capability','training-recovery-v1')
                    if upgrade.exists() or required not in supervisor.get('capabilities',[]):
                        preserve_user_stop(plan,document)
                        migrate(control,upgrade,store,owner)
                        document['trainers'][job_id]=trainer_receipt(store,dict(job_id=job_id,token=receipt['token']))
                        document['protected']=protected_trainers(cfg['control_roots'])
                        atomic_write(path,document)
            if any(alive(p) for p in document['drained_processes']):
                raise RuntimeError('Old worker reappeared before claim transfer')
            if discover(plan,runner,protected=document['protected'],runner_ancestors=document.get('runner_ancestors')):
                raise RuntimeError('Owned descendants remain before claim transfer')
            with runner_lifetime(store,timeout=10):
                current=running(store)
                expected={c['job_id']:c['token'] for c in document['claims']}
                if any(expected.get(c['job_id'])!=c['token'] for c in current):
                    raise RuntimeError('Claims changed outside the recovery fence')
                for receipt in document['trainers'].values():
                    validate_reattachment(job_for(store,receipt['job_id']),receipt)
                with store._transaction(write=True) as db:
                    db.execute('CREATE TABLE IF NOT EXISTS watchdog_replays(token TEXT PRIMARY KEY, job_id TEXT, owner TEXT, recovered_at REAL)')
                    for claim in current:
                        if claim['job_id'] in document['trainers']:continue
                        from .deadline import is_deferred
                        status='failed' if is_deferred(store,claim['job_id']) else 'pending'
                        db.execute('INSERT OR IGNORE INTO watchdog_replays VALUES (?,?,?,?)',
                            (claim['token'],claim['job_id'],owner,time.time()))
                        db.execute('UPDATE jobs SET status=?,token=NULL WHERE job_id=? AND token=?',
                            (status,claim['job_id'],claim['token']))
                atomic_write(plan/'watchdog-reattach.json',dict(database=str(store.path),claims=document['trainers']))
            document.update(phase='reconciled');atomic_write(path,document)
        if document['phase']=='reconciled':
            preserve_user_stop(plan,document)
            # No user-created stop is ever removed; only our exact SIGTERM receipt.
            stop=plan/'stop.request'
            if stop.exists():
                if stop.read_text()!='{"source":"database_runner"}\n':
                    raise RuntimeError('Stop ownership changed')
                stop.unlink()
            document.update(phase='launching');atomic_write(path,document)
        if document['phase']=='launching':
            preserve_user_stop(plan,document)
            existing=operation/'launcher.json'
            child=read_json(existing)['identity'] if existing.exists() else None
            if child is None or not alive(child):
                with runner_lifetime(store,timeout=10):
                    with (operation/'runner.log').open('ab') as log:
                        subprocess.Popen([sys.executable,'-m','eval_scheduler.recovery_launch',
                            '--config',str(Path(config_path).resolve()),'--operation',str(operation)],
                            cwd=cfg['repo_root'],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                            start_new_session=True)
                deadline=time.monotonic()+10
                while not existing.exists() and time.monotonic()<deadline:time.sleep(.05)
                child=read_json(existing)['identity']
                if not alive(child):raise RuntimeError('Recovery launcher exited before ownership publication')
            if store.get_admin_lock():owned_fence(store,owner,False)
            atomic_write(operation/'launch.permit',operation_id)
            document.update(phase='started',replacement=child);atomic_write(path,document)
        if document['phase']=='started':
            # A later watchdog tick confirms useful work; this only proves the
            # new coordinator took the database and published fresh telemetry.
            runtime=read_json(plan/'runtime.json')
            if not alive(document['replacement']):
                with store._transaction() as db:
                    unfinished=db.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('pending','running')").fetchone()[0]
                if not (unfinished==0 and runtime.get('pid')==document['replacement']['pid'] and runtime.get('phase')=='done'):
                    raise RuntimeError('Replacement runner exited; inspect its recovery log')
            if runtime.get('pid')==document['replacement']['pid'] and runtime.get('updated_at',0)>document['created_at']:
                document.update(phase='complete',completed_at=time.time());atomic_write(path,document)
        return document


def recover_scheduler(config_path, operation_id, *, inherited_fence=None):
    try:
        return _recover_scheduler(config_path,operation_id,inherited_fence)
    except BaseException:
        cfg=read_json(config_path)
        path=Path(cfg['state_dir'])/'operations'/operation_id/'operation.json'
        if path.exists():
            document=read_json(path)
            if document['phase'] in ('intent','fenced'):
                # No worker termination or claim transfer has occurred yet.
                if alive(document['runner']):signal_exact(document['runner'],signal.SIGCONT)
                store=SQLiteJobStore(cfg['database'])
                with store._transaction() as db:
                    exists=db.execute("SELECT 1 FROM sqlite_master WHERE name='watchdog_fence'").fetchone()
                    fence=db.execute('SELECT owner FROM watchdog_fence WHERE singleton=1').fetchone() if exists else None
                if inherited_fence is None and fence and fence[0]==document['owner'] and store.get_admin_lock():
                    owned_fence(store,document['owner'],False)
                document['phase']='intent';atomic_write(path,document)
        raise


def main():
    import argparse,json
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,required=True);p.add_argument('--operation',required=True)
    args=p.parse_args();print(json.dumps(recover_scheduler(args.config,args.operation)))


if __name__=='__main__':main()
