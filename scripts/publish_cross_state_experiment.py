"""Publish only the prepared additions and pending successor, under one transaction."""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from eval_scheduler.model import read_plan,Action,JobStatus
from eval_scheduler.store import SQLiteJobStore,_definition,_job,_validate_graph
from eval_scheduler.progress_policy import normalize_jobs
from eval_scheduler.preflight import check_job,check_dfm_task_sources,check_artifact_isolation

def publish(database,prepared):
    report=json.loads((prepared/'preflight.json').read_text())
    assert not report['errors'] and not report['collisions']
    config=ROOT/'logs/training/B_cross_state_prefix_target_dfm11/resolved-config.yaml'
    assert hashlib.sha256(config.read_bytes()).hexdigest()==report['config_sha256']
    qualification=ROOT/'logs/analysis/cross-state-injection-20261122'
    for p in [qualification/'native-qualification/result.json',prepared/'hf-serving-qualification.json',prepared/'tokenizer-preflight.json']:
        assert json.loads(p.read_text())['status']=='passed',p
    serving=json.loads((prepared/'hf-serving-qualification.json').read_text())
    assert serving['native_hf_parity'] and serving['vllm_prefill_decode_parity'] and serving['deployed_adapter_verified']
    additions=read_plan(prepared/'additions.tsv');successor,=read_plan(prepared/'successor.tsv')
    assert all(j.metadata.get('persistent_server_backend')=='vllm' for j in additions)
    assert any(j.action==Action.EXPORT_HF for j in additions)
    assert len(additions)==report['rows'] and all(j.status==JobStatus.PENDING for j in additions)
    errors={j.job_id:issues for j in additions if (issues:=check_job(j,ROOT)+check_dfm_task_sources(j,ROOT))}
    if errors:raise ValueError(errors)
    store=SQLiteJobStore(database)
    # BEGIN IMMEDIATE itself fences claims. No persistent administrative lock
    # is left behind if validation fails or this process crashes.
    with store._transaction(write=True) as db:
        if db.execute('SELECT locked FROM administration WHERE singleton=1').fetchone()[0]:raise ValueError('Existing administrative lock')
        rows=store._rows(db);original={r['job_id']:r for r in rows}
        old=original[successor.job_id]
        if old['status']!='pending':raise ValueError('Successor already claimed')
        previous=_job(old)
        if not any(d.startswith('bprefixfull-dfm11-epoch_1-') for d in previous.deps):raise ValueError('Insertion slot changed')
        if any(j.job_id in original for j in additions):raise ValueError('Already inserted')
        # Only dependency edits are permitted on the existing successor.
        revised=previous.with_updates(deps=successor.deps,deps_mode=successor.deps_mode)
        if _definition(revised)!=_definition(successor):raise ValueError('Successor definition changed since preparation')
        candidate=normalize_jobs([_job(r) for r in rows if r['job_id']!=successor.job_id]+additions+[revised])
        _validate_graph(candidate)
        collisions=check_artifact_isolation(candidate,ROOT)
        if collisions:raise ValueError(collisions)
        normalized={j.job_id:j for j in candidate}
        for jid,r in original.items():
            if jid!=successor.job_id and _definition(normalized[jid])!=_definition(_job(r)):
                raise ValueError('Unrelated row needs policy normalization: '+jid)
        position=max(r['position'] for r in rows)+1
        for offset,job in enumerate(additions):
            job=normalized[job.job_id]
            db.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?)',(job.job_id,position+offset,_definition(job),job.deps_mode,int(job.action==Action.EVAL_EUROEVAL and job.name.startswith('valeu-')),'pending',0,job.log_dir,None))
        for job in additions:
            db.executemany('INSERT INTO dependencies VALUES (?,?)',[(job.job_id,d) for d in normalized[job.job_id].deps])
        store._write_definition(db,normalized[successor.job_id],old['position'])
        receipt=dict(published=True,rows=len(additions),successor=successor.job_id,config_sha256=report['config_sha256'],predecessor=report['predecessor'],nested_input_errors=errors)
    actual={j.job_id:j for j in store.load_jobs()}
    assert all(actual[j.job_id].status==JobStatus.PENDING for j in additions)
    assert actual[successor.job_id].deps==normalized[successor.job_id].deps and not store.get_admin_lock()
    (prepared/'publication.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('database',type=Path);p.add_argument('prepared',type=Path);a=p.parse_args();publish(a.database,a.prepared)
