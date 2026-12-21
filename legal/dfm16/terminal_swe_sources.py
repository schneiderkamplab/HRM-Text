"""Reconcile numbered Terminal SWE trajectories to pinned upstream tasks and statements."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha


def main(directory):
    tasks_path=HERE/'terminal-swe-tasks.jsonl.gz'
    require(sha(tasks_path)==load(HERE/'terminal-swe-tasks.json')['records_sha256'],'task index changed')
    with gzip.open(tasks_path) as f:
        tasks=list(map(orjson.loads,f))
    wanted={r['task'].casefold() for r in tasks if 'number' in r and 'revision_prefix' not in r}
    sources=defaultdict(list)
    manifest=load(directory/'manifest.json')
    for spec in manifest:
        p=directory/spec['name']
        require(sha(p)==spec['sha256'],'publisher file mismatch')
        if p.suffix=='.jsonl':
            with p.open('rb') as f:
                for i,r in enumerate(map(orjson.loads,f)):
                    if r['instance_id'].casefold() in wanted:
                        sources[r['instance_id'].casefold()].append((p.name,i,r))
        else:
            f=pq.ParquetFile(p)
            fields=['repo','instance_id','base_commit','problem_statement']
            if 'license_name' in f.schema_arrow.names:
                fields.append('license_name')
            for i,r in enumerate(f.read(columns=fields).to_pylist()):
                if r['instance_id'].casefold() in wanted:
                    sources[r['instance_id'].casefold()].append((p.name,i,r))
    folder=DATA/'converted_sources/nemotron_terminal_corpus_native'
    manifest_path=folder/'manifest.json'
    entry=next(r for r in load(manifest_path)['files'] if r['source_file']=='dataset_adapters/swe.parquet')
    f=pq.ParquetFile(folder/entry['output_file'])
    index=HERE/'terminal-swe-source-matches.jsonl.gz'
    counts=Counter()
    i=0
    with index.open('wb') as raw,gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as writer:
        for batch in f.iter_batches(columns=['messages','upstream_metadata'],batch_size=128):
            for j in range(len(batch)):
                task=tasks[i]
                require(task['task']==orjson.loads(batch.column(1)[j].as_py())['task'],'task identity mismatch')
                i+=1
                hits=sources.get(task['task'].casefold(),[])
                if not hits:
                    continue
                message=batch.column(0)[j].values[0].as_py()
                require(message['role']=='user','unexpected first message')
                prompt=' '.join(message['content'].split())
                linked=[]
                for name,row,r in hits:
                    require(r['repo'].casefold()==task['repository'].casefold() and re.fullmatch('[a-fA-F0-9]{40}',r['base_commit']),
                            'publisher repository or base revision mismatch')
                    statement=' '.join((r['problem_statement'] or '').split())
                    linked.append(dict(file=name,row=row,base_commit=r['base_commit'],license_label=r.get('license_name'),
                                       full_statement_in_prompt=len(statement)>=80 and statement in prompt,
                                       statement_sha256=hashlib.sha256(statement.encode()).hexdigest()))
                counts['matching_tasks']+=1
                counts['consistent_base_commits']+=len({x['base_commit'] for x in linked})==1
                counts['full_statement_in_prompt']+=any(x['full_statement_in_prompt'] for x in linked)
                writer.write(orjson.dumps(dict(task=task['task'],converted_row=i-1,sources=linked))+b'\n')
    require(i==len(tasks),'trajectory coverage mismatch')
    print(json.dumps(dict(task_index_sha256=sha(tasks_path),publisher_files=manifest,numbered_tasks=len(wanted),
                          counts=counts,records_sha256=sha(index)),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]))
