"""Exact scheduler-owned process discovery, including orphaned descendants."""
from pathlib import Path
import os
import signal
import time

import psutil

from training_suspend.protocol import process_identity, validate_process, read_json


def alive(identity):
    try:
        validate_process(identity)
        return True
    except (OSError, RuntimeError):
        return False


def ancestor_identities(identity):
    validate_process(identity)
    return [process_identity(p.pid) for p in psutil.Process(identity['pid']).parents()]


def unrelated_ancestry(process,runner,ancestors):
    """Prove a process belongs to a different pre-existing ancestor tree.

    Orphans may reparent to an ancestor/subreaper of the original runner. They
    cannot reparent into an unrelated older tree. PID 1 proves nothing.
    """
    if ancestors is None:return False
    identities=[runner,*ancestors]
    for parent in process.parents():
        if parent.pid==1:return False
        identity=process_identity(parent.pid)
        if identity in identities:return False
        if int(identity['start_ticks'])<int(runner['start_ticks']):return True
    return False


def environment_snapshot(process,identity):
    # exec briefly makes /proc/environ unreadable even for an owned process.
    # Retry only this exact generation, then retain the fail-closed policy.
    for attempt in range(4):
        validate_process(identity)
        try:return process.environ()
        except (PermissionError,psutil.AccessDenied):
            if attempt==3:raise
            time.sleep(.02)


def protected_trainers(control_roots):
    protected = {}
    for value in control_roots:
        root = Path(value)
        for name, fields in [('launcher.json', ('identity',)), ('supervisor.json', ('owner','launcher'))]:
            try:
                doc = read_json(root/name)
            except FileNotFoundError:
                continue
            for field in fields:
                identity = doc[field]
                if alive(identity):
                    protected[identity['pid']] = identity
        try:
            active = Path(read_json(root/'active.json')['control_dir'])
            if not active.is_relative_to(root):
                raise RuntimeError('Managed trainer escapes control root')
            for identity in read_json(active/'launch.json')['ranks']:
                if alive(identity):
                    protected[identity['pid']] = process_identity(identity['pid'])
        except FileNotFoundError:
            pass
    for identity in list(protected.values()):
        try:
            validate_process(identity)
            for child in psutil.Process(identity['pid']).children(recursive=True):
                try:
                    protected[child.pid] = process_identity(child.pid)
                except (OSError,RuntimeError):
                    pass
        except (OSError,RuntimeError,psutil.NoSuchProcess):
            pass
    return list(protected.values())


def discover(plan_dir, runner, *, protected=(), tokens=None, include_runner=False, runner_ancestors=None):
    """Recovery-time bounded /proc scan; never infer ownership from command names.

    New children inherit a runner-generation/owner-directory marker. Legacy
    children can be captured while their exact coordinator is still alive;
    receipts and stored identities are required after a legacy parent dies.
    """
    plan_dir = Path(plan_dir).resolve()
    forbidden = {p['pid'] for p in protected} | {os.getpid()}
    # The sole training supervisor may itself replace a failed trainer during
    # coordinator recovery. Its newly created descendants remain protected.
    for identity in protected:
        if alive(identity):
            try:
                forbidden.update(p.pid for p in psutil.Process(identity['pid']).children(recursive=True))
            except psutil.NoSuchProcess:
                pass
    result = {}
    if runner_ancestors is None and alive(runner):runner_ancestors=ancestor_identities(runner)
    if tokens is None and alive(runner):
        parent = psutil.Process(runner['pid'])
        for process in parent.children(recursive=True):
            if process.pid not in forbidden:
                try:result[process.pid]=process_identity(process.pid)
                except (OSError,RuntimeError):pass
    expected_dirs = {str(plan_dir/'owners'/'jobs'/token) for token in tokens} if tokens is not None else None
    for process in psutil.process_iter(['pid','uids']):
        if process.pid in forbidden or process.info.get('uids') is None or process.info['uids'].real != os.getuid():
            continue
        try:
            identity = process_identity(process.pid)
            if int(identity['start_ticks']) < int(runner['start_ticks']):
                # An older process cannot descend from this coordinator. This
                # also excludes unrelated non-dumpable services without reading
                # their protected environment.
                continue
            environment = environment_snapshot(process,identity)
            if (environment.get('HRM_EVAL_RUNNER_PID') != str(runner['pid']) or
                environment.get('HRM_EVAL_RUNNER_START_TICKS') != str(runner['start_ticks']) or
                environment.get('HRM_EVAL_RUNNER_BOOT_ID') != runner['boot_id']):
                continue
            directory = environment.get('HRM_EVAL_OWNER_DIR','')
            if expected_dirs is not None:
                owned = directory in expected_dirs
            else:
                owned = Path(directory).is_relative_to(plan_dir/'owners')
            if owned:
                validate_process(identity)
                result[process.pid] = identity
        except (PermissionError, psutil.AccessDenied) as error:
            if not alive(identity):continue  # Exit/zombie race after the initial /proc read.
            if unrelated_ancestry(process,runner,runner_ancestors):continue
            raise RuntimeError(f'Cannot establish process ownership for PID {process.pid}; replay prohibited') from error
        except (FileNotFoundError, ProcessLookupError, RuntimeError, psutil.NoSuchProcess):
            continue
    if include_runner and runner['pid'] not in forbidden and alive(runner):
        result[runner['pid']] = runner
    return list(result.values())


def signal_exact(identity, signum):
    process = psutil.Process(identity['pid'])
    validate_process(identity)
    process.send_signal(signum)


def drain(plan_dir, runner, *, protected=(), recorded=(), tokens=None, timeout=15, runner_ancestors=None):
    """TERM then bounded KILL; rediscover marked orphan children before success."""
    forbidden = {p['pid'] for p in protected} | {os.getpid()}
    identities = {p['pid']:p for p in recorded if p['pid'] not in forbidden}
    for signum in (signal.SIGTERM, signal.SIGKILL):
        deadline = time.monotonic()+timeout
        while True:
            for identity in discover(plan_dir,runner,protected=protected,tokens=tokens,runner_ancestors=runner_ancestors):
                identities[identity['pid']] = identity
            live = [p for p in identities.values() if alive(p)]
            if not live:
                return list(identities.values())
            for identity in live:
                try:signal_exact(identity,signum)
                except (OSError,RuntimeError,psutil.NoSuchProcess):pass
            if time.monotonic() >= deadline:
                break
            time.sleep(.1)
    raise RuntimeError('Owned workers/descendants survived bounded drain; replay prohibited')
