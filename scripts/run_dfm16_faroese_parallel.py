"""Audit Faroese pairs after recovery, then export receipt-verified candidates."""
import json
import subprocess
import time
from dfm12.io import load, write_json, lock
from scripts.prepare_dfm16_faroese_parallel import ROOT, SOURCES
from scripts.prepare_dfm16_calendar_structured_recovery import BASE
from scripts.prepare_dfm16_ultradata_accepted import verified_rows
from scripts.run_dfm16_parallel_generation import command

def run():
    with lock(ROOT/'.dispatch.lock'):
        dependency=BASE/'recovery-dispatch-v2/status.json'
        write_json(ROOT/'dispatch.json',dict(phase='queued_after_structured_and_calendar',dependency=str(dependency),sources=list(SOURCES)))
        while load(dependency)['phase']!='complete':
            time.sleep(10)
        for name in SOURCES:
            src=ROOT/name/'inputs'
            write_json(ROOT/'dispatch.json',dict(phase='auditing',source=name))
            subprocess.run(command('audit',src,src/'audit'),check=True)
            out=ROOT/name/'accepted.jsonl'
            total=0
            with out.with_suffix('.partial').open('w') as stream:
                for chunk in load(src/'manifest.json')['chunks']:
                    accepted,_=verified_rows(chunk,src)
                    for row in accepted:
                        stream.write(json.dumps(row,ensure_ascii=False)+'\n')
                    total+=len(accepted)
            out.with_suffix('.partial').replace(out)
            write_json(ROOT/name/'accepted-summary.json',dict(accepted=total,training_ready=False,pending=['inherited overlap','source terms reconciliation']))
        write_json(ROOT/'dispatch.json',dict(phase='complete',training_ready=False))

if __name__=='__main__':
    try: run()
    except Exception as error:
        write_json(ROOT/'dispatch-error.json',dict(error=str(error)))
        raise
