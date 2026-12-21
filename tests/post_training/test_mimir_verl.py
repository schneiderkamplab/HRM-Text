import copy
import pytest
import torch
from post_training.mimir_verl.rewards import compute_score
from post_training.mimir_verl.prefixlm import token_type_ids, scoring_inputs
from post_training.mimir_verl.weights import split_weights, pack_weights
from post_training.mimir_verl.data import validate_rows


def reward(text, **kwargs):
    c=dict(version=1,review_status='accepted',kind='json_object',expected={'answer':'København'},constraints=[])
    c.update(kwargs)
    return compute_score('mimir_instruction_v1',text,c)


@pytest.mark.parametrize('text',[ '{"answer":"Aarhus"}', '{"answer":"København"} garbage',
    '{"answer":"København","answer":"Aarhus"}', '{"answer":"København","padding":"yes"}',
    '```json\n{"answer":"København"}\n```', '', '{"answer":NaN}',
    '{"answer":"København"}\n{"answer":"København"}' ])
def test_no_format_or_trailing_garbage_reward(text):
    assert reward(text)['score']==0


def test_correct_content_and_constraints():
    assert reward('{"answer": "København"}')['score']==1
    result=reward('wrong',kind='exact_text',accepted_answers=['right'],constraints=[{'kind':'word_count','max':1}])
    assert result['constraints_pass']==1 and result['score']==0
    assert reward('yes',kind='exact_text',accepted_answers=['yes'],constraints=[{'kind':'required_word','word':'y'}])['score']==0
    assert reward('{"answer":true}',expected={'answer':1})['score']==0
    with pytest.raises(ValueError):reward('yes',kind='unqualified_judge')


def test_prefix_masks_padding_and_boundary():
    mask=torch.tensor([[0,1,1,1,1],[1,1,1,0,0]])
    assert token_type_ids(mask,torch.tensor([2,1])).tolist()==[[0,1,1,0,0],[1,0,0,0,0]]
    with pytest.raises(ValueError):token_type_ids(torch.tensor([[1,0,1]]),torch.tensor([1]))
    with pytest.raises(ValueError):token_type_ids(mask,torch.tensor([5,1]))


def test_weight_roundtrip():
    state={'model.H_module.layers.0.attn.gqkv_proj.weight':torch.randn(32,8),
           'model.H_module.layers.0.attn.o_proj.weight':torch.randn(8,8),
           'model.L_module.layers.0.mlp.gate_up_proj.weight':torch.randn(48,8),
           'lm_head.weight':torch.randn(16,8)}
    packed=pack_weights(split_weights(state));assert packed.keys()==state.keys()
    for key in state:assert torch.equal(state[key],packed[key])


def row(i,split='train'):
    return dict(data_source='mimir_instruction_v1',prompt=[{'role':'user','content':f'Independent fixture question number {i}'}],
        reward_model={'style':'rule','ground_truth':dict(version=1,review_status='accepted',kind='exact_text',accepted_answers=['yes'])},
        extra_info=dict(example_id=str(i),language='en',split=split,review_status='accepted',source_policy='allow',
            source_revision='fixture-v1',license='fixture',policy_receipt='fixture',semantic_dedup_receipt='fixture',
            **{k:str(i) for k in ['source_document_id','problem_id','paraphrase_group','preference_pair_group']}))


def test_split_and_evaluation_leakage():
    a,b=row(1),row(2,'confirmation');assert validate_rows([a,b],['unrelated exclusion'])['rows']==2
    b['extra_info']['paraphrase_group']='1'
    with pytest.raises(ValueError):validate_rows([a,b],['unrelated exclusion'])
    with pytest.raises(ValueError):validate_rows([a],['Independent fixture question number 1'])
    with pytest.raises(ValueError):validate_rows([a],[])
    a['extra_info']['fixture_only']=True
    with pytest.raises(ValueError):validate_rows([a],['other'])


def test_hf_prefix_teacher_forcing_and_backward():
    from transformers import HrmTextConfig,HrmTextForCausalLM
    torch.manual_seed(4)
    cfg=HrmTextConfig(vocab_size=32,hidden_size=16,intermediate_size=32,num_hidden_layers=1,
        num_attention_heads=2,num_key_value_heads=2,head_dim=8,H_cycles=2,L_cycles=3,
        L_bp_cycles=[3,3],embedding_scale=1.0,prefix_lm=True,pad_token_id=0)
    cfg._attn_implementation='sdpa';model=HrmTextForCausalLM(cfg)
    ids=torch.tensor([[1,2,3,4,5]]);mask=torch.ones_like(ids);n=torch.tensor([3])
    logits=model(**scoring_inputs(ids,mask,n)).logits
    prompt_changed=ids.clone();prompt_changed[0,2]=7
    bidirectional=model(**scoring_inputs(prompt_changed,mask,n)).logits
    assert not torch.allclose(logits[:,0],bidirectional[:,0])
    changed=ids.clone();changed[0,-1]=6
    other=model(**scoring_inputs(changed,mask,n)).logits
    torch.testing.assert_close(logits[:,:-1],other[:,:-1],atol=1e-6,rtol=1e-5)
    # Each response-token distribution matches an independently scored prefix.
    for i in [3,4]:
        partial=model(**scoring_inputs(ids[:,:i],mask[:,:i],n)).logits
        torch.testing.assert_close(partial[:,-1],logits[:,i-1],atol=1e-6,rtol=1e-5)
    loss=-logits[:,2:4].log_softmax(-1).gather(-1,ids[:,3:5,None]).mean();loss.backward()
    for stack in (model.model.H_module,model.model.L_module):
        assert any(p.grad is not None and p.grad.abs().sum()>0 for p in stack.parameters())
