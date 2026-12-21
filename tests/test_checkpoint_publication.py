import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from scripts.publish_checkpoint_metrics import assemble,publish
from eval_scheduler.model import Job,Action
from eval_scheduler.runtime import run_average
from eval_scheduler.publication_retry import publication_key


def fixture(tmp_path):
    checkpoint=tmp_path/'checkpoint';checkpoint.mkdir()
    (checkpoint/'checkpoint_state_step_10.json').write_text(json.dumps({'step':10,'tag':'step_10'}))
    p=tmp_path/'step_10';p.mkdir();f=p/'merged_metrics.json'
    f.write_text(json.dumps({'epoch':.5,'step':10,'metrics':{'eval/Test/acc':.75}}))
    return dict(project='p',run_id='r',run_name='run',ckpt_path=str(checkpoint),ckpt_tag='step_10',epoch=.5,
                inputs=[dict(job_id='merge',path=str(f),kind='merge')])


def test_reject_wrong_checkpoint_missing_or_conflicting_artifacts(tmp_path):
    m=fixture(tmp_path);r=assemble(m);assert r['row']['eval/Test/acc']==.75
    f=Path(m['inputs'][0]['path']);f.write_text(json.dumps({'epoch':.5,'step':9,'metrics':{'eval/Test/acc':.75}}))
    with pytest.raises(ValueError,match='step'):assemble(m)
    f.unlink()
    with pytest.raises(FileNotFoundError):assemble(m)


def test_conflicting_metric_and_nonfinite_rejected(tmp_path):
    m=fixture(tmp_path);f=Path(m['inputs'][0]['path']);second=f.with_name('other.json')
    second.write_text(json.dumps({'epoch':.5,'step':10,'metrics':{'eval/Test/acc':.5}}))
    m['inputs'].append(dict(job_id='other',path=str(second),kind='merge'))
    with pytest.raises(ValueError,match='Conflicting'):assemble(m)
    second.write_text(json.dumps({'epoch':.5,'step':10,'metrics':{'eval/Test/acc':float('nan')}}))
    with pytest.raises(ValueError,match='Non-finite'):assemble(m)


def test_single_atomic_publish_registration_suffix_and_retry(tmp_path,monkeypatch):
    import contextlib
    import scripts.wandb_writer_lock as lock
    monkeypatch.setattr(lock,'wandb_writer_lock',lambda _:contextlib.nullcontext())
    m=fixture(tmp_path);p=assemble(m);events=[];summary={}
    run=SimpleNamespace(summary=summary,finish=lambda:events.append(('finish',)))
    wandb=SimpleNamespace(init=lambda **kw:run,define_metric=lambda *a,**kw:events.append(('define',a,kw)),log=lambda row,**kw:events.append(('log',row,kw)))
    assert publish(p,m,wandb)=='published'
    assert len([x for x in events if x[0]=='log'])==1
    assert summary['eval/Test/acc/epoch_0p5']==.75
    assert any(x[0]=='define' and x[1]==('eval/Test/acc',) and x[2]['step_metric']=='eval/epoch' for x in events)
    assert publish(p,m,wandb)=='already_published'
    assert len([x for x in events if x[0]=='log'])==1


def test_local_average_computes_without_publisher_lease(tmp_path,monkeypatch):
    import eval_scheduler.runtime as runtime
    calls=[];monkeypatch.setattr(runtime,'run_command',lambda argv,**kw:calls.append(argv) or 0)
    md=dict(log_wandb=False,local_publication=True,wandb_project='p',wandb_run_id='r',wandb_run_name='run',
            ckpt_tag='step_10',eval_epoch=.5,eval_step=10,log_root=str(tmp_path),dfm_log_root=str(tmp_path),euroeval_log_root=str(tmp_path))
    job=Job('average',Action.AVERAGE,'test','semantic-checkpoint-averages',log_dir=str(tmp_path),metadata=md)
    assert publication_key(job) is None
    assert run_average(job)==0 and '--dry-run' in calls[0] and '--output' in calls[0]
    publisher=job.with_updates(metadata={**md,'log_wandb':True,'checkpoint_publication_manifest':str(tmp_path/'manifest.json')})
    assert publication_key(publisher)==('p','r')
    run_average(publisher);assert 'scripts/publish_checkpoint_metrics.py' in calls[-1]


def test_manifest_must_read_declared_checkpoint_producer(tmp_path):
    from eval_scheduler.artifact_flow import check_artifact_flow, changed_contracts
    m=fixture(tmp_path)
    source=Job('merge',Action.MERGE_EUROEVAL,'test','task',log_dir=str(tmp_path/'step_10'),
               metadata={'ckpt_path':m['ckpt_path'],'ckpt_tag':'step_10'})
    path=tmp_path/'manifest.json';path.write_text(json.dumps(m))
    publisher=Job('publish',Action.AVERAGE,'test','checkpoint-publication',deps=('merge',),
                  metadata={**source.metadata,'checkpoint_publication_manifest':str(path)})
    assert not check_artifact_flow([source,publisher],tmp_path,{'publish'})
    other=publisher.with_updates(metadata={**publisher.metadata,'checkpoint_publication_manifest':str(tmp_path/'other.json')})
    assert changed_contracts([publisher],[other])=={'publish'}
    m['inputs'][0]['path']=str(tmp_path/'other-checkpoint'/'merged_metrics.json')
    path.write_text(json.dumps(m))
    assert any('differs from producer' in e for e in check_artifact_flow([source,publisher],tmp_path,{'publish'}))
