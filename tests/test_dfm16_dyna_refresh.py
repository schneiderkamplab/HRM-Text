import pytest
from scripts.prepare_dfm16_dyna_refresh import adapt,fingerprint,split_allowed,signature

def source(component,language='is',split='train_id_only',adaptation='preserve_messages'):
 return dict(component=component,language=language,split_filter=split,adaptation=adaptation)

def row(identifier='iceec-correction_train_01',prompt='Rätta texten',answer='Rätt text'):
 return dict(id=identifier,messages=[dict(role='user',content=prompt),dict(role='assistant',content=answer)])

def test_original_split_required_and_unknown_fails_closed():
 for c in ['iceec-correction','greynir-parsing','massive','farpahc-parsing','icelandic-arc-challenge']:
  assert split_allowed(c,c+'_train_0001')
  for part in ['test','dev','validation','unlabelled']:assert not split_allowed(c,c+'_'+part+'_0001')
 assert split_allowed('multi-zebra-logic','multi-zebra-logic_dataset_fo_hus_2x3_5rh_train_0001')
 assert not split_allowed('multi-zebra-logic','multi-zebra-logic_dataset_fo_hus_2x3_5rh_test_0001')
 with pytest.raises(ValueError):split_allowed('unknown','unknown_train_1')

def test_held_out_never_converted():
 with pytest.raises(ValueError,match='not_verified_original_train'):adapt(row('iceec-correction_test_1'),source('iceec-correction'))

def test_gatitos_only_changes_impossible_surrounding_contract():
 r=row('x','Translate the English text into Faroese. Return all supplied Faroese translations as a JSON array of strings, in the order supplied, and nothing else.\n\ncat','["ketta"]')
 out=adapt(r,source('gatitos-translation','fo','unsplit','gatitos_valid_alternatives_request'))
 assert out[0]['content'].endswith('\n\ncat');assert 'source order' not in out[0]['content'];assert out[1]==r['messages'][1];assert r['messages'][0]['content']!=out[0]['content']

def test_no_silent_removal_of_wiki_markup_or_control_tokens():
 with pytest.raises(ValueError,match='unresolved_wikipedia'):adapt(row(answer='{{Infobox}} text'),source('muri-it-wikipedia',split='unsplit'))
 with pytest.raises(ValueError,match='embedded_native'):adapt(row(answer='<|turn>model'),source('iceec-correction'))

def test_fingerprint_preserves_format_and_roles_normalizes_unicode():
 a=row(prompt='café')['messages'];b=row(prompt='cafe\u0301')['messages'];assert fingerprint(a)==fingerprint(b)
 assert fingerprint(row(answer='  x')['messages'])!=fingerprint(row(answer='x')['messages'])
 assert fingerprint(row(answer='a\nb')['messages'])!=fingerprint(row(answer='a b')['messages'])

def test_short_target_signature_is_defined_and_length_sensitive():
 assert signature([1],[2])==signature([1],[2])
 assert signature([1],[2])!=signature([1],[2,2])

def test_vector_prefilter_matches_scalar_and_ignores_unrelated_tokens():
 import numpy as np
 from scripts.dedup_dfm16_dyna_refresh import signatures
 tokens=np.array([1,2,3,4,9,8,7,6,5,4,3,2,11,12],dtype=np.uint32)
 a={k:np.array(v,dtype=np.uint64) for k,v in dict(inst_start=[0,8],inst_len=[4,2],resp_start=[4,10],resp_len=[4,4]).items()}
 assert signatures(a,tokens,np.array([0,1])).tolist()==[signature([1,2,3,4],[9,8,7,6]),signature([5,4],[3,2,11,12])]

def test_icelandic_gatitos_keeps_native_request_and_exact_answer():
 r=row('x','Þýddu enska textann yfir á íslensku. Skilaðu öllum íslensku þýðingunum sem fylgja sem JSON-fylki af strengjum, í þeirri röð sem þær eru gefnar, og engu öðru.\n\nicelandic','["íslenska"]')
 out=adapt(r,source('gatitos-translation','is','unsplit','gatitos_valid_alternatives_request'))
 assert out[0]['content'].startswith('Þýddu enska textann');assert out[0]['content'].endswith('\n\nicelandic');assert 'í þeirri röð' not in out[0]['content'];assert out[1]==r['messages'][1]

def test_inherited_target_removal_keeps_novel_later_turn():
 from scripts.stage_dfm16_dyna_novel import novel_indices
 r={'target_fingerprints':[{'target_message_index':1,'sha256':'old'},{'target_message_index':3,'sha256':'new'}]}
 assert novel_indices(r,{'old'})==[3]
 assert novel_indices(r,{'old','new'})==[]

def test_only_accepted_target_owner_consumes_duplicate():
 from scripts.finish_dfm16_dyna_refresh import select_accepted_targets
 r={'eligible_target_message_indices':[1,3],'target_fingerprints':[{'target_message_index':1,'sha256':'a'},{'target_message_index':3,'sha256':'b'}]};seen=set()
 # Caller deliberately does not call selection for a rejected verdict.
 assert seen==set()
 assert select_accepted_targets(r,seen)==[1,3]
 assert select_accepted_targets(r,seen)==[]

def test_epoch_backed_inherited_math_scan_uses_declared_ranges(tmp_path,monkeypatch):
 import hashlib,numpy as np
 import scripts.dedup_dfm16_dyna_refresh as d
 from dfm12.io import write_json
 base=tmp_path/'pool';base.mkdir();tokens=np.array([1,2,3,4,1,2,3,4],dtype=np.int32);np.save(base/'tokens.npy',tokens)
 for epoch in range(3):
  part=base/f'epoch_{epoch}';part.mkdir()
  for k,v in dict(inst_start=[0,4],inst_len=[2,2],resp_start=[2,6],resp_len=[2,2]).items():np.save(part/(k+'.npy'),np.array(v,dtype=np.uint64))
 h=hashlib.sha256(tokens[:4].astype(np.uint32).tobytes()).hexdigest();target=tmp_path/'targets.json';write_json(target,[dict(signature=signature([1,2],[3,4]),sha256=h)])
 real_load=d.load
 monkeypatch.setattr(d,'ROOT',tmp_path)
 monkeypatch.setattr(d,'load',lambda p: {'entries':[dict(path=str(base),start=4,end=8)]} if str(p)=='data/dfm15-daen/v1/sources.json' else real_load(p))
 d.init(target,'test-pin');result=d.scan((0,str(base)))
 assert result['status']=='complete';assert result['targets']==3
 assert {(r['epoch'],r['index']) for r in result['matches']}=={(0,1),(1,1),(2,1)}
