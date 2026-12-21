"""Persisted evaluation deadline budget for the existing CUDA restore protocol."""
from pathlib import Path
import math
import time

from .protocol import atomic_write,read_json,matches


def record(active,pause,deadline,owner):
    active=Path(active);ready=read_json(active/'suspend_ready.json')
    if pause['identity']!=f"{active}:{ready['generation']}" or pause['step']!=ready['step']:
        raise RuntimeError('Restore budget belongs to another suspension')
    path=active/f"generation_{ready['generation']:06d}"/'watchdog-deadline.json'
    value=dict(job_id=ready['job_id'],generation=ready['generation'],step=ready['step'],
               pause_identity=pause['identity'],started_at=pause['started_at'],deadline=deadline,owner=owner)
    if path.exists():
        previous=read_json(path)
        if not matches(previous,ready) or previous['owner']!=owner:
            raise RuntimeError('Restore budget ownership mismatch')
        value.update(started_at=min(previous['started_at'],value['started_at']),
                     deadline=min(previous['deadline'],deadline))
    atomic_write(path,value)
    return value


def limits(active,restore_timeout,ack_timeout,now=None):
    active=Path(active);ready=read_json(active/'suspend_ready.json')
    path=active/f"generation_{ready['generation']:06d}"/'watchdog-deadline.json'
    if not path.exists():return restore_timeout,ack_timeout,None
    value=read_json(path)
    if not matches(value,ready):raise RuntimeError('Restore deadline generation mismatch')
    deadline=value['deadline']
    if type(deadline) not in (int,float) or not math.isfinite(deadline):
        raise RuntimeError('Invalid restore deadline')
    remaining=deadline-(time.time() if now is None else now)
    if remaining<=0:raise TimeoutError('Evaluation deadline exhausted before CUDA restoration')
    # Leave half the remaining allowance for a verified disk fallback/startup.
    return min(restore_timeout,remaining/3),min(ack_timeout,remaining/6),deadline
