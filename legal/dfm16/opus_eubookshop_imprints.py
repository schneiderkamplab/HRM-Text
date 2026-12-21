"""Verify adjacent publisher imprints for EUbookshop commercial reproduction exceptions."""
import gzip
import re
import sys
import zipfile
from pathlib import Path

import orjson

from build import HERE, require, sha


def main(archive):
    notices = HERE / 'opus-eubookshop-notice-candidates.json.gz'
    origins = HERE / 'opus-document-origins.json.gz'
    candidates = orjson.loads(gzip.open(notices).read())
    docs = orjson.loads(gzip.open(origins).read())['corpora']['EUbookshop']
    require(sha(archive) == docs['release_sha256'] == candidates['release_sha256'], 'archive changed')
    require(sha(origins) == candidates['document_sha256'], 'document map changed')
    starts = {row for row, _ in docs['release_row_runs']}
    rows = {r['row']: (int(doc), r['text']) for doc, hits in candidates['hits'].items()
            for r in hits if r['lang'] == 'en' and 'except for commercial purposes' in r['text'].lower()}
    publisher = re.compile(r'Luxembourg:\s*Office for Official Publications of the European Communities,?\s*(\d{4})', re.I)
    danish_exception = re.compile(
        r'ikke (?:til|fil) kommercielle (?:formål|formal|fonnål)|ikke sker i kommercielt øjemed'
        r'|undtagen til kommercielle formål|undtagen i forretningsmæssigt øjemed', re.I)
    records = {}
    previous = ''
    with zipfile.ZipFile(archive) as z, z.open('EUbookshop.da-en.en') as stream, z.open('EUbookshop.da-en.da') as danish:
        for i, (line, aligned) in enumerate(zip(stream, danish, strict=True)):
            current = line.decode().strip()
            if i in rows and i not in starts:
                doc, notice = rows[i]
                match = publisher.search(previous)
                if match and current.startswith(notice):
                    item = records.setdefault(str(doc), dict(source_pair=docs['source_pairs'][doc],
                        stored_tokens=sum(v['tokens'][doc] for v in docs['physical_by_document'].values()), imprints=[]))
                    da_text = aligned.decode().strip()
                    item['imprints'].append(dict(row=i, year=int(match[1]), publisher_text=previous,
                        notice=current, aligned_danish=da_text,
                        danish_exception_matched=bool(danish_exception.search(da_text))))
            previous = current
    out = dict(release_sha256=docs['release_sha256'], notices_sha256=sha(notices), documents=records,
               stored_tokens=sum(v['stored_tokens'] for v in records.values()))
    (HERE / 'opus-eubookshop-commercial-exceptions.json').write_bytes(orjson.dumps(out, option=orjson.OPT_INDENT_2))
    print(len(records), out['stored_tokens'])


if __name__ == '__main__':
    main(Path(sys.argv[1]))
