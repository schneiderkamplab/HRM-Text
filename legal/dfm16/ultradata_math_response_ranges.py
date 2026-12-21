"""Reconcile assistant-side held-out math matches against the frozen physical tokens."""
from pathlib import Path
import gzip

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, HERE, load, require, sha
from miromind_query_origins import read
from ultradata_math_response_overlap import references
from ultradata_target_counts import read_indices


def verify_ranges(name,refs,dst):
    native = read(name)
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    records = {s['directory']:s for s in load(HERE/'reservoir-lineage.json')['sources']['openbmb/UltraData-SFT-2605']['shards']}
    counts = {s['directory']:s for s in read('ultradata-target-counts.json.gz')['shards']}
    affected = {s['directory'] for s in native['shards'] if s['matches']}
    starts = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz','rb') as stream:
        for line in stream:
            if b'UltraData-SFT-2605' in line:
                r = orjson.loads(line)
                if r['locator'] in affected:
                    starts.setdefault(r['locator'],r['start'])
    found,unconfirmed = [],[]
    for s in native['shards']:
        matches = {i:(label,hits) for i,label,hits in s['matches']}
        if not matches:
            continue
        loc = s['directory']
        rec,t = records[loc],counts[loc]
        path = Path(rec['source'])
        require(sha(path)==t['source_sha256'],'retained source changed')
        sizes = np.ones(t['inputs'],dtype=np.int64)
        for i,k in t['target_count_exceptions']:
            sizes[i] = k
        offsets = np.r_[0,sizes.cumsum()]
        a,b,c,d = read_indices(Path(rec['original']))
        require(len(a)==offsets[-1] and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'indices changed')
        with path.open('rb') as stream:
            for i,line in enumerate(stream):
                if i not in matches:
                    continue
                label,hits = matches[i]
                row = orjson.loads(line)
                msgs = row['messages']
                for j,field,lo,hi,origins in hits:
                    text = msgs[j][field][lo:hi]
                    require(msgs[j]['role']=='assistant' and all(text==refs[r,p][k] for r,p,k in origins),'reference mismatch')
                targets = [j for j,m in enumerate(msgs) if m['role']=='assistant' and
                           bool((m.get('content') or '').strip() or m.get('tool_calls')) and row.get('target_message_index') in (None,j)]
                require(len(targets)==sizes[i],'target count mismatch')
                for k,j in enumerate(targets):
                    candidates = [h for h in hits if h[0]<=j]
                    if not candidates:
                        continue
                    idx = int(offsets[i])+k
                    lo,mid,hi = (starts[loc]+int(n) for n in (a[idx],c[idx],c[idx]+d[idx]))
                    history = tok.decode(backing[lo:mid].tolist(),skip_special_tokens=False)
                    answer = tok.decode(backing[mid:hi].tolist(),skip_special_tokens=False)
                    confirmed = []
                    for h in candidates:
                        r,p,v = h[4][0]
                        if refs[r,p][v] in (answer if h[0]==j else history):
                            confirmed.append(h)
                        else:
                            unconfirmed.append([loc,i,idx,h])
                    if confirmed:
                        found.append(dict(locator=loc,input=i,target=idx,start=lo,end=hi,label=label,hits=confirmed))
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(backing=load(HERE/'inventory/receipt.json')['backing'],source_sha256=sha(HERE/name),
                                      ranges=found,unconfirmed=unconfirmed)))
    tmp.replace(dst)
    print(len(found),sum(r['end']-r['start'] for r in found),len(unconfirmed))


if __name__=='__main__':
    verify_ranges('ultradata-math-response-overlap.json.gz',references(),HERE/'ultradata-math-response-ranges.json.gz')
