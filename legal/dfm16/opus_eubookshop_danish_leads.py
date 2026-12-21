"""Read the aligned English text for every Danish commercial-exception scan lead."""
import gzip
import re
import sys
import zipfile
from pathlib import Path

import orjson

from build import HERE, require, sha


def main(archive):
    coverage = HERE/'opus-eubookshop-review-coverage.json.gz'
    notices = HERE/'opus-eubookshop-notice-candidates.json.gz'
    audit = orjson.loads(gzip.open(coverage).read())
    scan = orjson.loads(gzip.open(notices).read())
    require(audit['inputs'][notices.name]==sha(notices) and sha(archive)==scan['release_sha256'],'unaligned inputs')
    danish=re.compile(audit['patterns']['da'],re.I)
    english=re.compile(r'ex(?:c)?ept\s*(?:for|tor|lor)\s*commer(?:cial|ical)\s*purposes?\b',re.I)
    rows={r['row']:(d,r) for d in audit['documents'] if d['status']=='commercial_exception_candidate_da'
          for r in scan['hits'][str(d['document'])] if r['lang']=='da' and danish.search(r['text'])}
    records={}
    with zipfile.ZipFile(archive) as z,z.open('EUbookshop.da-en.en') as en,z.open('EUbookshop.da-en.da') as da:
        for i,(e,s) in enumerate(zip(en,da,strict=True)):
            if i not in rows:
                continue
            doc,hit=rows[i]
            text=e.decode().strip()
            require(s.decode().strip().startswith(hit['text']),'Danish alignment differs')
            entry=records.setdefault(str(doc['document']),dict(source_pair=doc['source_pair'],tokens=doc['tokens'],notices=[]))
            entry['notices'].append(dict(row=i,danish=s.decode().strip(),english=text,
                                         english_exception_matched=bool(english.search(text))))
    positives=[r for r in records.values() if any(h['english_exception_matched'] for h in r['notices'])]
    output=dict(coverage_sha256=sha(coverage),archive_sha256=scan['release_sha256'],english_pattern=english.pattern,
                documents=records)
    (HERE/'opus-eubookshop-danish-leads.json').write_bytes(orjson.dumps(output,option=orjson.OPT_INDENT_2))
    print(len(records),len(positives),sum(r['tokens'] for r in positives))


if __name__=='__main__':
    main(Path(sys.argv[1]))
