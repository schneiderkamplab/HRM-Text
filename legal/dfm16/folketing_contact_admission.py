"""Reconcile initial quality decisions, the repaired-task contract and retained physical examples."""
from collections import Counter
import gzip
import sys

import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, ROOT, load, require, sha

sys.path.insert(0,str(ROOT/'scripts'))
from prepare_dfm10_folketing_tasks import clean_text,split_windows,rows_for_chunk
from prepare_dfm11_folketing_error_correction import validate_row


def main():
    qfile = HERE/'folketing-contact-quality.json'
    cfile = HERE/'folketing-contact-window-coverage.json'
    quality,coverage = load(qfile),load(cfile)
    actual = {(d,j,loc.split('__')[0].removeprefix('dfm11-')) for loc,i,k,h in coverage['examples'] for d,j in h}
    archive = load(ROOT/load(HERE/'folketing-evidence.json')['acquisition'])
    p = pq.ParquetFile(ROOT/archive['parquet'])
    ids = orjson.loads(gzip.open(HERE/'folketing-source-document-ids.json.gz').read())
    docs = {r['doc'] for r in quality['rows']}
    cached = {}
    base = 0
    for i in range(p.num_row_groups):
        end = base+p.metadata.row_group(i).num_rows
        keys = [k for k in docs if base<=k<end]
        if keys:
            group = p.read_row_group(i,columns=['indhold'])['indhold']
            for doc in keys:
                cached[doc] = list(split_windows(clean_text(group[doc-base].as_py()),archive['max_chars']))
        base=end
    results = []
    counts = Counter()
    missing = Counter()
    for r in quality['rows']:
        doc,j,task = r['doc'],r['chunk'],r['task']
        present = (doc,j,task) in actual
        reason = None
        if not r['kept']:
            require(not present,'rejected item retained')
            result = 'initial_filter_drop'
            if not any(d==doc and chunk==j for d,chunk,f in actual):
                missing.update(v[2] for v in r['votes'])
        elif task.endswith('error-correction'):
            candidate = dict(rows_for_chunk(cached[doc][j],f'{ids[doc]}:{j}',archive['seed'],{}))[task]
            reason,edits = validate_row(candidate)
            require(not (reason and present),'failed deterministic contract but retained')
            result = 'retained' if present else 'deterministic_repair_drop' if reason else 'absent_after_contract'
        else:
            require(present,'missing unmodified transformation')
            result = 'retained'
        counts[result]+=1
        results.append([doc,j,task,result,reason])
    final_manifest = DATA/'converted_dfm11_hub/dfm11-folketingets-dokumenter-error-correction/metadata/manifest.json'
    for f in load(final_manifest)['data_files']:
        loc = 'dfm11-folketingets-dokumenter-error-correction__'+f['file'].replace('/','__')
        report = load(HERE/'folketing-document-origins'/(loc+'.json'))
        require(report['source_sha256']==f['sha256'] and report['acquired']==f['rows'],'repaired archive differs')
    out = dict(quality_sha256=sha(qfile),coverage_sha256=sha(cfile),repaired_manifest_sha256=sha(final_manifest),
               contract_sha256=sha(ROOT/'scripts/prepare_dfm11_folketing_error_correction.py'),counts=counts,
               initial_reasons_for_three_unretained_windows=missing,rows=results)
    (HERE/'folketing-contact-admission.json').write_bytes(orjson.dumps(out)+b'\n')
    print(counts,missing)


if __name__ == '__main__':
    main()
