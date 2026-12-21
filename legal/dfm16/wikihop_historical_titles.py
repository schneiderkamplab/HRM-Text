"""Test candidate WikiHop titles against archived Wikipedia article revisions."""
from collections import Counter
import gzip
from hashlib import sha256
from pathlib import Path
import sys
import time

from lxml import html
import orjson
import pyarrow.parquet as pq
import requests

from build import HERE, load, require, sha
from wikihop_passage_titles import key


def main(kind,cache,leads_file=None):
    credits_file = HERE/'wikihop-physical-credit-candidates.json.gz'
    credits = orjson.loads(gzip.open(credits_file).read())['credits']
    selected = {h:r for h,r in credits.items() if r['kind']==kind}
    require(selected,'unknown title group')
    cache.mkdir(parents=True,exist_ok=True)
    by_title = {}
    for h,r in selected.items():
        for title in r['opening'] or r['title_urls']:
            by_title.setdefault(title,set()).add(h)
    if leads_file is not None:
        leads = load(leads_file)
        require(leads['group']==kind and set(leads['leads'])<=set(selected),'invalid supplementary passages')
        selected = {h:selected[h] for h in leads['leads']}
        by_title = {}
        for h,titles in leads['leads'].items():
            for title in titles:
                by_title.setdefault(title,set()).add(h)
    reference = Path('/var/tmp/dfm16-wikihop/train.parquet')
    meta, = [v for v in load(HERE/'wikihop-source.json')['shards'] if '/train/' in v['path']]
    require(sha(reference)==meta['sha256'],'WikiHop source changed')
    texts = {}
    for batch in pq.ParquetFile(reference).iter_batches(columns=['supports']):
        for docs in batch.column(0).to_pylist():
            for doc in docs:
                digest = key(doc).hex()
                if digest in selected:
                    texts[digest] = ' '.join(doc.split())
    require(set(texts)==set(selected),'missing source support')
    session = requests.Session()
    session.headers['User-Agent'] = 'DFM16DatasetAudit/1.0 (dataset source attribution audit)'
    cutoff = '2016-12-31T23:59:59Z'
    def fetch(name,params):
        path = cache/name
        if not path.exists():
            for retry in range(5):
                response = session.get('https://en.wikipedia.org/w/api.php',params=dict(format='json',**params),timeout=30)
                if response.status_code in (429,503):
                    time.sleep(int(response.headers.get('Retry-After','60')))
                    continue
                response.raise_for_status()
                document = response.json()
                require('error' not in document,'MediaWiki request failed')
                path.write_bytes(orjson.dumps(document))
                time.sleep(1)
                break
        return load(path),sha(path)
    matches = []
    for title,targets in sorted(by_title.items()):
        title_hash = sha256(title.encode()).hexdigest()
        doc,td = fetch(title_hash+'-20161231.json',dict(action='query',titles=title,prop='revisions',rvprop='ids|timestamp',rvlimit=1,rvstart=cutoff))
        page, = doc['query']['pages'].values()
        record = dict(title=title,title_response_sha256=td,passages=sorted(targets))
        if page.get('revisions'):
            rev, = page['revisions']
            page_id = page['pageid']
            doc,rd = fetch(str(rev['revid'])+'-parse.json',dict(action='parse',oldid=rev['revid'],prop='text'))
            item = doc['parse']
            require(item['revid']==rev['revid'] and item['pageid']==page_id,'wrong Wikipedia revision')
            tree = html.fromstring(item['text']['*'])
            for ref in tree.xpath('//sup[contains(@class,"reference")]'):
                ref.drop_tree()
            paragraphs = [' '.join(p.text_content().split()) for p in tree.xpath('//p')]
            record.update(page_id=page_id,oldid=rev['revid'],timestamp=rev['timestamp'],render_sha256=rd,
                          exact_locations={h:[i for i,p in enumerate(paragraphs) if texts[h] in p] for h in sorted(targets)})
        matches.append(record)
    result = dict(credits_sha256=sha(credits_file),source_sha256=meta['sha256'],cutoff=cutoff,group=kind,titles=matches)
    label = kind.replace('_','-')
    if leads_file is not None:
        result['leads_sha256'] = sha(leads_file)
        label += '-alternative-titles'
    dest = HERE/('wikihop-historical-'+label+'.json')
    dest.write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(len(selected),len(matches),len({h for r in matches for h,positions in r.get('exact_locations',{}).items() if positions}))


if __name__ == '__main__':
    main(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]) if len(sys.argv)>3 else None)
