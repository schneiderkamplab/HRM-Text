"""Resolve publisher registry page IDs using the English Wikipedia API."""
import gzip
import json
from pathlib import Path
import time
import requests
from build import HERE, load, require, sha


def main():
    register=HERE/'duorc-wikipedia-article-register.jsonl.gz'
    require(sha(register)==load(HERE/'duorc-wikipedia-article-register.json')['records_sha256'],'register mismatch')
    with gzip.open(register) as stream:
        ids=[json.loads(line)['page_id'] for line in stream]
    cache=Path('/var/tmp/dfm16-duorc-resolution')
    cache.mkdir(exist_ok=True)
    session=requests.Session()
    session.headers['User-Agent']='DFM16DatasetAudit/1.0 (dataset source attribution audit)'
    records=[]
    for pos in range(0,len(ids),50):
        batch=ids[pos:pos+50]
        path=cache/f'{pos}.json'
        if not path.exists():
            for attempt in range(8):
                response=session.get('https://en.wikipedia.org/w/api.php',params=dict(action='query',format='json',
                                     pageids='|'.join(map(str,batch)),prop='info',inprop='url',maxlag=5),timeout=30)
                if response.status_code in (429,503):
                    time.sleep(max(int(response.headers.get('Retry-After','60')),60))
                    continue
                response.raise_for_status()
                result=response.json()
                if result.get('error',{}).get('code')=='maxlag':
                    time.sleep(10)
                    continue
                pages=result['query']['pages']
                require(set(map(int,pages))==set(batch),'partial response')
                path.write_text(json.dumps(pages))
                break
            time.sleep(2)
        pages=load(path)
        require(set(map(int,pages))==set(batch),'batch mismatch')
        for pid in batch:
            v=pages[str(pid)]
            records.append(dict(page_id=pid,missing='missing' in v,redirect='redirect' in v,title=v.get('title'),
                                url=v.get('fullurl'),revision=v.get('lastrevid'),namespace=v.get('ns')))
    (HERE/'duorc-wikipedia-page-resolution.json').write_text(json.dumps(dict(register_sha256=sha(register),pages=records))+'\n')


if __name__=='__main__':
    main()
