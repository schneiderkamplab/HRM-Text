import copy
import numpy as np
import pytest
from models.prelude import validate_training_contract
from models.prelude_topology import virtual_packs
from multipack_sampler import MultipackDistributedBatchSampler


def contract(world=16, gas=1):
    return dict(world_size=world, gradient_accumulation_steps=gas,
                global_batch_size=262144, total_updates=534406, lr=2e-5,
                dataset='/same/data', target_only=True, attention='causal')


def test_contract_bidirectional_explicit_only():
    old=contract(); new=contract(8,2)|{'packing_world_size':16}
    with pytest.raises(ValueError): validate_training_contract(old,new)
    validate_training_contract(old,new,allow_topology_migration=True)
    validate_training_contract(new,old|{'packing_world_size':16},allow_topology_migration=True)
    validate_training_contract(old,old|{'packing_world_size':16})
    for key,value in [('lr',1e-5),('total_updates',500000),('dataset','elsewhere'),
                      ('target_only',False),('global_batch_size',131072),('packing_world_size',8),
                      ('gradient_accumulation_steps',1),('world_size',4)]:
        with pytest.raises(ValueError):
            validate_training_contract(old,new|{key:value},allow_topology_migration=True)


@pytest.mark.parametrize('cursor',[0,145,2000])
def test_same_packs_and_cursor_at_16_and_8_ranks(cursor):
    lengths=np.random.default_rng(42).integers(1,65,2051,dtype=np.int64)
    def sampler(rank):
        return MultipackDistributedBatchSampler(lengths=lengths,batch_max_length=128,
                    num_replicas=16,rank=rank,include_partial=True,drop_last_batch=False)
    original=[list(sampler(r).iter_with_info(cursor)) for r in range(16)]
    seen=[]
    for r in range(8):
        actual=list(virtual_packs(sampler(r),8,cursor))
        assert len(actual)==2*len(original[r])
        for i,(ids,info) in enumerate(actual):
            expected, boundary=original[r+(i%2)*8][i//2]
            np.testing.assert_array_equal(ids,expected)
            assert info==boundary|{'virtual_microbatch_last':i%2==1}
            seen.extend(ids.tolist())
    assert sorted(seen)==list(range(cursor,len(lengths)))


def test_virtual_tail_only_flushes_after_last_microbatch(tmp_path):
    import json
    from dataset_new import V1Dataset,V1DatasetConfig
    (tmp_path/'epoch_0').mkdir()
    (tmp_path/'metadata.json').write_text(json.dumps(dict(tokenizer_info={'vocab_size':64},max_seq_len=8,total_length=14)))
    np.save(tmp_path/'tokens.npy',np.arange(14,dtype=np.int32))
    for key,a in dict(inst_start=[0,7],inst_len=[2,2],resp_start=[2,9],resp_len=[5,5]).items():
        np.save(tmp_path/'epoch_0'/f'{key}.npy',np.array(a,dtype=np.int64))
    d=V1Dataset(V1DatasetConfig(seed=0,dataset_path=str(tmp_path),batch_max_length=8,
        drop_last_batch=False,target_only=True,preserve_epoch_tail=True,rank=0,num_replicas=8,virtual_num_replicas=16))
    packs=list(d)
    assert len(packs)==2
    assert not packs[0][1]['resume_info']['epoch_end']
    assert packs[1][1]['resume_info']['epoch_end']
