"""Look for complete Quoref passages in dated Wikipedia revisions of the CMU pages."""
import json
from pathlib import Path
import sys
import time
import zipfile

from lxml import html
import requests

from build import HERE, load, require, sha


def main(archive,cache):
    source=HERE/'quoref-cmu-contexts.json'
    require(sha(archive)==load(source)['quoref_archive_sha256'],'archive changed')
    contexts={}
    with zipfile.ZipFile(archive) as z:
        for split in ('train','dev'):
            for art in json.loads(z.read(f'quoref-train-dev-v0.1/quoref-{split}-v0.1.json'))['data']:
                contexts.update({v['context_id']:' '.join(v['context'].split()) for v in art['paragraphs']})
    cache.mkdir(parents=True,exist_ok=True)
    session=requests.Session()
    session.headers['User-Agent']='DFM16DatasetAudit/1.0 (dataset source attribution audit)'
    cutoff='2019-08-12T23:59:59Z'
    def fetch(path,params):
        if not path.exists():
            for _ in range(10):
                r=session.get('https://en.wikipedia.org/w/api.php',params=dict(format='json',**params),timeout=30)
                if r.status_code in (429,503):
                    time.sleep(max(60,int(r.headers.get('Retry-After',60))))
                    continue
                r.raise_for_status()
                result=r.json()
                require('error' not in result,'MediaWiki query failed')
                path.write_text(json.dumps(result))
                time.sleep(2)
                break
        return load(path)
    out=[]
    for row in load(source)['matches']:
        pid=row['wikipedia_page_id']
        result=fetch(cache/f'{pid}-20190812.json',dict(action='query',pageids=pid,prop='revisions',
                    rvprop='ids|timestamp',rvlimit=1,rvstart=cutoff))
        page=result['query']['pages'][str(pid)]
        revisions=page.get('revisions',[])
        item=dict(context_id=row['context_id'],historical_page_id=pid,cutoff=cutoff,revision=None)
        if revisions:
            rev=revisions[0]
            parsed=fetch(cache/f"{rev['revid']}-parsed.json",dict(action='parse',oldid=rev['revid'],prop='text'))
            body=parsed['parse']
            require(body['revid']==rev['revid'] and body['pageid']==pid,'rendered revision mismatch')
            tree=html.fromstring(body['text']['*'])
            for ref in tree.xpath('//sup[contains(@class,"reference")]'):
                ref.drop_tree()
            text=' '.join(' '.join(p.text_content() for p in tree.xpath('//p')).split())
            item.update(revision=rev['revid'],timestamp=rev['timestamp'],title=body['title'],
                        exact_visible_context=contexts[row['context_id']] in text)
        out.append(item)
    (HERE/'quoref-cmu-historical-revisions.json').write_text(json.dumps(dict(source_sha256=sha(source),contexts=out),indent=2)+'\n')
    print(len(out),sum(v.get('exact_visible_context',False) for v in out))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
