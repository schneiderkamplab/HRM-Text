"""Measure frozen epoch selection of verified Newsroom and Gigaword examples."""
import gzip

import numpy as np
import orjson

from build import BACK, HERE, load, require, sha
from flan_ni_epochs import exposure


def main():
    definitions = {}
    files = {}
    for family, filename, field in (
        ('newsroom', 'flan-newsroom-explorer-matches.json.gz', 'matches'),
        ('gigaword', 'flan-gigaword-heldout.json.gz', 'rows'),
    ):
        path = HERE / filename
        files[filename] = sha(path)
        with gzip.open(path) as stream:
            rows = orjson.loads(stream.read())[field]
        intervals = sorted((row[2], row[3]) for row in rows)
        low, high = np.asarray(intervals, dtype=np.int64).T
        require(np.all(low < high) and np.all(high[:-1] <= low[1:]), 'invalid matched bounds')
        definitions[family] = low, high
    result = dict(backing=load(HERE/'backing.json')['digest'], validated_sha256=sha(BACK/'validated.json'),
                  findings=files, epochs=exposure(definitions))
    (HERE/'newsroom-gigaword-epochs.json').write_bytes(orjson.dumps(result, option=orjson.OPT_INDENT_2))


if __name__ == '__main__':
    main()
