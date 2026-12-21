"""Recover a verified terminal literal as a new answer, preserving original evidence."""
import re
from pathlib import Path
from dfm12.io import load, rows, write_json, file_hash
from scripts.dfm16_cipher_verifier import verify
from scripts.prepare_dfm16_generation_round import Writer
from scripts.prepare_dfm16_dyna import publish_audit_manifest

def prepare(base):
    original = base / 'cipher'
    destination = base / 'cipher-literal-recovery'
    writer = Writer(destination / 'inputs', 'instruction')
    recovered = set()
    for chunk in load(original / 'inputs/manifest.json')['chunks']:
        path = Path(chunk['input'])
        evidence = original / 'results' / chunk['job_id']
        receipt = load(evidence / 'receipt.json')
        assert file_hash(path) == chunk['sha256'] == receipt['input_sha256']
        assert file_hash(evidence / 'results.jsonl') == receipt['results_sha256']
        source = {r['audit_id']: r for r in rows(path)}
        for result in rows(evidence / 'results.jsonl'):
            if result.get('rejection') != 'deterministic_verifier':
                continue
            text = result['generation']['choices'][0]['message']['content']
            match = re.search(r'(\[\[[^\n]*?\]\])(?:\s*`{3})?\s*$', text)
            row = source[result['audit_id']]
            if not match or not verify(match[1], row['verification']['answer']):
                continue
            assert row['audit_id'] not in recovered
            recovered.add(row['audit_id'])
            writer.add(dict(row, messages=row['messages'] + [dict(role='assistant', content=match[1])],
                            audit_context=dict(original_result=str(evidence), verification=row['verification'],
                                               change='Extracted exact final literal. Check against the original user request.'),
                            training_ready=False))
    count = writer.finish()
    publish_audit_manifest(writer.path, writer.chunks)
    write_json(destination / 'scope.json',dict(rows=count, deduplicate_by_original_audit_id_before_admission=True))

if __name__ == '__main__':
    prepare(Path('data/dfm16/open-work-v1-20261130').resolve())
