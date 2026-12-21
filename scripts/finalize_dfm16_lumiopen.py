"""Publish local, receipt-verified LumiOpen packages and extend the December 5 sample."""
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from dfm12.io import atomic, file_hash, load, rows, write_json
from scripts import package_dfm16_reservoirs as packages
from scripts import verify_dfm16_packages as verifier
from scripts.dfm16_lumiopen_addendum import BASE, MODEL, REVIEW, ROOT

SAMPLE = BASE.parent / 'sampled_dfm16_lumiopen_addendum_v1_20261207'


def reviewed(ROOT=ROOT):
    inputs = ROOT / 'inputs'
    manifest = inputs / 'manifest.json'
    assert file_hash(manifest) == load(ROOT / 'screened.json')['manifest_sha256']
    seen = set()
    for chunk in load(manifest)['chunks']:
        folder = ROOT / 'results' / chunk['job_id']
        receipt = load(folder / 'receipt.json')
        source = inputs / chunk['input']
        assert file_hash(source) == chunk['sha256'] == receipt['input_sha256']
        assert receipt['model'] == MODEL
        journal = folder / 'results.jsonl'
        assert file_hash(journal) == receipt['results_sha256']
        records = {r['audit_id']: r for r in rows(source)}
        assert len(records) == chunk['rows'] == receipt['rows']
        receipt_hash = file_hash(folder / 'receipt.json')
        for verdict in rows(journal):
            key = verdict['audit_id']
            row = records.pop(key)
            assert key not in seen and verdict['input_id'] == row['id']
            seen.add(key)
            if verdict['status'] == 'reviewed' and verdict['review']['decision'] == 'accept':
                yield row, dict(model=MODEL, receipt_sha256=receipt_hash, **verdict)
        assert not records
    assert len(seen) == load(ROOT / 'screened.json')['audit_rows']


def integrate(ROOT=ROOT, BASE=BASE, SAMPLE=SAMPLE, REVIEW=REVIEW, package_name=None, card_name=None):
    packages.STAGE = ROOT / 'package-staging'
    packages.EXPORT = verifier.EXPORT = ROOT / 'exports'
    template = BASE / 'chat_template.jinja'
    tokenizer = Path(load(BASE / 'metadata.json')['tokenizer_info']['tokenizer_path']).resolve()
    shards, buffers = defaultdict(list), defaultdict(list)
    origins, modes = {}, {}

    def flush(name):
        batch = buffers[name]
        index = len(shards[name])
        training = ROOT / 'training' / name / f'{index:05}.jsonl'
        with atomic(training) as f:
            for r, _ in batch:
                f.write(json.dumps({k: r[k] for k in ('messages', 'target_message_index', 'tools') if k in r}, ensure_ascii=False)+'\n')
        public = (packages.public(r['id'], r['language'], r['task'], r['messages'], r.get('tools', []),
                                  r['provenance'], audit, r['target_message_index'], r['native_tokens'],
                                  r['enable_thinking']) for r, audit in batch)
        shards[name].append(packages.write_part(name, index, public))
        batch.clear()

    for row, audit in reviewed(ROOT):
        thinking = row['enable_thinking']
        component = 'nemotron-math-fi-thinking' if thinking else 'poro2-'+row['language']+'-'+row['provenance']['component']+'-direct'
        name = (package_name or 'dfm16-lumiopen-'+component+'-r1').format(mode='thinking' if thinking else 'direct')
        prov = row['provenance'].copy()
        card = REVIEW / (card_name or (prov['repo_id'].split('/')[-1]+'.md'))
        prov['attribution'] = str(card.relative_to(Path.cwd()))
        row['provenance'] = prov
        origins[name], modes[name] = prov['repo_id'], thinking
        buffers[name].append((row, audit))
        if len(buffers[name]) == 1024:
            flush(name)
    receipts, upload = [], []
    for name in sorted(buffers):
        if buffers[name]:
            flush(name)
        package = packages.finish(name, shards[name], [origins[name]], 'Complete targets passed the DFM16 overlap screen and Qwen audit. See the attached upstream dataset card for attribution and usage terms.')
        upload.append(verifier.verify(package))
        tokenized = ROOT / 'tokenized' / name
        command = [sys.executable, '-m', 'scripts.tokenize_chat_template', str(ROOT/'training'/name),
                   '-o', str(tokenized), '--workers', '32', '--tokenizer-path', str(tokenizer),
                   '--chat-template', str(template)]
        if modes[name]:
            command.append('--enable-thinking')
        subprocess.run(command, check=True)
        for index, part in enumerate(shards[name]):
            target = tokenized / f'{index:05}.jsonl'
            lengths = np.load(target/'inst_len.npy') + np.load(target/'resp_len.npy')
            expected = [r['native_tokens'] for r in rows(packages.EXPORT/name/part['file'])]
            assert np.array_equal(lengths, expected) and int(lengths.max()) <= 4096
        path = ROOT/'source-receipts'/(name+'.json')
        write_json(path, dict(repo_id=package['hf_repo_id'], tokenized_path=str(tokenized),
                              rows=package['rows'], tokens=package['tokens'], repeat=1,
                              category=1 if modes[name] else 2 if 'europarl' in name else 0,
                              template_sha256=file_hash(template), tokenizer_sha256=file_hash(tokenizer)))
        receipts.append(path)
    write_json(ROOT/'upload-plan.json', dict(packages=upload, rows=sum(p['rows'] for p in upload)))
    if not receipts:
        write_json(ROOT/'integration.json', dict(status='zero_accepted', packages=[]))
        return
    if not SAMPLE.exists():
        cmd = [sys.executable, '-m', 'scripts.sample_dfm16', '--extend-existing-dfm16',
               '--base', str(BASE), '--output', str(SAMPLE)]
        for path in receipts:
            cmd.extend(['--additional-source', str(path)])
        subprocess.run(cmd, check=True)
    ready = load(SAMPLE/'validated.json')
    assert load(SAMPLE/'build-inputs.json')['receipts'] == [file_hash(p) for p in receipts]
    assert ready == load(SAMPLE/'ready.json') and ready['base'] == str(BASE)
    for old, new in zip(load(BASE/'validated.json')['epochs'], ready['epochs'], strict=True):
        assert new['tokens'] == old['tokens'] + sum(p['tokens'] for p in upload)
        assert new['rows'] == old['rows'] + sum(p['rows'] for p in upload)
    write_json(ROOT/'integration.json', dict(sample=str(SAMPLE), epochs=ready['epochs'], packages=upload,
                                             audit=load(ROOT/'audited.json'), overlap=load(ROOT/'overlap/decisions/summary.json')))
