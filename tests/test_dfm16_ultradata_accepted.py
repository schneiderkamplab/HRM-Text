import json
import pytest
from dfm12.io import write_json,file_hash
from scripts.prepare_dfm16_ultradata_accepted import verified_rows,MODEL,POLICY

def fixture(root):
 rows=[dict(audit_id=x,messages=[dict(role='assistant',content=x)]) for x in ['a','b','c']]
 src=root/'input.jsonl';src.write_text(''.join(json.dumps(r)+'\n' for r in rows));folder=root/'audit/job';folder.mkdir(parents=True)
 results=[dict(audit_id='a',policy=POLICY,status='reviewed',review=dict(decision='accept')),dict(audit_id='b',policy=POLICY,status='reviewed',review=dict(decision='reject')),dict(audit_id='c',policy=POLICY,status='infrastructure_or_invalid_review')]
 dest=folder/'results.jsonl';dest.write_text(''.join(json.dumps(r)+'\n' for r in results));write_json(folder/'receipt.json',dict(input_sha256=file_hash(src),results_sha256=file_hash(dest),model=MODEL,policy=POLICY,policies=[POLICY],rows=3,counts=dict(accept=1,reject=1,infrastructure_or_invalid_review=1)))
 return dict(input='input.jsonl',sha256=file_hash(src),job_id='job',rows=3)

def test_only_accepted_rows_survive_and_all_outcomes_count(tmp_path):
 chunk=fixture(tmp_path);rows,counts=verified_rows(chunk,tmp_path)
 assert [r['audit_id'] for r in rows]==['a'];assert sum(counts.values())==3

def test_changed_input_cannot_reuse_receipt(tmp_path):
 chunk=fixture(tmp_path);(tmp_path/'input.jsonl').write_text('{}\n')
 with pytest.raises(ValueError,match='Input hash'):verified_rows(chunk,tmp_path)

def test_duplicate_result_id_rejected_even_with_updated_hash(tmp_path):
 chunk=fixture(tmp_path);p=tmp_path/'audit/job/results.jsonl';lines=p.read_text().splitlines();p.write_text('\n'.join([lines[0],lines[0],lines[2]])+'\n');r=tmp_path/'audit/job/receipt.json';v=json.loads(r.read_text());v['results_sha256']=file_hash(p);write_json(r,v)
 with pytest.raises(ValueError,match='ID/count'):verified_rows(chunk,tmp_path)

@pytest.mark.parametrize('reasoning',['','unfinished reasoning without an answer'])
def test_toolmind_empty_assistant_turn_is_withheld(reasoning):
 from scripts.prepare_dfm16_toolmind_accepted import validate_native
 row={'messages':[dict(role='user',content='Question'),dict(role='assistant',content='',reasoning_content=reasoning)],'tools':[]}
 with pytest.raises(ValueError,match='empty_assistant_turn'):validate_native(row)

@pytest.mark.parametrize('selected',[None,1])
def test_swesmith_requires_explicit_final_target(selected):
 from scripts.prepare_dfm16_toolmind_accepted import validate_native
 row=dict(messages=[dict(role='user',content='First'),dict(role='assistant',content='Earlier'),dict(role='user',content='Next'),dict(role='assistant',content='Selected')],provenance={'repo_id':'SWE-bench/SWE-smith-trajectories'},target_message_index=selected)
 with pytest.raises(ValueError,match='explicitly select final'):validate_native(row)
