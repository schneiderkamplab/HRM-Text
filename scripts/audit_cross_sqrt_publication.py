import json,sys
from pathlib import Path
ROOT=Path.cwd();sys.path.insert(0,str(ROOT))
from eval_scheduler.store import SQLiteJobStore,_job
from eval_scheduler.preflight import check_artifact_isolation,check_job
from eval_scheduler.artifact_flow import check_artifact_flow
from eval_scheduler.model import write_plan,Action
from training_suspend.protocol import atomic_write
remote='/work/mimir/' in str(ROOT);out=ROOT/'logs/repairs'/('mimir-cross-sqrt-20261126' if remote else 'dfm-cross-sqrt-fullbp-20261126');r=json.load(open(out/'preflight.json'));store=SQLiteJobStore(Path(r['database']))
with store._transaction() as db:alljobs=list(map(_job,store._rows(db)))
new=[j for j in alljobs if j.job_id.startswith(r['prefix']+'-')];changed=[j for j in new if '-step_500000-' in j.job_id or '-step_550000-train' in j.job_id]
errors={j.job_id:v for j in changed if (v:=check_job(j,ROOT))}
flow=check_artifact_flow(alljobs,ROOT,{j.job_id for j in new});collisions=check_artifact_isolation(alljobs,ROOT)
assert not errors and not flow and not collisions,(len(errors),len(flow),len(collisions))
write_plan(out/'additions.final.tsv',new)
atomic_write(out/'final-audit.json',dict(rows=len(new),path_errors=errors,artifact_flow=flow,collisions=collisions,sequence_repair=json.load(open(out/'sequence-repair.json'))))
print('final audit passed',len(new),flush=True)
