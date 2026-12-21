"""One reproducible document draw per pinned component, without replacing rejects."""
import json
from functools import lru_cache
import random
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download

from dfm12.io import digest, file_hash, load, lock, rows, write_json
from dfm14 import transforms
from scripts import prepare_dfm16_raw_documents as raw
from scripts.prepare_dfm16_generation_round import Writer
from scripts.prepare_dfm16_dyna import publish_audit_manifest

BASE = raw.ROOT
ROOT = BASE / 'capped-v1'
HISTORY = BASE / 'history-v3/source-decisions.json'


@lru_cache(maxsize=1)
def norwegian_detector():
    from lingua import Language, LanguageDetectorBuilder
    return LanguageDetectorBuilder.from_languages(Language.BOKMAL, Language.NYNORSK, Language.SWEDISH, Language.ENGLISH, Language.DANISH).build()


def prepare(item):
    spec, pin = item
    component = spec['component']
    language = spec['language_group']
    dest = ROOT / (language + '-' + component)
    dest.mkdir(parents=True, exist_ok=True)
    receipt = dest / 'receipt.json'
    with lock(dest / '.lock'):
        if receipt.exists():
            result = load(receipt)
            assert result['spec'] == spec and all(file_hash(c['input']) == c['sha256'] for c in result['chunks'])
            return result
        rel = Path(spec['repo'].replace('/', '__')) / spec['file']
        source = next((p / rel for p in (BASE/'downloads', Path('data/dfm16/dyna-downloads')) if (p/rel).is_file()), None)
        if not source or file_hash(source) != pin['source_sha256']:
            source = hf_hub_download(spec['repo'], spec['file'], revision=spec['revision'], repo_type='dataset')
            if file_hash(source) != pin['source_sha256']:
                raise ValueError(f'Source hash mismatch: {rel}')
        pf = pq.ParquetFile(source)
        seed = digest([spec['repo'], spec['revision'], spec['file'], 'dfm16-capped-v1'])
        chosen = set(random.Random(seed).sample(range(pf.metadata.num_rows), min(spec['candidate_cap'], pf.metadata.num_rows)))
        out = Writer(dest/'inputs', 'native_document_transform')
        counts = Counter()
        seen = set()
        excluded = set(spec.get('exclude_document_ids', []))
        offset = 0
        with (dest/'draw.jsonl').open('w') as journal:
            for index in range(pf.num_row_groups):
                n = pf.metadata.row_group(index).num_rows
                if any(i in chosen for i in range(offset, offset+n)):
                    for batch in pf.iter_batches(row_groups=[index],batch_size=128):
                        local = [i for i in range(batch.num_rows) if offset+i in chosen]
                        for i, row in zip(local,batch.take(local).to_pylist()) if local else ():
                            ordinal = offset+i
                            event = dict(row=ordinal, id=row.get('id'))
                            try:
                                if row.get('id') in excluded: raise ValueError('identified_historical_document_overlap')
                                text = row.get('text') or ''
                                fp = digest(text)
                                if fp in seen or not text.strip(): raise ValueError('duplicate_or_empty')
                                seen.add(fp)
                                if str(row.get('split') or 'train').lower() not in ('train','training') or re.search(r'(?:^|[_/-])(test|dev|validation|eval)(?:[_/-]|$)',str(row.get('id','')),re.I): raise ValueError('heldout')
                                native = transforms.window(text,raw.R.tokenizer,int(fp[:16],16),max_tokens=1400)
                                confidence = None
                                lang = language
                                if lang == 'nb_nn':
                                    tag = str(row.get('language') or row.get('lang') or '').lower()
                                    lang = {'nob':'nb','nno':'nn','nb':'nb','nn':'nn'}.get(tag)
                                    if not lang:
                                        best = norwegian_detector().compute_language_confidence_values(native)[0]
                                        lang = {'BOKMAL':'nb','NYNORSK':'nn'}.get(best.language.name)
                                        confidence = best.value
                                        if not lang or confidence < 0.8: raise ValueError('unverified_norwegian_language')
                                tasks = ('denoising','span-filling') if component in ('sweachum','sweacsam') else transforms.TASKS
                                task = tasks[int(fp[-8:],16)%len(tasks)]
                                prov = dict(repo_id=spec['repo'],revision=spec['revision'],component=component,file=spec['file'],source_sha256=pin['source_sha256'],row=ordinal,document_id=row.get('id'),document_text_sha256=fp,document_family=digest([spec['repo'],component,row.get('id') or fp]),license=row.get('license'),source=row.get('source'))
                                if confidence is not None: prov['language_confidence'] = confidence
                                candidate = transforms.transform(native,lang,task,prov)
                                length = raw.R.count(candidate['messages'])
                                if length>4096: raise ValueError('over_4096')
                                key = digest([prov,candidate['id']])
                                candidate.update(id=key,audit_id=key,rendered_tokens=length)
                                out.add(candidate)
                                event.update(candidate=key)
                                counts['candidates']+=1
                            except ValueError as exc:
                                event['hold']=str(exc)
                                counts['held:'+str(exc)]+=1
                            journal.write(json.dumps(event,ensure_ascii=False)+'\n')
                        offset += batch.num_rows
                else: offset+=n
        out.finish()
        chunks=[dict(c,job_id=f'{dest.name}-{j:05}',input=str((out.path/c['input']).resolve())) for j,c in enumerate(out.chunks)]
        result=dict(spec=spec,source_sha256=pin['source_sha256'],drawn=len(chosen),seed=seed,counts=dict(counts),chunks=chunks,draw_sha256=file_hash(dest/'draw.jsonl'))
        write_json(receipt,result)
        return result


def main():
    import sys
    selection=Path(sys.argv[1]) if len(sys.argv)>1 else HISTORY
    specs=load(selection)['sources']
    pins={(x['repo'],x['file']):x for x in rows('data/dfm16/generation-preparations-v1-20261130/dyna-raw-work-packages.jsonl')}
    items=[(s,pins[s['repo'],s['file']]) for s in specs if s['history_disposition']=='no_prior_use_identified_in_checked_routes' or s.get('decision')=='sample']
    with ProcessPoolExecutor(12,initializer=raw.init) as pool:
        futures=[(s,pool.submit(prepare,(s,p))) for s,p in items]
        results=[];errors=[]
        for s,f in futures:
            try: results.append(f.result())
            except Exception as e: errors.append([s['repo'],s['component'],repr(e)])
    stage = ROOT if selection == HISTORY else ROOT/'supplement'
    write_json(stage/'run-status.json',dict(components=len(results),errors=errors))
    if errors: raise RuntimeError(errors)
    publish_audit_manifest(stage/'audit-inputs',[c for r in results for c in r['chunks']])


if __name__=='__main__':main()
