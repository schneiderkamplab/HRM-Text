"""Prepare the three-epoch DFM15-daen H3L5/BP18 experiment without GPU work."""
import copy, hashlib, json, os, shlex, sqlite3, subprocess, sys
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from eval_scheduler.model import Action as A,JobStatus,write_plan
from eval_scheduler.store import SQLiteJobStore,_validate_graph,_definition,_job
from eval_scheduler.progress_policy import normalize_jobs
from eval_scheduler.preflight import check_job,check_dfm_task_sources,check_artifact_isolation
from eval_scheduler.artifact_flow import check_artifact_flow
from scripts.prepare_transformer48_eval_plan import replace
DB=Path('/var/tmp/dfm11-architecture-comparison/jobs.sqlite')
PLAN=ROOT/'logs/scheduler/dfm11_architecture_comparison_20261110'
OUT=PLAN/'dfm15-daen-cross-20261124'
RUN='B-dfm15-daen-cross-H3L5-BP18-lrauto-bpwarmup-3epochs'
PREFIX='bxattn-dfm15daen'
TRAIN=ROOT/'logs/training'/RUN
CKPT=ROOT/'checkpoints/hrm'/RUN
TOKENIZER=ROOT/'data_io/trained_tokenizers/mimir_mini_dfm15_daen'
SERVING=ROOT/'logs/deployment/dfm15-daen-cross-20261124/python-bin'
PYTHON='/home/ucloud/miniforge3/envs/hrm/bin/python'

def definitions_digest(rows):
    h=hashlib.sha256()
    for jid,definition in rows:
        h.update(jid.encode());h.update(b'\0');h.update(definition.encode());h.update(b'\n')
    return h.hexdigest()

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

def prepare():
    OUT.mkdir(parents=True,exist_ok=True);TRAIN.mkdir(parents=True,exist_ok=True);CKPT.mkdir(parents=True,exist_ok=True)
    assert not any(CKPT.iterdir()),'Fresh experiment checkpoint directory is not empty'
    data=ROOT/'data/sampled_dfm15_daen';meta=json.loads((data/'metadata.json').read_text())
    assert meta['tokenizer_info']['vocab_size']==65536
    assert Path(meta['tokenizer_info']['tokenizer_path']).resolve()==TOKENIZER/'tokenizer.json'
    total=3*(meta['total_length']//262144)
    validation=json.loads((ROOT/'logs/data/dfm15-daen-three-epochs-20261124/validation.json').read_text())
    assert validation['status']=='passed'
    # Shifted tokens give a conservative lower bound on updates. Avoid an
    # unreachable suspension near natural exhaustion without shortening training.
    minimum_updates=sum((e['stored_sampled_tokens']-e['rows'])//262144-1 for e in validation['epochs'])
    steps=list(range(50000,minimum_updates,50000))
    store=SQLiteJobStore(DB)
    with store._transaction() as db:
        snapshot=definitions_digest(db.execute('SELECT job_id,definition FROM jobs ORDER BY job_id'))
        original={j.job_id:j for j in map(_job,store._rows(db))}
    successor=original['tprefix-e2-dfm11-step_400000-train']
    assert successor.status==JobStatus.PENDING
    assert all(d.startswith('sandwich-e2-dfm11-epoch_2-') for d in successor.deps)
    assert not any(k.startswith(PREFIX+'-') for k in original)
    config=yaml.safe_load((PLAN/'epoch2-comparison-20261119/bprefix-e2-dfm11.yaml').read_text())
    config.update(epochs=3,run_name=RUN,wandb_run_id=RUN,checkpoint_path=str(CKPT),suspend_control_dir=str(TRAIN/'control'),
        suspend_after_steps=steps,training_total_steps=None,stop_after_step=None,max_steps=None,lr_auto=True,lr_warmup_steps=5000)
    for k in config:
        if k.startswith('resume_'):config[k]=False if isinstance(config[k],bool) else None
    config['data']=dict(path=str(data),target_only=True)
    config['arch'].update(H_cycles=3,L_cycles=5,bp_min_steps=2,bp_max_steps=18,bp_warmup_ratio=50000/total,recurrent_cross_attention=True)
    (OUT/'training.yaml').write_text(yaml.safe_dump(config,sort_keys=False))
    command=['/home/ucloud/miniforge3/envs/hrm/bin/torchrun','--standalone','--nproc_per_node=8','pretrain.py','--config-path',str(OUT),'--config-name','training']
    resolved=subprocess.check_output([PYTHON,'pretrain.py',*command[4:],'--cfg','job','--resolve'],cwd=ROOT,env={**os.environ,'PATH':str(Path(PYTHON).parent)+':'+os.environ['PATH']})
    (TRAIN/'resolved-config.yaml').write_bytes(resolved)
    source='bprefix-dfm11-step_50000';template=[j for j in original.values() if j.job_id.startswith(source+'-')]
    oldtrain=next(j for j in template if j.action==A.TRAIN_UNTIL_STEP)
    settings=json.loads(Path(oldtrain.metadata['cooperative_training']['launcher_settings']).read_text());settings['allow_existing_peers']=False
    (TRAIN/'launcher-settings.json').write_text(json.dumps(settings,indent=2)+'\n')
    additions=[];previous=successor.deps
    for step in [*steps,total]:
        final=step==total;tag='epoch_3' if final else f'step_{step}';prefix=PREFIX+'-'+tag
        pairs=[(source,prefix),(oldtrain.metadata['ckpt_path'],str(CKPT)),('B_dfm11_prefixlm_lrauto_bpwarmup',RUN),
               (oldtrain.metadata['wandb_run_id'],RUN),('step_50000',tag)]
        block=[];artifact=ROOT/'exports'/RUN/tag
        # Preflight can inspect the real tokenizer before the future checkpoint exists.
        artifact.mkdir(parents=True,exist_ok=True)
        import shutil
        for filename in ['tokenizer.json','tokenizer_config.json','special_tokens_map.json','chat_template.jinja']:
            src=TOKENIZER/filename
            if src.exists():shutil.copy2(src,artifact/filename)
        for j in template:
            md=replace(copy.deepcopy(j.metadata),pairs);jid=replace(j.job_id,pairs)
            deps=tuple(replace(d,pairs) for d in j.deps);log=replace(j.log_dir,pairs)
            md.update(ckpt_path=str(CKPT),ckpt_tag=tag,eval_step=step,eval_epoch=3.0 if final else step/(total/3),
                xl_boundary=step,model_prefix=PREFIX,wandb_run_id=RUN,wandb_run_name=RUN,plan_dir=str(PLAN),
                persistent_server_backend='vllm',standard_engine_backend='vllm',hrm_server_backend='vllm',vllm_python=str(SERVING),user_training_pause=False)
            for key in ['native_backend_reason','native_server_batch_size','resume_from_tag','resume_ckpt_path','completion_checkpoint_tag','transformer_final_epoch']:
                md.pop(key,None)
            extra=shlex.split(md.get('vllm_extra_args',''))
            if '--chat-template' in extra:
                extra[extra.index('--chat-template')+1]=str(TOKENIZER/'chat_template.jinja')
            else:
                extra.extend(['--chat-template',str(TOKENIZER/'chat_template.jinja')])
            if 'export_tokenizer_path' in md:md['export_tokenizer_path']=str(TOKENIZER)
            if '--max-cudagraph-capture-size' in extra:
                i=extra.index('--max-cudagraph-capture-size');del extra[i:i+2]
            for flag in ['--enforce-eager','--no-async-scheduling','--no-enable-prefix-caching','--no-enable-chunked-prefill']:
                if flag not in extra:extra.append(flag)
            md['vllm_extra_args']=shlex.join(extra)
            if j.action==A.TRAIN_UNTIL_STEP:
                md['stop_after_step']=step
                ctl=md['cooperative_training'];ctl.update(command=command,control_root=str(TRAIN/'control'),launcher_settings=str(TRAIN/'launcher-settings.json'),allowed_existing_peer_identities=[],scheduled_disk_resume=True,final_boundary=final)
                ctl.pop('disk_handoff_from',None);ctl.pop('finalize_command',None)
                if final:
                    md['completion_checkpoint_tag']='epoch_3'
                    ctl['finalize_command']=[PYTHON,str(ROOT/'scripts/finalize_transformer48_epoch.py'),str(DB),str(CKPT),'3']
                if step!=steps[0]:md.update(resume_from_tag=f'step_{steps[-1] if final else step-50000}',resume_ckpt_path=str(CKPT))
                deps=tuple(previous);log=str(OUT/'runs'/jid)
                for k in ['hf_export_dir','hrm_hf_export_dir','standard_hf_export_dir']:md.pop(k,None)
            else:
                for k in ['hf_export_dir','hrm_hf_export_dir','standard_hf_export_dir']:md[k]=str(artifact)
                if final:md['transformer_final_epoch']=True
            if j.action==A.EXPORT_HF:md.update(python_bin=str(SERVING),export_tokenizer_path=str(TOKENIZER))
            block.append(j.with_updates(job_id=jid,metadata=md,deps=deps,status=JobStatus.PENDING,attempt=0,log_dir=log))
        block=fix_flow(block);additions.extend(block)
        previous=tuple(j.job_id for j in block if j.action.value.startswith('eval_') or j.action in {A.WAIT_CHECKPOINT,A.EXPORT_HF})
    revised=successor.with_updates(deps=previous,deps_mode='terminal')
    candidate=normalize_jobs([j for k,j in original.items() if k!=successor.job_id]+additions+[revised]);_validate_graph(candidate)
    byid={j.job_id:j for j in candidate};additions=[byid[j.job_id] for j in additions];revised=byid[revised.job_id]
    for jid,j in original.items():
        if jid!=successor.job_id:assert _definition(byid[jid])==_definition(j),'Unrelated policy normalization: '+jid
    errors={};nested_cache={}
    for j in additions:
        issues=check_job(j,ROOT)
        # Nested task dependencies are shared unchanged across checkpoints.
        key=(j.action,j.name,json.dumps({k:v for k,v in j.metadata.items() if 'config' in k or 'manifest' in k or 'task' in k},sort_keys=True))
        if key not in nested_cache:nested_cache[key]=check_dfm_task_sources(j,ROOT)
        issues+=nested_cache[key]
        if issues:errors[j.job_id]=issues
    collisions=check_artifact_isolation(candidate,ROOT);flow=check_artifact_flow(candidate,ROOT,{j.job_id for j in additions})
    report=dict(rows=len(additions),boundaries=len(steps)+1,total_steps_estimate=total,epochs=3,predecessor='sandwich-e2-dfm11-epoch_2',successor=successor.job_id,
        original_definitions_sha256=snapshot,
        config_sha256=hashlib.sha256((OUT/'training.yaml').read_bytes()).hexdigest(),errors=errors,collisions=collisions,artifact_flow=flow)
    (OUT/'preflight.json').write_text(json.dumps(report,indent=2)+'\n')
    if not errors and not collisions and not flow:
        write_plan(OUT/'additions.tsv',additions);write_plan(OUT/'successor.tsv',[revised])
    print(json.dumps({k:(len(v) if isinstance(v,(list,dict)) else v) for k,v in report.items()}),flush=True)
    return report
if __name__=='__main__':prepare()
