"""Reproduce the original parliamentary source window for every privacy-review example."""
from collections import Counter
import gzip
from pathlib import Path
import sys

import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, ROOT, load, require, sha

sys.path.insert(0,str(ROOT/'scripts'))
from prepare_dfm10_folketing_tasks import clean_text, rows_for_chunk, split_windows


def main():
    report_file = HERE/'folketing-document-index.json'
    report = load(report_file)
    manifest = load(ROOT/load(HERE/'folketing-evidence.json')['acquisition'])
    source = ROOT/manifest['parquet']
    ids = orjson.loads(gzip.open(HERE/'folketing-source-document-ids.json.gz').read())
    wanted = {doc for r in report['contact_rows'] for _,doc,_ in r['source_candidates']}
    p = pq.ParquetFile(source)
    offsets = np.cumsum([0]+[p.metadata.row_group(i).num_rows for i in range(p.num_row_groups)])
    chunks = {}
    for i,(lo,hi) in enumerate(zip(offsets[:-1],offsets[1:])):
        subset = sorted(k for k in wanted if lo<=k<hi)
        if subset:
            rows = p.read_row_group(i,columns=['identifikator','indhold'])
            for doc in subset:
                require(rows['identifikator'][doc-lo].as_py()==ids[doc],'source register mismatch')
                chunks[doc] = list(split_windows(clean_text(rows['indhold'][doc-lo].as_py()),manifest['max_chars']))
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    indices = {}
    counts = Counter()
    checked = []
    for r in report['contact_rows']:
        loc,lo,hi = r['locator'],r['start'],r['end']
        if loc not in indices:
            root = DATA/'tokenized_dfm11'/loc
            indices[loc] = [np.load(root/(k+'.npy')) for k in ('inst_start','resp_start')]
        a,c = indices[loc]
        mid = lo+int(c[r['row']]-a[r['row']])
        text = tok.decode(backing[mid:hi].tolist(),skip_special_tokens=False)
        prompt = tok.decode(backing[lo:mid].tolist(),skip_special_tokens=False)
        comparisons = []
        for _,doc,j in r['source_candidates']:
            chunk = chunks[doc][j]
            kind = loc.split('__')[0].removeprefix('dfm11-')
            tasks = dict(rows_for_chunk(chunk,f'{ids[doc]}:{j}',manifest['seed'],{}))
            question,answer = [m['content'] for m in tasks[kind]['messages']]
            ok = (text==answer+'<turn|>\n' and prompt=='<bos><|turn>user\n'+question+'<turn|>\n<|turn>model\n')
            scope = 'prompt_and_target'
            comparisons.append([doc,j,scope,ok])
        result = 'verified' if comparisons and all(v[-1] for v in comparisons) else 'unresolved'
        checked.append(dict(start=lo,end=hi,source_windows=comparisons,result=result))
        counts[result]+=1
    out = dict(acquired_join_sha256=sha(report_file),source_sha256=sha(source),counts=counts,ranges=checked)
    (HERE/'folketing-original-contacts.json').write_bytes(orjson.dumps(out)+b'\n')
    print(counts)


if __name__ == '__main__':
    main()
