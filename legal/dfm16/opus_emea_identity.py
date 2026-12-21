"""Test whether the aggregate Danish-English EMEA release matches numbered OPUS release 2716."""
from collections import Counter
from hashlib import md5, sha256
from pathlib import Path
import sys
import zipfile

import orjson
import requests

from build import HERE, load, require, sha


def read_pairs(path):
    with zipfile.ZipFile(path) as z:
        names = [next(n for n in z.namelist() if n.endswith('.'+k)) for k in ('da','en')]
        with z.open(names[0]) as da,z.open(names[1]) as en:
            for a,b in zip(da,en,strict=True):
                yield a.decode().strip(),b.decode().strip()


def main(aggregate,cache):
    source_file = HERE/'opus-elrc-emea-release.json'
    source = load(source_file)
    require(source['release_sha256']==sha(aggregate) and all(v['ordered_text_equal'] for v in source['streams'].values()),
            'unknown aggregate release')
    url = 'https://object.pouta.csc.fi/OPUS-ELRC-2716-EMEA/v1/moses/da-en.txt.zip'
    res = requests.get(url,timeout=60)
    res.raise_for_status()
    require(md5(res.content).hexdigest()==res.headers['ETag'].strip('"'),'numbered archive mismatch')
    cache.write_bytes(res.content)
    def digest(pair):
        return sha256(orjson.dumps(pair)).digest()
    counts = Counter(digest(pair) for pair in read_pairs(aggregate))
    other = Counter(digest(pair) for pair in read_pairs(cache))
    common = sum((counts & other).values())
    absence = []
    partial = []
    for i,pair in enumerate(read_pairs(aggregate)):
        key = digest(pair)
        if not other[key]:
            absence.append(i)
        elif other[key]<counts[key]:
            partial.append(i)
    with zipfile.ZipFile(cache) as z:
        notices = {name:z.read(name).decode() for name in ('README','LICENSE')}
    result = dict(aggregate_receipt_sha256=sha(source_file),numbered_archive_sha256=sha(cache),url=url,
                  aggregate_rows=sum(counts.values()),numbered_rows=sum(other.values()),common_with_multiplicity=common,
                  same_order=all(a==b for a,b in zip(read_pairs(aggregate),read_pairs(cache),strict=True)) if counts==other else False,
                  unmatched_aggregate_rows=absence,ambiguous_duplicate_rows=partial,notices=notices)
    (HERE/'opus-emea-numbered-release.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print({k:v for k,v in result.items() if isinstance(v,(int,bool))})


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
