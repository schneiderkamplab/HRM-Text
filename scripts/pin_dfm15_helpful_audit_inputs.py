from pathlib import Path
from dfm12.io import load,write_json,file_hash
root=Path('data/dfm15-helpful/full-source-audit-v1');paths={Path(r['path']) for r in load(root/'mixed-origin-samples.json')}
for f in ['dolci_instruct_sft','dolci_instruct_sft_no_tools']:paths.update((Path('data/downloads/datasets')/f).rglob('*.parquet'))
pins={str(p):dict(bytes=p.stat().st_size,sha256=file_hash(p)) for p in sorted(paths)}
write_json(root/'raw-input-pins.json',pins);print(len(pins),flush=True)
