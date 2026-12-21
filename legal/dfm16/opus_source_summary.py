"""Reconcile each OPUS release comparison with its physical coverage and detect identical corpus streams."""
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys

import orjson

from build import HERE, load, require, sha


def main():
    release_file=HERE/'opus-release-inventory.json'
    physical_file=HERE/'opus-physical-sources.json'
    index=load(release_file)
    physical=load(physical_file)
    candidates=index['corpora']
    corrections={}
    for path in (HERE/'opus-dgt-release.json',):
        if path.exists():
            alt=load(path)
            require(alt['acquisition_sha256']==index['acquisition_sha256'],'alternative acquisition differs')
            corpus=alt['corpus']
            controls=candidates[corpus]
            require(all(alt['streams'][lang]['acquired_sha256']==controls['streams'][lang]['acquired_sha256'] for lang in ('da','en')),'language stream differs')
            if all(s['ordered_text_equal'] for s in alt['streams'].values()):
                require(not all(v['matches'] for v in controls['streams'].values()),'alternative unnecessary')
                candidates[corpus]=dict(corpus=corpus,version=alt['release'],url=alt['url'],archive_sha256=alt['release_sha256'],
                                        acquired_rows=alt['acquired_pairs'],notices=alt['release_notices'],
                                        streams={lang:dict(matches=True,acquired_sha256=s['acquired_sha256']) for lang,s in alt['streams'].items()})
                corrections[path.name]=sha(path)
    earlier = HERE/'opus-earlier-releases.json'
    for name,alt in load(earlier).items():
        controls = candidates[name]
        require(not all(v['matches'] for v in controls['streams'].values()) and
                all(alt['streams'][lang]['matches'] and alt['streams'][lang]['acquired_sha256']==controls['streams'][lang]['acquired_sha256'] for lang in ('da','en')),
                'historical release comparison differs')
        candidates[name]=alt
    corrections[earlier.name]=sha(earlier)
    sources={}
    content=defaultdict(list)
    totals=Counter()
    for corpus,release in candidates.items():
        complete=all(s['matches'] for s in release['streams'].values())
        rows=sum(r['rows_by_corpus'].get(corpus,0) for r in physical['locators'].values())
        tokens=sum(r['tokens_by_corpus'].get(corpus,0) for r in physical['locators'].values())
        key=tuple(release['streams'][lang]['acquired_sha256'] for lang in ('da','en'))
        content[key].append(corpus)
        text=release['notices'].get('README','')
        match=re.search(r'^\s*License:[ \t]*(.*)$',text,re.M)
        sources[corpus]=dict(rows=rows,tokens=tokens,acquired_pairs=release['acquired_rows'],candidate_version=release['version'],
                             release_url=release['url'],archive_sha256=release['archive_sha256'],complete=complete,
                             readme_license_line=match[1].strip() if match else None)
        totals['verified_tokens' if complete else 'unresolved_tokens']+=tokens
        totals['verified_sources' if complete else 'unresolved_sources']+=1
    require(sum(s['tokens'] for s in sources.values())==sum(r['end']-r['start'] for r in physical['locators'].values()),'physical coverage mismatch')
    repeated=[dict(source_names=sorted(v),acquired_pairs_per_name=sources[v[0]]['acquired_pairs'],
                   stored_tokens=sum(sources[k]['tokens'] for k in v)) for v in content.values() if len(v)>1]
    result=dict(backing=physical['backing'],physical_sha256=sha(physical_file),release_inventory_sha256=sha(release_file),
                alternatives=corrections,totals=totals,identical_ordered_streams=repeated,sources=sources)
    (HERE/'opus-source-summary.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(totals,len(repeated))


if __name__=='__main__':
    main()
