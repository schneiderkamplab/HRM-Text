"""Resolve listed candidate Wikipedia titles and count blocks sharing a current destination."""
from collections import Counter
import gzip
import json
from pathlib import Path
import time
from urllib.parse import unquote, urlsplit

import requests

from build import HERE, load, require, sha


def title(url):
    parsed = urlsplit(url)
    require(parsed.netloc == 'en.wikipedia.org' and parsed.path.startswith('/wiki/'), 'unexpected source URL')
    return unquote(parsed.path[6:]).replace('_', ' ')


def main():
    source = HERE/'synth-unassigned-candidates-500.jsonl.gz'
    require(sha(source) == load(HERE/'synth-unassigned-candidates-500.json')['records_sha256'], 'candidate register changed')
    with gzip.open(source) as stream:
        rows = [json.loads(line) for line in stream]
    titles = sorted({title(c['url']) for row in rows for c in row['candidates'] if c['listed']})
    cache = Path('/var/tmp/dfm16-synth-candidate-destinations')
    cache.mkdir(exist_ok=True)
    session = requests.Session()
    session.headers['User-Agent'] = 'DFM16DatasetAudit/1.0 (dataset source attribution audit)'
    destinations = {}
    for i in range(0,len(titles),50):
        batch = titles[i:i+50]
        path = cache/f'{i}.json'
        if not path.exists():
            for _ in range(10):
                response = session.get('https://en.wikipedia.org/w/api.php',params=dict(action='query',format='json',
                                       titles='|'.join(batch),redirects=1,prop='info',maxlag=5),timeout=30)
                if response.status_code in (429,503):
                    time.sleep(max(60,int(response.headers.get('Retry-After',60))))
                    continue
                response.raise_for_status()
                result = response.json()
                if result.get('error',{}).get('code')=='maxlag':
                    time.sleep(10)
                    continue
                path.write_text(json.dumps(dict(batch=batch,query=result['query'])))
                break
            time.sleep(2)
        cached = load(path)
        require(cached['batch']==batch,'cached query changed')
        query = cached['query']
        routes = {v['from']: v['to'] for kind in ('normalized','redirects') for v in query.get(kind,[])}
        pages = {v['title']:v for v in query['pages'].values()}
        for initial in batch:
            final = initial
            visited = set()
            while final in routes:
                require(final not in visited,'redirect loop')
                visited.add(final)
                final = routes[final]
            page = pages[final]
            destinations[initial] = dict(title=final,page_id=page.get('pageid'),revision=page.get('lastrevid'))
    totals = Counter()
    for row in rows:
        ids = {destinations[title(c['url'])]['page_id'] for c in row['candidates'] if c['listed']}
        status = ('none_listed' if not ids else 'missing_destination' if None in ids else
                  'one_current_page' if len(ids)==1 else 'multiple_current_pages')
        totals[status+'_blocks'] += 1
        totals[status+'_tokens'] += row['end']-row['start']
    (HERE/'synth-candidate-destinations.json').write_text(json.dumps(dict(register_sha256=sha(source),
        counts=totals,destinations=destinations),indent=2)+'\n')


if __name__ == '__main__':
    main()
