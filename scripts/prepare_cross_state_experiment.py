"""Prepare a complete HF/vLLM B cross-state ablation; publication separate."""
import argparse,copy,hashlib,json,os,shlex,sqlite3,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from eval_scheduler.model import Job,JobStatus,Action,write_plan
from eval_scheduler.progress_policy import normalize_jobs
from eval_scheduler.store import _validate_graph
from eval_scheduler.preflight import check_job,check_artifact_isolation
from scripts.prepare_transformer48_eval_plan import replace

STEPS=[50000,100000,150000,200000,250000,300000,350000,393732]

def prepare(database,output,serving_python):
    if not serving_python.is_file():raise ValueError("Verified serving Python is required")
    output.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect('file:'+str(database)+'?mode=ro',uri=True) as db:
        rows=db.execute('select job_id,definition,status,attempt,log_dir,token from jobs order by position').fetchall()
    original={jid:Job.from_row(json.loads(raw)).with_updates(status=JobStatus(status),attempt=attempt,log_dir=log) for jid,raw,status,attempt,log,token in rows}
    successor=original['bcycles-dfm11-step_50000-train']
    if successor.status!=JobStatus.PENDING:raise ValueError('Insertion slot already started')
    if not any(d.startswith('bprefixfull-dfm11-epoch_1-') for d in successor.deps):raise ValueError('Next complete run insertion slot changed')
    if any(k.startswith('bxattn-dfm11-') for k in original):raise ValueError('Cross-state experiment already present')
    source='bprefixfull-dfm11';prefix='bxattn-dfm11';template=original[source+'-step_50000-train'];old=template.metadata;co=old['cooperative_training']
    out=ROOT/'logs/training/B_cross_state_prefix_target_dfm11';out.mkdir(parents=True,exist_ok=True)
    checkpoint=ROOT/'checkpoints/hrm/B-cross-state-prefixlm-lrauto-bpwarmup-targetonly-epoch1';checkpoint.mkdir(parents=True,exist_ok=True)
    if any(checkpoint.iterdir()):raise ValueError('New checkpoint namespace is not empty')
    run='B-cross-state-prefixlm-lrauto-bpwarmup-targetonly-epoch1'
    oldout=Path(co['control_root']).parent
    replacements=[(str(Path(old['ckpt_path'])),str(checkpoint)),(source,prefix),(old['wandb_run_id'],run),(str(oldout),str(out)),(oldout.name,out.name)]
    command=[x for x in co['command'] if not x.lstrip('+').startswith(('resume_','suspend_control_dir='))]
    values={'lr_auto':'true','arch.bp_min_steps':'2','arch.bp_max_steps':'8','arch.bp_warmup_ratio':str(50000/393732),
        'checkpoint_path':str(checkpoint),'run_name':run,'wandb_run_id':run,'suspend_after_steps':str(STEPS[:-1]).replace(' ',''),
        'stop_after_step':'null','training_total_steps':'null'}
    command=[x for x in command if x.split('=',1)[0].lstrip('+') not in values]
    command += [('++' if k=='arch.bp_min_steps' else '')+k+'='+v for k,v in values.items()]
    command+=['+arch.recurrent_cross_attention=true']
    settings=json.loads(Path(co['launcher_settings']).read_text());settings['allow_existing_peers']=False
    (out/'launcher-settings.json').write_text(json.dumps(settings,indent=2)+'\n')
    python=co['python'];i=command.index('pretrain.py')
    cfg=subprocess.check_output([python,'pretrain.py',*command[i+1:],'--cfg','job','--resolve'],cwd=ROOT,
        env={**os.environ,'PATH':str(Path(python).parent)+':'+os.environ['PATH']})
    (out/'resolved-config.yaml').write_bytes(cfg)
    import yaml
    config=yaml.safe_load(cfg)
    assert config['lr_auto'] and config['arch']['bp_max_steps']==8 and config['arch']['recurrent_cross_attention']
    assert config['arch']['hidden_size']==1024 and config['arch']['attn_type']=='prefixlm' and config['data']['target_only']
    additions=[];previous=successor.deps;tokenizer_targets={}
    for step in STEPS:
        tag='epoch_1' if step==393732 else f'step_{step}'
        block=[j for j in original.values() if j.job_id.startswith(source+'-'+tag+'-')]
        if not block:raise ValueError('Missing source evaluation boundary '+tag)
        source_export=next(j.metadata for j in block if j.action==Action.EXPORT_HF)
        current=[]
        for job in block:
            md=replace(copy.deepcopy(job.metadata),replacements);jid=replace(job.job_id,replacements);deps=tuple(replace(d,replacements) for d in job.deps)
            md.update(persistent_server_backend='vllm',
                standard_engine_backend='vllm',hrm_server_backend='vllm',user_training_pause=False)
            md.pop('native_backend_reason',None)
            md.pop('native_server_batch_size',None)
            artifact=ROOT/'exports'/run/tag
            if job.action!=Action.TRAIN_UNTIL_STEP:
                for key in ['hf_export_dir','hrm_hf_export_dir','standard_hf_export_dir']:md[key]=str(artifact)
                tokenizer_targets[str(artifact)]=dict(source=source_export['standard_hf_export_dir'],checkpoint=str(checkpoint),tag=tag)
            else:
                for key in ['hf_export_dir','hrm_hf_export_dir','standard_hf_export_dir']:md.pop(key,None)
            # Queue only the qualified eager, single-token decoding path.
            extra=shlex.split(md.get('vllm_extra_args',''))
            if '--max-cudagraph-capture-size' in extra:
                index=extra.index('--max-cudagraph-capture-size');del extra[index:index+2]
            for flag in ['--enforce-eager','--no-async-scheduling','--no-enable-prefix-caching','--no-enable-chunked-prefill']:
                if flag not in extra:extra.append(flag)
            md['vllm_extra_args']=shlex.join(extra)
            md['vllm_python']=str(serving_python)
            if job.action==Action.EXPORT_HF:md['python_bin']=str(serving_python)
            action=job.action
            if action==Action.TRAIN_UNTIL_STEP:
                ctl=md['cooperative_training'];ctl.update(command=command,control_root=str(out/'control'),launcher_settings=str(out/'launcher-settings.json'),
                    allowed_existing_peer_identities=[],scheduled_disk_resume=True)
                ctl.pop('disk_handoff_from',None);ctl['final_boundary']=step==393732
                if step==50000:md.pop('resume_from_tag',None);md.pop('resume_ckpt_path',None)
                else:md.update(resume_from_tag=f'step_{350000 if step==393732 else step-50000}',resume_ckpt_path=str(checkpoint))
                if step==393732:ctl['finalize_command']=[python,str(ROOT/'scripts/finalize_transformer48_epoch.py'),str(database),str(checkpoint)]
                deps=tuple(previous)
            current.append(job.with_updates(job_id=jid,action=action,metadata=md,deps=deps,
                status=JobStatus.PENDING,attempt=0,log_dir=str(output/'runs'/jid)))
        additions+=current
        previous=tuple(j.job_id for j in current if j.action.startswith('eval_') or j.action in (Action.WAIT_CHECKPOINT,Action.EXPORT_HF))
    revised=successor.with_updates(deps=previous,deps_mode='terminal')
    candidates=normalize_jobs([j for k,j in original.items() if k!=successor.job_id]+additions+[revised])
    _validate_graph(candidates);byid={j.job_id:j for j in candidates};additions=[byid[j.job_id] for j in additions];revised=byid[revised.job_id]
    errors={j.job_id:issues for j in [*additions,revised] if (issues:=check_job(j,ROOT))}
    collisions=check_artifact_isolation(candidates,ROOT)
    # Real tokenizer copy is a separate preparation step after choosing a
    # verified available source; future source exports may not yet exist.
    report=dict(published=False,rows=len(additions),successor=revised.job_id,predecessor='bprefixfull-dfm11-epoch_1',
        config_sha256=hashlib.sha256(cfg).hexdigest(),errors=errors,collisions=collisions,
        tokenizer_targets=tokenizer_targets,qualification_pending=['strict native/Transformers export parity','actual vLLM prefill/decode parity','deployed adapter identity','tokenizer identity and nested-input audit'])
    write_plan(output/'additions.tsv',additions);write_plan(output/'successor.tsv',[revised])
    (output/'preflight.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['published','rows','successor','errors','collisions']}))
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('database',type=Path);p.add_argument('output',type=Path);p.add_argument('--serving-python',type=Path,required=True);a=p.parse_args();prepare(a.database,a.output.resolve(),a.serving_python.resolve())
