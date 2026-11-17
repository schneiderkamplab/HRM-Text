#!/usr/bin/env python3
"""Resume manifest-selected node2 transfers serially; never schedule training."""
import fcntl
import json
from pathlib import Path
import shlex
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'logs/deployment/node2-20261117'
REMOTE = '/work/mimir/HRM-Text'
SSH = ['ssh', '-p', '2740', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15',
       '-o', 'ServerAliveInterval=30', '-o', 'ServerAliveCountMax=3',
       '-o', 'StrictHostKeyChecking=yes', '-o', f'UserKnownHostsFile={OUT / "known_hosts"}',
       'ucloud@ssh.cloud.sdu.dk']


def status(stage, **extra):
    path = OUT / 'transfer-pipeline.json'
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(dict(stage=stage, updated=time.time(), **extra), indent=2))
    temp.replace(path)


def run(stage, argv):
    status(stage)
    with (OUT / (stage + '.log')).open('a') as log:
        subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)


def remote(command):
    return SSH + [command]


def main():
    with (OUT / 'transfer-pipeline.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        guard = r"""from pathlib import Path
import os
for proc in Path('/proc').iterdir():
    if not proc.name.isdigit() or int(proc.name)==os.getpid(): continue
    try: args=(proc/'cmdline').read_bytes().decode(errors='replace').split('\0')
    except (FileNotFoundError,PermissionError,ProcessLookupError): continue
    if any(a.endswith('/hash_deployment_files.py') for a in args[:3]) and any('node2-20261117' in a for a in args):
        raise SystemExit('An existing node2 hash worker is still alive; inspect before resuming')
    if args and Path(args[0]).name=='rsync' and '--server' in args and any('/work/mimir/HRM-Text' in a for a in args):
        raise SystemExit('An existing receiver is still alive; inspect before resuming')
print('No existing transfer/hash worker')
"""
        run('remote-worker-preflight', remote(shlex.join(['python3', '-c', guard])))
        files = (OUT / 'checkpoint-files.txt').read_text().splitlines()
        transport = shlex.join(SSH[:-1])
        common = ['rsync', '-a', '--no-owner', '--no-group', '--partial',
                  '--partial-dir=.rsync-partial', '--bwlimit=32768', '--info=stats2',
                  '-e', transport]
        try:
            run('checkpoint-resume-2740', common + [f'--files-from={OUT / "checkpoint-files.txt"}',
                './', f'ucloud@ssh.cloud.sdu.dk:{REMOTE}/'])
            run('runtime-resume-2740', common + ['--checksum', str(OUT / 'cuda-runtime') + '/',
                f'ucloud@ssh.cloud.sdu.dk:{REMOTE}/logs/deployment/node2-20261117/cuda-runtime/'])
            verify_code = r"""from pathlib import Path
import hashlib,json
root=Path('/work/mimir/HRM-Text/logs/deployment/node2-20261117/cuda-runtime')
for row in json.loads((root/'manifest.json').read_text()):
    with (root/row['path']).open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==row['sha256'], row['path']
settings=dict(shim_library=str(root/'lib/libnccl-checkpoint-shim.so'),nccl_library=str(root/'lib/libnccl.so.2'),library_dirs=[str(root/'lib')],redis_server=str(root/'bin/redis-server'),cuda_checkpoint=str(root/'bin/cuda-checkpoint'),max_restarts=3,min_free_mib=110000,allow_existing_peers=False)
(root/'launcher-settings.json').write_text(json.dumps(settings,indent=2)+'\n')
print('Runtime bundle SHA256 verified; GPU qualification pending')
"""
            run('runtime-remote-verify', remote('ulimit -v 1048576; ' + shlex.join(['python3', '-c', verify_code])))
            run('checkpoint-source-verify', [sys.executable, 'scripts/hash_deployment_files.py',
                '--root', str(ROOT), '--output', str(OUT / 'checkpoint-source-hashes'),
                '--mib-per-second', '64', *files])
            command = shlex.join(['python3', f'{REMOTE}/logs/deployment/node2-20261117/hash_deployment_files.py',
                '--root', REMOTE, '--output', f'{REMOTE}/logs/deployment/node2-20261117/checkpoint-remote-hashes',
                '--mib-per-second', '32', *files])
            run('checkpoint-remote-verify', remote('ulimit -v 1048576; ' + command))
            source = json.loads((OUT / 'checkpoint-source-hashes/hashes.json').read_text())
            target = json.loads(subprocess.check_output(remote(f'cat {REMOTE}/logs/deployment/node2-20261117/checkpoint-remote-hashes/hashes.json'), text=True))
            assert all(source[f]['sha256'] == target[f]['sha256'] for f in files), 'Checkpoint checksum mismatch'
            (OUT / 'checkpoint-verified.json').write_text(json.dumps(dict(files=len(files), matched=True, target=target), indent=2))
            dataset = ['epoch_0/inst_len.npy', 'epoch_0/inst_start.npy', 'epoch_0/resp_len.npy', 'epoch_0/resp_start.npy', 'tokens.npy']
            command = shlex.join(['python3', f'{REMOTE}/logs/deployment/node2-20261117/hash_deployment_files.py',
                '--root', f'{REMOTE}/data/sampled_dfm11', '--output', f'{REMOTE}/logs/deployment/node2-20261117/dfm11-remote-hashes',
                '--mib-per-second', '64', *dataset])
            run('dataset-remote-verify', remote('ulimit -v 1048576; ' + command))
            source_path = OUT / 'dfm11-source-hashes/hashes.json'
            source = json.loads(source_path.read_text())
            target = json.loads(subprocess.check_output(remote(f'cat {REMOTE}/logs/deployment/node2-20261117/dfm11-remote-hashes/hashes.json'), text=True))
            assert all(source[f]['sha256'] == target[f]['sha256'] for f in dataset), 'Dataset checksum mismatch or source hash incomplete'
            (OUT / 'dfm11-verified.json').write_text(json.dumps(dict(matched=True, files=dataset, target=target), indent=2))
            status('transfers_and_dataset_verified', training_enabled=False)
        except BaseException as error:
            status('failed', previous=json.loads((OUT / 'transfer-pipeline.json').read_text()), error=str(error), training_enabled=False)
            raise


if __name__ == '__main__':
    main()
