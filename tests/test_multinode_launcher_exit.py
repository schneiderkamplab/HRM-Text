"""Exercise the launcher wait path without CUDA, Redis or remote processes."""
import json
import os
import signal
import subprocess
import sys
import time

import pytest

from training_suspend.protocol import validate_process


@pytest.mark.parametrize("sig", [signal.SIGTERM, signal.SIGINT])
def test_stop_reaps_launcher_child_and_kvs(tmp_path, sig):
    server = tmp_path / "fake-kvs"
    server.write_text(f"#!{sys.executable}\n" + """
import socket, sys, time
s = socket.socket()
s.bind(('127.0.0.1', int(sys.argv[sys.argv.index('--port') + 1])))
s.listen()
c, _ = s.accept()
c.recv(100)
c.sendall(b'+PONG\\r\\n')
time.sleep(60)
""")
    server.chmod(0o700)
    settings = tmp_path / "settings.json"
    settings.write_text(json.dumps(dict(python=sys.executable, entrypoint="unused",
                                        redis_server=str(server))))
    ready = tmp_path / "child"
    child_code = f"import time, pathlib; pathlib.Path({str(ready)!r}).touch(); time.sleep(60)"
    process = subprocess.Popen([
        sys.executable, "-m", "training_suspend.multinode_launcher",
        "--settings", str(settings), "--control-root", str(tmp_path),
        "--kvs-host", "127.0.0.1", "--", sys.executable, "-c", child_code, "--",
    ])
    record = tmp_path / "multinode-launcher.json"
    try:
        deadline = time.monotonic() + 15
        while not (ready.exists() and record.exists()):
            assert process.poll() is None and time.monotonic() < deadline
            time.sleep(0.05)
        identities = json.loads(record.read_text())
        process.send_signal(sig)
        assert process.wait(timeout=5) == 143
        for key in ("agent_launcher", "kvs"):
            with pytest.raises(FileNotFoundError):
                validate_process(identities[key])
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
            if record.exists():
                for key in ("agent_launcher", "kvs"):
                    identity = json.loads(record.read_text())[key]
                    try:
                        validate_process(identity)
                        os.kill(identity["pid"], signal.SIGTERM)
                    except (RuntimeError, ProcessLookupError, FileNotFoundError):
                        pass
