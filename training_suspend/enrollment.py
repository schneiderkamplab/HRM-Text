"""Pin recovery contracts for newly launched, explicitly managed queue entries."""
from pathlib import Path

from .protocol import read_json,atomic_write,validate_process
from .recovery import config_identity,data_identity,register_contract,validate_state,contract_data_matches


def enroll(cfg,sample):
    root=Path(sample['active_run']).resolve()
    if str(root) not in cfg['control_roots']:raise RuntimeError('Unconfigured recovery control root')
    owner=read_json(root/'supervisor.json')
    validate_process(owner['owner']);validate_process(owner['launcher'])
    if 'training-recovery-v1' not in owner.get('capabilities',[]):
        raise RuntimeError('Recovery-capable supervisor required before enrollment')
    source=Path(sample['checkpoint_root']).resolve()
    config,signature=config_identity(source/'all_config.yaml')
    contract_path=root/'recovery-contract.json'
    if contract_path.exists():
        contract=read_json(contract_path)
        if (contract['checkpoint_root']!=str(source) or contract['config_sha256']!=signature
                or not contract_data_matches(config,contract)):
            raise RuntimeError('Existing recovery contract differs from active queue entry')
    else:
        observed=sample['counters']['optimizer_step'];candidates=[]
        for name,prefix in [('ephemeral_checkpoint_step_interval','ephemeral_step_'),('checkpoint_step_interval','step_')]:
            interval=int(config.get(name) or 0)
            if interval:
                latest=observed//interval*interval
                candidates.extend((latest-i*interval,prefix+str(latest-i*interval)) for i in range(4) if latest-i*interval>0)
        failures={};contract=None
        for step,tag in sorted(candidates,reverse=True):
            state_path=source/f'checkpoint_state_{tag}.json'
            if not state_path.exists():continue
            try:
                state=read_json(state_path)
                if state['step']!=step or state['tag']!=tag:raise RuntimeError('Checkpoint tag/cursor mismatch')
                validate_state(state,config,dict(epoch=state['epoch']))
                contract=register_contract(root,source,state['epoch'],tag)
                break
            except (OSError,RuntimeError,ValueError,KeyError) as error:
                failures[tag]=str(error)
        if contract is None:return dict(status='completed',recovery_ready=False,rejected_candidates=failures)
    # Enrollment cannot follow a concurrent generation/configuration change.
    current=read_json(root/'supervisor.json')
    if (current['owner'],current['launcher'])!=(owner['owner'],owner['launcher']):
        raise RuntimeError('Training generation changed during recovery enrollment')
    validate_process(owner['launcher'])
    if config_identity(source/'all_config.yaml')[1]!=signature:
        raise RuntimeError('Configuration changed during recovery enrollment')
    atomic_write(root/'watchdog-policy.json',dict(enabled=cfg.get('mode')=='recover',
        state_dir=cfg['state_dir'],max_attempts=2,pause_seconds=cfg.get('pause_seconds',3600)))
    return dict(status='completed',recovery_ready=True,control_root=str(root))
