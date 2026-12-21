"""Resolve remaining aligned notices with publisher or editorial statements in the document."""
from bisect import bisect_right
import gzip
import re
import zipfile
from pathlib import Path

import orjson

from build import HERE, load, require, sha


def main(archive, danish_leads=False):
    remaining = HERE/'opus-eubookshop-remaining-exceptions.json'
    dated = HERE/'opus-eubookshop-dated-danish-imprints.json'
    origins = HERE/'opus-document-origins.json.gz'
    context = load(remaining)
    prior = load(dated)
    require(sha(archive)==context['release_sha256'] and sha(remaining)==prior['context_sha256'] and
            sha(origins)==context['inputs'][origins.name],'source mismatch')
    starts,ids = zip(*orjson.loads(gzip.open(origins).read())['corpora']['EUbookshop']['release_row_runs'])
    rows = {n['row']:(k,n) for k,v in context['documents'].items() if k not in prior['documents'] for n in v['notices']}
    if danish_leads:
        remaining = HERE/'opus-eubookshop-danish-leads.json'
        context = load(remaining)
        require(context['archive_sha256']==prior['release_sha256'],'Danish lead archive mismatch')
        rows = {n['row']:(k,n) for k,v in context['documents'].items() for n in v['notices']
                if n['english_exception_matched']}
    windows = {j for i,(k,_) in rows.items() for j in range(max(0,i-8),i+9) if ids[bisect_right(starts,j)-1]==int(k)}
    lines = {}
    with zipfile.ZipFile(archive) as z,z.open('EUbookshop.da-en.en') as en,z.open('EUbookshop.da-en.da') as da:
        for i,pair in enumerate(zip(en,da,strict=True)):
            if i in windows:
                lines[i]=[s.decode().strip() for s in pair]
    publisher = re.compile(r'Office for Offic(?:ial|iai|al) Publications of the European Communities\s*[,.:]?\s*(?:1\s*9|2\s*0)\s*\d\s*\d'
                           r'|Published under the responsibility of:\s*Johan van Rens'
                           r'|^European Communities,\s*(?:19|20)\d\d\.?$'
                           r'|(?:Copyright|©)\s*ECSC[-–]E(?:E)?C[-–]EAEC.{0,55}(?:19|20)\d\d',re.I)
    restriction = re.compile(r'ikke til kommercielle (?:formål|formal)|ikke i kommercielt øjemed',re.I)
    records = {}
    for i,(k,n) in rows.items():
        en,da = lines[i]
        require([en,da]==[n['english'],n['danish']],'alignment mismatch')
        if not danish_leads and not restriction.search(da.replace('\xad','')):
            continue
        anchors = [j for j in range(max(0,i-8),i+9) if j in lines and ids[bisect_right(starts,j)-1]==int(k)
                   and publisher.search(lines[j][0].replace('\xad','-'))]
        if anchors:
            anchor=min(anchors,key=lambda j:(abs(j-i),j))
            doc=context['documents'][k]
            r=records.setdefault(k,dict(source_pair=doc['source_pair'],stored_tokens=doc['tokens'],imprints=[]))
            r['imprints'].append(dict(row=i,notice=en,aligned_danish=da,danish_exception_matched=True,
                                      anchor_row=anchor,anchor_text=lines[anchor][0]))
    out=dict(release_sha256=prior['release_sha256'],context_sha256=sha(remaining))
    if danish_leads:
        path=HERE/'opus-eubookshop-danish-lead-imprints.json'
    else:
        path=HERE/'opus-eubookshop-editorial-imprints.json'
        out['prior_sha256']=sha(dated)
    out['documents']=records
    path.write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2))
    print(len(records),sum(v['stored_tokens'] for v in records.values()))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('--danish-leads',action='store_true')
    args=parser.parse_args()
    main(args.archive,args.danish_leads)
