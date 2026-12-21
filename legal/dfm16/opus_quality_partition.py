"""Measure legacy stored tokens by quality decision and verify repaired row membership."""
import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha


def main():
    acquisition = load(HERE / 'opus-acquisition-check.json')
    summary = load(DATA / 'opus_da_en_quality/validation_summary.json')
    labels = sorted(summary['decisions'])
    n = acquisition['raw_pairs']
    reasons = np.full(n, -1, dtype=np.int16)
    hashes = {}
    for name in sorted(acquisition['repaired']):
        scores = DATA / 'opus_da_en_quality/scored_shards' / name
        repaired = DATA / 'converted_sources/opus_da_en_repaired' / name
        table = pq.read_table(scores, columns=['row_index','accepted','reason'])
        ids = table['row_index'].to_numpy()
        accepted = table['accepted'].to_numpy()
        codes = np.array([labels.index(s) for s in table['reason'].to_pylist()],dtype=np.int16)
        require(np.array_equal(accepted,codes==labels.index('accepted')), 'decision mismatch')
        require(ids.min()>=0 and ids.max()<n and len(np.unique(ids))==len(ids) and np.all(reasons[ids]==-1),'invalid coordinates')
        reasons[ids] = codes
        stored = pq.read_table(repaired,columns=['source_row'])['source_row'].to_numpy()
        require(np.array_equal(stored,np.repeat(ids[accepted],2)), 'repair membership mismatch')
        hashes[name] = sha(scores)
    require(np.all(reasons>=0),'incomplete scores')
    scores = np.bincount(reasons)
    require(dict(zip(labels,map(int,scores),strict=True))==summary['decisions'],'score totals differ')
    native = np.delete(reasons,acquisition['skipped_raw_rows'])
    locator = 'opus__opus_da_en.parquet'
    physical = load(HERE/'opus-physical-sources.json')['locators'][locator]
    root = DATA/'tokenized_dfm11'/locator
    starts = np.load(root/'inst_start.npy',mmap_mode='r')[::2]
    require(len(starts)==len(native) and starts[0]==0,'extent mismatch')
    end = physical['end']-physical['start']
    totals = np.zeros(len(labels),dtype=np.int64)
    for lo in range(0,len(native),1000000):
        hi = min(len(native),lo+1000000)
        lengths = np.diff(np.append(starts[lo:hi].astype(np.int64),int(starts[hi]) if hi<len(native) else end))
        require(np.all(lengths>0),'invalid pair length')
        np.add.at(totals,native[lo:hi],lengths)
    require(int(totals.sum())==end,'token totals differ')
    result = dict(scored_shard_sha256=hashes,acquisition_receipt_sha256=sha(HERE/'opus-acquisition-check.json'),
                  physical_receipt_sha256=sha(HERE/'opus-physical-sources.json'),verified_repaired_pairs=int(scores[labels.index('accepted')]),
                  legacy_tokens_by_quality_decision=dict(zip(labels,map(int,totals),strict=True)))
    (HERE/'opus-quality-partition.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')


if __name__=='__main__':
    main()
