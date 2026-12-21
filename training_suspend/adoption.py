"""Identity-checked handles for ownership transfer without restarting resources."""
from pathlib import Path
import os
import signal
import subprocess
import time

from .protocol import read_json,validate_process


class ExistingProcess:
    """Popen subset for a surviving process whose original parent has exited.

    Its exit status cannot be recovered by a non-parent. Report an unknown
    failure, never fabricate successful training completion.
    """
    def __init__(self,identity):
        validate_process(identity)
        self.launch_identity=dict(identity)
        self.pid=identity['pid']
        self.returncode=None

    def poll(self):
        if self.returncode is not None:return self.returncode
        try:validate_process(self.launch_identity)
        except (OSError,RuntimeError):self.returncode=255
        return self.returncode

    def send_signal(self,signum):
        import psutil
        process=psutil.Process(self.pid)
        validate_process(self.launch_identity)
        process.send_signal(signum)

    def terminate(self):self.send_signal(signal.SIGTERM)

    def wait(self,timeout=None):
        deadline=None if timeout is None else time.monotonic()+timeout
        while self.poll() is None:
            if deadline is not None and time.monotonic()>=deadline:
                raise subprocess.TimeoutExpired(['adopted-process',str(self.pid)],timeout)
            time.sleep(.05)
        return self.returncode


def load_adoption(path,root):
    """Called only after taking the resource owner's lifetime lock."""
    document=read_json(path)
    if Path(document['control_root']).resolve()!=Path(root).resolve():
        raise RuntimeError('Adoption control-root mismatch')
    if document['phase'] not in ('parents_stopped','launching','adopted'):
        raise RuntimeError('Adoption has no committed ownership transfer')
    old_owners=(document['old_launcher'],document['old_supervisor'])
    if document.get('supervisor_only'):
        from .protocol import process_identity
        if document['old_launcher']!=process_identity(os.getppid()):
            raise RuntimeError('Supervisor replacement must be a child of the surviving launcher')
        validate_process(document['old_launcher'])
        old_owners=(document['old_supervisor'],)
    for identity in old_owners:
        try:validate_process(identity)
        except (OSError,RuntimeError):continue
        raise RuntimeError('Previous resource owner is still alive')
    for identity in (document['trainer'],document['redis']):validate_process(identity)
    active=Path(read_json(Path(root)/'active.json')['control_dir']).resolve()
    if str(active)!=document['active'] or not active.is_relative_to(Path(root).resolve()):
        raise RuntimeError('Active trainer changed during adoption')
    if read_json(active/'launch.json')['ranks']!=document['ranks']:
        raise RuntimeError('Training rank identities changed during adoption')
    for identity in document['ranks']:validate_process(identity)
    return document
