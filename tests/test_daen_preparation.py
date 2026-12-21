import json
from pathlib import Path
import sys
import numpy as np
import pytest
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from prepare_daen_sources import decision,category
from daen_language import screen
import tokenize_dfm15_daen as runner

@pytest.mark.parametrize('name,expected',[
    ('opus_da_en_repaired__part','include'),('dfm12-opus-da-de__part','exclude'),
    ('oliverkinch_machine_translation_da_uk__part','exclude'),
    ('dfm14-en-translation-r1__part','row_check'),('dfm14-en-instruction-r1__part','include'),
    ('dfm14-ja-instruction-r1__part','exclude'),('gsm-symbolic-en-train__part','include')])
def test_source_policy(name,expected):assert decision(name)[0]==expected

@pytest.mark.parametrize('name,expected',[
    ('dfm13_dala_v2_compact_fi_baseline_acceptability__part','exclude'),
    ('dfm13_dala_v2_compact_da_baseline_correction__part','include'),
    ('dfm13_wave3_baltic_euroblocks__part','exclude'),
    ('dfm14-fr-translation-r1__part','exclude')])
def test_versioned_language_packages(name,expected):assert decision(name)[0]==expected

def test_mixed_metadata_is_not_english_only():
    assert decision('mixed',{'language':'en','source_languages':['en','fr']})[0]=='row_check'

def test_category_is_not_filename_extension_or_answer_substring():
    assert category('math-answer-conditioning-en')=='math'
    assert category('transformations-english-danish__part.jsonl')=='prose'
    assert category('nemotron_swe_repaired__part.jsonl')=='code'
    assert category('dfm8-synthetic-constrained-format-following__part.jsonl')=='structured'

def test_language_and_tool_syntax():
    e=dict(name='mixed',decision='row_check',basis='unknown')
    p='<bos><|turn>user\nPlease fetch the current weather forecast for Copenhagen.<turn|>\n<|turn>model\n'
    r='<|tool_call>call:weather{city:<|"|>Copenhagen<|"|>,country:<|"|>DK<|"|>}<tool_call|>'
    assert screen(p,r,e)[0]
    assert not screen('<|turn>user\nVeuillez expliquer cette histoire en français avec plusieurs exemples détaillés.',r,e)[0]
    assert screen('<|turn>user\nForklar hvordan denne funktion virker og giv et eksempel.','42',e)[0]

def test_template_scaffolding_cannot_admit_unknown_content():
    e=dict(name='mixed',decision='row_check',basis='unknown')
    assert not screen('<|turn>system\nYou are a helpful assistant who answers questions clearly.<turn|>\n<|turn>user\nx', '42',e)[0]

def test_retokenization_keeps_boundaries_and_receipts(tmp_path):
    tok=Tokenizer.from_file('exports/dfm11_XXL_wide_step_450000_ema_hf/tokenizer.json')
    prompt='<bos><|turn>user\nFind summen af 2 og 3.<turn|>\n<|turn>model\n'
    response='<|channel>thought\n2 + 3 = 5.<channel|>5<turn|>\n'
    pi=tok.encode(prompt,add_special_tokens=False).ids;ri=tok.encode(response,add_special_tokens=False).ids
    entry=dict(name='test-en',start=0,end=len(pi+ri),decision='include',language='en',basis='test')
    runner.STATE.update(root=tmp_path,old=tok,new=tok,entries=[entry],ends=np.array([entry['end']]),
        tokens=np.array(pi+ri),arrays={k:np.array([v]) for k,v in zip(runner.FIELDS,[0,len(pi),len(pi),len(ri)])},epoch=0)
    result=runner.work((0,1));assert result['rows']==1
    p=tmp_path/'tokenized/epoch_0/part-000000000000-000000000001'
    assert np.load(p/'inst_len.npy')[0]==len(pi)
    assert np.load(p/'resp_len.npy')[0]==len(ri)
    assert tok.decode(np.load(p/'tokens.npy').tolist(),skip_special_tokens=False)==prompt+response
    assert runner.work((0,1))==result
    with (p/'tokens.npy').open('r+b') as f:f.seek(-1,2);f.write(b'\xff')
    with pytest.raises(ValueError,match='integrity'):runner.work((0,1))
