"""Read-only per-node checks of queued 24-block and continuation jobs."""
import argparse
import json
from pathlib import Path
import time
import sqlite3
from eval_scheduler.store import _job
from eval_scheduler.preflight import check_job, check_artifact_isolation
from eval_scheduler.progress_policy import dependency_changes
from training_suspend.protocol import atomic_write, read_json, validate_process


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,required=True)
    args=p.parse_args(); cfg=read_json(args.config); root=Path(cfg['repo_root'])
    with sqlite3.connect(Path(cfg['database']).as_uri()+'?mode=ro', uri=True, timeout=2) as db:
        db.row_factory=sqlite3.Row
        jobs=[_job(row) for row in db.execute('SELECT * FROM jobs ORDER BY position')]
    prefixes=('t24-','s24-','b24-','embla-','bprefixfull-','bsampled-')
    selected=[j for j in jobs if j.job_id.startswith(prefixes) and j.status.value=='pending']
    issues={j.job_id:errors for j in selected if (errors:=check_job(j, root))}
    gates=dependency_changes({j.job_id:(j.action,j.deps,j.status) for j in jobs})
    artifacts=check_artifact_isolation(jobs,root)
    supervisors=[]
    for value in cfg['control_roots']:
        path=Path(value)/'supervisor.json'
        if not path.exists():continue
        receipt=read_json(path)
        try:validate_process(receipt['owner'])
        except (OSError, RuntimeError):continue
        supervisors.append(dict(control_root=value,identity=receipt['owner']))
    from scripts.wandb_writer_lock import validate_wandb_endpoint
    validate_wandb_endpoint()
    # Endpoint format is checked here; this is not an authentication claim.
    report=dict(updated_at=time.time(),checked_jobs=len(selected),issues=issues,
        publication_gate_issues=gates,artifact_isolation_issues=artifacts,supervisors=supervisors,
        limitations=['No GPU model smoke while production training owns GPUs',
                     'W&B authentication not checked by this preflight',
                     'Future checkpoint payloads do not yet exist'])
    atomic_write(Path(cfg['state_dir'])/'queue-preflight.json',report)
    print(json.dumps(dict(checked_jobs=len(selected),issue_jobs=len(issues),
        publication_gates=len(gates),artifact_issues=len(artifacts),supervisors=len(supervisors))))
    if issues or gates or artifacts:raise SystemExit(1)


if __name__=='__main__':main()
