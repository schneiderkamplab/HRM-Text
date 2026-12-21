"""Build and measure an EN/DA-only 65,536-entry Gemma BPE pruning.

Chinese is evaluation-only. Originals and the trilingual Mimir Mini are immutable.
"""
import copy
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
import pyarrow.parquet as pq
from tokenizers import Tokenizer

SOURCE=Path('exports/dfm11_XXL_wide_step_450000_ema_hf/tokenizer.json')
MINI=Path('data_io/trained_tokenizers/mimir_mini/tokenizer.json')
OUT=Path('data_io/trained_tokenizers/mimir_mini_en_da')
REPORT=Path('docs/reports/tokenizer-en-da-65536-20261124')
BUDGET=65536


def checksum(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()


def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():raise ValueError(f'Refusing to replace {path}')
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def samples():
    data={'calibration':{'en':[],'da':[]},'heldout':{'en':[],'da':[]},'diagnostic':{'zh':[]}}
    pins={};seen=set()
    for p in sorted(Path('data/downloads/datasets/common_pile_wikimedia_filtered').glob('wikimedia-000[0-2].json.gz')):
        pins[str(p)]=checksum(p)
        with gzip.open(p,'rt') as stream:
            for i,line in enumerate(stream):
                if i>=2400:break
                text=json.loads(line).get('text','')[:4000]
                if i<1200:
                    data['calibration']['en'].append(text);seen.add(text)
                elif text and text not in seen:data['heldout']['en'].append(text)
    # Remove any later calibration overlap from heldout across all three files.
    data['heldout']['en']=list(dict.fromkeys(t for t in data['heldout']['en'] if t not in seen))
    p=Path('data/downloads/datasets/alexandra_nordjylland_news/data/train-00000-of-00001-4fb110c0f6314175.parquet')
    pins[str(p)]=checksum(p);totals=Counter();seen=set();split='calibration'
    for batch in pq.ParquetFile(p).iter_batches(batch_size=2000,columns=['text']):
        for text in batch.column('text').to_pylist():
            if not isinstance(text,str):continue
            if split=='heldout' and text in seen:continue
            data[split]['da'].append(text);totals[split]+=len(text);seen.add(text)
            if totals[split]>5_000_000:
                if split=='calibration':split='heldout'
                else:break
        if totals['heldout']>5_000_000:break
    # Chinese is never used in selection or budget filling.
    for p in sorted(Path('.tmp_vocab_probe').glob('zh_*.json')):
        pins[str(p)]=checksum(p)
        try:value=json.loads(p.read_text())
        except json.JSONDecodeError:
            print('Skipping malformed evaluation-only Chinese extract:',p,flush=True)
            continue
        for page in value.get('query',{}).get('pages',{}).values():
            if isinstance(page,dict) and page.get('extract'):
                data['diagnostic']['zh'].extend(l for l in page['extract'].splitlines()
                    if len(l.strip())>2 and sum('\u3400'<=c<='\u9fff' for c in l)/len(l)>.30)
    for split,langs in data.items():
        for lang,parts in langs.items():
            if not parts:raise ValueError(f'Missing sample {split}/{lang}')
            save(REPORT/'samples'/f'{split}-{lang}.json',parts)
    return data,pins


def counts(tokenizer,text):
    result=Counter()
    for start in range(0,len(text),200000):
        result.update(tokenizer.encode(text[start:start+200000],add_special_tokens=False).ids)
    return result


def select(base,language_counts,budget=BUDGET):
    vocab=base['model']['vocab'];ids={v:k for k,v in vocab.items()}
    specials=sorted(base['added_tokens'],key=lambda r:r['id'])
    mandatory={r['content'] for r in specials}|{f'<0x{i:02X}>' for i in range(256)}
    assert len(specials)==24 and len(mandatory)==280
    ranks={};frequency=Counter()
    for c in language_counts.values():
        for rank,(i,n) in enumerate(sorted(c.items(),key=lambda x:(-x[1],x[0]))):
            token=ids[i]
            if token in mandatory or token.startswith('<unused'):continue
            ranks[token]=min(rank,ranks.get(token,rank));frequency[token]+=n
    selected=set(mandatory)
    selected.update(sorted(ranks,key=lambda t:(ranks[t],vocab[t]))[:budget-len(selected)])
    observed=len(selected)-len(mandatory);parent_fill=0
    # When the EN/DA observed union is smaller than the budget, retain merge
    # intermediates needed to construct selected pieces before arbitrary extras.
    while len(selected)<budget:
        needs=Counter()
        for a,b in base['model']['merges']:
            if a+b in selected:
                for token in (a,b):
                    if token not in selected and not token.startswith('<unused'):
                        needs[token]+=max(1,frequency[a+b])
        if not needs:break
        additions=sorted(needs,key=lambda t:(-needs[t],vocab[t]))[:budget-len(selected)]
        selected.update(additions);parent_fill+=len(additions)
    fallback=0
    if len(selected)<budget:
        def latin(token):
            return all(ord(c)<0x0250 or c=='▁' for c in token)
        candidates=sorted((t for t in vocab if t not in selected and not t.startswith('<unused')),
                          key=lambda t:(not latin(t),vocab[t]))
        additions=candidates[:budget-len(selected)];selected.update(additions);fallback=len(additions)
    assert len(selected)==budget
    return selected,dict(observed_candidates=len(ranks),observed_selected=observed,
                        mandatory=len(mandatory),merge_intermediates_added=parent_fill,fallback_added=fallback)


def build(base,selected):
    out=copy.deepcopy(base);vocab=base['model']['vocab']
    specials=[r['content'] for r in sorted(base['added_tokens'],key=lambda r:r['id'])]
    byte_tokens=[f'<0x{i:02X}>' for i in range(256)]
    content=sorted(selected-set(specials)-set(byte_tokens),key=vocab.__getitem__)
    ids={t:i for i,t in enumerate(specials+byte_tokens+content)}
    out['model']['vocab']=ids
    out['model']['merges']=[p for p in base['model']['merges'] if p[0] in ids and p[1] in ids and p[0]+p[1] in ids]
    for r in out['added_tokens']:r['id']=ids[r['content']]
    # Remap tokenizer metadata, even if its current only reference is BOS=2.
    def remap(value):
        if isinstance(value,dict):
            if 'tokens' in value and 'ids' in value:
                value['ids']=[ids[t] for t in value['tokens']]
            for v in value.values():remap(v)
        elif isinstance(value,list):
            for v in value:remap(v)
    remap(out.get('post_processor'))
    if out.get('padding'):
        out['padding']['pad_id']=ids[out['padding']['pad_token']]
    return out


def main():
    if OUT.exists():raise ValueError('Output already exists; use a new version')
    base=json.loads(SOURCE.read_text());full=Tokenizer.from_file(str(SOURCE))
    data,pins=samples();print('Samples frozen',flush=True)
    fitting={lang:counts(full,'\n'.join(parts)) for lang,parts in data['calibration'].items()}
    selected,selection=select(base,fitting)
    result=build(base,selected)
    save(OUT/'tokenizer.json',result)
    save(OUT/'config.json',dict(model_type='mimir_mini',vocab_size=BUDGET))
    tokenizers={'original':full,'mimir_mini_en_da_zh':Tokenizer.from_file(str(MINI)),
                'mimir_mini_en_da':Tokenizer.from_file(str(OUT/'tokenizer.json'))}
    new=tokenizers['mimir_mini_en_da'];v=new.get_vocab()
    assert len(v)==BUDGET and sorted(v.values())==list(range(BUDGET))
    for special in base['added_tokens']:
        assert new.encode(special['content'],add_special_tokens=False).ids==[v[special['content']]]
    for text in ['Æblegrød, blåbær og røde rødder. Hello world!','中华人民共和国，繁體中文。','Привет 🌍 مرحبا ᚱᚢᚾᛖᛦ', 'a\t b\n\n c']:
        assert new.decode(new.encode(text).ids)==full.decode(full.encode(text).ids)==text
    assert new.encode('Hello').ids[0]==2
    measurements={}
    for split,langs in data.items():
        measurements[split]={}
        for lang,parts in langs.items():
            text='\n'.join(parts);metrics={}
            for name,tok in tokenizers.items():
                c=counts(tok,text);total=sum(c.values());byte_ids={tok.token_to_id(f'<0x{i:02X}>') for i in range(256)}
                metrics[name]=dict(tokens=total,characters=len(text),tokens_per_character=total/len(text),
                    byte_token_share=sum(c[i] for i in byte_ids)/total)
            baseline=metrics['original']['tokens']
            for m in metrics.values():m['token_ratio_to_original']=m['tokens']/baseline
            measurements[split][lang]=metrics
            print(split,lang,{k:round(m['token_ratio_to_original'],5) for k,m in metrics.items()},flush=True)
    pins.update({str(p):checksum(p) for p in [SOURCE,MINI,Path(__file__),OUT/'tokenizer.json',OUT/'config.json']})
    pins.update({str(p):checksum(p) for p in sorted((REPORT/'samples').glob('*.json'))})
    save(REPORT/'report.json',dict(budget=BUDGET,selection_languages=['en','da'],selection=selection,
        selection_rule='Minimum per-language frequency rank; fill unused slots with needed BPE intermediates, then Latin/ASCII pieces in original-ID order.',
        measurements=measurements,validation='Dense IDs, specials, BOS, byte fallback and multilingual round trips passed.',
        caveat='Calibration compression is in-sample. Heldout EN/DA documents come from the same source domains; downstream quality and other domains are unmeasured.',
        existing_artifacts_unchanged=True,pins=pins))
    save(OUT/'pruning-receipt.json',dict(report=str(REPORT/'report.json'),sha256=checksum(REPORT/'report.json'),selection_languages=['en','da']))
    print('Completed',OUT,selection,flush=True)


if __name__=='__main__':main()
