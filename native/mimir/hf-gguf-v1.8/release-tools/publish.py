from pathlib import Path
import hashlib,json
import requests
from huggingface_hub import HfApi,hf_hub_download
base=Path(__file__).resolve().parent;api=HfApi()
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for name in ['DFM-Mimir-v1.8-Mini-GGUF','DFM-Mimir-v1.8-GGUF']:
 folder=base/name;repo='danish-foundation-models/'+name
 validation=json.loads((folder/'validation.json').read_text());assert len(validation['artifacts'])==3 and validation['bf16_weight_verification']['pass']
 for a in validation['artifacts']:assert sha(folder/a['file'])==a['sha256']
 allowed=['*.gguf','README.md','LICENSE','SHA256SUMS','provenance.json','validation.json']
 # Never overwrite an unrelated existing release.
 if api.repo_exists(repo):
  existing=api.list_repo_files(repo)
  assert not any(f.endswith('.gguf') for f in existing),'Repository already contains GGUFs: '+repo
 api.create_repo(repo,private=False,exist_ok=True)
 commit=api.upload_folder(repo_id=repo,folder_path=folder,allow_patterns=allowed,commit_message='Publish verified BF16, Q8_0 and Q4_K_M GGUF releases')
 public=HfApi(token=False);info=public.model_info(repo,revision=commit.oid,files_metadata=True);assert not info.private
 remote={f.rfilename:f for f in info.siblings}
 checked=[]
 for p in sorted(folder.iterdir()):
  if p.name not in ['README.md','LICENSE','SHA256SUMS','provenance.json','validation.json'] and p.suffix!='.gguf':continue
  meta=remote[p.name];h=sha(p);assert meta.size==p.stat().st_size
  if meta.lfs:assert meta.lfs.sha256==h
  else:assert sha(hf_hub_download(repo,p.name,revision=commit.oid,token=False))==h
  if p.suffix=='.gguf':
   r=requests.get(f'https://huggingface.co/{repo}/resolve/{commit.oid}/{p.name}',headers={'Range':'bytes=0-3'},stream=True,timeout=60)
   try:
    r.raise_for_status();assert next(r.iter_content(4))==b'GGUF'
   finally:r.close()
  checked.append({'file':p.name,'sha256':h,'bytes':p.stat().st_size})
 receipt={'repo':repo,'revision':commit.oid,'public':True,'files':checked}
 (base/(name+'-publication.json')).write_text(json.dumps(receipt,indent=2)+'\n')
 print(repo,commit.oid,'PUBLIC AND VERIFIED',flush=True)
