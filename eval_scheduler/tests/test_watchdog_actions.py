import json
from pathlib import Path

from eval_scheduler.watchdog import advance,DEFAULTS
from eval_scheduler.watchdog_actions import tick,worker
from training_suspend.protocol import atomic_write,read_json


def setup(tmp_path,action='recover_scheduler'):
    root=tmp_path/'state';root.mkdir()
    cfg={**DEFAULTS,'state_dir':str(root),'repo_root':str(Path.cwd())}
    sample=dict(phase='scheduler',phase_id='scheduler',counters={})
    state=advance({},sample,0,cfg);state=advance(state,sample,600,cfg)
    state['actions_required']=[action]
    return root,cfg,sample,state


def test_budget_survives_health_write_loss_and_phase_changes(tmp_path):
    root,cfg,sample,state=setup(tmp_path);launched=[]
    old=json.loads(json.dumps(state))
    tick('cfg',cfg,state,sample,600,launch_fn=lambda *args:launched.append(args))
    current=read_json(root/'actions/current.json')
    atomic_write(root/'actions'/current['id']/'result.json',dict(status='failed',error='test'))
    state=tick('cfg',cfg,old,sample,660,launch_fn=lambda *args:launched.append(args))
    assert state['incident']['attempts']==1 and len(launched)==1
    changed=dict(phase='evaluation',phase_id='evaluation:checkpoint',counters={})
    state=advance(state,changed,1200,cfg)
    assert state['incident']['id']==old['incident']['id']
    state['actions_required']=['recover_evaluation']
    tick('cfg',cfg,state,changed,1200,launch_fn=lambda *args:launched.append(args))
    assert state['incident']['attempts']==2 and len(launched)==2
    current=read_json(root/'actions/current.json')
    atomic_write(root/'actions'/current['id']/'result.json',dict(status='failed'))
    tick('cfg',cfg,state,changed,1201,launch_fn=lambda *args:launched.append(args))
    tick('cfg',cfg,state,changed,1800,launch_fn=lambda *args:launched.append(args))
    assert len(launched)==2 and state['incident']['status']=='exhausted'


def test_dead_helper_resumes_same_journal_with_bounded_launches(tmp_path):
    root,cfg,sample,state=setup(tmp_path);calls=[]
    launch=lambda config,path,cfg:calls.append(str(path))
    tick('cfg',cfg,state,sample,600,launch_fn=launch)
    tick('cfg',cfg,state,sample,660,launch_fn=launch)
    assert len(calls)==1
    tick('cfg',cfg,state,sample,720,launch_fn=launch)
    assert calls==[calls[0],calls[0]]
    tick('cfg',cfg,state,sample,900,launch_fn=launch)
    assert len(calls)==2 and 'budget exhausted' in state['action_error']
    assert read_json(root/'actions/budgets.json')[state['incident']['id']]['attempts']==1


def test_interrupted_owned_operation_is_resumed_not_replaced(tmp_path):
    root,cfg,sample,state=setup(tmp_path);calls=[]
    launch=lambda config,path,cfg:calls.append(str(path))
    tick('cfg',cfg,state,sample,600,launch_fn=launch)
    current=read_json(root/'actions/current.json')
    atomic_write(root/'actions'/current['id']/'result.json',dict(status='interrupted'))
    state['waiting']='explicit scheduler stop'
    tick('cfg',cfg,state,sample,720,launch_fn=launch)
    assert len(calls)==1
    state['waiting']='administrative fence'
    tick('cfg',cfg,state,sample,780,launch_fn=launch)
    assert calls==[calls[0],calls[0]]
    assert not (root/'actions'/current['id']/'result.json').exists()


def test_deadline_reserves_cleanup_and_runs_after_retry_budget_exhausted(tmp_path):
    root,cfg,sample,state=setup(tmp_path)
    pause=dict(identity='checkpoint1',started_at=0)
    sample=dict(phase='evaluation',phase_id='eval',counters={},pause=pause)
    state=advance({},sample,0,cfg)
    state=advance(state,sample,600,cfg)
    state['incident']['attempts']=2
    state=advance(state,sample,2699,cfg)
    assert 'defer_evaluation' not in state['actions_required']
    state=advance(state,sample,2700,cfg)
    assert state['pause']['deadline']==3600 and state['pause']['cleanup_at']==2700
    assert state['actions_required']==['defer_evaluation']
    calls=[]
    tick('cfg',cfg,state,sample,2700,launch_fn=lambda *args:calls.append(args))
    current=read_json(root/'actions/current.json')
    result=root/'actions'/current['id']/'result.json'
    atomic_write(result,dict(status='completed',deferred_pause='checkpoint1',manifest='repair.json'))
    tick('cfg',cfg,state,sample,3060,launch_fn=lambda *args:calls.append(args))
    tick('cfg',cfg,state,sample,3120,launch_fn=lambda *args:calls.append(args))
    assert state['deferred_evaluations']==['checkpoint1'] and len(calls)==1
    assert read_json(root/'actions'/current['id']/'intent.json')['sample']['pause']['started_at']==0


def test_failed_terminal_cleanup_cannot_restart_forever(tmp_path):
    root,cfg,sample,state=setup(tmp_path,'defer_evaluation')
    sample['pause']=dict(identity='checkpoint1',started_at=0);calls=[]
    launch=lambda *args:calls.append(args)
    for now in (3000,3120,3240):
        tick('cfg',cfg,state,sample,now,launch_fn=launch)
        current=root/'actions/current.json'
        if current.exists():
            entry=read_json(current)
            atomic_write(root/'actions'/entry['id']/'result.json',dict(status='failed'))
            tick('cfg',cfg,state,sample,now+1,launch_fn=launch)
    assert len(calls)==2 and 'budget exhausted' in state['action_error']


def test_training_release_requires_matching_cuda_receipt_and_step_advancement(tmp_path):
    from eval_scheduler.watchdog_actions import training_release
    from eval_scheduler.store import SQLiteJobStore
    from eval_scheduler.model import Job,Action
    store=SQLiteJobStore(tmp_path/'db')
    store.import_jobs([Job('next',Action.TRAIN_UNTIL_STEP,'test','next')])
    root=tmp_path/'control';active=root/'active';active.mkdir(parents=True)
    atomic_write(root/'active.json',dict(control_dir=str(active)))
    ready=dict(job_id='trainer',generation=1,step=10)
    atomic_write(active/'suspend_ready.json',ready)
    atomic_write(active/'resumed.json',{**ready,'generation':2})
    sample=dict(phase='training',active_run=str(root),counters={'optimizer_step':11})
    pause=dict(control_root=str(root),identity=f'{active}:1',started_at=0)
    calls=[]
    def sleep(_):
        calls.append(1)
        atomic_write(active/'resumed.json',ready)
        sample['counters']['optimizer_step']+=1
    result=training_release(dict(database=str(store.path)),pause,probe_fn=lambda _:sample,now_fn=lambda:100,sleep_fn=sleep)
    assert len(calls)==2 and result['optimizer_step']==13


def test_training_release_never_invents_success_for_missing_progress(tmp_path):
    import pytest
    from eval_scheduler.watchdog_actions import training_release
    from eval_scheduler.store import SQLiteJobStore
    from eval_scheduler.model import Job,Action
    store=SQLiteJobStore(tmp_path/'db')
    store.import_jobs([Job('next',Action.TRAIN_UNTIL_STEP,'test','next')])
    with pytest.raises(RuntimeError,match='persisted evaluation deadline'):
        training_release(dict(database=str(store.path)),dict(started_at=0,control_root='old'),
            probe_fn=lambda _:dict(phase='waiting'),now_fn=lambda:3600)


def test_unkillable_helper_disables_recovery_without_spawning_competitor(tmp_path,monkeypatch):
    from eval_scheduler import watchdog_actions as actions
    root,cfg,sample,state=setup(tmp_path);calls=[]
    tick('cfg',cfg,state,sample,600,launch_fn=lambda *args:calls.append(args))
    entry=read_json(root/'actions/current.json')
    atomic_write(root/'actions'/entry['id']/'owner.json',dict(pid=123))
    monkeypatch.setattr(actions,'alive',lambda _:True)
    monkeypatch.setattr(actions,'validate_process',lambda _:None)
    signals=[];monkeypatch.setattr(actions.os,'killpg',lambda *args:signals.append(args))
    tick('cfg',cfg,state,sample,1201,launch_fn=lambda *args:calls.append(args))
    tick('cfg',cfg,state,sample,1261,launch_fn=lambda *args:calls.append(args))
    assert len(signals)==1 and len(calls)==1
    assert (root/'disable').exists() and 'Unkillable' in state['action_error']


def test_supervisor_replacement_requires_useful_progress(tmp_path):
    from training_suspend.protocol import process_identity
    from eval_scheduler.watchdog_actions import controller_progress
    samples=iter([
        dict(phase='controller',active_run=str(tmp_path),counters={}),
        dict(phase='training',active_run=str(tmp_path),counters={'optimizer_step':10}),
        dict(phase='training',active_run=str(tmp_path),counters={'optimizer_step':10}),
        dict(phase='training',active_run=str(tmp_path),counters={'optimizer_step':11}),
    ])
    waits=[]
    assert controller_progress({},tmp_path,process_identity(),probe_fn=lambda _:next(samples),
                               sleep_fn=waits.append)==11
    assert len(waits)==3
