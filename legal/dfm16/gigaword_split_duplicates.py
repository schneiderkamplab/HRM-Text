"""Find evaluation references also present as full article/headline pairs in Gigaword training."""
import gzip
from pathlib import Path
import sys
import zipfile

import orjson
from build import HERE, load, require, sha


def main(path):
    digest=sha(path)
    require(digest==load(HERE/'flan-gigaword-scope.json')['upstream_archive']['sha256'],'archive mismatch')
    candidates={}
    duplicate_rows=[]
    with zipfile.ZipFile(path) as z:
        for split in ('test','dev','train'):
            with z.open(f'org_data/{split}.src.txt') as src,z.open(f'org_data/{split}.tgt.txt') as tgt:
                for i,pair in enumerate(zip(src,tgt,strict=True)):
                    pair=tuple(b' '.join((s if split=='test' else s.replace(b'<unk>',b'UNK')).split()) for s in pair)
                    if split!='train':
                        candidates.setdefault(pair,[]).append([split,i])
                    elif pair in candidates:
                        duplicate_rows.append([i,candidates[pair]])
    with gzip.open(HERE/'gigaword-split-duplicates.json.gz','wb') as f:
        f.write(orjson.dumps(dict(archive_sha256=digest,training_matches=duplicate_rows)))
    print(len(duplicate_rows),len({tuple(ref) for _,refs in duplicate_rows for ref in refs}))


if __name__=='__main__':
    main(Path(sys.argv[1]))
