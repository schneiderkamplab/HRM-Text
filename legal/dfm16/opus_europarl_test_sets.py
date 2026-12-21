"""Find bilingual common-test matches across the entire verified OPUS Europarl release."""
from collections import defaultdict
import gzip
from pathlib import Path
import argparse
import re
import tarfile
import zipfile

import numpy as np
import orjson

from build import HERE, load, require, sha
from opus_europarl_test_quarter import physical_ranges


def lexical(text):
    return ' '.join(re.findall(r'\w+|[^\w\s]',text.lower()))


def main(archive, cache, normalized=False):
    src=load(HERE/'opus-source-summary.json')['sources']['Europarl']
    require(sha(archive)==src['archive_sha256'],'release mismatch')
    indices=defaultdict(list)
    sources={}
    exact_file=HERE/'opus-europarl-common-test-overlap.json.gz'
    previous=orjson.loads(gzip.open(exact_file).read()) if normalized else {}
    excluded={r[0] for r in previous.get('matches',[])}
    for name in ('common-test','common-test2'):
        path=cache/('dfm16-europarl-'+name+'.tgz')
        sources[name]=dict(url='https://www.statmt.org/europarl/v1/'+name+'.tgz',sha256=sha(path),members={})
        with tarfile.open(path) as t:
            for da,en in [('ep-test.da','ep-test.en'),('ep-test-5-15.f.da','ep-test-5-15.e')]:
                with t.extractfile(name+'/'+da) as d,t.extractfile(name+'/'+en) as e:
                    for i,(a,b) in enumerate(zip(d.read().splitlines(),e.read().splitlines(),strict=True)):
                        pair=(a.strip(),b.strip())
                        if normalized:
                            pair=tuple(lexical(s.decode('latin-1')) for s in pair)
                        if all(pair):
                            indices[pair].append((name,da,i))
                sources[name]['members'][da]=dict(english=en,rows=i+1)
    selected=np.zeros(src['acquired_pairs'],dtype=bool)
    matches=[]
    danish_keys={pair[0] for pair in indices} if normalized else set()
    if normalized:
        require(sources==previous['sources'] and src['archive_sha256']==previous['archive_sha256'],'exact inputs differ')
    with zipfile.ZipFile(archive) as z,z.open('Europarl.da-en.da') as d,z.open('Europarl.da-en.en') as e:
        for i,(a,b) in enumerate(zip(d,e,strict=True)):
            if i in excluded:
                continue
            if normalized:
                da=lexical(a.decode('utf-8'))
                # Avoid English tokenization for the majority of rows with no Danish hit.
                if da not in danish_keys:
                    continue
                pair=(da,lexical(b.decode('utf-8')))
            else:
                pair=(a.strip(),b.strip())
            hits=indices.get(pair)
            if hits:
                selected[i]=True
                matches.append((i,hits))
    require(i+1==len(selected),'release count differs')
    ranges=physical_ranges(selected,src,HERE/'opus-physical-sources.json',HERE/'opus-acquisition-check.json')
    out=dict(archive_sha256=src['archive_sha256'],sources=sources,comparison='exact bilingual bytes after stripping outer whitespace',
             matches=matches,ranges=ranges,examples=sum(r[2]-r[1] for r in ranges),tokens=sum(r[4]-r[3] for r in ranges))
    output=exact_file
    if normalized:
        output=HERE/'opus-europarl-common-test-lexical.json.gz'
        out.update(comparison='Latin-1 benchmark and UTF-8 release, lowercase Unicode word and punctuation tokens in order in both languages',
                   excluded_exact_sha256=sha(exact_file))
    with output.open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(out))
    print(len(matches),len(ranges),out['examples'],out['tokens'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('cache',type=Path)
    parser.add_argument('--normalized',action='store_true')
    args=parser.parse_args()
    main(args.archive,args.cache,args.normalized)
