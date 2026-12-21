"""Explicit later-boundary repairs; historical failures are never reset."""
import hashlib
import json
from pathlib import Path

from training_suspend.protocol import atomic_write,read_json
from .model import Action,JobStatus


def seed_cache(job,model_name):
    receipt=job.metadata.get('repair_cache_receipt')
    if not receipt:return
    record=read_json(receipt)
    if (record['ckpt_path'],record['ckpt_tag'],record['dataset'],record['log_dir']) != (
            job.metadata['ckpt_path'],job.metadata['ckpt_tag'],job.name,str(Path(job.log_dir).resolve())):
        raise RuntimeError('Repair cache model/task identity mismatch')
    export=Path(job.metadata['hrm_hf_export_dir'])/'scheduler_export_source.json'
    if hashlib.sha256(export.read_bytes()).hexdigest()!=record['export_receipt_sha256']:
        raise RuntimeError('Repair HF export identity changed')
    if Path(model_name).name!=model_name or model_name in ('','.','..'):
        raise RuntimeError('Invalid served model cache namespace')
    source=Path(record['snapshot']);data=source.read_bytes()
    if hashlib.sha256(data).hexdigest()!=record['cache_sha256']:
        raise RuntimeError('Repair cache snapshot changed')
    seed=json.loads(data)
    if not isinstance(seed,dict):raise RuntimeError('Invalid repair cache')
    target=Path(job.log_dir)/'cache/model_cache'/model_name/source.name
    if target.exists():
        current=read_json(target)
        if not isinstance(current,dict) or any(current.get(k)!=v for k,v in seed.items()):
            raise RuntimeError('Existing cache conflicts with pinned repair outputs')
    else:atomic_write(target,seed)
    atomic_write(target.parent/'scheduler-repair-cache.json',dict(receipt=str(receipt),
        ckpt_path=record['ckpt_path'],ckpt_tag=record['ckpt_tag'],seed_entries=len(seed)))


def build_repair_plan(jobs, selected, *, boundary_job, next_training_job, receipts):
    """Pure candidate plan; caller validates all artifacts and imports under fence."""
    by_id={j.job_id:j for j in jobs};boundary=by_id[boundary_job];following=by_id[next_training_job]
    if boundary.action!=Action.TRAIN_UNTIL_STEP or following.action!=Action.TRAIN_UNTIL_STEP:
        raise ValueError('Repair window must be between training boundaries')
    if following.status!=JobStatus.PENDING:raise ValueError('Next training row is already claimed/terminal')
    window=dict(ckpt_path=boundary.metadata['ckpt_path'],ckpt_tag=f"step_{boundary.metadata['stop_after_step']}",
                control_root=boundary.metadata['cooperative_training']['control_root'])
    repairs={}
    for old_id in selected:
        old=by_id[old_id]
        if old.action!=Action.EVAL_EUROEVAL or old.status!=JobStatus.FAILED:
            raise ValueError('Only explicitly selected failed EuroEval jobs are repairable')
        new_id=old_id+'-repair-at-'+window['ckpt_tag']
        if new_id in by_id:raise ValueError('Repair already exists; do not enqueue duplicates')
        repairs[old_id]=old.with_updates(job_id=new_id,status=JobStatus.PENDING,attempt=0,
            deps=tuple(dict.fromkeys((*old.deps,boundary_job))),
            metadata={**old.metadata,'evaluation_window':window,'repair_of':old_id,
                      'repair_cache_receipt':str(receipts[old_id])})
    if not repairs:raise ValueError('No repair jobs selected')
    ids=tuple(j.job_id for j in repairs.values())
    heads=[j for j in jobs if j.action==Action.WAIT_CHECKPOINT and j.status==JobStatus.PENDING and
           (j.metadata.get('ckpt_path'),j.metadata.get('ckpt_tag'))==(window['ckpt_path'],window['ckpt_tag'])]
    if not heads or any(j.deps!=(boundary_job,) for j in heads):
        raise ValueError('Expected checkpoint wait heads gated only by the target training boundary')
    head_ids={j.job_id for j in heads};result=[];rewired=set()
    for job in jobs:
        if job.job_id in head_ids:
            # This real checkpoint wait checks payloads itself. Its terminal GPU
            # ordering edges cannot turn a failed repair into a missing-input pass.
            job=job.with_updates(deps=tuple(dict.fromkeys((*job.deps,*ids))),deps_mode='terminal')
        elif job.job_id==next_training_job:
            if job.deps_mode!='terminal':raise ValueError('Training continuation requires terminal GPU gates')
            job=job.with_updates(deps=tuple(dict.fromkeys((*job.deps,*ids))))
        elif job.action==Action.MERGE_EUROEVAL and any(d in repairs for d in job.deps):
            if job.status!=JobStatus.PENDING:raise ValueError('Repair publication row is not pending')
            rewired.update(d for d in job.deps if d in repairs)
            job=job.with_updates(deps=tuple(repairs[d].job_id if d in repairs else d for d in job.deps))
        result.append(job)
        if job.job_id==boundary_job:result.extend(repairs.values())
    if rewired!=set(repairs):raise ValueError('Repair lacks a unique pending publication path')
    from .progress_policy import normalize_jobs
    from .store import _validate_graph
    result=normalize_jobs(result);_validate_graph(result)
    return result,list(repairs.values())
