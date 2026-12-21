"""Measure native row/token scope for each registered parliamentary document, preserving shared targets."""
from collections import Counter
import gzip

import numpy as np
import orjson

from build import DATA, HERE, load, require, sha


def main():
    directory = HERE/'folketing-document-origins'
    coverage = HERE/'folketing-acquired-document-coverage.json'
    claims = load(coverage)
    register = HERE/'folketing-source-document-ids.json.gz'
    require(sha(register)==claims['source_register_sha256'],'source register differs')
    size = len(orjson.loads(gzip.open(register).read()))
    rows = np.zeros(size,dtype=np.int64)
    tokens = np.zeros_like(rows)
    counts = Counter()
    for loc,h in claims['shards'].items():
        path = directory/(loc+'.json')
        require(sha(path)==h,'shard receipt differs')
        report = load(path)
        index = path.with_suffix('.npz')
        require(sha(index)==report['index_sha256'],'native index differs')
        with np.load(index) as f:
            primary = f['document_chunk'][:,0]
        a,c,d = [np.load(DATA/'tokenized_dfm11'/loc/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
        lengths = c.astype(np.int64)+d-a
        require(len(primary)==report['native'] and lengths.sum()==report['matched_tokens'],'token scope differs')
        rows+=np.bincount(primary,minlength=size)
        np.add.at(tokens,primary,lengths)
        for key,other in report['additional_candidates'].items():
            i = int(key)
            extra = {doc for doc,j in other}-{int(primary[i])}
            if extra:
                counts['cross_document_examples']+=1
                counts['cross_document_tokens']+=int(lengths[i])
            else:
                counts['within_document_multiple_windows']+=1
            for doc in extra:
                rows[doc]+=1
                tokens[doc]+=lengths[i]
                counts['extra_document_incidences']+=1
                counts['extra_token_incidences']+=int(lengths[i])
    require(rows.sum()==claims['summary']['native']+counts['extra_document_incidences'] and
            tokens.sum()==claims['summary']['matched_tokens']+counts['extra_token_incidences'],'document scope totals differ')
    dest = HERE/'folketing-document-scope.npz'
    np.savez_compressed(dest,native_examples=rows,native_tokens=tokens)
    out = dict(coverage_sha256=sha(coverage),register_sha256=sha(register),index_sha256=sha(dest),documents=size,
               documents_with_native_examples=int(np.count_nonzero(rows)),documents_without_native_examples=int(np.count_nonzero(rows==0)),
               counts=counts)
    (HERE/'folketing-document-scope.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2)+b'\n')
    print(out)


if __name__ == '__main__':
    main()
