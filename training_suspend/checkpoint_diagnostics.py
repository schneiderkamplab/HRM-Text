"""Opt-in, per-process checkpoint events; never issues CUDA collectives."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import time
import traceback


def emit(phase, **fields):
    directory = os.environ.get('HRM_CHECKPOINT_DIAGNOSTICS')
    if not directory:
        return
    try:
        import torch
        record = dict(time=time.time(), pid=os.getpid(), rank=os.environ.get('RANK'),
                      phase=phase, **fields)
        if torch.cuda.is_initialized():
            record.update(allocated=torch.cuda.memory_allocated(), reserved=torch.cuda.memory_reserved())
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        with (path / f'checkpoint-rank{os.environ.get("RANK", "unknown")}-pid{os.getpid()}.jsonl').open('a') as f:
            f.write(json.dumps(record, default=str) + '\n')
            f.flush()
    except Exception as error:
        print(f'[checkpoint diagnostics] logging failed: {error}', flush=True)


@contextmanager
def phase(name, **fields):
    if not os.environ.get('HRM_CHECKPOINT_DIAGNOSTICS'):
        yield
        return
    start = time.monotonic()
    emit(name + '.begin', **fields)
    try:
        yield
    except BaseException as error:
        dump_collectives(name)
        emit(name + '.error', elapsed=time.monotonic()-start, error=repr(error),
             traceback=traceback.format_exc(), **fields)
        raise
    else:
        emit(name + '.complete', elapsed=time.monotonic()-start, **fields)


def capture_failure(root, active, returncode):
    """Preserve the failure before append-only logs receive the next launch."""
    import subprocess
    from .protocol import atomic_write
    try:
        target = Path(root) / 'failure-diagnostics' / Path(active).name
        target.mkdir(parents=True, exist_ok=True)
        atomic_write(target / 'exit.json', dict(time=time.time(), active=str(active), returncode=returncode))
        for source in [Path(root)/'training.log', Path(root)/'supervisor.json',
                       Path(active)/'launch.json', Path(active)/'queue.json',
                       Path(active)/'suspend_ready.json', Path(active)/'resumed.json']:
            if source.exists():
                with source.open('rb') as f:
                    f.seek(0, 2); f.seek(max(0, f.tell()-2*1024*1024))
                    (target/source.name).write_bytes(f.read())
        result = subprocess.run(['nvidia-smi', '-q'], capture_output=True, text=True, timeout=15)
        (target/'nvidia-smi.txt').write_text(result.stdout + result.stderr)
    except Exception as error:
        print(f'[checkpoint diagnostics] failure snapshot failed: {error}', flush=True)


def dump_collectives(phase_name):
    """Best-effort CPU-side flight recorder snapshot on synchronous save errors."""
    try:
        import torch
        directory = Path(os.environ['HRM_CHECKPOINT_DIAGNOSTICS'])
        directory.mkdir(parents=True, exist_ok=True)
        dump = getattr(torch._C._distributed_c10d, '_dump_nccl_trace', None)
        if dump is not None:
            data = dump(True, False, False)
            path = directory / f'collectives-{os.getpid()}-{time.time_ns()}.pickle'
            path.write_bytes(data)
            emit('collectives.dump', source_phase=phase_name, path=str(path))
    except Exception as error:
        emit('collectives.dump_error', error=repr(error))
