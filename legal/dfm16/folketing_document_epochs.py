"""Measure selected examples and tokens per parliamentary document in each frozen epoch."""
from collections import Counter

import numpy as np
import orjson

from build import BACK, DATA, HERE, load, require, sha


def main():
    report_file = HERE/'folketing-acquired-document-coverage.json'
    claims = load(report_file)
    register = load(HERE/'folketing-document-scope.json')
    require(register['coverage_sha256']==sha(report_file),'document scope differs')
    shards = []
    for loc,h in claims['shards'].items():
        path = HERE/'folketing-document-origins'/(loc+'.json')
        require(sha(path)==h,'shard receipt differs')
        report = load(path)
        p = path.with_suffix('.npz')
        require(sha(p)==report['index_sha256'],'document index differs')
        with np.load(p) as data:
            docs = data['document_chunk'][:,0].copy()
        root = DATA/'tokenized_dfm11'/loc
        start = np.load(root/'inst_start.npy')
        length = np.load(root/'inst_len.npy').astype(np.int64)+np.load(root/'resp_len.npy')
        require(len(start)==len(docs) and np.array_equal(start[:-1]+length[:-1],start[1:]),'native bounds differ')
        extra = {int(i):sorted({doc for doc,_ in others}-{int(docs[int(i)])}) for i,others in report['additional_candidates'].items()}
        shards.append((report['base'],report['end'],start,length,docs,extra))
    summaries = []
    output = {}
    for epoch in load(BACK/'validated.json')['epochs']:
        root = BACK/f"epoch_{epoch['epoch']}"
        arrays = [np.load(root/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(all(len(a)==epoch['rows'] for a in arrays),'incomplete epoch')
        counts = np.zeros((register['documents'],2),np.int64)
        total = Counter()
        for first in range(0,epoch['rows'],1_000_000):
            aa,al,bb,bl = [a[first:first+1_000_000].astype(np.int64) for a in arrays]
            for base,end,start,length,docs,extra in shards:
                p = (aa>=base)&(aa<end)&(al>0)
                r = (bb>=base)&(bb<end)&(bl>0)
                use = np.flatnonzero(p|r)
                if not len(use):
                    continue
                point = np.where(p[use],aa[use],bb[use])-base
                idx = np.searchsorted(start,point,side='right')-1
                native_start = base+start[idx]
                native_end = native_start+length[idx]
                require(np.all(~p[use]|((aa[use]>=native_start)&(aa[use]+al[use]<=native_end))) and
                        np.all(~r[use]|((bb[use]>=native_start)&(bb[use]+bl[use]<=native_end))),'cross-example selection')
                tokens = p[use]*al[use]+r[use]*bl[use]
                np.add.at(counts[:,0],docs[idx],1)
                np.add.at(counts[:,1],docs[idx],tokens)
                total.update(examples=len(idx),tokens=int(tokens.sum()))
                if extra:
                    for k in np.flatnonzero(np.isin(idx,list(extra))):
                        other = extra[int(idx[k])]
                        for doc in other:
                            counts[doc]+=[1,tokens[k]]
                        if other:
                            total.update(shared_examples=1,shared_tokens=int(tokens[k]),extra_document_incidences=len(other),extra_token_incidences=len(other)*int(tokens[k]))
        require(int(counts[:,0].sum())==total['examples']+total['extra_document_incidences'] and
                int(counts[:,1].sum())==total['tokens']+total['extra_token_incidences'],'epoch document incidence differs')
        summaries.append(dict(epoch=epoch['epoch'],documents=int(np.count_nonzero(counts[:,0])),**total))
        output[f"epoch_{epoch['epoch']}"] = counts
    dest = HERE/'folketing-document-epochs.npz'
    np.savez_compressed(dest,**output)
    data = dict(scope_sha256=sha(HERE/'folketing-document-scope.json'),validated_sha256=sha(BACK/'validated.json'),
                index_sha256=sha(dest),epochs=summaries)
    (HERE/'folketing-document-epochs.json').write_bytes(orjson.dumps(data,option=orjson.OPT_INDENT_2)+b'\n')
    print(summaries)


if __name__ == '__main__':
    main()
