"""Count physical spans and omitted targets by whole-message publisher provenance."""
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import orjson

from build import HERE, load, require, sha
from miromind_query_origins import read
from ultradata_target_counts import read_indices


def main():
    names = ['ultradata-publisher-conversion.json.gz','ultradata-publisher-messages.json.gz','ultradata-target-counts.json.gz','ultradata-query-sources.json.gz']
    conversion,raw,targets,sources = map(read,names)
    require(conversion['raw_sha256']==sha(HERE/names[1]) and raw['source_sha256']==sha(HERE/names[3]),'source revisions changed')
    unresolved = defaultdict(set)
    for loc,i,_,_ in conversion['unresolved']:
        unresolved[loc].add(i)
    registry = load(HERE/'reservoir-lineage.json')['sources']['openbmb/UltraData-SFT-2605']['shards']
    physical = defaultdict(Counter)
    labels = defaultdict(lambda:defaultdict(Counter))
    for src,shard,t,record in zip(sources['shards'],raw['shards'],targets['shards'],registry,strict=True):
        loc = src['directory']
        require(loc==shard['directory']==t['directory']==record['directory'] and src['sha256']==t['source_sha256'],'shard mismatch')
        n = np.ones(t['inputs'],dtype=np.int64)
        for i,k in t['target_count_exceptions']:
            n[i] = k
        offsets = np.concatenate(([0],n.cumsum()))
        a,b,c,d = read_indices(Path(record['original']))
        require(len(a)==offsets[-1] and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]) and int(c[-1]+d[-1])==t['original_tokens'],'physical indices changed')
        lengths = b.astype(np.int64)+d
        omitted = np.zeros(len(a),dtype=bool)
        omitted[t['omitted_target_indices']] = True
        status = np.zeros(len(n),dtype=np.int8)
        status[shard['mismatches']] = 1
        require(unresolved[loc].issubset(shard['mismatches']),'unbound unresolved row')
        status[list(unresolved[loc])] = 2
        fields = [np.ones(len(n),dtype=np.int64),n,np.diff(np.r_[0,lengths.cumsum()][offsets]),
                  np.diff(np.r_[0,omitted.cumsum()][offsets]),np.diff(np.r_[0,(lengths*omitted).cumsum()][offsets])]
        label_ids = np.zeros(len(n),dtype=np.int64)
        groups = {}
        for (start,label),(end,_) in zip(src['source_label_runs'],src['source_label_runs'][1:]+[[len(n),None]]):
            label_ids[start:end] = groups.setdefault(label,len(groups))
        for key,field in zip(('inputs','targets','tokens','omitted_targets','omitted_tokens'),fields,strict=True):
            sums = np.zeros((len(groups),3),dtype=np.int64)
            np.add.at(sums,(label_ids,status),field)
            for label,g in groups.items():
                for j,method in enumerate(('exact_messages','exact_after_conversion','unresolved')):
                    labels[label][method][key] += int(sums[g,j])
                    physical[method][key] += int(sums[g,j])
    require(sum(c['tokens'] for c in physical.values())==8947949742 and sum(c['omitted_tokens'] for c in physical.values())==510227,'coverage mismatch')
    require(physical['exact_messages']['inputs']==raw['counts']['exact_messages'] and physical['exact_after_conversion']['inputs']==conversion['counts']['exact_after_conversion'],'provenance totals mismatch')
    out = dict(backing=load(HERE/'inventory/receipt.json')['backing'],evidence={k:sha(HERE/k) for k in names},physical=physical,labels=labels)
    (HERE/'ultradata-publisher-coverage.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2|orjson.OPT_APPEND_NEWLINE))
    print(dict(physical))


if __name__=='__main__':
    main()
