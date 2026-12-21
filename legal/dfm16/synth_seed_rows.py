"""Verify upstream query/answer pairs and seed metadata against native SYNTH tokens."""
import gzip
import json
from pathlib import Path
import sys

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def main(snapshot):
    name = 'SYNTH__synth_001.parquet'
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        base = next(orjson.loads(line)['start'] for line in stream if b'"locator":"SYNTH__synth_001.parquet"' in line)
    folder = DATA/'tokenized_dfm11'/name
    a,b,c,d = [np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    upstream = load(snapshot)['rows']
    pairs = {(r['row']['query'],r['row']['synthetic_answer']):r for r in upstream}
    require(len(pairs)==len(upstream),'duplicate upstream pair')
    matches = []
    for i in range(len(upstream)):
        start = base+int(a[i])
        middle = base+int(c[i])
        end = middle+int(d[i])
        require(start+int(b[i])==middle,'noncontiguous native prompt')
        prompt,answer = tok.decode_batch([backing[start:middle].tolist(),backing[middle:end].tolist()],skip_special_tokens=False)
        prefix = '<|turn>user\n'
        suffix = '<turn|>\n<|turn>model\n'
        if prompt.count(prefix)!=1 or not prompt.endswith(suffix) or not answer.endswith('<turn|>\n'):
            continue
        hit = pairs.get((prompt.split(prefix)[1][:-len(suffix)],answer.removesuffix('<turn|>\n')))
        if hit:
            row = hit['row']
            matches.append(dict(start=start,end=end,native_row=i,upstream_row=hit['row_idx'],
                                **{k:row[k] for k in ('synth_id','model','seed_license','query_seed_url','additional_seed_url')}))
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],snapshot_sha256=sha(snapshot),
                          source='https://datasets-server.huggingface.co/rows?dataset=PleIAs%2FSYNTH&config=default&split=train&offset=0&length=40',
                          locator=name,scanned_native=len(upstream),matches=matches),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]))
