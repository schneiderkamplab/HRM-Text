"""Reconcile QuALITY article rights and answer labels against the authors' training archive."""
import argparse
import hashlib
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA, ROOT, load, require, sha
sys.path.insert(0,str(ROOT))
from scripts.dfm16_decision_adapters import adapt


def identity(article,question,options):
    normalized = [' '.join(field.split()) for field in [article,question,*options]]
    return hashlib.sha256(orjson.dumps(normalized)).digest()


def main(archive):
    repo = 'emozilla/quality'
    source = next(r for r in load(ROOT/'config/dfm16_decision_sources.json')['sources'] if r['repo_id']==repo)
    file, = source['files']
    parquet = Path(source['local_snapshot'])/file['path']
    require(sha(parquet)==file['sha256'],'acquired file digest mismatch')
    reference = {}
    articles = {}
    with zipfile.ZipFile(archive) as z, z.open('QuALITY.v1.0.1.htmlstripped.train') as stream:
        for line in stream:
            doc = orjson.loads(line)
            article_id = doc['article_id']
            articles[article_id] = {k:doc[k] for k in ('source','title','author','year','url','license')}
            for q in doc['questions']:
                key = identity(doc['article'],q['question'],q['options'])
                require(key not in reference,'ambiguous original')
                reference[key] = (article_id,int(q['gold_label'])-1)
    rows = pq.read_table(parquet).to_pylist()
    joined = []
    for row in rows:
        article_id,gold = reference.pop(identity(row['article'],row['question'],row['options']))
        require(row['answer']==gold,'source label mismatch')
        joined.append((article_id,gold))
    require(not reference,'unmatched author records')
    folder = DATA/'dfm16/decisions-v1'/source['name']
    counts = Counter()
    seen = set()
    shards = {}
    for path in sorted((folder/'input/direct').glob('*.jsonl')):
        native = folder/'tokenized/direct'/path.name
        sizes = np.load(native/'inst_len.npy') + np.load(native/'resp_len.npy')
        ranges = []
        offset = 0
        with path.open('rb') as stream:
            for line,size in zip(stream,sizes,strict=True):
                kept = orjson.loads(line)
                i = kept['provenance']['source_row']
                article,gold = joined[i]
                require(i not in seen and kept['provenance']['source_file_sha256']==file['sha256'],'source locator')
                seen.add(i)
                converted, = adapt(repo,rows[i],str(i))
                require(converted['messages']==kept['messages'],'conversion changed')
                target = kept['messages'][-1]['content'].split('. ',1)[1]
                require(target!=rows[i]['options'][gold].strip(),'retained answer matches gold')
                end = offset+int(size)
                ranges.append([offset,end,article])
                offset = end
                val = articles[article]
                val['retained_rows'] = val.get('retained_rows',0)+1
                val['retained_tokens'] = val.get('retained_tokens',0)+int(size)
                counts['wrong_targets']+=1
                counts['affected_tokens']+=int(size)
        shards[path.name] = ranges
    require(counts['wrong_targets']==load(folder/'conversion.json')['counts']['direct'],'incomplete retained coverage')
    print(json.dumps(dict(author_archive='https://github.com/nyu-mll/quality/blob/f84977c40dbfef70c9cab48037b7becfc8e45f73/data/v1.0.1/QuALITY.v1.0.1.zip',
                          archive_sha256=sha(archive),parquet_sha256=file['sha256'],source_rows=len(rows),
                          counts=counts,articles=articles,shards=shards),ensure_ascii=False,indent=2))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('archive',type=Path)
    main(parser.parse_args().archive)
