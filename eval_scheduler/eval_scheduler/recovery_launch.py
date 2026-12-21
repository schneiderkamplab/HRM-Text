"""Durable exactly-one launch gate used by watchdog recovery journals."""
import argparse
import fcntl
import os
from pathlib import Path
import time

from training_suspend.protocol import atomic_write, read_json, process_identity


def launch(config, operation):
    cfg = read_json(config); operation = Path(operation)
    with (operation/'launch.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        os.set_inheritable(lock.fileno(),True)  # Held through exec, until the runner dies.
        atomic_write(operation/'launcher.json',dict(identity=process_identity(),config=str(config)))
        deadline=time.monotonic()+180
        while not (operation/'launch.permit').exists():
            if time.monotonic()>deadline:
                raise RuntimeError('Recovery launch permit missing')
            time.sleep(.1)
        expected=read_json(operation/'operation.json')
        if (operation/'launch.permit').read_text()!=expected['id']:
            raise RuntimeError('Recovery launch permit identity mismatch')
        plan=Path(cfg['plan_dir'])
        if (plan/'stop.request').exists():
            raise RuntimeError('Explicit scheduler stop prohibits restart')
        environment=os.environ.copy();environment.update(cfg['runner_environment'])
        environment['PATH']=str(Path(cfg['runner_command'][0]).parent)+os.pathsep+environment.get('PATH','')
        environment.setdefault('TMPDIR',str(Path(cfg['state_dir'])/'runner-tmp'))
        environment.setdefault('EVAL_SCHEDULER_TMP_ROOT',str(Path(cfg['state_dir'])/'clients'))
        Path(environment['TMPDIR']).mkdir(parents=True,exist_ok=True)
        Path(environment['EVAL_SCHEDULER_TMP_ROOT']).mkdir(parents=True,exist_ok=True)
        os.chdir(cfg['repo_root'])
        os.execvpe(cfg['runner_command'][0],cfg['runner_command'],environment)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,required=True)
    p.add_argument('--operation',type=Path,required=True)
    args=p.parse_args();launch(args.config,args.operation)


if __name__=='__main__':main()
