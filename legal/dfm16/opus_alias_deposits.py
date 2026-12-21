"""Resolve ELRC deposit references in the eight OPUS aggregate package notices."""
from concurrent.futures import ThreadPoolExecutor

import orjson

from build import HERE, load, require, sha
from opus_elg_catalogue_join import inspect


def main():
    aliases=HERE/'opus-cc-alias-coverage.json'
    numbered=HERE/'opus-elg-catalogue-join.json'
    releases=HERE/'opus-release-inventory.json'
    source=load(aliases)['corpora']
    deposits=load(numbered)['records']
    inventory=load(releases)['corpora']
    with ThreadPoolExecutor(max_workers=4) as pool:
        foreign=dict(pool.map(inspect,[(k,inventory[k]) for k in source]))
    for k,row in foreign.items():
        local=deposits[source[k]['numbered']]
        require(row['match']==local['match']=='source identifier','unverified deposit')
        require(not set(row['original']).intersection(local['original']),'unexpected identical deposit')
        row['danish_deposit']=local['detail']
        row['danish_title']=local['title']
        row['tokens']=source[k]['tokens']
        row['same_license_names']={t['licence_terms_name']['en'] for d in row['distributions'] for t in d['licence_terms']}=={
            t['licence_terms_name']['en'] for d in local['distributions'] for t in d['licence_terms']}
        row['same_attribution_fields']=[d['attribution_text'] for d in row['distributions']]==[
            d['attribution_text'] for d in local['distributions']]
    out=dict(inputs={p.name:sha(p) for p in (aliases,numbered,releases)},records=foreign)
    (HERE/'opus-aggregate-deposit-comparison.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2))
    print([(k,v['same_license_names'],v['same_attribution_fields']) for k,v in foreign.items()])


if __name__=='__main__':
    main()
