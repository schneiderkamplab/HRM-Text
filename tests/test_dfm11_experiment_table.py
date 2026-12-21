import importlib.util
import json
from pathlib import Path

spec=importlib.util.spec_from_file_location('experiment_table',Path(__file__).parents[1]/'scripts/dfm11_experiment_table.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def row(position,status='pending',deps='',held=False):
 return {'position':position,'status':status,'definition':{'deps':deps,'metadata_json':json.dumps({'user_training_pause':held})}}

def test_order_honors_dependencies_and_holds():
 jobs={'later-step_50000-train':row(0,deps='first-epoch_1-eval-average'),
       'held-step_50000-train':row(1,held=True),
       'first-epoch_1-train':row(2,status='running')}
 assert m.schedule_order(jobs)==['first','later']

def test_recovery_receipts_use_action_not_job_name(tmp_path):
 import sqlite3
 db=tmp_path/'jobs.sqlite';c=sqlite3.connect(db)
 c.execute('create table jobs(job_id,position,status,definition,log_dir)')
 run=tmp_path/'wandb/run-test/files';run.mkdir(parents=True)
 (run/'wandb-summary.json').write_text(json.dumps({'headline_avg_v3/train_step':150000,'headline_avg_v3/overall':0.26}))
 logs=tmp_path/'logs';logs.mkdir();(logs/'publish.log').write_text('wandb/run-test/files')
 d={'action':'average','name':'publish','metadata_json':json.dumps({'atomic_v3_averages':True,'average_scope':'all','eval_step':150000,'wandb_run_id':'B'})}
 c.execute('insert into jobs values(?,?,?,?,?)',('recover-123',0,'done',json.dumps(d),str(logs)));c.commit()
 result=m.remote_snapshot(db,tmp_path)
 assert result['scores']['B']['150000']['value']==0.26
