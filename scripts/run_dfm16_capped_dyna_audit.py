"""Run the capped Dyna audit after the main Qwen wave and release its owned servers."""
import os
import time
from pathlib import Path
from scripts.dfm16_audit_gpu_ownership import free_devices, occupied
from dfm12.io import file_hash, load, lock, write_json
from scripts.prepare_dfm16_dyna import publish_audit_manifest
from scripts.run_dfm16_independent_audits import available, owners, serve_audit, REPLICAS

BASE = Path('data/dfm16/open-work-v1-20261130').resolve()
RAW = BASE/'dyna-raw'
ROOT = RAW/'capped-audit-v1'
MAIN = BASE/'independent-audits-v1-20261204'
MODEL = 'Qwen/Qwen3.6-35B-A3B'


def status(phase, **data):
    write_json(ROOT/'status.json',dict(phase=phase,pid=os.getpid(),**data))


def main():
    os.environ.setdefault('DFM16_AUDIT_GPUS', ','.join(map(str,range(REPLICAS))))
    with lock(ROOT/'.lock'):
        if (ROOT/'released.json').exists():return
        selection = RAW/'history-v4/source-decisions.json'
        status('waiting_for_capped_preparation')
        while not selection.is_file():time.sleep(5)
        sources=[s for s in load(selection)['sources'] if s['decision']=='sample']
        receipts=[RAW/'capped-v1'/f"{s['language_group']}-{s['component']}"/'receipt.json' for s in sources]
        while not all(p.is_file() for p in receipts):time.sleep(5)
        chunks=[];drawn=0
        for s,path in zip(sources,receipts):
            r=load(path)
            assert all(r['spec'][k]==s[k] for k in ('repo','file','revision','candidate_cap'))
            assert r['drawn']<=s['candidate_cap'] and r['counts'].get('candidates',0)==sum(c['rows'] for c in r['chunks'])
            assert all(file_hash(c['input'])==c['sha256'] for c in r['chunks'])
            chunks.extend(r['chunks']);drawn+=r['drawn']
        dyna_rows=sum(c['rows'] for c in chunks)
        residual=BASE/'faroese-source-review-v1/residual-audit-inputs'
        while not (residual/'selection.json').is_file():time.sleep(5)
        extra=load(residual/'manifest.json')['chunks']
        assert all(file_hash(c['input'])==c['sha256'] for c in extra)
        chunks.extend(extra)
        assert len({c['job_id'] for c in chunks})==len(chunks) and chunks
        publish_audit_manifest(ROOT/'inputs',chunks)
        write_json(ROOT/'preparation.json',dict(selection_sha256=file_hash(selection),components=len(sources),drawn=drawn,dyna_rows=dyna_rows,faroese_residual_rows=sum(c['rows'] for c in extra),rows=sum(c['rows'] for c in chunks),receipts=[dict(path=str(p),sha256=file_hash(p)) for p in receipts]))
        status('queued_after_main_qwen_audit')
        while load(MAIN/'status.json').get('phase')!='complete_not_admitted':time.sleep(5)
        while occupied() or not free_devices(REPLICAS)[0]:time.sleep(5)
        serve_audit(ROOT,MODEL,status)
        state=load(ROOT/'results/pipeline/state.json')
        assert state['phase']=='complete' and sum(state['counts'].values())==sum(c['rows'] for c in chunks)
        freed,devices=free_devices(REPLICAS)
        write_json(ROOT/'released.json',dict(audit_counts=state['counts'],owned_devices_free_at_check=freed,devices=devices,server_exit=load(ROOT/'status.json')['server_exit_code']))
        status('complete_owned_servers_released',owned_devices_free_at_check=freed)


if __name__=='__main__':
    try:main()
    except Exception as e:
        status('failed',error=repr(e))
        raise
