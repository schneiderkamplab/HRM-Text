"""Verify every local curriculum conversion, native example and physical token."""
from collections import Counter
from contextlib import ExitStack
import hashlib
import gzip
import json
from pathlib import Path
import sys

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, ROOT, load, require, sha
sys.path.insert(0,str(ROOT))
from scripts.prepare_dfm16_decision_curriculum import convert


def main():
    directory = DATA/'dfm16/decision_curriculum'
    conversion = load(directory/'conversion.json')
    source = Path(conversion['source'])
    require(sha(source)==conversion['source_sha256'],'candidate pool mismatch')
    project = source.parents[3]
    sys.path.insert(0,str(project))
    from mimir_decide.decision_curriculum import solve
    train_digest = hashlib.sha256()
    families = Counter()
    parts = sorted((directory/'input/direct').glob('*.jsonl'))
    with ExitStack() as stack:
        streams = [stack.enter_context(p.open('rb')) for p in parts]
        i = 0
        with source.open('rb') as candidates:
            for line in candidates:
                row = orjson.loads(line)
                expected = convert(row)
                if expected is None:
                    continue
                require(row['decision']['license']=='mit' and row['provenance']['generator']=='decision-curriculum-v1'
                        and row['provenance']['benchmark_inputs_used'] is False,'unexpected source basis')
                native_line = streams[i%len(parts)].readline()
                train_digest.update(native_line)
                require(orjson.loads(native_line)==expected,'conversion mismatch')
                decision = row['decision']
                answer = decision['options'][decision['target'].index(1.0)]
                require(solve(row['skill'],row['verification']['facts'])==answer,'solver mismatch')
                families[expected['skill']] += 1
                i += 1
        require(families==conversion['families'] and all(not f.read(1) for f in streams),'shard coverage')
    require(train_digest.hexdigest()==sha(Path(conversion['output'])), 'training stream mismatch')
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tokenizer = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    count = tokens = 0
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        spans = [s for s in map(json.loads,stream) if s['component']=='eb39dffa577f8c20572aaa9e']
    extents = {}
    for span in spans:
        key = span['locator']
        if key in extents:
            require(extents[key]['end']==span['start'],'noncontiguous physical curriculum shard')
            extents[key]['end'] = span['end']
        else:
            extents[key] = span
    spans = list(extents.values())
    require({Path(s['locator']).name for s in spans}=={p.name for p in parts},'missing native shard')
    for s in spans:
        folder = ROOT/s['locator']
        a,b,c,d,payload = [np.load(folder/(k+'.npy'),mmap_mode='r') for k in
                           ('inst_start','inst_len','resp_start','resp_len','tokens')]
        require(a[0]==0 and np.array_equal(a+b,c) and np.array_equal((c+d)[:-1],a[1:])
                and c[-1]+d[-1]==len(payload),'noncontiguous native index')
        require(np.array_equal(payload,backing[s['start']:s['end']]),'backing mismatch')
        with (directory/'input/direct'/folder.name).open('rb') as rows:
            for line,start,stop,end in zip(rows,a,c,c+d,strict=True):
                user,assistant = orjson.loads(line)['messages']
                prompt = tokenizer.decode(payload[start:stop].tolist(),False)
                answer = tokenizer.decode(payload[stop:end].tolist(),False)
                require(prompt=='<bos><|turn>user\n'+user['content']+'<turn|>\n<|turn>model\n'
                        and answer==assistant['content']+'<turn|>\n','native message mismatch')
                count += 1
        tokens += len(payload)
    require(count==i,'native rows mismatch')
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],source_sha256=sha(source),
                          rows=count,tokens=tokens,shards=len(spans),families=families,license='mit',
                          generator='decision-curriculum-v1',train_sha256=train_digest.hexdigest(),
                          solver_sha256=sha(project/'mimir_decide/decision_curriculum.py')),indent=2))


if __name__=='__main__':
    main()
