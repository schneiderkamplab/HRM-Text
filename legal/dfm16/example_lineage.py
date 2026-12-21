"""Verify direct row-to-token joins for release shards retaining native JSONL."""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from itertools import zip_longest
from pathlib import Path

import numpy as np
from build import BACK, HERE, RELEASE, label, load, require, sha


def verify_row_file(directory):
    raw = RELEASE/'training-inputs'/directory.name
    if not raw.is_file():
        return None
    inst = np.load(directory/'inst_len.npy')
    resp = np.load(directory/'resp_len.npy')
    digest = hashlib.sha256()
    tokens, rows = 0, 0
    repos, teachers = set(), set()
    with raw.open('rb') as file:
        for line, length in zip_longest(file,(inst+resp).tolist()):
            require(line and length is not None, f'row count mismatch in {raw}')
            digest.update(line)
            row = json.loads(line)
            target = row['target_message_index']
            require(bool(row['id']) and row['native_tokens']==length and
                    0<=target<len(row['messages']) and row['messages'][target]['role']=='assistant',
                    f'row identity or length mismatch at {raw}:{rows}')
            provenance = row['provenance']
            repo = provenance.get('repo') or provenance.get('repo_id')
            if isinstance(repo,str):
                repos.add((repo,str(provenance.get('revision') or '')))
            for k in ('generator','teacher','generation_model'):
                model = provenance.get(k)
                if isinstance(model,str):
                    teachers.add(model)
            rows += 1
            tokens += length
    return dict(directory=label(directory),source=label(raw),sha256=digest.hexdigest(),rows=rows,
                stored_row_tokens=tokens,origins=sorted(repos),teachers=sorted(teachers))


def main():
    paths = []
    for path in load(RELEASE/'integration.json')['sources']:
        source = load(Path(path))
        paths.extend(p.parent for p in sorted(Path(source['tokenized_path']).rglob('inst_len.npy')))
    with ThreadPoolExecutor(12) as pool:
        shards = [s for s in pool.map(verify_row_file,paths) if s]
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],validated_sha256=sha(BACK/'validated.json'),
                          rows=sum(s['rows'] for s in shards),tokens=sum(s['stored_row_tokens'] for s in shards),
                          shards=shards),sort_keys=True,indent=2))


if __name__ == '__main__':
    main()
