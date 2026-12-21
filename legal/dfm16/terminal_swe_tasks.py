"""Reconcile NVIDIA's repository identifiers and compare them with SWE-bench test IDs."""
from collections import Counter
import gzip
import json
from pathlib import Path
import re
import sys

import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha


def main(benchmark):
    root=DATA/'converted_sources/nemotron_terminal_corpus_native'
    manifest=load(root/'manifest.json')
    entry=next(x for x in manifest['files'] if x['source_file']=='dataset_adapters/swe.parquet')
    original=DATA/'downloads/datasets/nemotron_terminal_corpus'/entry['source_file']
    table=pq.read_table(original,columns=['task','run_id'])
    converted=pq.read_table(root/entry['output_file'],columns=['upstream_metadata'])
    ids=pq.read_table(benchmark,columns=['instance_id']).column(0).to_pylist()
    official={i.casefold() for i in ids}
    rows=Counter()
    repositories=Counter()
    matches=[]
    index=HERE/'terminal-swe-tasks.jsonl.gz'
    with index.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as writer:
        for i,(task,run,metadata) in enumerate(zip(table['task'],table['run_id'],converted['upstream_metadata'],strict=True)):
            task,run=task.as_py(),run.as_py()
            r=orjson.loads(metadata.as_py())
            require((r['task'],r['run_id'])==(task,run),'converted trajectory identity mismatch')
            issue=re.fullmatch(r'([\w.-]+)__([\w.-]+)-(\d+)',task)
            revision=re.fullmatch(r'([\w.-]+)__([\w.-]+)\.([a-fA-F0-9]{7,40})\.(.+)__([\w-]+)',task)
            pull=re.fullmatch(r'([\w.-]+)__([\w.-]+)\.([a-fA-F0-9]{7,40})\.pr_(\d+)',task)
            record=dict(converted_row=i,task=task,run_id=run)
            if issue or revision or pull:
                m=issue or revision or pull
                repo=m[1]+'/'+m[2]
                repositories[repo.casefold()]+=1
                record['repository']=repo
                record['number' if issue else 'revision_prefix']=m[3]
            if pull:
                record['number']=pull[4]
            rows['revision_and_pr' if pull else 'numbered' if issue else 'revision_prefix' if revision else 'unparsed']+=1
            if task.casefold() in official or (pull and f'{pull[1]}__{pull[2]}-{pull[4]}'.casefold() in official):
                matches.append(task)
            writer.write(orjson.dumps(record)+b'\n')
    print(json.dumps(dict(source_sha256=sha(original),manifest_sha256=sha(root/'manifest.json'),
                          records_sha256=sha(index),counts=rows,distinct_repositories=len(repositories),
                          benchmark_url='https://huggingface.co/datasets/princeton-nlp/SWE-bench/blob/e48e2bd1e9fecd5bbd641e9414ac59da9f2e69f6/data/test-00000-of-00001.parquet',
                          benchmark_sha256=sha(benchmark),benchmark_test_rows=len(ids),matching_test_ids=matches),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]))
