"""Bound a disposable qualification window; its owner performs normal restore."""
import json,os,signal,time
from pathlib import Path
out=Path('logs/repairs/prelude-dfm15-sft-20261130/gpu-window-explicit')
while True:
    status=json.loads((out/'status.json').read_text())
    if status['stage'] in ('resumed','resume_requires_investigation'):break
    receipt=out/'production-suspension.json'
    if receipt.exists() and time.time()-receipt.stat().st_mtime>780 and status['stage']=='qualifying':
        pid=status['pid'];args=Path(f'/proc/{pid}/cmdline').read_bytes().replace(b'\x00',b' ')
        assert b'torch.distributed.run' in args and b'qualify_prelude_gpu.py' in args
        (out/'window-limit.json').write_text(json.dumps(dict(time=time.time(),pid=pid,reason='15-minute window: reserve two minutes for cleanup and production restore')))
        os.killpg(pid,signal.SIGTERM)
        break
    time.sleep(3)
