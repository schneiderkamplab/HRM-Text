"""Prepare a fresh sqrt-auto H3L5 arm without touching running claims."""
import argparse,copy,hashlib,json,os,re,shlex,sqlite3,subprocess,sys
from pathlib import Path
import yaml
ROOT=Path.cwd();sys.path.insert(0,str(ROOT))
from eval_scheduler.model import Action as A,JobStatus,write_plan
from eval_scheduler.store import SQLiteJobStore,_job,_definition,_validate_graph
from eval_scheduler.progress_policy import normalize_jobs
from eval_scheduler.preflight import check_job,check_artifact_isolation,check_dfm_task_sources
from eval_scheduler.artifact_flow import check_artifact_flow


def replace(value,pairs):
    if isinstance(value,str):
        mapping=dict(pairs)
        pattern='|'.join(re.escape(k) for k in sorted(mapping,key=len,reverse=True))
        return re.sub(pattern,lambda m:mapping[m.group(0)],value) if pattern else value
    if isinstance(value,list):return [replace(x,pairs) for x in value]
    if isinstance(value,dict):return {k:replace(v,pairs) for k,v in value.items()}
    return value


def digest(rows):
    h=hashlib.sha256()
    for j,d in rows:h.update(j.encode()+b'\0'+d.encode()+b'\n')
    return h.hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--node',choices=['dfm','mimir'],required=True);args=ap.parse_args();remote=args.node=='mimir'
    assert not remote
    name='dfm-concat-sqrt-20261127'
    out=ROOT/'logs/repairs'/name;out.mkdir(parents=True,exist_ok=True)
    source_prefix='bresidual-dfm15daen' if remote else 'bxattn-dfm15daen'
    prefix='bconcat-sqrt-dfm15daen'
    run='B-dfm15-daen-concat-H3L5-BP18-lrauto-sqrt-bpwarmup-3epochs'
    train=ROOT/'logs/training'/run;ckpt=ROOT/'checkpoints/hrm'/run
    for p in [train/'control',ckpt]:p.mkdir(parents=True,exist_ok=True)
    assert not any(ckpt.iterdir())
    dbpath=Path('/var/tmp/node2-b-dfm11/jobs.sqlite' if remote else '/var/tmp/dfm11-architecture-comparison/jobs.sqlite')
    plan=ROOT/'logs/scheduler'/('node2_b_dfm11_20261118' if remote else 'dfm11_architecture_comparison_20261110')
    py='/home/ucloud/miniforge3/envs/'+('hrm-node2' if remote else 'hrm')+'/bin/python'
    store=SQLiteJobStore(dbpath)
    with store._transaction() as db:
        fingerprint=digest(db.execute('select job_id,definition from jobs order by job_id'));old=list(map(_job,store._rows(db)))
    assert not any(j.job_id.startswith(prefix+'-') for j in old)
    active=[j for j in old if j.action==A.TRAIN_UNTIL_STEP and j.status=='running'];assert len(active)==1
    predecessor=active[0]
    config_path=out/'matched-baseline.yaml'
    cfg=yaml.safe_load(config_path.read_text().replace('/work/mimir/HRM-Text','/work/dfm/HRM-Text'))
    cfg.update(run_name=run,wandb_run_id=run,checkpoint_path=str(ckpt),suspend_control_dir=str(train/'control'))
    cfg['arch']['recurrent_concat_attention']=True
    for k in ['resume_checkpoint_path','resume_checkpoint_tag','resume_epoch','resume_step','resume_batch_in_epoch']:cfg[k]=None
    assert cfg['arch']['target_head_only'] and cfg['gradient_accumulation_steps']==1
    (out/'training.yaml').write_text(yaml.safe_dump(cfg,sort_keys=False))
    env={**os.environ,'PYTHONPATH':str(out/'code')+':'+str(ROOT),'PATH':str(Path(py).parent)+':'+os.environ['PATH']}
    command=[str(Path(py).parent/'torchrun'),'--standalone','--nproc_per_node=8',str(out/'code/pretrain.py'),'--config-path',str(out),'--config-name','training']
    resolved=subprocess.check_output([py,str(out/'code/pretrain.py'),*command[4:],'--cfg','job','--resolve'],env=env)
    (out/'resolved-config.yaml').write_bytes(resolved);(train/'resolved-config.yaml').write_bytes(resolved)
    serving=out/'serving'
    overlay=':'.join(str(serving/p) for p in ['deps','transformers/src','vllm'])
    export=out/'export-python';export.write_text('#!/bin/sh\nexport PYTHONPATH="'+str(out/'code')+':'+str(ROOT)+':'+overlay+':${PYTHONPATH:-}"\nif [ "$1" = "conversion/convert_to_hf.py" ]; then\n shift\n exec '+py+' '+str(out/'code/conversion/convert_to_hf.py')+' "$@"\nfi\nexec '+py+' "$@"\n');export.chmod(0o755)
    servingpy=out/'serving-python';servingpy.write_text('#!/bin/sh\nexport PYTHONPATH="'+overlay+':'+str(ROOT)+':${PYTHONPATH:-}"\nexec '+py+' "$@"\n');servingpy.chmod(0o755)
    settings=json.loads(Path(predecessor.metadata['cooperative_training']['launcher_settings']).read_text());(train/'launcher-settings.json').write_text(json.dumps(settings,indent=2))
    source=source_prefix+'-step_50000';template=[j for j in old if j.job_id.startswith(source+'-')];assert len(template)==2204
    base=next(j for j in template if j.action==A.TRAIN_UNTIL_STEP);oldrun=base.metadata['wandb_run_id']
    meta=json.loads((Path(cfg['data']['path'])/'metadata.json').read_text());total=cfg['epochs']*(meta['total_length']//cfg['global_batch_size']);steps=cfg['suspend_after_steps']
    previous=tuple(j.job_id for j in old if j.job_id.startswith('bxattn-sqrt-fullbp-dfm15daen-step_100000-') and (j.action.value.startswith('eval_') or j.action in {A.WAIT_CHECKPOINT,A.EXPORT_HF}))
    assert len(previous)==1047
    additions=[]
    diagnostic=out/'diagnostics';diagnostic.mkdir(exist_ok=True)
    launch_env=[f'PYTHONPATH={out / "code"}:{ROOT}',f'HRM_CHECKPOINT_DIAGNOSTICS={diagnostic}','NCCL_DEBUG=INFO','NCCL_DEBUG_SUBSYS=INIT,ENV,NET,COLL',f'NCCL_DEBUG_FILE={diagnostic}/nccl.%h.%p.log','TORCH_FR_BUFFER_SIZE=8192','TORCH_NCCL_DUMP_ON_TIMEOUT=1',f'TORCH_NCCL_DEBUG_INFO_TEMP_FILE={diagnostic}/torch-nccl-']
    for step in [*steps,total]:
        final=step==total;tag='epoch_3' if final else f'step_{step}';newprefix=prefix+'-'+tag
        pairs=[(source,newprefix),(source_prefix,prefix),(oldrun,run),(base.metadata['ckpt_path'],str(ckpt)),('step_50000',tag)]
        artifact=ROOT/'exports'/run/tag;artifact.mkdir(parents=True,exist_ok=True)
        for j in template:
            md=replace(copy.deepcopy(j.metadata),pairs);jid=replace(j.job_id,pairs);deps=tuple(replace(d,pairs) for d in j.deps)
            # Give every artifact suite an isolated run root, independent of legacy aliases.
            log=replace(j.log_dir,pairs)
            for key in ['dfm_log_root','log_root','euroeval_log_root']:
                if key in md:
                    previous_root=md[key];newroot=str(out/'evals'/tag/key)
                    log=log.replace(previous_root,newroot);md=replace(md,[(previous_root,newroot)])
                    doubled=str(ROOT)+'/'+str(ROOT)+'/'
                    log=log.replace(doubled,str(ROOT)+'/');md=replace(md,[(doubled,str(ROOT)+'/')])
            if log==j.log_dir:log=str(out/'evals'/tag/'rows'/jid)
            md.update(ckpt_path=str(ckpt),ckpt_tag=tag,checkpoint_tag=tag,eval_step=step,eval_epoch=3.0 if final else step/(total/3),xl_boundary=step,model_prefix=prefix,wandb_run_id=run,wandb_run_name=run,plan_dir=str(plan),user_training_pause=False,vllm_python=str(servingpy))
            for k in ['resume_from_tag','resume_ckpt_path','completion_checkpoint_tag','transformer_final_epoch','evaluation_window']:md.pop(k,None)
            if j.action==A.TRAIN_UNTIL_STEP:
                md.update(stop_after_step=step,workdir=str(out/'code'));co=md['cooperative_training'];co.update(command=launch_env+command,control_root=str(train/'control'),launcher_settings=str(train/'launcher-settings.json'),allowed_existing_peer_identities=[],scheduled_disk_resume=True,final_boundary=final)
                co.pop('disk_handoff_from',None);co.pop('finalize_command',None)
                if step==steps[0]:
                    co['disk_handoff_from']={'control_root':predecessor.metadata['cooperative_training']['control_root'],'step':100000}
                    co['command']=launch_env+[py,str(ROOT/'scripts/launch_qualified_concat.py'),'--config',str(out/'training.yaml'),'--output',str(out/'qualification'),'--',*command]
                if final:md['completion_checkpoint_tag']='epoch_3';co['finalize_command']=[py,str(ROOT/'scripts/finalize_transformer48_epoch.py'),str(dbpath),str(ckpt),'3']
                if step!=steps[0]:md.update(resume_from_tag=f'step_{steps[-1] if final else step-50000}',resume_ckpt_path=str(ckpt))
                deps=previous;log=str(out/'runs'/jid)
                for k in ['hf_export_dir','hrm_hf_export_dir','standard_hf_export_dir']:md.pop(k,None)
            else:
                for k in ['hf_export_dir','hrm_hf_export_dir','standard_hf_export_dir']:md[k]=str(artifact)
                if final:md['transformer_final_epoch']=True
            if j.action==A.EXPORT_HF:md['python_bin']=str(export)
            additions.append(j.with_updates(job_id=jid,metadata=md,deps=deps,deps_mode='terminal' if j.action==A.TRAIN_UNTIL_STEP else j.deps_mode,status=JobStatus.PENDING,attempt=0,log_dir=log))
        previous=tuple(j.job_id for j in additions if j.job_id.startswith(newprefix+'-') and (j.action.value.startswith('eval_') or j.action in {A.WAIT_CHECKPOINT,A.EXPORT_HF}))
        assert len(previous)>1000, (newprefix, 'Missing GPU evaluation gate')
    # Reconcile readers to writers after isolating roots.
    from flow_helper import fix_flow
    additions=fix_flow(additions)
    sandwich=next(j for j in old if j.job_id=='sandwich-delayed-dfm11-step_50000-train')
    assert sandwich.status==JobStatus.PENDING
    candidate=normalize_jobs([sandwich.with_updates(deps=previous,deps_mode='terminal') if j.job_id==sandwich.job_id else j for j in old]+additions)
    byid={j.job_id:j for j in candidate};additions=[byid[j.job_id] for j in additions]
    print('built',len(additions),'validating',flush=True)
    _validate_graph(candidate)
    errors={};cache={}
    for j in additions:
        issues=check_job(j,ROOT);key=(j.action,j.name,json.dumps({k:v for k,v in j.metadata.items() if any(t in k for t in ['config','manifest','task'])},sort_keys=True))
        if key not in cache:cache[key]=check_dfm_task_sources(j,ROOT)
        issues+=cache[key]
        if issues:errors[j.job_id]=issues
    collisions=check_artifact_isolation(candidate,ROOT);flow=check_artifact_flow(candidate,ROOT,{j.job_id for j in additions}|{sandwich.job_id})
    report=dict(rows=len(additions),boundaries=len(steps)+1,run=run,prefix=prefix,predecessor=predecessor.job_id,predecessor_definition=_definition(predecessor),final_gpu_gate=previous,original_definitions_sha256=fingerprint,config_sha256=hashlib.sha256((out/'training.yaml').read_bytes()).hexdigest(),database=str(dbpath),plan=str(plan),control_root=str(train/'control'),checkpoint_root=str(ckpt),errors=errors,collisions=collisions,artifact_flow=flow)
    (out/'sandwich-after.json').write_text(json.dumps(byid[sandwich.job_id].to_row()))
    (out/'preflight.json').write_text(json.dumps(report,indent=2))
    assert not errors and not collisions and not flow
    write_plan(out/'additions.tsv',additions)
    print(json.dumps({k:len(v) if isinstance(v,(dict,list,tuple)) else v for k,v in report.items() if k not in ['predecessor_definition','final_gpu_gate']}),flush=True)


if __name__=='__main__':main()
