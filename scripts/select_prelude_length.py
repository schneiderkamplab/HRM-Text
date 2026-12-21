"""Create an ordered, auditable length-selected view without truncating responses."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import numpy as np

FIELDS=('inst_start','inst_len','resp_start','resp_len','category_id')


def select(source, destination, max_input_tokens=32768, chunk_rows=1_000_000):
    source,destination=Path(source),Path(destination)
    if max_input_tokens<1 or chunk_rows<1:raise ValueError('Positive capacity/chunk size required')
    arrays={k:np.load(source/'epoch_0'/(k+'.npy'),mmap_mode='r') for k in FIELDS}
    n=len(arrays['inst_len'])
    if any(len(v)!=n for v in arrays.values()):raise ValueError('Misaligned epoch arrays')
    totals=Counter();categories=defaultdict(Counter);maximum=0;histogram=Counter()
    for start in range(0,n,chunk_rows):
        end=min(start+chunk_rows,n)
        lengths=arrays['inst_len'][start:end]+arrays['resp_len'][start:end]-1
        targets=arrays['resp_len'][start:end]
        if np.any(lengths<1) or np.any(targets<1):raise ValueError('Empty source example')
        keep=lengths<=max_input_tokens
        for label,mask in [('kept',keep),('dropped',~keep)]:
            totals[label+'_rows']+=int(mask.sum())
            totals[label+'_input_tokens']+=int(lengths[mask].sum())
            totals[label+'_supervised_tokens']+=int(targets[mask].sum())
            ids=arrays['category_id'][start:end]
            for category in np.unique(ids[mask]):
                selected=mask & (ids==category);stat=categories[str(int(category))]
                stat[label+'_rows']+=int(selected.sum())
                stat[label+'_supervised_tokens']+=int(targets[selected].sum())
        if keep.any():
            maximum=max(maximum,int(lengths[keep].max()))
            bounds=np.power(2,np.ceil(np.log2(lengths[keep]+1)).astype(np.int64))
            values,counts=np.unique(bounds,return_counts=True)
            histogram.update({str(int(v)):int(c) for v,c in zip(values,counts)})
    if not totals['kept_rows']:raise ValueError('Selection would be empty')
    if destination.exists():raise ValueError('Refusing to overwrite a selected dataset')
    stage=destination.with_name(destination.name+'.building')
    stage.mkdir(parents=True,exist_ok=False);epoch=stage/'epoch_0';epoch.mkdir()
    outputs={k:np.lib.format.open_memmap(epoch/(k+'.npy'),mode='w+',dtype=v.dtype,
        shape=(totals['kept_rows'],)) for k,v in arrays.items()}
    provenance=np.lib.format.open_memmap(epoch/'original_epoch_rows.npy',mode='w+',dtype=np.int64,shape=(totals['kept_rows'],))
    cursor=0
    for start in range(0,n,chunk_rows):
        end=min(start+chunk_rows,n)
        keep=arrays['inst_len'][start:end]+arrays['resp_len'][start:end]-1<=max_input_tokens
        count=int(keep.sum())
        for k,v in arrays.items():outputs[k][cursor:cursor+count]=v[start:end][keep]
        provenance[cursor:cursor+count]=np.flatnonzero(keep)+start;cursor+=count
    for output in outputs.values():output.flush()
    provenance.flush()
    (stage/'tokens.npy').symlink_to((source/'tokens.npy').resolve())
    metadata=json.loads((source/'metadata.json').read_text())
    metadata.update(max_seq_len=maximum+1,total_length=totals['kept_input_tokens'],
        source_rows=totals['kept_rows'],unfiltered_source_rows=n,training_ready=False,
        qualification_required=True,length_bucket_upper_bounds=dict(histogram),
        max_input_tokens=max_input_tokens,selection_source=str(source.resolve()))
    (stage/'metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
    report={'source':str(source.resolve()),'max_input_tokens':max_input_tokens,
        'criterion':'inst_len + resp_len - 1 <= max_input_tokens; includes supervised EOS',
        'policy':'drop whole overlength examples; never truncate; retain order and multiplicities',
        'counts':dict(totals),'by_source_category':{k:dict(v) for k,v in categories.items()}}
    (stage/'length-selection.json').write_text(json.dumps(report,indent=2)+'\n')
    del outputs,provenance
    stage.rename(destination)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True)
    p.add_argument('--destination',type=Path,required=True);p.add_argument('--max-input-tokens',type=int,default=32768)
    a=p.parse_args();print(json.dumps(select(a.source,a.destination,a.max_input_tokens),indent=2))
