"""Build the DBpedia NI attribution notice and bind it to complete physical input evidence."""
from hashlib import sha1, sha256
from pathlib import Path
import gzip
import sys
import tarfile

import orjson

from build import HERE, load, require, sha


def main(archive,tasks):
    archive_info = load(HERE/'dbpedia14-archive-comparison.json')
    require(sha(archive)==archive_info['archive_sha256'],'classification archive mismatch')
    with tarfile.open(archive) as tf:
        readme = tf.extractfile('dbpedia_csv/readme.txt').read()
    require(sha256(readme).hexdigest()==archive_info['readme_sha256'],'README mismatch')
    source = load(HERE/'dbpedia14-source.json')
    pins = load(HERE/'flan-ni-tasks.json')
    evidence = {name:sha(HERE/name) for name in (
        'dbpedia-ni-sources.json.gz','dbpedia-ni-titles.json','dbpedia-ni-input-origins.json.gz',
        'dbpedia-ni-physical-inputs.json','dbpedia-ni-response-check.json','dbpedia14-source.json',
        'dbpedia14-archive-comparison.json','flan-ni-tasks.json')}
    coverage = load(HERE/'dbpedia-ni-physical-inputs.json')
    require(coverage['hits_sha256']==evidence['dbpedia-ni-input-origins.json.gz'] and
            coverage['origins_sha256']==evidence['dbpedia-ni-sources.json.gz'],'physical evidence mismatch')
    require(not load(HERE/'dbpedia-ni-response-check.json')['residual'],'unverified outputs')
    origins = orjson.loads(gzip.open(HERE/'dbpedia-ni-sources.json.gz').read())
    wrappers = {}
    for name,info in origins['tasks'].items():
        raw = (tasks/(name+'.json')).read_bytes()
        require(sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==info['blob'],'NI source mismatch')
        wrappers[name] = dict(contributors=orjson.loads(raw)['Contributors'],blob=info['blob'],
                              url=f"https://github.com/allenai/natural-instructions/blob/{pins['revision']}/tasks/{name}.json")
    result = dict(backing=coverage['backing'], evidence=evidence,classification_dataset=archive_info['credited_creator'],
                  classification_version=archive_info['version'],source_dataset=archive_info['source'],
                  archive_url=archive_info['archive_url'],archive_sha256=archive_info['archive_sha256'],
                  original_notice=readme.decode().split('LICENSE',1)[1].split('DESCRIPTION',1)[0].strip(),
                  repository_license_metadata=source['declared_license'],publisher_revision=source['revision'],
                  repository='https://huggingface.co/datasets/'+source['repository'],natural_instructions=wrappers,
                  locators=sorted(coverage['locators']))
    (HERE/'dbpedia-ni-attribution.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
