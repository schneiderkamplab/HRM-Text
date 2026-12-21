"""Locate candidate publication-specific notices in both verified EUbookshop language streams."""
from collections import Counter, defaultdict
import gzip
from pathlib import Path
import re
import sys
import zipfile

import orjson

from build import HERE, load, require, sha


PATTERNS = {
    'source_acknowledgement': r'(?:reproduction|re-use|reuse|reproduction of .{1,40}) (?:is )?(?:authori[sz]ed|permitted).{0,95}(?:source|acknowledg)|(?:gengivelse|eftertryk) (?:er )?tilladt.{0,80}(?:kildeangivelse|kilden)',
    'reserved_rights': r'all rights reserved|alle rettigheder forbeholdes',
    'permission_required': r'(?:may not|must not|må ikke).{0,70}(?:reproduc|gengiv|kopier).{0,100}(?:permission|consent|tilladelse|samtykke)',
    'creative_commons': r'creativecommons\.org/licenses/[a-z\-/0-9.]+|creative commons attribution',
}
RULES = {k:re.compile(v,re.I) for k,v in PATTERNS.items()}


def main(archive):
    document_file=HERE/'opus-document-origins.json.gz'
    docs=orjson.loads(gzip.open(document_file).read())['corpora']['EUbookshop']
    require(sha(archive)==docs['release_sha256'],'EUbookshop release differs')
    results=defaultdict(list)
    with zipfile.ZipFile(archive) as z:
        with z.open('EUbookshop.da-en.da') as da,z.open('EUbookshop.da-en.en') as en:
            pairs=iter(zip(da,en,strict=True))
            runs=docs['release_row_runs']
            span=load(HERE/'opus-source-summary.json')['sources']['EUbookshop']
            for (lo,doc),nxt in zip(runs,[*runs[1:],[span['acquired_pairs'],None]],strict=True):
                for i in range(lo,nxt[0]):
                    texts=[line.decode().strip() for line in next(pairs)]
                    for lang,text in zip(('da','en'),texts,strict=True):
                        for kind,rule in RULES.items():
                            match=rule.search(text)
                            if match:
                                results[str(doc)].append(dict(row=i,lang=lang,kind=kind,text=text[:1400],position=match.start()))
            require(next(pairs,None) is None,'unmapped release pairs')
    by_kind=Counter()
    for doc,hits in results.items():
        by_kind.update(set(r['kind'] for r in hits))
    tokens=sum(sum(v['tokens'][int(doc)] for v in docs['physical_by_document'].values()) for doc in results)
    out=dict(document_sha256=sha(document_file),release_sha256=sha(archive),patterns=PATTERNS,documents=len(results),
             candidate_document_tokens=tokens,documents_by_kind=by_kind,hits=results)
    with (HERE/'opus-eubookshop-notice-candidates.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(out))
    print(len(results),tokens,by_kind)


if __name__=='__main__':
    main(Path(sys.argv[1]))
