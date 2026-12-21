import hashlib
from pathlib import Path

import pytest

from eval_scheduler.checkpoint_repairs import seed_cache,build_repair_plan
from eval_scheduler.model import Action,Job,JobStatus
from training_suspend.protocol import atomic_write,read_json


def test_repair_cache_maps_model_namespace_and_preserves_later_progress(tmp_path):
    export=tmp_path/'export';export.mkdir();identity=export/'scheduler_export_source.json'
    atomic_write(identity,dict(checkpoint_tag='step_5'))
    snapshot=tmp_path/'snapshot'/'multi-model-outputs.json';atomic_write(snapshot,{'a':{'sequence':'old'}})
    log=tmp_path/'log';receipt=tmp_path/'receipt.json'
    atomic_write(receipt,dict(ckpt_path='/checkpoint',ckpt_tag='step_5',dataset='multi',log_dir=str(log),
        snapshot=str(snapshot),cache_sha256=hashlib.sha256(snapshot.read_bytes()).hexdigest(),
        export_receipt_sha256=hashlib.sha256(identity.read_bytes()).hexdigest()))
    job=Job('repair',Action.EVAL_EUROEVAL,'test','multi',log_dir=str(log),metadata=dict(
        ckpt_path='/checkpoint',ckpt_tag='step_5',hrm_hf_export_dir=str(export),repair_cache_receipt=str(receipt)))
    seed_cache(job,'new-gpu-model')
    target=log/'cache/model_cache/new-gpu-model'/snapshot.name
    current=read_json(target);current['b']={'sequence':'new'};atomic_write(target,current)
    seed_cache(job,'new-gpu-model');assert read_json(target)==current
    with pytest.raises(RuntimeError,match='identity mismatch'):
        seed_cache(job.with_updates(metadata={**job.metadata,'ckpt_tag':'step_10'}),'new-gpu-model')
    atomic_write(identity,dict(checkpoint_tag='different'))
    with pytest.raises(RuntimeError,match='export identity'):seed_cache(job,'new-gpu-model')


def plan():
    md=dict(ckpt_path='/ckpt',ckpt_tag='step_5',external_model='test')
    return [Job('old',Action.EVAL_EUROEVAL,'test','multi',status=JobStatus.FAILED,metadata=md),
        Job('publish',Action.MERGE_EUROEVAL,'test','pub',deps=('old',),metadata=md),
        Job('boundary',Action.TRAIN_UNTIL_STEP,'test','train',deps=('old',),deps_mode='terminal',status=JobStatus.RUNNING,
            metadata=dict(ckpt_path='/ckpt',stop_after_step=10,cooperative_training={'control_root':'/control'})),
        Job('wait',Action.WAIT_CHECKPOINT,'test','wait',deps=('boundary',),metadata={**md,'ckpt_tag':'step_10'}),
        Job('eval',Action.EVAL_DFM,'test','eval',deps=('wait',),metadata={**md,'ckpt_tag':'step_10'}),
        Job('next',Action.TRAIN_UNTIL_STEP,'test','next',deps=('eval',),deps_mode='terminal')]


def test_repair_is_new_attempt_with_terminal_training_order_and_successful_publication():
    original=plan();candidate,repairs=build_repair_plan(original,['old'],boundary_job='boundary',
        next_training_job='next',receipts={'old':'/receipt'})
    jobs={j.job_id:j for j in candidate};new=repairs[0]
    assert jobs['old'].status==JobStatus.FAILED and jobs['boundary']==original[2]
    assert new.metadata['ckpt_tag']=='step_5' and new.metadata['evaluation_window']['ckpt_tag']=='step_10'
    assert jobs['wait'].deps==('boundary',new.job_id) and jobs['wait'].deps_mode=='terminal'
    assert jobs['publish'].deps==(new.job_id,) and jobs['publish'].deps_mode=='success'
    assert new.job_id in jobs['next'].deps
    with pytest.raises(ValueError,match='already exists'):
        build_repair_plan(candidate,['old'],boundary_job='boundary',next_training_job='next',receipts={'old':'/receipt'})


def test_completed_job_cannot_be_replayed():
    original=plan();original[0]=original[0].with_updates(status=JobStatus.DONE)
    with pytest.raises(ValueError,match='failed EuroEval'):
        build_repair_plan(original,['old'],boundary_job='boundary',next_training_job='next',receipts={'old':'/receipt'})
