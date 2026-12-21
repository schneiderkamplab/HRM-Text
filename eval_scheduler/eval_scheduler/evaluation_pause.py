"""Durable handoff clocks and scheduler-owned training holds."""
from pathlib import Path
import time
from training_suspend.protocol import atomic_write, read_json, matches, process_identity, exclusive

HOLD = 'scheduler owns evaluation interval\n'


def record_hold(root, active, ready, training_job):
    root,active=Path(root),Path(active)
    with exclusive(root/'hold.lock'):
        hold=root/'hold'
        if (active/'hold').exists() or (hold.exists() and hold.read_text()!=HOLD):
            raise RuntimeError('Explicit user hold must not be replaced')
        if hold.exists():
            try:
                previous=read_json(root/'hold.owner.json')
            except FileNotFoundError:
                raise RuntimeError('Unowned scheduler hold requires explicit reconciliation')
            if (previous.get('kind')!='scheduler_evaluation'
                    or previous.get('active')!=str(active) or not matches(previous,ready)):
                raise RuntimeError('Existing hold belongs to another handoff')
        receipt=dict(kind='scheduler_evaluation',control_root=str(root),active=str(active),
            training_job=training_job,owner=process_identity(),job_id=ready['job_id'],
            generation=ready['generation'],step=ready['step'],created_at=time.time())
        atomic_write(root/'hold.owner.json',receipt)
        atomic_write(hold,HOLD)


def release_hold(root, active, ready):
    root,active=Path(root),Path(active)
    with exclusive(root/'hold.lock'):
        if (active/'hold').exists() or (root/'stop.request').exists():return False
        hold=root/'hold'
        if not hold.exists():return True
        if hold.read_text()!=HOLD:return False
        try:owner=read_json(root/'hold.owner.json')
        except FileNotFoundError:return False
        if owner.get('kind')!='scheduler_evaluation' or owner.get('active')!=str(active) or not matches(owner,ready):
            return False
        atomic_write(root/'hold.released.json',{**owner,'released_at':time.time()})
        hold.unlink();(root/'hold.owner.json').unlink(missing_ok=True)
        return True


def record_handoff(job):
    """Use actual suspension/checkpoint publication time, never scheduler restart."""
    md=job.metadata;settings=md.get('cooperative_training')
    if not settings or not md.get('ckpt_path'):return
    root=Path(settings['control_root']).resolve();target=int(md['stop_after_step'])
    final=bool(settings.get('final_boundary'))
    if final:
        tag=md.get('completion_checkpoint_tag') or f'step_{target}'
        checkpoint=Path(md['ckpt_path'])/f'checkpoint_state_{tag}.json'
        state=read_json(checkpoint)
        if state['step']!=target:raise RuntimeError('Final pause checkpoint step mismatch')
        started=checkpoint.stat().st_mtime
        identity=f'{job.job_id}:{target}'
    else:
        active=Path(read_json(root/'active.json')['control_dir'])
        ready=read_json(active/'suspend_ready.json')
        if ready['step']<target:raise RuntimeError('Pause does not reach training boundary')
        # Recovery can reattach an older completed train row. Its lease was
        # released at the actual later suspension, whose deadline must survive.
        target=int(ready['step'])
        checkpoint=Path(ready['checkpoint']);tag=read_json(checkpoint)['tag']
        started=ready['ready_at'];identity=f"{active}:{ready['generation']}"
    if not isinstance(started,(float,int)) or started>time.time():
        raise RuntimeError('Ambiguous checkpoint/handoff timestamp')
    path=root/'evaluation-pause.json'
    if path.exists():
        old=read_json(path)
        if old['identity']==identity:started=min(started,old['started_at'])
    receipt=dict(schema_version=1,identity=identity,started_at=started,step=target,
        control_root=str(root),checkpoint=str(checkpoint),ckpt_path=str(checkpoint.parent),
        ckpt_tag=tag,training_job=job.job_id,final_boundary=final)
    atomic_write(path,receipt)
    return receipt
