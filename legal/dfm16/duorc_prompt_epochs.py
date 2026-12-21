"""Count frozen epoch instruction fields containing each complete verified DuoRC prompt."""
from pathlib import Path
import json

import numpy as np

from build import BACK, HERE, load, require, sha


def main():
    source = HERE/'duorc-heldout-qa.json'
    matches = sorted(load(source)['matches'])
    starts = np.asarray([r[0] for r in matches],dtype=np.int64)
    ends = np.asarray([r[1] for r in matches],dtype=np.int64)
    require(np.all(ends>starts) and np.all(starts[1:]>=ends[:-1]),'invalid prompt intervals')
    splits = {split:np.asarray([any(f.endswith('_'+split) for f,_ in r[4]) for r in matches])
              for split in ('dev','test')}
    results = []
    for epoch in load(BACK/'validated.json')['epochs']:
        folder = BACK/f"epoch_{epoch['epoch']}"
        a,b = [np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len')]
        require(len(a)==len(b)==epoch['rows'],'epoch length mismatch')
        counts = np.zeros(len(matches),dtype=np.int64)
        for offset in range(0,len(a),1000000):
            x = a[offset:offset+1000000]
            y = x+b[offset:offset+1000000]
            candidates = (x>=starts[0]) & (x<=starts[-1])
            x,y = x[candidates],y[candidates]
            j = starts.searchsorted(x)
            full = (starts[j]==x) & (ends[j]==y)
            np.add.at(counts,j[full],1)
        for split,mask in splits.items():
            results.append(dict(epoch=epoch['epoch'],split=split,complete_prompts=int(counts[mask].sum()),
                                distinct_prompts=int(np.count_nonzero(counts[mask])),
                                prompt_tokens=int(np.dot((ends-starts)[mask],counts[mask]))))
    print(json.dumps(dict(source_sha256=sha(source),validated_sha256=sha(BACK/'validated.json'),
                          backing=load(HERE/'backing.json')['digest'],epochs=results),indent=2))


if __name__=='__main__':
    main()
