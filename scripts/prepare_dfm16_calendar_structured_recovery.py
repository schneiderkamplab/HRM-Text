"""Route failed examples into new campaigns, retaining the original decisions."""
import re
import shutil
from pathlib import Path
from dfm12.io import load, rows, write_json, file_hash
from scripts.prepare_dfm16_generation_round import Writer
from scripts.prepare_dfm16_dyna import publish_audit_manifest

BASE = Path('data/dfm16/open-work-v1-20261130').resolve()

def prepare(name):
    old = BASE / name
    root = BASE / (name + '-recovery-v2')
    writer = Writer(root / 'inputs', 'verified_answer')
    held = []
    for c in load(old/'inputs/manifest.json')['chunks']:
        journal = old/'results'/c['job_id']
        receipt = load(journal/'receipt.json')
        assert receipt['input_sha256'] == c['sha256'] == file_hash(c['input'])
        assert receipt['results_sha256'] == file_hash(journal/'results.jsonl')
        decisions = {r['audit_id']: r for r in rows(journal/'results.jsonl')}
        for row in rows(c['input']):
            if decisions[row['audit_id']].get('review', {}).get('decision') == 'accept':
                continue
            mode = 'structured'
            if name == 'calendar':
                text = row['messages'][-1]['content']
                if re.search(r'event\s*id\s*[:#]?\s*\d', text, re.I):
                    mode = 'schedule'
                elif re.search(r'\b(add|move|reschedule|schedule|adjust|cancel|book|set)\b', text, re.I) and '?' in text:
                    held.append(row['audit_id'])
                    continue
                else:
                    mode = 'conversation'
                system = row['messages'][0]['content']
                assert '9. Display the calendar' in system
                row['messages'][0]['content'] = system.split('9. Display the calendar')[0] + '9. For calendar changes, return only the complete updated JSON calendar. For unrelated conversation, reply naturally.'
                if mode == 'conversation':
                    row['verification'] = dict(kind='reference_review', scope='Answer the current user turn naturally. Preserve commitments and avoid unsupported calendar changes.')
            row['recovery_mode'] = mode
            writer.add(row)
    count = writer.finish()
    publish_audit_manifest(writer.path, writer.chunks)
    shutil.copy2(old/'inputs/tokenizer.json',writer.path/'tokenizer.json')
    write_json(root/'recovery.json',dict(rows=count, ambiguous_ids=held, original=str(old)))
    return count

if __name__ == '__main__':
    for name in ['structured','calendar']:
        print(name,prepare(name))
