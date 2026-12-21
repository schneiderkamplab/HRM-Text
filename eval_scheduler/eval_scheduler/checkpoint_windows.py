"""Separate model identity from the training suspension that owns GPU work.

Clocks live in watchdog health, never in a process lifetime. Old runners expose
token-bound dispatch timestamps already; no trainer/scheduler reload is needed.
"""
import hashlib
import json
import math
from pathlib import Path


def key(path, tag):
    return hashlib.sha256(json.dumps([str(path),tag]).encode()).hexdigest()[:24]


def window_jobs(db, pause):
    from .deadline import EVALUATION
    from .store import _job
    # Match either the checkpoint itself or an explicitly assigned repair window.
    rows=db.execute("SELECT * FROM jobs WHERE ("
        "(json_extract(json_extract(definition,'$.metadata_json'),'$.ckpt_path')=? AND "
        "json_extract(json_extract(definition,'$.metadata_json'),'$.ckpt_tag')=?) OR "
        "(json_extract(json_extract(definition,'$.metadata_json'),'$.evaluation_window.ckpt_path')=? AND "
        "json_extract(json_extract(definition,'$.metadata_json'),'$.evaluation_window.ckpt_tag')=?))",
        (pause['ckpt_path'],pause['ckpt_tag'],pause['ckpt_path'],pause['ckpt_tag'])).fetchall()
    jobs=[]
    for row in rows:
        job=_job(row)
        if job.action not in EVALUATION:continue
        assignment=job.metadata.get('evaluation_window')
        if assignment:
            if (assignment.get('ckpt_path'),assignment.get('ckpt_tag'),assignment.get('control_root')) != (
                    pause['ckpt_path'],pause['ckpt_tag'],pause.get('control_root')):
                # A repair of the window's own checkpoint can belong to a later
                # window. It must not be cancelled by its historical pause.
                if (job.metadata.get('ckpt_path'),job.metadata.get('ckpt_tag')) == (pause['ckpt_path'],pause['ckpt_tag']):
                    continue
                raise RuntimeError('Evaluation window control-root identity mismatch')
        jobs.append((job,row['token']))
    return jobs


def sample_groups(db, pause, runtime):
    groups={}
    for job,token in window_jobs(db,pause):
        path,tag=job.metadata['ckpt_path'],job.metadata['ckpt_tag']
        identity=key(path,tag)
        group=groups.setdefault(identity,dict(identity=identity,ckpt_path=path,ckpt_tag=tag,
            started_at=None,remaining=0,completed=0,dispatched=False))
        status=job.status.value
        group['remaining']+=status in ('pending','running')
        group['completed']+=status=='done'
        group['dispatched']|=status in ('running','done','failed')
        active=runtime.get('active_jobs',{}).get(job.job_id,{})
        start=active.get('started_at')
        if status=='running' and active.get('token')==token and type(start) in (int,float) and math.isfinite(start):
            group['started_at']=min(group['started_at'] or start,start)
    # Count the suspended checkpoint even before its head/export can dispatch.
    identity=key(pause['ckpt_path'],pause['ckpt_tag'])
    groups.setdefault(identity,dict(identity=identity,ckpt_path=pause['ckpt_path'],ckpt_tag=pause['ckpt_tag'],
        started_at=None,remaining=0,completed=0,dispatched=False))
    return list(groups.values())


def advance_window(state, sample, now, cfg):
    """Persist checkpoint clocks and a finite sum-of-allowances safety ceiling."""
    pause=sample.get('pause')
    if not pause or 'evaluation_groups' not in sample:return
    groups=sample['evaluation_groups']
    identities=sorted(g['identity'] for g in groups)
    if not identities or len(identities)!=len(set(identities)):
        raise ValueError('Invalid checkpoint window membership')
    if len(identities)>cfg.get('max_checkpoints_per_pause',2):
        raise ValueError('Evaluation window exceeds configured checkpoint admission cap')
    remembered=state['pauses'][pause['identity']]
    previous=remembered.get('checkpoints')
    if previous is not None and previous!=identities:
        raise RuntimeError('Checkpoint window membership changed after its clock started')
    remembered['checkpoints']=identities
    allowance=cfg['pause_seconds'];reserve=min(cfg.get('cleanup_seconds',900),allowance/4)
    # The caller preserves the original start. Membership is frozen, so a restart
    # or a newly appended checkpoint can never extend the window.
    deadline=remembered['started_at']+allowance*len(groups)
    remembered.update(deadline=deadline,cleanup_at=deadline-reserve)
    state['pause']=dict(identity=pause['identity'],**remembered)
    ledger=state.setdefault('checkpoint_windows',{}).setdefault(pause['identity'],{})
    current=[]
    for group in groups:
        entry=ledger.setdefault(group['identity'],dict(identity=group['identity'],ckpt_path=group['ckpt_path'],
            ckpt_tag=group['ckpt_tag'],started_at=None))
        start=group.get('started_at')
        if len(groups)==1:start=remembered['started_at'] # Preserve existing one-checkpoint policy.
        elif start is None and group.get('dispatched') and entry['started_at'] is None:
            # Missing legacy dispatch evidence is not permission for a fresh hour.
            start=remembered['started_at']
        if start is not None:
            if not math.isfinite(start) or start>now or start<remembered['started_at']:
                raise ValueError('Ambiguous checkpoint dispatch timestamp')
            entry['started_at']=min(entry['started_at'] if entry['started_at'] is not None else start,start)
        entry.update(remaining=group['remaining'],completed=group['completed'])
        if entry['started_at'] is not None:
            entry['deadline']=min(deadline,entry['started_at']+allowance)
            entry['cleanup_at']=entry['deadline']-reserve
        current.append(dict(entry))
    state['evaluation_checkpoints']=current
    due=[e for e in current if e['remaining'] and e.get('cleanup_at',float('inf'))<=now]
    state['due_checkpoint']=min(due,key=lambda e:e['cleanup_at']) if due else None
