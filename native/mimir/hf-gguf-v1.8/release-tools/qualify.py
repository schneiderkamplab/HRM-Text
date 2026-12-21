from pathlib import Path
import json,subprocess,hashlib,sys
from huggingface_hub import HfApi
base=Path(__file__).resolve().parent
work=Path('/var/tmp/mimir-gguf-v18-work'); client=work/'build/bin/mimir-chat'
sys.path.insert(0,str(work/'llama.cpp/gguf-py'))
import gguf
from tokenizers import Tokenizer

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for name,ref in [('DFM-Mimir-v1.8-Mini','mini'),('DFM-Mimir-v1.8','full')]:
 source=base.parent/'mimir-v1.8-20261116'/name;folder=base/(name+'-GGUF')
 info=HfApi().model_info('danish-foundation-models/'+name,files_metadata=True)
 files={x.rfilename:x for x in info.siblings}
 source_hashes={}
 for f in ['model.safetensors','config.json','tokenizer.json','tokenizer_config.json','chat_template.jinja','LICENSE']:
  h=sha(source/f);source_hashes[f]=h
  if files[f].lfs:assert h==files[f].lfs.sha256,f
  else:
   from huggingface_hub import hf_hub_download
   assert h==sha(Path(hf_hub_download(info.id,f,revision=info.sha))),f
 tokenizer=Tokenizer.from_file(str(source/'tokenizer.json'))
 audit=json.loads((work/'native/mimir/training-tokenizer-audit.json').read_text())
 requests=[r['request'] for r in audit['models']['bundled']['results']]
 report={'source_repo':info.id,'source_revision':info.sha,'source_hashes':source_hashes,'platform':'Linux x86_64 CPU','limitations':'Bounded artifact qualification; no new Metal/CUDA/mobile or full quality benchmarks.','artifacts':[]}
 for q in ['bf16','q8_0','q4_k_m']:
  p=folder/(name.lower()+'-'+q+'.gguf');assert p.exists(),p
  parity=base/(name+'-'+q+'-text-parity.json')
  subprocess.run([sys.executable,str(work/'native/mimir/tests/text_parity.py'),'--client',str(client),'--model',str(p),'--reference',str(base/(ref+'-text-reference.json')),'--output',str(parity)],check=True)
  reader=gguf.GGUFReader(p)
  assert reader.fields['tokenizer.chat_template'].contents()==(source/'chat_template.jinja').read_text()
  assert reader.fields['hrm_text.hrm.prefix_lm'].contents()
  assert reader.fields['tokenizer.ggml.pre'].contents()=='gemma4'
  assert reader.fields['tokenizer.ggml.token_type'].contents().count(gguf.TokenType.BYTE)==256
  def run(queries,inspect=False):
   cmd=[str(client),'--model',str(p),'--device','cpu','--json']
   cmd+=['--inspect'] if inspect else ['--ctx','1024','--batch','1024','--max-tokens','32']
   r=subprocess.run(cmd,input='\n'.join(map(json.dumps,queries))+'\n',capture_output=True,text=True,timeout=600)
   (base/(name+'-'+q+('-audit' if inspect else '-generation')+'.log')).write_text(r.stderr)
   assert r.returncode==0,r.stderr[-3000:]
   events=[json.loads(x) for x in r.stdout.splitlines()]
   assert not any(e['event']=='error' for e in events),events
   return events
  prompts=[e for e in run(requests,True) if e['event']=='prompt'];assert len(prompts)==len(requests)
  for e in prompts:assert e['tokens']==tokenizer.encode(e['text'],add_special_tokens=False).ids
  done=[e for e in run([{'op':'reply','text':'Hvad hedder Danmarks hovedstad?'},{'op':'reset'},{'op':'reply','text':'What is 2 + 2? Answer briefly.'}]) if e['event']=='done']
  assert len(done)==2 and all(e['status']==0 and e['text'] for e in done),done
  assert 'København' in done[0]['text'],done
  assert '4' in done[1]['text'] or 'four' in done[1]['text'].lower(),done
  parity_data=json.loads(parity.read_text());assert parity_data['pass']
  result={'file':p.name,'bytes':p.stat().st_size,'sha256':sha(p),'tensor_count':len(reader.tensors),'tensor_types':sorted({t.tensor_type.name for t in reader.tensors}),'tokenizer_template_cases':len(parity_data['cases']),'training_tokenizer_cases':len(prompts),'generation':done}
  report['artifacts'].append(result)
  (folder/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
  print(name,q,'PASS', [e['text'] for e in done],flush=True)
