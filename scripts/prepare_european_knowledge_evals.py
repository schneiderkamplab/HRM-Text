"""Stage pinned test files in a private local cache and generate DFM eval sets."""
import hashlib
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile

import pyarrow.parquet as pq
import requests
import yaml
from huggingface_hub import get_token

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/european_knowledge_evals'
SOURCES = {
    'eu_mmlu': ('EC-DGT-AI/EU-MMLU', 'ee8c105c6bb6c0ffb314ad63c95881ffaaf798d6',
                r'data/release_v1\.1/test/([A-Z_]+)/eu_mmlu_\1_test\.parquet', 24),
    'first_facts': ('henrikhoffmanndk/50-first-facts', '113d3ee21f9dac1207a2b68d3cd596568891f19b',
                    r'([A-Z]{2}/[a-z]{2})\.jsonl', 66),
}


def main():
    DATA.mkdir(mode=0o700, exist_ok=True)
    jobs = []
    for family, (repo, rev, pattern, count) in SOURCES.items():
        listing = requests.get(f'https://huggingface.co/api/datasets/{repo}/revision/{rev}', timeout=30)
        listing.raise_for_status()
        matches = [re.fullmatch(pattern, f['rfilename']) for f in listing.json()['siblings']]
        entries = [(family, repo, rev, m.group(1).replace('/', '-'), m.group()) for m in matches if m]
        if len(entries) != count:
            raise ValueError(f'{family}: expected {count} test files, found {len(entries)}')
        jobs.extend(entries)

    def download(job):
        family, repo, rev, locale, filename = job
        token = get_token() if family == 'first_facts' else None
        response = requests.get(f'https://huggingface.co/datasets/{repo}/resolve/{rev}/{filename}',
                                headers={'Authorization': f'Bearer {token}'} if token else {}, timeout=90)
        response.raise_for_status()
        target = DATA / rev / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
            tmp.write(response.content)
        os.replace(tmp.name, target)
        key = family + '_' + locale.lower().replace('-', '_')
        count = pq.read_metadata(target).num_rows if family == "eu_mmlu" else len(response.content.splitlines())
        return key, dict(test_rows=count, family=family, locale=locale, path=str(target.relative_to(DATA)),
                         sha256=hashlib.sha256(response.content).hexdigest())

    with ThreadPoolExecutor(8) as pool:
        inventory = dict(pool.map(download, jobs))
    sets = {}
    for key, entry in inventory.items():
        family = entry['family']
        args = ['-T', f'locale={entry["locale"]}']
        if family == 'first_facts':
            args += ['-T', 'judge_model={{judge_model}}', '-T', 'judge_base_url={{judge_base_url}}']
        sets[key] = dict(tasks=[dict(name=f'{ROOT}/evaluation/european_knowledge.py@{family}', args=args)],
                         args=['--model', '{{target_model}}', '--temperature', '0'])
    (ROOT / 'config/european_knowledge_inventory.json').write_text(json.dumps(inventory, indent=2)+'\n')
    (ROOT / 'config/dfm_evals_european_knowledge.yaml').write_text(yaml.safe_dump({'sets': sets}, sort_keys=False))


if __name__ == '__main__':
    main()
