"""Reconcile MiroMind-labeled UltraData inputs against pinned native questions and responses."""
from collections import Counter
import gzip
import hashlib
from pathlib import Path
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha

LABEL = 'MiroMind-M1-SFT-719K'
REVISION = '0cfe6100fef757a885b521e2255178a7e742eece'


def digest(text):
    return hashlib.sha256(text.encode()).digest()


def main(root):
    questions, pairs, finals = {}, {}, {}
    archive = []
    entries = orjson.loads((root/'tree.json').read_bytes())
    require(len(entries)==22, 'incomplete MiroMind tree')
    for entry in entries:
        path = root/Path(entry['path']).name
        checksum = sha(path)
        require(checksum==entry['lfs']['oid'], 'MiroMind reference digest mismatch')
        table = pq.ParquetFile(path)
        i = 0
        for batch in table.iter_batches(columns=['question','response'],batch_size=512):
            for question,answer in zip(*(col.to_pylist() for col in batch.columns)):
                q = digest(question)
                ref = (len(archive),i)
                questions.setdefault(q,ref)
                pairs.setdefault(q+digest(answer),ref)
                if answer.startswith('<think>') and answer.count('</think>')==1:
                    finals.setdefault(q+digest(answer.partition('</think>')[2].strip()),ref)
                i += 1
        require(i==table.metadata.num_rows,'reference row count mismatch')
        archive.append(dict(path=entry['path'],rows=i,sha256=checksum))
    source = HERE/'ultradata-query-sources.json.gz'
    with gzip.open(source,'rb') as f:
        shards = orjson.loads(f.read())['shards']
    counts = Counter()
    evidence = []
    for shard in shards:
        if LABEL not in shard['upstream_counts']:
            continue
        runs = iter(shard['source_label_runs'])
        change = next(runs,None)
        local = []
        checksum = hashlib.sha256()
        with Path(shard['source']).open('rb') as f:
            for i,line in enumerate(f):
                checksum.update(line)
                if change and change[0]==i:
                    label = change[1]
                    change = next(runs,None)
                if label!=LABEL:
                    continue
                msgs = orjson.loads(line)['messages']
                users = [m['content'] for m in msgs if m['role']=='user']
                answers = [m['content'] for m in msgs if m['role']=='assistant']
                category,ref = 'unmatched',None
                if len(users)==1:
                    q = digest(users[0])
                    if q in questions:
                        category,ref = 'question_only',questions[q]
                        if len(answers)==1:
                            key = q+digest(answers[0])
                            if key in pairs:
                                category,ref = 'complete_pair',pairs[key]
                            elif key in finals:
                                category,ref = 'final_answer_pair',finals[key]
                counts[category] += 1
                local.append([i,category,ref])
        require(len(local)==shard['upstream_counts'][LABEL] and checksum.hexdigest()==shard['sha256'],'retained shard mismatch')
        evidence.append(dict(directory=shard['directory'],matches=local))
    require(sum(counts.values())==688326,'retained coverage mismatch')
    result = dict(revision=REVISION,card_sha256=sha(root/'card.md'),archive=archive,source_sha256=sha(source),counts=counts,shards=evidence)
    path = HERE/'ultradata-miromind.json.gz'
    temp = path.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(result))
    temp.replace(path)
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
