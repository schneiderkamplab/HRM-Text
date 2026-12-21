"""Compare modern candidate title resolutions with archived revision identities."""
from collections import Counter
import gzip
from urllib.parse import unquote, urlsplit

import orjson

from build import HERE, sha


def main():
    modern = HERE / 'synth-wikipedia-candidate-pages.json.gz'
    historical = HERE / 'synth-wikipedia-historical-revisions.json.gz'
    with gzip.open(modern) as stream:
        titles = orjson.loads(stream.read())['titles']
    with gzip.open(historical) as stream:
        pages = orjson.loads(stream.read())['pages']
    counts = Counter()
    exceptions = []
    observed = set()
    for page in pages:
        path = urlsplit(page['url']).path
        if not path.startswith('/wiki/'):
            continue
        title = unquote(path[6:]).replace('_', ' ')
        if title not in titles:
            continue
        observed.add(title)
        live = titles[title]
        if live['page_id'] is None:
            counts['unresolved_current'] += 1
        elif live['page_id'] == page['page_id']:
            counts['same'] += 1
        else:
            counts['different'] += 1
            exceptions.append(dict(url=page['url'], revision=page['revision'],
                                   historical_id=page['page_id'], current_id=live['page_id'],
                                   current_title=live['title']))
    result = dict(historical_sha256=sha(historical), current_sha256=sha(modern),
                  compared_titles=len(observed), candidate_titles=len(titles),
                  revision_counts=counts, differences=exceptions)
    destination = HERE / 'synth-historical-current-page-id-check-complete.json'
    destination.write_bytes(orjson.dumps(result, option=orjson.OPT_INDENT_2))
    print(len(observed), counts)


if __name__ == '__main__':
    main()
