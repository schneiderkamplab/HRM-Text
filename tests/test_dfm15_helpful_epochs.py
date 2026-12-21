import numpy as np
from scripts.filter_dfm15_helpful_epochs import excluded

def test_source_boundaries_and_repeated_targets():
    intervals=np.array([[10,20],[30,40]],dtype=np.uint64)
    points=np.array([0,25,90],dtype=np.uint64)
    x=np.array([0,9,10,19,20,25,25,29,30,39,40,89,90,91],dtype=np.uint64)
    assert excluded(x,intervals,points).tolist()==[True,False,True,True,False,True,True,False,True,True,False,False,True,False]

def test_no_partial_exclusions_and_large_offsets():
    start=2**38
    x=np.array([start-1,start,start+1,start+2],dtype=np.uint64)
    assert excluded(x,np.array([[start,start+2]],dtype=np.uint64),np.array([],dtype=np.uint64)).tolist()==[False,True,True,False]

def test_stable_selection_matches_scalar_contract():
    rng=np.random.default_rng(12)
    x=rng.integers(0,100,size=10000,dtype=np.uint64)
    intervals=np.array([[10,20],[30,50],[70,80]],dtype=np.uint64)
    points=np.array([1,25,51,99],dtype=np.uint64)
    expected=[i for i,v in enumerate(x) if not (10<=v<20 or 30<=v<50 or 70<=v<80 or v in {1,25,51,99})]
    assert np.flatnonzero(~excluded(x,intervals,points)).tolist()==expected
