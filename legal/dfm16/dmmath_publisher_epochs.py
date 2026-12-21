"""Measure frozen-epoch exposure to verified DeepMind Mathematics held-out examples."""

import numpy as np
import orjson

from build import BACK, HERE, load, require, sha
from flan_ni_epochs import exposure


def main():
    source = HERE/'dmmath-publisher-verified.json'
    checked = load(source)
    require(checked['scan_sha256']==sha(HERE/'dmmath-publisher-overlap.json'),'verification changed')
    ranges = checked['ranges']
    low,high = np.asarray(sorted((r['start'],r['end']) for r in ranges),dtype=np.int64).T
    require(np.all(low<high) and np.all(high[:-1]<=low[1:]),'overlap')
    result = dict(validated_sha256=sha(BACK/'validated.json'),ranges_sha256=sha(source),
                  backing=load(HERE/'backing.json')['digest'],epochs=exposure({'dmmath-publisher-overlap':(low,high)}))
    (HERE/'dmmath-publisher-overlap-epochs.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(result['epochs'])


if __name__ == '__main__':
    main()
