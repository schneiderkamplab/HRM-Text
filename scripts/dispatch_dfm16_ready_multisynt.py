"""Audit already prepared capped shards while the remaining files convert."""
import subprocess
import time
from pathlib import Path
from dfm12.io import digest, load, lock, write_json
from scripts.prepare_dfm16_dyna import publish_audit_manifest
from scripts.run_dfm16_parallel_generation import command

BASE = Path('data/dfm16/open-work-v1-20261130').resolve()
CAP = BASE/'multisynt-capped-v1-20261204'
ROOT = BASE/'multisynt-ready-audits'

def run():
    ROOT.mkdir(exist_ok=True)
    jobs = {digest(job):job for job in load(CAP/'file-plan.json')['jobs']}
    with lock(ROOT/'.lock'):
        while load(CAP/'status.json')['phase']=='preparing':
            chunks = []
            for key, job in jobs.items():
                receipt = CAP/'files'/key/'receipt.json'
                if not receipt.exists():
                    continue
                prepared = load(receipt)
                assert prepared['job']==job
                family = job['repo'].split('/')[-1]
                target = BASE/'prepared-audits'/('capped-'+family)/'results'
                target.mkdir(parents=True,exist_ok=True)
                for c in prepared['audit_chunks']:
                    link = target/c['job_id']
                    if (link/'receipt.json').exists():
                        continue
                    chunks.append((c,link))
            if not chunks:
                write_json(ROOT/'status.json',dict(phase='waiting_for_next_cpu_receipt'))
                time.sleep(5)
                continue
            batch = ROOT/digest([c['job_id'] for c,_ in chunks])
            publish_audit_manifest(batch/'inputs',[c for c,_ in chunks])
            for c,link in chunks:
                folder = batch/'results'/c['job_id']
                if link.is_symlink() and link.resolve()!=folder:
                    raise RuntimeError('Unfinished preceding batch requires resume')
                if not link.is_symlink():
                    link.symlink_to(folder,target_is_directory=True)
            write_json(ROOT/'status.json',dict(phase='auditing',batch=str(batch),rows=sum(c['rows'] for c,_ in chunks)))
            subprocess.run(['flock',str(BASE/'multisynt-gemma.lock'),*command('audit',batch/'inputs',batch/'results')],check=True)
        write_json(ROOT/'status.json',dict(phase='remaining_chunks_in_full_campaign'))

if __name__=='__main__':
    run()
