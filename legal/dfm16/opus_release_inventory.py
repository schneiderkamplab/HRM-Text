"""Compare complete acquired language streams to versioned official Moses releases for every OPUS source."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys
import zipfile

import orjson
import requests

from build import DATA, HERE, load, require, sha
from opus_nteu_release import update


def main(api,cache):
    cache.mkdir(exist_ok=True,parents=True)
    raw = DATA/'downloads/datasets/opus/opus_da_en.jsonl.gz'
    publisher = load(HERE/'opus-publisher-source.json')
    require(sha(raw)==publisher['sha256'],'publisher acquisition changed')
    counts = load(DATA/'opus_da_en_quality/source_shards/manifest.json')['source_rows']
    digests = {name:(sha256(),sha256()) for name in counts}
    seen = Counter()
    with gzip.open(raw) as stream:
        for line in stream:
            try:
                row=orjson.loads(line)
            except orjson.JSONDecodeError:
                row=json.loads(line,strict=False)
            corpus=row['source']
            for digest,lang in zip(digests[corpus],('da','en'),strict=True):
                update(digest,row[lang])
            seen[corpus]+=1
    require(seen==counts,'incomplete acquisition pass')
    entries = [v for v in load(api)['corpora'] if v['corpus'] in counts]
    require(len(entries)==len(counts)==len({v['corpus'] for v in entries}),'ambiguous release candidates')
    def compare(item):
        name,version,url = item['corpus'],item['version'],item['url']
        require(url==f'https://object.pouta.csc.fi/OPUS-{name}/{version}/moses/da-en.txt.zip','unexpected release URL')
        target=cache/(name+'-'+version+'.zip')
        if not target.exists():
            temporary=target.with_suffix('.part')
            with requests.get(url,stream=True,timeout=(20,90)) as response:
                response.raise_for_status()
                with temporary.open('wb') as f:
                    for data in response.iter_content(2<<20):
                        f.write(data)
                require(temporary.stat().st_size==int(response.headers['Content-Length']),'partial archive')
                with temporary.open('rb') as f:
                    require(file_digest(f,'md5').hexdigest()==response.headers['ETag'].strip('"'),'archive checksum differs')
            temporary.replace(target)
        results = {}
        with zipfile.ZipFile(target) as z:
            for index,lang in enumerate(('da','en')):
                member,=[n for n in z.namelist() if n.endswith('.'+lang)]
                digest=sha256()
                n=0
                with z.open(member) as f:
                    for n,line in enumerate(f,1):
                        update(digest,line.decode('utf-8'))
                results[lang]=dict(rows=n,member=member,acquired_sha256=digests[name][index].hexdigest(),
                                   release_sha256=digest.hexdigest(),matches=n==counts[name] and digest.digest()==digests[name][index].digest())
            notices={n:z.read(n).decode('utf-8',errors='replace') for n in z.namelist() if Path(n).name in ('LICENSE','README')}
        out=dict(corpus=name,version=version,url=url,archive_sha256=sha(target),acquired_rows=counts[name],streams=results,notices=notices)
        (cache/(name+'.json')).write_bytes(orjson.dumps(out))
        return name,out
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=dict(pool.map(compare,entries))
    out=dict(acquisition_sha256=publisher['sha256'],api_response_sha256=sha(api),corpora=results)
    (HERE/'opus-release-inventory.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2)+b'\n')
    print(Counter(all(s['matches'] for s in r['streams'].values()) for r in results.values()))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
