"""Durable hang-recovery requests, consumed only by the training supervisor."""
from __future__ import annotations

import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import tempfile

from .protocol import atomic_write, read_json, validate_process, process_identity, steps, exclusive, matches


def held(root, active):
    return any(path.exists() for path in (root/'hold', root/'stop.request', active/'hold'))


def prepare_bounded(root, request_path, output, timeout=240):
    with tempfile.TemporaryFile(dir='/var/tmp') as diagnostics:
        proc = subprocess.Popen([sys.executable, '-m', 'training_suspend.recovery',
            '--control-root', str(root), '--request', str(request_path), '--output', str(output)],
            stdin=subprocess.DEVNULL, stdout=diagnostics, stderr=diagnostics,
            start_new_session=True)
        identity = process_identity(proc.pid)
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired as exc:
                atomic_write(root/'recovery-probe-blocked.json', dict(identity=identity, time=time.time()))
                raise RuntimeError('Unkillable checkpoint verifier; automatic recovery inhibited') from exc
            raise RuntimeError('Checkpoint verification timed out')
        if code:
            diagnostics.seek(0, 2)
            diagnostics.seek(max(0, diagnostics.tell()-4000))
            reason = diagnostics.read().decode(errors='replace')
            raise RuntimeError(f'Checkpoint verification rejected resume (exit {code}): {reason}')
    return read_json(output)


def resume_command(command, active, proof):
    from .supervisor import overrides
    pending = list(read_json(active/'queue.json')['pending'])
    if (active/'suspend_after_steps').exists():
        pending += steps((active/'suspend_after_steps').read_text())
    pending = [n for n in steps(pending) if n > proof['step']]
    return overrides(command, dict(resume_checkpoint_path=proof['checkpoint_root'],
        resume_checkpoint_tag=proof['tag'], resume_step='null', resume_epoch='null',
        resume_batch_in_epoch='null', reset_ema_on_resume='false',
        suspend_after_steps=str(pending).replace(' ', '')))


def _handle_request(root, active, proc, command, *, prepare_fn=prepare_bounded,
                   stop_fn=None, now=None):
    """Return a verified resume command only after owned workers have exited.

    Rejected requests leave the live trainer alone. The two-attempt ledger is
    durable, independent of ordinary scheduler retries and supervisor restarts.
    Caller must hold supervisor.lock throughout. No second supervisor is spawned.
    """
    from .supervisor import stop_owned
    root, active = Path(root), Path(active)
    request_path = root/'recovery.request.json'
    if not request_path.exists() or (root/'recovery-probe-blocked.json').exists():
        return None
    request = read_json(request_path)
    request_id, incident = request['request_id'], request['incident']
    if not request_id.isalnum() or not incident.isalnum():
        raise ValueError('Invalid recovery request identity')
    journal_dir = root/'recovery-incidents'; journal_dir.mkdir(exist_ok=True)
    receipt_path = journal_dir/(request_id+'.json')
    if receipt_path.exists():
        return None  # An existing intent requires reconciliation, never blind replay.
    if held(root, active):
        return None
    owner = read_json(root/'supervisor.json')
    if request['supervisor'] != owner['owner'] or request['launcher'] != proc.launch_identity:
        atomic_write(receipt_path, dict(status='rejected', reason='training generation changed', request=request))
        return None
    validate_process(request['supervisor'])
    from .trainer_exit import validate_request_trainer
    validate_request_trainer(root, active, proc, request)
    if request['phase'] != 'training' or request['active'] != str(active):
        atomic_write(receipt_path, dict(status='rejected', reason='wrong phase/control identity', request=request))
        return None
    # Dispatching authority is pinned at opt-in, and a request is tied to its live issuer.
    policy = read_json(root/'watchdog-policy.json')
    if not policy.get('enabled') or request['watchdog_state_dir'] != policy['state_dir']:
        return None
    validate_process(request['issuer'])
    if read_json(Path(policy['state_dir'])/'owner.json') != request['issuer']:
        raise RuntimeError('Recovery issuer ownership mismatch')
    ledger_path = journal_dir/'budget.json'
    ledger = read_json(ledger_path) if ledger_path.exists() else {}
    budget = ledger.setdefault(incident, dict(attempts=0, last_attempt=None))
    timestamp = time.time() if now is None else now
    if budget['attempts'] >= 2:
        atomic_write(receipt_path, dict(status='exhausted', request=request))
        return None
    if budget['last_attempt'] is not None and timestamp-budget['last_attempt'] < 120:
        return None
    budget.update(attempts=budget['attempts']+1, last_attempt=timestamp)
    atomic_write(ledger_path, ledger)
    record = dict(status='verifying', request=request, attempt=budget['attempts'], started_at=timestamp)
    atomic_write(receipt_path, record)
    try:
        output = journal_dir/(request_id+'-checkpoint.json')
        immutable_request = journal_dir/(request_id+'-request.json')
        atomic_write(immutable_request, request)
        proof = prepare_fn(root, immutable_request, output)
        if proof['incident'] != incident or proof['step'] > request['observed_step']:
            raise RuntimeError('Checkpoint proof belongs to another recovery')
        # Serialize destructive work with offload/restore and request publication.
        with exclusive(active/'controller.lock'), exclusive(active/'requests.lock'):
            if held(root, active):
                raise RuntimeError('User hold appeared during checkpoint verification')
            validate_process(request['supervisor'])
            validate_request_trainer(root, active, proc, request)
            if read_json(root/'active.json')['control_dir'] != str(active):
                raise RuntimeError('Training generation changed while verifying')
            if read_json(root/'supervisor.json')['launcher'] != request['launcher']:
                raise RuntimeError('Training launcher changed while verifying')
            from eval_scheduler.watchdog import tail
            from eval_scheduler.monitor import ANSI_RE
            from .progress import optimizer_step
            progress = optimizer_step(ANSI_RE.sub('', tail(root/'training.log')))
            if progress is None or progress != request['observed_step']:
                raise RuntimeError('Optimizer progress changed or became unknown during recovery')
            ready_path = active/'suspend_ready.json'
            if ready_path.exists():
                ready = read_json(ready_path)
                resumed = active/'resumed.json'
                if not resumed.exists() or not matches(read_json(resumed), ready):
                    raise RuntimeError('Trainer reached a suspension; use evaluation recovery protocol')
            from .recovery import revalidate_proof
            revalidate_proof(root, proof)
            actual = resume_command(command, active, proof)
            record.update(status='stopping', proof=proof, command=actual,
                          rolled_back_steps=request['observed_step']-proof['step'])
            atomic_write(receipt_path, record)
            # Stop failure is fatal: no second launch may follow surviving workers.
            try:
                (stop_fn or stop_owned)(proc)
            except Exception as exc:
                atomic_write(receipt_path, {**record, 'status':'worker_drain_failed', 'reason':str(exc)})
                raise WorkerDrainError('Owned workers did not drain; no restart allowed') from exc
            record.update(status='workers_stopped', stopped_at=time.time())
            atomic_write(receipt_path, record)
            atomic_write(root/'restart_pending.json', dict(step=proof['step'], command=actual,
                checkpoint=str(Path(proof['checkpoint_root'])/f"checkpoint_state_{proof['tag']}.json"),
                time=time.time(), request_id=request_id, recovery_receipt=str(receipt_path)))
            return actual
    except WorkerDrainError:
        raise
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        atomic_write(receipt_path, {**record, 'status':'rejected', 'reason':str(exc)})
        return None


class WorkerDrainError(RuntimeError):
    pass


def handle_request(root, active, proc, command, **kwargs):
    """Malformed requests must never turn into an exception that kills training."""
    try:
        return _handle_request(root, active, proc, command, **kwargs)
    except WorkerDrainError:
        raise
    except Exception as exc:
        try:
            atomic_write(Path(root)/'recovery-request-error.json',
                         dict(error=f'{type(exc).__name__}: {exc}', time=time.time()))
        except OSError:
            pass
        return None
