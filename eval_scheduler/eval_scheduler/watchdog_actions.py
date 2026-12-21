"""Durable watchdog action admission; bounded helpers own slow operations.

Recovery retries and terminal checkpoint deferral are separate: deferral never
replays a deferred checkpoint. No arbitrary command hooks are accepted here.
"""
from pathlib import Path
import hashlib
import os
import signal
import subprocess
import sys
import time

from training_suspend.protocol import atomic_write,read_json,process_identity,validate_process,exclusive
from .recovery_processes import alive


def training_release(cfg,pause,*,probe_fn=None,now_fn=time.time,sleep_fn=time.sleep):
    """Verify useful work after the normal scheduler/CUDA handoff, not just health."""
    from .watchdog import probe
    from .store import SQLiteJobStore
    from .model import Action
    from training_suspend.protocol import matches
    store=SQLiteJobStore(cfg['database']);baseline={}
    deadline=pause.get('window_deadline',pause['started_at']+cfg.get('pause_seconds',3600))
    while True:
        sample=(probe_fn or probe)(cfg)
        if sample.get('phase')=='training' and not sample.get('error') and not sample.get('waiting'):
            root=Path(sample['active_run']);step=sample['counters'].get('optimizer_step')
            restored=True
            if str(root)==pause['control_root'] and not pause.get('final_boundary'):
                active=Path(read_json(root/'active.json')['control_dir'])
                ready=read_json(active/'suspend_ready.json')
                restored=(f"{active}:{ready['generation']}"==pause['identity'] and
                    (active/'resumed.json').exists() and matches(read_json(active/'resumed.json'),ready))
            if restored and step is not None:
                previous=baseline.setdefault(str(root),step)
                if step>previous:
                    return dict(control_root=str(root),optimizer_step=step,verified_at=now_fn())
        with store._transaction() as db:
            remaining=db.execute("SELECT 1 FROM jobs WHERE status IN ('pending','running') "
                "AND json_extract(definition,'$.action')=? LIMIT 1",(Action.TRAIN_UNTIL_STEP.value,)).fetchone()
        if not remaining:return dict(no_training_remaining=True,verified_at=now_fn())
        if now_fn()>=deadline:
            raise RuntimeError('Training release was not verified within the persisted evaluation deadline')
        sleep_fn(5)


def incident_budget(root,incident):
    path=Path(root)/'actions'/'budgets.json'
    budgets=read_json(path) if path.exists() else {}
    return path,budgets,budgets.setdefault(incident,dict(attempts=0,last_attempt=None))


def controller_progress(cfg,root,identity,*,probe_fn=None,sleep_fn=time.sleep):
    from .watchdog import probe
    baseline=None
    while True:
        validate_process(identity)
        sample=(probe_fn or probe)(cfg)
        if (sample.get('phase')=='training' and sample.get('active_run')==str(root)
                and not sample.get('error') and not sample.get('waiting')):
            step=sample.get('counters',{}).get('optimizer_step')
            if step is not None:
                if baseline is not None and step>baseline:return step
                baseline=step
        sleep_fn(5)


def training_request(cfg,operation):
    root=Path(operation['sample']['active_run']).resolve()
    if str(root) not in cfg['control_roots']:raise RuntimeError('Unconfigured training control root')
    active=Path(read_json(root/'active.json')['control_dir']).resolve()
    if not active.is_relative_to(root):raise RuntimeError('Trainer control-root identity mismatch')
    if any(p.exists() for p in (root/'hold',root/'stop.request',active/'hold')):
        raise RuntimeError('Explicit training hold/stop')
    owner=read_json(root/'supervisor.json')
    if 'training-recovery-v1' not in owner.get('capabilities',[]):
        raise RuntimeError('Supervisor lacks verified recovery support')
    policy=read_json(root/'watchdog-policy.json')
    if not policy.get('enabled') or policy['state_dir']!=cfg['state_dir']:
        raise RuntimeError('Training recovery policy is not enabled')
    read_json(root/'recovery-contract.json')
    request_id=operation['id'];receipt=root/'recovery-incidents'/(request_id+'.json')
    # A consumed request is immutable. Continue observing its sole owner.
    if not receipt.exists():
        issuer=read_json(Path(cfg['state_dir'])/'owner.json');validate_process(issuer)
        request=dict(request_id=request_id,incident=operation['incident'],phase='training',
            active=str(active),supervisor=owner['owner'],launcher=owner['launcher'],issuer=issuer,
            watchdog_state_dir=cfg['state_dir'],observed_step=operation['sample']['counters']['optimizer_step'],
            trainer_exited=bool(operation['sample'].get('trainer_exited')))
        atomic_write(root/'recovery.request.json',request)
    return root,receipt


def perform(config,operation):
    cfg=read_json(config);action=operation['action']
    if action=='enroll_training':
        from training_suspend.enrollment import enroll
        return enroll(cfg,operation['sample'])
    elif action=='recover_controller':
        root=Path(operation['sample']['active_run']).resolve()
        if str(root) not in cfg['control_roots']:raise RuntimeError('Unconfigured controller root')
        launcher=read_json(root/'launcher.json');validate_process(launcher['identity'])
        if 'supervisor-recovery-v1' not in launcher.get('capabilities',[]):
            raise RuntimeError('Resource launcher cannot replace supervisor')
        issuer=read_json(Path(cfg['state_dir'])/'owner.json');validate_process(issuer)
        receipt=root/'supervisor-recovery'/(operation['id']+'.json')
        if not receipt.exists():
            atomic_write(root/'supervisor-recovery.request.json',dict(request_id=operation['id'],
                incident=operation['incident'],issuer=issuer,watchdog_state_dir=cfg['state_dir'],
                launcher=launcher['identity'],supervisor=read_json(root/'supervisor.json')['owner']))
        while True:
            if receipt.exists():
                result=read_json(receipt)
                if result['status']=='starting' and result.get('journal'):
                    journal=read_json(result['journal'])
                    owner=read_json(root/'supervisor.json')
                    if journal['phase']=='adopted' and owner['owner']==result['replacement']:
                        validate_process(result['replacement']);validate_process(journal['trainer'])
                        result={**result,'status':'adopted','finished_at':time.time()}
                        atomic_write(receipt,result)
                if result['status'] in ('rejected','exhausted'):
                    raise RuntimeError('Supervisor replacement '+result['status']+': '+result.get('reason',''))
                if result['status']=='adopted':
                    validate_process(result['replacement'])
                    step=controller_progress(cfg,root,result['replacement'])
                    return dict(status='completed',receipt=str(receipt),supervisor=result['replacement'],
                                optimizer_step=step)
            time.sleep(1)
    elif action in ('recover_training','recover_checkpoint'):
        root,receipt=training_request(cfg,operation)
        while not receipt.exists():time.sleep(.2)
        while True:
            result=read_json(receipt);status=result['status']
            if status in ('rejected','exhausted','worker_drain_failed'):
                raise RuntimeError('Training recovery '+status+': '+result.get('reason',''))
            if status=='workers_stopped':
                owner=read_json(root/'supervisor.json')
                if owner['launcher']!=result['request']['launcher']:
                    validate_process(owner['launcher'])
                    return dict(status='completed',receipt=str(receipt),rolled_back_steps=result['rolled_back_steps'])
            time.sleep(1)
    elif action in ('defer_evaluation','defer_checkpoint'):
        from .deadline import enforce_deadline
        while True:
            result=enforce_deadline(config,operation['sample']['pause'],operation['id'])
            if result['phase']=='released':
                pause=operation['sample']['pause']
                scope=pause.get('checkpoint_scope')
                release=training_release(cfg,pause) if not scope else {'checkpoint_only':True}
                deferred=pause['identity']+(':'+scope['identity'] if scope else '')
                return dict(status='completed',deferred_pause=deferred,
                            training_release=release,
                            manifest=str(Path(cfg['state_dir'])/'deadlines'/operation['id']/'repair.json'))
            time.sleep(1)
    elif action in ('recover_scheduler','recover_evaluation','recover_export','recover_publication'):
        from .recovery_engine import recover_scheduler
        while True:
            result=recover_scheduler(config,operation['id'])
            if result['phase']=='complete':return dict(status='completed',scheduler_operation=result['id'])
            time.sleep(1)
    else:raise RuntimeError('Unsupported watchdog action: '+action)


def worker(config,operation_dir):
    operation_dir=Path(operation_dir)
    with exclusive(operation_dir/'helper.lock'):
        atomic_write(operation_dir/'owner.json',process_identity())
        operation=read_json(operation_dir/'intent.json')
        try:result=perform(config,operation)
        except Exception as error:
            result=dict(status='failed',error=f'{type(error).__name__}: {error}')
            cfg=read_json(config)
            branch='deadlines' if operation['action'] in ('defer_evaluation','defer_checkpoint') else 'operations'
            journal=Path(cfg['state_dir'])/branch/operation['id']/'operation.json'
            if journal.exists() and read_json(journal)['phase'] not in ('intent','complete','released'):
                result['status']='interrupted'
            repair=Path(cfg['state_dir'])/'deadlines'/operation['id']/'repair.json'
            if operation['action'] in ('defer_evaluation','defer_checkpoint') and repair.exists() and read_json(repair)['state']=='committed':
                pause=operation['sample']['pause'];scope=pause.get('checkpoint_scope')
                result.update(deferred_pause=pause['identity']+(':'+scope['identity'] if scope else ''),manifest=str(repair))
        atomic_write(operation_dir/'result.json',{**result,'finished_at':time.time()})


def launch(config,operation_dir,cfg):
    operation_dir=Path(operation_dir)
    with (operation_dir/'helper.log').open('ab') as log:
        proc=subprocess.Popen([sys.executable,'-m','eval_scheduler.watchdog_actions','--config',str(config),
            '--operation',str(operation_dir)],cwd=cfg['repo_root'],stdin=subprocess.DEVNULL,
            stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    atomic_write(operation_dir/'owner.json',process_identity(proc.pid))


def tick(config,cfg,state,sample,now=None,*,launch_fn=launch):
    """Only local journals/process identities are touched in the polling loop.

    The caller persists returned health. Action intent/budgets are already
    fsynced before launch, so a crash cannot restore an unspent attempt.
    """
    now=time.time() if now is None else now
    root=Path(cfg['state_dir']);directory=root/'actions';directory.mkdir(exist_ok=True)
    current=directory/'current.json'
    if state.get('incident'):
        _,_,budget=incident_budget(root,state['incident']['id'])
        state['incident'].update(attempts=budget['attempts'],last_attempt=budget['last_attempt'])
    pending=read_json(current) if current.exists() else None
    if pending:
        operation_dir=directory/pending['id'];intent=read_json(operation_dir/'intent.json')
        result_path=operation_dir/'result.json';owner_path=operation_dir/'owner.json'
        owner=read_json(owner_path) if owner_path.exists() else None
        result=read_json(result_path) if result_path.exists() else None
        if result and result.get('deferred_pause'):
            known=state.setdefault('deferred_evaluations',[])
            if result['deferred_pause'] not in known:known.append(result['deferred_pause'])
        if result and result.get('error'):state['action_error']=result['error']
        if result and result['status']!='interrupted':
            state['last_action']={**pending,**result}
            if result['status']=='completed':
                state.pop('action_error',None)
                phase=state['phases'].get(state.get('phase_id'))
                if phase:phase['watch_since']=now
            current.unlink()
            state['action_pending']=None
            return state
        if owner and alive(owner):
            if now-pending['launched_at']>cfg.get('action_timeout',600):
                if pending.get('stop_requested_at') is not None and now-pending['stop_requested_at']>=cfg.get('poll_seconds',60):
                    state['action_error']='Unkillable recovery helper; automatic recovery disabled'
                    atomic_write(root/'disable',state['action_error'])
                    return state
                pending.setdefault('stop_requested_at',now);atomic_write(current,pending)
                validate_process(owner);os.killpg(owner['pid'],signal.SIGKILL)
                state['action_error']='Recovery helper exceeded bounded runtime; awaiting verified exit'
            state['action_pending']=pending
            return state
        if owner and now-pending['launched_at']>cfg.get('action_timeout',600)+cfg.get('poll_seconds',60):
            # A timed-out helper may have left a valid operation journal. It can
            # resume once, but a surviving process never licenses a second helper.
            state['action_error']='Recovery helper exited after timeout; continuing its journal'
        if pending.get('launches',1)>=2:
            state['action_error']='Recovery helper restart budget exhausted; unfinished operation requires reconciliation'
            return state
        if now-pending['launched_at']<cfg.get('backoff_seconds',120):return state
        if state.get('error') or (state.get('waiting') and state['waiting']!='administrative fence'):
            return state
        # Resume the same operation ID; no old claims or evaluations are replayed
        # merely because the helper died. The underlying journal proves each step.
        pending.update(launches=pending.get('launches',1)+1,launched_at=now)
        intent['launch_count']=pending['launches'];atomic_write(operation_dir/'intent.json',intent)
        result_path.unlink(missing_ok=True)
        atomic_write(current,pending)
        launch_fn(config,operation_dir,cfg)
        state['action_pending']=pending
        return state
    actions=[a for a in state.get('actions_required',[]) if a!='diagnose']
    if (sample.get('phase')=='training' and sample.get('needs_enrollment') and cfg.get('mode')=='recover'
            and (not actions or actions==['recover_training'])):
        actions=['enroll_training']
    if not actions or state.get('error') or state.get('waiting'):return state
    action=actions[0];incident=(state.get('incident') or {}).get('id','maintenance')
    if action=='enroll_training':
        operation_id='enroll'+hashlib.sha256((sample['active_run']+str(int(now//300))).encode()).hexdigest()[:24]
        if (directory/operation_id/'result.json').exists():return state
    elif action in ('defer_evaluation','defer_checkpoint'):
        pause=sample.get('pause')
        if not pause:raise RuntimeError('Deadline action lacks checkpoint-bound suspension evidence')
        pause=dict(pause)
        if cfg.get('checkpoint_limits'):pause['checkpoint_limits']=True
        if state.get('pause'):pause['window_deadline']=state['pause']['deadline']
        if action=='defer_checkpoint':pause['checkpoint_scope']=state['due_checkpoint']
        sample={**sample,'pause':pause}
        scope=pause.get('checkpoint_scope')
        identity=pause['identity']+(':'+scope['identity'] if scope else '')
        operation_id='deadline'+hashlib.sha256(identity.encode()).hexdigest()[:24]
        existing=directory/operation_id/'result.json'
        if existing.exists() and read_json(existing)['status']=='completed':return state
    else:
        budget_path,budgets,budget=incident_budget(root,incident)
        if budget['attempts']>=2:
            state['incident'].update(attempts=2,status='exhausted');return state
        if budget['last_attempt'] is not None and now-budget['last_attempt']<cfg.get('backoff_seconds',120):return state
        budget.update(attempts=budget['attempts']+1,last_attempt=now)
        atomic_write(budget_path,budgets)
        state['incident'].update(attempts=budget['attempts'],last_attempt=now)
        operation_id=incident+str(budget['attempts'])
    operation_dir=directory/operation_id;operation_dir.mkdir(exist_ok=True)
    intent=dict(id=operation_id,incident=incident,action=action,sample=sample,created_at=now,launch_count=1)
    intent_path=operation_dir/'intent.json'
    if intent_path.exists():
        # Terminal deadline continuation retains the original pause clock.
        intent=read_json(intent_path)
        if intent.get('launch_count',1)>=2:
            state['action_error']='Terminal cleanup helper budget exhausted; reconciliation required'
            return state
        intent['launch_count']=intent.get('launch_count',1)+1
        atomic_write(intent_path,intent)
        (operation_dir/'result.json').unlink(missing_ok=True)
    else:atomic_write(intent_path,intent)
    pending=dict(id=operation_id,incident=incident,action=action,launched_at=now,launches=intent['launch_count'])
    atomic_write(current,pending)
    launch_fn(config,operation_dir,cfg)
    state['action_pending']=pending
    return state


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,required=True);p.add_argument('--operation',type=Path,required=True)
    args=p.parse_args();worker(args.config,args.operation)
