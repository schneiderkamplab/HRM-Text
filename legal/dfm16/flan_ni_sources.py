"""Recover each NIv2 task's original source and instance license from pinned Git blobs."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import tarfile

import orjson

from build import HERE, load, require, sha, write_rows
from flan_ni_tasks import RAW


def main(archive):
    source=HERE/'flan-ni-tasks.json'
    inventory=load(source)
    tasks={r['task']:r for r in inventory['rows']}
    rows={}
    with tarfile.open(archive,mode='r|gz') as stream:
        for member in stream:
            path=Path(member.name)
            if path.parent.name!='tasks' or path.suffix!='.json' or path.stem not in tasks:
                continue
            task=path.stem
            info=tasks[task]
            raw=stream.extractfile(member).read()
            digest=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
            require(task not in rows and digest==info['blob'],'task blob mismatch')
            try:
                doc=orjson.loads(raw)
            except orjson.JSONDecodeError:
                doc=json.loads(raw,parse_constant=lambda _:None)
            rows[task]=dict(task=task,blob=digest,url=RAW+'tasks/'+path.name,sources=doc.get('Source'),
                            source_urls=doc.get('URL'),contributors=doc.get('Contributors'),
                            domains=doc.get('Domains'),instance_license=doc.get('Instance License'))
    require(set(rows)==set(tasks),'missing upstream tasks')
    task_counts,token_counts=Counter(),Counter()
    for task,row in rows.items():
        labels=row['instance_license']
        key=json.dumps(labels,ensure_ascii=False)
        task_counts[key]+=1
        token_counts[key]+=sum(tasks[task]['tokens_by_variant'].values())
    out=HERE/'flan-ni-sources.jsonl.gz'
    write_rows(out,(rows[k] for k in sorted(rows)))
    print(json.dumps(dict(task_receipt_sha256=sha(source),archive_sha256=sha(archive),records_sha256=sha(out),
                          tasks=len(rows),distinct_source_labels=len({s for r in rows.values() for s in r['sources'] or []}),
                          tasks_with_source=sum(bool(r['sources']) for r in rows.values()),
                          tasks_with_source_url=sum(any(isinstance(url,str) and url.startswith(('http://','https://')) for url in r['source_urls'] or []) for r in rows.values()),
                          tasks_by_instance_license=task_counts,tokens_by_instance_license=token_counts),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]))
