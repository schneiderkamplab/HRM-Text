"""Verify the direct inherited Koolbardi lineage and sampled repackaged messages."""
import gzip,json,hashlib,re
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
ROOT=Path('docs/reports/dyna-source-scan-20261130');BASE=Path('exports_dfm11/dfm11-koolbardi-da')
def verify(job):
 shard,wanted=job;p=BASE/shard['file'];h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
 assert h.hexdigest()==shard['sha256']
 found={};count=0;pattern=re.compile(b'"id"\\s*:\\s*"([^"\\\\]+)"')
 with gzip.open(p,'rb') as f:
  for line in f:
   count+=1;match=pattern.search(line)
   if match and match[1].decode() in wanted:
    row=json.loads(line);key=row['id'];assert row['messages']==wanted[key];found[key]=dict(file=shard['file'],row=count-1,messages_sha256=hashlib.sha256(json.dumps(row['messages'],ensure_ascii=False,sort_keys=True).encode()).hexdigest())
 return dict(file=shard['file'],rows=count,sha256=h.hexdigest(),matched_samples=found)
def main():
 samples=[json.loads(p.read_text()) for p in (ROOT/'samples').glob('*.json')];s=next(x for x in samples if x['repo']=='danish-foundation-models/danish-dyna-instruct' and x['component']=='koolbardi-da');wanted={x['data']['id'].removeprefix('koolbardi-da_'):x['data']['messages'] for x in s['samples']}
 assert all(len(v)<40 and all(len(m['content'])<20000 for m in v) for v in wanted.values()),'Clipped samples cannot establish complete-message equality'
 old=json.loads((BASE/'metadata/manifest.json').read_text());up=json.loads((ROOT/'koolbardi-upstream-manifest.json').read_text());assert old['data_files']==up['data_files']
 with ProcessPoolExecutor(max_workers=8) as pool:receipts=list(pool.map(verify,[(x,wanted) for x in old['data_files']]))
 found={k:v for r in receipts for k,v in r['matched_samples'].items()};assert set(found)==set(wanted);assert sum(r['rows'] for r in receipts)==535930
 entries=[x for x in json.loads(Path('data/dfm15-daen/v1/sources.json').read_text())['entries'] if x['name'].startswith('dfm11-koolbardi-da__data__')];assert len(entries)==32
 receipt=dict(source='danish-foundation-models/danish-dyna-instruct',component='koolbardi-da',decision='exclude_repackaged_duplicate_keep_inherited_direct_route',inherited_source='schneiderkamplab/dfm11-koolbardi-da',inherited_entries=32,verified_inherited_rows=535930,all_32_payload_sha256_verified=True,upstream_pinned_manifest_matches_inherited=True,upstream_converter_pins_verified_manifest=True,complete_sample_message_matches=len(found),samples=found,shards=receipts,scope='All inherited payload hashes/counts verified; ten repackaged conversations compared exactly. Repackaged full 4GB parquet not exhaustively compared; entire component is excluded from proposed additions based on established shared lineage.',admitted_rows=0)
 (ROOT/'koolbardi-overlap-verification.json').write_text(json.dumps(receipt,indent=2)+'\n');print({k:v for k,v in receipt.items() if k not in ['samples','shards']},flush=True)
if __name__=='__main__':main()
