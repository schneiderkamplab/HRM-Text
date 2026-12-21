"""Resource-owning launcher for the opt-in NCCL checkpoint shim."""
import argparse
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time

from .protocol import atomic_write, exclusive, read_json, process_identity


def child_environment(settings, kvs):
    shim, nccl = Path(settings['shim_library']), Path(settings['nccl_library'])
    for library in (shim, nccl):
        if not library.is_file():
            raise FileNotFoundError(library)
    env = os.environ.copy()
    env.update(LD_PRELOAD=f'{shim}:{nccl}',
               LD_LIBRARY_PATH=':'.join([str(nccl.parent), *settings.get('library_dirs', [])]),
               NCCL_CHECKPOINT_KVS_PATH=str(kvs), TRAINING_SUSPEND_NCCL_SHIM='1')
    return env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--settings', type=Path, required=True)
    parser.add_argument('--control-root', type=Path, required=True)
    parser.add_argument('--adopt', type=Path, help='Committed controller-migration journal')
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        parser.error('Training command required')
    settings = read_json(args.settings)
    root = args.control_root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_, signum=sig: sys.exit(128 + signum))
    with exclusive(root / 'launcher.lock'):
        kvs = root / 'kvs.txt'
        adoption=None
        if args.adopt:
            from .adoption import load_adoption,ExistingProcess
            adoption=load_adoption(args.adopt,root)
            if kvs.read_text()!=adoption['kvs']:
                raise RuntimeError('Dedicated Redis address changed during adoption')
            host,port=kvs.read_text().strip().split(':');port=int(port)
            if host!='127.0.0.1':raise RuntimeError('Unexpected adopted Redis address')
        else:
            with socket.socket() as probe:
                probe.bind(('127.0.0.1', 0))
                port = probe.getsockname()[1]
            atomic_write(kvs, f'127.0.0.1:{port}\n')
        env = child_environment(settings, kvs)
        supervisor = None
        with (root / 'redis.log').open('a') as log:
            redis = ExistingProcess(adoption['redis']) if adoption else subprocess.Popen([settings['redis_server'], '--bind', '127.0.0.1',
                                      '--port', str(port), '--save', '', '--appendonly', 'no',
                                      '--protected-mode', 'yes'], stdout=log, stderr=subprocess.STDOUT)
            try:
                deadline = time.monotonic() + 20
                while True:
                    if redis.poll() is not None:
                        raise RuntimeError('Dedicated Redis failed to start; see redis.log')
                    try:
                        with socket.create_connection(('127.0.0.1', port), timeout=1) as conn:
                            conn.sendall(b'*1\r\n$4\r\nPING\r\n')
                            if conn.recv(1024).startswith(b'+PONG'):
                                break
                    except OSError:
                        pass
                    if time.monotonic() >= deadline:
                        raise TimeoutError('Redis startup deadline')
                    time.sleep(.1)
                supervisor_args = [
                    sys.executable, '-m', 'training_suspend.supervisor',
                    '--control-root', str(root), '--cuda-checkpoint', settings['cuda_checkpoint'],
                    '--max-restarts', str(settings.get('max_restarts', 3)),
                    '--min-free-mib', str(settings.get('min_free_mib', 178000)),
                    *(['--allow-existing-peers'] if settings.get('allow_existing_peers') else []),
                ]
                def spawn_supervisor(journal=None):
                    return subprocess.Popen([*supervisor_args,
                        *(['--adopt',str(journal)] if journal else []),'--',*command],env=env)
                supervisor=spawn_supervisor(args.adopt if adoption else None)
                atomic_write(root/'launcher.json',{'identity':process_identity(),
                    'capabilities':['supervisor-recovery-v1']})
                while True:
                    status=supervisor.wait()
                    policy=root/'watchdog-policy.json'
                    if not status or not policy.exists() or not read_json(policy).get('enabled'):
                        break
                    if adoption and read_json(args.adopt)['phase']!='adopted':
                        # A replacement launcher must not bypass the original
                        # migration's ownership-commit permit.
                        break
                    from .supervisor_recovery import wait_for_replacement
                    replacement=wait_for_replacement(root,redis,supervisor,spawn_supervisor)
                    if replacement is None:break
                    supervisor=replacement
                if status:
                    raise SystemExit(status)
            finally:
                try:
                    if supervisor is not None and supervisor.poll() is None:
                        supervisor.terminate()
                        supervisor.wait(timeout=90)
                finally:
                    # Before transfer commit these are surviving resources,
                    # not children this launcher is authorized to destroy.
                    if not adoption or read_json(args.adopt)['phase']=='adopted':
                        redis.terminate()
                        redis.wait(timeout=20)


if __name__ == '__main__':
    main()
