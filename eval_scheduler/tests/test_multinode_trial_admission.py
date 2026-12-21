import json
from types import SimpleNamespace
import pytest
from eval_scheduler.multinode_training import require_admission


def test_scoped_explicit_trial_does_not_claim_qualification(tmp_path):
    p=tmp_path/'authorization.json'
    auth=dict(mode='user-authorized-multinode-cuda-trial',control_root='/control',checkpoint_path='/checkpoints',stop_after_step=50000,disk_checkpoints_required=True)
    p.write_text(json.dumps(auth))
    settings=dict(control_root='/control',authorized_trial_receipt=str(p))
    require_admission(settings,SimpleNamespace(metadata=dict(ckpt_path='/checkpoints',stop_after_step=50000)))
    for checkpoint,step in [('/other',50000),('/checkpoints',50001)]:
        with pytest.raises(RuntimeError):require_admission(settings,SimpleNamespace(metadata=dict(ckpt_path=checkpoint,stop_after_step=step)))
    auth['disk_checkpoints_required']=False;p.write_text(json.dumps(auth))
    with pytest.raises(RuntimeError):require_admission(settings,SimpleNamespace(metadata=dict(ckpt_path='/checkpoints',stop_after_step=50000)))


def test_default_still_requires_full_size_receipt(tmp_path):
    p=tmp_path/'result.json';p.write_text(json.dumps(dict(passed=True,scope='tiny')))
    with pytest.raises(RuntimeError):require_admission(dict(qualified_receipt=str(p)),SimpleNamespace(metadata={}))
    p.write_text(json.dumps(dict(passed=True,scope='XXL-wide-full-state')))
    require_admission(dict(qualified_receipt=str(p)),SimpleNamespace(metadata={}))
