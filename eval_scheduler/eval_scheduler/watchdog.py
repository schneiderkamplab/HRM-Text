"""Opt-in, local watchdog. Filesystem/SQLite probes run in bounded children.

Observation is the default. Recovery requires a separately validated adapter;
unknown progress, ambiguous ownership and explicit holds never authorize action.
"""
from __future__ import annotations

import copy
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import uuid

from training_suspend.protocol import atomic_write, exclusive, process_identity


DEFAULTS = dict(poll_seconds=60, diagnose_seconds=300, recover_seconds=600,
                pause_seconds=3600, backoff_seconds=120, healthy_seconds=600,
                max_attempts=2, probe_timeout=30)


def configuration(path):
    cfg = json.loads(Path(path).read_text())
    cfg = {**DEFAULTS, **cfg}
    for key in DEFAULTS:
        if type(cfg[key]) not in (int, float) or not math.isfinite(cfg[key]) or cfg[key] <= 0:
            raise ValueError(f'Invalid {key}')
    if cfg['max_attempts'] != 2:
        raise ValueError('Recovery budget must be two attempts')
    if not 0 < cfg['diagnose_seconds'] < cfg['recover_seconds']:
        raise ValueError('Diagnostic threshold must precede recovery')
    for key in ('state_dir', 'plan_dir', 'database', 'repo_root'):
        if not Path(cfg[key]).is_absolute():
            raise ValueError(f'{key} must be absolute')
    if not Path(cfg['state_dir']).resolve().is_relative_to('/var/tmp'):
        raise ValueError('Watchdog journals must be local under /var/tmp')
    if cfg.get('mode', 'observe') not in ('observe', 'recover'):
        raise ValueError('Unknown watchdog mode')
    if type(cfg.get('checkpoint_limits',False)) is not bool:
        raise ValueError('checkpoint_limits must be a boolean')
    if type(cfg.get('max_checkpoints_per_pause',2)) is not int or cfg.get('max_checkpoints_per_pause',2)<1:
        raise ValueError('Invalid checkpoint admission cap')
    allowances = cfg.get('pause_seconds_by_control_root', {})
    if not isinstance(allowances, dict):
        raise ValueError('Invalid per-control evaluation allowances')
    for root, seconds in allowances.items():
        if (root not in cfg.get('control_roots', []) or not Path(root).is_absolute()
                or type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds <= 0):
            raise ValueError('Invalid per-control evaluation allowance')
    # Recovery is explicitly versioned and uses an argv, never a shell hook.
    if cfg.get('mode') == 'recover':
        if cfg.get('recovery_protocol') != 1:
            raise ValueError('Automatic recovery requires explicit recovery_protocol=1 admission')
        command=cfg.get('runner_command')
        if (not isinstance(command,list) or not command or
                any(not isinstance(part,str) or not part for part in command) or
                not Path(command[0]).is_absolute()):
            raise ValueError('Recovery requires an absolute executable and explicit runner argv')
        if '--persistent-vllm' not in command or not any(
                command[i:i+2]==['--backend','sqlite'] for i in range(len(command)-1)):
            raise ValueError('Recovery requires persistent vLLM and the SQLite runner')
        environment=cfg.get('runner_environment',{})
        for key in ('TMPDIR','EVAL_SCHEDULER_TMP_ROOT'):
            value=environment.get(key,'')
            if not Path(value).is_absolute() or not Path(value).is_relative_to('/var/tmp') or '..' in Path(value).parts:
                raise ValueError('Recovery scratch must be explicitly isolated under /var/tmp')
        if not environment.get('PATH'):
            raise ValueError('Recovery requires the validated executable PATH')
        if any(not Path(value).is_absolute() for value in cfg.get('control_roots',[])):
            raise ValueError('Managed control roots must be absolute')
    return cfg


def advance(previous, sample, now, cfg):
    """Pure incident state machine. Only strictly increasing counters prove work.

    Counter keys include run/phase identity. New identities establish baselines,
    never progress. Pause identity and original timestamp survive every restart.
    """
    state = copy.deepcopy(previous)
    state.update(schema_version=1, updated_at=now, mode=cfg.get('mode', 'observe'),
                 phase=sample.get('phase', 'unknown'), error=sample.get('error'),
                 waiting=sample.get('waiting'), active_run=sample.get('active_run'))
    state.setdefault('deferred_evaluations', [])
    state.setdefault('phases', {})
    state.setdefault('pauses', {})
    actions = []
    pause = sample.get('pause')
    if pause:
        allowance = cfg.get('pause_seconds_by_control_root', {}).get(pause.get('control_root'))
        if allowance is not None:
            cfg = {**cfg, 'pause_seconds': allowance}
    if pause:
        identity = pause['identity']
        remembered = state['pauses'].get(identity)
        start = pause.get('started_at')
        if not isinstance(start, (float, int)) or not math.isfinite(start) or start > now:
            state['error'] = 'Ambiguous suspension start; no fresh allowance granted'
        else:
            if remembered:
                start = min(start, remembered['started_at'])
            reserve=min(cfg.get('cleanup_seconds',900),cfg['pause_seconds']/4)
            state['pauses'][identity] = dict(remembered or {},started_at=start, deadline=start+cfg['pause_seconds'],
                                             cleanup_at=start+cfg['pause_seconds']-reserve)
            state['pause'] = dict(identity=identity, **state['pauses'][identity])
    else:
        state['pause'] = None
    state['evaluation_checkpoints']=[]
    state['due_checkpoint']=None
    if pause and not state.get('error') and cfg.get('checkpoint_limits'):
        from .checkpoint_windows import advance_window
        try:advance_window(state,sample,now,cfg)
        except (ValueError,RuntimeError) as error:state['error']=str(error)
    phase_id = sample.get('phase_id', state['phase'])
    phase = state['phases'].setdefault(phase_id, dict(last_progress=now, counters={}, incident=None))
    counters = sample.get('counters', {})
    useful = any(type(v) in (int, float) and math.isfinite(v) and
                 k in phase['counters'] and v > phase['counters'][k]
                 for k, v in counters.items())
    phase['counters'] = counters
    if previous.get('waiting'):
        phase['watch_since'] = now
    if useful:
        phase['last_progress'] = now
    age = now - max(phase['last_progress'], phase.get('watch_since', phase['last_progress']))
    # An incident follows a scheduler restart/phase transition. A new phase
    # must not silently reset its two-attempt budget.
    incident = state.get('incident')
    phase['incident'] = incident
    inhibited = bool(state['error'] or state['waiting'])
    whole_expired = bool(state.get('pause') and now >= state['pause']['cleanup_at'])
    expired = whole_expired or bool(state.get('due_checkpoint'))
    exited = bool(sample.get('trainer_exited'))
    if (exited or age >= cfg['diagnose_seconds'] or expired) and incident is None and not state['waiting']:
        incident = phase['incident'] = dict(id=uuid.uuid4().hex, opened_at=now,
            attempts=0, last_attempt=None, healthy_since=None, status='diagnosing')
        actions.append('diagnose')
    if inhibited:
        if incident:
            incident['healthy_since'] = None
    if incident and not inhibited:
        if useful:
            if incident['healthy_since'] is None:
                incident['healthy_since'] = now
            if now-incident['healthy_since'] >= sample.get('recovery_healthy_seconds', cfg['healthy_seconds']) and not expired:
                incident['status'] = 'closed'
                state['last_incident'] = incident
                for known in state['phases'].values():
                    if known.get('incident',{} ) and known['incident']['id']==incident['id']:
                        known['incident']=None
                phase['incident'] = incident = None
        else:
            # One stalled polling interval breaks sustained progress.
            incident['healthy_since'] = None
        if incident and (exited or expired or age >= cfg['recover_seconds']):
            last = incident['last_attempt']
            if expired:
                # Deadline cleanup is terminal disposition of this checkpoint,
                # never another evaluation retry. It remains necessary after
                # both recovery attempts have been spent.
                actions.append('defer_evaluation' if whole_expired else 'defer_checkpoint')
            elif incident['attempts'] >= cfg['max_attempts']:
                incident['status'] = 'exhausted'
            elif last is None or now-last >= cfg['backoff_seconds']:
                incident['status'] = 'recovery_required'
                actions.append('defer_evaluation' if expired else 'recover_'+state['phase'])
    state['last_useful_progress'] = phase['last_progress']
    state['incident'] = incident
    state['phase_id'] = phase_id
    state['actions_required'] = actions
    return state


def tail(path, limit=262144):
    try:
        with Path(path).open('rb') as stream:
            stream.seek(0, 2)
            stream.seek(max(0, stream.tell()-limit))
            return stream.read(limit).decode(errors='replace')
    except FileNotFoundError:
        return ''


def retired_disk_handoff(root, ready):
    """Recognize a scheduled model switch after its resource launcher exited."""
    from training_suspend.protocol import read_json, matches
    try:
        return ((root/'hold').read_text() == 'Scheduled model switch; resume from disk\n'
                and (root/'stop.request').read_text() == 'Scheduled model switch\n'
                and matches(read_json(root/'disk_handoff.owner.json'), ready))
    except (OSError, ValueError, KeyError):
        return False


def probe(cfg):
    """Read only pinned files and bounded DB rows; never recurse through artifacts."""
    import re
    import sqlite3
    from .monitor import TRAINING_RATE_RE, TQDM_TEXT_RE, ANSI_RE
    from training_suspend.protocol import read_json, matches, validate_process
    plan = Path(cfg['plan_dir'])
    marker = read_json(plan/'database.json')
    if Path(marker['database']).resolve() != Path(cfg['database']).resolve():
        raise ValueError('Plan database identity mismatch')
    with sqlite3.connect(Path(cfg['database']).as_uri()+'?mode=ro', uri=True, timeout=2) as db:
        db.row_factory = sqlite3.Row
        locked = bool(db.execute('SELECT locked FROM administration WHERE singleton=1').fetchone()[0])
        rows = db.execute("SELECT job_id,definition,log_dir,token FROM jobs WHERE status='running' ORDER BY position LIMIT 257").fetchall()
        if len(rows) > 256:
            raise ValueError('Active claims exceed bounded probe capacity')
        done = dict(db.execute("SELECT json_extract(definition,'$.action'),COUNT(*) FROM jobs WHERE status='done' GROUP BY 1").fetchall())
        runnable=False;publication_retry_at=None
        if not rows:
            from .store import readonly_ready_sql
            runnable=db.execute(readonly_ready_sql(db),{'limit':1,'now':time.time()}).fetchone() is not None
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='publication_retry'").fetchone():
                publication_retry_at=db.execute("SELECT MIN(p.ready_at) FROM publication_retry p JOIN jobs j ON j.job_id=p.job_id "
                    "WHERE j.status='pending' AND p.ready_at>?",(time.time(),)).fetchone()[0]
    sample = dict(phase='waiting', phase_id='waiting', counters={}, active_run=None,
                  waiting='administrative fence' if locked else None, claims=[])
    if (plan/'stop.request').exists():
        sample['waiting'] = 'explicit scheduler stop'
    training = []
    for row in rows:
        definition = json.loads(row['definition'])
        # Job row metadata uses JSON text in serialized definitions.
        metadata = definition.get('metadata_json', definition.get('metadata', {}))
        if isinstance(metadata, str):
            metadata = json.loads(metadata or '{}')
        action = definition['action']
        sample['claims'].append(dict(job_id=row['job_id'], token=row['token'], action=action))
        if action == 'train_until_step':
            training.append((row, metadata))
    if len(training) > 1:
        raise ValueError('Multiple training claims')
    pauses = []
    for value in cfg.get('control_roots', []):
        root = Path(value)
        if not (root/'active.json').exists():
            continue
        active = Path(read_json(root/'active.json')['control_dir'])
        if not active.is_relative_to(root):
            raise ValueError('Active trainer outside managed control root')
        ready_path = active/'suspend_ready.json'
        if not ready_path.exists():
            continue
        ready = read_json(ready_path)
        if (active/'resumed.json').exists() and matches(read_json(active/'resumed.json'), ready):
            continue
        # Ignore historical dead roots; restart_pending is a live disk handoff.
        try:
            validate_process(read_json(root/'launcher.json')['identity'])
        except (OSError, RuntimeError):
            if retired_disk_handoff(root, ready):
                continue
            if not (root/'restart_pending.json').exists():
                continue
        hold = root/'hold'
        if (active/'hold').exists() or (hold.exists() and hold.read_text() != 'scheduler owns evaluation interval\n'):
            sample['waiting'] = 'explicit training hold'
        pauses.append(dict(identity=f"{active}:{ready['generation']}", started_at=ready.get('ready_at'),
                           control_root=str(root), step=ready['step'],
                           checkpoint=ready['checkpoint'],ckpt_path=str(Path(ready['checkpoint']).parent),
                           ckpt_tag=read_json(ready['checkpoint'])['tag']))
    if not pauses and not training:
        # Final boundaries have no surviving suspended trainer. Their immutable
        # handoff receipt still owns the evaluation allowance until GPU work for
        # that exact checkpoint is terminal. Never revive historical clocks merely
        # because unrelated CPU publication remains unfinished.
        with sqlite3.connect(Path(cfg['database']).as_uri()+'?mode=ro',uri=True,timeout=2) as db:
            for value in cfg.get('control_roots',[]):
                path=Path(value)/'evaluation-pause.json'
                if not path.exists():continue
                receipt=read_json(path)
                if not receipt.get('final_boundary'):continue
                if Path(receipt['control_root']).resolve()!=Path(value).resolve():
                    raise ValueError('Final pause control-root identity mismatch')
                from .deadline import EVALUATION
                actions=tuple(a.value for a in EVALUATION)
                remaining=db.execute("SELECT 1 FROM jobs WHERE status IN ('pending','running') "
                    "AND json_extract(definition,'$.action') IN ("+','.join('?' for _ in actions)+") "
                    "AND json_extract(json_extract(definition,'$.metadata_json'),'$.ckpt_path')=? "
                    "AND json_extract(json_extract(definition,'$.metadata_json'),'$.ckpt_tag')=? LIMIT 1",
                    (*actions,receipt['ckpt_path'],receipt['ckpt_tag'])).fetchone()
                if remaining:
                    pauses.append(receipt)
                    root=Path(value)
                    if (root/'hold').exists() or (root/'stop.request').exists():
                        sample['waiting']='explicit training hold/stop'
    if len(pauses) > 1:
        raise ValueError('Ambiguous concurrent suspension roots')
    if pauses:
        sample['pause'] = pauses[0]
    if training and not pauses:
        row, metadata = training[0]
        root = Path(metadata['cooperative_training']['control_root'])
        if str(root) not in cfg['control_roots']:
            raise ValueError('Unconfigured trainer root')
        text = ANSI_RE.sub('', tail(root/'training.log'))
        from training_suspend.progress import optimizer_step
        step = optimizer_step(text)
        sample.update(phase='training', phase_id='training:'+str(root), active_run=str(root))
        exit_path=root/'trainer-exited.json'
        if exit_path.exists():
            owner=read_json(root/'supervisor.json');exited=read_json(exit_path)
            if exited.get('launcher')==owner['launcher'] and exited.get('supervisor')==owner['owner']:
                validate_process(owner['owner'])
                sample['trainer_exited']=True
        sample['checkpoint_root']=metadata.get('ckpt_path')
        policy_path=root/'watchdog-policy.json'
        policy=read_json(policy_path) if policy_path.exists() else {}
        if policy.get('recovery_healthy_seconds') is not None:
            seconds=policy['recovery_healthy_seconds']
            if type(seconds) not in (int,float) or not 120 <= seconds <= 3600:
                raise ValueError('Invalid training recovery health interval')
            sample['recovery_healthy_seconds']=seconds
        sample['needs_enrollment']=not (policy.get('enabled') and policy.get('state_dir')==cfg['state_dir']
                                           and (root/'recovery-contract.json').exists())
        if step is not None:
            sample['counters']['optimizer_step'] = step
            if sample['checkpoint_root'] and (root/'active.json').exists():
                from training_suspend.progress import checkpoint_counters
                active=Path(read_json(root/'active.json')['control_dir'])
                ranks=read_json(active/'launch.json')['ranks']
                counters,writing=checkpoint_counters(sample['checkpoint_root'],step,len(ranks))
                sample['counters'].update(counters)
                if writing and not sample.get('trainer_exited'):
                    sample.update(phase='checkpoint',phase_id='checkpoint:'+str(root)+':'+writing)
        else:
            sample['error'] = 'No measurable optimizer-step evidence'
        if (root/'hold').exists() or (root/'stop.request').exists():
            sample['waiting'] = 'explicit training hold/stop'
        exit_path=root/'supervisor-exited.json'
        if exit_path.exists():
            exited=read_json(exit_path);owner=read_json(root/'supervisor.json')
            launcher=read_json(root/'launcher.json')
            if exited['supervisor']==owner['owner'] and exited['launcher']==launcher['identity']:
                validate_process(launcher['identity'])
                try:validate_process(owner['owner'])
                except (FileNotFoundError,ProcessLookupError,RuntimeError):
                    sample.update(phase='controller',phase_id='controller:'+str(root),counters={})
                    if 'supervisor-recovery-v1' not in launcher.get('capabilities',[]):
                        sample['error']='Resource launcher lacks supervisor replacement support'
    else:
        gpu_actions = {'export_hf','eval_standard','eval_dfm','eval_dfm_ifeval','eval_euroeval','eval_euroeval_batched_ifeval'}
        gpu = [r for r in rows if json.loads(r['definition'])['action'] in gpu_actions]
        phase = 'evaluation' if gpu or pauses else 'publication' if rows else 'waiting'
        if gpu and all(json.loads(r['definition'])['action']=='export_hf' for r in gpu):
            phase='export'
        sample.update(phase=phase, phase_id=phase+':'+(pauses[0]['identity'] if pauses else 'queue'))
        sample['counters'] = {f'done:{a}': n for a,n in done.items()
                              if (a in gpu_actions) == (phase in ('evaluation','export'))}
        for row in gpu:
            definition=json.loads(row['definition'])
            if definition['action']=='export_hf':
                metadata=definition.get('metadata_json',definition.get('metadata',{}))
                if isinstance(metadata,str):metadata=json.loads(metadata)
                destination=metadata.get('hf_export_dir') or metadata.get('standard_hf_export_dir') or metadata.get('hrm_hf_export_dir')
                if destination:
                    from .phase_progress import export_counters
                    counters=export_counters(plan/'owners'/'jobs'/row['token'],destination)
                    sample['counters'].update({row['job_id']+':'+row['token']+':'+key:value for key,value in counters.items()})
            # These files carry numerical task progress, not mtime heartbeats.
            for filename in ('client.log', 'dfm-evals.log', 'batched_ifeval.log', 'euroeval.log', 'eval.log', 'export_hf.log'):
                entries = list(TQDM_TEXT_RE.finditer(ANSI_RE.sub('', tail(Path(row['log_dir'])/filename))))
                if entries:
                    sample['counters'][row['job_id']+':'+row['token']+':'+filename] = int(entries[-1]['done'])
        if phase == 'waiting' and not sample['waiting']:
            if runnable:
                sample.update(phase='scheduler',phase_id='scheduler:'+str(plan))
            else:
                sample['waiting'] = ('publication retry backoff' if publication_retry_at else
                    'no running claims; unmet prerequisites')
    runtime = read_json(plan/'runtime.json')
    relevant_root=sample.get('active_run') or (sample.get('pause') or {}).get('control_root')
    if relevant_root:
        # A lost resource owner cannot be inferred from a still advancing log.
        # Its Redis/children may survive; only the owned supervisor-replacement
        # protocol is recoverable. Never invent a fresh launcher for this case.
        if not (sample.get('pause') or {}).get('final_boundary'):
            try:
                validate_process(read_json(Path(relevant_root)/'launcher.json')['identity'])
            except (OSError,RuntimeError,KeyError) as error:
                sample['error']='Managed resource launcher identity unavailable: '+str(error)
        for name in ('restore-controller-blocked.json','disk-fallback-blocked.json','supervisor-recovery-blocked.json','recovery-probe-blocked.json'):
            blocked=Path(relevant_root)/name
            if blocked.exists():
                record=read_json(blocked)
                sample['error']=name+': '+str(record.get('reason',record.get('error','reconciliation required')))
                break
    if sample['phase']=='scheduler' and not sample.get('waiting'):
        sample['counters'].update(runtime.get('startup_progress',{}))
        admission=runtime.get('admission_wait') or {}
        if (admission.get('reason')=='insufficient_gpu_headroom'
                and 0<=time.time()-admission.get('checked_at',0)<=2*cfg.get('poll_seconds',60)):
            sample['waiting']='external GPU occupancy or insufficient free GPU memory'
    if sample['phase']=='evaluation':
        from .inference_progress import sample_runtime
        counters,errors=sample_runtime(runtime,{row['job_id'] for row in rows})
        sample['counters'].update(counters)
        sample['metrics_errors']=errors
    try:
        if runtime.get('process_identity'):
            validate_process(runtime['process_identity'])
        else:
            identity=cfg.get('initial_runner_identity')
            if not identity or identity['pid']!=runtime['pid']:
                raise RuntimeError('Legacy scheduler process identity is ambiguous')
            validate_process(identity)
        sample['scheduler_alive'] = True
    except (OSError, RuntimeError):
        sample['scheduler_alive'] = False
        sample.update(phase='scheduler', phase_id='scheduler:'+str(plan), counters={})
        if (sample.get('waiting') or '').startswith('no running'):
            sample['waiting'] = None
    sample['sampled_at'] = time.time()
    if cfg.get('checkpoint_limits') and sample.get('pause'):
        from .checkpoint_windows import sample_groups
        with sqlite3.connect(Path(cfg['database']).as_uri()+'?mode=ro',uri=True,timeout=2) as db:
            db.row_factory=sqlite3.Row
            sample['evaluation_groups']=sample_groups(db,sample['pause'],runtime)
    return sample


def bounded_probe(config_path, cfg):
    # communicate(timeout) is not sufficient: killing a process blocked in D
    # state then waiting without a timeout can hang the watchdog itself.
    proc = subprocess.Popen([sys.executable, '-m', 'eval_scheduler.watchdog', 'probe', str(config_path)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try:
        out, err = proc.communicate(timeout=cfg['probe_timeout'])
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        try:
            proc.communicate(timeout=1)
        except subprocess.TimeoutExpired:
            # Do not spawn more blocked probes on subsequent ticks.
            raise RuntimeError(f'Probe {proc.pid} unkillable; watchdog must stop')
        return dict(phase='unknown', error='Bounded probe timed out')
    if proc.returncode:
        return dict(phase='unknown', error=err.decode(errors='replace')[-2000:])
    return json.loads(out)


def run(config_path, *, once=False):
    cfg = configuration(config_path)
    root = Path(cfg['state_dir'])
    root.mkdir(parents=True, exist_ok=True)
    with exclusive(root/'watchdog.lock'):
        atomic_write(root/'owner.json', process_identity())
        state_path = root/'health.json'
        state = json.loads(state_path.read_text()) if state_path.exists() else {}
        while not (root/'disable').exists():
            started = time.monotonic()
            try:
                sample = bounded_probe(config_path, cfg)
            except RuntimeError as error:
                atomic_write(root/'disable', str(error))
                atomic_write(root/'probe-failure.json', dict(error=str(error), updated_at=time.time()))
                raise
            state = advance(state, sample, time.time(), cfg)
            state['database'] = cfg['database']
            state['plan_dir'] = cfg['plan_dir']
            if 'diagnose' in state['actions_required']:
                atomic_write(root/f"incident-{state['incident']['id']}.json", dict(health=state, evidence=sample))
            atomic_write(state_path, state)
            if cfg.get('mode')=='recover':
                from .watchdog_actions import tick
                # Persist the incident identity before spending a durable budget
                # or launching a helper. Recovery remains explicitly opt-in.
                state=tick(config_path,cfg,state,sample)
                atomic_write(state_path,state)
            if once:
                return state
            time.sleep(max(0, cfg['poll_seconds']-(time.monotonic()-started)))


def supervise(config_path):
    cfg = configuration(config_path)
    root = Path(cfg['state_dir']); root.mkdir(parents=True, exist_ok=True)
    with exclusive(root/'supervisor.lock'):
        atomic_write(root/'supervisor.json', process_identity())
        failures = 0
        while not (root/'disable').exists():
            start = time.monotonic()
            proc = subprocess.Popen([sys.executable, '-m', 'eval_scheduler.watchdog', 'run', str(config_path)])
            result = proc.wait()
            if result == 0:
                return
            failures = 1 if time.monotonic()-start >= 600 else failures+1
            atomic_write(root/'supervisor-health.json', dict(failures=failures, exit_code=result, updated_at=time.time()))
            if failures >= 5:
                raise RuntimeError('Repeated watchdog failure; supervisor stopped safely')
            time.sleep(min(60, 2**failures))


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['run','once','probe','status','supervise'])
    parser.add_argument('config', type=Path)
    args = parser.parse_args()
    if args.command == 'probe':
        print(json.dumps(probe(configuration(args.config))))
    elif args.command == 'status':
        cfg = configuration(args.config)
        print((Path(cfg['state_dir'])/'health.json').read_text())
    elif args.command == 'supervise':
        supervise(args.config)
    else:
        run(args.config, once=args.command == 'once')


if __name__ == '__main__':
    main()
