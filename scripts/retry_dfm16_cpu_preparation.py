"""One receipt-preserving CPU retry after an already-running preparation completes."""
import argparse,time,subprocess,sys
from pathlib import Path
from dfm12.io import load,write_json
p=argparse.ArgumentParser();p.add_argument('--pid',type=int,required=True);p.add_argument('--script',required=True);p.add_argument('--status',type=Path,required=True);a=p.parse_args()
while Path(f'/proc/{a.pid}/cmdline').exists():
 try:
  if a.script.encode() not in Path(f'/proc/{a.pid}/cmdline').read_bytes():break
 except OSError:break
 time.sleep(30)
old=load(a.status);write_json(a.status.with_name(a.status.stem+'-before-cpu-retry.json'),old)
if old.get('errors'):subprocess.run([sys.executable,a.script],check=True)
