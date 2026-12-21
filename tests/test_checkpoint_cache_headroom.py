"""Checkpoint collectives need room outside PyTorch's activation cache."""
from contextlib import nullcontext
from types import SimpleNamespace
import pytest
import pretrain


@pytest.mark.parametrize('cuda',[True,False])
def test_release_unused_cuda_memory_before_checkpoint_collectives(monkeypatch,cuda):
    events=[]
    monkeypatch.setattr(pretrain.torch.cuda,'is_available',lambda:cuda)
    monkeypatch.setattr(pretrain.torch.cuda,'synchronize',lambda:events.append('synchronize'))
    monkeypatch.setattr(pretrain.torch.cuda,'empty_cache',lambda:events.append('release'))
    monkeypatch.setattr('training_suspend.checkpoint_diagnostics.phase',lambda *a,**k:nullcontext())
    monkeypatch.setattr(pretrain.dist,'is_available',lambda:True)
    monkeypatch.setattr(pretrain.dist,'is_initialized',lambda:True)
    monkeypatch.setattr(pretrain.dist,'barrier',lambda:events.append('barrier'))
    state=SimpleNamespace(step=5,carry=None)
    def save(config,actual,tag):
        assert actual is state and tag=='ephemeral_step_5'
        assert events==(['synchronize','release'] if cuda else [])
        events.append('save')
    monkeypatch.setattr(pretrain,'save_sharded_train_state',save)
    monkeypatch.setattr(pretrain,'save_checkpoint_metadata',lambda *a,**k:events.append('metadata'))
    pretrain.save_train_checkpoint(SimpleNamespace(checkpoint_path='/unused',checkpoint_format='sharded'),state,'ephemeral_step_5',1,5,0)
    assert events==(['synchronize','release'] if cuda else [])+['save','barrier','metadata']
