"""Enumerate thin-archive candidates consistent with displayed rounded explorer metrics."""
import gzip
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
import re
import sys
import tarfile
from urllib.parse import urlsplit

import orjson

from build import HERE, load, require, sha


def main(page, archive):
    manifest = load(HERE/'newsroom-thin-manifest.json')
    matches = orjson.loads(gzip.open(HERE/'flan-newsroom-explorer-matches.json.gz').read())
    require(sha(page)==matches['page_sha256'] and sha(archive)==manifest['sha256'],'source revision changed')
    blocks = page.read_text().split('class="ui piled segments example"')[1:]
    require(len(blocks)==matches['explorer_pairs'],'explorer order mismatch')
    index = defaultdict(list)
    for i,block in enumerate(blocks):
        pub = re.search(r'data-pub="([^"]+)"',block)[1]
        vals = [re.search(label+r': ([\d.]+)',block)[1] for label in ('Coverage','Density','Compression')]
        index[pub,*(int(Decimal(v)*scale) for v,scale in zip(vals,(100,100,1)))].append(i)
    candidates=defaultdict(list)
    publishers={k[0] for k in index}
    with tarfile.open(archive,'r|bz2') as package:
        for member in package:
            if not member.name.endswith('.jsonl.gz'):
                continue
            split=Path(member.name).name.split('.')[0]
            for j,line in enumerate(gzip.GzipFile(fileobj=package.extractfile(member))):
                row=orjson.loads(line)
                original=re.search(r'/web/\d+[^/]*/(https?://.*)',row['archive'])
                if original is None:
                    continue
                domain=urlsplit(original[1]).hostname or ''
                while domain not in publishers and '.' in domain:
                    domain=domain.split('.',1)[1]
                nums=tuple(round(row[k]*scale) for k,scale in zip(('coverage','density','compression'),(100,100,1)))
                for i in index.get((domain,*nums),()):
                    candidates[i].append([split,j,row['archive']])
    out=dict(page_sha256=sha(page),thin_sha256=sha(archive),method='Publisher domain and rounded coverage, density and compression; candidate retrieval only.',candidates={str(k):v for k,v in sorted(candidates.items())})
    with gzip.open(HERE/'newsroom-explorer-archive-candidates.json.gz','wb') as f:
        f.write(orjson.dumps(out))
    used={r[-1] for r in matches['matches']}
    print(len(used),sum(bool(candidates[i]) for i in used),sum(len(candidates[i])==1 for i in used))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
