"""CPU preparation and admission proof for the H3/L5 benchmark."""
import copy,hashlib,json,os,sqlite3,sys,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.benchmark_h3l5 import save
OUT=ROOT/'logs/analysis/b-h3l5-daen-20261124-r2'
def main():
    import numpy as np
    from pretrain import PretrainConfig,create_dataloader
    base=json.loads((ROOT/'logs/diagnostics/cycle-variants-232k-full-v2-20261116/bp16/rank0.json').read_text())['config']
    base['arch'].update(H_cycles=3,L_cycles=5,bp_min_steps=18,bp_max_steps=18,bp_warmup_ratio=0.,cycle_variants='off')
    data=ROOT/'data/benchmarks/h3l5-daen-20261124';base['data']['path']=str(data)
    base.update(resume_checkpoint_path=None,resume_checkpoint_tag=None,suspend_after_steps=[],suspend_control_dir=None,training_total_steps=393732,cycle_variants_prewarm=False,wandb_run_id=None,wandb_resume=None,experiment_metrics_output=None)
    configs={}
    for arm in ['residual','crossattention']:
        c=copy.deepcopy(base);c['arch']['recurrent_cross_attention']=arm=='crossattention';c['checkpoint_path']=str(OUT/arm/'unused-checkpoints');c['run_name']='benchmark-h3l5-'+arm
        validated=PretrainConfig(**c);p=OUT/'configs'/(arm+'.json');save(p,validated.model_dump());configs[arm]=str(p)
    proof=[]
    for rank in range(8):
        loader,meta=create_dataloader(PretrainConfig(**base),32768,True,rank,8);count=0;supervised=0;hashes=[]
        for batch,info in loader:
            assert batch['inputs'].numel()==32768 and batch['inputs'].min()>=0 and batch['inputs'].max()<65536
            assert ((batch['labels']==-100)|((batch['labels']>=0)&(batch['labels']<65536))).all()
            supervised+=int((batch['labels']!=-100).sum());count+=1
            if count==100:break
        assert count==100,(rank,count)
        proof.append(dict(rank=rank,batches=count,supervised_tokens=supervised));print(json.dumps(proof[-1]),flush=True)
    save(OUT/'dataset-preflight.json',dict(passed=True,ranks=proof))
    old=json.loads((ROOT/'logs/analysis/xxl-wide-bf16-fused-campaign-renewed-20261122/spec.json').read_text())
    spec={k:copy.deepcopy(old[k]) for k in ['production_checkout','production_python','production_runtime','cuda_checkpoint','gpus','world_size','environment']}
    runtime=json.loads(Path(spec['production_runtime']).read_text());job=runtime['training']['job_id']
    with sqlite3.connect('file:'+runtime['database']+'?mode=ro',uri=True) as db:row=db.execute('select definition,status from jobs where job_id=?',(job,)).fetchone()
    assert row[1]=='running';md=json.loads(json.loads(row[0])['metadata_json']);co=md['cooperative_training']
    nonce=uuid.uuid4().hex;scratch=Path('/var/tmp/b-h3l5-daen-20261124-r2');scratch.mkdir(exist_ok=True)
    spec.update(schema=1,campaign_id=OUT.name,root=str(OUT),scratch=str(scratch),checkout=str(ROOT),python=spec['production_python'],production_control=co['control_root'],production_training_job=job,process_nonce=nonce,max_pause_seconds=5400,recoveries_already_used=0,arms=list(configs),configs=configs,diagnostic='wide_fast',updates=0,start_step=700000,initial_tag='step_700000',initial_checkpoint=md['ckpt_path'],independent_compiler_caches=True,minimum_free_mib=160000,policy=dict(model_size='B',purpose='Fresh H3/L5 BF16 GAS1 100-update benchmark, no W&B; source checkpoint is completion identity only'),campaign_command=[spec['production_python'],str(ROOT/'scripts/benchmark_h3l5.py')])
    spec['environment'].update(PATH=str(Path(spec['python']).parent)+':'+os.environ['PATH'],TMPDIR=str(scratch),EVAL_SCHEDULER_TMP_ROOT=str(scratch/'clients'),PRECISION_CAMPAIGN_NONCE=nonce,WANDB_MODE='disabled',WANDB_DISABLED='true',OMP_NUM_THREADS='4',TORCHINDUCTOR_COMPILE_THREADS='4',MAX_JOBS='4',PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True')
    paths=[*data.rglob('*.npy'),data/'metadata.json',data/'receipt.json',ROOT/'scripts/benchmark_h3l5.py',ROOT/'pretrain.py',*map(Path,configs.values()),OUT/'dataset-preflight.json',*Path('/work/dfm/HRM-Text-wide-fast/precision_experiment').glob('*.py')]
    spec['immutable_files']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    available=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024
    assert available>2*1024**4
    checkpoint=Path(spec['initial_checkpoint']);assert (checkpoint/'checkpoint_state_step_700000.json').is_file();assert (checkpoint/'fsdp2_step_700000/.metadata').is_file()
    spec['budget_origin']=json.loads((ROOT/'logs/analysis/b-h3l5-daen-20261124/supervisor-state.json').read_text())['pause_started_at']
    spec['ready_to_launch']=True;save(OUT/'spec.json',spec);print('PREPARED',flush=True)
if __name__=='__main__':main()
