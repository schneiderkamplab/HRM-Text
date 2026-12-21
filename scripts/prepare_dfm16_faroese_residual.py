"""Prepare native ITU pairs and the reviewed MMG excerpts for bilingual/source audit."""
import hashlib
from pathlib import Path
import runpy
import xml.etree.ElementTree as ET
import requests
from dfm12.io import load,rows,file_hash,write_json
from dfm14.transforms import transform
from scripts.prepare_dfm16_generation_round import Writer
from scripts.prepare_dfm16_dyna import publish_audit_manifest

BASE=Path('data/dfm16/open-work-v1-20261130/faroese-source-review-v1').resolve()


def main():
    lib=runpy.run_path('data/faroese-rl/corpus-v1/build.py')
    fo=lib['Exclusions'](lib['heldout']()[1])
    history=load(BASE/'faroese-dynaword-screen.json')
    old={key for r in history['files'] for key in r['matches']}
    missing=[];w=Writer(BASE/'residual-audit-inputs','native_source_and_answer_quality')
    for r in rows(BASE/'itu-screened.jsonl'):
        if r['id'] in old or r['id']=='dim23528' or fo.overlaps(lib['key'](r['fo'])):
            missing.append(r['id']);continue
        key='itu-fo-da:'+r['id']
        prov=dict(repo_id=r['repo'],revision=r['revision'],source_id=r['id'],license=r['license'],component='Dimmalætting')
        w.add(dict(id=key,audit_id=key,language='da',task='Faroese to Danish translation',provenance=prov,
                   messages=[dict(role='user',content='Oversæt fra færøsk til dansk.\n\n'+r['fo']),dict(role='assistant',content=r['da'])],
                   audit_context=dict(original=r['fo'],source_language='fo',target_language='da',check='Meaning, precision, natural grammar, complete standalone pair.')))
    for r in history['provisionally_reviewed_journal_shortlist']:
        payload=requests.get(f'https://huggingface.co/datasets/Setur/MMG-2026/resolve/{r["revision"]}/{r["document"]}',timeout=60)
        payload.raise_for_status()
        assert hashlib.sha1(f'blob {len(payload.content)}\0'.encode()+payload.content).hexdigest()==r['blob']
        root=ET.fromstring(payload.content);header=root.find('.//{*}teiHeader')
        provenance={k:v for k,v in r.items() if k not in ('passage','training_ready')}
        provenance.update(repo_id='Setur/MMG-2026',tei_attribution_xml=ET.tostring(header,encoding='unicode'))
        val=transform(r['passage'],'fo','span-filling',provenance)
        val['id']=val['audit_id']='mmg-fo:'+val['id'];w.add(val)
    w.finish()
    chunks=[dict(c,input=str(w.path/c['input']),job_id='fo-residual-'+c['job_id']) for c in w.chunks]
    publish_audit_manifest(w.path,chunks)
    write_json(w.path/'selection.json',dict(withheld_ids=missing,source_history_sha256=file_hash(BASE/'faroese-dynaword-screen.json'),rows=sum(c['rows'] for c in chunks)))


if __name__=='__main__':main()
