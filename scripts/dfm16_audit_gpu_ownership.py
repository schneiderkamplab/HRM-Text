"""Check the GPU allocation for the capped audit, including active scheduler plans."""
import json
import os
from pathlib import Path
import sqlite3

import psutil
from dfm12.io import load
from dfm12.european_campaign import available
from scripts.watch_dfm16_open_work_servers import owners


def devices():
    return tuple(map(int, os.environ['DFM16_AUDIT_GPUS'].split(',')))


def free_devices(count):
    return available(count, indices=devices())


def occupied():
    pids = set(owners())
    for proc in psutil.process_iter(['cmdline']):
        args = proc.info['cmdline'] or []
        if 'eval_scheduler' in args and 'run' in args:
            pids.add(proc.pid)
    handoff = os.environ.get('DFM16_COORDINATED_HANDOFF')
    if handoff and any(requires_gpu(pid) for pid in pids):
        pin = load(handoff)
        control = Path(pin['control'])
        active = Path(load(control/'active.json')['control_dir'])
        if active != Path(pin['active']) or not (control/'hold').is_file():
            return True
        ready_path = active/'suspend_ready.json'
        if not ready_path.exists():
            return True
        ready = load(ready_path)
        gen = active / f"generation_{ready['generation']:06d}"
        if ready['generation'] < pin['generation']:
            return True
        if not (gen/'offloaded.json').is_file() or (gen/'restore.request').exists():
            return True
        offloaded = load(gen/'offloaded.json')
        if any(offloaded.get(k) != v for k, v in ready.items()) or len(offloaded['ranks']) != 8:
            return True
        for pid_string, start in pin['owners'].items():
            pid = int(pid_string)
            if psutil.pid_exists(pid) and psutil.Process(pid).create_time() == start:
                pids.discard(pid)
    return any(requires_gpu(pid) for pid in pids)


def requires_gpu(pid):
    proc = Path('/proc')/str(pid)
    try:
        args = (proc/'cmdline').read_bytes().decode().split('\x00')
        if 'eval_scheduler' not in args or '--plan-dir' not in args:
            parent = psutil.Process(pid)
            for parent in parent.parents():
                parent_args = parent.cmdline()
                if 'eval_scheduler' in parent_args and '--plan-dir' in parent_args:
                    return requires_gpu(parent.pid)
            return True
        if '--gpus' in args:
            assigned = set(map(int,args[args.index('--gpus')+1].split(',')))
            if assigned.isdisjoint(devices()):
                return False
        plan = proc/'cwd'/args[args.index('--plan-dir')+1]
        dbpath = Path(load(plan/'database.json')['database']).resolve()
        with sqlite3.connect(dbpath.as_uri()+'?mode=ro', uri=True) as db:
            remaining = db.execute("select definition from jobs where status not in ('done','failed','skipped','cancelled')")
            for definition, in remaining:
                job = json.loads(definition)
                if job.get('family') != 'post' or job.get('action') not in ('average', 'report') or job.get('gpu_count') not in ('', '0', 0):
                    return True
        return False
    except (OSError, sqlite3.Error, KeyError, ValueError, psutil.Error):
        return True
