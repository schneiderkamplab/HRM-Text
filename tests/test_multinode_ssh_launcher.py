from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.launch_multinode_torchrun import parse_hostfile, remote_agent_command


def test_parse_hostfile_preserves_order_and_comments(tmp_path: Path) -> None:
    hostfile = tmp_path / "hosts"
    hostfile.write_text("node-b # rank zero\n\nnode-a\n")
    assert parse_hostfile(hostfile) == ["node-b", "node-a"]


def test_parse_hostfile_rejects_duplicates(tmp_path: Path) -> None:
    hostfile = tmp_path / "hosts"
    hostfile.write_text("node-a\nnode-a\n")
    with pytest.raises(ValueError, match="duplicate"):
        parse_hostfile(hostfile)


def test_remote_agent_command_contains_fixed_membership_and_exact_pid() -> None:
    args = SimpleNamespace(
        python_env="/env with spaces",
        workdir="/repo with spaces",
        nproc_per_node=8,
        env=["OMP_NUM_THREADS=1"],
        nccl_interface="ib0",
    )
    command = remote_agent_command(
        args=args,
        host_count=4,
        node_rank=2,
        master_addr="10.0.0.1",
        master_port=29500,
        command=["pretrain.py", "data=dfm8"],
        pid_path=Path("/shared/run/node_02.pid"),
    )
    assert "--nnodes=4" in command
    assert "--nproc-per-node=8" in command
    assert "--node-rank=2" in command
    assert "--master-addr=10.0.0.1" in command
    assert "NCCL_SOCKET_IFNAME=ib0" in command
    assert "echo $$" in command
    assert "pretrain.py data=dfm8" in command


def test_remote_session_waits_for_training_exit(tmp_path, monkeypatch):
    import scripts.launch_multinode_torchrun as launcher
    calls=[]
    monkeypatch.setattr(launcher.subprocess,'Popen',lambda argv,**kw:calls.append(argv) or SimpleNamespace())
    args=SimpleNamespace(python_env='/env',workdir='/repo',nproc_per_node=8,env=[],nccl_interface='ib0')
    nodes=launcher.launch_agents(['node0'],args,['pretrain.py'],master_addr='node0',master_port=29500,run_dir=tmp_path)
    assert 'setsid --wait' in calls[0][-1]
    nodes[0].log_handle.close()


def test_agent_signal_refuses_reused_pid_and_stops_owned_group(tmp_path,monkeypatch):
    import json,subprocess,sys
    import scripts.launch_multinode_torchrun as launcher
    from training_suspend.protocol import process_identity
    child=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'],start_new_session=True)
    pidfile=tmp_path/'node.pid';identity=Path(str(pidfile)+'.identity.json')
    saved=process_identity(child.pid);identity.write_text(json.dumps({**saved,'start_ticks':'0'}))
    node=SimpleNamespace(host='local',pid_path=pidfile)
    monkeypatch.setattr(launcher,'run_ssh',lambda host,cmd,**kw:subprocess.run(cmd,shell=True,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT))
    try:
        with pytest.raises(RuntimeError,match='PID was reused'):launcher.signal_agent(node,'SIGTERM')
        assert child.poll() is None
        identity.write_text(json.dumps(saved));launcher.signal_agent(node,'SIGTERM')
        assert child.wait(timeout=5)<0
    finally:
        if child.poll() is None:child.kill();child.wait()


def test_cuda_job_bootstrap_prefix_has_unique_node_root():
    import json
    args=SimpleNamespace(python_env='/env',workdir='/repo',nproc_per_node=8,env=[],nccl_interface='ib0',
                         agent_prefix_json=json.dumps(['python','bootstrap.py','--node-root','/control/node_{node_rank}','--']))
    command=remote_agent_command(args=args,host_count=2,node_rank=1,master_addr='node0',master_port=29500,
                                 command=['pretrain.py'],pid_path=Path('/run/one.pid'))
    assert 'bootstrap.py --node-root /control/node_1 -- /env/bin/torchrun' in command
