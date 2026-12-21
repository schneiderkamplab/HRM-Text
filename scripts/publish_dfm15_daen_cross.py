"""Atomically insert verified DFM15-daen run after the complete Sandwich epoch 2."""
import hashlib,json,sqlite3
from scripts.prepare_dfm15_daen_cross import ROOT,DB,OUT,PREFIX,TRAIN,prepare,definitions_digest
from eval_scheduler.model import read_plan,JobStatus,Action
from eval_scheduler.store import SQLiteJobStore,_definition,_job,_validate_graph
from eval_scheduler.progress_policy import normalize_jobs
from eval_scheduler.preflight import check_artifact_isolation
from eval_scheduler.artifact_flow import check_artifact_flow

def publish():
    report=prepare()
    assert not report['errors'] and not report['collisions'] and not report['artifact_flow']
    validation=json.loads((ROOT/'logs/data/dfm15-daen-three-epochs-20261124/validation.json').read_text())
    assert validation['status']=='passed' and len(validation['epochs'])==3
    additions=read_plan(OUT/'additions.tsv');successor,=read_plan(OUT/'successor.tsv')
    assert hashlib.sha256((OUT/'training.yaml').read_bytes()).hexdigest()==report['config_sha256']
    with sqlite3.connect(DB) as src,sqlite3.connect(OUT/'before-publication.sqlite') as dest:src.backup(dest)
    store=SQLiteJobStore(DB)
    with store._transaction(write=True) as db:
        assert not db.execute('SELECT locked FROM administration WHERE singleton=1').fetchone()[0]
        old=db.execute('SELECT * FROM jobs WHERE job_id=?',(successor.job_id,)).fetchone();prior=_job(old)
        # Expensive path audits ran immediately before this transaction. Fence
        # their snapshot by comparing every definition, without holding the
        # scheduler's write lock during filesystem traversal.
        assert definitions_digest(db.execute('SELECT job_id,definition FROM jobs ORDER BY job_id'))==report['original_definitions_sha256'],'Live definitions changed; prepare again'
        assert prior.status==JobStatus.PENDING
        assert all(d.startswith('sandwich-e2-dfm11-epoch_2-') for d in prior.deps)
        revised=prior.with_updates(deps=successor.deps,deps_mode=successor.deps_mode)
        assert _definition(revised)==_definition(successor),'Successor changed during preparation'
        active_before=dict(db.execute('SELECT job_id,token FROM jobs WHERE token IS NOT NULL'))
        normalized={j.job_id:j for j in additions+[revised]}
        position=db.execute('SELECT max(position)+1 FROM jobs').fetchone()[0]
        for offset,j in enumerate(additions):
            j=normalized[j.job_id]
            db.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?)',(j.job_id,position+offset,_definition(j),j.deps_mode,int(j.action==Action.EVAL_EUROEVAL and j.name.startswith('valeu-')),'pending',0,j.log_dir,None))
            db.executemany('INSERT INTO dependencies VALUES (?,?)',[(j.job_id,d) for d in j.deps])
        store._write_definition(db,normalized[successor.job_id],old['position'])
        active_after=dict(db.execute('SELECT job_id,token FROM jobs WHERE token IS NOT NULL'))
        assert active_before==active_after
    actual={j.job_id:j for j in store.load_jobs()}
    assert all(actual[j.job_id].status==JobStatus.PENDING for j in additions)
    assert actual[successor.job_id].deps==normalized[successor.job_id].deps
    assert not store.get_admin_lock()
    receipt=dict(published=True,node='DFM',rows=len(additions),predecessor=report['predecessor'],successor=successor.job_id,
        config_sha256=report['config_sha256'],active_claims_preserved=len(active_before),boundaries=report['boundaries'],total_steps_estimate=report['total_steps_estimate'])
    (OUT/'publication.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt),flush=True)
if __name__=='__main__':publish()
