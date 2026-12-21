import copy
import json
import pickle
from pathlib import Path
from types import SimpleNamespace

import pytest

from eval_scheduler.checkpoint_windows import key,sample_groups
from eval_scheduler.watchdog import advance,DEFAULTS
from eval_scheduler.model import Action,Job,JobStatus
from eval_scheduler.store import SQLiteJobStore
from eval_scheduler.deadline import select_block,prepare_deferral
from eval_scheduler.watchdog_recovery import owned_fence
from training_suspend.protocol import atomic_write


def sample():
    def group(tag,start=None,dispatched=False):
        return dict(identity=key('/ckpt',tag),ckpt_path='/ckpt',ckpt_tag=tag,
                    started_at=start,dispatched=dispatched,remaining=1,completed=0)
    return dict(phase='evaluation',phase_id='eval',counters={},pause=dict(identity='window1',started_at=0),
                evaluation_groups=[group('old',100,True),group('new')])


def test_independent_clocks_survive_restart_and_whole_window_is_bounded():
    cfg={**DEFAULTS,'checkpoint_limits':True};s=sample()
    h=advance({},s,100,cfg)
    assert h['pause']['deadline']==7200
    s['evaluation_groups'][1].update(started_at=2000,dispatched=True)
    h=advance(json.loads(json.dumps(h)),s,2000,cfg)
    h=advance(h,s,2800,cfg)
    assert h['actions_required']==['defer_checkpoint']
    assert h['due_checkpoint']['ckpt_tag']=='old'
    assert h['evaluation_checkpoints'][1]['deadline']==5600
    s['evaluation_groups'][0]['remaining']=0
    s['evaluation_groups'][1]['started_at']=4000 # Restart cannot refresh allowance.
    h=advance(h,s,4000,cfg)
    assert h['evaluation_checkpoints'][1]['deadline']==5600
    assert 'defer_checkpoint' not in h['actions_required']
    h=advance(h,s,4700,cfg)
    assert h['due_checkpoint']['ckpt_tag']=='new'
    assert h['actions_required']==['defer_checkpoint']
    h=advance(h,s,6300,cfg)
    assert h['actions_required']==['defer_evaluation']


def test_added_checkpoint_cannot_extend_live_window():
    cfg={**DEFAULTS,'checkpoint_limits':True};s=sample();h=advance({},s,100,cfg)
    extra={**s['evaluation_groups'][0],'identity':'another'};s['evaluation_groups'].append(extra)
    h=advance(h,s,4000,cfg)
    assert h['error'] and not any(a.startswith('defer') for a in h['actions_required'])


def test_single_checkpoint_retains_original_pause_clock():
    cfg={**DEFAULTS,'checkpoint_limits':True};s=sample();s['evaluation_groups']=s['evaluation_groups'][:1]
    h=advance({},s,200,cfg)
    assert h['evaluation_checkpoints'][0]['started_at']==0
    assert h['pause']['deadline']==3600


def setup_store(tmp_path):
    checkpoint=tmp_path/'ckpt';payload=checkpoint/'fsdp2_step_10';payload.mkdir(parents=True)
    (payload/'data').write_bytes(b'abcdefgh')
    (payload/'.metadata').write_bytes(pickle.dumps(SimpleNamespace(storage_data={0:SimpleNamespace(relative_path='data',offset=0,length=8)})))
    state=checkpoint/'checkpoint_state_step_10.json';atomic_write(state,dict(step=10,tag='step_10'))
    pause=dict(identity='window10',started_at=0,checkpoint=str(state),step=10,
               ckpt_path=str(checkpoint),ckpt_tag='step_10',control_root=str(tmp_path/'control'),checkpoint_limits=True)
    window={k:pause[k] for k in ('ckpt_path','ckpt_tag','control_root')}
    md=dict(ckpt_path=str(checkpoint),ckpt_tag='step_10',external_model='test')
    jobs=[Job('current',Action.EVAL_DFM,'test','current',metadata=md),
          Job('repair',Action.EVAL_DFM,'test','repair',metadata={**md,'ckpt_tag':'step_5','evaluation_window':window}),
          Job('unrelated',Action.EVAL_DFM,'test','later',metadata={**md,'ckpt_tag':'step_20'}),
          Job('publication',Action.REPORT,'test','pub',metadata=md),
          Job('train',Action.TRAIN_UNTIL_STEP,'test','train',deps=('current','repair'),deps_mode='terminal')]
    store=SQLiteJobStore(tmp_path/'db');store.import_jobs(jobs)
    return store,pause


def test_scope_selects_original_model_inside_different_checkpoint_window(tmp_path):
    store,pause=setup_store(tmp_path)
    assert set(select_block(store,pause))=={'current','repair'}
    scope=dict(identity=key(pause['ckpt_path'],'step_5'),ckpt_path=pause['ckpt_path'],ckpt_tag='step_5')
    assert select_block(store,{**pause,'checkpoint_scope':scope})==['repair']
    # First checkpoint timeout must not release training while another is pending.
    owned_fence(store,'first');prepare_deferral(store,['repair'],owner='first',pause_identity='old',
        manifest_path=tmp_path/'repair.json',plan_dir=tmp_path);owned_fence(store,'first',False)
    assert 'train' not in [j.job_id for j in store.ready_jobs()]
    # Whole-window cleanup preserves the first checkpoint's terminal receipt.
    owned_fence(store,'whole');prepare_deferral(store,select_block(store,pause),owner='whole',pause_identity='all',
        manifest_path=tmp_path/'whole.json',plan_dir=tmp_path);owned_fence(store,'whole',False)
    assert 'train' in [j.job_id for j in store.ready_jobs()]
    assert 'unrelated' in [j.job_id for j in store.ready_jobs()]


def test_dispatch_timestamp_is_token_bound_and_counts_finished_group(tmp_path):
    store,pause=setup_store(tmp_path);claim=store.claim_jobs(['repair'])['repair']
    runtime=dict(active_jobs={'repair':dict(token=claim.token,started_at=123)})
    with store._transaction() as db:groups=sample_groups(db,pause,runtime)
    repair=next(g for g in groups if g['ckpt_tag']=='step_5')
    assert repair['started_at']==123
    runtime['active_jobs']['repair']['token']='stale'
    with store._transaction() as db:groups=sample_groups(db,pause,runtime)
    assert next(g for g in groups if g['ckpt_tag']=='step_5')['started_at'] is None
    store.finish('repair',claim.token,{'status':JobStatus.DONE})
    with store._transaction() as db:groups=sample_groups(db,pause,runtime)
    assert len(groups)==2 and next(g for g in groups if g['ckpt_tag']=='step_5')['remaining']==0


def test_per_checkpoint_action_has_distinct_journal_and_no_fresh_clock(tmp_path):
    from eval_scheduler.watchdog_actions import tick
    cfg={**DEFAULTS,'checkpoint_limits':True,'state_dir':str(tmp_path),'repo_root':str(Path.cwd())}
    s=sample();h=advance({},s,100,cfg);h=advance(h,s,2800,cfg);calls=[]
    tick('cfg',cfg,h,s,2800,launch_fn=lambda *args:calls.append(args))
    pending=json.loads((tmp_path/'actions/current.json').read_text())
    intent=json.loads((tmp_path/'actions'/pending['id']/'intent.json').read_text())
    p=intent['sample']['pause']
    assert pending['action']=='defer_checkpoint' and p['checkpoint_scope']['ckpt_tag']=='old'
    assert p['window_deadline']==7200 and p['checkpoint_scope']['deadline']==3700
    assert h['incident']['attempts']==0 # Terminal disposition is not a retry.


def test_real_workers_checkpoint_cleanup_preserves_other_checkpoint_and_publication(tmp_path):
    import os,sys,threading,time
    from eval_scheduler.database_runner import DatabaseRunner
    from eval_scheduler.cpu_budget import CpuBudget
    from eval_scheduler import runtime
    from eval_scheduler.deadline import enforce_deadline
    store,pause=setup_store(tmp_path)
    # Keep unrelated later work behind this window for a bounded campaign.
    store.update_jobs({'unrelated':{'deps':('train',)}})
    started={k:threading.Event() for k in ('repair','current','publication')}
    release=threading.Event();trained=threading.Event()
    class Pool:
        def snapshot_state(self):return {'slots':{}}
        def configured_job(self,job):return job
        def close_all(self):pass
        def reopen(self):pass
    def execute(job,*args):
        if job.job_id in ('current','repair'):
            started[job.job_id].set()
            return runtime.run_command([sys.executable,'-c','import time;time.sleep(60)'],log_path=tmp_path/(job.job_id+'.log'))
        if job.job_id=='publication':started['publication'].set();assert release.wait(15)
        if job.job_id=='train':trained.set()
        return 0
    runner=DatabaseRunner(tmp_path,store,[0,1],Pool(),execute=execute,
        cpu_budget=CpuBudget(total_cores=min(8,len(os.sched_getaffinity(0))),reserve_cores=0),
        headroom=lambda *_:True,poll_interval=.01)
    thread=threading.Thread(target=runner.run);thread.start()
    try:
        assert all(event.wait(5) for event in started.values())
        current_token=store.attempt_token('current');pub_token=store.attempt_token('publication')
        cfg=dict(database=str(store.path),plan_dir=str(tmp_path),state_dir=str(tmp_path/'watchdog'),
                 pause_seconds=60,control_roots=[])
        config=tmp_path/'config.json';atomic_write(config,cfg)
        pause.update(started_at=time.time()-50,window_deadline=time.time()+70)
        scope=dict(identity=key(pause['ckpt_path'],'step_5'),ckpt_path=pause['ckpt_path'],ckpt_tag='step_5',cleanup_at=time.time()-1)
        result=enforce_deadline(config,{**pause,'checkpoint_scope':scope},'older')
        assert result['phase']=='released'
        assert store.attempt_token('current')==current_token and store.attempt_token('publication')==pub_token
        assert not trained.is_set() and not store.get_admin_lock()
        # A subsequent whole-window timeout disposes remaining work, preserves
        # old terminal receipts, and releases training without waiting for CPU.
        result=enforce_deadline(config,pause,'whole',now=pause['window_deadline'])
        assert result['phase']=='released' and trained.wait(4)
        assert store.attempt_token('publication')==pub_token
        release.set();thread.join(5);assert not thread.is_alive()
    finally:
        release.set()
        if thread.is_alive():runner.request_stop();thread.join(8)


def test_control_scoped_allowance_preserves_start_and_other_models():
    cfg={**DEFAULTS,'checkpoint_limits':True,'pause_seconds_by_control_root':{'/h3l5':10800}}
    s=sample();s['evaluation_groups']=s['evaluation_groups'][:1];s['pause']['control_root']='/h3l5'
    h=advance({},s,100,cfg)
    assert h['pause']['deadline']==10800 and h['pause']['cleanup_at']==9900
    h=advance(json.loads(json.dumps(h)),s,4000,cfg)
    assert h['pause']['started_at']==0 and h['pause']['deadline']==10800
    s['pause']['control_root']='/sandwich'
    assert advance({},s,100,cfg)['pause']['deadline']==3600


def test_two_checkpoint_h3l5_repair_window_is_still_bounded():
    cfg={**DEFAULTS,'checkpoint_limits':True,'pause_seconds_by_control_root':{'/h3l5':10800}}
    s=sample();s['pause']['control_root']='/h3l5'
    h=advance({},s,100,cfg)
    assert h['pause']['deadline']==21600
    first=next(e for e in h['evaluation_checkpoints'] if e['ckpt_tag']=='old')
    assert first['deadline']==10900
