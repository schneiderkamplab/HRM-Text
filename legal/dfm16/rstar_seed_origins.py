"""Find complete coding-contest statements in rStar's recorded seed questions."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import sys

import ahocorasick
import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from miromind_query_origins import read
from ultradata_code_origins import original_questions


def main(root,orig):
    edition = HERE/'code-original-editions.json'
    groups = defaultdict(list)
    for f,m in enumerate(load(edition)):
        for i,q in enumerate(original_questions(orig,m)):
            if q and any(ch.isalnum() for ch in q):
                groups[q].append((f,i))
    ac = ahocorasick.Automaton()
    for q,g in groups.items():
        ac.add_word(q,(len(q),g))
    ac.make_automaton()
    parent = 'ultradata-rstar.json.gz'
    native = read(parent)
    weights = Counter()
    for s in native['shards']:
        for i,kind,questions,pairs in s['matches']:
            for split,platform,(f,j,uid) in questions:
                if split=='synthetic_sft':
                    weights[f,j] += 1
    matches = []
    covered = 0
    for f,m in enumerate(native['files']):
        if not m['path'].startswith('synthetic_sft/'):
            continue
        p = root/m['path']
        require(sha(p)==m['sha256'],'native source changed')
        for j,q in enumerate(pq.read_table(p,columns=['seed_question']).column(0).to_pylist()):
            if (f,j) in weights and q:
                hits = [[end+1-n,end+1,rows] for end,(n,rows) in ac.iter(q)]
                if hits:
                    matches.append([f,j,weights[f,j],hits])
                    covered += weights[f,j]
    dst = HERE/'rstar-seed-origins.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(editions_sha256=sha(edition),native_sha256=sha(HERE/parent),matches=matches,retained_witnesses=covered)))
    tmp.replace(dst)
    print(len(matches),covered)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
