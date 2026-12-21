"""Opt-in multi-node cooperative boundary adapter; full-size qualification gated.

The normal production disk-recovery path is unchanged. A qualified continuous
launch must supply the complete schedule and every future suspension boundary.
"""
import json,os,shlex,subprocess,time,uuid
from pathlib import Path
from training_suspend.protocol import atomic_write,exclusive,matches,read_json,process_identity,validate_process
from training_suspend.multinode import MultiNodeController,SSHBackend
from .ownership import spawn
from .cooperative_training import user_held
from . import runtime


def require_admission(settings, job):
    """Keep qualification and an explicitly authorized production trial distinct."""
    receipt = settings.get('qualified_receipt')
    if receipt:
        qualification = read_json(receipt)
        if qualification.get('passed') and qualification.get('scope') == settings.get('qualification_scope', 'XXL-wide-full-state'):
            return
    trial = settings.get('authorized_trial_receipt')
    if trial:
        authorization = read_json(trial)
        if (authorization.get('mode') == 'user-authorized-multinode-cuda-trial'
                and authorization.get('control_root') == settings['control_root']
                and authorization.get('checkpoint_path') == job.metadata['ckpt_path']
                and int(job.metadata['stop_after_step']) <= int(authorization.get('stop_after_step', 0))
                and authorization.get('disk_checkpoints_required') is True):
            return
    raise RuntimeError('Full-size multi-node CUDA/state qualification or explicit scoped trial authorization required')


def run_boundary(job,gpus,*,backend=None,poll_seconds=1):
    settings=job.metadata['cooperative_training'];root=Path(settings['control_root']);root.mkdir(parents=True,exist_ok=True)
    require_admission(settings, job)
    target=int(job.metadata['stop_after_step']);cfg=read_json(settings['settings_file'])
    backend=backend or SSHBackend(cfg['hosts'],cfg['python'],cfg['cuda_checkpoint'],entrypoint=cfg.get('entrypoint'))
    with exclusive(root/'scheduler-boundary.lock'):
        session_path=root/'session.json'
        if not session_path.exists():
            while (root/'hold').exists() or (root/'stop.request').exists():time.sleep(poll_seconds)
            for host in cfg['hosts'].values():
                output=subprocess.check_output(['ssh','-o','BatchMode=yes',host,'nvidia-smi --query-compute-apps=pid --format=csv,noheader'],text=True,timeout=20)
                if output.strip():raise RuntimeError('GPU process exists before continuous launch')
            session_id=uuid.uuid4().hex;raw=settings['command'];command=shlex.split(raw) if isinstance(raw,str) else list(raw)
            if not any('{session_id}' in value for value in command):raise ValueError('Launch command must pass TRAINING_SUSPEND_SESSION_ID={session_id}')
            command=[value.replace('{session_id}',session_id) for value in command]
            with (root/'continuous-launch.log').open('a') as log:
                child=spawn(command,cwd=job.metadata.get('workdir'),stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            atomic_write(session_path,dict(session_id=session_id,launcher=process_identity(child.pid),command=command))
        session=read_json(session_path)
        while True:
            try:validate_process(session['launcher'])
            except (OSError,RuntimeError):
                # A dead local launcher is not proof its remote workers exited.
                for launch_path in (root/'launches').glob('*/launch.json'):
                    launch = read_json(launch_path)
                    if launch.get('session_id') != session['session_id']:
                        continue
                    for host, alias in cfg['hosts'].items():
                        ranks = [r for r in launch['ranks'] if r['host'] == host]
                        code = 'import sys; sys.path[:0]=' + repr(cfg.get('python_paths', [])) + '\n'
                        code += 'import json; from training_suspend.protocol import validate_process; live=[]\n'
                        code += 'for rank in json.loads(' + repr(json.dumps(ranks)) + '):\n'
                        code += ' try:validate_process(rank);live.append(rank["pid"])\n except (OSError,RuntimeError):pass\n'
                        code += 'assert not live,live'
                        subprocess.run(['ssh', alias, shlex.join([cfg['python'], '-c', code])],check=True,timeout=20)
                if runtime.training_checkpoint_ready(job,target)[0]:return 0
                atomic_write(root/'recovery-required.json',dict(session=session,job_id=job.job_id,target=target,time=time.time()))
                raise RuntimeError('Continuous multi-node launcher exited; reconcile before disk recovery')
            launches=[]
            for path in (root/'launches').glob('*/launch.json'):
                launch=read_json(path)
                if launch.get('session_id')==session['session_id']:launches.append(path.parent)
            if len(launches)>1:raise RuntimeError('Multiple launches claim the same session')
            if not launches:time.sleep(poll_seconds);continue
            active=launches[0]
            if user_held(root,active) or (root/'stop.request').exists():time.sleep(poll_seconds);continue
            path=active/'suspend_ready.json'
            if not path.exists():time.sleep(poll_seconds);continue
            ready=read_json(path);directory=active/f"generation_{ready['generation']:06d}"
            resumed=(active/'resumed.json').exists() and matches(read_json(active/'resumed.json'),ready)
            if resumed:time.sleep(poll_seconds);continue
            controller=MultiNodeController(active,backend)
            if ready['step']<target:
                marker=root/'scheduler-hold.json';hold=root/'hold'
                if hold.exists():
                    if not marker.exists() or not matches(read_json(marker),ready):raise RuntimeError('Hold ownership mismatch')
                    if hold.read_text()!='scheduler owns evaluation interval\n':time.sleep(poll_seconds);continue
                    hold.unlink()
                controller.restore()
                # The hook confirms the reconstructed communicators with a
                # global collective before publishing resumed.json.
                deadline=time.monotonic()+300
                while not ((active/'resumed.json').exists() and matches(read_json(active/'resumed.json'),ready)):
                    if time.monotonic()>deadline:raise TimeoutError('Global resumed barrier not confirmed')
                    time.sleep(poll_seconds)
                continue
            if ready['step']!=target:raise RuntimeError('Continuous launch missed a configured boundary')
            if not runtime.training_checkpoint_ready(job,target)[0]:raise RuntimeError('Fallback disk checkpoint incomplete')
            atomic_write(root/'scheduler-hold.json',ready)
            atomic_write(root/'hold','scheduler owns evaluation interval\n')
            if not (directory/'offloaded.json').exists():controller.offload(int(settings.get('lease_seconds',7200)))
            if not matches(read_json(directory/'offloaded.json'),ready):raise RuntimeError('Offload receipt mismatch')
            # Do not trust a historical receipt after a worker restart.
            _,_,token=controller.ready()
            if any(set(s['states'].values())!={'checkpointed'} for s in controller.snapshots(token).values()):
                raise RuntimeError('Offload state no longer holds across every node')
            return 0
