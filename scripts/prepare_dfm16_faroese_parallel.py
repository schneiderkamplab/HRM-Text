"""Prepare direction-preserving translation audits from two pinned Faroese corpora."""
import csv
import unicodedata
from collections import Counter
from pathlib import Path
from dfm12.io import digest, file_hash, write_json
from scripts.prepare_dfm16_generation_round import Writer, renderer
from scripts.prepare_dfm16_dyna import publish_audit_manifest
from dfm14.native_instructions import count

ROOT = Path('data/dfm16/faroese-parallel-v1').resolve()
SOURCES = {'Sprotin_parallel':'e4ee6ea514c1a8c68e857638d1829ff464c1da7a',
           'fo_en_synthetic':'4318cc8afb83e6f8bb6c7ce373faa88cbe53b361'}

def norm(text):
    return ' '.join(unicodedata.normalize('NFKC',text).casefold().split())

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as stream:
        yield from csv.DictReader(stream)

def main():
    test = ROOT/'Sprotin_parallel/raw'/SOURCES['Sprotin_parallel']/'test.csv'
    held = {key:{norm(row[key]) for row in read(test)} for key in ['Faroese','English']}
    seen = set()
    render = renderer()
    for name, revision in SOURCES.items():
        dest = ROOT/name
        path = dest/'raw'/revision/'train.csv'
        writer = Writer(dest/'inputs','translation')
        counts = Counter()
        for index,row in enumerate(read(path)):
            counts['train_rows'] += 1
            fo,en = (row[k].strip() for k in ('Faroese','English'))
            key = norm(fo),norm(en)
            if not all(key) or key[0]==key[1]:
                counts['empty_or_identical'] += 1
                continue
            if key[0] in held['Faroese'] or key[1] in held['English']:
                counts['test_side_overlap'] += 1
                continue
            if key in seen:
                counts['duplicate_pair'] += 1
                continue
            to_fo = name=='Sprotin_parallel'
            prompt = ('Translate into Faroese:\n\n'+en if to_fo else 'Translate into English:\n\n'+fo)
            messages = [dict(role='user',content=prompt),dict(role='assistant',content=fo if to_fo else en)]
            identity = digest([name,revision,index])
            candidate=dict(messages=messages,id=identity,audit_id=identity,language='fo' if to_fo else 'en',
                task='Check the complete translation for correct languages, fluency, meaning, names, negation, omissions and invented details.',
                provenance=dict(repo='barbaroo/'+name,revision=revision,split='train',row=index,source_id=row.get('File name') or row.get('Original index'),synthetic=not to_fo),training_ready=False)
            try: candidate['rendered_tokens']=count(candidate,render,4096)
            except ValueError:
                counts['context_hold']+=1
                continue
            writer.add(candidate)
            seen.add(key)
        counts['candidates']=writer.finish()
        publish_audit_manifest(writer.path,writer.chunks)
        write_json(dest/'preparation.json',dict(counts=dict(counts),train_sha256=file_hash(path),test_exclusion_sha256=file_hash(test),source_card=str(path.parent/'README.md'),pending=['bilingual audit','inherited overlap','source terms reconciliation']))
        print(name,counts,flush=True)

if __name__=='__main__':
    main()
