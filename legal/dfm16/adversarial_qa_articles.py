"""Resolve SQuAD article credits to Wikipedia pages and contributor histories."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from urllib.parse import unquote

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import time

from build import HERE, load, require, sha


def main():
    source = HERE/'adversarial-qa-squad-passages.json'
    counts = defaultdict(Counter)
    for row in load(source)['passages']:
        counts[row['title']][row['split']] += 1
    titles = sorted(counts)
    output = []
    with requests.Session() as session:
        session.mount('https://',HTTPAdapter(max_retries=Retry(total=6,status_forcelist=(429,503),backoff_factor=2)))
        session.headers['User-Agent'] = 'DFM16DatasetAudit/1.0 (dataset source attribution audit)'
        for start in range(0,len(titles),40):
            batch = titles[start:start+40]
            names = [unquote(t).replace('_',' ') for t in batch]
            response = session.get('https://en.wikipedia.org/w/api.php',params=dict(
                action='query',format='json',formatversion=2,redirects=1,prop='info|pageprops',
                ppprop='disambiguation',inprop='url',titles='|'.join(names)),timeout=30)
            response.raise_for_status()
            time.sleep(2)
            query = response.json()['query']
            redirects = {r['from']:r for r in query.get('redirects',[])}
            normal = {r['from']:r['to'] for r in query.get('normalized',[])}
            pages = {p['title']:p for p in query['pages']}
            for credited,name in zip(batch,names,strict=True):
                title = normal.get(name,name)
                chain = []
                while title in redirects:
                    require(title not in [r['from'] for r in chain],'redirect loop')
                    chain.append(redirects[title])
                    title = redirects[title]['to']
                p = pages[title]
                record = dict(credited_title=credited,passages=dict(counts[credited]),redirects=chain,
                              resolved_title=title,missing=p.get('missing',False))
                if not record['missing']:
                    pid = p['pageid']
                    record.update(page_id=pid,url=p['fullurl'],disambiguation='disambiguation' in p.get('pageprops',{}),
                                  history_url=f'https://en.wikipedia.org/w/index.php?curid={pid}&action=history')
                output.append(record)
    require(len(output)==len(counts),'incomplete title join')
    target = HERE/'adversarial-qa-wikipedia-articles.json'
    target.write_text(json.dumps(dict(source_sha256=sha(source),checked_utc=datetime.now(timezone.utc).isoformat(),
                                      articles=output),indent=2)+'\n')


if __name__=='__main__':
    main()
