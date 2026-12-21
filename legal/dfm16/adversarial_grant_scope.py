"""Verify archive credit coverage against native boundaries before applying collection conditions."""
from collections import Counter,defaultdict
import gzip

import numpy as np
import orjson

from build import BACK,DATA,HERE,load,require,sha


def main():
    source = load(HERE/'adversarial-qa-source.json')
    notices = load(HERE/'adversarial-qa-attribution.json')
    require(source['dataset_site_license']=='CC-BY-SA-3.0' and source['sha256']==source['publisher_download_sha256'],
            'publisher grant scope mismatch')
    credits_file = HERE/'adversarial-qa-example-credits.jsonl.gz'
    native = load(HERE/'adversarial-qa-example-credits.json')
    require(native['records_sha256']==sha(credits_file) and native['credit_register_sha256']==sha(HERE/'adversarial-qa-attribution.json'),
            'T0 credit records mismatch')
    nfile = HERE/'adversarial-ni-article-credits.json.gz'
    ni = orjson.loads(gzip.open(nfile).read())
    pfile = HERE/'adversarial-ni-physical-contexts.json.gz'
    physical = orjson.loads(gzip.open(pfile).read())
    require(ni['physical_sha256']==sha(pfile) and ni['notices_sha256']==sha(HERE/'adversarial-qa-attribution.json'),
            'NI credit records mismatch')
    bounds = {}
    for line in gzip.open(HERE/'inventory/ranges.jsonl.gz'):
        if any(s in line for s in (b'__adversarial_qa_',b'__task1295_adversarial_qa',b'__task1640_aqa1.0')):
            r=orjson.loads(line)
            base,end = bounds.get(r['locator'],(r['start'],r['start']))
            require(end==r['start'],'fragmented AQA locator')
            bounds[r['locator']] = base,r['end']
    require(len(bounds)==65,'physical AQA scope differs')
    indices = {}
    summaries = defaultdict(Counter)
    def verify(loc,row,a,b,n):
        if loc not in indices:
            root = DATA/'tokenized_dfm11'/loc
            indices[loc] = [np.load(root/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
        start,mid,resp = indices[loc]
        base,end = bounds[loc]
        require(row==summaries[loc]['rows'] and a==base+int(start[row]) and b==base+int(mid[row])+int(resp[row]),'example range differs')
        summaries[loc].update(rows=1,tokens=b-a,with_credit=bool(n))
    with gzip.open(credits_file) as f:
        for loc,row,a,b,refs in map(orjson.loads,f):
            require(all(0<=idx<len(notices['passages']) for idx in refs),'unknown credit reference')
            verify(loc,row,a,b,len(refs))
    for r in physical['ranges']:
        loc = r['locator']
        require(all(ni['note_indices'][h] for a,b,h in r['hits']),'uncredited NI passage')
        verify(loc,summaries[loc]['rows'],r['start'],r['end'],len(r['hits']))
    for loc,(base,end) in bounds.items():
        s = summaries[loc]
        require(s['rows']==len(indices[loc][0]) and s['tokens']==end-base and s['with_credit']==s['rows'],'incomplete AQA credit coverage')
    out = dict(backing=load(HERE/'backing.json')['digest'],archive_sha256=source['sha256'],
               t0_sha256=sha(credits_file),ni_sha256=sha(nfile),notices_sha256=sha(HERE/'adversarial-qa-attribution.json'),
               locators=summaries,summary=sum(summaries.values(),Counter()))
    (HERE/'adversarial-grant-scope.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2)+b'\n')
    print(out['summary'])


if __name__ == '__main__':
    main()
