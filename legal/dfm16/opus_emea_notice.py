"""Generate EMEA attribution and physical intervals witnessed by the numbered release."""
import orjson

from build import HERE, load, require, sha


def main():
    numbered=HERE/'opus-emea-numbered-release.json'
    physical=HERE/'opus-physical-sources.json'
    coverage=HERE/'opus-emea-numbered-coverage.json'
    catalogue=HERE/'opus-danish-catalogue.json'
    release,locs,scope,registry=map(load,(numbered,physical,coverage,catalogue))
    cat=registry['ELRC-2716-EMEA']
    require(scope['numbered_sha256']==sha(numbered) and scope['physical_sha256']==sha(physical) and
            cat['license']=='CC-BY-4.0' and 'License: CC-BY-4.0' in release['notices']['README'] and
            cat['resource_links'][0] in release['notices']['README'],'numbered grant evidence differs')
    intervals=[]
    for loc,lim in scope['locators'].items():
        record=locs['locators'][loc]
        runs=[(r[1],s[1]) for r,s in zip(record['runs'],[*record['runs'][1:],[record['rows'],record['end'],None]],strict=True)
              if r[2]=='ELRC-EMEA']
        require(len(runs)==1,'unexpected EMEA locator structure')
        start,end=runs[0]
        cursor=start
        for exc in sorted(lim['exceptions'],key=lambda r:r['start']):
            a,b=exc['start'],exc['end']
            require(cursor<=a<b<=end,'invalid exception')
            if cursor<a:
                intervals.append([loc,cursor,a])
            cursor=b
        if cursor<end:
            intervals.append([loc,cursor,end])
        require(sum(b-a for k,a,b in intervals if k==loc)==lim['numbered_match_tokens'],'locator total differs')
    intervals.sort(key=lambda r:r[1])
    require(all(a[2]<=b[1] for a,b in zip(intervals,intervals[1:])),'overlapping physical ranges')
    total=sum(b-a for _,a,b in intervals)
    require(total==scope['counts']['numbered_match_tokens'],'attribution scope differs')
    out=dict(inputs={p.name:sha(p) for p in (numbered,physical,coverage,catalogue)},backing=scope['backing'],
             title=cat['title'],source_credit=cat['attribution'],original_provider_record=cat['resource_links'][0],
             catalogue=cat['url'],archive=release['url'],archive_sha256=release['numbered_archive_sha256'],
             license='https://creativecommons.org/licenses/by/4.0/',
             opus_credit='J. Tiedemann (2012), Parallel Data, Tools and Interfaces in OPUS, LREC 2012.',
             transformations='The stored corpus uses aligned Danish and English segments in translation prompts in both directions. The repaired conversion applies normalization and filtering. Both conversions are tokenized.',
             limitation='This notice covers the numbered compilation and exact bilingual text matches. Underlying documents and aggregate acquisition terms remain separate review items.',
             ranges=intervals,tokens=total)
    (HERE/'opus-emea-attribution.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2))
    print(len(intervals),total)


if __name__=='__main__':
    main()
