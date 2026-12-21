"""Compare complete ordered NTEU language streams in the acquisition with the OPUS v1 release."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import zipfile

import orjson

from build import DATA, HERE, load, require, sha


def update(digest,text):
    encoded = text.strip().encode('utf-8')
    digest.update(len(encoded).to_bytes(4,'big'))
    digest.update(encoded)


def main(archive,corpus='ELRC-4248-NTEU_TierA',version='v1'):
    outputs = {'ELRC-4248-NTEU_TierA':'opus-nteu-release.json','ELRC-EMEA':'opus-elrc-emea-release.json','DGT':'opus-dgt-release.json'}
    publisher = load(HERE/'opus-publisher-source.json')
    raw = DATA/'downloads/datasets/opus/opus_da_en.jsonl.gz'
    require(sha(raw)==publisher['sha256'],'acquisition mismatch')
    acquired = {lang:sha256() for lang in ('da','en')}
    count = 0
    with gzip.open(raw) as stream:
        for line in stream:
            if corpus.encode() not in line:
                continue
            try:
                row=orjson.loads(line)
            except orjson.JSONDecodeError:
                row=json.loads(line,strict=False)
            if row['source']==corpus:
                for lang,h in acquired.items():
                    update(h,row[lang])
                count+=1
    streams = {}
    with zipfile.ZipFile(archive) as z:
        for lang,digest in acquired.items():
            name, = [name for name in z.namelist() if name.endswith('.'+lang)]
            h = sha256()
            with z.open(name) as f:
                n=0
                for n,line in enumerate(f,1):
                    update(h,line.decode('utf-8'))
            streams[lang]=dict(member=name,release_rows=n,release_sha256=h.hexdigest(),acquired_sha256=digest.hexdigest(),
                               ordered_text_equal=n==count and h.digest()==digest.digest())
        notices = {name:z.read(name).decode() for name in z.namelist() if Path(name).name.upper().startswith(('README','LICENSE'))}
    registry = load(HERE/'opus-registry-evidence.json')
    refs = registry['corpora'][corpus]
    result = dict(corpus=corpus,acquisition_sha256=publisher['sha256'],acquired_pairs=count,release=version,release_sha256=sha(archive),
                  url=f'https://object.pouta.csc.fi/OPUS-{corpus}/{version}/moses/da-en.txt.zip',streams=streams,
                  registry=refs,release_notices=notices)
    (HERE/outputs[corpus]).write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(count,streams)


if __name__=='__main__':
    main(Path(sys.argv[1]),*sys.argv[2:])
