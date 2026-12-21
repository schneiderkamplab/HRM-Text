from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from prepare_daen_sources import save
import finish_daen_source_pool_sharded as sh

def interrupted(tmp_path,raw_tokens):
    p=tmp_path/'interrupted';p.mkdir()
    for k,v in zip(sh.FIELDS,[[0,3,8],[1,2,1],[1,5,9],[2,3,2]]):np.save(p/(k+'.building.npy'),np.array(v,dtype=np.uint64))
    np.save(p/'source_rows.building.npy',np.array([0,2,4],dtype=np.uint64))
    np.save(p/'selection_status.npy',np.array([3,2,3,2,3],dtype=np.uint8))
    np.arange(raw_tokens,dtype=np.uint32).tofile(p/'tokens.raw')
    save(p/'progress.json',dict(kept=3,processed=5,source_rows=5,tokens=11,elapsed_seconds=10))
    return p

def piece(p,start,end,row,values):
    p.mkdir(parents=True);np.save(p/'tokens.npy',np.array(values,dtype=np.uint32))
    for k,v in zip(sh.FIELDS,[0,1,1,len(values)-1]):np.save(p/(k+'.npy'),np.array([v],dtype=np.uint64))
    np.save(p/'source_rows.npy',np.array([row],dtype=np.uint64));status=np.full(end-start,2,dtype=np.uint8);status[row-start]=3
    np.save(p/'selection_status.npy',status)
    save(p/'complete.json',dict(start=start,end=end,rows=1,tokens=len(values),source_rows=5,over_4097=0,counts={},reasons={},files=sh.pins(p)))

def test_recover_only_complete_persisted_rows(tmp_path):
    p=interrupted(tmp_path,7);out=tmp_path/'prefix'
    r=sh.recover_prefix(p,dict(source_rows=5),out)
    assert (r['end'],r['rows'],r['tokens'])==(2,1,3)
    assert np.load(out/'tokens.npy').tolist()==[0,1,2]
    assert np.load(out/'selection_status.npy').tolist()==[3,2]
    assert sh.recover_prefix(p,dict(source_rows=5),out)==r

def test_completed_checkpoint_ignores_later_uncommitted_bytes(tmp_path):
    p=interrupted(tmp_path,15);out=tmp_path/'prefix'
    r=sh.recover_prefix(p,dict(source_rows=5),out)
    assert (r['end'],r['rows'],r['tokens'])==(5,3,11)
    assert len(np.load(out/'tokens.npy'))==11

def test_merge_preserves_source_order_and_sampling_policy(tmp_path):
    prefix=tmp_path/'prefix';sh.recover_prefix(interrupted(tmp_path,7),dict(source_rows=5),prefix)
    a,b=tmp_path/'a',tmp_path/'b';piece(a,2,4,2,[100,101,102]);piece(b,4,5,4,[200,201])
    e=dict(name='source',source_rows=5,sampling_rule=dict(max_per_file=1,repeat=7),path='original')
    result=sh.merge_source(tmp_path,dict(entry=e,pieces=list(map(str,[prefix,a,b]))))
    p=tmp_path/'tokenized/source';assert result['rows']==3
    assert np.load(p/'tokens.npy').tolist()==[0,1,2,100,101,102,200,201]
    assert np.load(p/'source_rows.npy').tolist()==[0,2,4]
    assert np.load(p/'inst_start.npy').tolist()==[0,3,6]

def test_merge_refuses_missing_rows(tmp_path):
    a=tmp_path/'a';piece(a,1,5,2,[1,2])
    e=dict(name='source',source_rows=5,sampling_rule={},path='original')
    with pytest.raises(ValueError,match='missing shard'):sh.merge_source(tmp_path,dict(entry=e,pieces=[str(a)]))
