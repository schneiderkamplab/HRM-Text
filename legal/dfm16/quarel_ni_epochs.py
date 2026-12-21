"""Measure frozen-epoch exposure to verified QuaRel NI held-out examples."""
import gzip

import numpy as np
import orjson

from build import BACK, HERE, load, require, sha
from flan_ni_epochs import exposure


def main():
    source = HERE/'quarel-ni-heldout-inputs.json.gz'
    checked = load(HERE/'quarel-ni-independent-check.json')
    require(checked['physical_sha256']==sha(source),'verification changed')
    ranges = orjson.loads(gzip.open(source).read())['ranges']
    low,high = np.asarray(sorted((r['start'],r['end']) for r in ranges),dtype=np.int64).T
    require(np.all(low<high) and np.all(high[:-1]<=low[1:]),'overlap')
    result = dict(validated_sha256=sha(BACK/'validated.json'),ranges_sha256=sha(source),
                  backing=load(HERE/'backing.json')['digest'],epochs=exposure({'quarel-ni-heldout':(low,high)}))
    (HERE/'quarel-ni-heldout-epochs.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(result['epochs'])


if __name__ == '__main__':
    main()
