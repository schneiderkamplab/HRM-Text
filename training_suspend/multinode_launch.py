"""Per-node CUDA job bootstrap for a fixed-membership multi-node launcher.

A dedicated shared NCCL KVS must already be owned by the parent launcher.
Never starts a single-node recovery supervisor for a subset of global ranks.
"""
import argparse,os,socket,sys
from pathlib import Path
from .launcher import child_environment
from .protocol import read_json


def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('--settings',type=Path,required=True);p.add_argument('--node-root',type=Path,required=True);p.add_argument('--kvs-file',type=Path,required=True);p.add_argument('command',nargs=argparse.REMAINDER);a=p.parse_args()
    command=a.command[1:] if a.command[:1]==['--'] else a.command
    if not command:p.error('Node torchrun command required')
    settings=read_json(a.settings);a.node_root.mkdir(parents=True,exist_ok=True)
    endpoint=a.kvs_file.read_text().strip().split('/',1)[0];host,port=endpoint.rsplit(':',1)
    with socket.create_connection((host,int(port)),timeout=10) as conn:
        conn.sendall(b'*1\r\n$4\r\nPING\r\n')
        if not conn.recv(1024).startswith(b'+PONG'):raise RuntimeError('Dedicated NCCL KVS unavailable')
    env=child_environment(settings,a.kvs_file.resolve());env['TRAINING_SUSPEND_MULTINODE']='1'
    checkpoint=settings['cuda_checkpoint']
    os.execve(checkpoint,[checkpoint,'--launch-job',sys.executable,'-m','training_suspend.controller','_bootstrap','--control-root',str(a.node_root.resolve()),'--',*command],env)

if __name__=='__main__':main()
