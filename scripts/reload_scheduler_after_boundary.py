"""Gracefully reload a scheduler after a named training boundary, never a trainer."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import time
import fcntl
import psutil


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pid', required=True, type=int)
    p.add_argument('--database', required=True)
    p.add_argument('--plan-dir', required=True, type=Path)
    p.add_argument('--wait-job', required=True)
    args = p.parse_args()
    root = args.plan_dir / 'gpu-progress-runtime-reload'
    root.mkdir(exist_ok=True)
    lock = (root / 'owner.lock').open('w')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    proc = psutil.Process(args.pid)
    identity = proc.create_time()
    command, env, cwd = proc.cmdline(), proc.environ(), proc.cwd()
    assert 'eval_scheduler' in command and 'run' in command
    stopfile = args.plan_dir / 'stop.request.json'
    # Resolve the real stop path from the installed runner implementation.
    import sys
    sys.path.insert(0, str(Path(cwd) / 'eval_scheduler'))
    from eval_scheduler.runtime import stop_request_path
    stopfile = stop_request_path(args.plan_dir)

    def state(value, **extra):
        tmp = root / 'status.tmp'
        tmp.write_text(json.dumps(dict(state=value, time=time.time(), old_pid=args.pid,
                                       wait_job=args.wait_job, **extra), indent=2)+'\n')
        tmp.replace(root / 'status.json')

    def alive():
        try:
            return proc.is_running() and proc.create_time() == identity and proc.status() != psutil.STATUS_ZOMBIE
        except psutil.Error:
            return False

    state('waiting_for_boundary')
    while alive():
        if stopfile.exists():
            state('cancelled_existing_stop'); return
        with sqlite3.connect(f'file:{args.database}?mode=ro', uri=True, timeout=30) as c:
            row = c.execute('SELECT status FROM jobs WHERE job_id=?', (args.wait_job,)).fetchone()
        if row is None:
            raise ValueError('Boundary row missing')
        if row[0] in ('done', 'failed', 'skipped'):
            break
        time.sleep(1)
    if not alive():
        state('cancelled_runner_already_exited'); return
    with (root / 'reload.log').open('a') as log:
        subprocess.run([command[0], '-m', 'eval_scheduler', 'stop', '--plan-dir', str(args.plan_dir)],
                       cwd=cwd, env=env, stdout=log, stderr=log, check=True)
        request = stopfile.read_bytes()
        state('draining_runner')
        while alive():
            time.sleep(2)
        if not stopfile.exists() or stopfile.read_bytes() != request:
            state('cancelled_stop_changed'); return
        subprocess.run([command[0], '-m', 'eval_scheduler', 'clear-stop', '--plan-dir', str(args.plan_dir)],
                       cwd=cwd, env=env, stdout=log, stderr=log, check=True)
    with (root / 'runner.log').open('a') as log:
        child = subprocess.Popen(command, cwd=cwd, env=env, start_new_session=True,
                                 stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    time.sleep(2)
    if child.poll() is not None:
        raise RuntimeError('Replacement runner exited; inspect runner.log')
    state('relaunched', new_pid=child.pid)


if __name__ == '__main__':
    main()
