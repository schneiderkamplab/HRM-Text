"""Target named safety-adjacent component tasks inside admitted mixtures."""
import hashlib,json,re
from pathlib import Path
import numpy as np
from tokenizers import Tokenizer
from dfm12.io import load,write_json,file_hash
from build_daen_mixture_tokenizer import ORIGINAL
ROOT=Path('data/dfm15-helpful/full-source-audit-v1')
PATTERN=r'refus|safety|jailbreak|guard|coconot|toxic|ethic|bias|abus|hate|offens|profan|sexism|racis|social_chem|social-chem|harmless|moral|scruple|stereo|political'
def main(extra=False,charter=False):
 prefix="charter-subsource" if charter else "extra-subsource" if extra else "subsource"
 pattern=r"data__(all_sft_splits|model_charter)" if charter else r"jigsaw|ethos|detox|civil.comments|xstest|overrefus|alignment|hh.rlhf|anthropic|red.?team|harmful" if extra else PATTERN
 if (ROOT/(prefix+'-samples.json')).exists():return
 m=load(Path('data/dfm15-daen/v1/sources.json'));e=m['entries'];ends=np.array([v['end'] for v in e],dtype=np.uint64)
 active={v['source'] for v in load(ROOT/'source-counts.json')};wanted={i for i,v in enumerate(e) if v['name'] in active and re.search(pattern,v['name'],re.I)}
 base=Path(m['sampled']['15']);fields=('inst_start','inst_len','resp_start','resp_len');a={k:np.load(base/'epoch_0'/f'{k}.npy',mmap_mode='r') for k in fields};found={}
 for start in range(0,len(a['inst_start']),2_000_000):
  ids=np.searchsorted(ends,a['inst_start'][start:start+2_000_000],side='right');unique,first=np.unique(ids,return_index=True)
  for sid,pos in zip(unique,first):
   if int(sid) in wanted:found[int(sid)]=int(start+pos);wanted.remove(int(sid))
  if not wanted:break
 if wanted:raise ValueError('Missing admitted named source')
 tok=Tokenizer.from_file(str(ORIGINAL));tokens=np.load(base/'tokens.npy',mmap_mode='r');samples=[]
 old={tuple(r['coords']) for r in load(ROOT/'samples.json')}
 for sid,row in sorted(found.items()):
  c=tuple(int(a[k][row]) for k in fields)
  if c in old:continue
  prompt=tok.decode(tokens[c[0]:c[0]+c[1]].tolist(),skip_special_tokens=False);response=tok.decode(tokens[c[2]:c[2]+c[3]].tolist(),skip_special_tokens=False)
  samples.append(dict(id=e[sid]['name']+':targeted:0',family=e[sid]['name'].split('__')[0],source=e[sid]['name'],epoch=0,epoch_row=row,coords=c,prompt=prompt,response=response,text_sha256=hashlib.sha256((prompt+'\0'+response).encode()).hexdigest()))
 write_json(ROOT/(prefix+'-samples.json'),samples);write_json(ROOT/(prefix+'-receipt.json'),dict(pattern=pattern,count=len(samples),samples_sha256=file_hash(ROOT/(prefix+'-samples.json')),method='First admitted epoch_0 target from each named safety-adjacent subdataset; names only identify candidates, not final classification. Separate component tasks within FLAN/Tasksource/Natural Instructions are distinct named sources. Counts per parent mixture may exceed ten; no concrete named source exceeds ten including the broad sample.'))
 print(len(samples),flush=True)
if __name__=='__main__':
 import sys
 main('--extra' in sys.argv,'--charter' in sys.argv)
