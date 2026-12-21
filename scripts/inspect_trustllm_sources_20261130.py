import requests,re,json,html
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path('data/dfm16/trustllm-review-20261130');base='https://census.trustllm.eu'
def get(path,name):
 r=requests.get(base+path,timeout=30);r.raise_for_status();(root/name).write_text(r.text);return r.text
def listing(lang):
 s=get('/atlas/'+lang+'/examples?low_quality=1',lang+'-sources.html');return lang,re.findall(r'name="dataset" value="([^"]+)"',s)
with ThreadPoolExecutor(max_workers=8) as ex:langs=dict(ex.map(listing,['da','de','fo','is','nb','nn','nl','sv']))
by={}
for lang,ds in langs.items():
 for d in ds:by.setdefault(d,[]).append(lang)
def resolve(item):
 d,languages=item;lang=languages[0];s=get('/atlas/'+lang+'/examples?low_quality=1&dataset='+d,d+'-list.html');links=re.findall(r'href="(/atlas/'+lang+r'/examples/[0-9a-f]+)[^"]*"',s)
 urls=[]
 if links:
  s=get(links[0],d+'-detail.html');urls=[html.unescape(x) for x in re.findall(r'href="(https://huggingface.co/datasets/[^"]+)"',s)]
 return dict(atlas_id=d,languages=languages,source_urls=sorted(set(urls)),example_url=base+links[0] if links else None)
with ThreadPoolExecutor(max_workers=8) as ex:rows=list(ex.map(resolve,sorted(by.items())))
(root/'sources.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
for r in rows:print(r)
