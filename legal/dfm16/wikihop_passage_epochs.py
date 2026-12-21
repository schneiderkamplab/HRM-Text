"""Count selected tokens intersecting the union of title-linked WikiHop support passages."""
from array import array
import gzip

import ijson
import numpy as np
import orjson

from build import BACK, HERE, load, require, sha


def main():
    source = HERE/'wikihop-drqa-passage-tokens.json.gz'
    starts,stops = array('q'),array('q')
    occurrences = examples = 0
    with gzip.open(source) as stream:
        for a,b,c,matches in ijson.items(stream,'ranges.item'):
            examples+=1
            for lo,hi,_ in sorted(matches):
                require(a<=lo<hi<=b,'invalid passage bounds')
                occurrences+=1
                starts.append(lo)
                stops.append(hi)
    low,high = np.asarray(starts),np.asarray(stops)
    order = np.argsort(low,kind='stable')
    low = low[order]
    running_end = np.maximum.accumulate(high[order])
    group = np.r_[True,low[1:]>running_end[:-1]]
    high = running_end[np.r_[group[1:],True]]
    low = low[group]
    prefix = np.r_[0,np.cumsum(high-low,dtype=np.int64)]
    with gzip.open(source) as stream:
        summary = next(ijson.items(stream,'summary'))
    require((examples,occurrences,int(prefix[-1]))==(summary['examples'],summary['occurrences'],summary['covering_tokens']),'passage union mismatch')
    def before(pos):
        i = np.searchsorted(high,pos,side='right')
        return prefix[i]+np.maximum(0,pos-low[np.minimum(i,len(low)-1)])*(i<len(low))
    epochs = []
    for epoch in load(BACK/'validated.json')['epochs']:
        root = BACK/f"epoch_{epoch['epoch']}"
        arrays = [np.load(root/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(all(len(a)==epoch['rows'] for a in arrays),'incomplete epoch')
        count = prompt = response = 0
        for offset in range(0,epoch['rows'],1_000_000):
            seen = np.zeros(len(arrays[0][offset:offset+1_000_000]),dtype=bool)
            for role,(starts_,lengths) in enumerate(zip(arrays[::2],arrays[1::2])):
                lo = starts_[offset:offset+len(seen)].astype(np.int64)
                hi = lo+lengths[offset:offset+len(seen)]
                idx = np.flatnonzero((lo<high[-1]) & (hi>low[0]) & (hi>lo))
                amount = before(hi[idx])-before(lo[idx])
                require(np.all(amount>=0) and np.all(amount<=hi[idx]-lo[idx]),'invalid selected union')
                seen[idx[amount>0]]=True
                if role==0:
                    prompt+=int(amount.sum())
                else:
                    response+=int(amount.sum())
            count+=int(seen.sum())
        epochs.append(dict(epoch=epoch['epoch'],selected_examples=count,selected_prompt_passage_tokens=prompt,
                           selected_response_passage_tokens=response))
    result=dict(source_sha256=sha(source),validated_sha256=sha(BACK/'validated.json'),backing=load(HERE/'backing.json')['digest'],
                source_union_tokens=int(prefix[-1]),epochs=epochs)
    (HERE/'wikihop-drqa-passage-epochs.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(epochs)


if __name__ == '__main__':
    main()
