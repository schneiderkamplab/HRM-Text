"""Resolve revision-prefixed SWE tasks and retain their upstream root license notices."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import re

import orjson
import requests

from build import HERE, load, require, sha


def fetch(item):
    (repo,prefix),count=item
    record=dict(repository=repo,prefix=prefix,trajectories=count)
    with requests.Session() as session:
        try:
            with session.get(f'https://github.com/{repo}/commit/{prefix}.patch',stream=True,timeout=20) as response:
                response.raise_for_status()
                match=re.match(rb'^From ([a-f0-9]{40}) ',next(response.iter_lines(),b''))
                commit=match[1].decode() if match else ''
            if not commit.startswith(prefix):
                response=session.get(f'https://api.github.com/repos/{repo}/commits/{prefix}',timeout=20)
                response.raise_for_status()
                commit=response.json()['sha']
            require(re.fullmatch('[a-f0-9]{40}',commit) and commit.startswith(prefix),'commit response mismatch')
            record['commit']=commit
            for name in ('LICENSE','LICENSE.txt','LICENSE.md','COPYING','COPYING.txt','LICENCE','LICENSE.rst','LICENSE.md.txt','COPYING.md','LICENSE-MIT','license.txt','license','LICENSE.rst.txt'):
                url=f'https://raw.githubusercontent.com/{repo}/{commit}/{name}'
                response=session.get(url,timeout=20)
                if response.status_code==404:
                    continue
                response.raise_for_status()
                data=response.content
                require(data and b'<html' not in data[:100].lower(),'unexpected license response')
                record.update(license_url=url,notice_sha256=hashlib.sha256(data).hexdigest())
                return record,data
            record['unresolved']='No notice at the checked root paths'
        except (requests.RequestException,ValueError) as exc:
            record['unresolved']=str(exc)
    return record,None


def main():
    source=HERE/'terminal-swe-tasks.jsonl.gz'
    require(sha(source)==load(HERE/'terminal-swe-tasks.json')['records_sha256'],'trajectory index changed')
    with gzip.open(source) as stream:
        counts=Counter((r['repository'],r['revision_prefix']) for r in map(orjson.loads,stream) if 'revision_prefix' in r)
    records=[]
    notices={}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for record,data in pool.map(fetch,sorted(counts.items())):
            records.append(record)
            if data is not None:
                notices[record['notice_sha256']]=data
    bundle=HERE/'terminal-root-notices.jsonl.gz'
    with bundle.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as writer:
        import base64
        for key,data in sorted(notices.items()):
            writer.write(orjson.dumps(dict(sha256=key,base64=base64.b64encode(data).decode()))+b'\n')
    print(json.dumps(dict(source_sha256=sha(source),notices_sha256=sha(bundle),records=records),indent=2))


if __name__=='__main__':
    main()
