from pathlib import Path
from collections import Counter
import pyarrow.parquet as pq
from dfm12.io import write_json
out={}
for family in ['allenai_tulu_3_sft_mixture','dolci_instruct_sft','dolci_instruct_sft_no_tools','allenai_tulu_v2_sft_mixture','allenai_tulu_v2_sft_long_mixture']:
 counts=Counter()
 for p in sorted((Path('data/downloads/datasets')/family).rglob('*.parquet')):
  q=pq.ParquetFile(p);cols=[k for k in ['source','source_dataset','dataset','domain'] if k in q.schema_arrow.names]
  for b in q.iter_batches(columns=cols):
   for r in b.to_pylist():counts[tuple((k,str(r[k])) for k in cols)]+=1
 out[family]=[dict(provenance=dict(k),raw_conversations=v) for k,v in counts.most_common()]
write_json(Path('data/dfm15-helpful/full-source-audit-v1/mixed-source-provenance.json'),out)
print({k:len(v) for k,v in out.items()})
