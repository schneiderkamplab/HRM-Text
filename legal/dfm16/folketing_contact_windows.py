"""Find source contact-pattern windows and reconcile them with the flagged parliamentary examples."""
from collections import Counter
import gzip
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, ROOT, load, require, sha
from folketing_contact_check import EMAIL

sys.path.insert(0,str(ROOT/'scripts'))
from prepare_dfm10_folketing_tasks import clean_text, rows_for_chunk, split_windows, usable_document


def main():
    source_file = HERE/'folketing-contact-candidates.json.gz'
    native_file = HERE/'folketing-original-contacts.json'
    source = orjson.loads(gzip.open(source_file).read())
    native = load(native_file)
    require(source['source_sha256']==native['source_sha256'],'source mismatch')
    rows = {k:positions for k,positions in source['rows']}
    seen = Counter()
    for r in native['ranges']:
        require(r['result']=='verified','unverified physical match')
        for d,j,scope,ok in r['source_windows']:
            require(ok,'unverified source')
            seen[d,j]+=1
    manifest = load(ROOT/load(HERE/'folketing-evidence.json')['acquisition'])
    p = pq.ParquetFile(ROOT/manifest['parquet'])
    ids = orjson.loads(gzip.open(HERE/'folketing-source-document-ids.json.gz').read())
    document_counts = []
    windows = []
    offset = 0
    for i in range(p.num_row_groups):
        end = offset+p.metadata.row_group(i).num_rows
        keys = [k for k in rows if offset<=k<end]
        if keys:
            group = p.read_row_group(i,columns=['indhold'])['indhold']
            for doc in keys:
                text = clean_text(group[doc-offset].as_py())
                found = 0
                total = 0
                for j,chunk in enumerate(split_windows(text,manifest['max_chars']) if usable_document(text) else ()):
                    matches = [list(m.span()) for m in EMAIL.finditer(chunk.encode()) if len(m.group().split(b'@')[0])<=64]
                    if matches:
                        transformations = {}
                        for task,item in rows_for_chunk(chunk,f'{ids[doc]}:{j}',manifest['seed'],{}):
                            transformations[task] = [sum(len(m.group().split(b'@')[0])<=64 for m in EMAIL.finditer(msg['content'].encode())) for msg in item['messages']]
                        windows.append(dict(doc=doc,chunk=j,matches=matches,flagged_examples=seen[doc,j],transforms=transformations))
                        found+=len(matches)
                    total+=1
                document_counts.append([doc,len(rows[doc]),found,total])
        offset=end
    covered = {(r['doc'],r['chunk']) for r in windows}
    require(set(seen)<=covered,'native source window missing in original replay')
    out = dict(source_sha256=sha(source_file),native_sha256=sha(native_file),rows=document_counts,windows=windows,
               window_matches=sum(len(r['matches']) for r in windows),retained_windows=len(seen),
               windows_without_flagged_examples=sum(not r['flagged_examples'] for r in windows))
    (HERE/'folketing-contact-windows.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2)+b'\n')
    print(len(windows),out['window_matches'],len(seen),out['windows_without_flagged_examples'])


if __name__ == '__main__':
    main()
