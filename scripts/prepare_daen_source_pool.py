"""Select reusable DFM15 source reservoirs, independently of sampled epochs."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import yaml
from prepare_daen_sources import ROOT,RECON,load,save,sha

def first_rule(name,rules,default=False):
    for rule in rules:
        if name.startswith(rule['prefix']):return dict(rule)
    if default:return dict(prefix=name,repeat=1,long_context='truncate')
    raise ValueError('Missing source policy: '+name)

def selected_rule(rule):
    return rule.get('repeat',1)>0 and rule.get('max_per_file')!=0

def prepare(legacy,output):
    if (output/'sources.json').exists():raise FileExistsError(output)
    manifest=load(legacy/'sources.json')
    policy_paths={11:ROOT/'data_io/prefix_config_dfm11.yaml',12:RECON/'dfm12_prefix.yaml',
                  13:RECON/'dfm13_prefix.yaml',14:RECON/'dfm14/prefix_config.yaml'}
    rules={v:yaml.safe_load(p.read_text()) for v,p in policy_paths.items()}
    repairs_path=ROOT/'data/dfm15/native-reasoning-v2/repairs.json'
    repairs={e['name'] for e in load(repairs_path)['parts']}
    original={e['name']:e for e in manifest['entries'] if e['version']<15}
    registry_path=ROOT/'config/dfm15_sources.json';registry=load(registry_path)
    included=[];excluded=[];names=set()
    for source_id,entry in enumerate(manifest['entries']):
        e=dict(entry,source_id=source_id);name=e['name'];reason=None
        if e['decision']=='exclude':reason='non_da_en_source'
        elif e['version']<15 and name in repairs:reason='superseded_by_native_repair'
        elif name.startswith('math-answer-conditioning'):reason='replacement_map_not_additional_reservoir'
        if reason:
            excluded.append(dict(name=name,reason=reason,source_id=source_id));continue
        if e['version']<15:
            rule=first_rule(name,rules[e['version']],default=e['version']==11)
        elif name in repairs:
            parent=original[name];rule=first_rule(name,rules[parent['version']],default=parent['version']==11)
            e['valid_path']=str(Path(e['path'])/'valid.npy')
        else:
            package=next(a for a in registry['additions'] if name.startswith(a['name']+'__'))
            rule=dict(prefix=name,repeat=package['repeat'],long_context='drop')
            part=next(p for p in package['parts'] if Path(p['path']).name==Path(e['path']).name)
            if part.get('selection'):
                path=Path(part['selection'])
                if not path.exists():path=ROOT/'incoming/mimir-xl-20261015'/path.relative_to(ROOT)
                e['selection_path']=str(path)
        if not selected_rule(rule):
            excluded.append(dict(name=name,reason='disabled_by_dfm_source_policy',source_id=source_id));continue
        if rule.get('selection_indices_path'):e['selection_path']=rule['selection_indices_path']
        e['sampling_rule']={k:v for k,v in rule.items() if k not in {'prefix','selection_indices_path'}}
        e['sampling_rule'].setdefault('repeat',1)
        e['sampling_rule'].setdefault('long_context','truncate' if e['version']==11 else 'drop')
        if name in names:raise ValueError('Duplicate source task '+name)
        names.add(name);included.append(e)
    def inspect(e):
        p=Path(e['path']);a={k:np.load(p/(k+'.npy'),mmap_mode='r') for k in ['inst_start','inst_len','resp_start','resp_len']}
        n=len(a['inst_start'])
        if any(len(v)!=n for v in a.values()):raise ValueError('Source index shape mismatch '+e['name'])
        selections=[]
        for field in ['selection_path','valid_path']:
            if field in e:
                path=Path(e[field]);v=np.load(path,mmap_mode='r')
                if field=='valid_path' and len(v)!=n:raise ValueError('Repair validity shape mismatch')
                if field=='selection_path' and (v.dtype.kind not in 'iu' or (len(v) and (np.any(v[1:]<=v[:-1]) or v[-1]>=n))):
                    raise ValueError('Invalid source selection')
                selections.append(dict(path=str(path),sha256=sha(path)))
        e['source_rows']=n;e['selection_pins']=selections
        e['index_stats']={k:dict(bytes=(p/(k+'.npy')).stat().st_size,mtime_ns=(p/(k+'.npy')).stat().st_mtime_ns) for k in a}
        return e
    with ThreadPoolExecutor(max_workers=32) as pool:included=list(pool.map(inspect,included))
    pins={str(p):sha(p) for p in [legacy/'sources.json',repairs_path,registry_path,*policy_paths.values(),Path(__file__)]}
    conditioning=[]
    for version in ['math-answer-conditioning','math-answer-conditioning-v2']:
        path=ROOT/'incoming/mimir-xl-20261015/data/dfm15'/version/'mapping.npz'
        pins[str(path)]=sha(path);conditioning.append(str(path))
    save(output/'sources.json',dict(schema='dfm15-daen-source-pool-v2',entries=included,excluded=excluded,
        legacy_root=str(legacy.resolve()),backing=manifest['sampled']['15'],conditioning_maps=conditioning,pins=pins,
        source_count=len(included),source_rows=sum(e['source_rows'] for e in included),
        policy='All enabled DA/EN source reservoirs; per-file caps/repeats retained for future sampling, never applied during tokenization. Repair masks and fixed source selections applied before language filtering.'))
    (output/'prefix_config.yaml').write_text(yaml.safe_dump([dict(prefix=e['name'],**e['sampling_rule']) for e in sorted(included,key=lambda e:-len(e['name']))],sort_keys=False))
    save(output/'selection-summary.json',dict(sources=len(included),reservoir_rows=sum(e['source_rows'] for e in included),excluded=dict(Counter(e['reason'] for e in excluded))))
    print(load(output/'selection-summary.json'),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(__doc__);p.add_argument('--legacy',type=Path,default=Path('data/dfm15-daen/v1'))
    p.add_argument('--output',type=Path,default=Path('data/dfm15-daen/source-pool-v2'));a=p.parse_args();prepare(a.legacy,a.output)
