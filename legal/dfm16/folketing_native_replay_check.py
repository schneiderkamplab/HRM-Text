"""Reconcile seeded replay task totals with every retained parliamentary row and shard receipt."""
from collections import Counter, defaultdict
import gzip

import numpy as np
import orjson

from build import HERE, ROOT, load, require, sha


def main():
    seeded_file = HERE/'folketing-seeded-replay.json.gz'
    native_file = HERE/'folketing-original-coverage.json.gz'
    acquisition_file = HERE/'folketing-acquired-document-coverage.json'
    seeded,native = [orjson.loads(gzip.open(p).read()) for p in (seeded_file,native_file)]
    acquired = load(acquisition_file)
    require(seeded['backing']==native['backing']==acquired['backing']==load(HERE/'backing.json')['digest'],'backing mismatch')
    require(seeded['original_sha256']==native['original_receipt_sha256']==sha(HERE/'folketing-original-windows.json') and
            seeded['acquired_join_sha256']==sha(acquisition_file) and
            seeded['converter_sha256']==sha(ROOT/'scripts/prepare_dfm10_folketing_tasks.py'),'source changed')
    require(not seeded['conflicting_acquired_coordinates'] and not seeded['mismatches'],'seeded replay failed')
    require(set(native['locators'])==set(acquired['shards'])==set(native['unresolved_native_indices']),'native scope differs')
    families = defaultdict(Counter)
    for loc,digest in acquired['shards'].items():
        p = HERE/'folketing-document-origins'/(loc+'.json')
        row = load(p)
        original = native['locators'][loc]
        require(sha(p)==digest==original['join_sha256'] and sha(p.with_suffix('.npz'))==row['index_sha256'],'join changed')
        with np.load(p.with_suffix('.npz')) as index:
            require(index['document_chunk'].shape==(row['native'],2) and np.all(index['document_chunk']>=0),'incomplete native coordinates')
        require(row['native']==row['matched']==original['total']==original['original_verified_examples'] and
                row['end']-row['base']==row['matched_tokens']==original['original_verified_tokens'] and
                not native['unresolved_native_indices'][loc] and not original['acquired_windows_with_discrepancies'],'incomplete native replay')
        task = loc.split('__')[0].removeprefix('dfm11-')
        families[task].update(acquired=row['acquired'],native=row['native'],tokens=row['matched_tokens'],
                              ambiguous=len(row['additional_candidates']))
    require({k:v['acquired'] for k,v in families.items()}==seeded['acquired_rows']==seeded['compared_task_windows'],'replay scope differs')
    total = sum(families.values(),Counter())
    require(total['ambiguous']==acquired['summary']['ambiguous_native_examples'],'alternative coordinates differ')
    receipt = dict(backing=seeded['backing'],native_sha256=sha(native_file),seeded_sha256=sha(seeded_file),
                   acquisition_sha256=sha(acquisition_file),families=families,totals=total)
    (HERE/'folketing-native-replay-check.json').write_bytes(orjson.dumps(receipt,option=orjson.OPT_INDENT_2)+b'\n')
    print(total)


if __name__ == '__main__':
    main()
