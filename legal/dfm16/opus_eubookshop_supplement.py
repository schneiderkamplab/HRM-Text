"""Combine the automated and individual supplementary EUbookshop findings."""
import gzip

import orjson

from build import HERE, load, require, sha


def main():
    initial = HERE / 'opus-eubookshop-additional-imprints.json'
    reviewed = HERE / 'opus-eubookshop-danish-notice-context.json'
    auto, manual = load(initial), load(reviewed)
    require(manual['parent_sha256'] == sha(initial), 'parent changed')
    docs = auto['documents']
    for doc, v in manual['documents'].items():
        if v['danish_finding'] != 'commercial_exception':
            continue
        row, = docs[doc]['imprints']
        require(row['row'] == v['notice_row'] and
                row['aligned_danish'] == v['danish_context'][str(row['row'])], 'notice mismatch')
        row['danish_exception_matched'] = True
        row['review'] = reviewed.name
    notices = HERE / 'opus-eubookshop-supplementary-notices.json'
    notices.write_bytes(orjson.dumps(dict(**auto,manual_sha256=sha(reviewed),automatic_sha256=sha(initial)),
                                     option=orjson.OPT_INDENT_2))
    ranges = []
    parents = {}
    for stem, source in [('additional',initial),('reviewed',reviewed)]:
        path = HERE / ('opus-eubookshop-' + stem + '-scope.json.gz')
        scope = orjson.loads(gzip.open(path).read())
        require(scope['imprints_sha256'] == sha(source) and scope['origins_sha256'] == auto['origins_sha256'],
                'scope evidence mismatch')
        parents[path.name] = sha(path)
        ranges.extend(scope['ranges'])
    ranges.sort(key=lambda r:r[4])
    require(all(a[5]<=b[4] for a,b in zip(ranges,ranges[1:])), 'overlapping scopes')
    scope.update(ranges=ranges,parents=parents,imprints_sha256=sha(notices),
                 examples=sum(r[3]-r[2] for r in ranges),tokens=sum(r[5]-r[4] for r in ranges))
    with (HERE/'opus-eubookshop-supplementary-scope.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(scope))
    print(len({r[1] for r in ranges}),scope['examples'],scope['tokens'])


if __name__ == '__main__':
    main()
