import asyncio
import importlib.util
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('supplement', Path(__file__).parents[1] / 'scripts/supplement_4danial.py')
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


def test_admission_requires_stable_training_and_bounds_budget():
    async def check():
        a = s.Admission()
        with patch.object(s, 'eligible', return_value=[(0, 100000, 180000), (1, 60000, 180000)]):
            assert await a.budget(0) is None
            a.since -= 31
            assert await a.budget(0) == (81920, 180000)
            assert await a.budget(1) == (60000, 180000)
        a.updated = 0
        with patch.object(s, 'eligible', return_value=[]):
            assert await a.budget(0) is None
            assert a.since is None
    asyncio.run(check())


def test_eight_workers_partition_models_without_duplicates():
    models = list(range(16))
    groups = [models[gpu::8] for gpu in range(8)]
    assert all(len(g) == 2 for g in groups)
    assert sorted(x for g in groups for x in g) == models
    assert len({s.PORT + gpu for gpu in range(8)}) == 8


def test_launch_uses_private_gpu_port_and_actual_budget(tmp_path):
    class Process:
        pid = 123456
    with patch.object(s.subprocess, 'Popen', return_value=Process()) as popen:
        s.launch({'model': '/test/model'}, 7, 180000, tmp_path, 60000)
    args, kwargs = popen.call_args
    cmd = args[0]
    assert cmd[cmd.index('--port') + 1] == str(s.PORT + 7)
    assert float(cmd[cmd.index('--gpu-memory-utilization') + 1]) == 60000 / 180000
    assert cmd[cmd.index('--max-num-seqs') + 1] == '64'
    assert kwargs['env']['CUDA_VISIBLE_DEVICES'] == '7'
    assert kwargs['env']['VLLM_PORT'] == str(31000 + 7 * 128)
    assert kwargs['start_new_session'] is True
