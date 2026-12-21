"""Replacement of a dead supervisor by its surviving resource launcher.

The launcher retains Redis and waits for a watchdog request. Replacement adopts
an exact surviving trainer; this path never starts a training command afresh.
"""
from pathlib import Path
import os
import time

import psutil

from .protocol import atomic_write, read_json, process_identity, validate_process, exclusive


def capture(root, redis, failed_pid):
    root=Path(root).resolve()
    owner=read_json(root/'supervisor.json')
    if owner['owner']['pid']!=failed_pid:
        raise RuntimeError('Failed supervisor differs from recorded owner')
    try:validate_process(owner['owner'])
    except (FileNotFoundError, ProcessLookupError, RuntimeError):pass
    else:raise RuntimeError('Previous supervisor is still alive')
    launcher=read_json(root/'launcher.json')['identity']
    if launcher!=process_identity():raise RuntimeError('Only the surviving resource owner may replace its supervisor')
    validate_process(owner['launcher'])
    redis_identity=process_identity(redis.pid)
    active=Path(read_json(root/'active.json')['control_dir']).resolve()
    if not active.is_relative_to(root):raise RuntimeError('Active root escaped managed control root')
    if Path(read_json(active/'managed.json')['supervisor_root']).resolve()!=root:
        raise RuntimeError('Trainer managed-root mismatch')
    trainer=owner['launcher']
    tree=[trainer,*[process_identity(p.pid) for p in psutil.Process(trainer['pid']).children(recursive=True)]]
    ranks=read_json(active/'launch.json')['ranks']
    if not ranks or any(not any(all(rank.get(k)==v for k,v in identity.items()) for identity in tree) for rank in ranks):
        raise RuntimeError('Rank ownership cannot be established')
    for rank in ranks:validate_process(rank)
    # Never break the lock or rely on the stale PID alone.
    with exclusive(root/'supervisor.lock'):pass
    return dict(control_root=str(root),phase='launching',supervisor_only=True,
        old_launcher=launcher,old_supervisor=owner['owner'],supervisor_record=owner,
        trainer=trainer,trainer_processes=tree,redis=redis_identity,ranks=ranks,
        active=str(active),kvs=(root/'kvs.txt').read_text())


def request_valid(root, request, failed_pid):
    policy=read_json(root/'watchdog-policy.json')
    if not policy.get('enabled'):raise RuntimeError('Automatic supervisor replacement is disabled')
    state_dir=Path(policy['state_dir'])
    if request['watchdog_state_dir']!=str(state_dir):raise RuntimeError('Wrong watchdog authority')
    validate_process(request['issuer'])
    if read_json(state_dir/'owner.json')!=request['issuer']:raise RuntimeError('Watchdog issuer changed')
    if request['launcher']!=process_identity():raise RuntimeError('Request targets another resource owner')
    owner=read_json(root/'supervisor.json')
    if request['supervisor']!=owner['owner'] or owner['owner']['pid']!=failed_pid:
        raise RuntimeError('Request targets another supervisor generation')
    if any(p.exists() for p in (root/'hold',root/'stop.request',Path(read_json(root/'active.json')['control_dir'])/'hold')):
        raise RuntimeError('Explicit hold/stop prohibits supervisor replacement')


def replace_requested(root, redis, failed, spawn, *, now=None):
    """Consume one immutable request; errors retain resources and never replay it."""
    root=Path(root);path=root/'supervisor-recovery.request.json'
    if not path.exists():return None
    request=read_json(path);request_id=request['request_id'];incident=request['incident']
    if not request_id.isalnum() or not incident.isalnum():raise ValueError('Invalid recovery identity')
    directory=root/'supervisor-recovery';directory.mkdir(exist_ok=True)
    receipt=directory/(request_id+'.json')
    if receipt.exists():return None
    timestamp=time.time() if now is None else now
    request_valid(root,request,failed.pid)
    budget_path=directory/'budget.json';budgets=read_json(budget_path) if budget_path.exists() else {}
    budget=budgets.setdefault(incident,dict(attempts=0,last_attempt=None))
    if budget['attempts']>=2:
        atomic_write(receipt,dict(status='exhausted',request=request));return None
    if budget['last_attempt'] is not None and timestamp-budget['last_attempt']<120:return None
    budget.update(attempts=budget['attempts']+1,last_attempt=timestamp);atomic_write(budget_path,budgets)
    record=dict(status='preparing',request=request,attempt=budget['attempts'],started_at=timestamp)
    atomic_write(receipt,record)
    child=None;committed=False
    try:
        document=capture(root,redis,failed.pid)
        journal=directory/(request_id+'-adoption.json');atomic_write(journal,document)
        # Validation is repeated immediately before creating the replacement.
        request_valid(root,request,failed.pid)
        child=spawn(journal)
        identity=process_identity(child.pid)
        record.update(status='starting',replacement=identity,journal=str(journal));atomic_write(receipt,record)
        deadline=time.monotonic()+30
        while True:
            if child.poll() is not None:raise RuntimeError('Replacement exited before adoption')
            owner=read_json(root/'supervisor.json')
            if owner['owner']==identity and owner['launcher']==document['trainer']:break
            if time.monotonic()>=deadline:raise TimeoutError('Replacement ownership acknowledgement timed out')
            time.sleep(.1)
        for p in (document['trainer'],document['redis']):validate_process(p)
        # A newly introduced user hold is preserved; adoption itself cannot act
        # before this commit and the supervisor then honors all existing holds.
        atomic_write(journal,{**document,'phase':'adopted'})
        committed=True
        atomic_write(receipt,{**record,'status':'adopted','finished_at':time.time()})
        return child
    except Exception as error:
        if committed:
            # Adoption granted authority over live resources. A publication
            # failure must not kill that supervisor or replay the transfer.
            return child
        if child is not None and child.poll() is None:
            # Pre-commit supervisor has not acquired authority to stop resources.
            child.terminate()
            try:child.wait(timeout=5)
            except Exception:
                atomic_write(root/'supervisor-recovery-blocked.json',dict(reason='replacement did not exit',pid=child.pid))
        if child is not None and child.poll() is not None:
            # A pre-commit replacement may have published its owner identity.
            # Restore the failed generation only after its lock is released.
            with exclusive(root/'supervisor.lock'):
                current=read_json(root/'supervisor.json')
                if current['owner']==record.get('replacement'):
                    atomic_write(root/'supervisor.json',document['supervisor_record'])
        atomic_write(receipt,{**record,'status':'rejected','reason':str(error)})
        return None


def wait_for_replacement(root, redis, failed, spawn):
    root=Path(root)
    atomic_write(root/'supervisor-exited.json',dict(supervisor=read_json(root/'supervisor.json')['owner'],
        launcher=process_identity(),returncode=failed.returncode,detected_at=time.time()))
    while not (root/'stop.request').exists():
        if redis.poll() is not None:raise RuntimeError('Dedicated Redis died; trainer adoption unsafe')
        if not (root/'supervisor-recovery-blocked.json').exists():
            try:
                replacement=replace_requested(root,redis,failed,spawn)
                if replacement is not None:return replacement
            except Exception as error:
                atomic_write(root/'supervisor-recovery-error.json',dict(error=str(error),time=time.time()))
        time.sleep(1)
    return None
