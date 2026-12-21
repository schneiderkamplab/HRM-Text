"""Node-local eval service; never claims jobs or opens the scheduler database."""
import argparse
import fcntl
import ipaddress
import json
import os
from pathlib import Path
import signal
import subprocess
import threading

from .cluster_protocol import read_cluster_token, start_cluster_server, atomic_json
from .cpu_budget import CpuBudget
from .distributed_pool import EvalWorkerService
from .shared_pool import SharedServerPool
from training_suspend.protocol import process_identity


def no_gpu_clients():
    value=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader'],text=True,timeout=15)
    if value.strip():raise RuntimeError('GPU compute processes remain after pool drain')


def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--plan-dir',type=Path,required=True)
    p.add_argument('--node-id',required=True)
    p.add_argument('--bind-host',required=True)
    p.add_argument('--port',type=int,required=True)
    p.add_argument('--token-file',type=Path,required=True)
    p.add_argument('--lock-path',type=Path,required=True)
    p.add_argument('--gpus',default='0,1,2,3,4,5,6,7')
    p.add_argument('--cpu-cores',type=int,default=256)
    p.add_argument('--reserve-cores',type=int,default=8)
    p.add_argument('--server-concurrency',type=int,default=1024)
    a=p.parse_args()
    address=ipaddress.ip_address(a.bind_host)
    if address.is_unspecified or not (address.is_private or address.is_loopback):p.error('Bind to a specific private allocation address')
    a.lock_path.parent.mkdir(parents=True,exist_ok=True)
    lock=a.lock_path.open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    budget=CpuBudget(a.cpu_cores,a.reserve_cores)
    affinity=tuple(sorted(set(budget.affinity_core_ids)-set(budget.worker_core_ids)))
    gpus=[int(x) for x in a.gpus.split(',')]
    pool=SharedServerPool(a.plan_dir/'remote-pools'/a.node_id,gpus,event=lambda m:print(m,flush=True),
                          max_requests_per_gpu=a.server_concurrency,server_affinity=affinity)
    service=EvalWorkerService(pool,a.plan_dir,a.node_id,budget=budget,drained_guard=no_gpu_clients)
    server,thread=start_cluster_server(service,host=a.bind_host,port=a.port,token=read_cluster_token(a.token_file))
    directory=a.plan_dir/'distributed-workers'/a.node_id
    atomic_json(directory/'process.json',dict(process=process_identity(),generation=service.generation,bind=a.bind_host,port=a.port))
    stop=threading.Event()
    for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,lambda *_:stop.set())
    print(json.dumps(dict(node=a.node_id,generation=service.generation,state='ready-admission-closed')),flush=True)
    while not stop.wait(2):service._persist()
    with service.lock:service.accepting=False
    service.executor.shutdown(wait=True)
    pool.shutdown()
    server.shutdown();server.server_close();thread.join()

if __name__=='__main__':main()
