"""Bind NI AdversarialQA paragraphs to raw publisher hashes and the existing contributor notices."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import gzip
import sys
import zipfile

import orjson

from build import HERE, load, require, sha


def main(archive):
    source = load(HERE/'adversarial-qa-source.json')
    require(sha(archive)==source['sha256'],'archive changed')
    notes_file = HERE/'adversarial-qa-attribution.json'
    notes = load(notes_file)
    indexed = defaultdict(list)
    for n,r in enumerate(notes['passages']):
        indexed[r['split'],r['credited_title'],r['passage_sha256']].append(n)
    keys = defaultdict(set)
    with zipfile.ZipFile(archive) as z:
        for split in ('train','dev','test'):
            for art in orjson.loads(z.read('combined/'+split+'.json'))['data']:
                for p in art['paragraphs']:
                    txt = p['context']
                    raw = sha256(txt.encode()).hexdigest()
                    norm = sha256(' '.join(txt.split()).encode()).hexdigest()
                    candidates = indexed.get((split,art['title'],raw),[])
                    require(candidates,'missing raw passage credit')
                    keys[norm].update(candidates)
    physical_file = HERE/'adversarial-ni-physical-contexts.json.gz'
    native = orjson.loads(gzip.open(physical_file).read())
    require(native['archive_sha256']==source['sha256'],'native scope differs')
    used = set()
    pages = set()
    kinds = Counter()
    summary = Counter()
    for r in native['ranges']:
        require(r['hits'],'native prompt has no verified paragraph')
        connected = set()
        for a,b,h in r['hits']:
            candidates = keys[h]
            require(candidates,'uncredited match')
            used.add(h)
            for i in candidates:
                note = notes['passages'][i]
                pages.add(note['contributors_url'])
                connected.add(note['basis'])
            require(len({notes['passages'][i]['contributors_url'] for i in candidates})==1,'competing article identities')
        kinds['+'.join(sorted(connected))]+=1
        summary.update(rows=1,tokens=r['end']-r['start'],paragraph_occurrences=len(r['hits']))
    result = dict(physical_sha256=sha(physical_file),notices_sha256=sha(notes_file),archive_sha256=sha(archive),
                  summary=summary,article_histories=len(pages),distinct_paragraphs=len(used),examples_by_credit_basis=kinds,
                  note_indices={h:sorted(keys[h]) for h in sorted(used)})
    with (HERE/'adversarial-ni-article-credits.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(result))
    print(summary,len(pages),len(used),kinds)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
