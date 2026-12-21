"""Measure frozen-epoch exposure to verified DuoRC NI held-out examples."""

import numpy as np
import orjson

from build import BACK, HERE, load, require, sha
from flan_ni_epochs import exposure


def main():
    source = HERE/'duorc-ni-heldout-inputs.json.gz'
    checked = load(HERE/'duorc-ni-independent-check.json')
    require(checked['physical_sha256']==sha(source),'verification changed')
    ranges = checked['ranges']
    low,high = np.asarray(sorted((r['start'],r['end']) for r in ranges),dtype=np.int64).T
    require(np.all(low<high) and np.all(high[:-1]<=low[1:]),'overlap')
    result = dict(validated_sha256=sha(BACK/'validated.json'),ranges_sha256=sha(HERE/'duorc-ni-independent-check.json'),
                  backing=load(HERE/'backing.json')['digest'],epochs=exposure({'duorc-ni-heldout':(low,high)}))
    (HERE/'duorc-ni-heldout-epochs.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(result['epochs'])


if __name__ == '__main__':
    main()
