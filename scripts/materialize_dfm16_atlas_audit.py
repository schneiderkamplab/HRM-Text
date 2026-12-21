"""Publish receipt-verified Atlas acceptances for subsequent overlap reconciliation."""
import json
import time
from pathlib import Path
from dfm12.io import load, write_json, file_hash, lock
from scripts.prepare_dfm16_ultradata_accepted import verified_rows

def main():
    root = Path('data/dfm16/open-work-v1-20261130').resolve()
    manifest = root / 'atlas/full-dolci-eu-with-fo-nn/manifest.json'
    output = manifest.parent / 'accepted'
    output.mkdir(exist_ok=True)
    with lock(output / '.lock'):
        for chunk in load(manifest)['chunks']:
            key = chunk['job_id']
            while True:
                stages = [path for path in (root / 'prepared-audits').glob('*/results') if (path / key / 'receipt.json').exists()]
                if stages:
                    break
                write_json(output / 'status.json', dict(phase='waiting_for_receipt', chunk=key))
                time.sleep(30)
            source = output / 'verified-input'
            source.mkdir(exist_ok=True)
            audit = source / 'audit'
            if not audit.exists():
                audit.symlink_to(stages[0], target_is_directory=True)
            rows, _ = verified_rows(chunk, source)
            path = output / (key + '.jsonl')
            temporary = path.with_suffix('.tmp')
            with temporary.open('w') as stream:
                for row in rows:
                    stream.write(json.dumps(row, ensure_ascii=False) + '\n')
            temporary.replace(path)
        write_json(output / 'status.json', dict(phase='accepted_only_complete', manifest_sha256=file_hash(manifest), inherited_overlap_pending=True, training_ready=False))

if __name__ == '__main__':
    main()
