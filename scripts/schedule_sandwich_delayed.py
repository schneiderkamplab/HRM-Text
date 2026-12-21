"""Append the user-authorized delayed-state Sandwich B experiment on DFM."""
import copy,json,os,shlex,subprocess,sys,time
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from eval_scheduler.model import JobStatus,write_plan
from eval_scheduler.store import SQLiteJobStore,_job,_definition,_validate_graph
from eval_scheduler.progress_policy import normalize_jobs
from eval_scheduler.preflight import check_job,check_artifact_isolation
from eval_scheduler.artifact_flow import check_artifact_flow
from scripts.prepare_dfm15_daen_cross import definitions_digest,fix_flow
from scripts.prepare_transformer48_eval_plan import replace
from training_suspend.protocol import atomic_write
PYTHON='/home/ucloud/miniforge3/envs/hrm/bin/python'
PLAN=ROOT/'logs/scheduler/dfm11_architecture_comparison_20261110'
OUT=PLAN/'sandwich-delayed-20261126'
RUN='sandwichB-delayed-cross-dfm11-prefixlm-targetonly-epoch1'
PREFIX='sandwich-delayed-dfm11'
TRAIN=ROOT/'logs/training'/RUN
CKPT=ROOT/'checkpoints/sandwich'/RUN
DB=Path('/var/tmp/dfm11-architecture-comparison/jobs.sqlite')


def main():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--execute',action='store_true');args=ap.parse_args()
    for p in [OUT,TRAIN,CKPT]:p.mkdir(parents=True,exist_ok=True)
    s=SQLiteJobStore(DB)
    with s._transaction() as db:
        snapshot=definitions_digest(db.execute('select job_id,definition from jobs order by job_id'))
        original={j.job_id:j for j in map(_job,s._rows(db))}
    assert not any(k.startswith(PREFIX+'-') for k in original)
    assert not any(CKPT.iterdir())
    cfg=yaml.safe_load((ROOT/'logs/training/sandwichB_dfm11_prefixlm_targetonly_20261115/resolved-config.yaml').read_text())
    cfg['arch']['sandwich_injection']='delayed_cross_attention'
    cfg.update(run_name=RUN,wandb_run_id=RUN,checkpoint_path=str(CKPT),suspend_control_dir=str(TRAIN/'control'))
    (OUT/'training.yaml').write_text(yaml.safe_dump(cfg,sort_keys=False))
    resolved=subprocess.check_output([PYTHON,'pretrain.py','--config-path',str(OUT),'--config-name','training','--cfg','job','--resolve'],cwd=ROOT)
    (TRAIN/'resolved-config.yaml').write_bytes(resolved)
    sample=original['sandwich-dfm11-step_50000-train'];old=sample.metadata
    oldtrain=Path(old['cooperative_training']['control_root']).parent
    settings=json.loads(Path(old['cooperative_training']['launcher_settings']).read_text());atomic_write(TRAIN/'launcher-settings.json',settings)
    wrapper=OUT/'vllm-python';wrapper.write_text('#!/bin/bash\nexport PYTHONPATH='+shlex.quote(str(ROOT/'evaluation/vllm_plugins')+':'+str(ROOT))+':"${PYTHONPATH:-}"\nexport VLLM_PLUGINS=transformer48_adapter\nexec '+PYTHON+' "$@"\n');wrapper.chmod(0o755)
    production=[str(Path(PYTHON).parent/'torchrun'),'--standalone','--nproc_per_node=8','pretrain.py','--config-path',str(OUT),'--config-name','training']
    command=[PYTHON,str(ROOT/'scripts/launch_qualified_sandwich.py'),'--config',str(OUT/'training.yaml'),'--output',str(OUT/'qualification'),'--',*production]
    pairs=[(old['ckpt_path'],str(CKPT)),('sandwich-dfm11',PREFIX),(old['wandb_run_id'],RUN),(str(oldtrain),str(TRAIN)),('sandwichB_dfm11_prefixlm_targetonly','sandwichB_delayed_cross_dfm11_prefixlm_targetonly')]
    additions=[]
    for tag in ['step_50000','step_100000','step_150000','step_200000','step_250000','step_300000','step_350000','epoch_1']:
        block=[j for j in original.values() if j.job_id.startswith('sandwich-dfm11-'+tag+'-')];assert len(block)==2204
        for j in block:
            md=replace(copy.deepcopy(j.metadata),pairs);jid=replace(j.job_id,pairs);log=replace(j.log_dir,pairs)
            md.update(user_training_pause=False,vllm_python=str(wrapper))
            if j.action=='train_until_step':
                md['cooperative_training'].update(command=command,control_root=str(TRAIN/'control'),launcher_settings=str(TRAIN/'launcher-settings.json'),allowed_existing_peer_identities=[],scheduled_disk_resume=True)
                md['cooperative_training'].pop('disk_handoff_from',None)
                if tag=='step_50000':
                    md.pop('resume_from_tag',None);md.pop('resume_ckpt_path',None)
                if tag=='epoch_1':md['cooperative_training']['finalize_command']=[PYTHON,str(ROOT/'scripts/finalize_transformer48_epoch.py'),str(DB),str(CKPT)]
                log=str(PLAN/'runs'/jid)
            additions.append(j.with_updates(job_id=jid,metadata=md,deps=tuple(replace(d,pairs) for d in j.deps),status=JobStatus.PENDING,attempt=0,log_dir=log))
    gate=tuple(j.job_id for j in original.values() if j.job_id.startswith('bxattn-dfm15daen-epoch_3-') and (j.action.startswith('eval_') or j.action in ('wait_checkpoint','export_hf')))
    assert len(gate)==1047
    additions=[j.with_updates(deps=gate,deps_mode='terminal') if j.job_id==PREFIX+'-step_50000-train' else j for j in additions]
    additions=fix_flow(additions)
    candidate=normalize_jobs(list(original.values())+additions);byid={j.job_id:j for j in candidate};additions=[byid[j.job_id] for j in additions]
    assert all(_definition(j)==_definition(byid[k]) for k,j in original.items())
    print('Validating complete candidate artifact isolation',flush=True)
    _validate_graph(candidate);errors=check_artifact_isolation(candidate,ROOT)+check_artifact_flow(candidate,ROOT,{j.job_id for j in additions})
    path_errors={j.job_id:e for j in additions if (e:=check_job(j,ROOT))}
    report=dict(rows=len(additions),gate_rows=len(gate),errors=errors,path_errors=path_errors,qualification='mandatory first-launch tiny training/serving parity and full-size two-update test',training_config=cfg)
    atomic_write(OUT/'preflight.json',report);assert not errors and not path_errors
    write_plan(OUT/'additions.tsv',additions)
    if args.execute:
        with s._transaction(write=True) as db:
            assert definitions_digest(db.execute('select job_id,definition from jobs order by job_id'))==snapshot
            active=dict(db.execute('select job_id,token from jobs where token is not null'))
            pos=db.execute('select max(position) from jobs').fetchone()[0]+1
            for i,j in enumerate(additions):
                db.execute('insert into jobs values (?,?,?,?,?,?,?,?,?)',(j.job_id,pos+i,_definition(j),j.deps_mode,int(j.action=='eval_euroeval' and j.name.startswith('valeu-')),'pending',0,j.log_dir,None))
                db.executemany('insert into dependencies values (?,?)',[(j.job_id,d) for d in j.deps])
            assert active==dict(db.execute('select job_id,token from jobs where token is not null'))
        atomic_write(OUT/'published.json',dict(rows=len(additions),time=time.time(),run=RUN,unchanged_active_claims=active))
    print(json.dumps({k:v for k,v in report.items() if k!='training_config'}),flush=True)


if __name__=='__main__':main()
