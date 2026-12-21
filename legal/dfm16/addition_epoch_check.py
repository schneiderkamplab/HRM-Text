"""Check actual final epoch indices against the first-wave physical length exclusions."""
import json

import numpy as np

from build import BACK, HERE, load, require, sha


def main():
    ranges = np.load(HERE/'addition-length-ranges.npy',mmap_mode='r')
    old = load(BACK/'validated.json')
    reports = []
    for summary in old['epochs']:
        epoch = summary['epoch']
        folder = BACK/f'epoch_{epoch}'
        arrays = [np.load(folder/(k+'.npy'),mmap_mode='r') for k in
                  ('inst_start','inst_len','resp_start','resp_len')]
        require(all(len(a)==summary['rows'] for a in arrays),'incomplete epoch indices')
        checked = [0,0]
        for offset in range(0,summary['rows'],1_000_000):
            for side,(starts,lengths) in enumerate(zip(arrays[::2],arrays[1::2])):
                start = starts[offset:offset+1_000_000]
                length = lengths[offset:offset+1_000_000]
                relevant = (start<ranges[-1,1]) & (start.astype(np.uint64)+length>ranges[0,0]) & (length>0)
                lo = start[relevant].astype(np.uint64)
                hi = lo+length[relevant]
                index = np.searchsorted(ranges[:,1],lo,side='right')
                valid = index<len(ranges)
                require(not np.any(hi[valid]>ranges[index[valid],0]),'epoch references excluded tokens')
                checked[side] += len(lo)
        reports.append(dict(epoch=epoch,rows=summary['rows'],prompts_in_screened_region=checked[0],
                            responses_in_screened_region=checked[1],excluded_intersections=0))
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],validated_sha256=sha(BACK/'validated.json'),
                          ranges_sha256=sha(HERE/'addition-length-ranges.npy'),epochs=reports),indent=2))


if __name__=='__main__':
    main()
