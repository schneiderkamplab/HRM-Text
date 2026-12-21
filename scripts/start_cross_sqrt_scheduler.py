"""Restart the existing SQLite scheduler after a verified ablation publication."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path.cwd();sys.path.insert(0,str(ROOT))
from training_suspend.protocol import atomic_write,process_identity,validate_process
ap=argparse.ArgumentParser();ap.add_argument('--node',choices=['dfm','mimir'],required=True);a=ap.parse_args()
out=ROOT/'logs/repairs'/('mimir-cross-sqrt-20261126' if a.node=='mimir' else 'dfm-cross-sqrt-fullbp-20261126')
r=json.loads((out/'publication.json').read_text());assert r['published']
cfg=json.loads(Path('/var/tmp/hrm-weekend-watchdog/config.json').read_text());plan=Path(cfg['plan_dir'])
# Reject duplicate live scheduler runners on this node.
for p in Path('/proc').iterdir():
 if not p.name.isdigit():continue
 try:argv=(p/'cmdline').read_bytes().split(b'\0')
 except OSError:continue
 if b'eval_scheduler' in argv and b'run' in argv and b'--plan-dir' in argv:
  raise RuntimeError(f'Existing scheduler runner {p.name}')
(plan/'stop.request').unlink(missing_ok=True)
env=dict(os.environ,**cfg['runner_environment']);Path(env['TMPDIR']).mkdir(parents=True,exist_ok=True)
with (out/'runner.log').open('ab') as log:
 proc=subprocess.Popen(cfg['runner_command'],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
receipt=dict(identity=process_identity(proc.pid),command=cfg['runner_command'],time=time.time())
atomic_write(out/'runner-start.json',receipt);print(json.dumps(receipt))
