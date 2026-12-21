"""Reconcile retained OpenCodeInstruct inputs and complete outputs to the pinned edition."""
from collections import Counter
from pathlib import Path
import gzip
import hashlib
import sys

from huggingface_hub import HfApi
import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from miromind_query_origins import read
from ultradata_miromind import digest


def retained_inputs(source,label):
    shards = {}
    wanted = set()
    for shard in read(source)['shards']:
        if label not in shard['upstream_counts']:
            continue
        changes = dict(shard['source_label_runs'])
        current = None
        rows = []
        checksum = hashlib.sha256()
        with Path(shard['source']).open('rb') as stream:
            for i,line in enumerate(stream):
                checksum.update(line)
                current = changes.get(i,current)
                if current != label:
                    continue
                msgs = orjson.loads(line)['messages']
                qs = [m['content'] for m in msgs if m['role']=='user']
                ans = [m['content'] for m in msgs if m['role']=='assistant']
                q = digest(qs[0]) if len(qs)==1 and qs[0].strip() else None
                a = digest(ans[0]) if len(ans)==1 and ans[0].strip() else None
                rows.append((i,q,a))
                if q:
                    wanted.add(q)
        require(len(rows)==shard['upstream_counts'][label] and checksum.hexdigest()==shard['sha256'],'retained shard changed')
        shards[shard['directory']] = rows
    require(wanted,'no retained questions')
    return shards,wanted


def main(root):
    source = 'ultradata-query-sources.json.gz'
    label = 'OpenCodeInstruct'
    card = next(m for m in load(HERE/'ultradata-code-source-cards.json') if m['repository']=='nvidia/'+label)
    require(sha(root/'README.md')==card['card_sha256'],'card mismatch')
    shards,wanted = retained_inputs(source,label)
    tree = HfApi().list_repo_tree(card['repository'],path_in_repo='data',repo_type='dataset',revision=card['revision'])
    files, questions, pairs = [], {}, {}
    for entry in sorted(tree,key=lambda e:e.path):
        path = root/entry.path
        require(sha(path)==entry.lfs.sha256,'native file mismatch')
        table = pq.ParquetFile(path)
        i = 0
        for batch in table.iter_batches(columns=['input','output','id','domain'],batch_size=512):
            for prompt,answer,uid,domain in zip(*(c.to_pylist() for c in batch.columns),strict=True):
                q = digest(prompt) if prompt else None
                if q in wanted:
                    ref = [len(files),i,uid,domain]
                    questions.setdefault(q,ref)
                    if answer and answer.strip():
                        pairs.setdefault((q,digest(answer)),ref)
                i += 1
        require(i==table.metadata.num_rows,'native row count mismatch')
        files.append(dict(path=entry.path,sha256=entry.lfs.sha256,rows=i))
    require(len(files)==50,'incomplete native edition')
    counts = Counter()
    evidence = []
    for loc,rows in shards.items():
        local = []
        for i,q,a in rows:
            ref = pairs.get((q,a))
            kind = 'complete_pair' if ref else 'question_only' if q in questions else 'unmatched'
            counts[kind] += 1
            local.append([i,kind,ref or questions.get(q)])
        evidence.append(dict(directory=loc,matches=local))
    dst = HERE/'ultradata-opencode-instruct.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(card=card,files=files,source_sha256=sha(HERE/source),counts=counts,shards=evidence)))
    tmp.replace(dst)
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
