"""Prepare provenance-based exclusions; not a certified refusal-free dataset.

Indices address raw parquet conversations, never expanded tokenized targets.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq

MARKERS = ('wildjailbreak', 'wildguardmix', 'coconot')
DEDICATED = 'dfm_dyna_instruct__data__da-refusals__da-refusals.parquet'

def exclusion_reason(row):
    # Provenance fields only: never keyword-match user questions or answers here.
    for key in ('source', 'source_dataset'):
        value = str(row.get(key, '')).lower()
        for marker in MARKERS:
            if marker in value:
                return 'training_family:' + marker
    if str(row.get('domain', '')).lower() == 'safety':
        return 'declared_safety_training_domain'
    return None

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()

def prepare(output):
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    manifest_path = Path('data/dfm15-daen/v1/sources.json')
    inventory = json.loads(manifest_path.read_text())
    # This earlier manifest inventories the full multilingual backing; its DA/EN
    # decisions are deliberately NOT used for this derivative.
    entries = [e for e in inventory['entries'] if e['name'] == DEDICATED]
    if len(entries) != 1:
        raise ValueError('Dedicated refusal source identity is not unique')
    dedicated = dict(name=DEDICATED, path=entries[0]['path'],
                     tokenized_targets=len(np.load(Path(entries[0]['path'])/'resp_len.npy', mmap_mode='r')),
                     reason='dedicated_refusal_training_source')
    files = []; total = Counter()
    for family in ('allenai_tulu_3_sft_mixture', 'dolci_instruct_sft'):
        paths = sorted((Path('data/downloads/datasets')/family).rglob('*.parquet'))
        if not paths:
            raise FileNotFoundError(family)
        for path in paths:
            parquet = pq.ParquetFile(path)
            columns = [k for k in ('source', 'source_dataset', 'domain') if k in parquet.schema_arrow.names]
            if not columns:
                raise ValueError('No provenance columns: ' + str(path))
            rejected = []; counts = Counter(); offset = 0
            for batch in parquet.iter_batches(columns=columns):
                for row in batch.to_pylist():
                    reason = exclusion_reason(row)
                    if reason:
                        rejected.append(offset); counts[reason] += 1
                    offset += 1
            if offset != parquet.metadata.num_rows:
                raise ValueError('Row count mismatch')
            target = output/'raw-exclusions'/family/(path.name+'.npy')
            target.parent.mkdir(parents=True, exist_ok=True)
            np.save(target, np.asarray(rejected, dtype=np.uint64))
            files.append(dict(source=str(path.resolve()), source_sha256=digest(path),
                              raw_rows=offset, excluded_raw_conversations=len(rejected),
                              reasons=dict(counts), excluded_indices=str(target.resolve()),
                              indices_sha256=digest(target)))
            total.update(counts)
    result = dict(schema='dfm15-helpful-provenance-exclusions-v1',
                  status='source_selection_prepared_content_review_pending',
                  base='full multilingual DFM15; existing tokenizer and sampling policy',
                  inventory=str(manifest_path), inventory_sha256=digest(manifest_path),
                  dedicated_sources=[dedicated], raw_files=files,
                  excluded_raw_conversations=sum(total.values()), reasons=dict(total),
                  limitations=[
                      'Raw conversation indices must be mapped to every expanded assistant target; never apply directly to tokenized row arrays.',
                      'Counts are source reservoir counts, not unique examples or sampled epoch exposure.',
                      'Other mixtures and translated variants still require content review; no refusal-free claim.',
                      'No tokenization, sampled dataset, production configuration or existing data modified.'])
    (output/'selection.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k: result[k] for k in ('status', 'excluded_raw_conversations', 'reasons')}), flush=True)

if __name__ == '__main__':
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--output', type=Path, default=Path('data/dfm15-helpful/provenance-v1'))
    prepare(p.parse_args().output)
