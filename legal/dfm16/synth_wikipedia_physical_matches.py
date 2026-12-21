"""Reconcile historical matches with disjoint physical SYNTH ranges."""
import argparse
import gzip

import orjson

from build import HERE, load, require, sha


def main(pilot):
    catalogue=load(HERE/'synth-catalogue-summary-500.json')
    expected={}
    pilot_ranges=set()
    if pilot:
        for filename,field in [('synth-wikipedia-first100-matches.json.gz','matches'),
                               ('synth-wikipedia-first100-nested-matches.json.gz','additional')]:
            for a,b,url,digest,*_ in orjson.loads(gzip.open(HERE/filename).read())[field]:
                require((a,b) not in pilot_ranges,'duplicate pilot range')
                pilot_ranges.add((a,b))
                totals=expected.setdefault((url,digest),[0,0])
                totals[0]+=1
                totals[1]+=b-a
    else:
        path=HERE/'synth-wikipedia-section-matches.jsonl.gz'
        require(sha(path)==load(HERE/'synth-wikipedia-section-matches.json')['matches_sha256'],'match receipt changed')
        with gzip.open(path) as stream:
            for r in map(orjson.loads,stream):
                key=r['url'],r['sha256']
                require(key not in expected,'duplicate source digest')
                expected[key]=[r['blocks'],r['tokens']]
    label='pilot' if pilot else 'complete'
    dst=HERE/f'synth-wikipedia-physical-{label}.jsonl.gz'
    actual={}
    count=tokens=last=0
    with gzip.open(dst.with_suffix('.partial'),'wb') as output:
        for stem,hashes in sorted(catalogue['receipts'].items()):
            rows=[]
            for suffix,h in zip(('cross-sources','listed-candidates'),hashes,strict=True):
                p=HERE/'synth-full-catalogue'/f'{stem}-{suffix}.json'
                data=p.with_suffix('.jsonl.gz')
                require(sha(p)==h and sha(data)==load(p)['records_sha256'],'block ledger changed')
                with gzip.open(data) as stream:
                    for r in map(orjson.loads,stream):
                        key=r['url'],r['source_text_sha256']
                        if key in expected:
                            rows.append((r['start'],r['end'],*key))
            for a,b,url,key in sorted(rows):
                require(last<=a<b,'overlapping physical matches')
                require(not pilot or (a,b) in pilot_ranges,'pilot range mismatch')
                last=b
                value=actual.setdefault((url,key),[0,0])
                value[0]+=1
                value[1]+=b-a
                count+=1
                tokens+=b-a
                output.write(orjson.dumps([stem,a,b,url,key])+b'\n')
    require(actual==expected,'per-source token or block totals differ')
    dst.with_suffix('.partial').replace(dst)
    print(label,count,tokens,sha(dst))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--pilot',action='store_true')
    main(parser.parse_args().pilot)
