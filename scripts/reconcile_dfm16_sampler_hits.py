"""Reconcile exact instruction hits against multilingual DFM sampler reservoirs."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sqlite3

import numpy as np
import yaml
from dfm12.io import load, rows, write_json, file_hash
from scripts.check_dfm16_atlas_multisynt_overlap import OUT

ROOT = Path.cwd()
RECON = Path('data/dfm14/inheritance-reconciliation')
DEST = OUT/'sampler-eligibility-v1'


def classify_pool_hits(confirmed_pools=()):
    assert load(OUT/'status.json')['phase'] == 'complete'
    catalog = load('data/dfm15-daen/v1/sources.json')['entries']
    entries = defaultdict(list)
    for entry in catalog:
        entries[entry['path']].append(entry)
    rules = {version: yaml.safe_load(path.read_text()) for version, path in [
        (11, Path('data_io/prefix_config_dfm11.yaml')), (12, RECON/'dfm12_prefix.yaml'),
        (13, RECON/'dfm13_prefix.yaml'), (14, RECON/'dfm14/prefix_config.yaml')]}
    repairs = {r['name'] for r in load('data/dfm15/native-reasoning-v2/repairs.json')['parts']}
    parents = {r['name']: r['version'] for r in catalog if r['version'] < 15}
    additions = {a['name']+'__'+Path(p['path']).name:(a,p) for a in load('config/dfm15_sources.json')['additions'] for p in a['parts']}
    eligible, uncertain = set(), set()
    counts = Counter()
    with (DEST/'pool-decisions.jsonl').open('w') as stream:
        for record in rows(OUT/'pool-findings.jsonl'):
            path = Path(record['path'])
            matched = entries.get(str(path), [])
            h = record['hits']
            status = np.full(len(h),'prepared_pool_pending',dtype='U40')
            if len(matched)==1 and not matched[0]['name'].startswith('math-answer-conditioning'):
                e = matched[0]
                name, version = e['name'], e['version']
                valid = selection = None
                if version < 15 and name in repairs:
                    status[:] = 'superseded'
                else:
                    if name in additions:
                        add, part = additions[name]
                        rule = dict(repeat=add['repeat'],long_context='drop')
                        selection = Path(part['selection'])
                        if not selection.exists():
                            selection = ROOT/'incoming/mimir-xl-20261015'/selection.relative_to(ROOT)
                    else:
                        v = parents[name] if version==15 else version
                        rule = next((r for r in rules[v] if name.startswith(r['prefix'])), {} if v==11 else dict(repeat=0))
                        if version==15:
                            valid = path/'valid.npy'
                    if rule.get('repeat',1)<=0 or rule.get('max_per_file')==0:
                        status[:] = 'disabled'
                    else:
                        assert all(x['indices']==str(path) for x in h)
                        indices = np.fromiter((x['index'] for x in h),dtype=np.int64)
                        il,rl = [np.load(path/(field+'.npy'),mmap_mode='r')[indices].astype('int64') for field in ('inst_len','resp_len')]
                        status[:] = 'eligible'
                        status[(il>=4097)|(rl<=0)] = 'ineligible_length'
                        if rule.get('long_context','truncate' if version==11 else 'drop')=='drop':
                            status[il+rl>4097] = 'ineligible_length'
                        if name not in additions:
                            status[(rl==1)&(status=='eligible')] = 'short_response_pending'
                        if valid:
                            status[~np.load(valid,mmap_mode='r')[indices].astype(bool)] = 'invalid_repair'
                        if selection:
                            status[~np.isin(indices,np.load(selection,mmap_mode='r'))] = 'outside_fixed_selection'
            elif str(path) in confirmed_pools:
                status[:] = 'eligible'
            elif matched:
                # The row itself is present in the frozen sampled backing.
                assert all(Path(x['indices']).parent==path for x in h)
                status[:] = 'eligible'
            tally=Counter(map(str,status))
            stream.write(json.dumps(dict(path=str(path),row_hits=tally))+'\n')
            counts.update(tally)
            for x,s in zip(h,status):
                if s=='eligible': eligible.update(x['ids'])
                elif s.endswith('pending'): uncertain.update(x['ids'])
    return eligible, uncertain, counts


def reconcile(confirmed_pools=(), classified=None):
    if classified is None:
        eligible, uncertain, counts = classify_pool_hits(confirmed_pools)
    else:
        eligible, uncertain, counts = classified
    bench={r[0] for r in rows(OUT/'benchmark-hits.jsonl')}
    seen=set()
    totals=Counter()
    sources=defaultdict(Counter)
    count=0
    with (DEST/'decisions.jsonl').open('w') as log,(DEST/'remaining-candidates.jsonl').open('w') as keep:
        # Stable manifest order breaks ties between new candidates.
        for src,pin in load(OUT/'inputs.json'):
            for key,repo,lang,family,conv,fields,signatures in rows(OUT/'fingerprints'/(pin+'.jsonl')):
                prompts={x[-1] for x in signatures}
                if key in bench: decision='exclude_benchmark_match'
                elif key in eligible: decision='exclude_eligible_inherited_instruction'
                elif key in uncertain: decision='hold_other_pool_or_unresolved_rule'
                elif seen.intersection(prompts): decision='exclude_repeated_new_instruction'
                else:
                    decision='pass_overlap_screen'
                    seen.update(prompts)
                    keep.write(json.dumps([key,src])+'\n')
                log.write(json.dumps([key,repo,decision])+'\n')
                sources[repo][decision]+=1
                totals[decision]+=1
                count+=1
    assert count==load(OUT/'status.json')['rows']
    write_json(DEST/'summary.json',dict(rows=count,decisions=totals,source_decisions=sources,pool_row_hits=counts,scope='Across epochs; positive caps preserve eligibility. Multilingual DFM15, no DA/EN filter. Unresolved prepared-pool hits held. First remaining candidate per shared instruction in input order. Quality review still required.',manifest_sha256=file_hash(DEST/'remaining-candidates.jsonl')))


if __name__=='__main__':
    DEST.mkdir(exist_ok=True)
    reconcile()
