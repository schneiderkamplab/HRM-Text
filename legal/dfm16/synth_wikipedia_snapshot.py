"""Index source-page revisions from the pinned English Wikimedia snapshot for SYNTH."""
import gzip
from pathlib import Path
import re
import sys
import zipfile

import orjson

from build import HERE, load, require, sha


def main(archive, cache):
    expected=load(HERE/'synth-structured-wikipedia-candidate.json')['files'][0]
    require(archive.stat().st_size==expected['size'] and sha(archive)==expected['lfs']['oid'],'snapshot ZIP mismatch')
    credits=HERE/'synth-full-block-credits.jsonl.gz'
    with gzip.open(credits) as stream:
        wanted={row['url'] for row in map(orjson.loads,stream)}
    with gzip.open(HERE/'synth-unassigned-candidates-500.jsonl.gz') as stream:
        for row in map(orjson.loads,stream):
            wanted.update(c['url'] for c in row['candidates'])
    rows=[]
    cache.mkdir(exist_ok=True,parents=True)
    with zipfile.ZipFile(archive) as z:
        for name in sorted(z.namelist()):
            if not re.fullmatch(r'enwiki_namespace_0_\d+\.jsonl',name):
                continue
            dst=cache/(Path(name).name+'.gz')
            with z.open(name) as stream,gzip.open(dst.with_suffix('.partial'),'wb',compresslevel=1) as selected:
                for i,line in enumerate(stream):
                    page=orjson.loads(line)
                    if page.get('url') not in wanted:
                        continue
                    rows.append(dict(url=page['url'],page_id=page['identifier'],revision=page['version']['identifier'],
                                     modified=page.get('date_modified'),license=page.get('license'),member=name,row=i))
                    selected.write(line)
            dst.with_suffix('.partial').replace(dst)
            print(name,len(rows),flush=True)
    out=dict(archive_sha256=expected['lfs']['oid'],credits_sha256=sha(credits),requested=len(wanted),
             matched_urls=len({r['url'] for r in rows}),pages=rows)
    with gzip.open(HERE/'synth-wikipedia-historical-revisions.json.gz','wb') as stream:
        stream.write(orjson.dumps(out))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
