from collections import Counter,defaultdict,OrderedDict
from pathlib import Path
import sys
import numpy as np
import pytest
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from prepare_daen_source_pool import first_rule,selected_rule
from index_daen_token_cache import CACHE_DTYPE
import tokenize_daen_source_pool as pool

def test_caps_and_repeats_are_sampling_controls_not_pool_selection():
    r=first_rule('source__part',[dict(prefix='source__',max_per_file=1,repeat=7)])
    assert selected_rule(r)
    assert not selected_rule(dict(repeat=0))
    assert not selected_rule(dict(max_per_file=0))

def test_cache_requires_all_four_original_boundaries():
    index=np.zeros(1,dtype=CACHE_DTYPE)
    for f,v in zip(['key','ilen','rstart','rlen'],[100,20,120,30]):index[f]=v
    queries=np.array([[100,20,120,30],[100,20,120,31],[100,21,120,30],[100,20,121,30]],dtype=np.uint64)
    matches,_=pool.cache_matches(index,queries)
    assert matches.tolist()==[True,False,False,False]
    fast,_=pool.cache_matches(index,queries,np.ascontiguousarray(index['key']))
    assert np.array_equal(matches,fast)

def test_replacements_do_not_match_shortened_sampled_variants():
    rows=np.array([[100,20,120,30],[100,20,120,31]],dtype=np.uint64)
    old=rows[:1].copy();new=np.array([[1000,21,1021,32]],dtype=np.uint64)
    assert pool.first_policy_match(rows,old,new)==1
    assert rows.tolist()==[[1000,21,1021,32],[100,20,120,31]]

def test_cached_variant_does_not_transfer_different_language_policy(monkeypatch):
    entry=dict(decision='row_check',category='math',start=0,end=100)
    monkeypatch.setattr(pool,'fresh_bytes',lambda c,e:(None,'ambiguous_language'))
    monkeypatch.setattr(pool,'cached_bytes',lambda r:pytest.fail('must recheck parent policy'))
    counts=Counter()
    assert pool.choose_bytes(np.array([1000,20,1020,30]),entry,object(),counts)==(None,'ambiguous_language')
    assert counts['fresh_policy_boundary']==1

@pytest.mark.parametrize('fast',[True,False])
def test_slow_cache_is_bypassed(monkeypatch,fast):
    entry=dict(decision='include',category='math');key=('include','math',128)
    pool.STATE.clear();pool.STATE['benchmarks']=defaultdict(list,{key:[(.001,.02) if fast else (.02,.001)]*8})
    called=[]
    monkeypatch.setattr(pool,'cached_bytes',lambda r:(called.append('cache') or (b'1234',b'5678')))
    monkeypatch.setattr(pool,'fresh_bytes',lambda c,e:(called.append('fresh') or ((b'1234',b'5678'),'fresh')))
    counts=Counter();pool.choose_bytes(np.array([0,2,2,2]),entry,object(),counts)
    assert called==['cache' if fast else 'fresh']

def test_full_source_pool_is_not_capped_or_repeated(tmp_path):
    old=Tokenizer.from_file('exports/dfm11_XXL_wide_step_450000_ema_hf/tokenizer.json')
    new=Tokenizer.from_file('data_io/trained_tokenizers/mimir_mini_dfm15_daen/tokenizer.json')
    source=tmp_path/'source';source.mkdir();arrays={k:[] for k in pool.FIELDS};tokens=[]
    for answer in ['five','six','seven']:
        for f,text in [('inst','<bos><|turn>user\nPlease give the answer in English.<turn|>\n<|turn>model\n'),('resp',answer+'<turn|>\n')]:
            ids=old.encode(text,add_special_tokens=False).ids;arrays[f+'_start'].append(len(tokens));arrays[f+'_len'].append(len(ids));tokens.extend(ids)
    for k,v in arrays.items():np.save(source/(k+'.npy'),np.array(v,dtype=np.uint64))
    np.save(source/'tokens.npy',np.array(tokens,dtype=np.uint32))
    np.save(source/'valid.npy',np.array([1,1,0],dtype=np.uint8))
    entry=dict(name='test-source',path=str(source),start=0,decision='include',language='en',category='prose',
        valid_path=str(source/'valid.npy'),selection_pins=[],sampling_rule=dict(max_per_file=1,repeat=7),
        index_stats={k:dict(bytes=(source/(k+'.npy')).stat().st_size,mtime_ns=(source/(k+'.npy')).stat().st_mtime_ns) for k in arrays})
    pool.STATE.clear();pool.STATE.update(root=tmp_path/'output',old=old,new=new,tokens=np.array(tokens),cache=None,
        cache_allowed=False,lru=OrderedDict(),maps=[],benchmarks=defaultdict(list))
    result=pool.source_work(entry);assert result['rows']==2 and result['source_rows']==3
    p=tmp_path/'output/tokenized/test-source';assert np.load(p/'source_rows.npy').tolist()==[0,1]
    assert np.load(p/'selection_status.npy').tolist()==[3,3,1]
    assert len(np.load(p/'tokens.npy'))==sum(np.load(p/(k+'.npy')).sum() for k in ['inst_len','resp_len'])
    assert pool.source_work(entry)==result
