"""Reconcile remaining explicit English exceptions and check adjacent ISBNs in both editions."""
from bisect import bisect_right
from collections import Counter
import gzip
import re
import sys
import zipfile
from pathlib import Path

import orjson

from build import HERE, load, require, sha


def isbns(text):
    found = []
    for m in re.finditer(r'\bISBN\s*[:：]?\s*((?:97[89][- ]?)?(?:\d[- ]?){9}[\dX])\b',text,re.I):
        code = re.sub(r'[- ]','',m[1]).upper()
        digits = [10 if c=='X' else int(c) for c in code]
        if len(code)==10 and sum(v*(10-i) for i,v in enumerate(digits))%11==0:
            found.append(code)
        if len(code)==13 and all(v<10 for v in digits) and sum(v*(1 if i%2==0 else 3) for i,v in enumerate(digits))%10==0:
            found.append(code)
    return found


def main(archive):
    origins = HERE/'opus-document-origins.json.gz'
    notices = HERE/'opus-eubookshop-notice-candidates.json.gz'
    reviewed = [HERE/'opus-eubookshop-commercial-exceptions.json', HERE/'opus-eubookshop-supplementary-notices.json']
    docs = orjson.loads(gzip.open(origins).read())['corpora']['EUbookshop']
    candidates = orjson.loads(gzip.open(notices).read())
    require(sha(archive)==docs['release_sha256']==candidates['release_sha256'] and
            candidates['document_sha256']==sha(origins),'release mismatch')
    known = set()
    for path in reviewed:
        records = load(path)
        require(not known.intersection(records['documents']) and records['release_sha256']==docs['release_sha256'],
                'review inputs differ')
        known.update(records['documents'])
    rows = {r['row']:k for k,hits in candidates['hits'].items() if k not in known for r in hits
            if r['lang']=='en' and 'except for commercial purposes' in r['text'].lower()}
    starts, ids = zip(*docs['release_row_runs'])
    wanted = {j for i,k in rows.items() for j in range(max(0,i-8),i+9) if ids[bisect_right(starts,j)-1]==int(k)}
    lines = {}
    with zipfile.ZipFile(archive) as z,z.open('EUbookshop.da-en.en') as en,z.open('EUbookshop.da-en.da') as da:
        for i,pair in enumerate(zip(en,da,strict=True)):
            if i in wanted:
                lines[i]=[s.decode().strip() for s in pair]
    records = {}
    for i,k in rows.items():
        anchors = []
        for j in range(max(0,i-8),i+9):
            if j not in lines or ids[bisect_right(starts,j)-1]!=int(k):
                continue
            for lang,s in zip(('en','da'),lines[j],strict=True):
                for code in isbns(s):
                    anchors.append(dict(row=j,lang=lang,isbn=code))
        r = records.setdefault(k,dict(source_pair=docs['source_pairs'][int(k)],
            tokens=sum(v['tokens'][int(k)] for v in docs['physical_by_document'].values()),notices=[]))
        r['notices'].append(dict(row=i,english=lines[i][0],danish=lines[i][1],nearby_isbns=anchors))
    dates = re.compile(r'EKSF[-–]E[ØF][A-ZÆØ]*[-–](?:Euratom|EAEF).{0,55}((?:19|20)\d\d)',re.I)
    verified = {}
    for k,v in records.items():
        matches = []
        for n in v['notices']:
            dated = dates.search(n['danish'])
            if dated and re.search(r'ikke til kommercielle (?:formål|formal)',n['danish'],re.I):
                matches.append(dict(row=n['row'],year=int(dated[1]),notice=n['english'],
                                    aligned_danish=n['danish'],danish_exception_matched=True))
        if matches:
            verified[k] = dict(source_pair=v['source_pair'],stored_tokens=v['tokens'],imprints=matches)
    counts = Counter()
    for r in records.values():
        langs = {a['lang'] for n in r['notices'] for a in n['nearby_isbns']}
        key = '+'.join(sorted(langs)) or 'none'
        counts[key,'pairs']+=1
        counts[key,'tokens']+=r['tokens']
    out = dict(release_sha256=docs['release_sha256'],inputs={p.name:sha(p) for p in (origins,notices,*reviewed)},
               documents=records)
    (HERE/'opus-eubookshop-remaining-exceptions.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2))
    checked = dict(release_sha256=docs['release_sha256'],documents=verified,
                   context_sha256=sha(HERE/'opus-eubookshop-remaining-exceptions.json'))
    (HERE/'opus-eubookshop-dated-danish-imprints.json').write_bytes(orjson.dumps(checked,option=orjson.OPT_INDENT_2))
    print(sorted(counts.items()),len(verified),sum(v['stored_tokens'] for v in verified.values()))


if __name__=='__main__':
    main(Path(sys.argv[1]))
