"""Rebuild the December 5 physical inventory from repository receipts."""
import argparse
import factual_flan
import csv
import gzip
import hashlib
import io
import json
import re
from functools import lru_cache
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from policy import ACTIONS, apply_lineage, evaluate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / 'data'
BACK = DATA / 'sampled_dfm16_release_v1_20261205'
RELEASE = DATA / 'dfm16/release-v1-20261205'
AUDIT = ROOT / 'logs/analysis/dfm15-openeurollm-20261205'
MANIFEST = DATA / 'category_preparation/dfm15-epoch0-source-domains-20261020/category-manifest.json'
TOTAL = 286443517900


def load(path):
    return json.loads(path.read_bytes())


def compact(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def label(path):
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def write_rows(path, rows):
    with path.open('wb') as f, gzip.GzipFile(filename='', fileobj=f, mode='wb', mtime=0) as g:
        for row in rows:
            g.write((compact(row) + '\n').encode())


def add_response_ranges(spans, ranges, index_path, key, role, matches_locator):
    pos = 0
    selected = []
    for row in spans:
        if not matches_locator(row['locator']):
            selected.append(row)
            continue
        row = dict(row,shard_start=row.get('shard_start',row['start']))
        cursor = row['start']
        while pos<len(ranges) and ranges[pos,0]<row['end']:
            start,end = map(int,ranges[pos,:2])
            require(cursor<=start<end<=row['end'],'matched response outside native shard')
            if cursor<start:
                selected.append(dict(row,start=cursor,end=start))
            pos += 1
            while pos<len(ranges) and ranges[pos,0]==end and ranges[pos,1]<=row['end']:
                end = int(ranges[pos,1])
                pos += 1
            selected.append(dict(row,start=start,end=end,lineage_evidence=label(index_path),
                                 parts=[*row.get('parts',[]),dict(component=key,role=role)]))
            cursor = end
        if cursor<row['end']:
            selected.append(dict(row,start=cursor))
    require(pos==len(ranges),'unmapped response range')
    return selected


def acquired_file(source, snapshots):
    shard = DATA/'tokenized_dfm11'/source
    target = shard.resolve()
    folder, _, suffix = target.name.partition('__')
    if target.parent.name == 'tokenized_dfm6_direct_jinja' and folder in snapshots:
        root = DATA/'downloads/datasets'/folder
        raw = root
        while suffix and not (raw/suffix).is_file():
            part, sep, suffix = suffix.partition('__')
            if not sep or not (raw/part).is_dir():
                break
            raw = raw/part
        if suffix and (raw/suffix).is_file():
            raw = raw/suffix
            meta = shard/'metadata.json'
            download = root/'.cache/huggingface/download'/(str(raw.relative_to(root))+'.metadata')
            if meta.is_file() and download.is_file():
                identity = load(meta)
                stat = raw.stat()
                if (stat.st_size, int(stat.st_mtime)) == (identity.get('source_size'),identity.get('source_mtime')):
                    return (label(raw), download.read_text().splitlines()[0],
                                snapshots[folder]['repository_id'], download, meta, root/'README.md')
    return None


@lru_cache(maxsize=None)
def captured_card(path):
    body = path.read_text(errors='replace')
    head = body.split('---',2)
    if len(head) != 3 or head[0].strip():
        return None
    match = re.search(r'^license:\s*([a-z0-9.-]+)\s*$',head[1],re.M | re.I)
    return match.group(1).lower() if match else None


def build(out, profiles_path, fingerprint):
    out.mkdir(parents=True, exist_ok=True)
    evidence = {}

    def pin(path):
        key = label(path)
        if key not in evidence:
            evidence[key] = sha(path)
        return key

    def read(path):
        pin(path)
        return load(path)

    profiles = read(profiles_path)
    pin(HERE/'example_lineage.py')
    pin(HERE/'verify_payload.py')
    for path in (HERE/'build.py', HERE/'policy.py', HERE/'hash_backing.py',
                 ROOT/'scripts/sample_dfm16.py', ROOT/'scripts/prepare_metadata_categories.py',
                 ROOT/'scripts/build_dfm15_full_sample.py'):
        pin(path)
    backing = np.load(BACK/'tokens.npy', mmap_mode='r')
    stat = (BACK/'tokens.npy').stat()
    require(stat.st_size == fingerprint['bytes'] and stat.st_mtime_ns == fingerprint['mtime_ns'],
            'recompute backing fingerprint')
    require(backing.shape == (TOTAL,) and read(BACK/'tokens-complete.json')['stored_tokens'] == TOTAL,
            'unexpected backing shape')
    metadata = read(BACK/'metadata.json')
    template = pin(BACK/'chat_template.jinja')
    tokenizer = pin(Path(metadata['tokenizer_info']['tokenizer_path']))
    compared = read(HERE/'payload-verification.json')
    require(compared['compared_tokens'] == TOTAL and compared['backing_mtime_ns'] == stat.st_mtime_ns
            and compared['validated_sha256'] == sha(BACK/'validated.json'), 'payload verification mismatch')
    ready = read(BACK/'ready.json')
    require(read(BACK/'validated.json') == ready and ready['metadata_sha256'] == sha(BACK/'metadata.json'),
            'release metadata mismatch')
    for ep in ready['epochs']:
        verify = read(BACK/f"epoch_{ep['epoch']}"/'verified.json')
        require(verify == ep, 'epoch receipt mismatch')
    integration = read(RELEASE/'integration.json')
    verification = read(RELEASE/'appended-token-verification.json')
    require(verification['integration_sha256'] == sha(RELEASE/'integration.json'), 'integration mismatch')
    prior = Path(ready['base'])
    old = read(prior/'validated.json')
    parent = Path(old['base'])
    inherited = read(MANIFEST)
    cards = read(AUDIT/'cards.json')
    pinned_cards = {(c['repo'],c['revision']):c for c in read(HERE/'pinned-cards.json')}
    repairs = {r['name']:r for r in read(DATA/'dfm15/native-reasoning-v2/repairs.json')['parts']}
    original_shards = {}
    mimir = ROOT.parent/'Mimir'
    direct_path = mimir/'MTCv1.5/direct-source-manifest.json'
    direct = read(direct_path)
    pin(mimir/'tools/mtc_v15_sources.py')
    verified = read(mimir/'provenance/mtcv15-direct-rebuild.json')
    require(verified['status']=='matched' and verified['signature']['direct_manifest']==sha(direct_path),
            'MTCv1.5 reconstruction evidence mismatch')
    direct_tasks = {t['name']:t for t in direct['tasks']}
    tenth = {t['task']:t['input'] for t in direct['extra']['dfm10']['tasks']}
    later = {}
    for v in (12,13):
        path = ROOT/f'config/data/dfm{v}_hf_rebuild.json'
        recipe = read(path)
        for c in recipe['components']:
            repo = c.get('hf_repo_id') or c['repo_id']
            rev = recipe['packages'][repo]['revision']
            for part in c['tokenized_parts']:
                later[f'dfm{v}',Path(part).name] = (repo,rev,label(path))

    rebuild_path = ROOT/'config/data/dfm9_hf_rebuild.json'
    rebuild = read(rebuild_path)
    locked_tasks = {t['task']:t for t in rebuild['tasks']}
    by_friendly = {a['friendly']:(repo,a) for repo,a in rebuild['acquisitions'].items()}
    aliases = {'nemotron_swe_windowed':'nemotron_swe','croco_munin_da_sft':'croco_munin_da_50k',
               'gsm_symbolic_da':'multilingual_gsm_symbolic'}
    swe_verify = read(HERE/'swe-verification.json')
    swe_repo,swe_lock = by_friendly['nemotron_swe']
    require(swe_verify['files']==swe_lock['files'] and swe_verify['revision']==swe_lock['revision'],
            'SWE acquisition changed')
    swe_converted = DATA/'converted_sources/nemotron_swe_repaired'
    repaired_names = {r['source'] for r in read(swe_converted/'conversion_summary.json')['results']}
    cardref = pin(AUDIT/'cards.json')
    table = AUDIT/'source-ranges.tsv'
    pin(table)
    history_path = ROOT/'legal/registers/dfm9-copyright-basis-register.csv'
    pin(history_path)
    with history_path.open() as f:
        history = {r['source_id'].lower(): r for r in csv.DictReader(f)}
    for fn in ('dfm9-source-dag-nodes.csv','dfm9-source-dag-edges.csv'):
        pin(history_path.parent/fn)
    terminal = DATA/'converted_sources/nemotron_terminal_corpus_native'
    terminal_manifest = terminal/'manifest.json'
    terminal_lineage = read(HERE/'terminal-lineage.json')
    pin(HERE/'terminal_lineage.py')
    require(terminal_lineage['manifest_sha256']==sha(terminal_manifest),'terminal lineage input changed')
    terminal_files = {r['output_file'].replace('/','__'):r for r in read(terminal_manifest)['files']}
    factual_path = ROOT/factual_flan.REGISTER
    pin(factual_path)
    pin(ROOT/factual_flan.REPORT)
    pin(HERE/'factual_flan.py')
    with factual_path.open() as f:
        factual = {r['family']:r for r in csv.DictReader(f)}
    factual_counts = Counter()
    sapient_path = history_path.parent/'dfm9-sapient-instruction-family-inventory.csv'
    pin(sapient_path)
    with sapient_path.open() as f:
        sapient = {(r['category'],r['filename']):r for r in csv.DictReader(f)}
    snapshot_path = history_path.parent/'hf-snapshot-register.csv'
    pin(snapshot_path)
    with snapshot_path.open() as f:
        snapshots = {r['local_dataset_name']:r for r in csv.DictReader(f)}
    pin(ROOT/'wiki/pages/dfm10-plan.md')
    pin(ROOT/'data_io/prefix_config_dfm11.yaml')
    pin(ROOT/'wiki/pages/dfm9-plan/hf-rebuild-recipe.md')
    prefix_history = {r['dfm9_prefix_or_category']:r['source_id'] for r in history.values()}
    registry = {}
    for path in (ROOT/'config/dfm13_sources.json', ROOT/'config/dfm14_sources.json', parent.parents[1]/'config/dfm15_sources.json'):
        for item in read(path)['additions']:
            registry[path.name, item['name']] = item
    pin(parent/'validated.json')
    components, spans = {}, []
    end = 0

    def component(name, revision, repos, origins, review, ref, local_card=None):
        data = dict(name=name, revision=revision, repositories=repos, origins=origins,
                    review=review, provenance=ref, local_card=local_card)
        key = hashlib.sha256(compact(data).encode()).hexdigest()[:24]
        if key not in components:
            data['cards'] = {r: cards[r] for r in repos if r in cards}
            for repo in repos:
                capture = pinned_cards.get((repo,revision))
                if capture and capture['status']==200:
                    data['cards'][repo] = dict(data['cards'].get(repo,{}),revision=revision,
                        license=capture.get('license'),card_status=200,local_fallback=None,
                        evidence='legal/dfm16/pinned-cards.json#'+repo+'@'+revision,
                        card_url=capture['url'], card_sha256=capture['sha256'], attestations=capture.get('attestations',{}))
            if local_card and len(repos)==1:
                path = ROOT/local_card
                record = path.parent/'.cache/huggingface/download/README.md.metadata'
                if record.is_file() and record.read_text().splitlines()[0] == revision:
                    pin(record)
                    data['captured_license'] = captured_card(path)
            data['historical_leads'] = [history[r.lower()]['source_id'] for r in repos if r.lower() in history]
            components[key] = data
        return key

    def span(start, stop, owner, locator, stage):
        nonlocal end
        require(start == end and start < stop <= TOTAL, f'invalid interval {start},{stop} after {end}')
        spans.append(dict(start=start, end=stop, component=owner, locator=locator, stage=stage))
        end = stop

    from concurrent.futures import ThreadPoolExecutor
    names = [r['source'] for r in inherited['ranges'] if r['stage']=='dfm11']
    with ThreadPoolExecutor(24) as pool:
        matched_files = dict(zip(names, pool.map(lambda n: acquired_file(n,snapshots),names),strict=True))
    with table.open() as f:
        for r, raw in zip(csv.DictReader(f, delimiter='\t'), inherited['ranges'], strict=True):
            start, stop = int(r['start']), int(r['end'])
            source, stage = r['source'], r['stage']
            require((start, stop, source, stage) == tuple(raw[k] for k in ('start','end','source','stage')),
                    'inherited range mismatch')
            if stage.startswith('math-conditioning'):
                folder = 'math-answer-conditioning' + ('-v2' if stage == 'math-conditioning' else '')
                mapping = parent.parent/'dfm15'/folder/'mapping.npz'
                pin(mapping)
                with np.load(mapping) as z:
                    rows, variants = z['old'], z['new']
                ends = np.array([s['end'] for s in spans])
                owners = np.searchsorted(ends, rows[:, 0], side='right')
                require(np.all(rows[:, 2]+rows[:, 3] <= ends[owners]), 'conditioning crosses source')
                require(np.all(variants[:,0]+variants[:,1] == variants[:,2]) and
                        np.all(variants[:-1,2]+variants[:-1,3] == variants[1:,0]), 'conditioning gap')
                limits = [0, *(np.flatnonzero(np.diff(owners)) + 1), len(rows)]
                for lo, hi in zip(limits, limits[1:]):
                    a, b = variants[lo], variants[hi-1]
                    span(int(a[0]), int(b[2]+b[3]), spans[owners[lo]]['component'],
                         f'{label(mapping)}#rows={lo}:{hi}', stage)
                require(end == stop, 'conditioning boundary')
                continue
            if start == stop:
                continue
            family = source.split('__')[0]
            stage_registry = {'dfm13':'dfm13_sources.json', 'dfm14':'dfm14_sources.json', 'dfm15-addition':'dfm15_sources.json'}
            item = registry.get((stage_registry.get(stage), family), {})
            repos = r['repository_candidates'].split('|') if r['repository_candidates'] else []
            revision = item.get('hf_revision') or item.get('revision')
            authoritative = item.get('hf_repo_id') if item.get('hf_revision') else item.get('repo_id')
            if authoritative:
                repos = [authoritative]
            ref = label(MANIFEST)
            local_card = None
            if family == 'no_robots':
                folder = DATA/'downloads/datasets/no_robots'
                path = folder/'.cache/huggingface/download'/('data/'+source.split('__')[-1]+'.metadata')
                pin(path)
                revision = path.read_text().splitlines()[0]
                local_card = pin(folder/'README.md')
                repos = ['HuggingFaceH4/no_robots']
                require(cards[repos[0]]['revision'] == revision and 'cc-by-nc-4.0' in (folder/'README.md').read_text(),
                        'No Robots rights snapshot mismatch')
            origins = dict(origins=item.get('origins', []), declared_terms=item.get('license'),
                           upstream=item.get('repo_id'), upstream_revision=item.get('revision'),
                           target_policy=item.get('target_policy')) if item else []
            lead = sapient.get((family,source.partition('__')[2]))
            if lead:
                origins = {k:lead[k] for k in ('family','upstream_repo','hf_revision','hf_license','working_basis','mapping_status')}
                origins['historical_evidence'] = label(sapient_path)
            if not repos and family in prefix_history:
                repos = [prefix_history[family]]
            if family == 'nemotron_swe_windowed':
                repos = ['nvidia/Nemotron-SFT-SWE-v2']
            raw_path = None
            raw_match = matched_files.get(source) if stage == 'dfm11' else None
            if raw_match:
                raw_path, revision, repository, download, meta, card_path = raw_match
                repos = [repository]
                pin(download)
                pin(meta)
                local_card = pin(card_path) if card_path.is_file() else None
            if stage=='dfm11' and source in locked_tasks:
                task = locked_tasks[source]
                require((DATA/task['reference']).samefile(DATA/'tokenized_dfm11'/source),
                        'historical input lock points to different tokenizer shard')
                friendly = aliases.get(family,family)
                repository, acquisition = by_friendly[friendly]
                repos, revision, ref = [repository], acquisition['revision'], label(rebuild_path)
                origins = dict(acquisition=friendly,task=task['task'],mode=task['mode'])
                if family=='nemotron_swe_windowed':
                    origins['swe_subset'] = 'agentless' if 'agentless' in source else 'agentic'
                    local_card = pin(DATA/'downloads/datasets/nemotron_swe/README.md')
            if stage=='dfm11' and family=='nemotron_swe_repaired':
                relative = Path(*source.split('__')[1:])
                converted = swe_converted/relative
                sig = read(DATA/'tokenized_dfm11'/source/'metadata.json')
                require(relative.name in repaired_names and converted.stat().st_size==sig['source_size']
                        and int(converted.stat().st_mtime)==sig['source_mtime'], 'repaired SWE tokenizer input mismatch')
                repos,revision,ref = [swe_repo],swe_lock['revision'],label(swe_converted/'conversion_summary.json')
                origins = dict(swe_subset='agentless' if relative.parts[0]=='agentless' else 'agentic',
                               converted_file=label(converted), acquisition=label(HERE/'swe-verification.json'))
                local_card = pin(DATA/'downloads/datasets/nemotron_swe/README.md')
            if stage == 'dfm11' and family == 'nemotron_terminal_corpus_native':
                row = terminal_files[source]
                downloaded = DATA/'downloads/datasets/nemotron_terminal_corpus'
                raw_file = downloaded/row['source_file']
                filtered = DATA/'filtered_sources/nemotron_terminal_corpus'/row['source_file']
                converted = (terminal/row['output_file']).stat()
                token_dir = (DATA/'tokenized_dfm11'/source).resolve()
                token_meta = read(token_dir/'metadata.json')
                require(token_dir.parent.name == 'tokenized_dfm10_nemotron_terminal_native' and
                        filtered.samefile(raw_file) and raw_file.stat().st_size==row['source_bytes'] and
                        converted.st_size==row['output_bytes']==token_meta['source_size'] and
                        int(converted.st_mtime)==token_meta['source_mtime'], 'terminal source chain mismatch')
                download = downloaded/'.cache/huggingface/download'/(row['source_file']+'.metadata')
                pin(download)
                revision = download.read_text().splitlines()[0]
                repos = ['nvidia/Nemotron-Terminal-Corpus']
                local_card = pin(downloaded/'README.md')
                raw_path = label(raw_file)
                ref = label(terminal_manifest)
                origins = dict(stream=row['source_file'].split('/')[0], source_file=row['source_file'],
                               trajectory_provenance=terminal_lineage['files'][row['source_file']],
                               retained='Conversation including assistant history and tool output',
                               upstream_metadata='Retained in converted Parquet upstream_metadata column')
            if family == 'flan_factual' and raw_match and revision == factual_flan.REVISION:
                task = factual_flan.family(source)
                rec = factual[task]
                factual_counts[task] += 1
                origins = dict(factual_family=task, upstream=rec['canonical_upstream'],
                               retained_expression=rec['retained_expression'], caveat=rec['remaining_caveat'],
                               working_basis=rec['working_basis'])
                if task == 'TriviaQA':
                    origins['working_basis'] = 'Project-owner acceptance of publisher Apache-2.0 representation for retained question/answer transformations'
                    origins['caveat'] = 'Publisher ownership disclaimer and historical reservation uncertainty remain; evidence documents excluded.'
            if family in ('dbc','dbc_repaired','lexdk'):
                origins = dict(agreement='Lex.dk' if family=='lexdk' else 'DBC', register=label(history_path))
            recovered = None
            if not revision and stage=='dfm11':
                t = direct_tasks[source]
                transform = direct['transforms'].get(t.get('transform'),{})
                source_handle = t.get('source') or transform.get('source')
                handles = []
                multi = transform.get('inputs',{})
                if multi:
                    prefix = {'xlam_native_tool_use':'xlam_function_calling_60k'}.get(family,family)
                    if family=='giannor_tv2r_instruction':
                        prefix = t['file'].split('/')[1]
                    handles = [h for filename,h in multi.items() if filename.split('/')[0]==prefix]
                if t.get('extra')=='dfm11' and family.startswith('dfm11-fineinstructions-'):
                    lang = 'en' if family.startswith('dfm11-fineinstructions-en') else 'da'
                    handles = list(direct['extra']['dfm11']['packages']['dfm11-fineinstructions-'+lang].values())
                if t.get('extra')=='dfm10':
                    group = {'data__all_sft_splits.parquet':'charter','alexandra_dacoref__train.jsonl':'dacoref',
                             'alexandra_nordjylland_original__train.jsonl':'nordjylland','elrc_medical_en_da__train.parquet':'elrc',
                             'nhs_synthetic_clinical_notes__train.parquet':'nhs'}.get(source)
                    if group:
                        handles = list(direct['extra']['dfm10']['upstream'][group].values())
                if handles:
                    identities = {(direct['sources'][h]['repo'],direct['sources'][h]['revision']) for h in handles}
                    require(len(identities)==1,'mixed transformation sources: '+source)
                    recovered = (*identities.pop(),label(direct_path))
                if source_handle in direct['sources']:
                    f = direct['sources'][source_handle]
                    if f['kind']=='hf':
                        recovered = (f['repo'],f['revision'],label(direct_path))
                    elif f['kind']=='agreement':
                        revision = 'sha256:'+f['sha256']
                        origins = dict(origins, acquisition='controlled agreement file', version_basis='content digest')
                        repos = []
                elif t.get('extra')=='dfm10':
                    material = tenth[source]
                    if material.get('agreement_exception') and material.get('source') in direct['sources']:
                        f = direct['sources'][material['source']]
                        require(f['kind']=='agreement','wrong agreement material')
                        revision = 'sha256:'+f['sha256']
                        origins = dict(origins, acquisition='controlled agreement file', version_basis='content digest')
                        repos = []
                    if material.get('repo_id') and material.get('revision'):
                        recovered = (material['repo_id'],material['revision'],label(direct_path))
                elif t.get('extra')=='dfm11':
                    pkg,_,file = t['file'].partition('/')
                    source_id = direct['extra']['dfm11']['packages'].get(pkg,{}).get(file)
                    if source_id:
                        f = direct['sources'][source_id]
                        if f['kind']=='hf':
                            recovered = (f['repo'],f['revision'],label(direct_path))
            if not revision and (stage,source) in later:
                recovered = later[stage,source]
            if recovered:
                repository,revision,ref = recovered
                repos = [repository]
                origins = dict(prior=origins,revision_basis='pinned reconstruction input')
            if stage == 'native-repair':
                name = source.removesuffix(':native')
                repair = repairs[name]
                original = original_shards[name]
                require((original['start'],original['end']-original['start'],stop-start)==
                        (repair['offset'],repair['tokens'],repair['new_tokens']), 'native repair provenance mismatch')
                owner = components[original['component']]
                revision,repos,origins,local_card = (owner[k] for k in ('revision','repositories','origins','local_card'))
                ref = label(DATA/'dfm15/native-reasoning-v2/repairs.json')
            key = component(family, revision, repos, origins, r['review_result'], ref, local_card)
            span(start, stop, key, source, stage)
            if stage != 'native-repair':
                original_shards[source] = spans[-1]
            else:
                spans[-1]['original_start'] = repair['offset']
            if raw_path:
                spans[-1]['source_file'] = raw_path
    require(end == inherited['stored_tokens'] == load(parent/'validated.json')['stored_tokens'], 'DFM15 extent')
    require(factual_counts == {k:int(r['source_files']) for k,r in factual.items()},
            'factual FLAN retained filenames differ from reviewed scope')
    pkg_inputs = read(RELEASE/'package-inputs.json')['sources']
    pkg_receipt = read(RELEASE/'prefix-verification.json')
    pending = {r['repo_id'].split('/')[-1] for r in pkg_receipt['pending_terms']}
    conversions = read(RELEASE/'inherited-additions.json')['additions']
    initial = DATA/'dfm16/decisions-v1/preparation_summary.json'
    hetionet = DATA/'dfm16/hetionet/prepared.json'
    first = read(initial)['sources'] + [read(hetionet)]
    second = [Path(p) for p in integration['sources']]
    inputs = read(BACK/'build-inputs.json')
    require(inputs['validated_sha256'] == sha(prior/'validated.json') and
            inputs['receipts'] == [sha(p) for p in second], 'append inputs changed')
    published = {p['repo_id']:p['revision'] for p in read(RELEASE/'hf-publication/public-revisions.json')}
    reservoir = read(HERE/'reservoir-lineage.json')
    require(reservoir['validated_sha256']==sha(BACK/'validated.json'),'reservoir backing receipt mismatch')
    count = 0
    for stage, sources, totals in [('dfm16', first, old), ('release', [read(p) for p in second], ready)]:
        for i, (src, addition) in enumerate(zip(sources, totals['additions'], strict=True)):
            name = src['repo_id']
            require(name == addition['repo_id'] and src['template_sha256'] == evidence[template] and
                    src['tokenizer_sha256'] == evidence[tokenizer], 'source identity mismatch')
            if stage == 'dfm16':
                conv = conversions[i]
                require(conv['repo_id'] == name, 'conversion order')
                path = Path(conv['preparation_receipt'])
                ref = pin(path)
                require(evidence[ref] == conv['preparation_sha256'], 'conversion digest')
                rev = conv.get('upstream_revision')
                if name=='local/executable-curriculum':
                    rev = 'sha256:'+load(path)['source_sha256']
            else:
                ref = pin(second[i])
                rev = src.get('revision')
            origins = pkg_inputs.get(name, [])
            package = ROOT/'exports_dfm16'/name
            source_file = package/'metadata/sources.json'
            card = None
            if source_file.is_file():
                origins = read(source_file)
                card = pin(package/'README.md')
            repos = [name] if '/' in name and not name.startswith('local/') else []
            if stage=='release' and name in reservoir['sources']:
                observed = reservoir['sources'][name]
                p = Path(src['tokenized_path']).parent/'prepared.json'
                require(sha(p)==observed['sha256'] and label(p)==observed['prepared'], 'reservoir receipt mismatch')
                versions = {(r['repo'],r['revision']) for shard in observed['shards'] for r in shard['identities']}
                require(len(versions)==1 and next(iter(versions))[0]==name, 'mixed reservoir acquisition')
                _,version = versions.pop()
                origins = dict(reservoir_evidence=label(HERE/'reservoir-lineage.json'))
                if name=='openbmb/UltraData-SFT-2605':
                    summary_file = HERE/'ultradata-source-summary.json'
                    summary = read(summary_file)
                    for field,filename in [('range_sha256','ultradata-source-ranges.json.gz'),
                                           ('target_counts_sha256','ultradata-target-counts.json.gz'),
                                           ('query_sources_sha256','ultradata-query-sources.json.gz')]:
                        require(summary[field]==evidence[pin(HERE/filename)],'UltraData lineage evidence mismatch')
                    require(summary['backing']==fingerprint['digest'] and summary['first']==end
                            and summary['end']-end==8947949742,'UltraData physical interval changed')
                    coverage_file = HERE/'ultradata-publisher-coverage.json'
                    coverage = read(coverage_file)
                    require(coverage['backing']==summary['backing'] and
                            coverage['physical']['unresolved']['inputs']==0,'incomplete publisher-message coverage')
                    for filename,digest in coverage['evidence'].items():
                        require(digest==evidence[pin(HERE/filename)],'publisher comparison evidence changed')
                    require(set(coverage['labels'])==set(summary['summary']),'publisher source labels changed')
                    for source_label,methods in coverage['labels'].items():
                        for field,total in summary['summary'][source_label].items():
                            require(sum(m[field] for m in methods.values())==total,'publisher target coverage changed')
                    origins['publisher_message_coverage'] = label(coverage_file)
                    origins['query_source_summary'] = label(summary_file)
                    origins['query_source_ranges'] = label(HERE/'ultradata-source-ranges.json.gz')
                if len(version)==40:
                    rev = version
                    folder = DATA/'dfm16/expansion-v1/downloads'/name.replace('/','__')
                    acquisition = read(folder/'source.json')
                    require((acquisition['repo_id'],acquisition['revision'])==(name,rev),'reservoir acquisition mismatch')
                    card = pin(folder/'snapshot/README.md')
                    origins['terms'] = acquisition.get('license_reported')
                else:
                    origins['archive_sha256'] = version
                    rev = 'sha256:'+version
                    repos = []
            published_id = 'schneiderkamplab/'+name
            if name in pending:
                local_manifest = package/'metadata/manifest.json'
                receipt_entry = next(item for item in pkg_receipt['pending_terms'] if item['repo_id']==published_id)
                require(sha(local_manifest)==receipt_entry['metadata_sha256']['manifest.json'],'staged package digest mismatch')
                rev = 'sha256:'+sha(local_manifest)
            if published_id in published:
                repos, rev = [published_id], published[published_id]
            key = component(name, rev, repos, origins, 'pending redistribution terms' if name in pending
                            else 'component and use review', ref, card)
            before = end
            for index in sorted(Path(src['tokenized_path']).rglob('inst_len.npy')):
                payload = np.load(index.parent/'tokens.npy', mmap_mode='r')
                n = len(payload)
                if n:
                    for offset in {0, n//2, max(0,n-16)}:
                        k = min(16, n-offset)
                        require(np.array_equal(payload[offset:offset+k], backing[end+offset:end+offset+k]),
                                f'payload differs at {end+offset}')
                    base_offset = end
                    boundaries = [(0,n,True)]
                    if stage == 'release' and (index.parent/'tokens.npy').is_symlink():
                        indices = [np.load(index.parent/(k+'.npy'), mmap_mode='r')
                                   for k in ('inst_start','inst_len','resp_start','resp_len')]
                        a,b,c,d = indices
                        require(np.all(a+b == c) and np.all(c+d <= n) and
                                np.all(a[1:] >= (c+d)[:-1]), 'unexpected reservoir layout')
                        cut = np.flatnonzero(a[1:] != (c+d)[:-1]) + 1
                        starts = a[np.r_[0,cut]] if len(a) else []
                        stops = (c+d)[np.r_[cut-1,len(a)-1]] if len(a) else []
                        boundaries = []
                        cursor = 0
                        for lo,hi in zip(starts,stops):
                            boundaries.extend([(cursor,int(lo),False),(int(lo),int(hi),True)])
                            cursor = int(hi)
                        boundaries.append((cursor,n,False))
                    for lo,hi,selected in boundaries:
                        if lo == hi:
                            continue
                        omitted_review = ('outside retained row index; publisher messages verified; review overlap and upstream terms'
                                          if 'query_source_ranges' in origins else
                                          'outside retained row index; recover omitted row and review overlap')
                        owner = key if selected else component(name, rev, repos, origins,omitted_review,ref,card)
                        span(base_offset+lo,base_offset+hi,owner,label(index.parent),stage)
                        spans[-1]['shard_start'] = base_offset
                if stage == 'release':
                    count += 1
            require(end > before or not src['rows'], f'{name} missing payload')
        require(end == totals['stored_tokens'], 'append extent mismatch')
    require(end == TOTAL and count == verification['source_shards'], 'final coverage')
    # A single documented origin applies throughout these packages. Multiple
    # candidates stay in the provenance record until a row-level join resolves them.
    dependencies = {}
    for key,c in list(components.items()):
        origins = c['origins']
        if isinstance(origins,dict) and 'swe_subset' in origins:
            agentic = origins['swe_subset']=='agentic'
            teacher = 'Qwen3-Coder-480B-A35B-Instruct' if agentic else 'DeepSeek-R1-0528'
            key_teacher = component(teacher,None,[],[], 'verify deployed teacher terms',
                                    c['local_card'],None)
            dependencies[key] = [dict(role='teacher output',component=key_teacher)]
        if isinstance(origins,dict) and 'trajectory_provenance' in origins:
            models = {r['model'] for r in origins['trajectory_provenance']}
            if len(models)==1 and '' not in models:
                teacher = component(next(iter(models)),None,[],[],
                    'recover served model revision and applicable deployment terms',
                    label(HERE/'terminal-lineage.json'),None)
                dependencies[key] = [dict(role='teacher output',component=teacher)]
        candidates = origins.get('origins') if isinstance(origins,dict) else origins
        if not candidates or len(candidates) != 1 or not isinstance(candidates[0],str):
            continue
        repo = candidates[0]
        upstream = origins.get('upstream') if isinstance(origins,dict) else None
        revisions = {u.get('revision') for u in upstream if u.get('repo_id') == repo} if isinstance(upstream,list) else set()
        rev = next(iter(revisions)) if len(revisions)==1 else None
        child = component(repo,rev,[repo],[], 'upstream expression and grant scope',c['provenance'],None)
        dependencies[key] = [dict(role='source material',component=child)]
        if c['name'] == 'dfm16-fo-en-synthetic-r1':
            teacher = component('GPT-SW3',None,[],[], 'teacher research-use terms require review',c['local_card'],None)
            dependencies[key].append(dict(role='teacher output',component=teacher))
    for span_row in spans:
        if span_row['component'] in dependencies:
            span_row['parts'] = dependencies[span_row['component']]
    examples = read(HERE/'example-receipt.json')
    require(examples['backing'] == fingerprint['digest'], 'example receipt backing mismatch')
    shard_examples = {r['directory']:r for r in examples['shards']}
    for row in spans:
        observed = shard_examples.get(row['locator'])
        if not observed:
            continue
        row['example_file'] = observed['source']
        parts = list(row.get('parts',[]))
        ref = label(HERE/'example-receipt.json')
        if len(observed['origins']) == 1:
            repo, rev = observed['origins'][0]
            key = component(repo,rev or None,[repo],[], 'row provenance; verify retained expression',ref,None)
            parts.append(dict(component=key,role='document identified by row provenance'))
        for teacher in observed['teachers']:
            key = component(teacher,None,[],[], 'verify generation and downstream terms',ref,None)
            parts.append(dict(component=key,role='generator identified in shard provenance'))
        row['parts'] = parts
    dolci_receipt = HERE/'dolci-repair-lineage.json'
    dolci_staging = DATA/'dfm10_dolci_tool_use_repaired_sources'
    staging = read(dolci_staging/'staging_manifest.json')
    dolci_parts = {}
    for entry in read(dolci_receipt):
        relative = Path(entry['output']).relative_to(staging['input_root'])
        acquisition = relative.parts[0]
        record = snapshots[acquisition]
        repo = record['repository_id']
        card = label(DATA/'downloads/datasets'/acquisition/'README.md')
        upstream = component(acquisition, record['repository_revision'], [repo], [],
                             'Dolci tool-use acquisition', label(dolci_receipt), card)
        digest = hashlib.sha256()
        for filename in staging['files'][str(relative)]['outputs']:
            with (dolci_staging/filename).open('rb') as handle:
                while chunk := handle.read(4 << 20):
                    digest.update(chunk)
            locator = filename.replace('/', '__')
            require(locator not in dolci_parts, 'duplicate Dolci staged input')
            dolci_parts[locator] = upstream
        require(digest.hexdigest()==entry['output_sha256'], 'Dolci staging content mismatch')
    found = set()
    for row in spans:
        if components[row['component']]['name'] == 'dolci_tool_use_repaired':
            locator = row['locator']
            row.setdefault('parts', []).append(dict(component=dolci_parts[locator],
                                                     role='source conversation and tool responses'))
            found.add(locator)
    require({dolci_parts[name] for name in found} == set(dolci_parts.values()),
            'unmapped Dolci acquisition')
    tulu = read(HERE/'tulu-lineage.json')
    require(tulu['backing']==fingerprint['digest'],'Tulu backing mismatch')
    pin(HERE/'tulu_lineage.py')
    component_register = history_path.parent/'dfm9-tulu-v2-sciriff-if-sft-component-audit.csv'
    pin(component_register)
    with component_register.open() as f:
        labels = {(r['effective_source'],r['local_source_label']):r for r in csv.DictReader(f)}
    split = []
    matched = set()
    for s in spans:
        shard = tulu['shards'].get(s['locator'])
        if not shard:
            split.append(s)
            continue
        owner = components[s['component']]
        repo, = owner['repositories']
        matched.add(s['locator'])
        end = 0
        for tag,lo,hi,a,b in shard['runs']:
            require(a==end and b>a,'noncontiguous Tulu component range')
            record = labels[repo,tag]
            upstream = component(record['canonical_component'],None,[],
                dict(tulu_label=tag,basis=record['working_basis'],parent=repo),
                'retained Tulu component',label(component_register),None)
            split.append(dict(s,start=s['start']+a,end=s['start']+b,shard_start=s['start'],
                              parts=[*s.get('parts',[]),dict(role='source conversation',component=upstream)],
                              target_rows=[lo,hi]))
            end = b
        require(end==s['end']-s['start'],'Tulu source extent mismatch')
    require(matched==set(tulu['shards']),'unmapped Tulu shards')
    spans = split
    curriculum_quality = HERE/'curriculum-quality.json'
    quality_runs = read(curriculum_quality)
    require(quality_runs['backing']==fingerprint['digest'] and
            quality_runs['manifest_sha256']==evidence[pin(RELEASE/'prior-prepared.json')],
            'curriculum quality binding mismatch')
    length_file = HERE/'addition-lengths.json'
    lengths = read(length_file)
    range_file = HERE/'addition-length-ranges.npy'
    require(lengths['backing']==fingerprint['digest'] and
            lengths['additions_sha256']==evidence[pin(DATA/'sampled_dfm16/additions.json')] and
            lengths['ranges_sha256']==evidence[pin(range_file)], 'first-wave length receipt mismatch')
    excluded = np.load(range_file,mmap_mode='r')
    marker = component('DFM16 first-wave sampler length exclusion',fingerprint['digest'],[],[],
                       'sampler length exclusion',label(length_file))
    selected = []
    pos = 0
    matched = set()
    for row in spans:
        if row['stage']!='dfm16':
            selected.append(row)
            continue
        base = cursor = row['start']
        prior_pos = pos
        while pos<len(excluded) and excluded[pos,0]<row['end']:
            lo,hi = map(int,excluded[pos])
            require(cursor<=lo<hi<=row['end'],'invalid first-wave length exclusion')
            if cursor<lo:
                selected.append(dict(row,start=cursor,end=lo))
            selected.append(dict(row,start=lo,end=hi,parts=[
                *row.get('parts',[]),dict(component=marker,role='native length exclusion')]))
            cursor = hi
            pos += 1
        if components[row['component']]['name']=='local/executable-curriculum':
            name = Path(row['locator']).name
            require((excluded[prior_pos:pos]-base).tolist()==quality_runs['shards'][name],
                    'first-wave and curriculum length decisions differ')
            matched.add(name)
        if cursor<row['end']:
            selected.append(dict(row,start=cursor))
    require(pos==len(excluded) and matched==set(quality_runs['shards']), 'unmapped sampler length exclusions')
    spans = selected
    hetionet_file = HERE/'hetionet-lineage.json'
    pin(HERE/'hetionet-source-terms.json')
    graph = read(hetionet_file)
    graph_ranges = HERE/'hetionet-ranges.npy'
    require(graph['backing']==fingerprint['digest'] and graph['ranges_sha256']==evidence[pin(graph_ranges)],
            'Hetionet receipt mismatch')
    labels = [component('Hetionet graph sources '+str(i),graph['revision'],[],group,
                        'retained graph sources',label(hetionet_file))
              for i,group in enumerate(graph['groups'])]
    runs = np.load(graph_ranges,mmap_mode='r')
    pos = 0
    selected = []
    for row in spans:
        if components[row['component']]['name']!='schneiderkamplab/synth-kg-text-hetionet':
            selected.append(row)
            continue
        cursor = row['start']
        while cursor<row['end']:
            start,end,group = map(int,runs[pos])
            require(cursor==start<end<=row['end'],'invalid graph provenance extent')
            selected.append(dict(row,start=start,end=end,parts=[*row.get('parts',[]),
                                 dict(component=labels[group],role='underlying graph sources')]))
            pos += 1
            cursor=end
    require(pos==len(runs),'unmapped graph ranges')
    spans = selected
    commit_file = HERE/'commitpack-lineage.json'
    commit = read(commit_file)
    commit_ranges = HERE/'commitpack-ranges.npy'
    require(commit['backing']==fingerprint['digest'] and commit['ranges_sha256']==evidence[pin(commit_ranges)],
            'CommitPack receipt mismatch')
    labels = [component('CommitPack original code under '+terms,commit['revision'],[],
                        dict(repository_license=terms),'CommitPack original code',label(commit_file))
              for terms in commit['licenses']]
    runs = np.load(commit_ranges,mmap_mode='r')
    pos = 0
    selected = []
    for row in spans:
        if components[row['component']]['name']!='bigcode/commitpackft':
            selected.append(row)
            continue
        cursor = row['start']
        while cursor<row['end']:
            start,stop,group = map(int,runs[pos])
            require(start<=cursor<stop,'invalid code provenance extent')
            end = min(stop,row['end'])
            selected.append(dict(row,start=cursor,end=end,parts=[*row.get('parts',[]),
                                 dict(component=labels[group],role='original and updated file content')]))
            pos += int(end==stop)
            cursor = end
    require(pos==len(runs),'unmapped CommitPack ranges')
    spans = selected
    article_file = HERE/'quality-articles.json'
    quality_articles = read(article_file)
    pin(HERE/'quality-slate-terms.json')
    article_keys = {identifier:component(doc['title'],quality_articles['archive_sha256'],[],
                    dict(article_id=identifier,source=doc['source'],terms=doc['license'],
                         author=doc['author'],url=doc['url']),'retained QuALITY article',label(article_file))
                    for identifier,doc in quality_articles['articles'].items() if doc.get('retained_rows')}
    selected = []
    article_positions = Counter()
    for row in spans:
        if components[row['component']]['name']!='emozilla/quality':
            selected.append(row)
            continue
        name = Path(row['locator']).name
        runs = quality_articles['shards'][name]
        base = row['shard_start']
        cursor = row['start']
        while cursor<row['end']:
            start,stop,article = runs[article_positions[name]]
            require(base+start<=cursor<base+stop,'invalid article provenance extent')
            end = min(base+stop,row['end'])
            selected.append(dict(row,start=cursor,end=end,parts=[*row.get('parts',[]),
                                 dict(component=article_keys[str(article)],role='full source article')]))
            article_positions[name] += int(end==base+stop)
            cursor = end
    require(all(article_positions[name]==len(runs) for name,runs in quality_articles['shards'].items()),
            'unmapped QuALITY examples')
    spans = selected
    pubmed_lineage = read(HERE/'pubmedqa-lineage.json')
    require(pubmed_lineage['backing']==fingerprint['digest'] and
            pubmed_lineage['ranges_sha256']==evidence[pin(HERE/'pubmedqa-article-ranges.npy')],
            'PubMedQA native article index mismatch')
    pubmed_file = HERE/'pubmedqa-benchmark.json'
    pubmed = read(pubmed_file)
    test_key = component('PubMedQA author test set',pubmed['sha256'],[],[],
                         'author-designated PubMedQA test example',label(pubmed_file))
    pubmed_shards = {Path(row['locator']).name:(row['shard_start'],row['component'])
                     for row in spans if components[row['component']]['name']=='qiaojin/PubMedQA'}
    test_dependencies = []
    for match in pubmed['ranges']:
        base,owner = pubmed_shards[match['shard']]
        test_dependencies.append(dict(start=base+match['start'],end=base+match['end'],owner=owner,
                                      example='PMID '+match['pmid'],evidence=label(pubmed_file),
                                      parts=[dict(component=test_key,role='official benchmark example')]))
    spans = apply_lineage(spans,test_dependencies,components)
    terms_files = [HERE/'pubmedqa-article-terms.json', HERE/'pubmedqa-missing-terms.json']
    article_terms = [(path,article) for path in terms_files for article in read(path)]
    passage_file = HERE/'pubmedqa-passage-matches.json'
    passages = {r['pmid']:r for r in read(passage_file)}
    owner, = {owner for _,owner in pubmed_shards.values()}
    dependencies = []
    for terms_file,article in article_terms:
        links = sorted({url for license in article['article_licenses'] for url in license['links']
                        if '/licenses/by-nc' in url})
        if not links:
            continue
        if not article['matched_sections']:
            match = passages.get(article['pmid'])
            if not match:
                continue
            require(match['xml_sha256']==article['xml_sha256'] and
                    len({m['section'] for m in match['matches'] if m['words']>=15})>=2,
                    'unverified abstract passage match')
        identifier = 'PMID '+str(article['pmid'])
        key = component(identifier,article['xml_sha256'],[],dict(license_url=links[0],article=article['url']),
                        'verified PubMedQA noncommercial terms',label(terms_file))
        dependencies.append(dict(start=article['start'],end=article['end'],owner=owner,example=identifier,
                                 evidence=label(terms_file),parts=[dict(component=key,role='abstract license restriction')]))
    spans = apply_lineage(spans,dependencies,components)
    prior_article_starts = {d['start'] for d in dependencies}
    cloud_file = HERE/'pubmedqa-nc-grants.jsonl.gz'
    cloud = read(HERE/'pubmedqa-nc-grants.json')
    cloud_survey = read(HERE/'pubmedqa-cloud-terms.json')
    require(cloud['records_sha256']==evidence[pin(cloud_file)] and
            cloud['source_sha256']==cloud_survey['records_sha256']==evidence[pin(HERE/'pubmedqa-cloud-terms.jsonl.gz')],
            'PMC article grant digest mismatch')
    pmid_extents = {int(pmid):(int(lo),int(hi)) for lo,hi,pmid in np.load(HERE/'pubmedqa-article-ranges.npy',mmap_mode='r')}
    grant_keys = {}
    dependencies = []
    with gzip.open(cloud_file) as stream:
        for record in map(json.loads,stream):
            if not record['verified']:
                continue
            start,end = pmid_extents[record['pmid']]
            if start in prior_article_starts:
                continue
            grant = record['grant']
            if grant not in grant_keys:
                grant_keys[grant] = component('PubMedQA article license '+grant,cloud['records_sha256'],[],
                                    dict(license_url=grant,article=label(cloud_file)),'verified PubMedQA noncommercial terms',label(cloud_file))
            dependencies.append(dict(start=start,end=end,owner=owner,example='PMID '+str(record['pmid']),
                                     evidence=label(cloud_file)+'#'+str(record['pmid']),
                                     parts=[dict(component=grant_keys[grant],role='abstract license restriction')]))
    spans = apply_lineage(spans,dependencies,components)
    ni_owner = {}
    for row in spans:
        if row['locator'].startswith('flan__niv2'):
            ni_owner[row['locator']] = row['component']
            row.setdefault('shard_start',row['start'])
    ni_tasks_file = HERE/'flan-ni-tasks.json'
    ni_tasks = read(ni_tasks_file)
    ni_sources = read(HERE/'flan-ni-sources.json')
    ni_records = HERE/'flan-ni-sources.jsonl.gz'
    require(ni_sources['records_sha256']==evidence[pin(ni_records)],'NIv2 source register mismatch')
    with gzip.open(ni_records) as stream:
        task_sources = {r['task']:r for r in map(json.loads,stream)}
    for mode in ('benchmark','noncommercial'):
        ni_file = HERE/f'flan-ni-{mode}.json'
        ni = read(ni_file)
        matches_file = HERE/f'flan-ni-{mode}.jsonl.gz'
        require(ni['backing']==fingerprint['digest'] and ni['task_receipt_sha256']==evidence[label(ni_tasks_file)] and
                ni['records_sha256']==evidence[pin(matches_file)],'NIv2 example receipt mismatch')
        keys = {}
        dependencies = []
        with gzip.open(matches_file) as stream:
            for match in map(json.loads,stream):
                task = match['task']
                if task not in keys:
                    source = task_sources[task]
                    origin = dict(task=task,source_url=source['url'],instance_license=source['instance_license'])
                    keys[task] = component(task+' '+mode,ni_tasks['revision'],[],origin,
                                           'NIv2 matched '+mode,label(ni_file))
                dependencies.append(dict(start=match['start'],end=match['end'],owner=ni_owner[match['locator']],
                                         example=match['example'],evidence=label(matches_file),
                                         parts=[dict(component=keys[task],role='matched NIv2 '+mode+' instance')]))
        spans = apply_lineage(spans,dependencies,components)
    terms = read(HERE/'multirc-terms.json')
    multirc_key = component('MultiRC academic and research license',terms['license_sha256'],[],terms,
                            'verified MultiRC source',label(HERE/'multirc-terms.json'))
    multirc_rows = {}
    for summary_name, index_name in [('flan-ni-multirc.json','flan-ni-multirc.jsonl.gz'),
                                     ('flan-multirc.json','flan-multirc-ranges.jsonl.gz')]:
        summary = read(HERE/summary_name)
        path = HERE/index_name
        require(summary['backing']==fingerprint['digest'] and summary['records_sha256']==evidence[pin(path)],
                'MultiRC receipt mismatch')
        with gzip.open(path) as stream:
            for match in map(json.loads,stream):
                start, end = match['start'],match['end']
                if start in multirc_rows:
                    require(multirc_rows[start]['end']==end,'inconsistent MultiRC boundary')
                    continue
                example = match.get('example') or ' | '.join(match['passages'])
                multirc_rows[start] = dict(start=start,end=end,owner=ni_owner[match['locator']],example=example,
                                           evidence=label(path),parts=[dict(component=multirc_key,role='MultiRC material')])
    spans = apply_lineage(spans,multirc_rows.values(),components)
    sg_file = HERE/'multirc-superglue.json'
    sg = read(sg_file)
    sg_rows = HERE/'multirc-superglue.jsonl.gz'
    require(sg['backing']==fingerprint['digest'] and sg['records_sha256']==evidence[pin(sg_rows)],
            'SuperGLUE match receipt mismatch')
    sg_key = component('SuperGLUE MultiRC validation',sg['archive_sha256'],[],[],'matched SuperGLUE validation',label(sg_file))
    dependencies = []
    with gzip.open(sg_rows) as stream:
        for match in map(json.loads,stream):
            index = '/'.join(map(str,match['superglue_index']))
            dependencies.append(dict(start=match['start'],end=match['end'],owner=ni_owner[match['locator']],
                                     example='MultiRC/val/'+index,evidence=label(sg_rows),
                                     parts=[dict(component=sg_key,role='validation question and gold answer')]))
    spans = apply_lineage(spans,dependencies,components)
    cmu_path = HERE/'multirc-cmu.json'
    cmu = read(cmu_path)
    require(cmu['backing']==fingerprint['digest'],'CMU passage backing mismatch')
    cmu_keys = {}
    for pid, movie in cmu['passages'].items():
        if movie['matched_words']>=25:
            origin = dict(page_id=movie['wikipedia_id'],title=movie['title'],grant=cmu['grant'],source=cmu['cmu_url'])
            cmu_keys[pid] = component('CMU movie summary '+movie['wikipedia_id'],cmu['archive_sha256'],[],origin,
                                      'verified CMU movie summary',label(cmu_path))
    dependencies = []
    with gzip.open(HERE/'flan-multirc-ranges.jsonl.gz') as stream:
        for match in map(json.loads,stream):
            movies = sorted(set(match['passages']) & cmu_keys.keys())
            if movies:
                dependencies.append(dict(start=match['start'],end=match['end'],owner=ni_owner[match['locator']],
                                         example=' | '.join(movies),evidence=label(cmu_path),
                                         parts=[dict(component=cmu_keys[m],role='Wikipedia plot summary') for m in movies]))
    require(sum(d['end']-d['start'] for d in dependencies)==cmu['tokens'],'CMU physical extent mismatch')
    spans = apply_lineage(spans,dependencies,components)
    news_file = HERE/'flan-multinews.json'
    news = read(news_file)
    news_terms = read(HERE/'multinews-terms.json')
    news_rows = HERE/'flan-multinews-ranges.jsonl.gz'
    require(news['backing']==fingerprint['digest'] and news['records_sha256']==evidence[pin(news_rows)],
            'Multi-News receipt mismatch')
    news_key = component('Multi-News dataset agreement',news_terms['terms_sha256'],[],news_terms,
                         'matched Multi-News agreement',label(news_file))
    news_eval_key = component('Multi-News publisher validation/test',news['revision'],[],[],
                              'Multi-News held-out summary',label(news_file))
    dependencies = []
    remaining = read(HERE/'multinews-remaining.json')
    remaining_rows = HERE/'multinews-remaining-ranges.jsonl.gz'
    require(remaining['prior_sha256']==news['records_sha256'] and remaining['backing']==fingerprint['digest'] and
            remaining['records_sha256']==evidence[pin(remaining_rows)],'Multi-News passage receipt mismatch')
    for index_path in (news_rows,remaining_rows):
        with gzip.open(index_path) as stream:
            for record in map(json.loads,stream):
                parts = [dict(component=news_key,role='Multi-News summary and article text')]
                if record['split'] in ('validation','test'):
                    parts.append(dict(component=news_eval_key,role='held-out Multi-News example'))
                dependencies.append(dict(start=record['start'],end=record['end'],owner=ni_owner[record['locator']],
                                         example=record['file']+'#'+str(record['source_row']),
                                         evidence=label(index_path),parts=parts))
    spans = apply_lineage(spans,dependencies,components)
    quail_file = HERE/'quail-source.json'
    quail = read(quail_file)
    templates = read(HERE/'flan-t0-templates.json')
    expected_quail = {}
    for config in templates['rows']:
        if not config['config'].startswith('quail_'):
            continue
        require([t['dataset'] for t in config['template_candidates']]==['quail'], 'ambiguous QuAIL template')
        for variant, tokens in config['tokens_by_variant'].items():
            expected_quail[f"flan__{variant}__{config['config']}.parquet"] = tokens
    require(templates['backing']==fingerprint['digest'] and sum(expected_quail.values())==559765017,
            'QuAIL source inventory changed')
    quail_key = component('QuAIL publisher dataset contributions',quail['commit'],[],quail,
                          'QuAIL publisher noncommercial license',label(quail_file))
    quail_ni_file = HERE/'quail-ni-physical.json'
    quail_ni = read(quail_ni_file)
    require(quail_ni['backing']==fingerprint['digest'] and
            quail_ni['origins_sha256']==evidence[pin(HERE/'quail-ni-origins.json')],
            'NI QuAIL source evidence mismatch')
    for locator, counts in quail_ni['locators'].items():
        require(counts['rows']==counts['matched'] and counts['tokens']==counts['matched_tokens'],
                'incomplete NI QuAIL physical coverage')
        expected_quail[locator] = counts['tokens']
    covered_quail = Counter()
    for row in spans:
        if row['locator'] in expected_quail:
            covered_quail[row['locator']] += row['end']-row['start']
            row['parts'] = [*row.get('parts',[]),dict(component=quail_key,role='QuAIL source task')]
    require(covered_quail==expected_quail,'QuAIL native range coverage mismatch')
    sciq_file = HERE/'sciq-source.json'
    sciq = read(sciq_file)
    sciq_key = component('SciQ publisher dataset contributions',sciq['archive_sha256'],[],sciq,
                         'SciQ publisher noncommercial license',label(sciq_file))
    covered_sciq = Counter()
    for row in spans:
        if row['locator'] in sciq['locators']:
            covered_sciq[row['locator']] += row['end']-row['start']
            row['parts'] = [*row.get('parts',[]),dict(component=sciq_key,role='SciQ source task')]
    require(covered_sciq==sciq['locators'] and sum(covered_sciq.values())==73143910,
            'SciQ native range coverage mismatch')
    wiki_bio_file = HERE/'wikibio-targets.json'
    wiki_bio = read(wiki_bio_file)
    wiki_bio_terms = read(HERE/'wikibio-terms.json')
    code = read(HERE/'wikibio-legalcode.json')
    wiki_bio_ranges = HERE/'wikibio-targets.npy'
    require(wiki_bio['backing']==fingerprint['digest'] and
            wiki_bio['license_sha256']==wiki_bio_terms['terms_sha256']==code['archive_notice_sha256'] and
            wiki_bio['ranges_sha256']==evidence[pin(wiki_bio_ranges)],'WikiBio evidence mismatch')
    key = component('WikiBio matched Wikipedia biography',wiki_bio['archive_sha256'],[],wiki_bio_terms,
                    'verified WikiBio article terms',label(wiki_bio_file))
    ranges = np.load(wiki_bio_ranges,mmap_mode='r')
    spans = add_response_ranges(spans, ranges, wiki_bio_ranges, key, 'Wikipedia biography target',
                                lambda name: name.startswith('flan__t0_') and name.endswith('__wiki_bio_who.parquet'))
    duorc_file = HERE/'duorc-response-rights.json'
    assessment = read(duorc_file)
    index_file = HERE/'duorc-targets.json'
    index = read(index_file)
    offset_file = HERE/'duorc-targets.npy'
    require(assessment['backing']==index['backing']==fingerprint['digest'] and
            assessment['source_index_sha256']==evidence[pin(index_file)] and
            assessment['ranges_sha256']==index['ranges_sha256']==evidence[pin(offset_file)],'DuoRC evidence mismatch')
    offsets = np.load(offset_file,mmap_mode='r')
    imdb_rows = np.array([record[3]==['imdb_plot'] for record in index['publisher_rows']])
    imdb = offsets[imdb_rows[offsets[:,2]]]
    expected = assessment['groups']['imdb_plot']
    require(len(imdb)==expected['responses'] and int((imdb[:,1]-imdb[:,0]).sum())==expected['tokens'],
            'DuoRC IMDb response totals changed')
    key = component('DuoRC verified IMDb plot response',index['registry_sha256'],[],assessment,
                    'verified DuoRC IMDb redistribution terms',label(duorc_file))
    def story_variant(name):
        return (name.startswith('flan__t0_') and '__duorc_' in name and
                name.endswith('_build_story_around_qa.parquet'))

    spans = add_response_ranges(spans, imdb, offset_file, key, 'IMDb plot response', story_variant)
    extra_file = HERE/'duorc-extra-imdb.npy'
    extra_meta = read(HERE/'duorc-extra-origins.json')
    extra = np.load(extra_file,mmap_mode='r')
    require(extra_meta['backing']==index['backing'] and extra_meta['index_sha256']==evidence[pin(index_file)]
            and extra_meta['ranges_sha256']==evidence[pin(extra_file)] and np.all(imdb_rows[extra[:,2]])
            and len(extra)==extra_meta['responses']['imdb_plot']
            and int((extra[:,1]-extra[:,0]).sum())==extra_meta['tokens']['imdb_plot'],'additional IMDb evidence mismatch')
    for filename,digest in extra_meta['source_receipts'].items():
        require(evidence[pin(HERE/filename)]==digest,'additional DuoRC source changed')
    spans = add_response_ranges(spans, extra, extra_file, key, 'IMDb plot response', story_variant)
    qa_file = HERE/'duorc-heldout-qa.json'
    qa = read(qa_file)
    require(qa['backing']==index['backing'] and qa['ranges_sha256']==index['ranges_sha256'] and
            qa['source_index_sha256']==assessment['source_index_sha256'],'DuoRC held-out evidence mismatch')
    key = component('DuoRC held-out QA prompt',index['registry_sha256'],[],{'files':index['files']},
                    'verified DuoRC held-out QA',label(qa_file))
    prompts = np.asarray(sorted((start,end) for start,end,*_ in qa['matches']),dtype=np.int64)
    spans = add_response_ranges(spans, prompts, qa_file, key, 'DuoRC held-out QA prompt', story_variant)
    recovered_file = HERE/'duorc-recovered-cross-variant-heldout.json'
    recovered = read(recovered_file)
    require(recovered['backing']==index['backing'] and recovered['prompt_index_sha256']==
            evidence[pin(HERE/'duorc-residual-prompt-sources.jsonl.gz')], 'recovered QA evidence mismatch')
    recovered_prompts = np.asarray(sorted((r['prompt_start'],r['response_start']) for r in recovered['matches']),dtype=np.int64)
    all_prompts = np.concatenate((prompts,recovered_prompts))
    all_prompts = all_prompts[np.argsort(all_prompts[:,0])]
    require(np.all(all_prompts[:,0]<all_prompts[:,1]) and np.all(all_prompts[1:,0]>=all_prompts[:-1,1]),
            'overlapping DuoRC QA intervals')
    spans = add_response_ranges(spans, recovered_prompts, recovered_file, key, 'DuoRC held-out QA prompt', story_variant)
    cmu_file = HERE/'duorc-cmu-complete/duorc-cmu.json'
    cmu_match = read(cmu_file)
    cmu_offsets = HERE/'duorc-cmu-complete/duorc-cmu.npy'
    all_targets = read(HERE/'duorc-all-story-targets.json')
    require(cmu_match['backing']==index['backing'] and cmu_match['duorc_index_sha256']==qa['source_index_sha256'] and
            all_targets['registry_index_sha256']==qa['source_index_sha256'] and
            cmu_match['duorc_ranges_sha256']==all_targets['ranges_sha256']==evidence[pin(HERE/'duorc-all-story-targets.npy')] and
            cmu_match['ranges_sha256']==evidence[pin(cmu_offsets)] and
            cmu_match['archive_sha256']==cmu['archive_sha256'] and cmu_match['grant']==cmu['grant'],
            'DuoRC CMU attribution evidence mismatch')
    key = component('DuoRC verified CMU plot passage',cmu_match['archive_sha256'],[],cmu_match,
                    'verified DuoRC CMU passage',label(cmu_file))
    spans = add_response_ranges(spans, np.load(cmu_offsets), cmu_offsets, key, 'DuoRC CMU plot passage', story_variant)
    dbpedia_file = HERE/'dbpedia14-cross-split-replay.json'
    dbpedia = read(dbpedia_file)
    dbpedia_source = read(HERE/'dbpedia14-source.json')
    dbpedia_scan = read(HERE/'dbpedia14-zero-shot-abstracts.json')
    dbpedia_coverage = read(HERE/'dbpedia14-zero-shot-abstract-coverage.json')
    require(dbpedia_scan['backing']==fingerprint['digest'] and
            dbpedia_scan['source_sha256']==evidence[pin(HERE/'dbpedia14-source.json')] and
            dbpedia_coverage['records_sha256']==dbpedia_scan['records_sha256']==evidence[pin(HERE/'dbpedia14-zero-shot-abstracts.jsonl.gz')] and
            dbpedia['coverage_sha256']==evidence[pin(HERE/'dbpedia14-zero-shot-abstract-coverage.json')],
            'DBpedia benchmark evidence mismatch')
    shared = np.asarray(sorted((a,c) for a,b,c,hits in dbpedia['rows']
                               if {split for split,idx in hits}=={'train','test'}),dtype=np.int64)
    require(len(shared)==dbpedia['counts']['test+train_rows'] and
            int((shared[:,1]-shared[:,0]).sum())==dbpedia['counts']['test+train_tokens'],
            'DBpedia shared-example coverage mismatch')
    key = component('DBpedia 14 test abstract and class label',dbpedia_source['revision'],[],dbpedia_source,
                    'verified DBpedia benchmark overlap',label(dbpedia_file))
    spans = add_response_ranges(spans,shared,dbpedia_file,key,'DBpedia test abstract and class label',
        lambda name:name.startswith('flan__t0_zs') and name.endswith('__dbpedia_14_given_list_what_category_does_the_paragraph_belong_to.parquet'))
    few_file = HERE/'dbpedia14-few-shot-cross-split.json'
    few = read(few_file)
    replay = read(HERE/'dbpedia14-few-shot-residual-abstracts.json')
    require(replay['backing']==fingerprint['digest'] and replay['source_sha256']==dbpedia_scan['source_sha256']
            and few['records_sha256']==replay['records_sha256']==evidence[pin(HERE/'dbpedia14-few-shot-residual-abstracts.jsonl.gz')],
            'DBpedia few-shot benchmark evidence mismatch')
    shared = np.asarray(sorted({(a,c) for a,b,c,j,total,hits in few['matches']
                                if {split for split,idx in hits}=={'train','test'}}),dtype=np.int64)
    require(len(shared)==few['shared_examples'] and int((shared[:,1]-shared[:,0]).sum())==few['shared_example_tokens'],
            'DBpedia few-shot benchmark coverage mismatch')
    spans = add_response_ranges(spans,shared,few_file,key,'DBpedia test abstract and class label',
        lambda name:name.startswith('flan__t0_fs') and name.endswith('__dbpedia_14_given_list_what_category_does_the_paragraph_belong_to.parquet'))
    miro_file = HERE/'miromind-math-test-ranges.json'
    miro = read(miro_file)
    require(miro['backing']==fingerprint['digest'] and
            miro['register_sha256']==evidence[pin(HERE/'miromind-query-origins.json.gz')],
            'MiroMind MATH benchmark evidence mismatch')
    key = component('MATH test problems in MiroMind-labeled UltraData inputs',
                    '21a5633873b6a120296cce3e2df9d5550074f4a3',[],
                    {'benchmark':'hendrycks_math'},'verified MATH test question',label(miro_file))
    shared = np.asarray(sorted((r['start'],r['end']) for r in miro['ranges']),dtype=np.int64)
    require(len(shared)==18 and int((shared[:,1]-shared[:,0]).sum())==miro['tokens']==39837,
            'MiroMind MATH benchmark coverage mismatch')
    locators = {r['locator'] for r in miro['ranges']}
    spans = add_response_ranges(spans,shared,miro_file,key,'MATH test question',locators.__contains__)
    wrapped_file = HERE/'miromind-wrapped-test-ranges.json'
    wrapped = read(wrapped_file)
    require(wrapped['backing']==fingerprint['digest'] and
            wrapped['register_sha256']==evidence[pin(HERE/'miromind-wrapped-benchmarks.json')],
            'MiroMind wrapped benchmark evidence mismatch')
    shared = np.asarray(sorted((r['start'],r['end']) for r in wrapped['ranges']),dtype=np.int64)
    require(len(shared)==7 and int((shared[:,1]-shared[:,0]).sum())==wrapped['tokens']==10050,
            'MiroMind wrapped benchmark coverage mismatch')
    locators = {r['locator'] for r in wrapped['ranges']}
    spans = add_response_ranges(spans,shared,wrapped_file,key,'MATH test question with answer-format instruction',
                                locators.__contains__)
    ultra_file = HERE/'ultradata-benchmark-ranges.json.gz'
    with gzip.open(ultra_file,'rb') as f:
        ultra_bench = json.load(f)
    pin(ultra_file)
    require(ultra_bench['backing']==fingerprint['digest'] and
            ultra_bench['source_sha256']==evidence[pin(HERE/'ultradata-benchmark-questions.json.gz')],
            'UltraData benchmark evidence mismatch')
    prev = {(r['start'],r['end']) for r in miro['ranges']+wrapped['ranges']}
    known = {(r['start'],r['end']) for r in ultra_bench['ranges'] if r['label']=='MiroMind-M1-SFT-719K'}
    require(prev==known,'independent MiroMind test matches disagree')
    extra = [r for r in ultra_bench['ranges'] if (r['start'],r['end']) not in prev]
    require(all(family=='hendrycks_math' for r in extra for _,_,refs in r['hits'] for family,_,_ in refs),
            'unexpected benchmark family')
    shared = np.asarray(sorted((r['start'],r['end']) for r in extra),dtype=np.int64)
    require(len(shared)==474 and int((shared[:,1]-shared[:,0]).sum())==675850,'UltraData benchmark coverage mismatch')
    key = component('MATH test problems in additional UltraData prompts',
                    '21a5633873b6a120296cce3e2df9d5550074f4a3',[],
                    {'benchmark':'hendrycks_math'},'verified MATH test question',label(ultra_file))
    locators = {r['locator'] for r in extra}
    spans = add_response_ranges(spans,shared,ultra_file,key,'MATH test question in additional UltraData prompt',
                                locators.__contains__)
    embedded_file = HERE/'ultradata-embedded-ranges.json.gz'
    with gzip.open(embedded_file,'rb') as f:
        embedded = json.load(f)
    pin(embedded_file)
    require(embedded['backing']==fingerprint['digest'] and
            embedded['source_sha256']==evidence[pin(HERE/'ultradata-embedded-questions.json.gz')],
            'embedded benchmark source mismatch')
    known = {(r['start'],r['end']) for r in ultra_bench['ranges']}
    complete = {(r['start'],r['end']) for r in embedded['ranges']}
    require(known<=complete and len(complete)==len(embedded['ranges'])==4173,'embedded benchmark coverage mismatch')
    by_family = defaultdict(list)
    for r in embedded['ranges']:
        if (r['start'],r['end']) in known:
            continue
        families = {family for _,_,refs in r['hits'] for family,_,_ in refs}
        require(len(families)==1,'mixed embedded benchmark families')
        by_family[families.pop()].append(r)
    specs = {'hendrycks_math':('MATH test','21a5633873b6a120296cce3e2df9d5550074f4a3',3672,5368801),
             'gsm8k':('GSM8K test','740312add88f781978c0658806c59bc2815b9866',1,186),
             'HuggingFaceH4/aime_2024':('2024 AIME','2fe88a2f1091d5048c0f36abc874fb997b3dd99a',1,2748)}
    require(by_family.keys()==specs.keys(),'missing embedded benchmark family')
    for family,(name,rev,n,total) in specs.items():
        rows = by_family[family]
        shared = np.asarray(sorted((r['start'],r['end']) for r in rows),dtype=np.int64)
        require(len(shared)==n and int((shared[:,1]-shared[:,0]).sum())==total,'embedded test intervals changed')
        key = component(name+' problem embedded in UltraData',rev,[],{'benchmark':name},
                        'verified embedded evaluation problem',label(embedded_file))
        locators = {r['locator'] for r in rows}
        spans = add_response_ranges(spans,shared,embedded_file,key,name+' problem embedded in UltraData',
                                    locators.__contains__)
    numina_file = HERE/'ultradata-numina-test-ranges.json.gz'
    with gzip.open(numina_file,'rb') as f:
        numina_test = json.load(f)
    pin(numina_file)
    require(numina_test['backing']==fingerprint['digest'] and
            numina_test['source_sha256']==evidence[pin(HERE/'ultradata-numina-test.json.gz')],
            'NuminaMath-CoT benchmark evidence mismatch')
    rows = numina_test['ranges']
    shared = np.asarray(sorted((r['start'],r['end']) for r in rows),dtype=np.int64)
    require(len(shared)==108 and int((shared[:,1]-shared[:,0]).sum())==129507,'NuminaMath-CoT benchmark coverage mismatch')
    key = component('NuminaMath-CoT test problem in UltraData','9d8d210c9f6a36c8f3cd84045668c9b7800ef517',[],
                    {'benchmark':'NuminaMath-CoT test'},'verified embedded evaluation problem',label(numina_file))
    locators = {r['locator'] for r in rows}
    spans = add_response_ranges(spans,shared,numina_file,key,'NuminaMath-CoT test problem in UltraData',locators.__contains__)
    logics_card = read(HERE/'logics-license-capture.json')
    logics_reference = read(HERE/'ultradata-logics-reference.json')
    require(logics_reference['card_sha256']==logics_card['card_sha256'] and
            logics_reference['revision']==logics_card['revision'],'Logics card mismatch')
    kodcode_cards = read(HERE/'kodcode-sft-editions.json')
    require(len(kodcode_cards)==2 and len({c['revision'] for c in kodcode_cards})==2,'KodCode editions missing')
    nc_sources = [
        ('Logics','ultradata-logics-reference.json',[logics_card],logics_card['revision'],255525437),
        ('KodCode','kodcode-sft-editions.json',kodcode_cards,evidence[pin(HERE/'kodcode-sft-editions.json')],118597603),
    ]
    for name,reference,cards,revision,total in nc_sources:
        prefix = name.lower()
        nc_file = HERE/(prefix+'-query-ranges.json.gz')
        with gzip.open(nc_file,'rb') as f:
            nc = json.load(f)
        pin(nc_file)
        require(nc['backing']==fingerprint['digest'] and
                nc['source_sha256']==evidence[pin(HERE/('ultradata-'+prefix+'.json.gz'))] and
                nc['parent_sha256']==evidence[pin(HERE/'ultradata-source-ranges.json.gz')] and
                nc['reference_sha256']==evidence[pin(HERE/reference)] and
                all(c['declared_license']=='cc-by-nc-4.0' for c in cards),'noncommercial query evidence mismatch')
        shared = np.asarray(nc['target_ranges'],dtype=np.int64)
        require(sum(nc['tokens'].values())==total and int((shared[:,1]-shared[:,0]).sum())==nc['tokens']['matched'],
                'noncommercial query coverage mismatch')
        origin = dict(publisher=name,cards=[c['card_url'] for c in cards])
        key = component(name+' verified UltraData source query',revision,[],origin,
                        'verified noncommercial UltraData query',label(nc_file))
        locators = set(nc['locators'])
        spans = add_response_ranges(spans,shared,nc_file,key,name+' noncommercial source query',locators.__contains__)
        if name=='KodCode':
            excerpt_file = HERE/'kodcode-excerpt-ranges.json.gz'
            with gzip.open(excerpt_file,'rb') as f:
                excerpts = json.load(f)
            pin(excerpt_file)
            require(excerpts['source_sha256']==evidence[pin(HERE/'kodcode-residual-text.json.gz')] and
                    excerpts['backing']==nc['backing'] and excerpts['reference_sha256']==nc['reference_sha256'] and
                    excerpts['parent_sha256']==nc['parent_sha256'],'KodCode source substring evidence mismatch')
            extra = np.asarray(excerpts['target_ranges'],dtype=np.int64)
            require(len(extra)==4229 and int((extra[:,1]-extra[:,0]).sum())==nc['tokens']['unmatched']==3428402,
                    'KodCode source substring coverage mismatch')
            spans = add_response_ranges(spans,extra,excerpt_file,key,'KodCode verified source substring',locators.__contains__)
    am_file = HERE/'am-query-ranges.json.gz'
    with gzip.open(am_file,'rb') as f:
        am = json.load(f)
    pin(am_file)
    am_editions = read(HERE/'am-thinking-editions.json')
    am_terms = read(HERE/'am-thinking-terms.json')
    distilled,rl = am_editions
    grant = am_terms['terms'][distilled['repository']]
    require(am['backing']==fingerprint['digest'] and am['source_sha256']==evidence[pin(HERE/'ultradata-am-thinking.json.gz')]
            and am['reference_sha256']==am_terms['editions_sha256']==evidence[pin(HERE/'am-thinking-editions.json')]
            and am['parent_sha256']==evidence[pin(HERE/'ultradata-source-ranges.json.gz')]
            and grant['card_sha256']==distilled['card_sha256'] and grant['revision']==distilled['revision']
            and grant['terms']=='research only; commercial use prohibited'
            and am_terms['terms'][rl['repository']]['terms']=='Apache-2.0','AM-Thinking edition terms mismatch')
    shared = np.asarray(am['target_ranges'],dtype=np.int64)
    require(len(shared)==126666 and int((shared[:,1]-shared[:,0]).sum())==am['tokens']['matched']==43563252
            and sum(am['tokens'].values())==50775159,'AM-Thinking target coverage mismatch')
    key = component('AM-Thinking distilled-only verified UltraData query',distilled['revision'],[],distilled,
                    'AM distilled research-only terms',label(am_file))
    spans = add_response_ranges(spans,shared,am_file,key,'AM research-only distilled source query',set(am['locators']).__contains__)
    am_excerpt = HERE/'am-excerpt-ranges.json.gz'
    with gzip.open(am_excerpt,'rb') as f:
        am_extra = json.load(f)
    pin(am_excerpt)
    require(am_extra['backing']==am['backing'] and am_extra['parent_sha256']==am['parent_sha256'] and
            am_extra['reference_sha256']==am['reference_sha256'] and
            am_extra['source_sha256']==evidence[pin(HERE/'am-residual-queries.json.gz')],'AM source substring evidence mismatch')
    shared = np.asarray(am_extra['target_ranges'],dtype=np.int64)
    require(len(shared)==3559 and int((shared[:,1]-shared[:,0]).sum())==am_extra['tokens']['matched']==4816707,
            'AM source substring coverage mismatch')
    spans = add_response_ranges(spans,shared,am_excerpt,key,'AM verified distilled source substring',set(am['locators']).__contains__)
    coding_file = HERE/'ultradata-code-test-ranges.json.gz'
    with gzip.open(coding_file,'rb') as f:
        coding = json.load(f)
    pin(coding_file)
    ed = HERE/'code-benchmark-editions.json'
    editions = read(ed)
    require(coding['backing']==fingerprint['digest'] and
            coding['source_sha256']==evidence[pin(HERE/'ultradata-code-tests.json.gz')],'coding benchmark evidence mismatch')
    rows = coding['ranges']
    shared = np.asarray(sorted((r['start'],r['end']) for r in rows),dtype=np.int64)
    require(len(shared)==86480 and int((shared[:,1]-shared[:,0]).sum())==148671647,'coding benchmark coverage mismatch')
    key = component('Held-out coding problem statement in UltraData',evidence[pin(ed)],[],
                    {'benchmark':'coding test split','editions':editions},'verified embedded evaluation problem',label(coding_file))
    locators = {r['locator'] for r in rows}
    spans = add_response_ranges(spans,shared,coding_file,key,'Held-out coding problem statement',locators.__contains__)
    eval_file = HERE/'ultradata-coding-evaluation-ranges.json.gz'
    with gzip.open(eval_file,'rb') as f:
        coding_eval = json.load(f)
    pin(eval_file)
    ed = HERE/'coding-evaluation-editions.json'
    eval_editions = read(ed)
    original_editions = read(HERE/'code-original-editions.json')
    require(coding_eval['backing']==fingerprint['digest'] and coding_eval['source_sha256']==evidence[pin(HERE/'ultradata-coding-evaluation.json.gz')],
            'additional coding benchmark evidence mismatch')
    rows = coding_eval['ranges']
    shared = np.asarray(sorted((r['start'],r['end']) for r in rows),dtype=np.int64)
    require(len(shared)==811 and int((shared[:,1]-shared[:,0]).sum())==1003992,'additional coding benchmark coverage changed')
    editions = eval_editions+[e for e in original_editions if Path(e['path']).name.startswith('valid-')]
    key = component('Additional held-out coding statement in UltraData',evidence[pin(eval_file)],[],
                    {'benchmark':'coding evaluation','editions':editions},'verified embedded evaluation problem',label(eval_file))
    locators = {r['locator'] for r in rows}
    spans = add_response_ranges(spans,shared,eval_file,key,'Additional held-out coding statement',locators.__contains__)
    math_response_file = HERE/'ultradata-math-response-ranges.json.gz'
    with gzip.open(math_response_file,'rb') as f:
        math_response = json.load(f)
    pin(math_response_file)
    require(math_response['backing']==fingerprint['digest'] and
            math_response['source_sha256']==evidence[pin(HERE/'ultradata-math-response-overlap.json.gz')],
            'assistant math benchmark source mismatch')
    rows = math_response['ranges']
    shared = np.asarray(sorted((r['start'],r['end']) for r in rows),dtype=np.int64)
    require(len(shared)==1798 and int((shared[:,1]-shared[:,0]).sum())==2493772 and
            not math_response['unconfirmed'],'assistant math benchmark coverage changed')
    key = component('Held-out math statement in UltraData assistant messages',evidence[pin(math_response_file)],[],
                    {'benchmark':'held-out math','field':'assistant'},'verified embedded evaluation problem',label(math_response_file))
    spans = add_response_ranges(spans,shared,math_response_file,key,'Assistant contains held-out math statement',
                                {r['locator'] for r in rows}.__contains__)
    terminal_math_file = HERE/'terminal-math-competition-splits.json'
    terminal_math = read(terminal_math_file)
    require(terminal_math['file_index_sha256']==evidence[pin(HERE/'miromind-query-origins.json.gz')],
            'Terminal MATH split reference changed')
    locator = 'nemotron_terminal_corpus_native__dataset_adapters__math.parquet'
    shared = np.asarray(sorted((a,b) for _,_,a,b,_ in terminal_math['test_ranges']),dtype=np.int64)
    require(len(shared)==58 and int((shared[:,1]-shared[:,0]).sum())==154373,
            'Terminal MATH test extent changed')
    for conversion,suffix in [('original',''),('repair',':native')]:
        physical = read(HERE/f'terminal-math-physical-{conversion}.json')
        require(physical['backing']==fingerprint['digest'] and physical['locator']==locator+suffix,
                'Terminal MATH physical evidence mismatch')
    key = component('MATH test problems in Terminal math trajectories',evidence[pin(terminal_math_file)],[],
                    {'benchmark':'MATH test','field':'first user turn'},
                    'verified embedded evaluation problem',label(terminal_math_file))
    spans = add_response_ranges(spans,shared,terminal_math_file,key,'Terminal contains MATH test problem',
                                {locator,locator+':native'}.__contains__)
    layout_file = HERE/'terminal-math-test-whitespace.json'
    layout = read(layout_file)
    require(layout['test_source_index_sha256']==terminal_math['file_index_sha256'] and
            set(layout['prior_exact_trajectories'])==set(terminal_math['test_trajectories']),
            'Terminal MATH whitespace comparison source changed')
    shared = np.asarray(sorted((a,b) for _,_,a,b,_ in layout['physical']),dtype=np.int64)
    require(len(shared)==22 and int((shared[:,1]-shared[:,0]).sum())==62696,
            'Terminal MATH whitespace scope changed')
    key = component('Whitespace-equivalent MATH test problems in Terminal trajectories',
                    evidence[pin(layout_file)],[],{'benchmark':'MATH test','field':'whitespace-equivalent first turn'},
                    'verified embedded evaluation problem',label(layout_file))
    spans = add_response_ranges(spans,shared,layout_file,key,'Terminal contains whitespace-equivalent MATH test problem',
                                {locator,locator+':native'}.__contains__)
    gigaword_file = HERE/'flan-gigaword-heldout.json.gz'
    with gzip.open(gigaword_file) as stream:
        gigaword = json.load(stream)
    scope_file = HERE/'flan-gigaword-scope.json'
    scope = read(scope_file)
    require(gigaword['scope_sha256']==evidence[pin(scope_file)] and
            gigaword['archive_sha256']==scope['upstream_archive']['sha256'],'Gigaword evidence changed')
    shared = np.asarray(sorted((a,b) for _,_,a,b,_ in gigaword['rows']),dtype=np.int64)
    require(len(shared)==66392 and int((shared[:,1]-shared[:,0]).sum())==14294601,
            'Gigaword benchmark scope changed')
    for locator,_,a,b,refs in gigaword['rows']:
        lo,hi = scope['extents'][locator]
        require(lo<=a<b<=hi and refs,'Gigaword benchmark locator mismatch')
    key = component('Gigaword held-out article and headline',evidence[pin(gigaword_file)],[],
                    dict(benchmark='Gigaword',field='paired article and headline'),
                    'verified embedded evaluation problem',label(gigaword_file))
    spans = add_response_ranges(spans,shared,gigaword_file,key,'Gigaword held-out article and headline',
                                scope['extents'].__contains__)
    ni_input_file = HERE/'gigaword-ni-heldout-input-ranges.json.gz'
    with gzip.open(ni_input_file) as stream:
        input_matches = json.load(stream)
    require(input_matches['prior_sha256']==evidence[pin(gigaword_file)] and
            input_matches['origins_sha256']==evidence[pin(HERE/'gigaword-ni-article-origins.json.gz')],
            'Gigaword input origin mismatch')
    rows = [r for r in input_matches['rows'] if not r[-1]]
    shared = np.asarray(sorted((r[2],r[3]) for r in rows),dtype=np.int64)
    require(len(rows)==5721 and int((shared[:,1]-shared[:,0]).sum())==802215,
            'Gigaword additional input matches changed')
    key = component('Gigaword held-out first sentence in NI instructions',evidence[pin(ni_input_file)],[],
                    dict(benchmark='Gigaword',field='first sentence'),
                    'verified embedded evaluation problem',label(ni_input_file))
    spans = add_response_ranges(spans,shared,ni_input_file,key,'Gigaword held-out newswire first sentence',
                                {r[0] for r in rows}.__contains__)
    label_file = HERE/'gigaword-ni-physical-label-verification.json'
    physical_labels = read(label_file)
    require(physical_labels['backing']==fingerprint['digest'] and
            physical_labels['pair_receipt_sha256']==evidence[pin(HERE/'gigaword-ni-negative-pair-verification.json')],
            'Gigaword stored-label evidence mismatch')
    labels = physical_labels['rows']
    shared = np.asarray(sorted((r['start'],r['end']) for r in labels),dtype=np.int64)
    require(len(shared)==5 and int((shared[:,1]-shared[:,0]).sum())==873,'Gigaword label extent changed')
    key = component('Gigaword article/headline validation target',evidence[pin(label_file)],[],
                    {'task':'task289'},'verified Gigaword negative label',label(label_file))
    spans = add_response_ranges(spans,shared,label_file,key,'Gigaword genuine pair labelled negative',
                                {r['locator'] for r in labels}.__contains__)
    newsroom_file = HERE/'flan-newsroom-explorer-matches.json.gz'
    with gzip.open(newsroom_file) as stream:
        newsroom = json.load(stream)
    agreement = read(HERE/'flan-newsroom-agreement.json')
    terms = agreement['sources']['terms']
    shared = np.asarray(sorted((a,b) for _,_,a,b,_ in newsroom['matches']),dtype=np.int64)
    require(len(shared)==900 and int((shared[:,1]-shared[:,0]).sum())==1053342,
            'Newsroom explorer match coverage changed')
    for locator,_,a,b,_ in newsroom['matches']:
        lower,upper,_ = agreement['extents'][locator]
        require(lower<=a<b<=upper,'Newsroom example outside source extent')
    key = component('Cornell Newsroom dataset agreement',terms['sha256'],[],
                    dict(terms_url=terms['url'],match_sha256=evidence[pin(newsroom_file)]),
                    'matched Newsroom agreement',label(newsroom_file))
    spans = add_response_ranges(spans,shared,newsroom_file,key,'Newsroom summary and article text',
                                agreement['extents'].__contains__)
    empty_file = HERE/'flan-empty-quality.json.gz'
    with gzip.open(empty_file,'rb') as f:
        empty_quality = json.load(f)
    pin(empty_file)
    require(empty_quality['backing']==fingerprint['digest'] and
            empty_quality['ni_sha256']==evidence[pin(HERE/'flan-ni-empty-answers.json.gz')] and
            empty_quality['wikihop_sha256']==evidence[pin(HERE/'wikihop-empty-subject-targets.json')],
            'FLAN empty answer evidence mismatch')
    rows = empty_quality['examples']
    shared = np.asarray([(r['bounds'][0],r['bounds'][2]) for r in rows],dtype=np.int64)
    require(len(rows)==426 and int((shared[:,1]-shared[:,0]).sum())==empty_quality['example_tokens']==193215,
            'FLAN framing-only target coverage changed')
    key = component('FLAN framing-only response on a task requiring an answer',evidence[pin(empty_file)],[],
                    {'tasks':empty_quality['counts']},'verified missing required answer',label(empty_file))
    spans = add_response_ranges(spans,shared,empty_file,key,'Missing required FLAN answer',
                                {r['locator'] for r in rows}.__contains__)
    generation_file = HERE/'flan-empty-generation.json.gz'
    with gzip.open(generation_file,'rb') as f:
        generation = json.load(f)
    pin(generation_file)
    require(generation['backing']==fingerprint['digest'] and generation['source_sha256']==evidence[pin(HERE/'flan-empty-responses.json.gz')],
            'FLAN generation response evidence changed')
    rows = generation['examples']
    shared = np.asarray(sorted((r['bounds'][0],r['bounds'][2]) for r in rows),dtype=np.int64)
    require(len(rows)==88 and int((shared[:,1]-shared[:,0]).sum())==69287,'FLAN generation coverage changed')
    key = component('FLAN generation task with framing-only response',evidence[pin(generation_file)],[],
                    {'tasks':generation['counts'],'templates':generation['template_url']},
                    'verified missing required answer',label(generation_file))
    spans = add_response_ranges(spans,shared,generation_file,key,'Missing FLAN generation answer',
                                {r['locator'] for r in rows}.__contains__)
    wikihop_file = HERE/'wikihop-publisher-rights.json'
    wikihop = read(wikihop_file)
    require(wikihop['backing']==fingerprint['digest'] and wikihop['examples']==914929 and
            wikihop['tokens']==1479070701,'WikiHop publisher scope changed')
    for filename,digest in wikihop['evidence'].items():
        require(evidence[pin(HERE/filename)]==digest,'WikiHop source join changed')
    key = component('QAngaroo WikiHop publisher contributions',wikihop['archive_sha256'],[],
                    {'grant':wikihop['grant'],'publisher':wikihop['publisher']},
                    'verified WikiHop publisher grant',label(wikihop_file))
    covered = Counter()
    for row in spans:
        loc = row['locator']
        if loc in wikihop['coverage']:
            extent = wikihop['coverage'][loc]
            require(row['start']==extent['start']+covered[loc] and row['end']<=extent['end'],'WikiHop interval mismatch')
            covered[loc] += row['end']-row['start']
            row['parts'] = [*row.get('parts',[]),dict(component=key,role='WikiHop publisher collection')]
    require(sum(covered.values())==wikihop['tokens'],'incomplete WikiHop grant coverage')
    ni_validation_file = HERE/'wikihop-ni-validation-ranges.json.gz'
    with gzip.open(ni_validation_file,'rb') as f:
        ni_validation = json.load(f)
    pin(ni_validation_file)
    require(ni_validation['backing']==fingerprint['digest'] and ni_validation['input_cross_split']==0 and
            ni_validation['physical_sha256']==evidence[pin(HERE/'wikihop-ni-physical.json.gz')],
            'NI WikiHop validation evidence mismatch')
    ni_origins_file = HERE/'wikihop-ni-origins.json.gz'
    with gzip.open(ni_origins_file,'rb') as f:
        ni_origins = json.load(f)
    require(ni_origins['source_sha256']==evidence[pin(HERE/'wikihop-source.json')] and
            ni_origins['counts']=={'train':5833,'validation':663},'NI WikiHop split reconstruction changed')
    rows = ni_validation['ranges']
    shared = np.asarray(sorted((r['start'],r['end']) for r in rows),dtype=np.int64)
    require(len(rows)==3870 and int((shared[:,1]-shared[:,0]).sum())==14576214,'NI WikiHop physical coverage changed')
    key = component('WikiHop validation problems in Natural Instructions task 1296',evidence[pin(ni_origins_file)],[],
                    {'benchmark':'WikiHop validation','publisher':wikihop['publisher']},
                    'verified NI WikiHop validation',label(ni_validation_file))
    spans = add_response_ranges(spans,shared,ni_validation_file,key,'WikiHop validation input in Natural Instructions',
                                {r['locator'] for r in rows}.__contains__)
    quoref_dev_file = HERE/'quoref-ni-dev-verification.json'
    quoref_dev = read(quoref_dev_file)
    quoref_physical = read(HERE/'quoref-ni-dev-physical.json')
    require(quoref_dev['physical_sha256']==evidence[pin(HERE/'quoref-ni-dev-physical.json')] and
            quoref_physical['backing']==fingerprint['digest'] and
            quoref_physical['origins_sha256']==evidence[pin(HERE/'quoref-ni-origins.json')] and
            quoref_dev['archive_sha256']==read(HERE/'quoref-source.json')['archive_sha256'] and
            quoref_dev['shared_contexts']==0,'NI Quoref split evidence mismatch')
    rows = quoref_dev['ranges']
    shared = np.asarray(sorted((r['start'],r['end']) for r in rows),dtype=np.int64)
    require(len(rows)==8758 and int((shared[:,1]-shared[:,0]).sum())==8282961,'NI Quoref native coverage changed')
    key = component('Quoref development passages in NI tasks 001 and 002',quoref_dev['archive_sha256'],[],
                    {'benchmark':'Quoref development'},'verified Quoref development in NI',label(quoref_dev_file))
    spans = add_response_ranges(spans,shared,quoref_dev_file,key,'Quoref development passage in Natural Instructions',
                                {r['locator'] for r in rows}.__contains__)
    qasc_ni_file = HERE/'qasc-ni-development-inputs.json'
    qasc_ni = read(qasc_ni_file)
    qasc_direct_file = HERE/'qasc-ni-heldout-questions.json.gz'
    with gzip.open(qasc_direct_file,'rb') as f:
        qasc_direct = json.load(f)
    pin(qasc_direct_file)
    require(qasc_ni['backing']==qasc_direct['backing']==fingerprint['digest'] and
            qasc_ni['origins_sha256']==evidence[pin(HERE/'qasc-ni-origins.json.gz')] and
            qasc_direct['archive_sha256']==read(HERE/'qasc-source.json')['archive_sha256'],'QASC NI evidence mismatch')
    rows = qasc_ni['ranges']
    require([(r['locator'],r['start'],r['end']) for r in rows]==
            [(r['locator'],r['start'],r['end']) for r in qasc_direct['ranges']],'QASC source replay differs')
    shared = np.asarray(sorted((r['start'],r['end']) for r in rows),dtype=np.int64)
    require(len(rows)==8756 and int((shared[:,1]-shared[:,0]).sum())==2264613,'QASC NI coverage mismatch')
    key = component('QASC development questions in Natural Instructions',qasc_direct['archive_sha256'],[],
                    {'benchmark':'QASC development'},'verified QASC development in NI',label(qasc_ni_file))
    spans = add_response_ranges(spans,shared,qasc_ni_file,key,'QASC development question in Natural Instructions',
                                {r['locator'] for r in rows}.__contains__)
    generated_file = HERE/'qasc-ni-generated-development.json.gz'
    with gzip.open(generated_file,'rb') as f:
        generated = json.load(f)
    verified = read(HERE/'qasc-ni-generated-check.json')
    require(verified['source_sha256']==evidence[pin(generated_file)] and
            verified['archive_sha256']==generated['archive_sha256']==qasc_direct['archive_sha256'] and
            verified['backing']==generated['backing']==fingerprint['digest'] and
            generated['origins_sha256']==qasc_ni['origins_sha256'],'QASC generated-question evidence mismatch')
    rows = generated['ranges']
    shared = np.asarray(sorted((r['start'],r['end']) for r in rows),dtype=np.int64)
    require(len(rows)==verified['examples']==1875 and int((shared[:,1]-shared[:,0]).sum())==
            verified['tokens']==421092,'QASC generated-question coverage mismatch')
    key = component('QASC development questions generated in NI task 040',generated['archive_sha256'],[],
                    {'benchmark':'QASC development'},'verified QASC generated development question',label(generated_file))
    spans = add_response_ranges(spans,shared,generated_file,key,'Generated QASC development question',
                                {r['locator'] for r in rows}.__contains__)
    contact_file = HERE/'folketing-contact-origins.json.gz'
    with gzip.open(contact_file,'rb') as f:
        contacts = json.load(f)
    pin(contact_file)
    require(contacts['backing']==fingerprint['digest'] and
            contacts['source_sha256']==evidence[pin(HERE/'folketing-contact-candidates.json.gz')] and
            contacts['native_sha256']==evidence[pin(HERE/'folketing-native-contact-candidates.json.gz')] and
            contacts['counts']=={'prompt':460,'response':426,'exact_source_value':885},
            'parliamentary contact evidence mismatch')
    rows = contacts['ranges']
    shared = np.asarray(sorted((r['start'],r['end']) for r in rows),dtype=np.int64)
    require(len(rows)==365 and int((shared[:,1]-shared[:,0]).sum())==510718,'contact range coverage changed')
    control_file = HERE/'folketing-source-controls.json'
    controls = read(control_file)
    require(controls['documents']==125406 and controls['ids_sha256']==evidence[pin(HERE/'folketing-source-document-ids.json.gz')],
            'parliamentary source register mismatch')
    key = component('Folketinget retained email-shaped text requiring review',controls['source_sha256'],[],
                    {'doi':controls['doi']},'verified parliamentary contact candidates',label(contact_file))
    spans = add_response_ranges(spans,shared,contact_file,key,'Folketinget retained email-shaped text',
                                {r['locator'] for r in rows}.__contains__)
    document_file = HERE/'folketing-acquired-document-coverage.json'
    documents = read(document_file)
    require(documents['backing']==fingerprint['digest'] and documents['source_register_sha256']==controls['ids_sha256']
            and len(documents['shards'])==16,'parliamentary document scope changed')
    covered = Counter()
    for locator,digest in documents['shards'].items():
        path = HERE/'folketing-document-origins'/(locator+'.json')
        shard = read(path)
        require(evidence[pin(path)]==digest and shard['locator']==locator and shard['matched']==shard['native'] and
                shard['index_sha256']==evidence[pin(path.with_suffix('.npz'))],'parliamentary document index mismatch')
        covered.update(native=shard['native'],tokens=shard['matched_tokens'])
    require(covered=={'native':12606054,'tokens':16349625722},'parliamentary acquisition scope changed')
    notice = read(HERE/'folketing-attribution-notice.json')
    require(notice['scope_sha256']==evidence[pin(document_file)] and
            notice['source_evidence_sha256']==evidence[pin(HERE/'folketing-evidence.json')],'parliamentary notice mismatch')
    opus_file = HERE/'opus-physical-sources.json'
    opus = read(opus_file)
    opus_acquired = read(HERE/'opus-acquisition-check.json')
    opus_publisher = read(HERE/'opus-publisher-source.json')
    nteu_file = HERE/'opus-nteu-release.json'
    release = read(nteu_file)
    opus_catalogue = read(HERE/'opus-danish-catalogue.json')
    opus_registry = read(HERE/'opus-registry-evidence.json')
    corpus = release['corpus']
    require(opus['backing']==fingerprint['digest'] and opus_acquired['raw_sha256']==release['acquisition_sha256']==opus_publisher['sha256']
            and release['registry']==opus_registry['corpora'][corpus] and opus_catalogue[corpus]['license']=='CC-BY-SA-4.0'
            and all(s['ordered_text_equal'] and s['release_rows']==release['acquired_pairs']==13756130 for s in release['streams'].values()),
            'OPUS NTEU release mismatch')
    key = component('NTEU Danish-English compilation via OPUS',release['release_sha256'],[],
                    {'release':release['url'],'catalogue':opus_catalogue[corpus]['url'],'notice':label(nteu_file),
                     'license':'https://creativecommons.org/licenses/by-sa/4.0/'},
                    'verified NTEU compilation grant',label(nteu_file))
    ranges = []
    for loc,record in opus['locators'].items():
        family,name = loc.split('__',1)
        acquired_digest = opus_acquired['legacy_sha256'] if family=='opus' else opus_acquired['repaired'][name]['sha256']
        require(record['source_sha256']==acquired_digest,'OPUS conversion identity mismatch')
        runs = record['runs']
        ranges.extend((start,next_run[1]) for (_,start,source),next_run in
                      zip(runs,[*runs[1:],[record['rows'],record['end'],None]],strict=True) if source==corpus)
    shared = np.asarray(sorted(ranges),dtype=np.int64)
    require(len(shared)==65 and int((shared[:,1]-shared[:,0]).sum())==5028830230,'NTEU coverage changed')
    spans = add_response_ranges(spans,shared,opus_file,key,'NTEU compilation via OPUS',opus['locators'].__contains__)
    opus_nc_file = HERE/'opus-noncommercial-scope.json'
    opus_nc = read(opus_nc_file)
    opus_nc_releases = read(HERE/'opus-noncommercial-releases.json')
    require(opus_nc['backing']==fingerprint['digest'] and
            opus_nc['physical_sha256']==evidence[pin(opus_file)] and
            opus_nc['acquisition_sha256']==evidence[pin(HERE/'opus-acquisition-check.json')] and
            opus_nc['release_sha256']==evidence[pin(HERE/'opus-noncommercial-releases.json')] and
            opus_nc_releases['candidates_sha256']==evidence[pin(HERE/'opus-noncommercial-candidates.json')],
            'OPUS noncommercial evidence mismatch')
    for corpus,scope in opus_nc['corpora'].items():
        release = opus_nc_releases['corpora'][corpus]
        require(release['complete'] and scope['archive_sha256']==release['release_sha256'] and
                'License: CC-BY-NC-4.0' in release['readme'],'OPUS numbered grant mismatch')
        key = component(corpus+' noncommercial OPUS release',scope['archive_sha256'],[],
                        {'source':scope['url'],'license':'https://creativecommons.org/licenses/by-nc/4.0/',
                         'notices':label(HERE/'opus-noncommercial-releases.json')},
                        'verified OPUS noncommercial release',label(opus_nc_file))
        shared = np.asarray(sorted((r['start'],r['end']) for r in scope['ranges']),dtype=np.int64)
        require(int((shared[:,1]-shared[:,0]).sum())==scope['tokens'],'OPUS noncommercial range mismatch')
        spans = add_response_ranges(spans,shared,opus_nc_file,key,'Noncommercial OPUS release '+corpus,
                                    {r['locator'] for r in scope['ranges']}.__contains__)
    eu_docs_file = HERE/'opus-document-origins.json.gz'
    with gzip.open(eu_docs_file) as f:
        eu_docs = json.load(f)
    for scope_name,notice_name,role in (
            ('opus-eubookshop-bilingual-scope.json.gz','opus-eubookshop-commercial-exceptions.json',
             'EUbookshop bilingual reproduction notice'),
            ('opus-eubookshop-supplementary-scope.json.gz','opus-eubookshop-supplementary-notices.json',
             'EUbookshop supplementary bilingual reproduction notice'),
            ('opus-eubookshop-dated-danish-scope.json.gz','opus-eubookshop-dated-danish-imprints.json',
             'EUbookshop dated Danish reproduction notice'),
            ('opus-eubookshop-editorial-scope.json.gz','opus-eubookshop-editorial-imprints.json',
             'EUbookshop editorial reproduction notice'),
            ('opus-eubookshop-danish-lead-scope.json.gz','opus-eubookshop-danish-lead-imprints.json',
             'EUbookshop Danish lead reproduction notice')):
        eu_scope_file = HERE/scope_name
        eu_notice_file = HERE/notice_name
        pin(eu_scope_file)
        with gzip.open(eu_scope_file) as f:
            eu_scope = json.load(f)
        eu_notices = read(eu_notice_file)
        require(eu_scope['origins_sha256']==evidence[pin(eu_docs_file)] and
                eu_scope['imprints_sha256']==evidence[pin(eu_notice_file)] and
                eu_docs['physical_sha256']==evidence[pin(opus_file)] and
                eu_docs['corpora']['EUbookshop']['release_sha256']==eu_notices['release_sha256'],
                'EUbookshop document evidence mismatch')
        eu_tokens = Counter()
        for locator,doc,a,b,start,end in eu_scope['ranges']:
            shard = opus['locators'][locator]
            require(shard['start']<=start<end<=shard['end'] and 0<=a<b<=shard['rows'],
                    'EUbookshop interval outside locator')
            eu_tokens[str(doc)] += end-start
        require(eu_tokens=={doc:v['stored_tokens'] for doc,v in eu_notices['documents'].items()
                            if all(r['danish_exception_matched'] for r in v['imprints'])},
                'EUbookshop bilingual scope differs')
        key = component('EUbookshop publications with bilingual commercial reproduction exceptions',
                        eu_notices['release_sha256'],[],{'notices':label(eu_notice_file)},
                        'verified EUbookshop bilingual imprint',label(eu_scope_file))
        shared = np.asarray([r[-2:] for r in eu_scope['ranges']],dtype=np.int64)
        spans = add_response_ranges(spans,shared,eu_scope_file,key,role,
                                    opus['locators'].__contains__)
    for filename,role in [('opus-dgt-scoped-notice.json.gz','DGT dated distribution notice'),
                          ('opus-dgt-partial-notice.json.gz','DGT partial document notice'),
                          ('opus-dgt-database-notice.json.gz','DGT database-wide notice'),
                          ('opus-dgt-2014-notice.json.gz','DGT verified archive date notice')]:
        dgt_file = HERE/filename
        pin(dgt_file)
        with gzip.open(dgt_file) as f:
            dgt = json.load(f)
        require(all(evidence[pin(HERE/name)]==digest for name,digest in dgt['inputs'].items()) and
                dgt['credit']==read(HERE/'opus-eu-publication-terms.json')['DGT'],'DGT notice evidence mismatch')
        key = component('DGT-TM dated Commission distributions',sha(dgt_file),[],
                        {'notice':label(dgt_file),'source':dgt['credit']['source_url']},
                        'verified dated DGT database notice',label(dgt_file))
        shared = np.asarray([r[-2:] for r in dgt['ranges']],dtype=np.int64)
        require(int((shared[:,1]-shared[:,0]).sum())==dgt['tokens'],'DGT attribution scope differs')
        spans = add_response_ranges(spans,shared,dgt_file,key,role,opus['locators'].__contains__)
    emea_file = HERE/'opus-emea-attribution.json'
    emea = read(emea_file)
    require(emea['backing']==fingerprint['digest'] and
            all(evidence[pin(HERE/name)]==digest for name,digest in emea['inputs'].items()),
            'EMEA attribution evidence mismatch')
    key = component('ELRC-2716-EMEA numbered Danish-English compilation',emea['archive_sha256'],[],
                    {'notice':label(emea_file),'license':emea['license'],'provider':emea['original_provider_record']},
                    'verified numbered EMEA compilation notice',label(emea_file))
    shared = np.asarray([r[1:] for r in emea['ranges']],dtype=np.int64)
    require(int((shared[:,1]-shared[:,0]).sum())==emea['tokens'],'EMEA attribution scope differs')
    spans = add_response_ranges(spans,shared,emea_file,key,'EMEA numbered compilation notice',
                                opus['locators'].__contains__)
    for notice_name in ('opus-numbered-cc-notices.json','opus-aggregate-cc-notices.json'):
        cc_file = HERE/notice_name
        cc = read(cc_file)
        require(cc['backing']==fingerprint['digest'] and all(evidence[pin(HERE/name)]==digest for name,digest in cc['inputs'].items()),
                'numbered ELRC grant evidence mismatch')
        for corpus,grant in cc['corpora'].items():
            if corpus=='ELRC-4248-NTEU_TierA' or corpus in opus_nc['corpora']:
                continue
            require(grant['license'] in ('CC-BY-4.0','CC-BY-SA-4.0','CC-BY-SA-3.0'),'unhandled ELRC compilation license')
            key = component(corpus+' compilation attribution',grant['archive_sha256'],[],
                            {'notice':label(cc_file),'license':grant['license'],'urls':grant['license_urls'],
                             'deposit':grant['metadata'],'archive':grant['archive'],'credit':grant['attributions']},
                            'verified ELRC compilation attribution',label(cc_file))
            shared = np.asarray([r[-2:] for r in grant['ranges']],dtype=np.int64)
            require(int((shared[:,1]-shared[:,0]).sum())==grant['tokens'],'ELRC attribution scope differs')
            spans = add_response_ranges(spans,shared,cc_file,key,'ELRC compilation notice '+corpus,
                                        opus['locators'].__contains__)
    europarl = read(HERE/'opus-source-summary.json')['sources']['Europarl']
    for suffix in ('overlap','lexical'):
        match_file = HERE/('opus-europarl-common-test-'+suffix+'.json.gz')
        pin(match_file)
        with gzip.open(match_file) as f:
            matched = json.load(f)
        require(europarl['complete'] and matched['archive_sha256']==europarl['archive_sha256'],
                'Europarl alignment release differs')
        if suffix=='lexical':
            require(matched['excluded_exact_sha256']==evidence[pin(HERE/'opus-europarl-common-test-overlap.json.gz')],
                    'Europarl exact exclusion differs')
        shared = np.asarray([r[-2:] for r in matched['ranges']],dtype=np.int64)
        require(int((shared[:,1]-shared[:,0]).sum())==matched['tokens'] and
                all(opus['locators'][loc]['start']<=a<b<=opus['locators'][loc]['end']
                    for loc,_,_,a,b in matched['ranges']),'Europarl interval differs')
        key = component('Europarl common-test '+suffix,matched['archive_sha256'],[],
                        {'benchmark':'Europarl common-test and common-test2','comparison':matched['comparison']},
                        'verified Europarl bilingual test text',label(match_file))
        spans = add_response_ranges(spans,shared,match_file,key,'Europarl common-test '+suffix,
                                    opus['locators'].__contains__)
    math_verified_file = HERE/'dmmath-publisher-verified.json'
    math_verified = read(math_verified_file)
    math_scan_file = HERE/'dmmath-publisher-overlap.json'
    math_scan = read(math_scan_file)
    require(math_verified['backing']==math_scan['backing']==fingerprint['digest'] and
            math_verified['scan_sha256']==evidence[pin(math_scan_file)] and
            math_scan['archive_receipt_sha256']==evidence[pin(HERE/'dmmath-archive.json')] and
            math_scan['source_comparison_sha256']==evidence[pin(HERE/'dmmath-row-check.json')] and
            math_scan['native_sha256']==evidence[pin(HERE/'dmmath-native.json')],'DMMath source mismatch')
    rows = math_verified['ranges']
    shared = np.asarray(sorted((r['start'],r['end']) for r in rows),dtype=np.int64)
    require(len(rows)==306 and int((shared[:,1]-shared[:,0]).sum())==9061 and
            all(r['same_answer'] and r['publisher_refs'] for r in rows),'DMMath official evaluation scope changed')
    key = component('DeepMind Mathematics official evaluation pairs',math_scan['archive_receipt_sha256'],[],
                    {'benchmark':'DeepMind Mathematics v1.0'},'verified mathematics evaluation pair',label(math_verified_file))
    spans = add_response_ranges(spans,shared,math_verified_file,key,'DeepMind Mathematics official evaluation pair',
                                {r['locator'] for r in rows}.__contains__)
    dbpedia_notice = read(HERE/'dbpedia-ni-attribution.json')
    require(dbpedia_notice['backing']==fingerprint['digest'] and
            all(evidence[pin(HERE/name)]==digest for name,digest in dbpedia_notice['evidence'].items()),
            'DBpedia NI attribution evidence mismatch')
    duorc_check_file = HERE/'duorc-ni-independent-check.json'
    duorc_check = read(duorc_check_file)
    duorc_physical = HERE/'duorc-ni-heldout-inputs.json.gz'
    with gzip.open(duorc_physical) as stream:
        duorc_inputs = json.load(stream)
    require(duorc_check['backing']==duorc_inputs['backing']==fingerprint['digest'] and
            duorc_check['physical_sha256']==evidence[pin(duorc_physical)] and
            duorc_inputs['origins_sha256']==evidence[pin(HERE/'duorc-ni-plots.json.gz')] and
            duorc_check['publisher_files']==read(HERE/'duorc-split-check.json')['publisher_files'],
            'DuoRC NI provenance mismatch')
    rows = duorc_check['ranges']
    shared = np.asarray(sorted((r['start'],r['end']) for r in rows),dtype=np.int64)
    require(len(rows)==48232 and int((shared[:,1]-shared[:,0]).sum())==76463017,'DuoRC NI scope changed')
    key = component('DuoRC held-out plots in Natural Instructions',duorc_check['physical_sha256'],[],
                    {'benchmark':'DuoRC development or test'},'verified DuoRC held-out NI plot',label(duorc_check_file))
    spans = add_response_ranges(spans,shared,duorc_check_file,key,'DuoRC held-out plot in Natural Instructions',
                                {r['locator'] for r in rows}.__contains__)
    quarel_ni_file = HERE/'quarel-ni-heldout-inputs.json.gz'
    pin(quarel_ni_file)
    with gzip.open(quarel_ni_file) as stream:
        quarel_ni = json.load(stream)
    quarel_origins = HERE/'quarel-ni-origins.json'
    require(quarel_ni['backing']==fingerprint['digest'] and
            quarel_ni['origins_sha256']==evidence[pin(quarel_origins)] and
            read(quarel_origins)['archive_sha256']==read(HERE/'quarel-source.json')['archive_sha256'],
            'QuaRel NI evidence mismatch')
    rows = quarel_ni['ranges']
    shared = np.asarray(sorted((r['start'],r['end']) for r in rows),dtype=np.int64)
    require(len(rows)==10907 and int((shared[:,1]-shared[:,0]).sum())==1953973,'QuaRel NI coverage changed')
    key = component('QuaRel held-out questions in Natural Instructions',read(HERE/'quarel-source.json')['archive_sha256'],[],
                    {'benchmark':'QuaRel development or test'},'verified QuaRel held-out NI question',label(quarel_ni_file))
    spans = add_response_ranges(spans,shared,quarel_ni_file,key,'QuaRel held-out question in Natural Instructions',
                                {r['locator'] for r in rows}.__contains__)
    adversarial_ni_file = HERE/'adversarial-ni-development-inputs.json'
    adversarial_ni = read(adversarial_ni_file)
    require(adversarial_ni['backing']==fingerprint['digest'] and
            adversarial_ni['origins_sha256']==evidence[pin(HERE/'adversarial-ni-origins.json.gz')] and
            adversarial_ni['physical_sha256']==evidence[pin(HERE/'adversarial-ni-physical-contexts.json.gz')],
            'AdversarialQA NI evidence mismatch')
    rows = adversarial_ni['ranges']
    shared = np.asarray(sorted((r['start'],r['end']) for r in rows),dtype=np.int64)
    require(len(rows)==3632 and int((shared[:,1]-shared[:,0]).sum())==1566266,'AdversarialQA NI coverage changed')
    key = component('AdversarialQA development questions in NI task 1295',read(HERE/'adversarial-qa-source.json')['sha256'],[],
                    {'benchmark':'AdversarialQA development'},'verified AdversarialQA development in NI',label(adversarial_ni_file))
    spans = add_response_ranges(spans,shared,adversarial_ni_file,key,'AdversarialQA development question in Natural Instructions',
                                {r['locator'] for r in rows}.__contains__)
    aqa_scope_file = HERE/'adversarial-grant-scope.json'
    aqa_scope = read(aqa_scope_file)
    aqa_notice_file = HERE/'adversarial-qa-attribution.json'
    aqa_notice = read(aqa_notice_file)
    require(aqa_scope['backing']==fingerprint['digest'] and aqa_scope['summary']==
            {'tokens':382294753,'rows':663736,'with_credit':663736} and
            aqa_scope['archive_sha256']==read(HERE/'adversarial-qa-source.json')['sha256'] and
            aqa_scope['t0_sha256']==evidence[pin(HERE/'adversarial-qa-example-credits.jsonl.gz')] and
            aqa_scope['ni_sha256']==evidence[pin(HERE/'adversarial-ni-article-credits.json.gz')] and
            aqa_scope['notices_sha256']==evidence[pin(aqa_notice_file)],'AdversarialQA publisher scope mismatch')
    key = component('AdversarialQA publisher collection contributions',aqa_scope['archive_sha256'],[],
                    {'source':aqa_notice['source'],'license':aqa_notice['license'],'authors':aqa_notice['authors'],
                     'passage_collection':aqa_notice['passage_collection'],'article_register':label(aqa_notice_file)},
                    'verified AdversarialQA publisher grant',label(aqa_scope_file))
    covered = Counter()
    for row in spans:
        if row['locator'] in aqa_scope['locators']:
            covered[row['locator']] += row['end']-row['start']
            row['parts'] = [*row.get('parts',[]),dict(component=key,role='AdversarialQA publisher collection')]
    require(covered=={k:v['tokens'] for k,v in aqa_scope['locators'].items()},'AdversarialQA native grant coverage differs')
    wikiqa_file = HERE/'wikiqa-shared-topic-ranges.json'
    wikiqa = read(wikiqa_file)
    overlap_file = HERE/'wikiqa-template-overlap.json'
    overlap = read(overlap_file)
    publisher = read(HERE/'wikiqa-source.json')
    require(wikiqa['backing']==fingerprint['digest'] and wikiqa['comparison_sha256']==evidence[pin(overlap_file)]
            and overlap['archive_sha256']==publisher['archive_sha256'],'WikiQA benchmark evidence mismatch')
    key = component('WikiQA held-out answer-to-topic tasks',publisher['archive_sha256'],[],publisher,
                    'verified WikiQA benchmark overlap',label(wikiqa_file))
    shared = np.asarray(sorted((lo,hi) for name,i,lo,hi,hits in wikiqa['rows']
                               if any(matched for _,refs in hits for _,_,matched in refs)),dtype=np.int64)
    require(len(shared)==wikiqa['counts']['flagged_examples']==163
            and int((shared[:,1]-shared[:,0]).sum())==42142,'WikiQA benchmark coverage changed')
    spans = add_response_ranges(spans,shared,wikiqa_file,key,'WikiQA held-out passage and topic',
        lambda name:name.startswith('flan__t0_') and name.endswith('__wiki_qa_Topic_Prediction_Answer_Only.parquet'))
    confirmed_file = HERE/'sciq-confirmed-direct-overlap.json'
    confirmed = read(confirmed_file)
    raw_file = HERE/'sciq-closed-book-overlap.json'
    read(raw_file)
    require(confirmed['backing']==fingerprint['digest'] and confirmed['archive_sha256']==sciq['archive_sha256']
            and confirmed['source_ranges_sha256']==evidence[pin(raw_file)],'SciQ benchmark evidence mismatch')
    key = component('SciQ shared closed-book direct answers',sciq['archive_sha256'],[],sciq,
                    'verified SciQ benchmark overlap',label(confirmed_file))
    shared = np.asarray(sorted((r[2],r[3]) for r in confirmed['rows']),dtype=np.int64)
    require(len(shared)==50 and int((shared[:,1]-shared[:,0]).sum())==4821,'SciQ benchmark coverage changed')
    spans = add_response_ranges(spans,shared,confirmed_file,key,'SciQ held-out question and answer',
        lambda name:'noopt_data__sciq_Direct_Question_Closed_Book_.parquet' in name)
    quarel_file = HERE/'quarel-wrong-answer-ranges.json'
    quarel_ranges = read(quarel_file)
    quarel_source = HERE/'quarel-source.json'
    quarel = read(quarel_source)
    require(quarel_ranges['backing']==quarel['backing']==fingerprint['digest'] and
            quarel_ranges['source_sha256']==evidence[pin(quarel_source)],'QuaRel source mismatch')
    verified_spans = set()
    for filename,digest in quarel_ranges['inputs'].items():
        input_path = HERE/filename
        verified_spans.update(tuple(r[:4]) for r in read(input_path)['rows'])
        require(evidence[pin(input_path)]==digest,'QuaRel input digest mismatch')
    require(verified_spans=={tuple(r) for r in quarel_ranges['rows']},'QuaRel evidence union mismatch')
    key = component('QuaRel incorrect option answers',quarel['archive_sha256'],[],
                    {'archive':quarel['archive_url']},'verified QuaRel reversed answer',label(quarel_file))
    wrong = np.asarray(sorted((r[2],r[3]) for r in quarel_ranges['rows']),dtype=np.int64)
    require(len(wrong)==16881 and int((wrong[:,1]-wrong[:,0]).sum())==5103408,'QuaRel range coverage changed')
    spans = add_response_ranges(spans,wrong,quarel_file,key,'QuaRel wrong option in active task or demonstration',
        lambda name:name.startswith('flan__t0_') and '__quarel_' in name)
    for stem,description in [('terminal-swe-leaderboard','SWE-rebench leaderboard'),
                             ('terminal-swe-dev-all','SWE-bench development'),
                             ('terminal-swe-leaderboard-repair','SWE-rebench leaderboard'),
                             ('terminal-swe-dev-repair','SWE-bench development')]:
        metadata_path = HERE/(stem+'.json')
        metadata = read(metadata_path)
        index_path = HERE/(stem+'.jsonl.gz')
        require(metadata['backing']==fingerprint['digest'] and metadata['records_sha256']==evidence[pin(index_path)],
                'Terminal SWE native evidence mismatch')
        with gzip.open(index_path) as f:
            bounds = [(r['start'],r['first_turn_end']) for r in map(json.loads,f)]
        key = component('Terminal '+description+' statement',metadata['records_sha256'],[],{'benchmark':description},
                        'verified Terminal SWE benchmark statement',label(metadata_path))
        locator = 'nemotron_terminal_corpus_native__dataset_adapters__swe.parquet'
        if stem.endswith('-repair'):
            locator += ':native'
        spans = add_response_ranges(spans,np.asarray(bounds,dtype=np.int64),index_path,key,description+' issue statement',
                                    lambda name: name==locator)
    reviews = read(HERE/'reviews.json')
    for finding in reviews['findings']:
        pin(ROOT/finding['evidence'].split('#',1)[0])
    for key, c in reviews['components'].items():
        require(key not in components, 'duplicate review component')
        components[key] = c
    spans = apply_lineage(spans, reviews['range_dependencies'], components)
    overlap_file = HERE/'release-overlap.json'
    overlap = read(overlap_file)
    require(overlap['backing']==fingerprint['digest'] and
            overlap['example_receipt_sha256']==evidence[pin(HERE/'example-receipt.json')] and
            overlap['sha256']==evidence[pin(ROOT/overlap['decisions'])], 'overlap receipt binding mismatch')
    verified = set()
    for entry in overlap['shards']:
        locator = entry['directory']
        if not entry['exceptions'] and entry['counts']=={'pass_overlap_screen':shard_examples[locator]['rows']}:
            verified.add(locator)
    quality_file = HERE/'release-quality.json'
    quality = read(quality_file)
    require(quality['backing']==fingerprint['digest'] and
            quality['example_receipt_sha256']==evidence[pin(HERE/'example-receipt.json')] and
            quality['primary_sha256']==evidence[pin(RELEASE/'primary-accepts.sqlite')],
            'quality receipt binding mismatch')
    for group, digest in quality['prepared'].items():
        require(evidence[pin(RELEASE/(group+'-prepared.json'))]==digest,'quality manifest mismatch')
    accepted = {entry['directory'] for entry in quality['shards']
                if set(entry['counts']) <= {'main','dyna'} and
                sum(entry['counts'].values())==shard_examples[entry['directory']]['rows']}
    prior_file = HERE/'prior-quality.json'
    prior = read(prior_file)
    require(prior['backing']==fingerprint['digest'] and
            prior['example_receipt_sha256']==quality['example_receipt_sha256'],'prior quality receipt mismatch')
    for path, digest in prior['manifests'].items():
        require(evidence[pin(ROOT/path)]==digest,'prior quality manifest mismatch')
    prior_dirs = set()
    for entry in prior['shards']:
        locator = entry['directory']
        require(locator not in accepted and locator not in prior_dirs and
                set(entry['counts']) <= {'instructions','legacy','faroese'} and
                sum(entry['counts'].values())==shard_examples[locator]['rows'],'prior quality extent mismatch')
        prior_dirs.add(locator)
    prior_keys = {key for row in spans if row['locator'] in prior_dirs
                  for key in [row['component'], *(p['component'] for p in row.get('parts',[]))]}
    accepted.update(prior_dirs)
    for action, verified_shards, evidence_file, reason, rationale in (
            ('benchmark',verified,overlap_file,'verified_final_overlap_screen',
             'Every physical occurrence is confined to verified native examples whose exact candidate IDs passed the final release overlap decision. This finding covers the release benchmark and inherited-instruction screen.'),
            ('quality',accepted,quality_file,'verified_native_quality_acceptance',
             'Every stored occurrence is confined to native targets matched to accepted review journals. Earlier selections were matched directly to reviewed conversation prefixes. Main campaign examples also match their primary acceptance index.')):
        screened, unscreened = set(), set()
        for row in spans:
            target = screened if row['locator'] in verified_shards else unscreened
            target.update([row['component'], *(p['component'] for p in row.get('parts',[]))])
        for key in sorted(screened - unscreened - {test_key}):
            action_id = key+'/'+action
            suffix = 'final-overlap' if action=='benchmark' else 'final-quality'
            reviews['findings'].append(dict(id=action_id+'/20261205-'+suffix,component=key,
                action=action,context={},disposition='permitted',reason=reason,
                evidence=(label(prior_file) if action=='quality' and key in prior_keys else label(evidence_file)),reviewer='DFM16 native example reconciliation',
                review_date='2026-12-05',supersedes=[action_id],conditions=[],notices=[],
                rationale=rationale))
    emit(out, profiles, components, spans, evidence, fingerprint, backing.dtype.str, cardref, reviews)


def findings_for(key, source, cardref):
    for action in ACTIONS:
        disposition, reason = 'unknown', source['review']
        ref, rationale = source['provenance'], 'The assembly evidence identifies stored material. A use-specific finding for this component is outstanding.'
        notices, conditions = [], []
        missing = {
            'lineage':'Identify the sources of retained messages, quotations, tool calls, results and targets.',
            'privacy':'Verify privacy review scope for these records and this use.',
            'consent':'Verify consent requirements or document the applicable alternative.',
            'benchmark':'Reconcile held-out examples and contamination controls for this physical extent.',
            'quality':'Check inclusion and quality holds against the retained source index.',
            'confidentiality':'Check the source access conditions and confidentiality restrictions.',
            'deletion':'Verify applicable deletion requests and propagation to this backing.',
            'teacher_transfer':'Identify teacher and service terms allowing source transfer.',
            'publish_weights':'Verify downstream data, teacher and model obligations for publishing weights.',
        }
        rationale = missing.get(action,rationale)
        if action == 'catalogue':
            verified = [r for r in source['repositories'] if source['revision'] and not r.startswith('local/')]
            if len(verified) == 1:
                disposition, reason = 'permitted', 'source_credit'
                rationale = 'Catalogue entry contains only the supplied dataset identifier and acquisition location.'
                notices = ['https://huggingface.co/datasets/'+verified[0]+'/tree/'+source['revision']]
        candidates = dict(source['cards'])
        if source.get('captured_license'):
            candidates[source['repositories'][0]] = dict(revision=source['revision'],card_status=200,
                license=source['captured_license'], evidence=source['local_card']+'#license')
        for repo, card in candidates.items():
            if not source['revision'] or source['revision'] != card.get('revision') or card.get('card_status') != 200 or card.get('local_fallback'):
                continue
            terms = card.get('license')
            if terms not in ('cc-by-4.0','cc-by-nc-4.0'):
                continue
            if action in ('redistribute_original','redistribute_rows','redistribute_tokens','modify','translate','rewrite'):
                ref = card.get('evidence') or cardref+'#'+repo
                disposition, reason = 'conditional', terms
                conditions = ['verified scope of licensor grant', 'preserve attribution, license and change notices']
                if terms == 'cc-by-nc-4.0':
                    conditions.append('noncommercial purpose verified')
                rationale = 'Repository-layer grant only. CC 4.0 sections 2(a) and 3(a) limit scope and set sharing conditions.'
                notices = [repo, terms, 'identify changes and retain supplied notices']
            if action in ('research_training','noncommercial_training','commercial_training'):
                ref = card.get('evidence') or cardref+'#'+repo
                disposition, reason = 'conditional', terms
                conditions = ['verified scope of licensor grant']
                if terms == 'cc-by-nc-4.0':
                    conditions.append('noncommercial purpose verified')
                rationale = 'CC 4.0 section 2(a) permits reproduction within the licensor grant and its purpose limits.'
            if action == 'commercial_training' and terms == 'cc-by-nc-4.0':
                ref = card.get('evidence') or cardref+'#'+repo
                disposition, reason = 'prohibited', terms
                rationale = 'Commercial use is outside the pinned repository grant.'
        context = {}
        for repo, card in source['cards'].items():
            attestations = card.get('attestations',{})
            if card.get('revision') != source['revision'] or not attestations:
                continue
            if action == 'benchmark' and 'exact_benchmark_and_dedup' in attestations:
                disposition, reason = 'conditional', 'publisher_exact_benchmark_screen'
                conditions = ['verify retained rows against inherited overlap exclusions']
                rationale = 'Publisher documents exact benchmark-question and cross-addition checks. Inherited overlap is handled during sampling; the full backing includes unsampled rows.'
                ref = card['card_url']+'#L'+str(attestations['exact_benchmark_and_dedup'])
            if action == 'quality' and 'native_targets_fit' in attestations:
                disposition, reason = 'conditional', 'publisher_native_target_check'
                conditions = ['verify retained row has no subsequent quality or quarantine hold']
                rationale = 'Publisher verified the full native target fits the template without truncation. Subsequent row-level hold status remains to be reconciled.'
                ref = card['card_url']+'#L'+str(attestations['native_targets_fit'])
            if action in ('distill','publish_weights','distribute_synthetic') and 'gemma_output_terms' in attestations:
                reason = 'gemma_output_terms_review'
                ref = card['card_url']+'#L'+str(attestations['gemma_output_terms'])
                rationale = 'Package explicitly carries Gemma generated-output conditions. Identify the teacher version and applicable downstream clause for this use.'
        origin = source['origins'] if isinstance(source.get('origins'),dict) else {}
        if 'tulu_label' in origin:
            ref = source['provenance']+'#'+origin['parent']+'/'+origin['tulu_label']
            if action=='research_training':
                context = {'actor':'DFM research institution','purpose':'scientific research','jurisdiction':'Denmark'}
                disposition,reason = 'permitted','matched_tulu_research_component'
                rationale = origin['basis']
            if action=='commercial_training' and origin['tulu_label'] in ('code_alpaca','gpt4_alpaca','lima'):
                disposition,reason = 'prohibited','noncommercial_upstream'
                rationale = origin['basis']+'. The reviewed grant limits this source to noncommercial use.'
            if action in ('commercial_training','research_training') and origin['tulu_label'] in ('oasst1','wizardlm'):
                disposition,reason = 'permitted','matched_tulu_permissive_grant'
                rationale = origin['basis']+' for the identified source component.'
        if origin.get('reservoir_evidence') and source['name']=='openbmb/UltraData-SFT-2605':
            if action in ('redistribute_original','redistribute_rows','redistribute_tokens'):
                ref = source['local_card']+'#License'
                if action=='redistribute_original':
                    disposition, reason = 'prohibited','unchanged_reposting_without_permission'
                    rationale = 'The publisher expressly prohibits direct unchanged redistribution without prior written permission.'
                else:
                    disposition, reason = 'conditional','repackaging_and_upstream_rights_review'
                    conditions = ['document publisher permission or an applicable grant for this repackaging',
                                  'resolve upstream terms for each retained query']
                    rationale = 'Publisher conditions on direct reposting and repackaging require specific review before redistributing reversible tokens or transformed rows.'
        if origin.get('reservoir_evidence') and source['name'].startswith('nvidia/') and action in ('research_training','commercial_training'):
            if source['local_card'] and 'this dataset is ready for commercial use' in (ROOT/source['local_card']).read_text().lower():
                ref = source['local_card']+'#Intended Usage'
                disposition, reason = 'conditional','publisher_post_training_grant'
                conditions = ['verify retained third-party components within publisher grant']
                rationale = 'The source card states commercial readiness and documents the intended post-training use.'
        if 'swe_subset' in origin and action in ('commercial_training','research_training','distill'):
            ref = source['local_card']+'#Intended Usage'
            disposition, reason = 'conditional', 'publisher_explicit_sft_distillation_grant'
            conditions = ['verify third-party issue, repository code and teacher terms for intended use']
            notices = ['NVIDIA Nemotron-SFT-SWE-v2, CC BY 4.0','retain applicable third-party license notices']
            rationale = 'NVIDIA expressly identifies commercial use, supervised fine-tuning and distillation. The source also identifies third-party code and issue inputs and additional licenses.'
        if 'factual_family' in origin and action == 'research_training':
            ref = factual_flan.REPORT+'#'+origin['factual_family']
            context = {'actor':'DFM research institution','purpose':'scientific research','jurisdiction':'Denmark'}
            disposition, reason = 'permitted', 'matched_factual_flan_research_review'
            rationale = origin['retained_expression']+'. '+origin['working_basis']+'. '+origin['caveat']
        if 'factual_family' in origin and origin['working_basis'].startswith('CC-BY') and action in (
                'redistribute_original','redistribute_rows','redistribute_tokens','modify','translate','rewrite'):
            disposition, reason = 'conditional', 'factual_flan_source_terms'
            ref = factual_flan.REGISTER+'#'+origin['factual_family']
            conditions = ['fulfill source attribution and modification notices','fulfill aggregate ODC-By notices']
            if 'SA' in origin['working_basis']:
                conditions.append('verify and fulfill share-alike scope for distributed adaptations')
            notices = [origin['upstream'], origin['working_basis'], 'Sapient cleaned collection, ODC-By']
            rationale = origin['retained_expression']+'. '+origin['caveat']
        if source['name'] in ('nemotron_swe_windowed','openmathinstruct2') and action == 'quality':
            disposition, reason = 'prohibited', 'superseded_conversion'
            ref = 'wiki/pages/dfm10-plan.md'
            rationale = 'Production replaced the defective conversion. The old prefix has zero admission under the inherited sampling policy.'
        if origin.get('acquisition')=='controlled agreement file' and origin.get('agreement') in ('DBC','Lex.dk'):
            if action in ('catalogue','redistribute_original'):
                ref = 'https://arxiv.org/html/2608.13517v1#S2'
                notices = [origin['agreement'], 'Agreement-supplied to DFM. Separate authorization from the data owner is required for access.']
                if action=='catalogue':
                    disposition, reason = 'permitted', 'public_source_credit'
                    rationale = 'The project report identifies this supplier and acquisition route publicly. The catalogue may credit the supplier and describe agreement-based access.'
                else:
                    disposition, reason = 'prohibited', 'original_documents_nonpublic'
                    rationale = 'The project report expressly restricts public sharing of the agreement-supplied source documents. Derived rows and token representations have separate findings.'
        if source['name'] in ('dbc','dbc_repaired','lexdk') and action in ('research_training','publish_weights'):
            ref = source['origins']['register']+'#'+source['origins']['agreement']
            disposition, reason = 'conditional', 'institution_agreement'
            context = {'actor':'DFM research institution'}
            conditions = ['verify agreement covers this acquisition and acting institution']
            rationale = 'Project owner confirmed a DFM training and model release agreement. Exact acquisition and actor scope require verification.'
        if source['name'] == 'no_robots':
            ref = source['local_card'] + '#Licensing Information'
            if action == 'commercial_training':
                disposition, reason = 'prohibited', 'cc_by_nc_4_0'
                rationale = 'The captured grant is limited to noncommercial uses. The commercial profiles rely on permission available to recipients.'
            elif action == 'noncommercial_training':
                disposition, reason = 'conditional', 'cc_by_nc_4_0'
                rationale = 'Use under the captured grant requires a noncommercial purpose.'
                conditions = ['noncommercial purpose verified']
            elif action == 'catalogue':
                ref = cardref + '#HuggingFaceH4/no_robots'
        if source['review'] == 'pending redistribution terms' and action in (
                'redistribute_original','redistribute_rows','redistribute_tokens','distribute_synthetic'):
            ref = label(RELEASE/'prefix-verification.json')+'#pending_terms'
            reason = 'faroese_redistribution_hold'
            rationale = 'The release receipt stages this package pending confirmation of redistribution rights.'
        if source['review']=='retained QuALITY article':
            notices = [source['name'],str(origin['author']),str(origin['url']),str(origin['terms'])]
            if action=='lineage':
                disposition,reason = 'permitted','matched_author_article'
                rationale = 'The full passage, question and ordered options match the authors’ training archive after whitespace normalization.'
            elif action in ('commercial_training','research_training','redistribute_rows','redistribute_tokens','modify'):
                if origin['source'].startswith('misc-') and 'CC BY 4.0' in origin['terms']:
                    disposition,reason = 'conditional','author_identified_cc_by_article'
                    conditions = ['verify article grant scope and fulfill applicable attribution and modification notices']
                    rationale = 'The authors identify this article as CC BY 4.0 and provide source-specific attribution.'
                elif origin['source']=='Gutenberg':
                    reason = 'gutenberg_jurisdiction_review'
                    rationale = 'The article notice calls for checking rights outside the United States. The proposed use requires a jurisdiction-specific determination.'
                else:
                    reason = 'article_specific_collection_terms'
                    rationale = 'The authors identify a separate article license. Reconcile its terms with the intended use.'
            if origin['source']=='Slate' and action in ('commercial_training','research_training',
                    'modify','redistribute_rows','redistribute_tokens','deletion'):
                ref = 'legal/dfm16/quality-slate-terms.json'
                disposition,reason = 'conditional','oanc_end_user_terms'
                if action=='deletion':
                    conditions = ['verify project activity and erase or protect active files during inactivity','reconcile applicable deletion requests']
                    rationale = 'Section 3(b) requires erasure from active files or other protection when the research project becomes inactive.'
                elif action in ('research_training','commercial_training'):
                    conditions = ['verify end-user agreement scope for the research project and maintain professional-care safeguards']
                    rationale = 'The license includes researchers in commercial and academic institutions and grants worldwide use subject to its end-user terms.'
                else:
                    conditions = ['supply readable OANC agreement, inclusion and copyright notices and author and publisher credits',
                                  'identify source, modifier and date for transparent modifications; obtain prior written permission for substantive modifications',
                                  'avoid implied endorsement']
                    rationale = 'Section 2 distinguishes unchanged copies, transparent changes and changes to semantic content. Redistribution depends on the applicable class.'
        if source['name']=='emozilla/quality' and action in ('quality','lineage'):
            ref = 'legal/dfm16/quality-articles.json'
            if action=='quality':
                disposition,reason = 'prohibited','incorrect_gold_option'
                rationale = 'All retained responses select the wrong option. The pinned source label is zero-based, but the original converter subtracted one.'
            else:
                disposition,reason = 'permitted','matched_author_question'
                rationale = 'The article, question and ordered options match the authors’ row, and every stored conversion is linked to its original article.'
        if source['review']=='CommitPack original code' or source['name']=='bigcode/commitpackft':
            if action=='lineage':
                disposition,reason = 'permitted','matched_commit_and_repository'
                ref = 'legal/dfm16/commitpack-lineage.json'
                rationale = 'The retained instruction and response match the pinned original and updated file content. The source file and row recover the commit, repository names and license label.'
        if source['review']=='CommitPack original code' and action in (
                'research_training','commercial_training','noncommercial_training','modify',
                'redistribute_original','redistribute_rows','redistribute_tokens'):
            terms = origin['repository_license']
            notices = ['Original repository license: '+terms,'Recover repository attribution from the original commit.']
            if terms=='unknown':
                reason = 'unknown_original_code_license'
                rationale = 'The original repository license is unresolved. The collection-level MIT metadata cannot supply a grant for this file.'
            else:
                disposition,reason = 'conditional','original_repository_license'
                conditions = ['verify license scope for both file versions and retain applicable copyright and license notices']
                if action.startswith('redistribute') and terms in ('agpl-3.0','lgpl-2.1','mpl-2.0','epl-1.0'):
                    conditions.append('fulfill applicable source availability and copyleft conditions')
                rationale = 'The original code license is recorded on the verified commit row. Both versions appear in the training example, and the repository label requires file-level scope verification.'
        if source['review']=='retained graph sources':
            terms = origin['licenses']
            ref = source['provenance']
            notices = [*origin['sources'], *terms]
            if action=='lineage':
                disposition,reason = 'permitted','row_graph_sources_recovered'
                rationale = 'The native messages match the source row with its graph inputs, license set and generator identifier.'
                if 'UNSPECIFIED' in origin['sources']:
                    disposition,reason = 'unknown','unidentified_graph_contributor'
                    rationale = 'The stored example is linked to its graph record, but that record leaves a contributor unnamed.'
            elif action in ('commercial_training','research_training','noncommercial_training','redistribute_rows','redistribute_tokens','modify'):
                reason = 'graph_source_terms'
                if action=='commercial_training' and any('BY-NC' in term for term in terms):
                    disposition = 'prohibited'
                    rationale = 'The recorded source license set contains a noncommercial grant. The commercial recipient profile has no alternative permission.'
                elif 'UNSPECIFIED' in terms or 'UNSPECIFIED' in origin['sources']:
                    rationale = 'The graph row has an unspecified source or license. Verify the grant covering the retained expression.'
                else:
                    disposition = 'conditional'
                    conditions = ['verify grant scope and fulfill applicable graph attribution, license and share-alike terms']
                    rationale = 'The identified graph licenses govern their respective contributions. The wrapper and generator have separate rights findings.'
                if disposition!='prohibited' and 'UNSPECIFIED' in terms and 'LINCS L1000' in origin['sources']:
                    ref = 'legal/dfm16/hetionet-source-terms.json#LINCS L1000'
                    disposition,reason = 'unknown','lincs_acquisition_route_unresolved'
                    rationale = 'The Hetionet licensing table links an archived LINCS policy. It distinguishes public GEO production data from older restricted data files. Verify the phase and acquisition route for the retained graph contribution.'
                elif disposition!='prohibited' and 'UNSPECIFIED' in terms and any(
                        name in origin['sources'] for name in ('Bgee','ERC','STARGEO')):
                    ref = 'legal/dfm16/hetionet-source-terms.json'
                    disposition,reason = 'unknown','historical_graph_grant_missing'
                    rationale = 'The historical integrator table records no identified license for a named source among Bgee, Evolutionary Rate Covariation and STARGEO. The retained row has an unspecified license. A grant covering that acquisition remains outstanding.'
        if source['name']=='schneiderkamplab/synth-kg-text-hetionet' and action=='lineage':
            disposition,reason = 'permitted','row_graph_sources_recovered'
            ref = 'legal/dfm16/hetionet-lineage.json'
            rationale = 'Every stored target matches its acquired message pair, with row-level graph sources, license metadata and the publisher-supplied teacher identifier.'
        if source['review']=='sampler length exclusion':
            if action=='quality':
                disposition,reason = 'prohibited','first_wave_length_ineligible'
                rationale = 'The first-wave sampler excluded the native index under its combined length and positive-response rule.'
            else:
                disposition,reason = 'not_applicable','length_annotation_only'
                rationale = 'The annotation records a native length exclusion. Content rights follow the source component.'
        if source['name']=='qiaojin/PubMedQA' and action=='lineage':
            disposition,reason = 'permitted','matched_pubmed_abstract'
            ref = 'legal/dfm16/pubmedqa-lineage.json'
            rationale = 'Replaying the pinned conversion reproduced every retained prompt and target. The physical range index links each example to its original PMID.'
        if source['name']=='qiaojin/PubMedQA' and action in (
                'research_training','noncommercial_training','commercial_training','modify',
                'redistribute_original','redistribute_rows','redistribute_tokens','teacher_transfer'):
            disposition,reason = 'unknown','article_rights_unresolved'
            ref = 'https://www.nlm.nih.gov/databases/download.html'
            rationale = 'The retained inputs reproduce abstract text. NLM identifies potential author or publisher rights. The collection MIT label supplies no PMID-specific grant for those abstracts.'
        if source['review'] in ('NIv2 matched benchmark','NIv2 matched noncommercial'):
            if source['review']=='NIv2 matched benchmark' and action=='benchmark':
                disposition,reason = 'prohibited','ni_scored_example'
                rationale = 'The native input and answer match one of the first 100 upstream instances from an author-designated test task.'
            elif source['review']=='NIv2 matched noncommercial' and action=='commercial_training':
                disposition,reason = 'prohibited','ni_noncommercial_instance_license'
                ref = origin['source_url']
                notices = origin['instance_license']
                rationale = 'The native input and answer match an original instance. The upstream task lists only a noncommercial license for its instances.'
            else:
                disposition,reason = 'not_applicable','instance_annotation_only'
                rationale = 'The annotation records this instance-specific finding. Other use decisions follow the source.'
        if source['review']=='AM distilled research-only terms':
            ref = origin['card_url']
            if action=='commercial_training':
                disposition,reason = 'prohibited','am_distilled_commercial_use_prohibited'
                rationale = 'The publisher expressly prohibits commercial use of the distilled data. The retained query matches only that edition.'
            else:
                disposition,reason = 'not_applicable','commercial_restriction_annotation'
                rationale = 'This record establishes the publisher restriction on commercial use. Other rights require independent review.'
        if source['review']=='verified noncommercial UltraData query':
            if action=='commercial_training':
                disposition,reason = 'prohibited','verified_noncommercial_query'
                rationale = 'The retained question matches a '+origin['publisher']+' edition licensed CC BY-NC 4.0. UltraData requires compliance with upstream query licenses.'
            else:
                disposition,reason = 'not_applicable','commercial_restriction_annotation'
                rationale = 'This finding records the restriction on commercial use. Other rights require independent review.'
        if source['review']=='QuAIL publisher noncommercial license':
            ref = f"{origin['repository']}/blob/{origin['commit']}/{origin['license_file']}"
            if action=='commercial_training':
                disposition,reason = 'prohibited','quail_noncommercial_license'
                rationale = 'The publisher licenses its QuAIL dataset contributions under CC BY-NC-SA 4.0.'
            else:
                disposition,reason = 'not_applicable','commercial_restriction_annotation'
                rationale = 'This finding records the publisher restriction on commercial use. Other rights require independent review.'
        if source['review']=='SciQ publisher noncommercial license':
            ref = origin['archive_url']
            if action=='commercial_training':
                disposition,reason = 'prohibited','sciq_noncommercial_license'
                rationale = 'The SciQ archive includes a CC BY-NC 3.0 Unported license for the dataset.'
            else:
                disposition,reason = 'not_applicable','commercial_restriction_annotation'
                rationale = 'This finding records the restriction on commercial use. Other rights require independent review.'
        if source['review'] in ('matched Multi-News agreement','matched Newsroom agreement'):
            agreement_name = 'newsroom' if source['review']=='matched Newsroom agreement' else 'multinews'
            ref = origin['terms_url']
            if action=='commercial_training':
                disposition,reason = 'prohibited',agreement_name+'_noncommercial_research_education'
                rationale = 'The publisher limits dataset use to noncommercial research and education.'
            elif action in ('research_training','noncommercial_training','access'):
                disposition,reason = 'conditional',agreement_name+'_agreement_scope'
                conditions = ['verify licensee authority and noncommercial research or education purpose','verify applicable third-party content rights']
                rationale = 'The usage agreement limits purpose and grants no independent intellectual-property rights in the material.'
            elif action in ('redistribute_original','redistribute_rows','redistribute_tokens','modify','translate','rewrite','teacher_transfer'):
                disposition,reason = 'unknown',agreement_name+'_third_party_rights'
                rationale = 'The dataset agreement extends no intellectual-property rights. The retained news articles and summaries require applicable authority for this use.'
            elif action=='deletion':
                disposition,reason = 'conditional',agreement_name+'_termination'
                conditions = ['reconcile any termination or breach and required destruction of copies or portions','reconcile applicable deletion requests']
                rationale = 'The publisher requires use and distribution to cease and copies or portions to be destroyed on breach.'
            else:
                disposition,reason = 'not_applicable','source_terms_annotation'
                rationale = 'This annotation records the '+source['name']+'. Other controls follow the source.' if agreement_name=='newsroom' else 'This annotation records the Multi-News agreement. Other controls follow the source.'
        if source['review']=='Multi-News held-out summary':
            if action=='benchmark':
                disposition,reason = 'prohibited','multinews_validation_or_test'
                rationale = 'The native target contains verified text from a publisher validation or test summary and the input contains an original source article passage.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This annotation records the publisher split. Other controls follow the source.'
        if source['review']=='verified Terminal SWE benchmark statement':
            if action=='benchmark':
                disposition,reason = 'prohibited','terminal_swe_benchmark_statement'
                rationale = 'The stored first user turn contains a complete issue statement from '+origin['benchmark']+'.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies published benchmark issue text.'
        if source['review']=='verified missing required answer':
            if action=='quality':
                disposition,reason = 'prohibited','missing_required_answer'
                rationale = 'The task requires an answer and the complete stored response contains only turn framing.'
            else:
                disposition,reason = 'not_applicable','quality_annotation_only'
                rationale = 'This finding records a missing training target. Content-use decisions follow the source.'
        if source['review']=='verified Gigaword negative label':
            if action=='quality':
                disposition,reason = 'prohibited','gigaword_genuine_pair_labelled_negative'
                rationale = 'The stored negative answer contradicts the task definition for the publisher-paired article and headline.'
            else:
                disposition,reason = 'not_applicable','quality_annotation_only'
                rationale = 'This finding records the quality of the stored target.'
        if source['review']=='verified QuaRel reversed answer':
            if action=='quality':
                disposition,reason = 'prohibited','quarel_reversed_world_answer'
                rationale = 'An active or demonstration answer indexes the world literals and reproduces the written option opposite the publisher answer index.'
            else:
                disposition,reason = 'not_applicable','quality_annotation_only'
                rationale = 'This finding identifies an incorrect training target. Other decisions follow the source.'
        if source['review']=='verified embedded evaluation problem':
            if action=='benchmark':
                disposition,reason = 'prohibited','embedded_evaluation_problem'
                if origin.get('field')=='first sentence':
                    rationale = 'The instruction contains the complete newswire first sentence from a verified Gigaword evaluation input.'
                elif origin.get('field')=='paired article and headline':
                    rationale = 'The stored example contains a complete article and paired headline appearing in Gigaword development or test data.'
                elif origin.get('field')=='whitespace-equivalent first turn':
                    rationale = 'The complete stored user question matches a MATH test problem after whitespace normalization.'
                elif origin.get('field')=='assistant':
                    rationale = 'The decoded physical example contains a complete held-out math statement in assistant content or reasoning.'
                else:
                    rationale = 'A user message preceding this target contains the complete verbatim '+origin['benchmark']+' problem.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies published evaluation problem text.'
        if source['review']=='verified MATH test question':
            if action=='benchmark':
                disposition,reason = 'prohibited','hendrycks_math_test_question'
                rationale = 'The retained prompt contains a complete, verbatim problem from the MATH test split.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies held-out MATH question text.'
        if source['review']=='verified SciQ benchmark overlap':
            if action=='benchmark':
                disposition,reason = 'prohibited','sciq_shared_direct_answer'
                rationale = 'The native closed-book task reproduces a development or test question and answer also present in training.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies held-out SciQ question and answer text.'
        if source['review']=='verified WikiQA benchmark overlap':
            if action=='benchmark':
                disposition,reason = 'prohibited','wikiqa_heldout_passage_and_topic'
                rationale = 'A stored task reproduces a publisher development or test passage and its topic, also present in training.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies held-out WikiQA task text in an example.'
        if source['review']=='verified DBpedia benchmark overlap':
            if action=='benchmark':
                disposition,reason = 'prohibited','dbpedia_test_abstract_and_label'
                rationale = 'The complete stored classification task reproduces a publisher test abstract and class label, also present in the training split.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies verified benchmark text overlap. The original source split remains indeterminate.'
        if source['review']=='verified DuoRC held-out QA':
            if action=='benchmark':
                disposition,reason = 'prohibited','duorc_heldout_question_answer'
                rationale = 'The active prompt reproduces a publisher development or test question and answer for the identified movie.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies held-out DuoRC question and answer text.'
        if source['review']=='verified DuoRC CMU passage':
            if action in ('redistribute_original','redistribute_rows','redistribute_tokens','modify','translate','rewrite'):
                disposition,reason = 'conditional','cmu_plot_cc_by_sa_3_us'
                conditions = ['verify grant scope for retained text','credit applicable authors and source, preserve license and change notices',
                              'verify and fulfill share-alike requirements for distributed adaptations']
                notices = [origin['source'],origin['grant'],'Wikipedia article and contributor history via the DuoRC publisher-row index']
                rationale = 'The retained response passage matches the CMU plot for the same Wikipedia article ID.'
            else:
                disposition,reason = 'not_applicable','source_terms_annotation'
                rationale = 'This record adds CMU plot attribution and adaptation conditions.'
        if source['review']=='verified DuoRC IMDb redistribution terms':
            if action in ('redistribute_original','redistribute_rows','redistribute_tokens'):
                disposition,reason = 'prohibited','duorc_imdb_public_redistribution'
                ref = origin['sources'][0]
                rationale = 'The public IMDb data terms do not authorize redistributing these plot summaries. Separate redistribution permission is required.'
            else:
                disposition,reason = 'not_applicable','source_terms_annotation'
                rationale = 'This assessment covers public redistribution of verified IMDb response text.'
        if source['review']=='verified WikiBio article terms':
            if action in ('redistribute_original','redistribute_rows','redistribute_tokens','modify','translate','rewrite'):
                disposition,reason = 'conditional','wikibio_cc_by_sa_3_unported'
                ref = 'legal/dfm16/wikibio-legalcode.json'
                conditions = ['credit the article contributors using the matched page history, source and license',
                              'retain supplied notices and identify modifications','verify and fulfill share-alike requirements for distributed adaptations']
                notices = [origin['terms'],'https://creativecommons.org/licenses/by-sa/3.0/','article history via the WikiBio page-ID range index']
                rationale = 'The archived operative text matches the Unported license through section 8. The publisher supplies article-history links for contributor attribution.'
            else:
                disposition,reason = 'not_applicable','source_terms_annotation'
                rationale = 'This record adds article-specific attribution and adaptation conditions. Other controls follow the source.'
        if source['review']=='verified QASC generated development question':
            if action=='benchmark':
                disposition,reason = 'prohibited','qasc_generated_development_question'
                rationale = 'The development question follows its original combined fact in an active response or a demonstration answer.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies held-out benchmark content in an answer.'
        if source['review']=='verified parliamentary contact candidates':
            if action=='privacy':
                disposition,reason = 'unknown','folketing_contact_context_review'
                rationale = 'Decoded text contains a residual email-shaped string. Review the context and contact type before release.'
            else:
                disposition,reason = 'not_applicable','privacy_annotation_only'
                rationale = 'This record concerns a retained contact pattern in a prompt or response.'
        if source['review']=='verified EUbookshop bilingual imprint':
            if action in ('redistribute_original','redistribute_rows','redistribute_tokens'):
                context = {'purpose':'download, modify and commercially train'}
                disposition,reason = 'prohibited','eubookshop_commercial_reproduction_exception'
                rationale = 'Both publication imprints expressly except commercial reproduction. The candidate would distribute retained publication text for downstream commercial copying.'
                notices = [origin['notices']]
            else:
                disposition,reason = 'not_applicable','publication_reproduction_annotation'
                rationale = 'This finding records the publication-specific condition on reproducing the text.'
        if source['review']=='verified OPUS noncommercial release':
            if action=='commercial_training':
                disposition,reason = 'prohibited','opus_noncommercial_release'
                rationale = 'The exact numbered release distributes these translations under CC BY-NC 4.0.'
            elif action in ('redistribute_original','redistribute_rows','redistribute_tokens','modify','translate','rewrite'):
                disposition,reason = 'conditional','opus_noncommercial_attribution'
                conditions = ['verify noncommercial purpose, credit original providers and OPUS, retain license and change notices']
                rationale = 'The release notice limits use to noncommercial purposes and requires attribution.'
            else:
                disposition,reason = 'not_applicable','source_terms_annotation'
                rationale = 'This record concerns the numbered release license.'
            if disposition in ('prohibited','conditional'):
                notices = [origin['source'],origin['license'],origin['notices']]
        if source['review']=='verified ELRC compilation attribution':
            if action in ('redistribute_original','redistribute_rows','redistribute_tokens','modify','translate','rewrite'):
                disposition,reason = 'conditional','elrc_numbered_compilation_attribution'
                conditions = ['retain source, deposit and OPUS credits, license, supplied notices and change information']
                if '-SA-' in origin['license']:
                    conditions.append('apply the share-alike requirements of '+origin['license']+' to distributed adaptations')
                notices = [origin['notice'],origin['deposit'],origin['archive'],*origin['urls'],*origin['credit']]
                rationale = 'The matched Danish-English numbered release and its ELRC deposit identify '+origin['license']+' for the compilation.'
            else:
                disposition,reason = 'not_applicable','source_terms_annotation'
                rationale = 'This record concerns the matched compilation and its attribution conditions.'
        if source['review']=='verified dated DGT database notice':
            if action in ('redistribute_original','redistribute_rows','redistribute_tokens','modify','translate','rewrite'):
                disposition,reason = 'conditional','dgt_database_reuse_notice'
                conditions = ['credit European Commission ownership, identify the source website and dated distribution, and describe modifications accurately']
                notices = [origin['source'],origin['notice']]
                rationale = 'The Commission Conditions for Use cover the DGT-TM database and its structured elements. The scope notice records the matched source volume and applicable terms.'
            else:
                disposition,reason = 'not_applicable','source_terms_annotation'
                rationale = 'This record concerns reuse of the dated DGT-TM database distributions.'
        if source['review']=='verified numbered EMEA compilation notice':
            if action in ('redistribute_original','redistribute_rows','redistribute_tokens','modify','translate','rewrite'):
                disposition,reason = 'conditional','emea_numbered_compilation_cc_by_4'
                conditions = ['retain the EMEA numbered compilation attribution, provider and license links, and change notices']
                notices = [origin['notice'],origin['license'],origin['provider']]
                rationale = 'The numbered Danish-English release and resource catalogue identify CC BY 4.0 for the compilation.'
            else:
                disposition,reason = 'not_applicable','source_terms_annotation'
                rationale = 'This record concerns the numbered compilation and its attribution conditions.'
        if source['review']=='verified NTEU compilation grant':
            if action in ('redistribute_original','redistribute_rows','redistribute_tokens','modify','translate','rewrite'):
                disposition,reason = 'conditional','nteu_compilation_cc_by_sa_4'
                conditions = ['credit the compilation, original providers and OPUS and retain source and modification notices',
                              'verify underlying contributions and apply share-alike terms when distributing adaptations']
                notices = [origin['catalogue'],origin['release'],origin['notice'],origin['license'],
                           'Jörg Tiedemann, Parallel Data, Tools and Interfaces in OPUS, LREC 2012']
                rationale = 'The matched NTEU v1 Danish-English release and Danish resource catalogue identify CC BY-SA 4.0 for the compilation.'
            else:
                disposition,reason = 'not_applicable','source_terms_annotation'
                rationale = 'This record concerns the NTEU compilation grant and its attribution conditions.'
        if source['review']=='verified Europarl bilingual test text':
            if action=='benchmark':
                disposition,reason = 'prohibited','europarl_common_test_bilingual_text'
                rationale = 'Both sides of the stored alignment match published benchmark text. Comparison: '+origin['comparison']+'.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record concerns overlap with a released evaluation set.'
        if source['review']=='verified mathematics evaluation pair':
            if action=='benchmark':
                disposition,reason = 'prohibited','dmmath_official_evaluation_pair'
                rationale = 'The decoded training question and answer exactly match a row in the official evaluation archive.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies an exact cross-split benchmark match.'
        if source['review']=='verified DuoRC held-out NI plot':
            if action=='benchmark':
                disposition,reason = 'prohibited','duorc_heldout_plot'
                rationale = 'A complete Natural Instructions input matches a held-out source, and the stored prompt contains a complete publisher plot absent from all training plots.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies held-out benchmark material.'
        if source['review']=='verified QuaRel held-out NI question':
            if action=='benchmark':
                disposition,reason = 'prohibited','quarel_heldout_question'
                rationale = 'A complete Natural Instructions input in the stored prompt traces exclusively to a published QuaRel development or test question.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies held-out benchmark material.'
        if source['review']=='verified AdversarialQA development in NI':
            if action=='benchmark':
                disposition,reason = 'prohibited','adversarialqa_development_question'
                rationale = 'The stored prompt contains a complete development question and passage as an active task or demonstration. The complete passage is absent from training.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies held-out benchmark material.'
        if source['review']=='verified QASC development in NI':
            if action=='benchmark':
                disposition,reason = 'prohibited','qasc_development_question'
                rationale = 'The prompt contains a QASC development question with its complete options or combined fact, confirmed against a source-linked Natural Instructions input.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies held-out benchmark content in the prompt.'
        if source['review']=='verified Quoref development in NI':
            if action=='benchmark':
                disposition,reason = 'prohibited','quoref_development_passage'
                rationale = 'The decoded prompt contains a complete Quoref development passage absent from the source training passages.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This evidence identifies a held-out passage in the stored prompt.'
        if source['review']=='verified NI WikiHop validation':
            if action=='benchmark':
                disposition,reason = 'prohibited','wikihop_validation_input'
                rationale = 'The decoded prompt contains the complete WikiHop validation context, subject, relation and options. The full input is absent from the source training split.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies held-out WikiHop text in an active task or demonstration.'
        if source['review']=='verified AdversarialQA publisher grant':
            if action in ('redistribute_original','redistribute_rows','redistribute_tokens','modify','translate','rewrite'):
                disposition,reason = 'conditional','adversarialqa_publisher_cc_by_sa_3'
                conditions = ['credit AdversarialQA and the SQuAD passage collection and include applicable article contributor credits',
                              'retain source license and change notices and verify share-alike terms for distributed adaptations']
                notices = [', '.join(origin['authors']),origin['source'],origin['license'],origin['passage_collection']['source'],
                           origin['passage_collection']['license'],origin['article_register']]
                rationale = 'The publisher licenses the AdversarialQA collection under CC BY-SA 3.0. The archive incorporates SQuAD v1.1 passages from English Wikipedia.'
            else:
                disposition,reason = 'not_applicable','source_terms_annotation'
                rationale = 'This record concerns the publisher collection grant and its adaptation conditions.'
        if source['review']=='verified WikiHop publisher grant':
            if action in ('redistribute_original','redistribute_rows','redistribute_tokens','modify','translate','rewrite'):
                disposition,reason = 'conditional','wikihop_publisher_cc_by_sa_3'
                conditions = ['credit WikiHop and applicable article contributors, preserve license and change notices',
                              'verify third-party passage rights and share-alike scope for distributed adaptations']
                notices = ['QAngaroo WikiHop: Johannes Welbl, Pontus Stenetorp and Sebastian Riedel',origin['publisher'],origin['grant']]
                rationale = 'The publisher archive licenses its contributions under CC BY-SA 3.0. All matched FLAN examples derive from its training split.'
            else:
                disposition,reason = 'not_applicable','source_terms_annotation'
                rationale = 'This record adds the publisher collection terms. Independent controls follow the source.'
        if source['review']=='verified CMU movie summary':
            if action in ('redistribute_original','redistribute_rows','redistribute_tokens','modify','translate','rewrite'):
                disposition,reason = 'conditional','cmu_plot_cc_by_sa_3_us'
                conditions = ['verify grant scope for retained text','credit applicable authors and source, preserve license and change notices',
                              'verify and fulfill share-alike requirements for distributed adaptations']
                notices = [origin['title'],'https://en.wikipedia.org/?curid='+origin['page_id'],origin['source'],origin['grant']]
                rationale = 'The matched CMU plot summary carries the collection’s CC BY-SA 3.0 United States grant. Distribution depends on attribution and the terms for adaptations.'
            else:
                disposition,reason = 'not_applicable','source_terms_annotation'
                rationale = 'This record adds plot-summary attribution and adaptation conditions. Other use decisions follow the source.'
        if source['review']=='matched SuperGLUE validation':
            if action=='benchmark':
                disposition,reason = 'prohibited','superglue_multirc_validation'
                rationale = 'The retained example contains a validation passage and question together with a correct answer or the gold label for its candidate answer.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This record identifies validation data. Other controls follow the source.'
        if source['review']=='verified MultiRC source':
            if action=='commercial_training':
                disposition,reason = 'prohibited','multirc_academic_research_license'
                rationale = 'The publisher directs dataset users to the CCG agreement. Section 1 reserves commercial use for a separate license.'
            elif action in ('research_training','noncommercial_training','redistribute_rows','redistribute_tokens','modify'):
                disposition,reason = 'conditional','multirc_scope_and_conditions'
                conditions = ['verify licensee and academic or research purpose','verify applicable third-party passage rights']
                if action.startswith('redistribute'):
                    conditions.append('verify permitted derivative and binary-only scope, university notification, recipient restrictions and notices')
                rationale = 'Sections 1A–C limit purposes and derivative distribution. Third-party source passages require their own scope review.'
            else:
                disposition,reason = 'not_applicable','source_terms_annotation'
                rationale = 'This annotation records the MultiRC agreement. Other controls follow the source.'
        if source['review']=='verified PubMedQA noncommercial terms':
            if action=='commercial_training':
                disposition,reason = 'prohibited','article_noncommercial_license'
                ref = origin['article']
                notices = [origin['license_url']]
                rationale = 'Retained abstract passages match this publisher XML. Its article-specific Creative Commons grant limits use to noncommercial purposes.'
            else:
                disposition,reason = 'not_applicable','restriction_annotation_only'
                rationale = 'This annotation records the verified commercial-use restriction. Other use decisions follow the source.'
        if source['review']=='author-designated PubMedQA test example':
            if action=='benchmark':
                disposition,reason = 'prohibited','author_designated_test_set'
                rationale = 'The PMID and retained target match the authors’ pinned test-answer file.'
            else:
                disposition,reason = 'not_applicable','benchmark_annotation_only'
                rationale = 'This annotation records the test designation. Content-use decisions follow the source.'
        if source['review'] == 'normalized question match' and action != 'benchmark':
            disposition, reason = 'not_applicable', 'benchmark_annotation_only'
            rationale = 'This record marks an overlap finding on the existing source prompt. The source component carries all content-use decisions.'
        yield dict(id=key+'/'+action, component=key, action=action, context=context, disposition=disposition,
                   evidence=ref, reason=reason, rationale=rationale, notices=notices, conditions=conditions,
                   reviewer='DFM16 automated evidence inventory', review_date='2026-12-05')


def emit(out, profiles, components, spans, evidence, fingerprint, dtype, cardref, reviews):
    ledger = [f for k,c in sorted(components.items()) for f in findings_for(k,c,cardref)]
    ledger.extend(reviews['findings'])
    known = {f['id'] for f in ledger}
    require(len(known) == len(ledger), 'duplicate decision id')
    by_id = {f['id']:f for f in ledger}
    for f in ledger:
        for old in f.get('supersedes', []):
            require(old in known and old != f['id'], 'invalid supersession')
            require((f['component'], f['action']) == (by_id[old]['component'], by_id[old]['action']), 'superseding unrelated decision')
    findings = defaultdict(list)
    for f in ledger:
        findings[f['component'], f['action']].append(f)
    revision = hashlib.sha256(compact(evidence).encode()).hexdigest()
    binding = dict(backing=fingerprint['digest'], evidence_revision=revision)
    write_rows(out/'components.jsonl.gz', (dict(id=k, **c) for k,c in sorted(components.items())))
    write_rows(out/'decisions.jsonl.gz', ledger)

    totals = {}
    report = []
    sizes = Counter()
    groups = {}
    for s in spans:
        owners = tuple(sorted({p['component'] for p in s.get('parts', [])} - {s['component']}))
        group = s['component'] if not owners else s['component']+'+'+'+'.join(owners)
        groups[group] = [s['component'], *owners]
        s['decision_group'] = group
        sizes[group] += s['end']-s['start']
    write_rows(out/'ranges.jsonl.gz', spans)
    for name,p in profiles.items():
        by_owner, count = {}, Counter(include=0, exclude=0, hold=0)
        for k, members in groups.items():
            c = components[members[0]]
            required = members[:1] if p['actions'] == ['catalogue'] else members
            disposition, reasons, decisions, notices = evaluate(required, p, findings)
            by_owner[k] = dict(component=k, disposition=disposition, reasons=reasons,
                               decisions=decisions, notices=notices)
            count[disposition] += sizes[k]
            report.append((name,c['name'],k,disposition,sizes[k],' | '.join(reasons)))
        require(sum(count.values()) == TOTAL, 'profile totals')
        write_rows(out/(name+'.jsonl.gz'), (
            [dict(**binding, profile=name, profile_definition=p)] +
            [dict(record='decision', **v) for v in by_owner.values()] +
            [dict(record='range', start=s['start'], end=s['end'], component=s['decision_group'])
             for s in spans]))
        totals[name] = dict(count)
    with (out/'source-inventory.tsv').open('w') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(('profile','source','component','disposition','stored_tokens','restricting_actions_and_reasons'))
        w.writerows(sorted(report, key=lambda x:(x[0],-x[4],x[1],x[2])))
    unresolved_revision = sum(sizes[g] for g,m in groups.items() if not components[m[0]]['revision'])
    report_lines = ['# DFM16 physical rights inventory', '',
                    f'Backing digest `{binding["backing"]}`. Evidence revision `{revision}`.', '',
                    '| Profile | Include | Exclude | Hold |', '|---|---:|---:|---:|']
    for name,c in totals.items():
        report_lines.append(f"| {name} | {c['include']:,} | {c['exclude']:,} | {c['hold']:,} |")
    report_lines += ['',f'{len(spans):,} physical intervals cover {TOTAL:,} tokens. '
                     f'{unresolved_revision:,} tokens have an unresolved physical source revision.',
                     '', '## Largest outstanding source reviews', '',
                     'Stored tokens held by the candidate OpenDFM16 profile, grouped by source. '
                     'Volumes show the maximum affected by completing all outstanding checks for each source.', '',
                     '| Source | Held tokens | Evidence needed |','|---|---:|---|']
    held, blockers = Counter(), defaultdict(set)
    for name,source,k,state,n,_ in report:
        if name == 'opendfm16-candidate' and state == 'hold':
            held[source] += n
            blockers[source].add(components[groups[k][0]]['review'])
    for source,n in held.most_common(20):
        report_lines.append(f"| {source} | {n:,} | {', '.join(sorted(blockers[source]))} |")
    report_lines += ['', 'The source inventory TSV lists every component and restricting action. '
                     'The catalogue counts credit and acquisition records. Its counts do not grant content rights.', '']
    (out/'report.md').write_text('\n'.join(report_lines))
    receipt = dict(unresolved_source_revision_tokens=unresolved_revision, **binding, file_fingerprint=fingerprint, dtype=dtype, tokens=TOTAL,
                   ranges=len(spans), components=len(components), totals=totals, evidence=evidence,
                   artifacts={p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='receipt.json'})
    (out/'receipt.json').write_text(json.dumps(receipt, sort_keys=True, indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=HERE/'inventory')
    parser.add_argument('--profiles', type=Path, default=HERE/'profiles.json')
    parser.add_argument('--fingerprint', type=Path, default=HERE/'backing.json')
    args = parser.parse_args()
    build(args.output, args.profiles, load(args.fingerprint))
