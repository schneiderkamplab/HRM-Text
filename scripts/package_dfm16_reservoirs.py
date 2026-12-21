"""Export reviewed DFM16 targets from the same backing indices used by the sampler."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import re

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from dfm12.io import atomic, digest, file_hash, load, rows, write_json
from scripts.prepare_dfm16_reviewed_release import BASE, RELEASE

EXPORT = Path('exports_dfm16').resolve()
STAGE = RELEASE/'package-staging'
SUMMARY = BASE/'prepared-overlap/novel-summary.json'
SCHEMA = pa.schema([(k,pa.string()) for k in ('id','language','task','messages_json','tools_json','provenance_json','audit_json')]+[('target_message_index',pa.int32()),('native_tokens',pa.int64()),('enable_thinking',pa.bool_())])


def slug(value):
    return re.sub('[^a-z0-9]+','-',value.lower()).strip('-')


def public(key,lang,task,messages,tools,prov,audit,target,n,thinking=False):
    return dict(id=key,language=lang,task=task,messages_json=json.dumps(messages,ensure_ascii=False),tools_json=json.dumps(tools,ensure_ascii=False),provenance_json=json.dumps(prov,ensure_ascii=False),audit_json=json.dumps(audit,ensure_ascii=False),target_message_index=target,native_tokens=n,enable_thinking=thinking)


def write_part(name,index,records):
    d=STAGE/name
    filename=f'data/train-{index:05}.parquet'
    path=d/filename; path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.parquet.tmp')
    buffer=[];n=tokens=0;langs=Counter()
    with pq.ParquetWriter(tmp,SCHEMA,compression='zstd') as w:
        for record in records:
            buffer.append(record)
            langs[record['language']]+=1
            n+=1;tokens+=record['native_tokens']
            if len(buffer)==1000:
                w.write_table(pa.Table.from_pylist(buffer,schema=SCHEMA));buffer.clear()
        if buffer:w.write_table(pa.Table.from_pylist(buffer,schema=SCHEMA))
    tmp.replace(path)
    assert pq.ParquetFile(path).metadata.num_rows==n
    return dict(file=filename,sha256=file_hash(path),rows=n,tokens=tokens,languages=dict(langs))


def finish(name,parts,origins,selection):
    d=STAGE/name
    parts=sorted(parts,key=lambda x:x['file'])
    assert len({p['file'] for p in parts})==len(parts)
    final=EXPORT/name
    record=dict(name=name,hf_repo_id='schneiderkamplab/'+name,rows=sum(p['rows'] for p in parts),tokens=sum(p['tokens'] for p in parts),files=parts,origins=sorted(origins),selection=selection,repeat=1)
    if final.exists():
        if load(final/'metadata/manifest.json')!=record:raise ValueError(f'Existing package differs: {name}')
        return record
    assert {p.relative_to(d).as_posix() for p in (d/'data').glob('*.parquet')}=={part['file'] for part in parts}
    write_json(d/'metadata/manifest.json',record)
    with atomic(d/'README.md') as f:
        f.write('---\nlicense: other\nlicense_name: upstream-source-and-model-conditions\nconfigs:\n- config_name: default\n  data_files:\n  - split: train\n    path: data/*.parquet\n---\n\n# '+name+'\n\n')
        f.write(f'This DFM16 package contains {record["rows"]:,} selected assistant targets. '+selection+'\n\n')
        f.write('Decode the four nested JSON columns before use. Preserve the message history and tool definitions, supervise target_message_index, and use the per-row enable_thinking flag with the full Mimir v1.8 tokenizer and chat template. The metadata manifest records per-shard SHA-256 digests, row counts, native token counts and upstream sources.\n\n')
        f.write('## Sources and terms\n\nUpstream attribution and audit lineage are in provenance_json and audit_json. Source licenses and applicable model terms apply.\n\n')
        for src in sorted(origins):f.write('- '+src+'\n')
    EXPORT.mkdir(exist_ok=True)
    d.rename(final)
    return record


def bulk_job(job):
    repo,index,part=job
    old=Path(part['original_path']);new=Path(part['path'])
    mode=old.parent.name
    name='dfm16-'+slug(repo)+'-'+mode+'-r1'
    source=old.parents[2]/'input'/mode/old.name
    if not source.is_file():raise FileNotFoundError(source)
    receipt=RELEASE/'bulk-parts'/name/f'{index:05}.json'
    if receipt.is_file():
        saved=load(receipt);p=saved['file']
        path=next((x/name/p['file'] for x in (EXPORT,STAGE) if (x/name/p['file']).is_file()),None)
        assert path and file_hash(path)==p['sha256']
        return name,p,repo
    arrays=lambda d,k:np.load(d/(k+'.npy'),mmap_mode='r')
    original=arrays(old,'inst_start');selected=arrays(new,'inst_start')
    pos=np.searchsorted(original,selected)
    assert len(pos)==part['rows'] and np.array_equal(original[pos],selected) and len(np.unique(pos))==len(pos)
    for k in ('inst_len','resp_start','resp_len'): assert np.array_equal(arrays(old,k)[pos],arrays(new,k))
    lengths=arrays(new,'inst_len').astype('int64')+arrays(new,'resp_len')
    take=dict(zip(pos.tolist(),lengths.tolist()))
    prepared=old.parents[2]/'prepared.json'
    audit=dict(accepted=True,source_preparation_sha256=file_hash(prepared),selection=part['path'].split('/prepared-overlap/')[-1],original_shard=old.name)
    def generate():
        ordinal=0
        for row in rows(source):
            msgs=row['messages']
            targets=[row['target_message_index']] if 'target_message_index' in row else [i for i,m in enumerate(msgs) if m['role']=='assistant' and (str(m.get('content') or '').strip() or m.get('tool_calls'))]
            for i in targets:
                if ordinal in take:
                    identity=row.get('audit_id') or row['id']
                    yield public(digest([identity,i]),row['language'],row.get('task','instruction'),msgs[:i+1],row.get('tools',[]),row['provenance'],dict(audit,audit_id=identity),i,take[ordinal],mode=='thinking')
                ordinal+=1
        assert ordinal==len(original),(source,ordinal,len(original))
    p=write_part(name,index,generate())
    assert p['rows']==len(pos) and p['tokens']==sum(take.values())
    write_json(receipt,dict(source=str(source),file=p))
    return name,p,repo


def main():
    summary=load(SUMMARY)
    jobs=[(s['repo_id'],i,p) for s in summary['sources'] for i,p in enumerate(s['parts'])]
    groups={}
    with ProcessPoolExecutor(32) as pool:
        for name,p,repo in pool.map(bulk_job,jobs,chunksize=1):
            groups.setdefault((name,repo),[]).append(p)
    packages=[finish(n,parts,[repo],'Historical audit accepts were filtered using the retained native target indices after cross-addition and inherited exact overlap checks.') for (n,repo),parts in sorted(groups.items())]
    assert sum(p['rows'] for p in packages)==summary['rows']
    assert sum(p['tokens'] for p in packages)==summary['tokens']
    write_json(RELEASE/'reservoir-packages.json',dict(packages=packages,selection_sha256=file_hash(SUMMARY)))


if __name__=='__main__':main()
