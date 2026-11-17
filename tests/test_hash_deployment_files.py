import hashlib
import json
from pathlib import Path
import subprocess
import sys


def test_hash_receipt_and_changed_file_revalidation(tmp_path):
    path = tmp_path / 'data'
    path.write_bytes(b'original')
    output = tmp_path / 'receipt'
    script = Path(__file__).resolve().parents[1] / 'scripts/hash_deployment_files.py'
    command = [sys.executable, str(script), '--root', str(tmp_path), '--output', str(output), 'data']
    subprocess.run(command, check=True)
    first = json.loads((output / 'hashes.json').read_text())
    assert first['data']['sha256'] == hashlib.sha256(b'original').hexdigest()
    subprocess.run(command, check=True)
    assert json.loads((output / 'hashes.json').read_text()) == first
    path.write_bytes(b'changed')
    subprocess.run(command, check=True)
    assert json.loads((output / 'hashes.json').read_text())['data']['sha256'] == hashlib.sha256(b'changed').hexdigest()
    assert json.loads((output / 'status.json').read_text())['stage'] == 'complete'
