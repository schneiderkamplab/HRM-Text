"""Validate artifact edges, not merely whether a directory happens to exist.

Validation is read-only. Imports/edits check new or changed contracts and their
publication descendants so legacy defects do not strand ongoing training.
A full audit checks every contract. Paths resolve aliases but never search for
an arbitrary older checkpoint as a substitute for the declared producer.
"""
from pathlib import Path
from .model import Action as A

PAIR={A.EXPORT_DFM_RESULTS:{A.EVAL_DFM,A.EVAL_DFM_IFEVAL},
      A.MERGE_EUROEVAL:{A.EVAL_EUROEVAL,A.EVAL_EUROEVAL_BATCHED_IFEVAL}}
SHARD={A.MERGE_DFM:{A.EVAL_DFM,A.EXPORT_DFM_RESULTS},
       A.MERGE_IFEVAL:{A.EVAL_DFM_IFEVAL,A.EXPORT_DFM_RESULTS},
       A.MERGE_STANDARD:{A.EVAL_STANDARD}}
PUBLICATION=set(PAIR)|set(SHARD)|{A.AVERAGE}
ROOT_KEYS=('log_root','dfm_log_root','euroeval_log_root','additional_standard_roots',
           'additional_dfm_roots','additional_euroeval_roots')
CONTRACT_KEYS=(*ROOT_KEYS,'ckpt_path','ckpt_tag','shards','euroeval_inference_action','checkpoint_publication_manifest')


def signature(job):
    return (job.action,job.name,job.shard,job.shards,job.deps,job.log_dir,
            {k:job.metadata.get(k) for k in CONTRACT_KEYS})


def changed_contracts(before,after):
    old={j.job_id:j for j in before}
    return {j.job_id for j in after if j.job_id not in old or signature(j)!=signature(old[j.job_id])}


def check_artifact_flow(jobs, root, changed_ids=None):
    jobs=list(jobs);by_id={j.job_id:j for j in jobs};root=Path(root)
    cache={}
    def path(value):
        key=str(value)
        if key not in cache:cache[key]=(root/key).resolve()
        return cache[key]
    def identity(j):
        m=j.metadata
        return (path(m['ckpt_path']),str(m['ckpt_tag'])) if m.get('ckpt_path') and m.get('ckpt_tag') else None
    def output(j):
        m=j.metadata
        if j.action==A.MERGE_DFM and m.get('dfm_log_root'):return 'dfm',path(Path(m['dfm_log_root'])/j.name/'merged_metrics.json')
        if j.action==A.MERGE_IFEVAL and m.get('dfm_log_root'):return 'dfm',path(Path(m['dfm_log_root'])/'merged_ifeval_da_metrics.json')
        if j.action==A.MERGE_STANDARD and m.get('log_root'):return 'standard',path(Path(m['log_root'])/'standard_shards'/j.name/'merged_metrics.json')
        if j.action in {A.MERGE_EUROEVAL,A.EVAL_EUROEVAL,A.EVAL_EUROEVAL_BATCHED_IFEVAL} and j.log_dir:return 'euroeval',path(Path(j.log_dir)/'merged_metrics.json')
        return None
    selected=set(by_id) if changed_ids is None else set(changed_ids)
    children={}
    for j in jobs:
        if j.action in PUBLICATION:
            for dep in j.deps:children.setdefault(dep,[]).append(j.job_id)
    queue=list(selected)
    while queue:
        for child in children.get(queue.pop(),[]):
            if child not in selected:selected.add(child);queue.append(child)
    errors=[]
    def error(j,message):errors.append(f'{j.job_id}: artifact flow: {message}')
    # Include metric outputs: checking only inference/export directories misses
    # copied aggregation roots pointing into another experiment.
    owners={}
    for j in jobs:
        ident=identity(j);out=output(j)
        if ident is None or out is None:continue
        old=owners.setdefault(out,j)
        if identity(old)!=ident and (j.job_id in selected or old.job_id in selected):
            error(j,f'metric output collides with {old.job_id}: {out[1]}')
    for j in jobs:
        if j.job_id not in selected or identity(j) is None or j.action not in PUBLICATION:continue
        m=j.metadata
        deps=[by_id[d] for d in j.deps if d in by_id]
        allowed=PAIR.get(j.action) or SHARD.get(j.action)
        if allowed:
            sources=[d for d in deps if d.action in allowed]
            if not sources:error(j,'no declared artifact producer dependency');continue
            for source in sources:
                if identity(source)!=identity(j):error(j,f'checkpoint identity differs from producer {source.job_id}')
                if source.name!=j.name:error(j,f'task differs from producer {source.job_id}')
            if j.action in PAIR:
                if len(sources)!=1:error(j,'expected exactly one inference producer')
                for source in sources:
                    if not j.log_dir or not source.log_dir or path(j.log_dir)!=path(source.log_dir):
                        error(j,f'reads {j.log_dir!r}, but producer {source.job_id} writes {source.log_dir!r}')
            else:
                count=m.get('shards')
                if not isinstance(count,int) or count<1:error(j,'missing positive shard count');continue
                if sorted(d.shard for d in sources if d.shard is not None)!=list(range(count)) or len(sources)!=count:
                    error(j,f'expected exactly shards 0..{count-1} from declared producers')
                for source in sources:
                    if j.action==A.MERGE_STANDARD:
                        expected=Path(m.get('log_root',''))/'standard_shards'/j.name
                    elif j.action==A.MERGE_IFEVAL:
                        expected=Path(m.get('dfm_log_root',''))/f'ifeval_shard_{source.shard}'/str(m['ckpt_tag'])
                    else:
                        expected=Path(m.get('dfm_log_root',''))/j.name/f'shard_{source.shard}_of_{count}'/str(m['ckpt_tag'])
                    if not source.log_dir or path(expected)!=path(source.log_dir):
                        error(j,f'expects {expected}, but producer {source.job_id} writes {source.log_dir!r}')
        elif j.action==A.AVERAGE:
            if m.get('checkpoint_publication_manifest'):
                import json
                from .checkpoint_publication import metric_artifact
                try:
                    manifest=json.loads(path(m['checkpoint_publication_manifest']).read_text())
                    if (path(manifest['ckpt_path']),manifest['ckpt_tag'])!=identity(j):
                        error(j,'publication manifest checkpoint differs')
                    for entry in manifest['inputs']:
                        source=by_id.get(entry['job_id'])
                        if source is None or source.job_id not in j.deps:
                            error(j,'publication input is not a declared dependency');continue
                        expected=metric_artifact(source)
                        if identity(source)!=identity(j) or expected is None or path(expected)!=path(entry['path']):
                            error(j,f'publication input differs from producer {source.job_id}')
                except (OSError,ValueError,KeyError) as exc:
                    error(j,f'invalid publication manifest: {exc}')
                continue
            # Walk chained averages, stopping at metric producers; do not walk
            # training/export gates into unrelated earlier checkpoints.
            stack=deps[:];seen=set();providers=[]
            while stack:
                source=stack.pop()
                if source.job_id in seen:continue
                seen.add(source.job_id)
                out=output(source)
                if out:providers.append((source,out))
                elif source.action==A.AVERAGE:stack.extend(by_id[d] for d in source.deps if d in by_id)
            for source,(suite,artifact) in providers:
                if identity(source)!=identity(j):error(j,f'checkpoint identity differs from metric producer {source.job_id}')
                key={'standard':'log_root','dfm':'dfm_log_root','euroeval':'euroeval_log_root'}[suite]
                roots=list(m.get(f'additional_{suite}_roots',[]))
                if m.get(key):roots.append(str(Path(m[key])/str(m['ckpt_tag'])) if suite=='euroeval' else m[key])
                if not any(artifact.is_relative_to(path(p)) for p in roots):
                    error(j,f'{suite} roots do not contain contributing metric {artifact} from {source.job_id}')
    return errors


def require_artifact_flow(jobs,root,changed_ids=None):
    errors=check_artifact_flow(jobs,root,changed_ids)
    if errors:raise ValueError('\n'.join(errors[:20]))


def main():
    import argparse,json
    from .store import SQLiteJobStore
    p=argparse.ArgumentParser(description='Read-only producer/consumer artifact audit; no GPU claims or plan mutations')
    p.add_argument('--database',type=Path,required=True);p.add_argument('--root',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    jobs=SQLiteJobStore(args.database).load_jobs();errors=check_artifact_flow(jobs,args.root)
    by_id={j.job_id:j for j in jobs};counts={}
    for error in errors:
        job=by_id[error.split(': artifact flow:',1)[0]];key=f'{job.status.value}/{job.action.value}'
        counts[key]=counts.get(key,0)+1
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(dict(database=str(args.database),root=str(args.root),jobs=len(jobs),
        errors=errors,counts=counts),indent=2)+'\n')
    print(json.dumps(dict(jobs=len(jobs),errors=len(errors),counts=counts,report=str(args.output))))
    return bool(errors)


if __name__=='__main__':raise SystemExit(main())
