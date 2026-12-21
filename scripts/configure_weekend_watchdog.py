"""Prepare an observation-only node watchdog from the authoritative live plan."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys

from training_suspend.protocol import atomic_write, process_identity, read_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan-dir', type=Path, required=True)
    parser.add_argument('--state-dir', type=Path, default=Path('/var/tmp/hrm-weekend-watchdog'))
    args = parser.parse_args()
    plan = args.plan_dir.resolve()
    database = Path(read_json(plan/'database.json')['database']).resolve()
    runtime = read_json(plan/'runtime.json')
    identity = process_identity(runtime['pid'])
    argv = Path(f"/proc/{identity['pid']}/cmdline").read_bytes().decode().strip('\0').split('\0')
    if 'eval_scheduler' not in argv or '--backend' not in argv or 'sqlite' not in argv or '--persistent-vllm' not in argv:
        raise RuntimeError('Expected persistent-vLLM SQLite runner')
    with sqlite3.connect(database.as_uri()+'?mode=ro', uri=True, timeout=2) as db:
        roots = sorted({json.loads(json.loads(row[0])['metadata_json']).get('cooperative_training',{}).get('control_root')
            for row in db.execute("SELECT definition FROM jobs WHERE json_extract(definition,'$.action')='train_until_step'")} - {None})
    state = args.state_dir.resolve()
    env = dict(item.split('=',1) for item in Path(f"/proc/{identity['pid']}/environ").read_bytes().decode().strip('\0').split('\0') if '=' in item)
    # No credentials are copied into a journal or printed.
    environment = {key:env[key] for key in ('PATH','PYTHONPATH','CUDA_VISIBLE_DEVICES') if key in env}
    environment.update(TMPDIR=str(state/'runner-tmp'), EVAL_SCHEDULER_TMP_ROOT=str(state/'clients'))
    for key in ('TMPDIR','EVAL_SCHEDULER_TMP_ROOT'):
        Path(environment[key]).mkdir(parents=True,exist_ok=True)
    config = dict(mode='observe', state_dir=str(state), plan_dir=str(plan), database=str(database),
        repo_root=str(Path.cwd()), control_roots=roots, runner_command=argv,
        runner_environment=environment, initial_runner_identity=identity)
    atomic_write(state/'config.json', config)
    atomic_write(plan/'watchdog.json', {'state_dir':str(state), 'config':str(state/'config.json')})
    print(json.dumps(dict(config=str(state/'config.json'), control_roots=len(roots), mode='observe')))


if __name__ == '__main__':
    main()
