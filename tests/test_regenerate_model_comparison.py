import importlib.util
import json
from pathlib import Path
import sqlite3

spec=importlib.util.spec_from_file_location('comparison',Path(__file__).parents[1]/'scripts/regenerate_model_comparison.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


def metrics(step):
    return {**m.COUNTS,m.HEAD+'train_step':step,m.SUITE+'train_step':step,
            **{(m.HEAD if i<4 else m.SUITE)+k:.5 for i,k in enumerate(m.COLUMNS)}}


def test_reject_mixed_checkpoint_missing_counts_and_nonfinite():
    valid=metrics(300000)
    assert m.complete_metrics(valid,300000)
    assert not m.complete_metrics({**valid,m.SUITE+'train_step':250000},300000)
    assert not m.complete_metrics({**valid,m.HEAD+'danish/count':16},300000)
    assert not m.complete_metrics({**valid,m.HEAD+'overall':float('nan')},300000)
    assert not m.complete_metrics({**valid,m.HEAD+'overall':True},300000)


def fixture(tmp_path,status='done'):
    run=next(iter(m.MODELS));log=tmp_path/'avg';log.mkdir()
    wandb=tmp_path/'wandb-run';wandb.mkdir();history=wandb/f'run-{run}.wandb';history.write_bytes(b'initial')
    (log/'average.log').write_text(f'wandb: Run data is saved locally in {wandb}\n')
    md={'wandb_run_id':run,'ckpt_tag':'step_400000','ckpt_path':str(tmp_path)}
    (tmp_path/'checkpoint_state_step_400000.json').write_text(json.dumps({'step':400000}))
    db=tmp_path/'jobs.sqlite';c=sqlite3.connect(db)
    c.execute('create table jobs(job_id text,status text,definition text,log_dir text)')
    c.execute('insert into jobs values(?,?,?,?)',('avg400',status,json.dumps({'name':'semantic-checkpoint-averages','metadata_json':json.dumps(md)}),str(log)))
    c.commit();c.close()
    return db,history


def test_new_checkpoint_discovery_and_cache_invalidation(tmp_path,monkeypatch):
    db,history=fixture(tmp_path);calls=[]
    def scan(p,s):
        calls.append(p);return metrics(s)
    monkeypatch.setattr(m,'history_metrics',scan)
    cache=tmp_path/'cache.json'
    first=m.collect(tmp_path,db,cache)
    assert first['rows'][0]['step']==400000 and first['history_scans']==1
    second=m.collect(tmp_path,db,cache)
    assert len(calls)==1 and second['cache_hits']==1
    history.write_bytes(b'changed file size')
    third=m.collect(tmp_path,db,cache)
    assert len(calls)==2 and third['history_scans']==1
    c=sqlite3.connect(db);c.execute("update jobs set status='pending'");c.commit();c.close()
    pending=m.collect(tmp_path,db,cache)
    assert not pending['rows'] and pending['evaluations'][0]['checkpoint_saved']
    report={'generated_at':'now','nodes':[{'node':'DFM',**pending}],'rows':[]}
    assert 'Missing results: Mini-Helpful step_400000' in m.markdown(report)


def test_no_complete_record_not_promoted(tmp_path,monkeypatch):
    db,_=fixture(tmp_path)
    monkeypatch.setattr(m,'history_metrics',lambda *_:None)
    result=m.collect(tmp_path,db,tmp_path/'cache.json')
    assert not result['rows'] and result['warnings']


def test_recent_selection_retains_epoch_and_protocols():
    live=[{'model':'Micro','step':s,'tag':tag,'job_id':str(s)} for s,tag in [(10,'epoch_1'),(20,'step_20'),(30,'step_30')]]
    baseline=[{'model':'paper reference','protocol':'historical_paper'}]
    assert m.select_rows(live,baseline,1)==[live[0],live[2],baseline[0]]


def test_remote_failure_is_explicit_and_returns_nonzero(tmp_path,monkeypatch):
    monkeypatch.setattr(m,'collect',lambda *_:{'rows':[],'training':{},'evaluations':[],'warnings':[]})
    def fail(*a,**k):
        raise m.subprocess.TimeoutExpired('ssh',1)
    monkeypatch.setattr(m.subprocess,'run',fail)
    baseline=tmp_path/'baseline.json';baseline.write_text('{"rows": []}')
    out=tmp_path/'output'
    assert m.main(['--root',str(tmp_path),'--baselines',str(baseline),'--output-dir',str(out)])==1
    assert 'Mimir: unavailable' in (out/'comparison.md').read_text()
    assert json.loads((out/'comparison.json').read_text())['nodes'][1]['error']


def test_paper_subset_uses_exact_checkpoint_and_never_old_danish(tmp_path):
    run = tmp_path/'run'; (run/'files').mkdir(parents=True)
    summary = {k+'/epoch_1p0':.6 for k in [
        'eval/BoolQ/acc','eval/Winogrande/acc','eval/HellaSwag/acc',
        'eval/MMLU/acc','eval/ARC/acc','eval/DROP/f1','dfm_eval/govreport/rouge1/mean',
        'eval/GSM8k/acc','eval/MATH/acc','dfm_eval/humaneval/verify_sanitized/accuracy']}
    (run/'files/wandb-summary.json').write_text(json.dumps(summary))
    old=tmp_path/'logs/analysis/micro300k-paper-danish-test';old.mkdir(parents=True)
    (old/'result.json').write_text(json.dumps({'checkpoint':300000,'original_paper_metric_mean':99}))
    current=m.paper_subset(tmp_path,{'step':400000,'epoch':1.0,'source':str(run/'run.wandb')})
    assert current['step']==400000 and '400,000' in current['model']
    assert abs(current['english']-60)<1e-9 and abs(current['math_code']-60)<1e-9
    assert current['danish'] is None and current['missing']
    # Advancing the checkpoint cannot reuse the old epoch's otherwise valid data.
    newer=m.paper_subset(tmp_path,{'step':450000,'epoch':1.1,'source':str(run/'run.wandb')})
    assert newer['english'] is None and newer['math_code'] is None


def test_local_aggregate_is_visible_without_wandb_publication(tmp_path,monkeypatch):
    db,history=fixture(tmp_path);(tmp_path/'avg/average.log').unlink()
    values={**metrics(400000),m.HEAD+'epoch':1.0}
    p=tmp_path/'avg/local_metrics.json';p.write_text(json.dumps({'step':400000,'epoch':1.0,'row':values,'raw_metrics':{}}))
    result=m.collect(tmp_path,db,tmp_path/'cache.json')
    assert result['rows'][0]['source']==str(p)
    assert result['rows'][0]['overall']==50 and result['history_scans']==0
