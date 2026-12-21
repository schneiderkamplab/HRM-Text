"""Bounded training-log counters, including a freshly resumed zero-rate bar."""
import re

_STEP = re.compile(r'(?P<done>\d+)/\d+\s+\[[^\]\r\n]*,\s*(?:[\d.]+it/s|[\d.]+s/it|\?it/s)\]')
_RESUME = re.compile(r'\bstep=(\d+), start_epoch=')


def optimizer_step(text):
    # Logs append across launch generations. A resume marker invalidates older
    # samples even before the first numerical iteration-rate sample arrives.
    text = text.rsplit('Resumed from ', 1)[-1]
    entries = list(_STEP.finditer(text))
    if entries:
        return int(entries[-1]['done'])
    resumed = _RESUME.search(text)
    return int(resumed[1]) if resumed else None


def checkpoint_counters(checkpoint_root, observed_step, world_size):
    """Probe cadence-derived paths only; never enumerate a checkpoint tree.

    Metadata is emitted after the save barrier. It proves checkpoint completion
    for progress accounting, not checkpoint integrity or permission to resume.
    """
    from pathlib import Path
    import yaml
    from .protocol import read_json
    root=Path(checkpoint_root)
    config=yaml.safe_load((root/'all_config.yaml').read_text())
    if config.get('checkpoint_format')!='sharded':return {},None
    if type(world_size) is not int or not 1<=world_size<=128:
        raise ValueError('Checkpoint probe world size exceeds bounded capacity')
    counters={};writing=[];completed=0
    for key,prefix in [('checkpoint_step_interval','step_'),
                       ('ephemeral_checkpoint_step_interval','ephemeral_step_')]:
        interval=config.get(key)
        if interval is None or interval==0:continue
        if type(interval) is not int or interval<0:raise ValueError('Invalid checkpoint cadence')
        latest=observed_step//interval*interval
        for step in (latest,latest+interval):
            if step<=0:continue
            tag=prefix+str(step);directory=root/('fsdp2_'+tag)
            sizes=[]
            for rank in range(world_size):
                path=directory/f'__{rank}_0.distcp'
                try:size=path.stat().st_size
                except FileNotFoundError:size=0
                sizes.append(size)
                counters[tag+':rank'+str(rank)+':bytes']=size
            state_path=root/('checkpoint_state_'+tag+'.json')
            if state_path.exists():
                state=read_json(state_path)
                if state.get('tag')!=tag or state.get('step')!=step or state.get('world_size')!=world_size:
                    raise RuntimeError('Checkpoint completion receipt identity mismatch')
                if all(sizes) and (directory/'.metadata').is_file():
                    completed=max(completed,step)
            elif any(sizes) and step>=observed_step:
                writing.append((step,tag))
    counters['checkpoint_completed_step']=completed
    return counters,max(writing)[1] if writing else None
