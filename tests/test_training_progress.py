from training_suspend.progress import optimizer_step


def test_resume_does_not_reuse_pre_failure_step():
    old='191200/393732 [00:10<01:00, 3.2it/s]\n'
    resume='Resumed from /pin (sharded:ephemeral_step_191000): step=191000, start_epoch=1\n'
    assert optimizer_step(old+resume)==191000
    assert optimizer_step(old+resume+'191000/393732 [00:00<?, ?it/s]')==191000
    assert optimizer_step(old+resume+'191005/393732 [00:10<01:00, 3.2it/s]')==191005


def test_unknown_logs_do_not_establish_optimizer_progress():
    assert optimizer_step('GPU busy, checkpoint step=123, requests=50') is None
    assert optimizer_step('25/100 [00:01<00:10, 1.00it/s]')==25


def test_checkpoint_growth_and_completion_are_measured_without_scanning(tmp_path,monkeypatch):
    import json
    from pathlib import Path
    from training_suspend.progress import checkpoint_counters
    (tmp_path/'all_config.yaml').write_text('checkpoint_format: sharded\ncheckpoint_step_interval: 100\nephemeral_checkpoint_step_interval: 10\n')
    def forbidden(*_):raise AssertionError('No directory enumeration in progress probes')
    monkeypatch.setattr(Path,'iterdir',forbidden)
    first,writing=checkpoint_counters(tmp_path,19,2)
    assert writing is None and first['checkpoint_completed_step']==0
    directory=tmp_path/'fsdp2_ephemeral_step_20';directory.mkdir()
    (directory/'__0_0.distcp').write_bytes(b'chunk')
    second,writing=checkpoint_counters(tmp_path,19,2)
    assert writing=='ephemeral_step_20'
    assert second['ephemeral_step_20:rank0:bytes']>first['ephemeral_step_20:rank0:bytes']
    (directory/'__1_0.distcp').write_bytes(b'other')
    (directory/'.metadata').write_bytes(b'metadata')
    (tmp_path/'checkpoint_state_ephemeral_step_20.json').write_text(json.dumps(dict(tag='ephemeral_step_20',step=20,world_size=2)))
    third,writing=checkpoint_counters(tmp_path,19,2)
    assert writing is None and third['checkpoint_completed_step']==20


def test_checkpoint_completion_requires_all_payloads_and_matching_identity(tmp_path):
    import json
    import pytest
    from training_suspend.progress import checkpoint_counters
    (tmp_path/'all_config.yaml').write_text('checkpoint_format: sharded\nephemeral_checkpoint_step_interval: 10\n')
    directory=tmp_path/'fsdp2_ephemeral_step_20';directory.mkdir()
    (directory/'__0_0.distcp').write_bytes(b'chunk')
    (directory/'.metadata').write_bytes(b'metadata')
    state=tmp_path/'checkpoint_state_ephemeral_step_20.json'
    state.write_text(json.dumps(dict(tag='ephemeral_step_20',step=20,world_size=2)))
    assert checkpoint_counters(tmp_path,20,2)[0]['checkpoint_completed_step']==0
    state.write_text(json.dumps(dict(tag='ephemeral_step_20',step=21,world_size=2)))
    with pytest.raises(RuntimeError,match='identity'):checkpoint_counters(tmp_path,20,2)
