"""Index explicit rights markers in retained PubMedQA prompts for article review."""
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA, ROOT, load, require, sha

MARKERS = {
    'copyright': r'©|\bcopyright\b',
    'rights_reserved': r'\ball rights reserved\b',
    'creative_commons': r'creativecommons\.org|\bcreative commons\b|\bCC[- ]BY\b',
    'public_domain': r'\bpublic domain\b',
}


def main():
    source = next(s for s in load(ROOT/'config/dfm16_decision_sources.json')['sources']
                  if s['repo_id']=='qiaojin/PubMedQA')
    ids = {}
    digests = {}
    for entry in source['files']:
        name = entry['path']
        path = Path(source['local_snapshot'])/name
        digests[name] = sha(path)
        require(digests[name]==entry['sha256'], 'acquisition digest mismatch')
        ids[name] = pq.read_table(path,columns=['pubid'])['pubid'].to_pylist()
    folder = DATA/'dfm16/decisions-v1'/source['name']
    counts = Counter()
    seen = set()
    rows = []
    patterns = {k:re.compile(v,re.I) for k,v in MARKERS.items()}
    for path in sorted((folder/'input/direct').glob('*.jsonl')):
        native = folder/'tokenized/direct'/path.name
        sizes = np.load(native/'inst_len.npy') + np.load(native/'resp_len.npy')
        with path.open('rb') as stream:
            for i,(line,size) in enumerate(zip(stream,sizes,strict=True)):
                row = orjson.loads(line)
                prov = row['provenance']
                name, index = prov['source_file'],prov['source_row']
                require(digests[name]==prov['source_file_sha256'] and (name,index) not in seen,'source pointer mismatch')
                seen.add((name,index))
                prompt = row['messages'][0]['content']
                hits = [k for k,pattern in patterns.items() if pattern.search(prompt)]
                counts['rows'] += 1
                counts['tokens'] += int(size)
                if hits:
                    rows.append(dict(shard=path.name,example=i,pmid=ids[name][index],markers=hits))
                    counts['matched_tokens'] += int(size)
                    counts.update(hits)
    require(counts['rows']==load(folder/'conversion.json')['counts']['direct'],'scope changed')
    print(json.dumps(dict(source_digests=digests,patterns=MARKERS,totals=counts,
                          matched_rows=len(rows),matches=rows),indent=2))


if __name__=='__main__':
    main()
