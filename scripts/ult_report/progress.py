"""Observe the local ULT server and bound recovery to one verified busy spin."""
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time
from urllib.request import urlopen


def counters(port):
    with urlopen(f"http://127.0.0.1:{port}/metrics", timeout=2) as response:
        lines = response.read().decode().splitlines()
    result = {}
    for key in ("num_requests_running", "num_requests_waiting", "generation_tokens_total",
                "prompt_tokens_total", "request_success_total", "num_preemptions_total"):
        values = [float(line.split()[-1]) for line in lines if line.startswith("vllm:"+key+"{")]
        if not values and key != "num_preemptions_total":
            raise ValueError(key)
        result[key] = sum(values)
    return result


def spin(prev, row):
    elapsed = row["time"] - prev.get("time", 0)
    if (0 < elapsed < 35 and row["util"] >= 98 and row["num_requests_running"] > 0
            and row["generation_tokens_total"] > 0
            and all(row[k] == prev.get(k) for k in (
                "engine", "api", "port", "generation_tokens_total",
                "prompt_tokens_total", "request_success_total"))):
        return prev["spin"] + elapsed
    return 0


def sample(plan, model, runner, prev, paused):
    logs = (plan / "server_pool/gpu_0").glob("*.vllm.log")
    log = max(logs, key=lambda x: x.stat().st_mtime, default=None)
    if log is None:
        return {}
    with log.open() as stream:
        first = stream.readline()
        stream.seek(max(stream.tell(), log.stat().st_size - 32768))
        tail = stream.read()
    port = int(re.search(r"--port (\d+)", first)[1])
    api = int(re.findall(r"APIServer pid=(\d+)", tail)[-1])
    engines = re.findall(r"EngineCore pid=(\d+)", tail)
    engine = int(engines[-1]) if engines else prev.get("engine") if prev.get("api") == api else None
    proc = Path("/proc", str(api))
    if int((proc/"stat").read_text().split()[3]) != runner.pid:
        return {}
    cmd = (proc/"cmdline").read_bytes().split(b"\0")
    if os.fsencode(model) not in cmd or cmd[cmd.index(b"--port")+1] != str(port).encode():
        return {}
    util = int(subprocess.check_output(["nvidia-smi", "-i", "0", "--query-gpu=utilization.gpu",
        "--format=csv,noheader,nounits"], timeout=4, text=True).strip())
    row = dict(time=time.time(), api=api, engine=engine, port=port, util=util, **counters(port))
    row["spin"] = spin(prev, row)
    with (plan/"progress.jsonl").open("a") as out:
        print(json.dumps(row), file=out)
    marker = plan/"recovered-spin.json"
    if engine and row["spin"] >= 150 and not marker.exists() and not paused():
        child = Path("/proc", str(engine))
        fd = os.pidfd_open(engine)
        try:
            if (int((child/"stat").read_text().split()[3]) == api
                    and "VLLM::Engine" in (child/"comm").read_text()
                    and runner.poll() is None and (proc/"cmdline").read_bytes().split(b"\0") == cmd
                    and all(row[k] == value for k,value in counters(port).items())
                    and not paused()):
                with marker.open("x") as out:
                    json.dump(row, out)
                signal.pidfd_send_signal(fd, signal.SIGKILL)
        finally:
            os.close(fd)
    return row
