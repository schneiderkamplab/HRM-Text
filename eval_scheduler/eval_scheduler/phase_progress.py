"""Meaningful export milestones and bounded, known-file output measurements."""
import os
from pathlib import Path
import time

from training_suspend.protocol import atomic_write,read_json


def export_progress(phase, completed, out_dir):
    directory=os.environ.get('HRM_EVAL_OWNER_DIR')
    if not directory:return
    atomic_write(Path(directory)/'export-progress.json',dict(phase=phase,
        completed_stages=completed,out_dir=str(Path(out_dir).resolve()),recorded_at=time.time()))


def export_counters(owner_dir, export_dir):
    path=Path(owner_dir)/'export-progress.json'
    if not path.exists():return {}
    record=read_json(path);output=Path(record['out_dir']);target=Path(export_dir).resolve()
    prefix=target.name+'.tmp.'
    if (output.parent!=target.parent or not output.name.startswith(prefix)
            or not output.name[len(prefix):].isdigit()):
        raise RuntimeError('Export progress output identity mismatch')
    stages=record['completed_stages']
    if type(stages) is not int or not 0<=stages<=6:raise ValueError('Invalid export milestone')
    result={'completed_stages':stages}
    # Only known outputs. Their byte counts, never mtime, establish work.
    for name in ('model.safetensors','config.json','tokenizer.json'):
        try:result[name+':bytes']=(output/name).stat().st_size
        except FileNotFoundError:pass
    return result
