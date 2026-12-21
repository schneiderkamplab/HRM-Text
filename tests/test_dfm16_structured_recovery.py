import json
from dfm12.io import file_hash
import scripts.prepare_dfm16_structured_recovery as recovery

def setup(tmp_path,monkeypatch):
 source=tmp_path/'old';source.mkdir();out=tmp_path/'new';out.mkdir();monkeypatch.setattr(recovery,'OLD',source);monkeypatch.setattr(recovery,'OUT',out)
 rows=[dict(id=x,audit_id=x,messages=[dict(role='user',content='Document')],schema={'$schema':'https://json-schema.org/draft/2020-12/schema','type':'integer'},provenance={}) for x in ['a','b']]
 p=source/'input.jsonl';p.write_text(''.join(json.dumps(r)+'\n' for r in rows));(source/'manifest.json').write_text('{}')
 return source,out,(0,dict(job_id='job',input='input.jsonl',rows=2,sha256=file_hash(p)))

def test_never_started_can_be_queued(tmp_path,monkeypatch):
 source,out,job=setup(tmp_path,monkeypatch);result=recovery.inspect(job)
 assert result['counts']['never_started_ready']==2

def test_partial_journal_preserved_and_unknown_budget_not_reset(tmp_path,monkeypatch):
 source,out,job=setup(tmp_path,monkeypatch);p=source/'audit/job/results.jsonl';p.parent.mkdir(parents=True)
 row=dict(audit_id='a',policy='plain-accept-reject-v2',status='reviewed',review={'decision':'accept'},attempt=2,candidate={'messages':[{'role':'assistant','content':'3'}]})
 original=(json.dumps(row)+'\n{"audit_id":').encode();p.write_bytes(original)
 result=recovery.inspect(job)
 assert result['counts']['historical_accept_schema_valid']==1
 assert result['counts']['interrupted_unknown_attempt_budget']==1
 assert result['trailing_incomplete_write_preserved'] and p.read_bytes()==original
