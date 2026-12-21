"""Write reproducible evidence packets for inspection after independent review."""
import json
import random
import time
from dfm12.io import load, rows, write_json
from scripts.run_dfm16_independent_audits import ROOT

def main():
    state = ROOT/'results/pipeline/state.json'
    while not state.exists() or load(state)['phase'] != 'complete':
        time.sleep(30)
    groups = {'accept': [], 'reject': []}
    for chunk in load(ROOT/'inputs/manifest.json')['chunks']:
        if not chunk['job_id'].startswith(('cipher-rerun-v2-', 'cipher-literal-recovery-')):
            continue
        originals = {row['audit_id']:row for row in rows(ROOT/'inputs'/chunk['input'])}
        for result in rows(ROOT/'results'/chunk['job_id']/'results.jsonl'):
            verdict = (result.get('review') or {}).get('decision')
            if verdict in groups:
                groups[verdict].append(dict(example=originals[result['audit_id']],qwen=verdict))
    rng = random.Random(20261204)
    write_json(ROOT/'cipher-inspection.json', {key:rng.sample(value,min(10,len(value))) for key,value in groups.items()})

if __name__ == '__main__':
    main()
