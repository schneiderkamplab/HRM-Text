from pathlib import Path
import pytest
from eval_scheduler.model import Job,Action as A,JobStatus,write_plan
from eval_scheduler.artifact_flow import check_artifact_flow
from eval_scheduler.store import SQLiteJobStore


def pair(tmp_path,action=A.EVAL_DFM_IFEVAL):
    metadata=dict(ckpt_path=str(tmp_path/'checkpoint'),ckpt_tag='step_100000',
                  dfm_log_root=str(tmp_path/'results'),shards=1)
    name='ifeval-da' if action==A.EVAL_DFM_IFEVAL else 'task'
    path=tmp_path/'results'/'ifeval_shard_0'/'step_100000'
    infer=Job('inference',action,'eval',name,shard=0,shards=1,log_dir=str(path),metadata=metadata)
    export=Job('export',A.EXPORT_DFM_RESULTS,'post',name,shard=0,shards=1,deps=('inference',),log_dir=str(path),metadata=metadata)
    merge=Job('merge',A.MERGE_IFEVAL,'post',name,deps=('export',),metadata=metadata)
    avg=Job('average',A.AVERAGE,'post','all',deps=('merge',),metadata=metadata)
    return [infer,export,merge,avg]


def test_valid_edges_do_not_require_future_files(tmp_path):
    assert check_artifact_flow(pair(tmp_path),tmp_path)==[]


def test_split_producer_consumer_directory_rejected_even_if_files_exist(tmp_path):
    jobs=pair(tmp_path);wrong=tmp_path/'old';wrong.mkdir();(wrong/'dfm-export-context.json').write_text('{}')
    jobs[1]=jobs[1].with_updates(log_dir=str(wrong))
    assert any('but producer inference writes' in e for e in check_artifact_flow(jobs,tmp_path))


def test_stale_nested_checkpoint_suffix_rejected(tmp_path):
    jobs=pair(tmp_path)
    for i in [0,1]:jobs[i]=jobs[i].with_updates(log_dir=jobs[i].log_dir.replace('step_100000','step_50000'))
    assert any('expects' in e and 'step_100000' in e for e in check_artifact_flow(jobs,tmp_path))


def test_missing_shard_rejected(tmp_path):
    jobs=pair(tmp_path);jobs[2]=jobs[2].with_updates(metadata=dict(jobs[2].metadata,shards=2))
    assert any('exactly shards' in e for e in check_artifact_flow(jobs,tmp_path))


def test_average_must_include_all_contributing_roots_through_chained_average(tmp_path):
    jobs=pair(tmp_path)
    chained=Job('chained',A.AVERAGE,'post','all',deps=('average',),metadata=dict(jobs[-1].metadata,dfm_log_root=str(tmp_path/'other')))
    assert any('contributing metric' in e for e in check_artifact_flow(jobs+[chained],tmp_path))
    chained=chained.with_updates(metadata=dict(chained.metadata,additional_dfm_roots=[jobs[-1].metadata['dfm_log_root']]))
    assert not check_artifact_flow(jobs+[chained],tmp_path)


def test_foreign_checkpoint_is_not_accepted_at_existing_path(tmp_path):
    jobs=pair(tmp_path);jobs[0]=jobs[0].with_updates(metadata=dict(jobs[0].metadata,ckpt_path=str(tmp_path/'other-model')))
    assert any('checkpoint identity' in e for e in check_artifact_flow(jobs,tmp_path))


def test_metric_output_collision_detected(tmp_path):
    jobs=pair(tmp_path);foreign=jobs[2].with_updates(job_id='foreign',metadata=dict(jobs[2].metadata,ckpt_path=str(tmp_path/'foreign')))
    assert any('metric output collides' in e for e in check_artifact_flow(jobs+[foreign],tmp_path))


def test_path_edit_is_transactionally_rejected_and_status_updates_still_work(tmp_path):
    s=SQLiteJobStore(tmp_path/'jobs.sqlite');jobs=pair(tmp_path);s.import_jobs(jobs)
    with pytest.raises(ValueError,match='artifact flow'):
        s.update_jobs({'inference':dict(log_dir=str(tmp_path/'wrong'))})
    assert s.load_jobs()[0].log_dir==jobs[0].log_dir
    s.update_jobs({'inference':dict(status=JobStatus.DONE)})
    assert s.load_jobs()[0].status==JobStatus.DONE


def test_new_invalid_import_and_tsv_are_rejected(tmp_path):
    jobs=pair(tmp_path);jobs[1]=jobs[1].with_updates(log_dir=str(tmp_path/'wrong'))
    with pytest.raises(ValueError,match='artifact flow'):SQLiteJobStore(tmp_path/'jobs.sqlite').import_jobs(jobs)
    with pytest.raises(ValueError,match='artifact flow'):write_plan(tmp_path/'plan.tsv',jobs)
    assert not (tmp_path/'plan.tsv').exists()


def test_import_validates_effective_preserved_log_dir(tmp_path):
    s=SQLiteJobStore(tmp_path/'jobs.sqlite');jobs=pair(tmp_path);s.import_jobs(jobs)
    # Import keeps runtime log_dir. A cloned root cannot silently redirect only
    # merge consumers while leaving the persisted inference directory behind.
    moved=[j.with_updates(log_dir=str(tmp_path/'new') if j.log_dir else '',metadata=dict(j.metadata,dfm_log_root=str(tmp_path/'new'))) for j in jobs]
    with pytest.raises(ValueError,match='artifact flow'):s.import_jobs(moved,preserve_runtime=True)
    assert s.load_jobs()[0].metadata==jobs[0].metadata


def test_only_changed_contracts_and_publication_descendants_are_checked(tmp_path):
    jobs=pair(tmp_path);jobs[1]=jobs[1].with_updates(log_dir=str(tmp_path/'legacy-wrong'))
    assert check_artifact_flow(jobs,tmp_path,changed_ids=set())==[]
    assert check_artifact_flow(jobs,tmp_path,changed_ids={'inference'})


def test_legacy_snapshot_does_not_revalidate_or_mutate_contracts(tmp_path):
    import json
    from eval_scheduler.model import read_plan
    store = SQLiteJobStore(tmp_path / 'jobs.sqlite')
    jobs = pair(tmp_path)
    store.import_jobs(jobs)
    # Simulate a historical database predating artifact-flow enforcement.
    import sqlite3
    with sqlite3.connect(store.path) as db:
        row = db.execute("SELECT definition FROM jobs WHERE job_id='average'").fetchone()
        definition = json.loads(row[0])
        metadata = json.loads(definition['metadata_json'])
        metadata['dfm_log_root'] = str(tmp_path / 'legacy-wrong-root')
        definition['metadata_json'] = json.dumps(metadata)
        db.execute("UPDATE jobs SET definition=? WHERE job_id='average'", (json.dumps(definition),))
    before = store.load_jobs()
    assert check_artifact_flow(before, tmp_path)
    output = tmp_path / 'plan.snapshot.tsv'
    store.export_tsv(output)
    assert read_plan(output) == before
    assert store.load_jobs() == before
    # Snapshot exemption does not weaken new-plan validation.
    with pytest.raises(ValueError, match='artifact flow'):
        write_plan(tmp_path / 'new-plan.tsv', before)
