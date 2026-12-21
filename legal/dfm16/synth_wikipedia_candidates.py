"""Resolve listed ambiguous SYNTH Wikipedia titles to current page IDs."""
from collections import Counter
import gzip
import hashlib
from pathlib import Path
import time
from urllib3.util.retry import Retry
from urllib.parse import unquote, urlsplit

import orjson
import requests

from build import HERE, load, require, sha


def main():
    source=HERE/'synth-unassigned-candidates-500.jsonl.gz'
    require(sha(source)==load(HERE/'synth-unassigned-candidates-500.json')['records_sha256'],'candidate ledger changed')
    blocks=[]
    titles=set()
    with gzip.open(source) as stream:
        for line in stream:
            row=orjson.loads(line)
            candidates=set()
            for item in row['candidates']:
                if item['listed']:
                    url=urlsplit(item['url'])
                    require(url.hostname=='en.wikipedia.org' and url.path.startswith('/wiki/'),'unexpected URL')
                    candidates.add(unquote(url.path[6:]).replace('_',' '))
            blocks.append((row['start'],row['end'],sorted(candidates)))
            titles.update(candidates)
    titles=sorted(titles)
    endpoint='https://en.wikipedia.org/w/api.php'
    resolved={}
    with requests.Session() as session:
        session.headers['User-Agent']='DFM16 source provenance research/1.0'
        session.mount('https://',requests.adapters.HTTPAdapter(max_retries=Retry(total=6,backoff_factor=2,status_forcelist=(429,502,503,504))))
        cache=Path('/var/tmp/dfm16-synth-wiki-pageids')
        cache.mkdir(exist_ok=True)
        for i in range(0,len(titles),40):
            batch=titles[i:i+40]
            saved=cache/(hashlib.sha256(orjson.dumps(batch)).hexdigest()+'.json')
            if not saved.exists():
                time.sleep(2)
                response=session.get(endpoint,params=dict(action='query',format='json',formatversion=2,
                                     redirects=1,titles='|'.join(batch)),timeout=30)
                response.raise_for_status()
                query=response.json()['query']
                saved.write_bytes(orjson.dumps(query))
            query=orjson.loads(saved.read_bytes())
            aliases={r['from']:r['to'] for k in ('normalized','redirects') for r in query.get(k,[])}
            pages={r['title']:r for r in query['pages']}
            for title in batch:
                seen=set()
                t=title
                while t in aliases and t not in seen:
                    seen.add(t)
                    t=aliases[t]
                page=pages.get(t,{})
                resolved[title]=dict(title=t,page_id=page.get('pageid'),aliases=sorted(seen))
    groups=Counter()
    for a,b,names in blocks:
        ids=[resolved[t]['page_id'] for t in names]
        k='unlisted' if not ids else 'unresolved title' if None in ids else 'single current page' if len(set(ids))==1 else 'distinct current pages'
        groups[k,'blocks']+=1
        groups[k,'tokens']+=b-a
    stats={k:{v:groups[k,v] for v in ('blocks','tokens')} for k,_ in groups}
    result=dict(source_sha256=sha(source),endpoint=endpoint,scope='Current page IDs; historical revision and copied-from page unverified.',titles=resolved,groups=stats)
    with gzip.open(HERE/'synth-wikipedia-candidate-pages.json.gz','wb') as stream:
        stream.write(orjson.dumps(result))
    print(len(resolved),stats)


if __name__=='__main__':
    main()
