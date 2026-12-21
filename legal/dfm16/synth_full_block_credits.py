"""Count verified complete SYNTH blocks per attributed URL and publisher license label."""
from collections import Counter
import gzip

import orjson

from build import HERE, load, require, sha


def main():
    summary=load(HERE/'synth-catalogue-summary-500.json')
    folder=HERE/'synth-full-catalogue'
    counts=Counter()
    tokens=Counter()
    for stem,hashes in summary['receipts'].items():
        for suffix,digest in zip(('cross-sources','listed-candidates'),hashes,strict=True):
            receipt=folder/f'{stem}-{suffix}.json'
            require(sha(receipt)==digest,'catalogue receipt changed')
            rows=receipt.with_suffix('.jsonl.gz')
            require(sha(rows)==load(receipt)['records_sha256'],'catalogue records changed')
            with gzip.open(rows) as stream:
                for line in stream:
                    row=orjson.loads(line)
                    key=(row['url'],row['seed_license'],suffix)
                    counts[key]+=1
                    tokens[key]+=row['end']-row['start']
    expected=summary['totals']
    require(sum(counts.values())==expected['unique']+expected['listed'] and
            sum(tokens.values())==expected['unique_tokens']+expected['listed_tokens'],'coverage mismatch')
    with gzip.open(HERE/'synth-full-block-credits.jsonl.gz','wb') as stream:
        for (url,label,basis),count in sorted(counts.items()):
            stream.write(orjson.dumps(dict(url=url,seed_license=label,basis=basis,blocks=count,
                                           tokens=tokens[url,label,basis]))+b'\n')
    print(len({k[0] for k in counts}),sum(tokens.values()))


if __name__=='__main__':
    main()
