"""Fit a 65,536-entry tokenizer to stratified DFM15 DA/EN content."""
import argparse
from collections import Counter,defaultdict
import copy
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import numpy as np
from tokenizers import Tokenizer
from prepare_daen_sources import load,save,sha,ROOT
from daen_language import screen
from build_mimir_mini_en_da import build

ORIGINAL=ROOT/'exports/dfm11_XXL_wide_step_450000_ema_hf/tokenizer.json'
BUDGET=65536

def sample(manifest,root,per_category):
    tok=Tokenizer.from_file(str(ORIGINAL)); rng=np.random.default_rng(20261124)
    base=Path(manifest['sampled']['15'])
    a={k:np.load(base/'epoch_0'/(k+'.npy'),mmap_mode='r') for k in ['inst_start','inst_len','resp_start','resp_len']}
    tokens=np.load(base/'tokens.npy',mmap_mode='r')
    # Actual sampled occurrences preserve source repeat weights and all repairs.
    # Read index pages in sorted order, then shuffle the candidate order.
    candidates=np.unique(rng.integers(0,len(a['inst_start']),size=2_000_000))
    source_ids=np.searchsorted(np.array([e['end'] for e in manifest['entries']],dtype=np.uint64),a['inst_start'][candidates],side='right')
    groups=defaultdict(list)
    for row,index in zip(candidates,source_ids):
        e=manifest['entries'][int(index)]
        if e['decision']!='exclude':groups[e['category']].append((int(row),int(index)))
    print('Actual epoch candidate reservoir ready', {k:len(v) for k,v in groups.items()},flush=True)
    samples=[]; seen=set();stats=Counter()
    for category,entries in sorted(groups.items()):
        # A minimum per task category protects small but essential tool/code sets.
        rng.shuffle(entries);count=0
        for row,index in entries[:per_category*12]:
            if count>=per_category: break
            e=manifest['entries'][index];p=base
            key=(int(a['inst_start'][row]),int(a['inst_len'][row]),int(a['resp_start'][row]),int(a['resp_len'][row]))
            if key in seen:continue
            seen.add(key)
            texts=[]
            for field in ['inst','resp']:
                start,length=int(a[field+'_start'][row]),int(a[field+'_len'][row])
                texts.append(tok.decode(tokens[start:start+length].tolist(),skip_special_tokens=False))
            if not texts[1]:continue
            ok,reason,lang=screen(*texts,e); stats[reason]+=1
            if not ok:continue
            # Hold out whole source groups, including all their shard variants.
            source=e['name'].split('__')[0]
            samples.append(dict(source=source,path=str(p),row=row,category=category,language=lang,
                                split='calibration',prompt=texts[0],response=texts[1],language_basis=reason))
            count+=1
        print('Sample',category,count,dict(stats),flush=True)
    if not samples:raise ValueError('Empty sample')
    heldout=set()
    for category in groups:
        names=sorted({s['source'] for s in samples if s['category']==category},key=lambda s:hashlib.sha256(s.encode()).hexdigest())
        if len(names)<2:raise ValueError('Need two independent sources for '+category)
        heldout.update(names[:max(1,len(names)//5)])
    for s in samples:s['split']='heldout' if s['source'] in heldout else 'calibration'
    save(root/'sample.json',samples);save(root/'sample-receipt.json',dict(seed=20261124,per_category=per_category,
        selection='Actual epoch-0 occurrence-weighted draws; unique rendered targets; fixed category floors; source-group heldout.',
        screening=dict(stats),counts=dict(Counter((s['split']+'/'+s['category']+'/'+s['language']) for s in samples))))
    return samples

def fit(root,out,per_category):
    os.environ['TOKENIZERS_PARALLELISM']='false'
    if out.exists():raise FileExistsError(out)
    manifest=load(root/'sources.json')
    samples=load(root/'sample.json') if (root/'sample.json').exists() else sample(manifest,root,per_category)
    base=load(ORIGINAL); full=Tokenizer.from_file(str(ORIGINAL)); vocab=base['model']['vocab']; reverse={i:t for t,i in vocab.items()}
    strata=defaultdict(Counter)
    for s in samples:
        if s['split']=='calibration':
            strata[s['category']+'/'+s['language']].update(full.encode(s['prompt']+s['response'],add_special_tokens=False).ids)
    if not any(k.endswith('/da') for k in strata):raise ValueError('Missing Danish calibration')
    template_paths=[ROOT/'data_io/chat_templates/gemma4_native_chat.jinja',ROOT/'data/dfm15/native-reasoning-v2/chat_template.jinja']
    markers=set()
    for p in template_paths:markers.update(re.findall(r'<[^\s<>]{1,80}>',p.read_text()))
    mandatory={x['content'] for x in base['added_tokens']}|{f'<0x{i:02X}>' for i in range(256)}|markers
    # Preserve lexical template fields as their original atomic pieces as well.
    literals=['user','model','system','tool','thought','analysis','final','function','call','response',
              'declaration','description','parameters','properties','required','type','STRING','OBJECT','ARRAY','true','false','null']
    for s in literals: mandatory.update(reverse[i] for i in full.encode(s,add_special_tokens=False).ids)
    if mandatory-set(vocab):raise ValueError('Unknown template markers: '+str(mandatory-set(vocab)))
    # Keep BPE ancestry, so selected vocabulary is reachable by retained merges.
    parents={}
    for a,b in base['model']['merges']:parents.setdefault(a+b,(a,b))
    def closure(token,selected):
        pending=[token];needed=set()
        while pending:
            t=pending.pop()
            if t in selected or t in needed:continue
            needed.add(t)
            if t in parents:pending.extend(parents[t])
        return needed
    selected=set()
    for t in sorted(mandatory):selected.update(closure(t,selected))
    scores=Counter()
    # Equal floor across language/task strata; source-token weighting within each.
    for counts in strata.values():
        total=sum(counts.values())
        for i,n in counts.items():scores[reverse[i]]+=n/total
    ordered=sorted(scores,key=lambda t:(-scores[t]*max(1,len(t)),vocab[t]))
    for t in ordered:
        needed=closure(t,selected)
        if len(selected)+len(needed)<=BUDGET:selected.update(needed)
    for t in sorted(vocab,key=vocab.get):
        if len(selected)==BUDGET:break
        if t.startswith('<unused'):continue
        needed=closure(t,selected)
        if len(selected)+len(needed)<=BUDGET:selected.update(needed)
    assert len(selected)==BUDGET
    result=build(base,selected);save(out/'tokenizer.json',result)
    new=Tokenizer.from_file(str(out/'tokenizer.json')); nv=new.get_vocab()
    assert sorted(nv.values())==list(range(BUDGET))
    for token in mandatory:
        if token in markers or token in {x['content'] for x in base['added_tokens']}:
            assert new.encode(token,add_special_tokens=False).ids==[nv[token]],token
    metrics=defaultdict(lambda:Counter())
    old=Tokenizer.from_file(str(ROOT/'data_io/trained_tokenizers/mimir_mini_en_da/tokenizer.json'))
    for s in samples:
        text=s['prompt']+s['response']; encoded=new.encode(text,add_special_tokens=False).ids
        assert new.decode(encoded,skip_special_tokens=False)==text,'Lossy roundtrip'
        key=s['split']+'/'+s['category']+'/'+s['language'];m=metrics[key]
        m['rows']+=1;m['original_tokens']+=len(full.encode(text,add_special_tokens=False).ids)
        m['new_tokens']+=len(encoded);m['previous_daen_tokens']+=len(old.encode(text,add_special_tokens=False).ids)
    for m in metrics.values():m['ratio_to_original']=m['new_tokens']/m['original_tokens']
    shutil.copyfile(template_paths[1],out/'chat_template.jinja')
    config=load(ORIGINAL.parent/'tokenizer_config.json') if (ORIGINAL.parent/'tokenizer_config.json').exists() else {}
    config['chat_template']=template_paths[1].read_text()
    # Added-token decoder IDs must follow the reduced vocabulary.
    config['added_tokens_decoder']={str(nv[t['content']]):{k:v for k,v in t.items() if k!='id'} for t in result['added_tokens']}
    save(out/'tokenizer_config.json',config)
    save(out/'special_tokens_map.json',{k:config[k] for k in ['bos_token','eos_token','pad_token','unk_token','mask_token','additional_special_tokens'] if k in config})
    save(out/'config.json',dict(model_type='mimir_mini',vocab_size=BUDGET,
        bos_token_id=nv[config.get('bos_token','<bos>')],eos_token_id=nv[config.get('eos_token','<eos>')],pad_token_id=nv[config.get('pad_token','<pad>')]))
    save(out/'pruning-receipt.json',dict(budget=BUDGET,mandatory_tokens=sorted(mandatory),metrics=dict(metrics),
        source_tokenizer=str(ORIGINAL),source_sha256=sha(ORIGINAL),sample_sha256=sha(root/'sample.json'),
        manifest_sha256=sha(root/'sources.json'),tokenizer_sha256=sha(out/'tokenizer.json'),
        template_pins={str(p):sha(p) for p in template_paths},validation='Dense IDs, BPE ancestry, all specials and template markers atomic, every sampled rendered text round-trips exactly.',
        limitations='Heuristic language screening on mixed sources; fixed category floors are not a fitted epoch-mixture optimum.'))
    print('Tokenizer ready',out,dict(metrics),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(__doc__);p.add_argument('--root',type=Path,default=Path('data/dfm15-daen/v1'))
    p.add_argument('--output',type=Path,default=Path('data_io/trained_tokenizers/mimir_mini_dfm15_daen'))
    p.add_argument('--per-category',type=int,default=4000);a=p.parse_args();fit(a.root,a.output,a.per_category)
