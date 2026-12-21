"""Verify local DFM16 HF package contents and assemble the offline upload plan."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path

from huggingface_hub.utils import validate_repo_id
import pyarrow.parquet as pq
from dfm12.io import atomic, file_hash, load, write_json
from scripts.package_dfm16_reservoirs import EXPORT, RELEASE, SCHEMA


def references(value, attachments, sources):
    if isinstance(value, dict):
        repo = value.get('repo_id')
        if isinstance(repo, str):
            sources.add((repo, str(value.get('revision') or '')))
        for key, child in value.items():
            if key == 'attribution' and isinstance(child, str) and child.startswith('data/'):
                original = Path(child).resolve(strict=True)
                if not original.is_relative_to(Path('data').resolve()):
                    raise ValueError(child)
                attachments.add(child)
            elif isinstance(child, (dict, list)):
                references(child, attachments, sources)
    elif isinstance(value, list):
        for child in value:
            references(child, attachments, sources)


def verify(package):
    validate_repo_id(package['hf_repo_id'])
    if package['hf_repo_id'].split('/')[-1] != package['name']:
        raise ValueError(f"Package folder and HF name disagree: {package['name']}")
    folder = EXPORT / package['name']
    manifest = folder / 'metadata/manifest.json'
    assert load(manifest) == package
    expected = {p['file'] for p in package['files']}
    assert expected == {p.relative_to(folder).as_posix() for p in (folder/'data').glob('*.parquet')}
    sources, attachments = set(), set()
    for part in package['files']:
        path = folder / part['file']
        assert file_hash(path) == part['sha256'], path
        pf = pq.ParquetFile(path)
        assert pf.schema_arrow == SCHEMA and pf.metadata.num_rows == part['rows'], path
        tokens = 0
        for batch in pf.iter_batches(columns=['native_tokens', 'provenance_json']):
            tokens += batch.column(0).sum().as_py()
            for item in batch.column(1).to_pylist():
                references(json.loads(item), attachments, sources)
        assert tokens == part['tokens'], path
    meta = folder/'metadata'
    output = meta/'upstream-attribution.jsonl.gz'
    tmp = output.with_suffix('.tmp')
    with tmp.open('wb') as stream, gzip.GzipFile(filename='', fileobj=stream, mode='wb', mtime=0) as compressed:
        for name in sorted(attachments):
            doc = Path(name)
            content = load(doc) if doc.suffix == '.json' else doc.read_text()
            record = dict(original_path=name, sha256=file_hash(doc), document=content)
            compressed.write((json.dumps(record, ensure_ascii=False)+'\n').encode())
    tmp.replace(output)
    write_json(meta/'attribution-receipt.json', dict(file='metadata/'+output.name, sha256=file_hash(output), documents=len(attachments)))
    upstream = []
    for repo_id, revision in sorted(sources):
        item = dict(repo_id=repo_id, revision=revision)
        if '/' in repo_id and not repo_id.startswith('local/'):
            try:
                validate_repo_id(repo_id)
            except ValueError:
                pass
            else:
                item['dataset_url'] = 'https://huggingface.co/datasets/'+repo_id
                if len(revision)==40 and all(c in '0123456789abcdef' for c in revision):
                    item['revision_url'] = item['dataset_url']+'/tree/'+revision
        upstream.append(item)
    write_json(meta/'sources.json', dict(origins=package['origins'], upstream=upstream))
    card = folder/'README.md'
    contents = card.read_text()
    updated = contents
    if 'license_link:' not in updated.split('---', 2)[1]:
        license_url = f"https://huggingface.co/datasets/{package['hf_repo_id']}/blob/main/README.md#sources-and-terms"
        updated = updated.replace('license: other\n', f'license: other\nlicense_link: {license_url}\n', 1)
    if '## Upstream attribution attachments' not in updated:
        updated += '\n## Upstream attribution attachments\n\nSee `metadata/sources.json` for the upstream identifiers and available revisions. Local attribution documents referenced by row provenance are included in `metadata/upstream-attribution.jsonl.gz`.\n'
    if updated != contents:
        with atomic(card) as f:
            f.write(updated)
    return dict(repo_id=package['hf_repo_id'], path=str(folder), rows=package['rows'], tokens=int(package['tokens']), metadata_sha256={p.name:file_hash(p) for p in [card,*sorted(meta.iterdir())]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--reservoirs-only', action='store_true')
    group.add_argument('--prepared-prefix', action='store_true')
    args = parser.parse_args()
    source = RELEASE/'reservoir-packages.json' if args.reservoirs_only else EXPORT/'manifest.json'
    if args.prepared_prefix:
        source = RELEASE/'prefix-packages.json'
    manifest = load(source)
    with ProcessPoolExecutor(12) as pool:
        verified = list(pool.map(verify, manifest['packages']))
    pending = set(manifest.get('public_upload_pending_terms', []))
    plan = dict(source_manifest_sha256=file_hash(source), packages=[p for p in verified if p['repo_id'] not in pending], pending_terms=[p for p in verified if p['repo_id'] in pending], uploaded=False)
    if not args.reservoirs_only and not args.prepared_prefix:
        for key, name in [('inherited_additions', 'inherited-additions.json'),
                          ('dyna_source_dispositions', 'dyna-source-dispositions.json'),
                          ('independent_audit_lineage', 'main-primary-lineage.json')]:
            inventory = RELEASE/name
            plan[key] = dict(path=str(inventory), sha256=file_hash(inventory))
    output = 'reservoir-verification.json' if args.reservoirs_only else 'upload-plan.json'
    if args.prepared_prefix:
        output = 'prefix-verification.json'
    write_json(RELEASE/output, plan)


if __name__ == '__main__':
    main()
