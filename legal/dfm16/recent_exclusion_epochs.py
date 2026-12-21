"""Measure reference counts and selected tokens for the verified WikiHop and FLAN findings."""
import numpy as np
import orjson

from build import BACK,HERE,load,require,sha
from flan_ni_epochs import exposure
from miromind_query_origins import read


def main():
    definitions = {}
    files = {}
    for name in ('wikihop-ni-validation-ranges','flan-empty-quality','flan-empty-generation'):
        path = name+'.json.gz'
        d = read(path)
        intervals = [(r['start'],r['end']) for r in d['ranges']] if 'ranges' in d else [(r['bounds'][0],r['bounds'][2]) for r in d['examples']]
        low,high = np.asarray(sorted(intervals),dtype=np.int64).T
        require(np.all(low<high) and np.all(high[:-1]<=low[1:]),'overlapping or empty example boundaries')
        definitions[name] = low,high
        files[path] = sha(HERE/path)
    out = dict(backing=load(HERE/'backing.json')['digest'],validated_sha256=sha(BACK/'validated.json'),
               findings=files,epochs=exposure(definitions))
    dst = HERE/'flan-wikihop-quality-epochs.json'
    dst.write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2|orjson.OPT_APPEND_NEWLINE))


if __name__=='__main__':
    main()
