import json
from pathlib import Path
import numpy as np
from dfm12.io import write_json
root=Path('data/dfm15-helpful/full-source-audit-v1');m=json.load(open('data/dfm15-daen/v1/sources.json'));ends=np.array([e['end'] for e in m['entries']],dtype=np.uint64)
families=sorted({e['name'].split('__')[0] for e in m['entries']});lookup={f:i for i,f in enumerate(families)};fid=np.array([lookup[e['name'].split('__')[0]] for e in m['entries']]);out={}
for epoch in [1,2]:
 a=np.load(Path(m['sampled']['15'])/f'epoch_{epoch}'/'inst_start.npy',mmap_mode='r');counts=np.zeros(len(ends),dtype=np.int64)
 for start in range(0,len(a),4_000_000):
  ids=np.searchsorted(ends,a[start:start+4_000_000],side='right');assert not np.any(ids>=len(ends));counts+=np.bincount(ids,minlength=len(ends))
 fc=np.zeros(len(families),dtype=np.int64);np.add.at(fc,fid,counts)
 out[str(epoch)]={'targets':len(a),'counts':dict(zip(families,map(int,fc)))};print(epoch,len(a),int(sum(fc>0)),flush=True)
write_json(root/'other-epoch-census.json',out)
