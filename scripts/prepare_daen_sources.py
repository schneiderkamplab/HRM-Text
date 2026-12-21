"""Inventory immutable DFM token stores for a DA/EN derivative.

Ranges describe backing storage, not admission: sampled epoch indices remain
authoritative. Unknown/mixed sources require row language checks.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import numpy as np
from concurrent.futures import ThreadPoolExecutor
import yaml

ROOT = Path(__file__).resolve().parents[1]
RECON = ROOT/'data/dfm14/inheritance-reconciliation'
FULL15 = ROOT/'incoming/mimir-xl-20261015/data/sampled_dfm15'

def load(p): return json.loads(Path(p).read_text())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p, d):
    p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+'.tmp'); tmp.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n'); tmp.replace(p)
def size(p): return len(np.load(Path(p)/'tokens.npy',mmap_mode='r',allow_pickle=False))

def package_evidence():
    """Recover language declarations omitted by the older composition report."""
    mapping={};pins={}
    sapient={'dmmath':'dmmath','amps-mathematica':'ampsmathematica','sudoku-extreme':'sudoku_extreme',
        'textbook-reasoning':'textbookreasoning','openthoughts2':'openthoughts2','acereason':'acereason',
        'platypus':'Platypus','synth':'SYNTH','tasksource':'tasksource','openmathinstruct2':'openmathinstruct2'}
    for version in (10,11):
        for p in sorted((ROOT/f'exports_dfm{version}').glob('*/metadata/manifest.json')):
            d=load(p);name=p.parent.parent.name;langs=d.get('languages') or d.get('language')
            if not langs:
                card=p.parent.parent/'README.md'
                if card.exists() and card.read_text().startswith('---'):
                    header=yaml.safe_load(card.read_text().split('---',2)[1]);langs=(header or {}).get('language')
                    if langs:pins[str(card)]=sha(card)
            if isinstance(langs,str):langs=[langs]
            if not langs:continue
            keys=[name]
            source=Path(d.get('source_root',''))
            if 'converted_sources' in source.parts:
                keys.append(source.parent.name if source.name=='data' else source.name)
            for part,key in sapient.items():
                if name==f'dfm10-sapient-{part}-filtered-sft':keys.append(key)
            if name=='dfm10-toolace-native-tool-use':keys.append('dfm11-toolace-native-tool-use-repaired')
            if name=='dfm10-glaive-native-tool-use':keys.append('dfm11-glaive-native-tool-use-repaired')
            pins[str(p)]=sha(p)
            for key in keys:mapping[key]=dict(source_languages=langs,language=langs[0] if len(langs)==1 else 'unknown_or_multilingual',language_evidence=str(p))
    return mapping,pins

def decision(name, evidence=None):
    evidence=evidence or {}; langs=set(evidence.get('source_languages',[]))
    lang=evidence.get('language'); lower=name.lower()
    package=lower.split('__')[0]
    m=re.match(r'dfm14-([a-z]{2})(?:-pt)?-',lower)
    if m and m[1] not in {'da','en'}:return 'exclude','dfm14_language_package'
    if package.startswith(('dfm13_','dfm14_dala_')):
        codes=set(package.split('_')) & set('ar be bg bs ca cs cy da de el en es et eu fa fi fo fr ga gl he hi hr hu id is it ja ko lb lt lv mk mt nb nl nn pl pt ro ru sk sl sq sr sv tr uk vi zh'.split())
        if codes and not codes & {'da','en'}:return 'exclude','versioned_language_package'
        if codes and codes<={'da','en'}:return 'include','versioned_language_package'
        if 'baltic' in package:return 'exclude','baltic_language_package'
    if package in {'jjzha_imdb_dutch','jjzha_dutch_exam','setur_fo_instruct'}:
        return 'exclude','dedicated_non_da_en_source'
    if package in {'hendrycks_math_worked','jjzha_skillspan','jjzha_green','jjzha_kompetencer'}:
        return 'include','reviewed_dfm13_source_language'
    # Explicit bilingual endpoints override a misleading single-language tag.
    pair=re.search(r'(?:opus|translation|machine_translation)[_-]([a-z]{2})[_-]([a-z]{2})(?:[_-]|\b)',lower)
    if pair:
        return ('include' if set(pair.groups())=={'da','en'} else 'exclude', 'explicit_translation_endpoints')
    if any(s in lower for s in ['elrc_medical_en_da','transformations-danish-english','transformations-english-danish']):
        return 'include','explicit_da_en_pair'
    if 'translation' in lower or 'opus' in lower:
        return 'row_check','translation_requires_both_sides_da_en'
    if langs and not langs & {'da','en'}: return 'exclude','source_languages'
    if langs and langs <= {'da','en'}: return 'include','source_languages'
    if lang in {'da','en'} and not langs: return 'include','composition_language'
    if lang and lang!='unknown_or_multilingual' and lang not in {'da','en'}: return 'exclude','composition_language'
    m=re.match(r'dfm14-([a-z]{2})-',lower)
    if m: return ('include' if m[1] in {'da','en'} else 'exclude'),'dfm14_language_package'
    if lower.startswith(('faroese-','icelandic-')): return 'exclude','source_language'
    if lower.startswith(('gsm-symbolic-en','linguistic-quality-da','math-answer-conditioning')):
        return 'include','dedicated_da_en_source'
    if lower.startswith('nemotron_multilingual'): return 'exclude','non_da_en_translated_variants'
    return 'row_check','no_exclusive_source_language_evidence'

def category(name):
    s=name.lower()
    if any(t in s for t in ['tool','agentic','terminal']): return 'tools'
    if re.search(r'(?:^|[-_])(?:code|swe|python|prolog)(?:[-_]|$)',s): return 'code'
    if any(t in s for t in ['constrained-format','constrained_format','strict-math-answer-contract','structured-output']): return 'structured'
    if any(t in s for t in ['math','gsm','algebra','amps','sudoku']): return 'math'
    if any(t in s for t in ['reason','thought']): return 'reasoning'
    return 'prose'

def prepare(output):
    output=Path(output)
    if (output/'sources.json').exists(): raise FileExistsError(output)
    report=ROOT/'docs/reports/dfm12_training_composition.json'
    evidence={r['task']:r for r in load(report)['source_rows']}
    entries=[]; offset=0; boundaries={}; pins={str(report):sha(report)}
    packages,package_pins=package_evidence();pins.update(package_pins)
    def add(path,version,name=None,n=None):
        nonlocal offset
        path=Path(path); name=name or path.name; n=size(path) if n is None else n
        ev=dict(evidence.get(name,{}));ev.update(packages.get(name.split('__')[0],{}))
        action,basis=decision(name,ev)
        entries.append(dict(name=name,path=str(path),version=version,start=offset,end=offset+n,
                            decision=action,basis=basis,category=category(name),
                            sample_eligible=ev.get('rows',1)>0,
                            sample_weight=ev.get('rendered_tokens',n),
                            language_evidence=ev.get('language_evidence',str(report) if name in evidence else None),
                            language=ev.get('language'),source_languages=ev.get('source_languages',[])))
        offset+=n
    for version,tree,sample in [
        (11,ROOT/'data/tokenized_dfm11',ROOT/'data/sampled_dfm11'),
        (12,RECON/'dfm12_tokenized',RECON/'sampled_dfm12'),
        (13,RECON/'dfm13_tokenized',RECON/'sampled_dfm13'),
        (14,RECON/'dfm14/tokenized_original',RECON/'sampled_dfm14')]:
        if version in (12,13):
            parts=sorted((e for e in load(RECON/'component-inventory.json') if e['group']==f'dfm{version}'),key=lambda e:e['part'])
            for e in parts:add(tree/e['part'],version,n=e['tokens'])
        else:
            paths=sorted(p for p in tree.iterdir() if p.name not in {'tokenizer_info.json','union_manifest.json'})
            with ThreadPoolExecutor(max_workers=32) as pool:
                sizes=list(pool.map(lambda p:size(p) if p.is_dir() else None,paths))
            for path,n in zip(paths,sizes):
                if n is not None:add(path,version,n=n)
        expected=size(sample)
        if offset!=expected: raise ValueError(f'DFM{version} range mismatch {offset} != {expected}')
        boundaries[str(version)]=offset
        print('Inventoried',version,len(entries),offset,flush=True)
    repairs=ROOT/'data/dfm15/native-reasoning-v2/repairs.json'; pins[str(repairs)]=sha(repairs)
    replaced={p['name'] for p in load(repairs)['parts']}
    for e in entries:
        if e['name'] in replaced:e['sample_eligible']=False
    for part in load(repairs)['parts']:
        add(ROOT/'data/dfm15/native-reasoning-v2/tokenized'/part['name'],15,n=part['new_tokens'])
    assert offset==size(ROOT/'data/dfm15/native-reasoning-v2/sampled_dfm15')
    registry=ROOT/'config/dfm15_sources.json'; pins[str(registry)]=sha(registry)
    for entry in load(registry)['additions']:
        for part in entry['parts']:
            path=Path(part['path'])
            if not path.exists(): path=ROOT/'incoming/mimir-xl-20261015'/path.relative_to(ROOT)
            add(path,15,name=entry['name']+'__'+path.name)
    conditioning=ROOT/'incoming/mimir-xl-20261015/data/dfm15/math-answer-conditioning-v2/before.json'
    before=load(conditioning); pins[str(conditioning)]=sha(conditioning)
    first=load(conditioning.parent.parent/'math-answer-conditioning/before.json')
    if offset!=first['stored_tokens']: raise ValueError(f'Pre-conditioning offset mismatch: {offset}')
    add(FULL15,15,name='math-answer-conditioning-en-v1',n=before['stored_tokens']-offset)
    total=size(FULL15)
    add(FULL15,15,name='math-answer-conditioning-en-v2',n=total-offset)
    save(output/'sources.json',dict(schema='daen-source-ranges-v1',entries=entries,boundaries=boundaries,
        sampled={'11':str(ROOT/'data/sampled_dfm11'),'15':str(FULL15)},pins=pins,
        policy='Keep DA/EN; translation only DA↔EN; preserve sampled targets and masks; mixed/unknown rows checked individually.',
        status='source_inventory_ready_row_selection_pending',counts=dict(Counter(e['decision'] for e in entries))))
    print('Complete',dict(Counter(e['decision'] for e in entries)),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(__doc__);p.add_argument('--output',default='data/dfm15-daen/v1');a=p.parse_args();prepare(a.output)
