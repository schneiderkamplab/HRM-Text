"""Cross-check matched source passages, questions, candidates and labels against SuperGLUE validation."""
from collections import defaultdict
import gzip
import json
from pathlib import Path
import sys
import zipfile

from build import HERE, load, require, sha, write_rows
from flan_multirc import normalize


def key(p,q,answer,label):
    return normalize(p),normalize(q),normalize(answer),bool(label)


def main(original,superglue):
    receipt=load(HERE/'multirc-dev-answers.json')
    matches=HERE/'multirc-dev-answers.jsonl.gz'
    require(sha(original)==receipt['source_archive_sha256'] and sha(matches)==receipt['records_sha256'],'source mismatch')
    with zipfile.ZipFile(original) as z:
        dev,=[p for p in z.namelist() if '/dev_' in p]
        source={}
        for r in json.loads(z.read(dev))['data']:
            p=r['paragraph']
            for q in p['questions']:
                for i,a in enumerate(q['answers']):
                    source[r['id'],q['idx'],i]=key(p['text'],q['question'],a['text'],a['isAnswer'])
    official=defaultdict(list)
    with zipfile.ZipFile(superglue) as z:
        for r in map(json.loads,z.read('MultiRC/val.jsonl').splitlines()):
            p=r['passage']
            for q in p['questions']:
                for a in q['answers']:
                    official[key(p['text'],q['question'],a['text'],a['label'])].append([r['idx'],q['idx'],a['idx']])
    rows=[]
    with gzip.open(matches) as stream:
        for row in map(json.loads,stream):
            values=official.get(source[row['passage'],row['question'],row['option']],[])
            if len(values)==1:
                rows.append(dict(**row,superglue_index=values[0]))
    out=HERE/'multirc-superglue.jsonl.gz'
    write_rows(out,rows)
    print(json.dumps(dict(archive_url='https://dl.fbaipublicfiles.com/glue/superglue/data/v2/MultiRC.zip',
                          archive_sha256=sha(superglue),records_sha256=sha(out),source_receipt_sha256=sha(matches),
                          backing=receipt['backing'],occurrences=len(rows),tokens=sum(r['end']-r['start'] for r in rows),
                          questions=len({tuple(r['superglue_index'][:2]) for r in rows}),
                          answer_options=len({tuple(r['superglue_index']) for r in rows})),indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
