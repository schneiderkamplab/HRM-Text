"""Bind the five noncommercial release notices to verified converted rows and disjoint physical ranges."""
import orjson

from build import HERE, load, require, sha


def main():
    release_file=HERE/'opus-noncommercial-releases.json'
    candidate_file=HERE/'opus-noncommercial-candidates.json'
    physical_file=HERE/'opus-physical-sources.json'
    acquired_file=HERE/'opus-acquisition-check.json'
    releases=load(release_file)
    candidates=load(candidate_file)
    physical=load(physical_file)
    acquired=load(acquired_file)
    require(releases['candidates_sha256']==sha(candidate_file) and candidates['physical_sha256']==sha(physical_file) and
            candidates['registry_sha256']==sha(HERE/'opus-registry-evidence.json'),'evidence mismatch')
    results={}
    for name,r in releases['corpora'].items():
        require(r['complete'] and 'License: CC-BY-NC-4.0' in r['readme'] and
                2*r['exact_direction_pairs']==physical['locators']['opus__opus_da_en.parquet']['rows_by_corpus'][name],
                'license or acquired scope differs')
        spans=[]
        rows=0
        for loc,record in physical['locators'].items():
            family,filename=loc.split('__',1)
            digest=acquired['legacy_sha256'] if family=='opus' else acquired['repaired'][filename]['sha256']
            require(record['source_sha256']==digest,'conversion data changed')
            for (i,start,label),nxt in zip(record['runs'],[*record['runs'][1:],[record['rows'],record['end'],None]],strict=True):
                if label==name:
                    rows+=nxt[0]-i
                    spans.append(dict(locator=loc,start=start,end=nxt[1]))
        tokens=sum(r['end']-r['start'] for r in spans)
        require(rows==candidates['corpora'][name]['rows'] and tokens==candidates['corpora'][name]['tokens'],'physical scope differs')
        results[name]=dict(rows=rows,tokens=tokens,ranges=spans,url=r['release_url'],archive_sha256=r['release_sha256'])
    require(len(results)==5 and sum(r['tokens'] for r in results.values())==5240628,'noncommercial totals differ')
    receipt=dict(backing=physical['backing'],release_sha256=sha(release_file),physical_sha256=sha(physical_file),
                 acquisition_sha256=sha(acquired_file),corpora=results)
    (HERE/'opus-noncommercial-scope.json').write_bytes(orjson.dumps(receipt,option=orjson.OPT_INDENT_2)+b'\n')
    print(sum(r['rows'] for r in results.values()),sum(r['tokens'] for r in results.values()))


if __name__=='__main__':
    main()
