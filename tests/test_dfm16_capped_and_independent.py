import json
from pathlib import Path
from collections import Counter
from scripts.prepare_dfm16_multisynt_capped import plan,BASE
from scripts.prepare_dfm16_multisynt import sampled_ordinals
from scripts import run_dfm16_independent_audits as independent
from dfm12.io import write_json,file_hash

def test_caps_are_total_and_english_is_reference_only():
 jobs=plan(json.loads((BASE/'file-plan.json').read_text())['jobs']);counts=Counter()
 for j in jobs:counts[j['repo'].split('/')[-1]]+=j['source_row_cap']
 assert counts['MT-Reasoning']==200000
 assert counts['MT-Reasoning-Prompts']==50000
 assert counts['MT-Nemotron-CC']+counts['MT-HPLT2c']==250000
 assert all(j['language']!='en' for j in jobs)
 assert jobs==plan(list(reversed(json.loads((BASE/'file-plan.json').read_text())['jobs'])))

def test_sampling_is_bounded_unique_and_repeatable():
 assert len(sampled_ordinals(100,10,7))==10
 assert sampled_ordinals(100,10,7)==sampled_ordinals(100,10,7)
 assert sampled_ordinals(3,10,7)=={0,1,2}
 assert sampled_ordinals(100,0,7)==set()

def test_independent_inputs_preserve_source_and_reject_missing_receipts(tmp_path,monkeypatch):
 src=tmp_path/'source';out=tmp_path/'results';src.mkdir();out.mkdir()
 raw=dict(id='a',audit_id='a',language='fo',messages=[dict(role='user',content='Translate this native source')],verification={'kind':'reference_review'})
 f=src/'chunk.jsonl';f.write_text(json.dumps(raw)+'\n');c=dict(job_id='one',input=f.name,sha256=file_hash(f),rows=1,task='translation')
 write_json(src/'manifest.json',dict(chunks=[c,dict(c,job_id='unfinished')]))
 d=out/'one';d.mkdir();candidate=dict(messages=raw['messages']+[dict(role='assistant',content='Translation')])
 journal=d/'results.jsonl';journal.write_text(json.dumps(dict(audit_id='a',review={'decision':'accept'},candidate=candidate))+'\n')
 write_json(d/'receipt.json',dict(input_sha256=c['sha256'],results_sha256=file_hash(journal),model='google/gemma-4-26B-A4B-it',rows=1))
 monkeypatch.setattr(independent,'ROOT',tmp_path/'independent')
 monkeypatch.setattr(independent,'campaigns',lambda:iter([('parallel',src,out,True)]))
 assert independent.prepare()==1
 info=json.loads((independent.ROOT/'preparation.json').read_text())
 assert info['independent_model'] and info['judge']!='google/gemma-4-26B-A4B-it'
 assert info['holds'][0]['reason']=='incomplete_primary_chunk'
 manifest=json.loads((independent.ROOT/'inputs/manifest.json').read_text())
 target=json.loads((independent.ROOT/'inputs'/manifest['chunks'][0]['input']).read_text())
 assert target['messages']==candidate['messages'] and target['language']=='fo'

def test_provenance_gate_requires_explicit_pinned_eligibility(tmp_path):
 from scripts.watch_dfm16_gated_gpu_work import cleared
 m=tmp_path/'manifest.json';r=tmp_path/'clearance.json'
 write_json(m,{'chunks':[]})
 assert not cleared(r,m)
 write_json(r,dict(status='complete',manifest_sha256=file_hash(m),eligible=False))
 assert not cleared(r,m)
 write_json(r,dict(status='complete',manifest_sha256='wrong',eligible=True))
 assert not cleared(r,m)
 write_json(r,dict(status='complete',manifest_sha256=file_hash(m),eligible=True))
 assert cleared(r,m)

def test_multiple_selected_document_windows_keep_ordinal_selection(tmp_path,monkeypatch):
 import pyarrow as pa
 import pyarrow.parquet as pq
 from types import SimpleNamespace
 from scripts import prepare_dfm16_multisynt as adapter
 f=tmp_path/'source.parquet';pq.write_table(pa.Table.from_pylist([{'id':str(i),'text':'source text'} for i in range(10)]),f)
 monkeypatch.setattr(adapter,'ROOT',tmp_path/'output')
 monkeypatch.setattr(adapter,'R',SimpleNamespace(tokenizer=None),raising=False)
 monkeypatch.setattr(adapter,'fetch',lambda *args:f)
 monkeypatch.setattr(adapter,'english_index',lambda job:None)
 monkeypatch.setattr(adapter,'native_count',lambda row:10)
 monkeypatch.setattr(adapter.transforms,'window',lambda *args,**kw:'complete selected text window')
 monkeypatch.setattr(adapter.transforms,'transform',lambda text,language,task,provenance:dict(language=language,task=task,messages=[{'role':'user','content':text},{'role':'assistant','content':'answer'}]))
 result=adapter.process(dict(repo='MultiSynt/MT-HPLT2c',revision='pin',file='data/test.parquet',language='de',source_row_cap=3))
 assert result['counts']['rows']==3 and result['counts']['candidates']==3
 assert sum(c['rows'] for c in result['audit_chunks'])==3
