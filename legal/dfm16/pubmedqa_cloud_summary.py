"""Account for every retained PubMedQA token against the PMC version and license review."""
from collections import Counter
import gzip
import json

import numpy as np
import orjson

from build import HERE, load, require, sha


def main():
    ranges=HERE/'pubmedqa-article-ranges.npy'
    require(sha(ranges)==load(HERE/'pubmedqa-lineage.json')['ranges_sha256'],'native range index changed')
    sizes={int(pmid):int(end-start) for start,end,pmid in np.load(ranges,mmap_mode='r')}
    records=HERE/'pubmedqa-cloud-terms.jsonl.gz'
    grants=HERE/'pubmedqa-nc-grants.jsonl.gz'
    require(sha(records)==load(HERE/'pubmedqa-cloud-terms.json')['records_sha256'] and
            sha(grants)==load(HERE/'pubmedqa-nc-grants.json')['records_sha256'],'article review changed')
    with gzip.open(grants) as f:
        verified={r['pmid'] for r in map(orjson.loads,f) if r['verified']}
    counts,tokens=Counter(),Counter()
    seen=set()
    with gzip.open(records) as f:
        for r in map(orjson.loads,f):
            pmid=r['pmid']
            require(pmid in sizes and pmid not in seen,'unexpected PMID')
            seen.add(pmid)
            if r['status']!=200:
                status='version_one_http_'+str(r['status'])
            elif not r.get('identity_verified'):
                status='version_or_identifier_unverified'
            elif not r.get('matched_sections'):
                status='no_normalized_whole_section_match'
            elif pmid in verified:
                status='noncommercial_grant_and_matched_text'
            else:
                status='matched_text_other_or_unresolved_terms'
            counts[status]+=1
            tokens[status]+=sizes[pmid]
    missing=sizes.keys()-seen
    counts['outside_pmc_identifier_join']=len(missing)
    tokens['outside_pmc_identifier_join']=sum(sizes[k] for k in missing)
    require(sum(tokens.values())==load(HERE/'pubmedqa-lineage.json')['tokens'] and
            counts['noncommercial_grant_and_matched_text']==len(verified),'summary mismatch')
    print(json.dumps(dict(article_review_sha256=sha(records),grant_review_sha256=sha(grants),articles=counts,tokens=tokens),indent=2))


if __name__=='__main__':
    main()
