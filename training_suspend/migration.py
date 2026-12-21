"""Journaled ownership transfer for a live trainer and dedicated Redis.

The scheduler must already be fenced and stopped. This module signals only the
old launcher/supervisor, never training workers or Redis. A replacement owner
must acknowledge adoption before it can restore or restart training.
"""
from pathlib import Path
import os
import signal
import subprocess
import sys
import time

import psutil

from .protocol import atomic_write,read_json,process_identity,validate_process,exclusive,matches
from .adoption import ExistingProcess


def alive(identity):
    try:validate_process(identity);return True
    except (OSError,RuntimeError):return False


def signal_owner(identity,signum):
    process=psutil.Process(identity['pid']);validate_process(identity);process.send_signal(signum)


def check_holds(root,active):
    if any(p.exists() for p in (root/'hold',root/'stop.request',active/'hold')):
        raise RuntimeError('Explicit hold/stop prohibits controller migration')
    ready=active/'suspend_ready.json'
    if ready.exists():
        resumed=active/'resumed.json'
        if not resumed.exists() or not matches(read_json(resumed),read_json(ready)):
            raise RuntimeError('Controller migration requires an actively running trainer')


def capture(root):
    launcher=read_json(root/'launcher.json')['identity']
    supervisor=read_json(root/'supervisor.json')
    active=Path(read_json(root/'active.json')['control_dir']).resolve()
    if not active.is_relative_to(root):raise RuntimeError('Trainer escaped managed root')
    if Path(read_json(active/'managed.json')['supervisor_root']).resolve()!=root:
        raise RuntimeError('Trainer managed-root identity mismatch')
    check_holds(root,active)
    for identity in (launcher,supervisor['owner'],supervisor['launcher']):validate_process(identity)
    parent=psutil.Process(launcher['pid']);children=parent.children()
    argv=parent.cmdline()
    if argv[1:3]!=['-m','training_suspend.launcher']:
        raise RuntimeError('Unsupported legacy resource-launcher command')
    if psutil.Process(supervisor['owner']['pid']).ppid()!=parent.pid:
        raise RuntimeError('Supervisor is not owned by recorded resource launcher')
    remaining=[p for p in children if p.pid!=supervisor['owner']['pid']]
    prior=None
    if '--adopt' in argv:
        prior=read_json(argv[argv.index('--adopt')+1])
        if (prior['phase']!='adopted' or prior.get('new_launcher')!=launcher
                or Path(prior['control_root']).resolve()!=root or prior['kvs']!=(root/'kvs.txt').read_text()):
            raise RuntimeError('Existing resource-adoption receipt does not match launcher')
        validate_process(prior['redis'])
        if any(p.pid!=prior['redis']['pid'] for p in remaining):
            raise RuntimeError('Unexpected children alongside adopted Redis')
        redis=psutil.Process(prior['redis']['pid'])
    else:
        if len(remaining)!=1:raise RuntimeError('Ambiguous dedicated Redis ownership')
        redis=remaining[0]
    if not Path(redis.exe()).name.startswith('redis-server'):
        raise RuntimeError('Resource launcher child is not dedicated Redis')
    trainer=supervisor['launcher']
    if psutil.Process(trainer['pid']).ppid()!=supervisor['owner']['pid']:
        receipts=[prior] if prior else []
        supervisor_argv=psutil.Process(supervisor['owner']['pid']).cmdline()
        if '--adopt' in supervisor_argv:
            receipts.append(read_json(supervisor_argv[supervisor_argv.index('--adopt')+1]))
        if not any(d and d.get('phase')=='adopted' and d.get('trainer')==trainer
                and Path(d['control_root']).resolve()==root
                and (d.get('new_launcher')==launcher or
                     d.get('supervisor_only') and d.get('old_launcher')==launcher) for d in receipts):
            raise RuntimeError('Training launcher has no matching surviving-owner receipt')
    tree=[trainer,*[process_identity(p.pid) for p in psutil.Process(trainer['pid']).children(recursive=True)]]
    ranks=read_json(active/'launch.json')['ranks']
    if not ranks or any(not any(all(rank.get(k)==v for k,v in p.items()) for p in tree) for rank in ranks):
        raise RuntimeError('Ranks outside managed trainer tree')
    environment=parent.environ()
    return dict(control_root=str(root),phase='prepared',old_launcher=launcher,
        old_supervisor=supervisor['owner'],supervisor_record=supervisor,trainer=trainer,
        trainer_processes=tree,redis=process_identity(redis.pid),ranks=ranks,active=str(active),
        kvs=(root/'kvs.txt').read_text(),argv=argv,cwd=parent.cwd()),environment


def launch(journal):
    """Detached exec gate; inherited lock prevents duplicate replacement owners."""
    journal=Path(journal);document=read_json(journal)
    with (journal.parent/'launch.lock').open('a') as lock:
        import fcntl
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        os.set_inheritable(lock.fileno(),True)
        atomic_write(journal.parent/'replacement.json',process_identity())
        env=read_json(journal.parent/'environment.json')
        command=list(document['argv']);split=command.index('--')
        if '--adopt' in command[:split]:
            index=command.index('--adopt');del command[index:index+2];split=command.index('--')
        command=[*command[:split],'--adopt',str(journal),*command[split:]]
        os.chdir(document['cwd'])
        os.execve(command[0],command,env)


def _migrate(root,operation,store,owner):
    from eval_scheduler.watchdog_recovery import runner_lifetime
    root=Path(root).resolve();operation=Path(operation).resolve()
    operation.mkdir(parents=True,exist_ok=True,mode=0o700)
    os.chmod(operation,0o700)
    path=operation/'migration.json'
    with exclusive(operation/'migration.lock'),runner_lifetime(store,timeout=10):
        with store._transaction() as db:
            fence=db.execute('SELECT owner FROM watchdog_fence WHERE singleton=1').fetchone()
            if not fence or fence[0]!=owner or not store.get_admin_lock():
                raise RuntimeError('Controller migration requires the owned scheduler fence')
        if path.exists():document=read_json(path)
        else:
            document,environment=capture(root)
            atomic_write(operation/'environment.json',environment)
            atomic_write(path,document)
        if document['control_root']!=str(root):raise RuntimeError('Migration root identity mismatch')
        if document['phase']=='adopted':
            validate_process(read_json(root/'launcher.json')['identity'])
            validate_process(read_json(root/'supervisor.json')['owner'])
            return document
        active=Path(document['active'])
        if document['phase'] in ('prepared','frozen'):
            check_holds(root,active)
            # Freeze the outer waiter first so it cannot tear down Redis when
            # the old supervisor exits. The trainer keeps running throughout.
            for identity in (document['old_launcher'],document['old_supervisor']):
                if alive(identity):signal_owner(identity,signal.SIGSTOP)
                elif document['phase']=='prepared':raise RuntimeError('Owner died before transfer snapshot')
            document['phase']='frozen';atomic_write(path,document)
            with exclusive(active/'controller.lock'),exclusive(active/'requests.lock'):
                check_holds(root,active)
                for identity in (document['trainer'],document['redis'],*document['ranks']):validate_process(identity)
                for identity in (document['old_supervisor'],document['old_launcher']):
                    if alive(identity):signal_owner(identity,signal.SIGKILL)
                end=time.monotonic()+10
                while any(alive(p) for p in (document['old_supervisor'],document['old_launcher'])):
                    if time.monotonic()>=end:raise RuntimeError('Old resource owners did not exit')
                    time.sleep(.05)
            document['phase']='parents_stopped';atomic_write(path,document)
        if document['phase'] in ('parents_stopped','launching'):
            for identity in (document['trainer'],document['redis']):validate_process(identity)
            document['phase']='launching';atomic_write(path,document)
            receipt=operation/'replacement.json'
            replacement=read_json(receipt) if receipt.exists() else None
            if replacement is None or not alive(replacement):
                with (operation/'launcher.log').open('ab') as log:
                    subprocess.Popen([sys.executable,'-m','training_suspend.migration','--launch',str(path)],
                        cwd=document['cwd'],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            end=time.monotonic()+30
            while time.monotonic()<end:
                launcher=read_json(root/'launcher.json')['identity']
                supervisor=read_json(root/'supervisor.json')
                replacement=read_json(receipt) if receipt.exists() else None
                if (replacement and launcher==replacement and alive(launcher)
                        and supervisor['owner']!=document['old_supervisor'] and alive(supervisor['owner'])
                        and supervisor['launcher']==document['trainer']
                        and 'training-recovery-v1' in supervisor.get('capabilities',[])):
                    # These records are written only while holding their lifetime
                    # locks. Persist commit before the supervisor begins acting.
                    document.update(phase='adopted',new_launcher=launcher,
                        new_supervisor=supervisor['owner'],adopted_at=time.time())
                    atomic_write(path,document)
                    return document
                time.sleep(.1)
            raise TimeoutError('Replacement controller did not acknowledge adoption; resources preserved')
        return document


def migrate(root,operation,store,owner):
    try:return _migrate(root,operation,store,owner)
    except BaseException:
        path=Path(operation)/'migration.json'
        if path.exists():
            document=read_json(path)
            # Before either parent is killed, aborting the transfer is reversible.
            if document['phase'] in ('prepared','frozen') and all(alive(document[k]) for k in ('old_launcher','old_supervisor')):
                for key in ('old_supervisor','old_launcher'):signal_owner(document[key],signal.SIGCONT)
                document['phase']='prepared';atomic_write(path,document)
        raise


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--launch',type=Path,required=True)
    launch(parser.parse_args().launch)
