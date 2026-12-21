"""Find publication imprints near the remaining English commercial exceptions."""
from bisect import bisect_right
import gzip
import re
import sys
import zipfile
from pathlib import Path

import orjson

from build import HERE, load, require, sha


def main(archive):
    origins = HERE / 'opus-document-origins.json.gz'
    notices = HERE / 'opus-eubookshop-notice-candidates.json.gz'
    initial = HERE / 'opus-eubookshop-commercial-exceptions.json'
    docs = orjson.loads(gzip.open(origins).read())['corpora']['EUbookshop']
    candidates = orjson.loads(gzip.open(notices).read())
    known = load(initial)
    require(sha(archive) == docs['release_sha256'] == known['release_sha256'] == candidates['release_sha256'],
            'release mismatch')
    require(sha(origins) == candidates['document_sha256'], 'document map mismatch')
    owner = re.compile(
        r'Luxembourg\s*:?\s*Office for Offic(?:ial|iai|al) Publications of the European Communities[,.]?\s*(?:19|20)\s*\d\s*\d'
        r'|Brussels:\s*General Secretariat of the Economic and Social Committee,\s*\d{4}'
        r'|(?:Copyright:\s*|©\s*)(?:European Communities|European Foundation for the Improvement of Living and Working Conditions|European Agency for Safety and Health at Work)\b', re.I)
    restriction = re.compile(r'ikke (?:til|fil) kommercielle (?:formål|formal|fonnål)|ikke sker i kommercielt øjemed'
                             r'|undtagen til kommercielle formål|undtagen i forretningsmæssigt øjemed', re.I)
    rows = {r['row']: int(doc) for doc,hits in candidates['hits'].items() if doc not in known['documents']
            for r in hits if r['lang']=='en' and 'except for commercial purposes' in r['text'].lower()}
    starts, ids = zip(*docs['release_row_runs'])
    wanted = {i for row, doc in rows.items() for i in range(max(0,row-4),row+5)
              if ids[bisect_right(starts,i)-1] == doc}
    excerpts = {}
    with zipfile.ZipFile(archive) as z, z.open('EUbookshop.da-en.en') as en, z.open('EUbookshop.da-en.da') as da:
        for i,(english,danish) in enumerate(zip(en,da,strict=True)):
            if i in wanted:
                excerpts[i] = (english.decode().strip(),danish.decode().strip())
    records = {}
    for row,doc in rows.items():
        anchors = [i for i in range(max(0,row-4),row+5) if i in excerpts and
                   ids[bisect_right(starts,i)-1]==doc and owner.search(excerpts[i][0])]
        if not anchors:
            continue
        anchor = min(anchors,key=lambda i:(abs(i-row),i))
        en,da = excerpts[row]
        require('except for commercial purposes' in en.lower(), 'notice changed')
        rec = records.setdefault(str(doc),dict(source_pair=docs['source_pairs'][doc],
            stored_tokens=sum(v['tokens'][doc] for v in docs['physical_by_document'].values()),imprints=[]))
        rec['imprints'].append(dict(row=row,notice=en,aligned_danish=da,danish_exception_matched=bool(restriction.search(da)),
                                    anchor_row=anchor,anchor_text=excerpts[anchor][0]))
    out = dict(release_sha256=sha(archive),initial_sha256=sha(initial),origins_sha256=sha(origins),
               candidates_sha256=sha(notices),documents=records)
    (HERE/'opus-eubookshop-additional-imprints.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2))
    bilingual = [v for v in records.values() if all(r['danish_exception_matched'] for r in v['imprints'])]
    print(len(records),sum(v['stored_tokens'] for v in records.values()),len(bilingual),sum(v['stored_tokens'] for v in bilingual))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
