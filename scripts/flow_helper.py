import copy
from pathlib import Path
from eval_scheduler.model import Action as A
def fix_flow(block):
    """Derive readers from declared writers, preserving task/family boundaries."""
    byid={j.job_id:j for j in block};revised=[]
    for j in block:
        md=copy.deepcopy(j.metadata);log=j.log_dir
        if j.action in {A.EXPORT_DFM_RESULTS,A.MERGE_EUROEVAL}:
            allowed={A.EVAL_DFM,A.EVAL_DFM_IFEVAL} if j.action==A.EXPORT_DFM_RESULTS else {A.EVAL_EUROEVAL,A.EVAL_EUROEVAL_BATCHED_IFEVAL}
            sources=[byid[d] for d in j.deps if d in byid and byid[d].action in allowed]
            assert len(sources)==1,(j.job_id,len(sources));log=sources[0].log_dir
        revised.append(j.with_updates(metadata=md,log_dir=log))
    byid={j.job_id:j for j in revised};result=[]
    for j in revised:
        md=copy.deepcopy(j.metadata)
        if j.action==A.AVERAGE:
            stack=list(j.deps);seen=set();roots={'standard':set(),'dfm':set(),'euroeval':set()}
            while stack:
                dep=stack.pop()
                if dep in seen or dep not in byid:continue
                seen.add(dep);p=byid[dep]
                if p.action==A.AVERAGE:stack.extend(p.deps)
                elif p.action in {A.MERGE_DFM,A.MERGE_IFEVAL}:roots['dfm'].add(p.metadata['dfm_log_root'])
                elif p.action==A.MERGE_STANDARD:roots['standard'].add(p.metadata['log_root'])
                elif p.action in {A.MERGE_EUROEVAL,A.EVAL_EUROEVAL,A.EVAL_EUROEVAL_BATCHED_IFEVAL}:roots['euroeval'].add(str(Path(p.log_dir).parent))
            for suite,values in roots.items():md[f'additional_{suite}_roots']=sorted(values)
        result.append(j.with_updates(metadata=md))
    return result
