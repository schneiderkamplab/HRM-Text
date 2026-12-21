"""Cross-state HTTP messages reach the native training template without flattening."""
from types import SimpleNamespace
import numpy as np
import torch
from fastapi.testclient import TestClient
from simple_inference_engine import InferenceCheckpoint
from scripts import hrm_openai_server as server


def test_structured_chat_http(monkeypatch):
    observed=[]
    class Tokenizer:
        def apply_chat_template(self,messages,**kwargs):
            observed.append((messages,kwargs));return [7,8,9]
    model=torch.nn.Module();model.cross_injection=True
    ckpt=InferenceCheckpoint(model,None,Tokenizer(),{'template_mode':'jinja_chat_template'})
    class Engine:
        def __init__(self,**kwargs):self.ckpt=ckpt
        def generate(self,prompts,**kwargs):
            for prompt in prompts:np.testing.assert_array_equal(ckpt.tokenize_prompt('direct',prompt),[7,8,9])
            return ['ok']*len(prompts)
    monkeypatch.setattr(server,'SimpleEngine',Engine)
    args=SimpleNamespace(ckpt_tag='step_1',ckpt_epoch=None,model_name='test',ckpt_path='unused',no_ema=False,batch_size=1,batch_timeout_ms=0,max_context=128,condition='direct')
    messages=[{'role':'system','content':' system '},{'role':'user','content':' first '},{'role':'assistant','content':'answer'},{'role':'user','content':' followup\n'}]
    with TestClient(server.make_app(args)) as client:
        response=client.post('/v1/chat/completions',json={'model':'test','messages':messages,'max_tokens':1})
        assert response.status_code==200
    assert observed==[(messages,{'tokenize':True,'add_generation_prompt':True,'enable_thinking':False})]
