import os

import pytest

from eval_scheduler.phase_progress import export_progress,export_counters
from eval_scheduler.watchdog import advance,DEFAULTS


def test_export_output_growth_and_completed_stages_are_progress(tmp_path,monkeypatch):
    owner=tmp_path/'owner';output=tmp_path/'model.tmp.123';output.mkdir()
    monkeypatch.setenv('HRM_EVAL_OWNER_DIR',str(owner))
    export_progress('checkpoint_loaded',3,output)
    counters=export_counters(owner,tmp_path/'model')
    state=advance({},dict(phase='export',counters=counters),0,DEFAULTS)
    export_progress('checkpoint_loaded',3,output)
    unchanged=export_counters(owner,tmp_path/'model')
    assert unchanged==counters  # Receipt timestamps are not progress.
    state=advance(state,dict(phase='export',counters=unchanged),60,DEFAULTS)
    assert state['last_useful_progress']==0
    weights=output/'model.safetensors';weights.write_bytes(b'first')
    state=advance(state,dict(phase='export',counters=export_counters(owner,tmp_path/'model')),120,DEFAULTS)
    with weights.open('ab') as stream:stream.write(b'more')
    state=advance(state,dict(phase='export',counters=export_counters(owner,tmp_path/'model')),180,DEFAULTS)
    assert state['last_useful_progress']==180
    os.utime(weights,None)
    state=advance(state,dict(phase='export',counters=export_counters(owner,tmp_path/'model')),240,DEFAULTS)
    assert state['last_useful_progress']==180
    export_progress('weights_validated',5,output)
    state=advance(state,dict(phase='export',counters=export_counters(owner,tmp_path/'model')),300,DEFAULTS)
    assert state['last_useful_progress']==300


def test_export_receipt_cannot_select_unrelated_files(tmp_path,monkeypatch):
    owner=tmp_path/'owner';monkeypatch.setenv('HRM_EVAL_OWNER_DIR',str(owner))
    export_progress('configuration_loaded',1,tmp_path/'other.tmp.123')
    with pytest.raises(RuntimeError,match='identity'):export_counters(owner,tmp_path/'model')
