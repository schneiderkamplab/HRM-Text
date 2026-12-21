"""Verify disjoint native row coverage for the direct and retrieval SYNTH replays."""
from collections import Counter
import gzip
import json

import numpy as np
import orjson

from build import HERE, load, require, sha


def main():
    conversion=load(HERE/'synth-conversion.json')
    duplicate_paths=sorted(HERE.glob('synth-duplicate-candidates*.json'))
    exact_path=HERE/'synth-189-residual.json'
    duplicates=[load(path) for path in duplicate_paths]
    exact=load(exact_path)
    require(duplicates and all(d['backing']==exact['backing']==conversion['backing'] for d in duplicates),'exception backing mismatch')
    require(exact['publisher_prompt_and_answer_reencode_exactly'] and
            exact['stored_token_count']==exact['end']-exact['start'],'missing token replay')
    duplicate_rows=[row for batch in duplicates for row in batch['matches']]
    totals=Counter()
    shards={}
    for path in sorted(HERE.glob('synth-[0-9][0-9][0-9]-retrieval.json')):
        meta=load(path)
        stem=path.name.removesuffix('-retrieval.json')
        prior=load(HERE/(stem+'.json'))
        index=path.with_suffix('.jsonl.gz')
        direct=HERE/(stem+'-seed-rows.jsonl.gz')
        require(meta['backing']==prior['backing']==conversion['backing'] and
                meta['prior_matches_sha256']==prior['records_sha256']==sha(direct) and
                meta['records_sha256']==sha(index),'source evidence changed')
        inventory=conversion['shards'][prior['locator'].removeprefix('SYNTH__')]
        seen=np.zeros(inventory['rows'],dtype=bool)
        counts=Counter()
        for role,records in [('direct',direct),('retrieval',index)]:
            with gzip.open(records) as stream:
                for row in map(orjson.loads,stream):
                    i=row['native_row']
                    require(0<=i<len(seen) and not seen[i],'duplicate or invalid native row')
                    seen[i]=True
                    counts[role+'_rows']+=1
                    counts[role+'_tokens']+=row['end']-row['start']
                    if role=='retrieval':
                        counts['document_blocks']+=len(row['blocks'])
                        counts['block_tokens']+=sum(hi-lo for _,lo,hi in row['blocks'])
        trimmed=HERE/(stem+'-trimmed.json')
        trim_hash=None
        if trimmed.exists():
            trim=load(trimmed)
            require(trim['retrieval_sha256']==sha(path) and trim['backing']==meta['backing'],'trimmed evidence mismatch')
            trim_hash=sha(trimmed)
            for row in trim['matches']:
                i=row['native_row']
                require(0<=i<len(seen) and not seen[i] and row['publisher_sha256']==meta['source_sha256'],
                        'invalid residual match')
                seen[i]=True
                counts['trimmed_rows']+=1
                counts['trimmed_tokens']+=row['end']-row['start']
        number=int(stem.split('-')[1])
        exceptions=[('token_replay',exact)] if number==189 else []
        for row in duplicate_rows:
            if row['shard']==number:
                candidates=row['candidates']
                require(len({c['upstream_row'] for c in candidates})==len(candidates)>1 and
                        len({(c['model'],c['seed_license'],c['query_seed_url'],c['additional_seed_url'])
                             for c in candidates})==1,'candidate metadata disagrees')
                exceptions.append(('shared_metadata',row))
        for kind,row in exceptions:
            i=row['native_row']
            require(0<=i<len(seen) and not seen[i] and row['publisher_sha256']==meta['source_sha256']
                    and row['end']>row['start'],'invalid exceptional match')
            seen[i]=True
            counts[kind+'_rows']+=1
            counts[kind+'_tokens']+=row['end']-row['start']
        counts['remaining_rows']=int(np.count_nonzero(~seen))
        counts['remaining_tokens']=inventory['stored_tokens']-counts['direct_tokens']-counts['retrieval_tokens']-counts['trimmed_tokens']-counts['shared_metadata_tokens']-counts['token_replay_tokens']
        require(counts['direct_rows']==prior['matched_rows'] and counts['direct_tokens']==prior['matched_tokens'] and
                counts['retrieval_rows']==meta['counts']['matched_rows'] and
                counts['retrieval_tokens']==meta['counts']['matched_row_tokens'] and
                counts['remaining_tokens']>=0 and (counts['remaining_rows']==0)==(counts['remaining_tokens']==0),
                'native coverage mismatch')
        totals.update(counts)
        shards[stem]=dict(receipt_sha256=sha(path),trimmed_sha256=trim_hash,counts=counts)
    print(json.dumps(dict(backing=conversion['backing'],shards_verified=len(shards),exception_receipts={p.name:sha(p) for p in [exact_path,*duplicate_paths]},totals=totals,shards=shards),indent=2))


if __name__=='__main__':
    main()
