from pathlib import Path
import sys,json,re
sys.path.insert(0,'/var/tmp/mimir-gguf-v18-20261123/gguf-py')
import gguf,numpy as np,torch
from safetensors import safe_open
base=Path(__file__).resolve().parent
for name in ['DFM-Mimir-v1.8-Mini','DFM-Mimir-v1.8']:
 source=base.parent/'mimir-v1.8-20261116'/name;config=json.loads((source/'config.json').read_text())
 reader=gguf.GGUFReader(base/(name+'-GGUF')/(name.lower()+'-bf16.gguf'));tensors={t.name:t for t in reader.tensors};checked=[]
 def check(name,value):
  t=tensors.pop(name)
  assert tuple(t.shape[::-1])==tuple(value.shape),(name,t.shape,value.shape)
  if t.tensor_type==gguf.GGMLQuantizationType.BF16:
   expected=value.to(torch.bfloat16).contiguous().view(torch.uint16).numpy().view(np.uint8)
  else:
   assert t.tensor_type==gguf.GGMLQuantizationType.F32
   expected=value.float().contiguous().numpy().view(np.uint8)
  assert expected.tobytes()==t.data.tobytes(),name
  checked.append(name)
 with safe_open(source/'model.safetensors',framework='pt',device='cpu') as f:
  for key in f.keys():
   value=f.get_tensor(key)
   direct={'model.embed_tokens.weight':'token_embd.weight','lm_head.weight':'output.weight','model.z_L_init':'hrm.z_l_init'}
   if key in direct:check(direct[key],value);continue
   m=re.fullmatch(r'model\.([LH])_module\.layers\.(\d+)\.(.+)',key);assert m,key
   stack,layer,tail=m.groups();idx=int(layer)+(config['num_hidden_layers'] if stack=='H' else 0);prefix=f'blk.{idx}.'
   if tail=='attn.gqkv_proj.weight':
    for part,v in zip(['attn_gate','attn_q','attn_k','attn_v'],value.chunk(4,0)):check(prefix+part+'.weight',v)
   elif tail=='mlp.gate_up_proj.weight':
    for part,v in zip(['ffn_gate','ffn_up'],value.chunk(2,0)):check(prefix+part+'.weight',v)
   else:
    mapping={'attn.o_proj.weight':'attn_output.weight','mlp.down_proj.weight':'ffn_down.weight'}
    check(prefix+mapping[tail],value)
 assert not tensors,list(tensors)
 (base/(name+'-weights.json')).write_text(json.dumps({'pass':True,'checked_tensors':len(checked),'method':'Independent source tensor mapping and exact BF16/F32 payload comparison','tensors':checked},indent=2)+'\n')
 print(name,len(checked),'tensors match source',flush=True)
