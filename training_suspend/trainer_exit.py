"""Keep the sole supervisor and scheduler boundary alive after an opted-in exit."""
from pathlib import Path
import time

from .protocol import atomic_write, read_json, validate_process


def retain_failed_trainer(root, active, proc):
    root = Path(root)
    if active is None or proc.poll() is None or not proc.returncode:
        return False
    policy = root / 'watchdog-policy.json'
    if not policy.exists() or not read_json(policy).get('enabled'):
        return False
    owner = read_json(root / 'supervisor.json')
    validate_process(owner['owner'])
    if owner['launcher'] != proc.launch_identity:
        raise RuntimeError('Exited trainer generation does not match supervisor')
    path = root / 'trainer-exited.json'
    previous = read_json(path) if path.exists() else {}
    if previous.get('launcher') != proc.launch_identity:
        from .checkpoint_diagnostics import capture_failure
        capture_failure(root, active, proc.returncode)
        atomic_write(path, dict(supervisor=owner['owner'], launcher=proc.launch_identity,
            active=str(active), returncode=proc.returncode, detected_at=time.time(),
            owned_processes=list(getattr(proc, 'owned_processes', {}).values())))
    return True


def validate_request_trainer(root, active, proc, request):
    if not request.get('trainer_exited'):
        validate_process(request['launcher'])
        return
    receipt = read_json(Path(root) / 'trainer-exited.json')
    if (proc.poll() is None or not proc.returncode or
            any(receipt.get(k) != request[k] for k in ('supervisor', 'launcher', 'active')) or
            str(active) != receipt['active'] or proc.launch_identity != receipt['launcher']):
        raise RuntimeError('Trainer exit receipt does not match the failed generation')
