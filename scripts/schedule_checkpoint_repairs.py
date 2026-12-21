"""Prepare/review explicit deferred EuroEval repairs, then import under an owned fence.

The scheduler must be stopped for --apply; its surviving trainer is not stopped.
Use the journaled recovery engine to reattach/restart afterward.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import time

from training_suspend.protocol import atomic_write,read_json
from eval_scheduler.store import SQLiteJobStore
from eval_scheduler.model import JobStatus
from eval_scheduler.checkpoint_repairs import build_repair_plan
from eval_scheduler.preflight import check_artifact_isolation,check_job
from eval_scheduler.recovery_processes import alive


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('config','manifest','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--boundary-job',required=True);p.add_argument('--next-training-job',required=True)
    p.add_argument('--apply',action='store_true');p.add_argument('--fence-owner')
    args=p.parse_args();cfg=read_json(args.config);store=SQLiteJobStore(cfg['database'])
    jobs=store.load_jobs();by_id={j.job_id:j for j in jobs};manifest=read_json(args.manifest)
    if manifest['database']!=str(store.path) or manifest['state']!='committed':
        raise RuntimeError('Repair manifest is not committed for this database')
    selected=[r['job_id'] for r in manifest['jobs'] if by_id[r['job_id']].status==JobStatus.FAILED]
    receipts={};args.output.mkdir(parents=True,exist_ok=True)
    for job_id in selected:
        job=by_id[job_id];snapshot=args.output/hashlib.sha256(job_id.encode()).hexdigest()[:24]
        receipt=snapshot/'receipt.json';receipts[job_id]=str(receipt.resolve())
        if receipt.exists():continue # Pinned initial evidence must never be refreshed.
        with store._transaction() as db:
            deferred=db.execute('SELECT manifest_path FROM watchdog_deferred WHERE job_id=?',(job_id,)).fetchone()
        if not deferred or Path(deferred[0]).resolve()!=args.manifest.resolve():
            raise RuntimeError('Failed job is not owned by the requested deferral manifest')
        export=Path(job.metadata['hrm_hf_export_dir'])/'scheduler_export_source.json'
        identity=read_json(export)
        if (identity['checkpoint_path'],identity['checkpoint_tag'])!=(job.metadata['ckpt_path'],job.metadata['ckpt_tag']):
            raise RuntimeError('Repair export names another checkpoint')
        run=Path(job.log_dir).resolve()
        caches=list((run/'cache/model_cache').glob('*/'+job.name+'-model-outputs.json'))
        if len(caches)!=1:raise RuntimeError('Ambiguous/missing source model cache: '+job_id)
        source=caches[0];content=read_json(source)
        if not isinstance(content,dict):raise RuntimeError('Invalid cache format')
        snapshot.mkdir(parents=True);saved=snapshot/source.name;shutil.copy2(source,saved)
        evidence=snapshot/'original-attempt';evidence.mkdir()
        for name in ('euroeval.log','server.log','proxy_payloads.jsonl','euroeval_benchmark_results.jsonl','merged_metrics.json'):
            if (run/name).exists():shutil.copy2(run/name,evidence/name)
        atomic_write(receipt,dict(original_job=job_id,ckpt_path=job.metadata['ckpt_path'],ckpt_tag=job.metadata['ckpt_tag'],
            dataset=job.name,log_dir=str(run),snapshot=str(saved.resolve()),cached_outputs=len(content),
            cache_sha256=hashlib.sha256(saved.read_bytes()).hexdigest(),
            export_receipt_sha256=hashlib.sha256(export.read_bytes()).hexdigest(),created_at=time.time()))
    candidate,repairs=build_repair_plan(jobs,selected,boundary_job=args.boundary_job,
        next_training_job=args.next_training_job,receipts=receipts)
    issues=check_artifact_isolation(candidate,Path(cfg['repo_root']))
    for job in repairs:issues.extend(check_job(job,Path(cfg['repo_root'])))
    if issues:raise RuntimeError('Candidate failed preflight: '+repr(issues[:20]))
    changes=[dict(job_id=j.job_id,before=by_id[j.job_id].to_row() if j.job_id in by_id else None,after=j.to_row())
             for j in candidate if j.job_id not in by_id or j!=by_id[j.job_id]]
    report=dict(created_at=time.time(),database=str(store.path),manifest=str(args.manifest.resolve()),
        boundary=args.boundary_job,next_training=args.next_training_job,repairs=[j.job_id for j in repairs],
        changes=changes,artifact_issues=issues,applied=False)
    atomic_write(args.output/'candidate.json',report)
    if args.apply:
        runtime=read_json(Path(cfg['plan_dir'])/'runtime.json')
        if alive(runtime['process_identity']):raise RuntimeError('Stop scheduler through its owned handoff before applying')
        with store._transaction() as db:
            fence=db.execute('SELECT owner FROM watchdog_fence WHERE singleton=1').fetchone()
            tokens=dict(db.execute("SELECT job_id,token FROM jobs WHERE status='running'"))
        if not args.fence_owner or not fence or fence[0]!=args.fence_owner:
            raise RuntimeError('Repair import requires the exact owned dispatch fence')
        store.backup(args.output/'before.sqlite')
        store.import_jobs(candidate,require_admin_lock=True)
        with store._transaction() as db:
            assert tokens==dict(db.execute("SELECT job_id,token FROM jobs WHERE status='running'"))
        report.update(applied=True,applied_at=time.time(),preserved_claims=tokens)
        atomic_write(args.output/'applied.json',report)
    print(json.dumps(dict(repairs=len(repairs),changed_rows=len(changes),applied=args.apply,
        cached_outputs=sum(read_json(p)['cached_outputs'] for p in receipts.values()),candidate=str(args.output/'candidate.json'))))


if __name__=='__main__':main()
