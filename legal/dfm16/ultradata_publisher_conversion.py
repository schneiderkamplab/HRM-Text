"""Replay the acquisition converter for retained messages differing from the publisher JSON."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip

import orjson

from build import HERE, require, sha
from miromind_query_origins import read
from ultradata_publisher_messages import fingerprint
from ultradata_query_sources import SNAPSHOT, REPO
from scripts.prepare_dfm16_expansion import convert_row


def main():
    source = 'ultradata-query-sources.json.gz'
    retained = read(source)
    raw = 'ultradata-publisher-messages.json.gz'
    exact = read(raw)
    require(exact['source_sha256']==sha(HERE/source),'retained sources changed')
    wanted = defaultdict(lambda:defaultdict(list))
    for src,result in zip(retained['shards'],exact['shards'],strict=True):
        require(src['directory']==result['directory'],'shard order mismatch')
        indices = set(result['mismatches'])
        if not indices:
            continue
        path = Path(src['source'])
        require(sha(path)==src['sha256'],'retained source changed')
        with path.open('rb') as stream:
            for i,line in enumerate(stream):
                if i in indices:
                    r = orjson.loads(line)
                    ref = r['provenance']
                    wanted[ref['file']][ref['row']].append((src['directory'],i,fingerprint(r['messages'])))
    counts = Counter()
    unresolved = []
    for name,rows in wanted.items():
        path = SNAPSHOT/name
        require(sha(path)==retained['publisher_files'][name]['sha256'],'publisher file changed')
        with path.open('rb') as stream:
            for i,line in enumerate(stream):
                if i in rows:
                    converted = convert_row(REPO,orjson.loads(line))
                    key = fingerprint(converted['messages'])
                    for loc,pos,expected in rows[i]:
                        if key==expected:
                            counts['exact_after_conversion'] += 1
                        else:
                            counts['unresolved'] += 1
                            unresolved.append([loc,pos,name,i])
    require(sum(counts.values())==exact['counts'].get('different_messages',0),'incomplete conversion coverage')
    dst = HERE/'ultradata-publisher-conversion.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(raw_sha256=sha(HERE/raw),counts=counts,unresolved=unresolved,
            converter_sha256=sha(Path('scripts/prepare_dfm16_expansion.py')),native_sha256=sha(Path('dfm14/native_instructions.py')))))
    tmp.replace(dst)
    print(counts)


if __name__=='__main__':
    main()
