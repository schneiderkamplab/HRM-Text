"""Durable process identity evidence for explicit crash recovery, never auto-kill."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
from threading import local
import time


_owner = local()


@contextmanager
def process_owner(directory, **identity):
    previous = getattr(_owner, 'value', None)
    _owner.value = (Path(directory), identity)
    try:
        yield
    finally:
        _owner.value = previous


def process_identity(pid):
    # comm can contain spaces and parentheses; fields after the last ')' start at state.
    fields = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
    return {'pid': pid, 'start_ticks': int(fields[19]),
            'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip()}


def spawn(*args, **kwargs):
    if cancelled():
        raise JobCancelled('Evaluation cancelled before subprocess launch')
    owner = getattr(_owner, 'value', None)
    if owner is not None:
        directory, metadata = owner
        from training_suspend.protocol import process_identity as full_identity
        runner = full_identity()
        environment = dict(os.environ if kwargs.get('env') is None else kwargs['env'])
        environment.update(HRM_EVAL_OWNER_DIR=str(directory.resolve()),
            HRM_EVAL_RUNNER_PID=str(runner['pid']), HRM_EVAL_RUNNER_START_TICKS=runner['start_ticks'],
            HRM_EVAL_RUNNER_BOOT_ID=runner['boot_id'])
        kwargs['env'] = environment
    proc = subprocess.Popen(*args, **kwargs)
    if owner is None:
        return proc
    try:
        directory, identity = owner
        try:
            process = process_identity(proc.pid)
        except FileNotFoundError:
            if proc.poll() is None:
                raise
            process = {'pid': proc.pid, 'exited_before_record': True}
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f'{proc.pid}-{time.time_ns()}.json'
        temporary = path.with_suffix('.tmp')
        with temporary.open('x') as handle:
            json.dump({**identity, **process, 'owner_pid': os.getpid(), 'created_at': time.time()}, handle)
            handle.write('\n'); handle.flush(); os.fsync(handle.fileno())
        temporary.replace(path)
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except BaseException:
        # Never leave an unrecorded child behind after a ledger failure.
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill(); proc.wait(timeout=10)
        raise
    return proc


class JobCancelled(RuntimeError):
    """An exact-token watchdog cancellation; ordinary retry budget is unchanged."""


def cancelled():
    owner = getattr(_owner, 'value', None)
    if owner is None:
        return False
    _, identity = owner
    path = identity.get('cancel_path')
    if not path:
        return False
    try:
        request = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return False
    return request.get('token') == identity.get('token') and request.get('job_id') == identity.get('job_id')


def cancel_process(proc):
    """Stop only this job's exact child tree; never signal shared server monitors."""
    from training_suspend.protocol import process_identity as identity
    from .watchdog_recovery import snapshot_tree, terminate_verified
    if proc.poll() is None:
        processes = snapshot_tree(identity(proc.pid))
        terminate_verified(processes, wait_seconds=10)
        proc.wait(timeout=2)
    raise JobCancelled('Evaluation cancelled by exact claim token')
