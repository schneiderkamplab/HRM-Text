"""Locate the post-contract contact-bearing transformations in the final acquired package."""
from collections import Counter
import gzip

import orjson

from build import DATA, HERE, load, require, sha


def main():
    report = HERE/'folketing-contact-admission.json'
    ids = orjson.loads(gzip.open(HERE/'folketing-source-document-ids.json.gz').read())
    needed = {f'{ids[doc]}:{j}':(doc,j) for doc,j,task,result,reason in load(report)['rows'] if result=='absent_after_contract'}
    root = DATA/'converted_dfm11_hub/dfm11-folketingets-dokumenter-error-correction'
    manifest = load(root/'metadata/manifest.json')
    found = {ident:[] for ident in needed}
    for r in manifest['data_files']:
        p = root/r['file']
        require(sha(p)==r['sha256'],'repaired archive changed')
        with gzip.open(p) as stream:
            for i,line in enumerate(stream):
                row = orjson.loads(line)
                ident = row['metadata']['source_id']
                if ident in found:
                    found[ident].append([r['file'],i])
    out = dict(admission_sha256=sha(report),manifest_sha256=sha(root/'metadata/manifest.json'),candidates=[
        dict(doc=needed[k][0],chunk=needed[k][1],present=bool(v),matches=v) for k,v in found.items()])
    (HERE/'folketing-post-contract-check.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2)+b'\n')
    print(Counter(bool(v) for v in found.values()))


if __name__ == '__main__':
    main()
