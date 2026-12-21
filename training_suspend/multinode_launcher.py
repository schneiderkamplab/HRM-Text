"""Own a dedicated global NCCL KVS and bootstrap each node's CUDA job handle."""
import argparse,ipaddress,json,os,signal,socket,subprocess,sys,time
from pathlib import Path
from .protocol import atomic_write,exclusive,process_identity,read_json


def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('--settings',type=Path,required=True);p.add_argument('--control-root',type=Path,required=True);p.add_argument('--kvs-host',required=True);p.add_argument('--kvs-port',type=int,default=0);p.add_argument('command',nargs=argparse.REMAINDER);a=p.parse_args()
    command=a.command[1:] if a.command[:1]==['--'] else a.command
    if not command or '--' not in command:p.error('Expected multi-node launcher argv including its -- training separator')
    address=ipaddress.ip_address(a.kvs_host)
    if address.is_unspecified or not address.is_private:p.error('KVS must bind a specific private allocation address')
    settings=read_json(a.settings);root=a.control_root.resolve();root.mkdir(parents=True,exist_ok=True)
    with exclusive(root/'multinode-launcher.lock'):
        with socket.socket() as probe:
            probe.bind((a.kvs_host,a.kvs_port));port=probe.getsockname()[1]
        kvs=root/'kvs.txt';atomic_write(kvs,f'{a.kvs_host}:{port}\n')
        prefix=[settings['python'],settings['entrypoint'],'node','--settings',str(a.settings.resolve()),'--node-root',str(root/'node_{node_rank}'),'--kvs-file',str(kvs),'--']
        split=command.index('--');command[split:split]=['--agent-prefix-json',json.dumps(prefix)]
        with (root/'redis.log').open('a') as log:
            redis=subprocess.Popen([settings['redis_server'],'--bind',a.kvs_host,'--port',str(port),'--save','','--appendonly','no','--protected-mode','no'],stdout=log,stderr=subprocess.STDOUT)
            child=None
            try:
                deadline=time.monotonic()+20
                while True:
                    if redis.poll() is not None:raise RuntimeError('Dedicated KVS exited')
                    try:
                        with socket.create_connection((a.kvs_host,port),timeout=1) as conn:
                            conn.sendall(b'*1\r\n$4\r\nPING\r\n')
                            if conn.recv(1024).startswith(b'+PONG'):break
                    except OSError:pass
                    if time.monotonic()>deadline:raise TimeoutError('KVS startup timeout')
                    time.sleep(.1)
                child=subprocess.Popen(command,start_new_session=True)
                atomic_write(root/'multinode-launcher.json',dict(identity=process_identity(),kvs=process_identity(redis.pid),agent_launcher=process_identity(child.pid),command=command))
                def stop(*_):
                    # Unwind wait() before cleanup acquires Popen's waitpid lock.
                    for sig in (signal.SIGTERM, signal.SIGINT):
                        signal.signal(sig, signal.SIG_IGN)
                    raise SystemExit(143)
                for sig in (signal.SIGTERM, signal.SIGINT):
                    signal.signal(sig, stop)
                raise SystemExit(child.wait())
            finally:
                try:
                    if child is not None and child.poll() is None:
                        child.terminate()
                        child.wait(timeout=120)
                finally:
                    redis.terminate()
                    redis.wait(timeout=20)

if __name__=='__main__':main()
