"""Small real DCP payloads; no GPUs or production process termination."""
import json
from pathlib import Path
import pickle
from types import SimpleNamespace

import numpy as np
import pytest
import torch
import torch.distributed.checkpoint as dcp
import yaml

from training_suspend.protocol import atomic_write
from training_suspend.recovery import (register_contract, pin_checkpoint, verify_payload,
                                       prepare, validate_state)


@pytest.fixture
def checkpoint(tmp_path):
    data=tmp_path/'data'; (data/'epoch_0').mkdir(parents=True)
    (data/'metadata.json').write_text('{}')
    for name in ('tokens',):np.save(data/(name+'.npy'),np.arange(100))
    for name in ('inst_start','inst_len','resp_start','resp_len'):
        np.save(data/'epoch_0'/(name+'.npy'),np.arange(100))
    ckpt=tmp_path/'checkpoints';ckpt.mkdir()
    config=dict(data={'path':str(data)},checkpoint_format='sharded',optimizer='adam_atan2',
        seed=0,global_batch_size=8,gradient_accumulation_steps=1,ema=.9999,
        reset_ema_on_resume=False,ephemeral_checkpoint_step_interval=10,checkpoint_step_interval=100)
    (ckpt/'all_config.yaml').write_text(yaml.safe_dump(config))
    tag='ephemeral_step_20'
    state=dict(tag=tag,step=20,checkpoint_format='sharded',checkpoint_kind='ephemeral',
        carry_policy='none',data_path=str(data),epoch=1,optimizer='adam_atan2',seed=0,
        global_batch_size=8,gradient_accumulation_steps=1,global_row_cursor_in_epoch=20,
        batch_in_epoch=20,batch_in_epoch_exact=True,world_size=1)
    atomic_write(ckpt/f'checkpoint_state_{tag}.json',state)
    tensors={'weight':torch.arange(8,dtype=torch.float32)}
    optim={'state':{'weight':{'exp_avg':torch.ones(8),'exp_avg_sq':torch.ones(8),
                             'param_ema':torch.arange(8,dtype=torch.float32),'step':torch.tensor(20)}},
           'param_groups':[{'params':['weight'],'lr':.001,'ema':.9999}]}
    dcp.save({'model':tensors,'optim':optim},checkpoint_id=ckpt/f'fsdp2_{tag}')
    root=tmp_path/'control';root.mkdir()
    contract=register_contract(root,ckpt,1,tag)
    return root,ckpt,tag,state,config,contract


def test_complete_ephemeral_pinned_and_resumable(checkpoint):
    root,ckpt,tag,state,config,_=checkpoint
    result=pin_checkpoint(root,tag,'incident1')
    target=Path(result['checkpoint_root'])
    assert result['step']==20
    assert result['proof']['model_tensors']==1
    # Real restore validates both weights and optimizer/EMA after source deletion.
    import shutil
    shutil.rmtree(ckpt/f'fsdp2_{tag}')
    model={'weight':torch.zeros(8)}
    optim={'state':{'weight':{'exp_avg':torch.zeros(8),'exp_avg_sq':torch.zeros(8),
                             'param_ema':torch.zeros(8),'step':torch.tensor(0)}},
           'param_groups':[{'params':['weight'],'lr':0.,'ema':0.}]}
    dcp.load({'model':model,'optim':optim},checkpoint_id=target/f'fsdp2_{tag}')
    assert torch.equal(model['weight'],torch.arange(8))
    assert torch.equal(optim['state']['weight']['param_ema'],torch.arange(8))
    assert optim['state']['weight']['step'].item()==20


def test_weights_only_rejected(checkpoint):
    _,ckpt,tag,*_=checkpoint
    import shutil
    path=ckpt/f'fsdp2_{tag}';shutil.rmtree(path)
    dcp.save({'model':{'weight':torch.ones(8)}},checkpoint_id=path)
    with pytest.raises(RuntimeError,match='optimizer/EMA'):
        verify_payload(path)


def test_truncated_payload_rejected(checkpoint):
    _,ckpt,tag,*_=checkpoint
    path=ckpt/f'fsdp2_{tag}'
    metadata=pickle.loads((path/'.metadata').read_bytes())
    file=path/next(iter(metadata.storage_data.values())).relative_path
    file.write_bytes(file.read_bytes()[:20])
    with pytest.raises(RuntimeError,match='Truncated'):
        verify_payload(path)


def test_missing_chunk_rejected(checkpoint):
    _,ckpt,tag,*_=checkpoint
    path=ckpt/f'fsdp2_{tag}';md=pickle.loads((path/'.metadata').read_bytes())
    first=next(iter(md.storage_data));del md.storage_data[first]
    (path/'.metadata').write_bytes(pickle.dumps(md))
    with pytest.raises(RuntimeError,match='coverage|cover'):
        verify_payload(path)


@pytest.mark.parametrize('field,value',[('global_row_cursor_in_epoch',101),('batch_in_epoch_exact',False),
    ('optimizer','other'),('carry_policy','per_rank'),('data_path','/another/dataset')])
def test_resume_contract_rejects_incompatible_state(checkpoint,field,value):
    _,_,_,state,config,contract=checkpoint
    with pytest.raises(RuntimeError):
        validate_state({**state,field:value},config,contract)


def test_data_and_configuration_changes_rejected(checkpoint):
    root,ckpt,tag,_,config,_=checkpoint
    path=Path(config['data']['path'])/'metadata.json';path.write_text('{"changed":true}')
    with pytest.raises(RuntimeError,match='identity changed'):
        pin_checkpoint(root,tag,'incident2')


def test_routing_recovery_pins_the_category_file_used_by_dataset(checkpoint):
    from training_suspend.recovery import data_identity
    _,_,_,_,config,_=checkpoint
    category=Path(config['data']['path'])/'epoch_0/category_id.npy'
    np.save(category,np.zeros(100,dtype=np.int32))
    config['data']['routing_categories']=True
    first=data_identity(config,1)
    assert str(category) in first
    np.save(category,np.ones(100,dtype=np.int32))
    assert data_identity(config,1)!=first


def test_latest_verified_candidate_records_rollback(checkpoint):
    root,ckpt,tag,*_=checkpoint
    atomic_write(root/'supervisor.json',dict(owner={'pid':1},launcher={'pid':2}))
    request=dict(supervisor={'pid':1},launcher={'pid':2},observed_step=25,incident='incident3')
    result=prepare(root,request)
    assert result['tag']==tag and result['rolled_back_steps']==5
    with pytest.raises(RuntimeError,match='generation'):
        prepare(root,{**request,'launcher':{'pid':3}})


def test_corrupt_tensor_crc_rejected(checkpoint):
    import struct,zipfile
    from training_suspend.recovery import FileSlice
    _,ckpt,tag,*_=checkpoint
    path=ckpt/f'fsdp2_{tag}';metadata=pickle.loads((path/'.metadata').read_bytes())
    index=next(k for k in metadata.storage_data if k.fqn.startswith('model.'))
    storage=metadata.storage_data[index];file=path/storage.relative_path
    with FileSlice(file,storage.offset,storage.length) as stream:
        with zipfile.ZipFile(stream) as archive:
            entry=next(i for i in archive.infolist() if '/data/' in i.filename)
        stream.seek(entry.header_offset)
        header=stream.read(30)
        name_len,extra_len=struct.unpack_from('<HH',header,26)
        position=storage.offset+entry.header_offset+30+name_len+extra_len
    with file.open('r+b') as handle:
        handle.seek(position);byte=handle.read(1);handle.seek(position);handle.write(bytes([byte[0]^1]))
    with pytest.raises(RuntimeError,match='Corrupt|CRC'):
        verify_payload(path)


@pytest.fixture
def managed_request(checkpoint):
    import subprocess
    from training_suspend.protocol import process_identity
    root,ckpt,tag,state,config,contract=checkpoint
    active=root/'attempt'/'active';active.mkdir(parents=True)
    watcher=root/'watcher';watcher.mkdir()
    owner=process_identity()
    proc=subprocess.Popen(['sleep','60']);proc.launch_identity=process_identity(proc.pid)
    atomic_write(root/'supervisor.json',dict(owner=owner,launcher=proc.launch_identity))
    atomic_write(root/'active.json',dict(control_dir=str(active)))
    atomic_write(active/'queue.json',dict(pending=[30,40],consumed=[]))
    atomic_write(root/'watchdog-policy.json',dict(enabled=True,state_dir=str(watcher)))
    atomic_write(watcher/'owner.json',owner)
    request=dict(request_id='request1',incident='incident4',supervisor=owner,
        launcher=proc.launch_identity,active=str(active),issuer=owner,watchdog_state_dir=str(watcher),
        phase='training',observed_step=25)
    atomic_write(root/'recovery.request.json',request)
    (root/'training.log').write_text('25/100 [00:01<00:10, 1.00it/s]')
    yield root,active,proc,request,tag
    if proc.poll() is None:proc.kill()
    proc.wait(timeout=2)


def test_failed_trainer_retains_owner_and_requires_matching_exit_receipt(managed_request):
    from training_suspend.trainer_exit import retain_failed_trainer
    from training_suspend.recovery_requests import handle_request
    root,active,proc,request,tag=managed_request
    assert not retain_failed_trainer(root,active,proc)
    proc.terminate();proc.wait(timeout=2)
    assert retain_failed_trainer(root,active,proc)
    first=json.loads((root/'trainer-exited.json').read_text())
    assert retain_failed_trainer(root,active,proc)
    assert json.loads((root/'trainer-exited.json').read_text())==first
    request['trainer_exited']=True
    atomic_write(root/'recovery.request.json',request)
    drained=[]
    result=handle_request(root,active,proc,['torchrun','pretrain.py'],
        prepare_fn=lambda *_:pin_checkpoint(root,tag,request['incident']),
        stop_fn=lambda child:drained.append(child),now=1000)
    assert result and drained==[proc]
    assert 'resume_checkpoint_tag='+tag in result


def test_exit_receipt_cannot_authorize_recovery_of_live_trainer(managed_request):
    from training_suspend.recovery_requests import handle_request
    root,active,proc,request,tag=managed_request
    request['trainer_exited']=True
    atomic_write(root/'recovery.request.json',request)
    atomic_write(root/'trainer-exited.json',request)
    def forbidden(*_):raise AssertionError('Must not verify or stop a live generation as dead')
    assert handle_request(root,active,proc,[],prepare_fn=forbidden,stop_fn=forbidden) is None
    assert proc.poll() is None


def test_exited_trainer_retention_is_opt_in_and_preserves_generation(managed_request):
    from training_suspend.trainer_exit import retain_failed_trainer,validate_request_trainer
    root,active,proc,request,_=managed_request
    proc.terminate();proc.wait(timeout=2)
    policy=root/'watchdog-policy.json';original=json.loads(policy.read_text())
    atomic_write(policy,{**original,'enabled':False})
    assert not retain_failed_trainer(root,active,proc)
    atomic_write(policy,original)
    assert retain_failed_trainer(root,active,proc)
    with pytest.raises(RuntimeError,match='generation'):
        validate_request_trainer(root,active,proc,{**request,'trainer_exited':True,'active':'wrong'})


def test_request_verifies_before_stopping_and_keeps_command(managed_request):
    from training_suspend.recovery_requests import handle_request
    root,active,proc,request,tag=managed_request
    events=[]
    def verify(*_):
        assert proc.poll() is None;events.append('verified')
        return pin_checkpoint(root,tag,request['incident'])
    def stop(child):
        assert events==['verified'];events.append('stopped');child.terminate();child.wait(timeout=2)
    result=handle_request(root,active,proc,['torchrun','pretrain.py','lr=.0003','wandb_run_id=original'],
                          prepare_fn=verify,stop_fn=stop,now=1000)
    assert events==['verified','stopped']
    assert 'lr=.0003' in result and 'wandb_run_id=original' in result
    assert 'reset_ema_on_resume=false' in result and 'suspend_after_steps=[30,40]' in result
    receipt=json.loads((root/'recovery-incidents/request1.json').read_text())
    assert receipt['rolled_back_steps']==5 and receipt['status']=='workers_stopped'
    assert handle_request(root,active,proc,result,prepare_fn=verify,stop_fn=stop,now=1200) is None


def test_hold_during_verification_keeps_trainer(managed_request):
    from training_suspend.recovery_requests import handle_request
    root,active,proc,request,tag=managed_request
    def verify(*_):
        proof=pin_checkpoint(root,tag,request['incident']);(root/'hold').write_text('user pause')
        return proof
    assert handle_request(root,active,proc,[],prepare_fn=verify,now=1000) is None
    assert proc.poll() is None
    assert json.loads((root/'recovery-incidents/request1.json').read_text())['status']=='rejected'


def test_verification_failures_use_persistent_budget(managed_request):
    from training_suspend.recovery_requests import handle_request
    root,active,proc,request,tag=managed_request
    calls=[]
    def reject(*_):calls.append(1);raise RuntimeError('corrupt')
    for i,when in enumerate((1000,1060,1121,1242)):
        atomic_write(root/'recovery.request.json',{**request,'request_id':f'r{i}'})
        assert handle_request(root,active,proc,[],prepare_fn=reject,now=when) is None
    assert len(calls)==2 and proc.poll() is None
    budget=json.loads((root/'recovery-incidents/budget.json').read_text())
    assert budget[request['incident']]['attempts']==2
    assert json.loads((root/'recovery-incidents/r3.json').read_text())['status']=='exhausted'


def test_malformed_request_does_not_kill_trainer(managed_request):
    from training_suspend.recovery_requests import handle_request
    root,active,proc,*_=managed_request
    atomic_write(root/'recovery.request.json',{'request_id':'invalid!','incident':'x'})
    assert handle_request(root,active,proc,[]) is None and proc.poll() is None
    assert (root/'recovery-request-error.json').exists()


def test_unstoppable_worker_never_returns_launch_command(managed_request):
    from training_suspend.recovery_requests import handle_request,WorkerDrainError
    root,active,proc,request,tag=managed_request
    def fail(*_):raise RuntimeError('worker in D state')
    with pytest.raises(WorkerDrainError):
        handle_request(root,active,proc,[],prepare_fn=lambda *_:pin_checkpoint(root,tag,request['incident']),stop_fn=fail)
    assert proc.poll() is None


def test_spontaneous_progress_cancels_recovery(managed_request):
    from training_suspend.recovery_requests import handle_request
    root,active,proc,request,tag=managed_request
    def verify(*_):
        proof=pin_checkpoint(root,tag,request['incident'])
        (root/'training.log').write_text('30/100 [00:01<00:10, 1.00it/s]')
        return proof
    assert handle_request(root,active,proc,[],prepare_fn=verify) is None
    assert proc.poll() is None
    assert 'progress changed' in json.loads((root/'recovery-incidents/request1.json').read_text())['reason']


def test_already_evaluated_checkpoint_is_rollback_floor(checkpoint):
    root,ckpt,tag,*_=checkpoint
    active=root/'active';active.mkdir()
    atomic_write(root/'active.json',dict(control_dir=str(active)))
    atomic_write(active/'queue.json',dict(consumed=[25],pending=[30]))
    atomic_write(root/'supervisor.json',dict(owner={'pid':1},launcher={'pid':2}))
    request=dict(supervisor={'pid':1},launcher={'pid':2},observed_step=25,incident='floor')
    with pytest.raises(RuntimeError,match='already evaluated'):
        prepare(root,request)


def test_pinned_file_change_cancels_stop(managed_request):
    from training_suspend.recovery_requests import handle_request
    root,active,proc,request,tag=managed_request
    def verify(*_):
        proof=pin_checkpoint(root,tag,request['incident'])
        file=Path(next(iter(proof['proof']['files'])))
        with file.open('ab') as stream:stream.write(b'changed')
        return proof
    assert handle_request(root,active,proc,[],prepare_fn=verify) is None
    assert proc.poll() is None
    assert 'changed after verification' in json.loads((root/'recovery-incidents/request1.json').read_text())['reason']


def test_new_queue_entry_enrolls_only_complete_resume_state(checkpoint):
    from training_suspend.enrollment import enroll
    from training_suspend.protocol import process_identity
    root,ckpt,tag,state,config,_=checkpoint
    (root/'recovery-contract.json').unlink()
    identity=process_identity()
    atomic_write(root/'supervisor.json',dict(owner=identity,launcher=identity,capabilities=['training-recovery-v1']))
    cfg=dict(control_roots=[str(root)],state_dir=str(root.parent/'watchdog'),mode='recover')
    sample=dict(active_run=str(root),checkpoint_root=str(ckpt),counters={'optimizer_step':25})
    result=enroll(cfg,sample)
    assert result['recovery_ready']
    assert json.loads((root/'watchdog-policy.json').read_text())['enabled']
    # Never silently refresh a pinned dataset/configuration for a reused root.
    (Path(config['data']['path'])/'tokens.npy').write_bytes(b'changed')
    with pytest.raises(RuntimeError,match='contract differs'):enroll(cfg,sample)


def test_enrollment_waits_for_verified_checkpoint_without_enabling_policy(checkpoint):
    from training_suspend.enrollment import enroll
    from training_suspend.protocol import process_identity
    root,ckpt,tag,state,config,_=checkpoint
    (root/'recovery-contract.json').unlink()
    atomic_write(ckpt/f'checkpoint_state_{tag}.json',{**state,'batch_in_epoch_exact':False})
    identity=process_identity()
    atomic_write(root/'supervisor.json',dict(owner=identity,launcher=identity,capabilities=['training-recovery-v1']))
    result=enroll(dict(control_roots=[str(root)],state_dir=str(root.parent/'watchdog'),mode='recover'),
                  dict(active_run=str(root),checkpoint_root=str(ckpt),counters={'optimizer_step':25}))
    assert not result['recovery_ready'] and result['rejected_candidates']
    assert not (root/'watchdog-policy.json').exists()


def test_opted_in_suspension_fallback_pins_exact_verified_regular_checkpoint(managed_request):
    import shutil
    from training_suspend.supervisor import restart_command
    root,active,proc,request,tag=managed_request
    contract=json.loads((root/'recovery-contract.json').read_text())
    checkpoint=Path(contract['checkpoint_root'])
    shutil.copytree(checkpoint/f'fsdp2_{tag}',checkpoint/'fsdp2_step_20')
    state=json.loads((checkpoint/f'checkpoint_state_{tag}.json').read_text())
    atomic_write(checkpoint/'checkpoint_state_step_20.json',{**state,'tag':'step_20','checkpoint_kind':'regular'})
    atomic_write(active/'managed.json',dict(supervisor_root=str(root)))
    ready=dict(job_id='trainer',generation=1,step=20,checkpoint=str(checkpoint/'checkpoint_state_step_20.json'))
    queue=json.loads((active/'queue.json').read_text());queue['job_id']='trainer';atomic_write(active/'queue.json',queue)
    result=restart_command(['torchrun','pretrain.py','lr=.0003'],active,ready)
    assert 'resume_checkpoint_tag=step_20' in result
    assert any(arg.startswith('resume_checkpoint_path=') and '/.watchdog-recovery/' in arg for arg in result)
    assert proc.poll() is None  # Verification has no authority to stop training.


def test_suspension_fallback_never_substitutes_another_checkpoint(managed_request):
    root,active,proc,request,tag=managed_request
    # A complete ephemeral checkpoint exists, but the handshake's regular one
    # does not. Exact suspension fallback must reject instead of silently using it.
    with pytest.raises(RuntimeError,match='No fully verified'):
        prepare(root,{**request,'observed_step':20,'exact_tag':'step_20'})
    assert proc.poll() is None


@pytest.mark.parametrize('damage', [None, 'missing_moment', 'dropped_parameter', 'unknown_buffer', 'buffer_shape', 'buffer_dtype'])
def test_hrm_persistent_buffer_does_not_require_optimizer_state(tmp_path, damage):
    root=tmp_path/'checkpoint';root.mkdir()
    (root/'all_config.yaml').write_text(yaml.safe_dump(dict(
        arch=dict(name='baselines.hrm_nocarry_bp_warmup@HierarchicalReasoningModel',hidden_size=8),fwd_bwd_dtype='bfloat16')))
    model={'weight':torch.ones(8),'model.zL_init':torch.ones(8,dtype=torch.bfloat16)}
    optim={'state':{'weight':{'exp_avg':torch.ones(8),'exp_avg_sq':torch.ones(8),'param_ema':torch.ones(8),'step':torch.tensor(1)}},'param_groups':[{'params':['weight']}]}
    if damage=='missing_moment':del optim['state']['weight']['exp_avg']
    if damage=='dropped_parameter':optim={'state':{},'param_groups':[{'params':[]}]}
    if damage=='unknown_buffer':model['unknown']=torch.ones(8)
    if damage=='buffer_shape':model['model.zL_init']=torch.ones(9,dtype=torch.bfloat16)
    if damage=='buffer_dtype':model['model.zL_init']=torch.ones(8,dtype=torch.float32)
    path=root/'fsdp2_step_1';dcp.save(dict(model=model,optim=optim),checkpoint_id=path)
    if damage:
        with pytest.raises(RuntimeError):verify_payload(path)
    else:
        result=verify_payload(path)
        assert result['model_tensors']==2 and result['optimizer_parameters']==1
        assert result['persistent_buffers']==['model.zL_init']


def test_recovery_accepts_only_explicitly_pinned_epochs(checkpoint):
    import shutil
    from training_suspend.recovery import data_identity,contract_data_matches
    root,ckpt,tag,state,config,contract=checkpoint
    data=Path(config['data']['path']);shutil.copytree(data/'epoch_0',data/'epoch_1')
    contract['epoch_data']={'1':contract['data'],'2':data_identity(config,2)}
    validate_state({**state,'epoch':2},config,contract)
    assert contract_data_matches(config,contract)
    with pytest.raises(RuntimeError,match='epoch'):
        validate_state({**state,'epoch':3},config,contract)
    np.save(data/'epoch_1'/'inst_len.npy',np.arange(101))
    assert not contract_data_matches(config,contract)


def test_default_inverse_lr_policy_preserves_legacy_config_identity(tmp_path):
    from training_suspend.recovery import config_identity
    p=tmp_path/'config.yaml';p.write_text('lr_auto: true\nlr: 0.0003\n')
    original=config_identity(p)[1]
    p.write_text('lr_auto: true\nlr: 0.0003\nlr_auto_scaling: inverse\n')
    assert config_identity(p)[1]==original
    p.write_text('lr_auto: true\nlr: 0.0003\nlr_auto_scaling: sqrt\n')
    assert config_identity(p)[1]!=original


def test_new_multi_epoch_contract_pins_future_epoch_data(checkpoint):
    import shutil
    from training_suspend.recovery import contract_data_matches
    root,ckpt,tag,state,config,_=checkpoint
    data=Path(config['data']['path'])
    for e in [1,2]:shutil.copytree(data/'epoch_0',data/f'epoch_{e}')
    config['epochs']=3
    (ckpt/'all_config.yaml').write_text(yaml.safe_dump(config))
    fresh=root/'fresh';fresh.mkdir()
    contract=register_contract(fresh,ckpt,1,tag)
    assert set(contract['epoch_data'])=={'1','2','3'}
    assert contract_data_matches(config,contract)
    np.save(data/'epoch_2'/'resp_len.npy',np.arange(101))
    assert not contract_data_matches(config,contract)


def test_prelude_adamw_row_cursor_recovery(checkpoint):
    root,ckpt,tag,state,config,_=checkpoint
    config.update(optimizer='adamw',ema=None,arch={'name':'prelude@PreludeModel'},
                  prelude_packing_world_size=16,global_batch_size=262144,gradient_accumulation_steps=2)
    state.update(optimizer='adamw',world_size=8,global_batch_size=262144,gradient_accumulation_steps=2,
                 local_batch_size=16384,batch_in_epoch_exact=False,prelude_training_contract={'packing_world_size':16})
    (ckpt/'all_config.yaml').write_text(yaml.safe_dump(config))
    atomic_write(ckpt/f'checkpoint_state_{tag}.json',state)
    import shutil
    shutil.rmtree(ckpt/f'fsdp2_{tag}')
    dcp.save({'model':{'weight':torch.arange(8,dtype=torch.float32)},
              'optim':{'state':{'weight':{'exp_avg':torch.ones(8),'exp_avg_sq':torch.ones(8),'step':torch.tensor(20)}},
                       'param_groups':[{'params':['weight'],'lr':.001}]}},checkpoint_id=ckpt/f'fsdp2_{tag}')
    (root/'recovery-contract.json').unlink()
    contract=register_contract(root,ckpt,1,tag)
    validate_state(state,config,contract)
    proof=pin_checkpoint(root,tag,'adamwcase')
    assert proof['step']==20
    for bad in [dict(state,world_size=16),dict(state,prelude_training_contract={}),dict(state,global_row_cursor_in_epoch=101)]:
        with pytest.raises(RuntimeError):validate_state(bad,config,contract)
    with pytest.raises(RuntimeError):validate_state(state,dict(config,reset_ema_on_resume=True),contract)
