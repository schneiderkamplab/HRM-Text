"""Pin corpus and release metadata for the corpus names in the Danish–English archive."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
from pathlib import Path
import sys

import orjson
import requests
import yaml

from build import DATA,HERE,load,require,sha


def main(tree_file):
    tree = load(tree_file)
    revision = tree['commit']
    require(tree['sha']==revision,'wrong registry tree')
    manifest = DATA/'opus_da_en_quality/source_shards/manifest.json'
    names = load(manifest)['source_rows']
    paths = {r['path']:r for r in tree['tree']}
    cache = Path('/var/tmp/dfm16-opus-registry-cache')
    cache.mkdir(exist_ok=True)
    def collect(name):
        prefix = 'corpus/'+name+'/'
        selected = {k:v['sha'] for k,v in paths.items() if k.startswith(prefix) and k.endswith('/info.yaml') and k.count('/')<=3}
        # A truncated recursive tree cannot prove completeness past its final entry.
        if tree['truncated'] and (not selected or prefix>=tree['tree'][-1]['path'][:len(prefix)]):
            api = 'https://api.github.com/repos/Helsinki-NLP/OPUS/contents/'+prefix
            response = requests.get(api,params={'ref':revision},timeout=30)
            if response.status_code!=404:
                response.raise_for_status()
                for r in response.json():
                    if r['type']=='file' and r['name']=='info.yaml':
                        selected[r['path']]=r['sha']
                    if r['type']=='dir' and r['name'].startswith('v'):
                        res=requests.get(r['url'],timeout=30)
                        res.raise_for_status()
                        for item in res.json():
                            if item['name']=='info.yaml':
                                selected[item['path']]=item['sha']
        evidence=[]
        for path,blob in sorted(selected.items()):
            url=f'https://raw.githubusercontent.com/Helsinki-NLP/OPUS/{revision}/{path}'
            dest=cache/blob
            if not dest.exists():
                res=requests.get(url,timeout=40)
                res.raise_for_status()
                dest.write_bytes(res.content)
            raw=dest.read_bytes()
            require(sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==blob,'registry blob mismatch')
            meta=yaml.safe_load(raw) or {}
            evidence.append(dict(path=path,blob=blob,sha256=sha256(raw).hexdigest(),url=url,
                                 license=meta.get('license'),copyright=meta.get('copyright'),
                                 license_url=meta.get('license_url'),source=meta.get('source')))
        return name,evidence
    with ThreadPoolExecutor(max_workers=4) as pool:
        result=dict(pool.map(collect,sorted(names)))
    out=dict(registry_revision=revision,source_manifest_sha256=sha(manifest),corpora=result)
    (HERE/'opus-registry-evidence.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2)+b'\n')
    print(len(result),sum(bool(v) for v in result.values()),sum(map(len,result.values())))


if __name__=='__main__':
    main(Path(sys.argv[1]))
