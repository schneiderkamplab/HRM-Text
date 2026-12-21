import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import pytest
from dfm12.io import write_json,file_hash,load
from scripts.run_dfm16_parallel_generation import run

def test_only_source_accepts_generate_and_resume_cannot_change_selection():
 with TemporaryDirectory() as d:
  root=Path(d);source=root/'source-audit';source.mkdir()
  write_json(source/'manifest.json',dict(chunks=[dict(job_id='source')]))
  write_json(source/'audit/pipeline/state.json',dict(phase='complete'))
  g=root/'all-generation';g.mkdir();f=g/'input.jsonl';f.write_text(''.join(json.dumps(dict(id=k,audit_id=k))+'\n' for k in ['keep','reject']))
  write_json(g/'manifest.json',dict(chunks=[dict(input='input.jsonl',sha256=file_hash(f))]));write_json(g/'tokenizer.json',{})
  write_json(root/'results/pipeline/state.json',dict(phase='complete',counts={'accept':1}))
  with patch('scripts.run_dfm16_parallel_generation.subprocess.run'),patch('scripts.run_dfm16_parallel_generation.verified_rows',return_value=([dict(audit_id='keep')],{})):
   run(root);run(root)
  m=load(root/'selected-generation/manifest.json');assert sum(c['rows'] for c in m['chunks'])==1
  row=json.loads((root/'selected-generation'/m['chunks'][0]['input']).read_text());assert row['audit_id']=='keep'
  with patch('scripts.run_dfm16_parallel_generation.subprocess.run'),patch('scripts.run_dfm16_parallel_generation.verified_rows',return_value=([dict(audit_id='reject')],{})):
   with pytest.raises(RuntimeError,match='Selection changed'):run(root)
