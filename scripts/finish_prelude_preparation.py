"""CPU-only handoff: wait for verified conversion, assemble, census candidates.

Never admits training or creates scheduler jobs without GPU qualification.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assemble_prelude_epoch import assemble
from census_prelude_packing import census
from select_prelude_length import select
from retokenize_prelude_epoch import save


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True);p.add_argument('--destination',type=Path,required=True)
    p.add_argument('--conversion-pid',type=int,required=True);p.add_argument('--reports',type=Path,required=True)
    a=p.parse_args()
    identity=Path(f'/proc/{a.conversion_pid}/cmdline')
    def read_identity():
        try:
            return identity.read_bytes()
        except FileNotFoundError:
            return b''
    command=read_identity()
    if command:
        if b'tokenize_hrm_hf.py' not in command or str(a.root).encode() not in command:
            raise ValueError('Conversion PID identity mismatch')
        while read_identity()==command:
            time.sleep(30)
    progress=json.loads((a.root/'progress.json').read_text())
    if not progress['complete']:
        raise ValueError('Conversion incomplete; refusing partial-epoch assembly')
    print('Conversion complete; starting verified assembly',flush=True)
    assemble(a.root,a.destination)
    a.reports.mkdir(parents=True,exist_ok=True)
    selected=a.destination.with_name(a.destination.name+'_32k')
    selection=select(a.destination,selected,32768)
    save(a.reports/'length-selection-32k.json',selection)
    print(json.dumps(selection['counts']),flush=True)
    results=[]
    for world_size,accumulation in ((8,1),):
        try:
            result=census(selected,world_size,accumulation,262144)
            result['status']='packing_counted_not_GPU_qualified'
        except ValueError as e:
            result={'world_size':world_size,'gradient_accumulation_steps':accumulation,'status':'ineligible','reason':str(e)}
        results.append(result);print(json.dumps(result),flush=True)
    save(a.reports/'packing-candidates.json',{'candidates':results,'training_ready':False,
        'remaining':'scheduled GPU length/performance/parity/checkpoint/suspend qualification and finalized scheduler plan'})

if __name__=='__main__':main()
