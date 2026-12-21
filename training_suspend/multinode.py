"""Fixed-membership, SSH-controlled global CUDA offload/restore barriers.

No automatic killing, no GPU admission on partial offload, no CPU rank release
until every node has restored and unlocked every owned rank.
"""
from collections import defaultdict
import argparse,json,os
from pathlib import Path
import shlex,subprocess,sys,time
from .protocol import atomic_write,exclusive,matches,read_json,rank_receipt,validate_process
from .controller import CudaBackend,RestoreDeferred


class SSHBackend:
    def __init__(self,hosts,python,executable,*,timeout=360,entrypoint=None):
        self.hosts,self.python,self.executable,self.timeout=hosts,python,executable,timeout
        self.entrypoint=entrypoint

    def request(self,host,root,token,operation,**extra):
        command=shlex.join([self.python,*([self.entrypoint,'controller'] if self.entrypoint else ['-m','training_suspend.multinode']),'worker','--cuda-checkpoint',self.executable])
        payload=dict(root=str(root),token=token,operation=operation,host=host,**extra)
        result=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15',self.hosts[host],command],
                              input=json.dumps(payload),capture_output=True,text=True,timeout=self.timeout)
        if result.returncode:
            raise RuntimeError(f'{host} {operation} {extra.get("action", "")}: '
                               f'SSH worker exited {result.returncode}: {result.stderr[-12000:]}')
        return json.loads(result.stdout)

    def snapshot(self,host,root,token):return self.request(host,root,token,'snapshot')
    def action(self,rank,root,token,action):return self.request(rank['host'],root,token,'action',rank=rank,action=action)


def worker_request(request,backend):
    root=Path(request['root']);launch=read_json(root/'launch.json');ready=read_json(root/'suspend_ready.json')
    if not launch.get('multinode') or not matches(ready,request['token']) or launch['ranks']!=ready['ranks']:
        raise RuntimeError('Stale or non-multinode suspension request')
    import socket
    if request['host']!=socket.gethostname():raise RuntimeError('SSH reached the wrong host')
    ranks=[r for r in ready['ranks'] if r['host']==request['host']]
    if not ranks:raise RuntimeError('No owned local ranks')
    directory=root/f"generation_{ready['generation']:06d}"
    for rank in ranks:
        validate_process(rank)
        ack=read_json(directory/(rank_receipt('ready',rank,True)+'.json'))
        if not matches(ack,ready) or any(ack.get(k)!=v for k,v in rank.items()):raise RuntimeError('Rank readiness changed')
    if request['operation']=='action':
        rank=request['rank'];action=request['action']
        if rank not in ranks or action not in ('lock','checkpoint','restore','unlock'):raise RuntimeError('Unowned rank/action')
        backend.action(rank['pid'],action)
        return dict(state=backend.state(rank['pid']))
    if request['operation']!='snapshot':raise ValueError('Unknown worker request')
    available=next(int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))
    cg=Path('/sys/fs/cgroup')
    if (cg/'memory.max').exists() and (cg/'memory.max').read_text().strip()!='max':
        stat=dict(line.split() for line in (cg/'memory.stat').read_text().splitlines())
        # File cache is reclaimable; don't double-count epoch prefetch as pinned RAM.
        available=min(available,int((cg/'memory.max').read_text())-int(stat.get('anon',0))-int(stat.get('slab_unreclaimable',0)))
    return dict(states={str(r['rank']):backend.state(r['pid']) for r in ranks},free_mib=backend.free(),
                allocations=[dict(pid=pid,gpu=gpu,mib=mib) for (pid,gpu),mib in backend.memory().items()],host_available_bytes=available)


class MultiNodeController:
    def __init__(self,root,backend):self.root,self.backend=Path(root),backend

    def ready(self):
        launch=read_json(self.root/'launch.json');ready=read_json(self.root/'suspend_ready.json')
        if not launch.get('multinode') or launch['job_id']!=ready['job_id'] or launch['ranks']!=ready['ranks']:
            raise RuntimeError('Multi-node readiness does not match launch')
        ranks=ready['ranks'];hosts={r['host'] for r in ranks}
        if len(hosts)<2 or hosts!=set(self.backend.hosts) or len({r['rank'] for r in ranks})!=len(ranks):
            raise RuntimeError('Fixed cluster membership mismatch')
        if {r['rank'] for r in ranks}!=set(range(len(ranks))):raise RuntimeError('Incomplete rank set')
        if (self.root/'resumed.json').exists() and matches(read_json(self.root/'resumed.json'),ready):raise RuntimeError('Already resumed')
        directory=self.root/f"generation_{ready['generation']:06d}"
        for rank in ranks:
            ack=read_json(directory/(rank_receipt('ready',rank,True)+'.json'))
            if not matches(ack,ready) or any(ack.get(k)!=v for k,v in rank.items()):raise RuntimeError('Invalid rank readiness')
        token={k:ready[k] for k in ('job_id','generation','step')}
        return ready,directory,token

    def snapshots(self,token):
        from concurrent.futures import ThreadPoolExecutor
        hosts=list(self.backend.hosts)
        with ThreadPoolExecutor(max_workers=len(hosts)) as executor:
            values=list(executor.map(lambda host:self.backend.snapshot(host,self.root,token),hosts))
        return dict(zip(hosts,values))

    def transition(self,directory,token,rank,action,expected):
        entry=dict(host=rank['host'],rank=rank['rank'],pid=rank['pid'],action=action)
        def journal(phase,**extra):
            with (directory/'multinode-operations.jsonl').open('a') as f:
                f.write(json.dumps(dict(entry,phase=phase,time=time.time(),**extra))+'\n');f.flush();os.fsync(f.fileno())
        journal('intent')
        try:
            result=self.backend.action(rank,self.root,token,action)
            if result['state']!=expected:raise RuntimeError(f'Unexpected CUDA state: {result}')
        except BaseException as e:journal('error',error=str(e));raise
        journal('verified')

    def offload(self,lease_seconds=600):
        if lease_seconds<=0:raise ValueError('Positive lease required')
        with exclusive(self.root/'controller.lock'):
            ready,directory,token=self.ready()
            if any((directory/n).exists() for n in ('offload.json','restored.json','cancelled.json')):raise RuntimeError('Generation already attempted; use restore/recovery')
            snapshots=self.snapshots(token);needed={}
            for host,s in snapshots.items():
                if set(s['states'].values())!={'running'}:raise RuntimeError('All ranks must be running before offload')
                pids={r['pid'] for r in ready['ranks'] if r['host']==host}
                owned=[a for a in s['allocations'] if a['pid'] in pids]
                gpus={a['gpu'] for a in owned}
                if not owned or any(a['pid'] not in pids and a['gpu'] in gpus for a in s['allocations']):raise RuntimeError('Missing owned allocations or foreign GPU workload')
                if s['host_available_bytes']<(sum(a['mib'] for a in owned)*1.1+1024)*2**20:raise RuntimeError('Insufficient per-node host RAM')
                needed[host]=owned
            atomic_write(directory/'offload.json',dict(ready,allocations_by_host=needed,lease_until=time.time()+lease_seconds))
            # Global barriers: lock ALL nodes before checkpointing ANY node.
            for rank in ready['ranks']:self.transition(directory,token,rank,'lock','locked')
            for rank in ready['ranks']:self.transition(directory,token,rank,'checkpoint','checkpointed')
            snapshots=self.snapshots(token)
            for host,s in snapshots.items():
                pids={r['pid'] for r in ready['ranks'] if r['host']==host}
                if set(s['states'].values())!={'checkpointed'} or any(a['mib']>64 for a in s['allocations'] if a['pid'] in pids):
                    raise RuntimeError('Not all nodes released GPU memory; eval admission prohibited')
            atomic_write(directory/'offloaded.json',dict(token,nodes=sorted(snapshots)))

    def restore(self):
        with exclusive(self.root/'controller.lock'):
            ready,directory,token=self.ready()
            if (self.root/'hold').exists():raise RestoreDeferred('Explicit user hold')
            snapshots=self.snapshots(token)
            path=directory/'offload.json'
            if not path.exists():
                if any(set(s['states'].values())!={'running'} for s in snapshots.values()):raise RuntimeError('Unoffloaded ranks changed state')
                atomic_write(directory/'cancelled.json',token)
            else:
                receipt=read_json(path)
                if not matches(receipt,ready):raise RuntimeError('Stale offload receipt')
                for host,s in snapshots.items():
                    pids={r['pid'] for r in ready['ranks'] if r['host']==host}
                    allocations=receipt['allocations_by_host'][host];gpus={a['gpu'] for a in allocations}
                    if any(a['pid'] not in pids and a['gpu'] in gpus for a in s['allocations']):raise RestoreDeferred('Remote GPU workload still present')
                    rank_by_pid={r['pid']:r['rank'] for r in ready['ranks'] if r['host']==host}
                    needed=defaultdict(int)
                    for a in allocations:
                        if s['states'][str(rank_by_pid[a['pid']])]=='checkpointed':needed[a['gpu']]+=a['mib']
                    if any(s['free_mib'].get(g,0)<mib+512 for g,mib in needed.items()):raise RestoreDeferred('Remote restore memory unavailable')
                # Restore ALL nodes before unlocking ANY node.
                for rank in ready['ranks']:
                    state=snapshots[rank['host']]['states'][str(rank['rank'])]
                    if state=='checkpointed':self.transition(directory,token,rank,'restore','locked')
                    elif state not in ('locked','running'):raise RuntimeError('Unknown recovery state')
                snapshots=self.snapshots(token)
                for rank in ready['ranks']:
                    if snapshots[rank['host']]['states'][str(rank['rank'])]=='locked':self.transition(directory,token,rank,'unlock','running')
                if any(set(s['states'].values())!={'running'} for s in self.snapshots(token).values()):raise RuntimeError('Global restore incomplete')
                atomic_write(directory/'restored.json',token)
            for rank in ready['ranks']:
                path=directory/rank_receipt('resume',rank,True)
                if not path.with_name(path.name+'.consumed').exists():
                    atomic_write(path,dict(token,**{k:rank[k] for k in ('start_ticks','host','boot_id','rank')}))


def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('action',choices=['worker','offload','restore','status']);p.add_argument('--cuda-checkpoint');p.add_argument('--root',type=Path);p.add_argument('--settings',type=Path);p.add_argument('--lease-seconds',type=int,default=600);a=p.parse_args()
    if a.action=='worker':
        if not a.cuda_checkpoint:p.error('--cuda-checkpoint required')
        print(json.dumps(worker_request(json.load(sys.stdin),CudaBackend(a.cuda_checkpoint))));return
    if not a.root or not a.settings:p.error('--root and --settings required')
    settings=read_json(a.settings);backend=SSHBackend(settings['hosts'],settings['python'],settings['cuda_checkpoint'],entrypoint=settings.get('entrypoint'))
    controller=MultiNodeController(a.root,backend)
    if a.action=='offload':controller.offload(a.lease_seconds)
    elif a.action=='restore':controller.restore()
    else:
        ready,_,token=controller.ready();print(json.dumps(dict(ready=ready,nodes=controller.snapshots(token))))

if __name__=='__main__':main()
