import sys,json,hashlib,os
from pathlib import Path
ROOT=Path.cwd();OUT=ROOT/'logs/repairs'/sys.argv[1];sys.path.insert(0,str(OUT/'code'));sys.path.append(str(ROOT))
import yaml
import torch
from tokenizers import Tokenizer
import pretrain
from models.baselines.hrm_nocarry_bp_warmup import HierarchicalReasoningModelConfig
cfg=yaml.safe_load((OUT/'training.yaml').read_text());resolved=yaml.safe_load((OUT/'resolved-config.yaml').read_text());assert resolved['arch']['recurrent_cross_attention'] is True and resolved['arch']['target_head_only'] is True
assert resolved['arch']['bp_max_steps']==18 and resolved['gradient_accumulation_steps']==1 and resolved['lr_auto'] is True
assert resolved['epochs']==3 and resolved['training_total_steps'] is None
for name,h in json.loads((OUT/'code/source-hashes.json').read_text()).items():assert hashlib.sha256((OUT/'code'/name).read_bytes()).hexdigest()==h,name
t=Tokenizer.from_file(str(ROOT/'data_io/trained_tokenizers/mimir_mini_dfm15_daen/tokenizer.json'));assert t.get_vocab_size()==65536
from conversion.convert_to_hf import load_tokenizer,set_tokenizer_special_tokens,build_hf_config
from transformers import AutoTokenizer
source=ROOT/'data_io/trained_tokenizers/mimir_mini_dfm15_daen'
info=dict(tokenizer_path=str(source/'tokenizer.json'),chat_template_path=str(source/'chat_template.jinja'),template_mode='preserved_rendered_text')
exported=set_tokenizer_special_tokens(load_tokenizer(source),info)
assert len(exported)==65536 and (exported.bos_token_id,exported.eos_token_id,exported.pad_token_id)==(2,16,0)
tmp=OUT/'tokenizer-roundtrip';exported.save_pretrained(tmp)
reload=AutoTokenizer.from_pretrained(tmp,local_files_only=True,fix_mistral_regex=False)
for text in ['Dansk: æøå! English—text.','<|turn>model\nSvar.<turn|>','x = f(a, b)\nreturn x']:
 assert t.encode(text,add_special_tokens=False).ids==reload.encode(text,add_special_tokens=False)
assert reload.chat_template==Path(info['chat_template_path']).read_text()
hf=build_hf_config(resolved['arch']|info|dict(vocab_size=65536,max_seq_len=4097),exported)
assert hf['H_cycles']==3 and hf['L_cycles']==5 and hf['vocab_size']==65536 and hf['eos_token_id']==16
assert resolved['lr_auto_scaling']=='sqrt'
from transformers.models.mimir2.modeling_mimir2 import Mimir2ForCausalLM
from vllm.model_executor.models.mimir2 import Mimir2ForCausalLM as VllmMimir2
r=dict(tokenizer_roundtrip=True,status='passed' ,torch=torch.__version__,vocabulary=t.get_vocab_size(),resolved_config=True,source_hashes=True,recurrent_cross_attention=True,target_head_only=True)
(OUT/'runtime-verified.json').write_text(json.dumps(r,indent=2)+'\n');print(r,flush=True)
