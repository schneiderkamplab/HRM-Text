import torch
import torch.distributed.checkpoint as dcp
import pytest
from training_suspend.compare_dcp import compare


def test_native_chunks_cover_model_optimizer_and_ema(tmp_path):
    state=dict(model={'weight':torch.arange(12).reshape(3,4).float()},optim={'step':torch.tensor(7), 'param_ema':torch.arange(12).float(), 'lr':.0003})
    dcp.save(state,checkpoint_id=tmp_path/'a')
    dcp.save(state,checkpoint_id=tmp_path/'b')
    assert compare(tmp_path/'a',tmp_path/'b')['chunks']==4
    state['optim']['param_ema'][0]+=1
    dcp.save(state,checkpoint_id=tmp_path/'c')
    with pytest.raises(AssertionError,match='param_ema'):compare(tmp_path/'a',tmp_path/'c')
