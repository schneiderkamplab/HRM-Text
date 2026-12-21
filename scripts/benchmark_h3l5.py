"""Matched B H3/L5 GAS1 benchmark; no W&B initialization or logging."""
import argparse,hashlib,json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(value,indent=2)+'\n');tmp.replace(path)
def worker(args):
    import torch
    import torch.distributed as dist
    from pretrain import (PretrainConfig,create_dataloader,create_model_and_carry,TrainState,move_batch_to_device,train_accumulated_batches,update_lr,update_auto_module_rates)
    from models.accelerator import set_accelerator_type
    from models.common import prepare_prefixlm_batch,wrap_tensor
    config=PretrainConfig(**json.loads(args.config.read_text()))
    rank=int(os.environ['RANK']);world=int(os.environ['WORLD_SIZE']);torch.set_num_threads(4);torch.cuda.set_device(int(os.environ['LOCAL_RANK']));dist.init_process_group('nccl')
    device=torch.device('cuda',int(os.environ['LOCAL_RANK']));set_accelerator_type(config.accelerator_type);torch.manual_seed(config.seed)
    loader,meta=create_dataloader(config,32768,True,rank,world);iterator=iter(loader)
    model,carry,optim=create_model_and_carry(config,meta,32768,device)
    state=TrainState(model,carry,optim,0,393732,torch.bfloat16,False);model.train()
    assert carry is None and config.gradient_accumulation_steps==1 and config.lr_auto
    torch.cuda.reset_peak_memory_stats();observations=[];started=time.perf_counter()
    for step in range(1,101):
        torch.cuda.synchronize();dist.barrier();began=time.perf_counter()
        raw,info=next(iterator);info.pop('resume_info',None)
        h=hashlib.sha256()
        for key,value in sorted(raw.items()):h.update(key.encode());h.update(value.numpy().tobytes())
        batch=prepare_prefixlm_batch(move_batch_to_device(raw,device)|{k:wrap_tensor(torch.tensor(v)) for k,v in info.items()})
        state.step=step;lr=update_lr(config,state);update_auto_module_rates(config,model,optim,18)
        torch.cuda.synchronize();compute=time.perf_counter()
        metrics,skipped=train_accumulated_batches(config,rank,state,[batch],True,bp_steps=18)
        torch.cuda.synchronize();finished=time.perf_counter()
        if skipped or not torch.isfinite(metrics['loss'][0]):raise RuntimeError('Skipped or nonfinite update')
        row=dict(step=step,optimizer_step_skipped=skipped,seconds=finished-began,compute_seconds=finished-compute,batch_sha256=h.hexdigest(),loss_sum=float(metrics['loss'][0]),loss_count=float(metrics['loss'][1]),lr=lr,allocated=torch.cuda.memory_allocated(),reserved=torch.cuda.memory_reserved(),peak_allocated=torch.cuda.max_memory_allocated(),peak_reserved=torch.cuda.max_memory_reserved(),free=torch.cuda.mem_get_info()[0])
        observations.append(row)
        with (args.output/f'rank{rank}.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
        if rank==0:
            with (args.output/'trajectory.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
            print(json.dumps(dict(event='diagnostic_batch',step=step,seconds=row['seconds'],peak_gib=row['peak_allocated']/2**30)),flush=True)
    save(args.output/f'rank{rank}.json',dict(rank=rank,world_size=world,steps=100,wall_seconds=time.perf_counter()-started,config=config.model_dump(),observations=observations))
    dist.barrier();dist.destroy_process_group()
def coordinate(args):
    sys.path.append('/work/dfm/HRM-Text-wide-fast')
    from precision_experiment.campaign_worker import Worker
    spec=json.loads(args.spec.read_text());w=Worker(spec,args.attempt,args.proof)
    for arm in spec['arms']:
        if w.outcomes.get(arm,{}).get('status') in ('profiled','failed'):continue
        out=Path(spec['root'])/'attempts'/str(args.attempt)/arm;out.mkdir(parents=True,exist_ok=False)
        try:
            w.run(arm,'benchmark',w.torchrun('scripts.benchmark_h3l5',['--worker','--config',spec['configs'][arm],'--output',out]),out/'worker.log')
            results=[json.loads((out/f'rank{i}.json').read_text()) for i in range(8)]
            if any(r['steps']!=100 for r in results):raise ValueError('Incomplete updates')
            times=[max(r['observations'][i]['seconds'] for r in results) for i in range(100)]
            summary=dict(all_step_mean_seconds=sum(times)/100,updates_11_onward_mean_seconds=sum(times[10:])/90,ten_step_windows_seconds=[sum(times[i:i+10])/10 for i in range(0,100,10)],peak_allocated_gib=max(x['peak_allocated'] for r in results for x in r['observations'])/2**30,peak_reserved_gib=max(x['peak_reserved'] for r in results for x in r['observations'])/2**30,minimum_free_gib=min(x['free'] for r in results for x in r['observations'])/2**30)
            save(out/'summary.json',summary);w.outcomes[arm]=dict(status='profiled',path=str(out),summary=summary)
        except Exception as e:
            w.outcomes[arm]=dict(status='failed',path=str(out),reason=repr(e))
        w.save()
    if all(v['status']=='profiled' for v in w.outcomes.values()):
        left,right=[Path(w.outcomes[a]['path']) for a in spec['arms']]
        for rank in range(8):
            a=json.loads((left/f'rank{rank}.json').read_text());b=json.loads((right/f'rank{rank}.json').read_text())
            assert [x['batch_sha256'] for x in a['observations']]==[x['batch_sha256'] for x in b['observations']]
        save(Path(spec['root'])/'matched-batches.json',dict(passed=True,ranks=8,updates=100))
    # This diagnostic completion receipt references its declared source checkpoint;
    # benchmark weights are disposable and are never published as resumable state.
    args.proof.mkdir(parents=True,exist_ok=False)
    for path in Path(spec['initial_checkpoint']).iterdir():
        if spec['initial_tag'] in path.name:(args.proof/path.name).symlink_to(path.resolve(),target_is_directory=path.is_dir())
    save(Path(spec['root'])/'workload_complete.json',dict(outcomes=w.outcomes,time=time.time()))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--worker',action='store_true');p.add_argument('--config',type=Path);p.add_argument('--output',type=Path);p.add_argument('--spec',type=Path);p.add_argument('--attempt',type=int);p.add_argument('--proof',type=Path);p.add_argument('--validate-only',action='store_true');p.add_argument('scheduler_overrides',nargs='*');a=p.parse_args()
    if a.scheduler_overrides:
        expected='stop_after_step='+str(json.loads(a.spec.read_text())['start_step'])
        if a.worker or a.scheduler_overrides!=[expected]:p.error('Unexpected scheduler override')
    if a.validate_only:
        print('Scheduler command validated without GPU initialization');sys.exit(0)
    if a.worker:
        try:worker(a)
        except Exception as e:
            save(a.output/f"error-rank{os.environ.get('RANK','unknown')}.json",dict(error=repr(e)));raise
    else:coordinate(a)
