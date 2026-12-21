"""CUDA checkpoint experiments require an isolated node, not free-memory headroom."""
from pathlib import Path
import subprocess

from .protocol import read_json


def require_dedicated_gpus(gpus,backend,production_config=Path('/var/tmp/hrm-weekend-watchdog/config.json')):
    from eval_scheduler.recovery_processes import alive
    if Path(production_config).exists():
        for root in read_json(production_config).get('control_roots',[]):
            receipt=Path(root)/'launcher.json'
            if receipt.exists() and alive(read_json(receipt)['identity']):
                raise RuntimeError('CUDA checkpoint tests prohibited while any managed production trainer is alive, including offloaded trainers')
    output=subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid','--format=csv,noheader'],text=True)
    mapping=dict(line.strip().split(', ') for line in output.splitlines())
    selected={mapping[str(g)] for g in gpus}
    if any(gpu in selected for pid,gpu in backend.memory()):
        raise RuntimeError('CUDA checkpoint tests require dedicated empty GPUs; free-memory headroom is insufficient')
