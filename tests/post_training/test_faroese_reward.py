import pytest
from post_training.faroese.reward import RewardConfig,reward

CLEAN={'finding_groups':[]}
def finding(code='local-fo-recurring-time'):
 return {'error':['Hvert',0,5,code]}
def score(**kwargs):
 args=dict(source='Every morning she reads.',text='Hvønn morgun lesur hon.',semantic='accept',quality=4,checker=CLEAN)
 args.update(kwargs);return reward(**args)

def test_semantic_defect_cannot_be_compensated_by_fluency():
 assert score(semantic='reject')['reward']<=-.5

def test_unknown_is_masked_not_zero():
 for key in ('semantic','quality','checker'):
  r=score(**{key:None});assert r['reward'] is None and r['status']=='unresolved' and not r['admit']

def test_contract_failure_is_not_model_dependency():
 assert score(text='',semantic=None,quality=None,checker=None)['reward']==-1
 assert score(text=' EVERY morning SHE reads. ')['reward']==-1

def test_overlapping_findings_count_once():
 ck={'finding_groups':[{'findings':[finding(),finding('local-fo-helmet')]}]}
 r=score(checker=ck);assert r['weighted_errors']==1
 assert r['reward']<score()['reward']

def test_unvalidated_dictionary_or_dala_rules_do_not_penalize():
 for code in ('typo','local-dala-adjective-case-99'):
  assert score(checker={'finding_groups':[{'findings':[finding(code)]}]})['reward']==score()['reward']

def test_invalid_config_and_threshold_boundary():
 with pytest.raises(ValueError):score(config=RewardConfig(semantic_weight=2))
 assert score(config=RewardConfig(threshold=1))['admit']

def test_quality_ablation_and_bounds():
 for sem in ('accept','reject'):
  for g in range(5):
   assert -1<=score(semantic=sem,quality=g)['reward']<=1
 assert score(quality=0,config=RewardConfig(judge_weight=0))['reward']==score(quality=4,config=RewardConfig(judge_weight=0))['reward']

def test_contradictory_evidence_and_disagreement_are_unresolved():
 from scripts.calibrate_faroese_reward import features
 rows=[{'id':'x'}]
 ck={'x':CLEAN}
 def observations(sem):
  return {**{f'x:semantic:{i}':s for i,s in enumerate(sem)},**{f'x:quality:{i}':4 for i in range(3)}}
 assert features(rows,observations(['reject']*3),{'x':'no defect'},{'x':'accept'},ck)['x']['semantic'] is None
 assert features(rows,observations(['reject']*3),{'x':'alleged change'},{'x':'reject'},ck)['x']['semantic'] is None
 assert features(rows,observations(['accept','reject','accept']),{}, {},ck)['x']['semantic'] is None
 assert features(rows,observations(['reject']*3),{'x':'supported change'},{'x':'accept'},ck)['x']['semantic']=='reject'

def test_missing_required_quality_vote_does_not_get_imputed():
 from scripts.calibrate_faroese_reward import features
 obs={**{f'x:semantic:{i}':'accept' for i in range(3)},'x:quality:0':4,'x:quality:1':None,'x:quality:2':4}
 assert features([{'id':'x'}],obs,{}, {},{'x':CLEAN})['x']['quality'] is None
