from pathlib import Path
import numpy as np
import pytest
from tokenizers import Tokenizer
from transformers import AutoTokenizer
from scripts.prelude_data import structural_map, retokenize_row

OLD=Path('/work/dfm/brainsurgery/models/gemma4_31b/tokenizer.json')
NEW=Path('data/models/prelude-gemma4-tokenizer')

@pytest.fixture(scope='module')
def codecs():
    if not OLD.exists() or not NEW.exists():
        pytest.skip('Local tokenizer bundles unavailable')
    a=Tokenizer.from_file(str(OLD));b=Tokenizer.from_file(str(NEW/'tokenizer.json'))
    return a,b,structural_map(a,b)


def test_template_native_protocol(codecs):
    t=AutoTokenizer.from_pretrained(NEW,local_files_only=True)
    assert len(t)==262145
    assert (t.bos_token_id,t.eos_token_id,t.pad_token_id)==(1,2,262144)
    messages=[{'role':'user','content':'Q'},{'role':'assistant','content':'A'}]
    direct=t.apply_chat_template(messages,tokenize=False,enable_thinking=False)
    assert direct=='<bos><|turn>user\nQ<turn|>\n<|turn>model\nA<turn|>\n'
    messages[-1]['reasoning']='R'
    thinking=t.apply_chat_template(messages,tokenize=False,enable_thinking=True)
    assert '<|channel>thought\nR\n<channel|>A' in thinking
    messages.extend([{'role':'user','content':'Q2'},{'role':'assistant','content':'A2'}])
    multi=t.apply_chat_template(messages,tokenize=False,enable_thinking=False)
    assert 'A<turn|>\n<|turn>user\nQ2' in multi
    tools=[{'type':'function','function':{'name':'f','description':'D','parameters':{'type':'object','properties':{'x':{'type':'integer'}}}}}]
    toolmessages=[{'role':'user','content':'Q'},{'role':'assistant','content':'','tool_calls':[{'id':'c','type':'function','function':{'name':'f','arguments':{'x':1}}}]},{'role':'tool','tool_call_id':'c','content':'ok'},{'role':'assistant','content':'A'}]
    rendered=t.apply_chat_template(toolmessages,tools=tools,tokenize=False,enable_thinking=False)
    assert '<|tool>declaration:f{' in rendered
    assert '<|tool_call>call:f{x:1}<tool_call|>' in rendered
    assert '<|tool_response>response:f{' in rendered
    for token,index in [('<|turn>',3),('<turn|>',4),('<|tool_call>',11),('<tool_call|>',12),('<|channel>',19)]:
        assert t.encode(token,add_special_tokens=False)==[index]


def test_source_preservation_and_first_target_eos(codecs):
    old,new,mapping=codecs
    p='<bos><|turn>user\nÆble Q<turn|>\n<|turn>model\n'
    r='<|channel>thought\nR\n<channel|>A<turn|>\n'
    prompt,target=retokenize_row(old.encode(p,add_special_tokens=False).ids,
                               old.encode(r,add_special_tokens=False).ids,old,new,mapping)
    assert new.decode(prompt.tolist(),skip_special_tokens=False)==p
    assert new.decode(target.tolist(),skip_special_tokens=False)==r+'<eos>'
    inputs=np.concatenate([prompt,target[:-1]])
    labels=np.concatenate([np.full(len(prompt)-1,-100),target])
    assert len(inputs)==len(labels)
    assert labels[len(prompt)-1]==target[0]
    assert labels[-1]==2
    assert np.all(labels[:len(prompt)-1]==-100)


def test_preserve_malformed_native_tool_text(codecs):
    # No semantic rewrite: even source serialization defects stay identical.
    old,new,mapping=codecs
    p='<bos><|turn>user\nQ<turn|>\n<|turn>model\n'
    r='<|tool_call>call:f{x="a"}<tool_call|><|tool_response>'
    _,target=retokenize_row(old.encode(p,add_special_tokens=False).ids,
                           old.encode(r,add_special_tokens=False).ids,old,new,mapping)
    assert new.decode(target.tolist(),skip_special_tokens=False)==r+'<eos>'


def test_epoch_tail_no_rows_dropped():
    from multipack_sampler import MultipackDistributedBatchSampler
    lengths=np.array([3,4,2],dtype=np.int64)
    seen=[]
    for rank in range(4):
        sampler=MultipackDistributedBatchSampler(batch_max_length=16,lengths=lengths,
            num_replicas=4,rank=rank,include_partial=True,drop_last_batch=False)
        batches=list(sampler.iter_with_info())
        assert len(batches)==1
        seen.extend(batches[0][0].tolist())
    assert sorted(seen)==[0,1,2]


def test_empty_tail_rank_and_actual_dataset_shift(tmp_path):
    from dataset_new import V1Dataset,V1DatasetConfig
    import json
    np.save(tmp_path/'tokens.npy',np.array([1,3,42,4,2],dtype=np.int32))
    e=tmp_path/'epoch_0';e.mkdir()
    for k,v in {'inst_start':[0],'inst_len':[3],'resp_start':[3],'resp_len':[2]}.items():
        np.save(e/(k+'.npy'),np.array(v,dtype=np.int64))
    (tmp_path/'metadata.json').write_text(json.dumps({'tokenizer_info':{'vocab_size':262145},
        'vocab_size':None,'exact_vocab_size':True,'max_seq_len':5,'total_length':4}))
    d=V1Dataset(V1DatasetConfig(seed=0,dataset_path=str(tmp_path),batch_max_length=16,
        drop_last_batch=False,target_only=True,preserve_epoch_tail=True,rank=0,num_replicas=1))
    assert d.metadata.vocab_size==262145
    d._load_dataset_before_epoch_begin()
    b,_=d._load_batch(np.array([0]))
    assert b['labels'][:4].tolist()==[-100,-100,4,2]
    b,_=d._load_batch(np.array([],dtype=np.int64))
    assert b['labels'].tolist()==[-100]*16


def test_safe_shards_resume_complete_assembly_and_packing(tmp_path,codecs):
    import json
    from types import SimpleNamespace
    from scripts.retokenize_prelude_epoch import run,verify,digest
    from scripts.assemble_prelude_epoch import assemble
    from scripts.census_prelude_packing import census
    old,_,_=codecs
    source=tmp_path/'source';source.mkdir();epoch=source/'epoch_0';epoch.mkdir()
    prompt=old.encode('<bos><|turn>user\nQ<turn|>\n<|turn>model\n',add_special_tokens=False).ids
    response=old.encode('A<turn|>\n',add_special_tokens=False).ids
    np.save(source/'tokens.npy',np.array(prompt+response,dtype=np.int32))
    # Three identical occurrences must remain three samples, not one.
    for k,v in {'inst_start':[0]*3,'inst_len':[len(prompt)]*3,
        'resp_start':[len(prompt)]*3,'resp_len':[len(response)]*3,'category_id':[2,2,2]}.items():
        np.save(epoch/(k+'.npy'),np.array(v,dtype=np.int64))
    (source/'metadata.json').write_text('{}')
    (source/'chat_template.jinja').write_bytes((NEW/'chat_template.jinja').read_bytes())
    root=tmp_path/'shards'
    args=SimpleNamespace(source=source,tokenizer=NEW,old_tokenizer=OLD,chunk_rows=2,
        output=root,command='convert',start_shard=0,num_shards=None,workers=1)
    run(args);run(args)
    assert json.loads((root/'progress.json').read_text())['complete']
    dest=tmp_path/'assembled';assemble(root,dest)
    assert np.load(dest/'epoch_0/inst_start.npy').shape==(3,)
    assert np.load(dest/'epoch_0/category_id.npy').tolist()==[2,2,2]
    result=census(dest,4,2,256)
    assert result['rows']==3 and result['optimizer_updates']==1 and result['final_update_microbatches']==1
    with pytest.raises(ValueError,match='capacity'):
        census(dest,4,4,16)
    shard=next((root/'shards').iterdir())
    with (shard/'tokens.npy').open('ab') as f:f.write(b'corrupt')
    with pytest.raises(ValueError,match='checksum'):
        verify(shard,digest(root/'conversion-manifest.json'))
