import asyncio
from pathlib import Path
import pytest
from dfm12.io import write_json
from scripts import run_dfm16_prepared_audits as campaign
from scripts.replay_dfm16_glm_recovery import Replay,ReplayBlocked,Calls
from scripts.dfm16_story_calibration import immutable

@pytest.mark.parametrize('pause_dyna',[False,True])
def test_multisynt_pause_skips_full_manifests_without_blocking_other_sources(tmp_path,monkeypatch,pause_dyna):
 monkeypatch.setattr(campaign,'ROOT',tmp_path)
 for family in ('dyna-raw','atlas'):
  write_json(tmp_path/family/('preparation-status.json' if family=='atlas' else 'status.json'),{'phase':'complete'})
  write_json(tmp_path/family/('full-dolci-eu-with-fo-nn' if family=='atlas' else 'audit-inputs')/'manifest.json',{})
 write_json(tmp_path/'multisynt/status.json',{'phase':'preparing'})
 write_json(tmp_path/'multisynt/subsampling-required.json',{})
 write_json(tmp_path/'multisynt/MT-Reasoning-Prompts/generation-inputs/manifest.json',{})
 if pause_dyna:
  write_json(tmp_path/'dyna-raw/subsampling-required.json',{})
  write_json(tmp_path/'dyna-raw/status.json',{'phase':'paused_for_subsampling'})
 selected=[]
 monkeypatch.setattr(campaign,'alias',lambda src,dst:selected.append(src) or 1)
 monkeypatch.setattr(campaign,'command',lambda kind,root,output:['audit',str(output)])
 def execute(cmd,check):write_json(Path(cmd[1])/'pipeline/state.json',{'phase':'complete'})
 monkeypatch.setattr(campaign.subprocess,'run',execute)
 monkeypatch.setattr(campaign.time,'sleep',lambda _:pytest.fail('Paused MultiSynt blocked unrelated work'))
 campaign.run()
 assert len(selected)==(1 if pause_dyna else 2) and all('multisynt' not in p.relative_to(tmp_path).parts for p in selected)
 if pause_dyna:assert selected==[tmp_path/'atlas/full-dolci-eu-with-fo-nn']

def test_replay_missing_stage_never_writes_intent(tmp_path):
 a=Replay(tmp_path,tmp_path,'offline')
 with pytest.raises(ReplayBlocked):a.begin({'id':'fixture'},'initial',0,{})
 assert not list(tmp_path.rglob('*.json'))

def test_replay_immutable_never_creates_missing_artifact(tmp_path):
 with pytest.raises(ReplayBlocked):asyncio.run(Calls().call(immutable,tmp_path/'missing.json',{}))
 assert not (tmp_path/'missing.json').exists()
