"""Publish a prevalidated, isolated concat arm without altering live claims."""
import hashlib,json,time,csv
csv.field_size_limit(16*1024*1024)
from pathlib import Path
from eval_scheduler.store import SQLiteJobStore,_definition
from eval_scheduler.model import read_plan,Job,Action
from scripts.prepare_cross_sqrt_experiment import digest
from training_suspend.protocol import atomic_write
root=Path.cwd();out=root/'logs/repairs/dfm-helpful-mini-20261127';r=json.loads((out/'preflight.json').read_text());assert not any(r[k] for k in ['errors','collisions','artifact_flow'])
assert hashlib.sha256((out/'training.yaml').read_bytes()).hexdigest()==r['config_sha256']
assert '5 passed' in (out/'cpu-tests.log').read_text()
additions=read_plan(out/'additions.tsv');sand=Job.from_row(json.loads((out/'sandwich-after.json').read_text()));store=SQLiteJobStore(r['database'])
with store._transaction() as db:
 assert digest(db.execute('select job_id,definition from jobs order by job_id'))==r['original_definitions_sha256'],'Plan definitions changed since preflight'
 old=db.execute('select * from jobs where job_id=?',(sand.job_id,)).fetchone();before=dict(old);assert old['status']=='pending' and old['token'] is None
 atomic_write(out/'sandwich.before.json',before)
with store._transaction(write=True) as db:
 assert not db.execute('select locked from administration').fetchone()[0]
 assert not db.execute('select 1 from jobs where job_id like ? limit 1',(r['prefix']+'-%',)).fetchone()
 current=db.execute('select * from jobs where job_id=?',(sand.job_id,)).fetchone();assert dict(current)==before
 claims=dict(db.execute("select job_id,token from jobs where status='running'"))
 paused=db.execute("select definition,status from jobs where job_id='bxattn-sqrt-fullbp-dfm15daen-step_150000-train'").fetchone();assert paused['status']=='pending' and json.loads(json.loads(paused['definition'])['metadata_json'])['user_training_pause']
 db.execute('update jobs set definition=?,deps_mode=? where job_id=?',(_definition(sand),sand.deps_mode,sand.job_id));db.execute('delete from dependencies where job_id=?',(sand.job_id,));db.executemany('insert into dependencies values (?,?)',[(sand.job_id,d) for d in sand.deps])
 pos=db.execute('select max(position)+1 from jobs').fetchone()[0]
 for i,j in enumerate(additions):
  db.execute('insert into jobs values (?,?,?,?,?,?,?,?,?)',(j.job_id,pos+i,_definition(j),j.deps_mode,int(j.action==Action.EVAL_EUROEVAL and j.name.startswith('valeu-')),'pending',0,j.log_dir,None))
  db.executemany('insert into dependencies values (?,?)',[(j.job_id,d) for d in j.deps])
 assert dict(db.execute("select job_id,token from jobs where status='running'"))==claims
with store._transaction() as db:
 assert db.execute('select count(*) from jobs where job_id like ?',(r['prefix']+'-%',)).fetchone()[0]==len(additions)
 first=r['prefix']+'-step_50000-train';deps=[x[0] for x in db.execute('select dependency from dependencies where job_id=?',(first,))];assert len(deps)==1047 and all(x.startswith('bxattn-sqrt-fullbp-dfm15daen-step_100000-') for x in deps)
 assert set(x[0] for x in db.execute('select dependency from dependencies where job_id=?',(sand.job_id,)))==set(r['final_gpu_gate'])
atomic_write(out/'published.json',dict(time=time.time(),rows=len(additions),first=first,gate_count=len(deps),sandwich_next=sand.job_id,preserved_claims=claims,qualification_pending=False))
print('Published',len(additions),'rows; Mini-Helpful next after 100K GPU evals; Sandwich follows',flush=True)
