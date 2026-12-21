from types import SimpleNamespace
import pytest
from training_suspend.protocol import atomic_write,process_identity
from training_suspend.smoke_safety import require_dedicated_gpus


def test_offloaded_live_production_trainer_prohibits_cuda_smoke(tmp_path,monkeypatch):
    root=tmp_path/'production';root.mkdir()
    atomic_write(root/'launcher.json',{'identity':process_identity()})
    config=tmp_path/'config.json';atomic_write(config,{'control_roots':[str(root)]})
    monkeypatch.setattr('training_suspend.smoke_safety.subprocess.check_output',lambda *_ ,**__:pytest.fail('No GPU probe needed'))
    with pytest.raises(RuntimeError,match='offloaded'):
        require_dedicated_gpus([0],SimpleNamespace(memory=lambda:{}),config)


def test_other_gpu_process_is_not_safe_merely_because_memory_is_available(tmp_path,monkeypatch):
    monkeypatch.setattr('training_suspend.smoke_safety.subprocess.check_output',lambda *_,**__:'0, gpu0\n1, gpu1\n')
    backend=SimpleNamespace(memory=lambda:{(123,'gpu0'):1})
    with pytest.raises(RuntimeError,match='headroom is insufficient'):
        require_dedicated_gpus([0],backend,tmp_path/'absent')
    backend.memory=lambda:{}
    require_dedicated_gpus([0],backend,tmp_path/'absent')
