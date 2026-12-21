import json
import pickle
from pathlib import Path
from types import SimpleNamespace

import pytest

from eval_scheduler.model import Action,Job,JobStatus
from eval_scheduler.store import SQLiteJobStore
from eval_scheduler.deadline import select_block,enforce_deadline
from eval_scheduler.evaluation_pause import record_hold,release_hold,record_handoff
from training_suspend.protocol import atomic_write


def checkpoint(tmp_path):
    root=tmp_path/'ckpt';directory=root/'fsdp2_step_10';directory.mkdir(parents=True)
    (directory/'data').write_bytes(b'abcdefgh')
    meta=SimpleNamespace(storage_data={0:SimpleNamespace(relative_path='data',offset=0,length=8)})
    (directory/'.metadata').write_bytes(pickle.dumps(meta))
    state=root/'checkpoint_state_step_10.json';atomic_write(state,dict(step=10,tag='step_10'))
    return state


def test_exact_checkpoint_scope_and_missing_payload_guard(tmp_path):
    state=checkpoint(tmp_path);store=SQLiteJobStore(tmp_path/'db')
    md=dict(ckpt_path=str(state.parent),ckpt_tag='step_10',external_model='fake')
    jobs=[Job('this',Action.EVAL_DFM,'test','this',metadata=md),
          Job('publish',Action.REPORT,'test','publish',metadata=md),
          Job('later',Action.EVAL_DFM,'test','later',metadata={**md,'ckpt_tag':'step_20'})]
    store.import_jobs(jobs)
    pause=dict(checkpoint=str(state),step=10,ckpt_path=str(state.parent),ckpt_tag='step_10')
    assert select_block(store,pause)==['this']
    (state.parent/'fsdp2_step_10/data').write_bytes(b'bad')
    with pytest.raises(RuntimeError,match='Incomplete checkpoint'):
        select_block(store,pause)


def test_hold_ownership_cannot_release_user_or_wrong_generation(tmp_path):
    active=tmp_path/'active';active.mkdir()
    ready=dict(job_id='trainer',generation=1,step=10)
    record_hold(tmp_path,active,ready,'train10')
    assert not release_hold(tmp_path,active,{**ready,'generation':2})
    (active/'hold').write_text('user')
    assert not release_hold(tmp_path,active,ready)
    (active/'hold').unlink()
    (tmp_path/'hold').write_text('user pause')
    assert not release_hold(tmp_path,active,ready)
    with pytest.raises(RuntimeError,match='user hold'):
        record_hold(tmp_path,active,ready,'train10')
    (tmp_path/'hold').write_text('scheduler owns evaluation interval\n')
    assert release_hold(tmp_path,active,ready)
    assert not (tmp_path/'hold').exists()
    assert (tmp_path/'hold.released.json').exists()


def test_unowned_legacy_hold_is_not_released_by_age(tmp_path):
    active=tmp_path/'active';active.mkdir()
    (tmp_path/'hold').write_text('scheduler owns evaluation interval\n')
    assert not release_hold(tmp_path,active,dict(job_id='t',generation=1,step=10))
    with pytest.raises(RuntimeError,match='Unowned'):
        record_hold(tmp_path,active,dict(job_id='t',generation=1,step=10),'train')


def test_existing_hold_cannot_be_reassigned_to_another_generation(tmp_path):
    active=tmp_path/'active';active.mkdir()
    ready=dict(job_id='trainer',generation=1,step=10)
    record_hold(tmp_path,active,ready,'train10')
    record_hold(tmp_path,active,ready,'train10')
    with pytest.raises(RuntimeError,match='another handoff'):
        record_hold(tmp_path,active,{**ready,'generation':2},'train20')


def test_disk_handoff_owned_switch_never_overrides_active_user_hold(tmp_path,monkeypatch):
    from eval_scheduler import cooperative_training as training
    active=tmp_path/'active';active.mkdir()
    ready=dict(job_id='trainer',generation=1,step=10)
    atomic_write(tmp_path/'active.json',dict(control_dir=str(active)))
    atomic_write(active/'suspend_ready.json',ready)
    atomic_write(tmp_path/'disk_handoff.owner.json',ready)
    (tmp_path/'hold').write_text('Scheduled model switch; resume from disk\n')
    (active/'hold').write_text('user pause')
    class Waited(Exception):pass
    monkeypatch.setattr(training.time,'sleep',lambda _:(_ for _ in ()).throw(Waited()))
    with pytest.raises(Waited):training.disk_handoff(dict(control_root=str(tmp_path),step=10))
    assert not (tmp_path/'stop.request').exists()


def test_handoff_clock_comes_from_suspension_not_restart(tmp_path):
    state=checkpoint(tmp_path);control=tmp_path/'control';active=control/'active';active.mkdir(parents=True)
    atomic_write(control/'active.json',dict(control_dir=str(active)))
    ready=dict(job_id='trainer',generation=1,step=10,ready_at=100,checkpoint=str(state))
    atomic_write(active/'suspend_ready.json',ready)
    job=Job('train',Action.TRAIN_UNTIL_STEP,'test','train',metadata=dict(ckpt_path=str(state.parent),
        stop_after_step=10,cooperative_training=dict(control_root=str(control))))
    first=record_handoff(job)
    atomic_write(active/'suspend_ready.json',{**ready,'ready_at':1000})
    second=record_handoff(job)
    assert first['started_at']==second['started_at']==100


def test_final_epoch_handoff_uses_checkpoint_publication_clock(tmp_path):
    state=checkpoint(tmp_path);control=tmp_path/'control';control.mkdir()
    job=Job('final',Action.TRAIN_UNTIL_STEP,'test','final',metadata=dict(ckpt_path=str(state.parent),
        stop_after_step=10,completion_checkpoint_tag='step_10',cooperative_training=dict(control_root=str(control),final_boundary=True)))
    assert record_handoff(job)['started_at']==state.stat().st_mtime


def test_deadline_restart_uses_immutable_journal_clock(tmp_path):
    plan=tmp_path/'plan';plan.mkdir();control=tmp_path/'control';control.mkdir();state=tmp_path/'state'
    store=SQLiteJobStore(tmp_path/'db')
    cfg=dict(database=str(store.path),plan_dir=str(plan),state_dir=str(state),pause_seconds=3600,control_roots=[])
    config=tmp_path/'config.json';atomic_write(config,cfg)
    pause=dict(identity='pause1',started_at=100,control_root=str(control))
    operation=state/'deadlines/op';operation.mkdir(parents=True)
    atomic_write(operation/'operation.json',dict(pause=pause,database=str(store.path),phase='released'))
    result=enforce_deadline(config,{**pause,'started_at':10000},'op',now=3701)
    assert result['pause']['started_at']==100 and result['phase']=='released'
