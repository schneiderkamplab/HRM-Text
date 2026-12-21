"""Check historical release candidates against independently hashed acquired language streams."""
from hashlib import md5,sha256
from pathlib import Path
import sys
import zipfile

import orjson
import requests

from build import HERE, load, require, sha
from opus_nteu_release import update


def main(cache):
    results={}
    for corpus,version in [('Tatoeba','v2023-04-12'),('tldr-pages','v2023-08-29'),('wikimedia','v20230407')]:
        reference=load(cache/(corpus+'.json'))
        url=f'https://object.pouta.csc.fi/OPUS-{corpus}/{version}/moses/da-en.txt.zip'
        response=requests.get(url,timeout=60)
        response.raise_for_status()
        require(md5(response.content).hexdigest()==response.headers['ETag'].strip('"'),'wrong archive checksum')
        path=cache/(corpus+'-'+version+'.zip')
        path.write_bytes(response.content)
        streams={}
        with zipfile.ZipFile(path) as z:
            for lang in ('da','en'):
                member,=[n for n in z.namelist() if n.endswith('.'+lang)]
                digest=sha256()
                n=0
                with z.open(member) as f:
                    for n,line in enumerate(f,1):
                        update(digest,line.decode('utf-8'))
                expected=reference['streams'][lang]['acquired_sha256']
                streams[lang]=dict(member=member,rows=n,release_sha256=digest.hexdigest(),acquired_sha256=expected,
                                   matches=n==reference['acquired_rows'] and digest.hexdigest()==expected)
            notices={n:z.read(n).decode('utf-8',errors='replace') for n in z.namelist() if Path(n).name in ('LICENSE','README')}
        results[corpus]=dict(version=version,corpus=corpus,url=url,streams=streams,acquired_rows=reference['acquired_rows'],
                             archive_sha256=sha(path),notices=notices)
    (HERE/'opus-earlier-releases.json').write_bytes(orjson.dumps(results,option=orjson.OPT_INDENT_2)+b'\n')
    print({k:all(s['matches'] for s in v['streams'].values()) for k,v in results.items()})


if __name__=='__main__':
    main(Path(sys.argv[1]))
