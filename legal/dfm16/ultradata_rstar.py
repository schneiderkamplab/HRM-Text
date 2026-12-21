"""Compare retained rStar questions and responses to its SFT and RL problem splits."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import sys

from huggingface_hub import HfApi
import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from ultradata_miromind import digest
from ultradata_opencode_instruct import retained_inputs


def main(root):
    source = 'ultradata-query-sources.json.gz'
    card = next(m for m in load(HERE/'ultradata-code-source-cards.json') if m['repository']=='microsoft/rStar-Coder')
    require(sha(root/'README.md')==card['card_sha256'],'card mismatch')
    shards,wanted = retained_inputs(source,'rStar-Coder')
    hits = defaultdict(dict)
    files = []
    for split,nfiles in [('seed_sft',20),('synthetic_sft',15),('synthetic_rl',1)]:
        tree = sorted(HfApi().list_repo_tree(card['repository'],path_in_repo=split,repo_type='dataset',revision=card['revision']),key=lambda e:e.path)
        require(len(tree)==nfiles,'incomplete split')
        for entry in tree:
            path = root/entry.path
            require(sha(path)==entry.lfs.sha256,'source digest mismatch')
            pf = pq.ParquetFile(path)
            cols = [c for c in ('question','response','seed_source','seed_question','question_id') if c in pf.schema_arrow.names]
            i = 0
            for batch in pf.iter_batches(columns=cols,batch_size=512):
                for row in batch.to_pylist():
                    q = digest(row['question']) if row['question'] else None
                    if q in wanted:
                        group = (split,row.get('seed_source'))
                        ref = [len(files),i,row.get('question_id')]
                        hits[q,None].setdefault(group,ref)
                        if row.get('response'):
                            hits[q,digest(row['response'])].setdefault(group,ref)
                    i += 1
            require(i==pf.metadata.num_rows,'row count mismatch')
            files.append(dict(path=entry.path,rows=i,sha256=entry.lfs.sha256))
    counts = Counter()
    evidence = []
    for loc,rows in shards.items():
        local = []
        for i,q,a in rows:
            questions = hits.get((q,None),{})
            pairs = hits.get((q,a),{}) if a else {}
            kind = 'complete_pair' if pairs else 'question_only' if questions else 'unmatched'
            counts[kind] += 1
            local.append([i,kind,[[s,o,r] for (s,o),r in questions.items()],[[s,o,r] for (s,o),r in pairs.items()]])
        evidence.append(dict(directory=loc,matches=local))
    dst = HERE/'ultradata-rstar.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(card=card,files=files,source_sha256=sha(HERE/source),counts=counts,shards=evidence)))
    tmp.replace(dst)
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
