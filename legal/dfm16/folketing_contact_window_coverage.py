"""Count every retained transformation of the original contact-bearing source windows."""
from collections import Counter, defaultdict
import gzip

import numpy as np
import orjson

from build import DATA, HERE, load, require, sha


def main():
    source_file = HERE/'folketing-contact-windows.json'
    source = load(source_file)
    native_file = HERE/'folketing-native-contact-candidates.json.gz'
    native = orjson.loads(gzip.open(native_file).read())
    flagged = {(r['locator'],r['row']) for r in native['ranges']}
    targets = {(r['doc'],r['chunk']) for r in source['windows']}
    docs = {d for d,j in targets}
    counts = defaultdict(Counter)
    examples = []
    directory = HERE/'folketing-document-origins'
    joins = {}
    files = sorted(directory.glob('*.json'))
    require(len(files)==16,'incomplete acquisition join')
    for f in files:
        r = load(f)
        joins[r['locator']] = sha(f)
        loc = r['locator']
        path = f.with_suffix('.npz')
        require(sha(path)==r['index_sha256'] and r['matched']==r['native'],'incomplete physical join')
        with np.load(path) as a:
            pairs = a['document_chunk']
        candidates = set(np.flatnonzero(np.isin(pairs[:,0],list(docs))).tolist())
        candidates.update(int(i) for i in r['additional_candidates'])
        for i in sorted(candidates):
            all_pairs = {tuple(pairs[i].tolist()),*(tuple(p) for p in r['additional_candidates'].get(str(i),[]))}
            hits = sorted(all_pairs & targets)
            if hits:
                present = (loc,i) in flagged
                for d,j in hits:
                    counts[d,j]['native']+=1
                    counts[d,j]['retains_pattern']+=int(present)
                examples.append([loc,i,present,hits])
    require(sum(v[2] for v in examples)==len(flagged),'missing flagged target')
    windows = [[d,j,counts[d,j]['native'],counts[d,j]['retains_pattern']] for d,j in sorted(targets)]
    out = dict(source_sha256=sha(source_file),native_sha256=sha(native_file),joins=joins,windows=windows,examples=examples)
    (HERE/'folketing-contact-window-coverage.json').write_bytes(orjson.dumps(out)+b'\n')
    print(len(examples),len(flagged),Counter('no_retained_example' if not n else 'pattern_absent' if not f else 'pattern_present' for d,j,n,f in windows))


if __name__ == '__main__':
    main()
