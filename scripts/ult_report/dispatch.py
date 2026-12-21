"""Collect finished endpoints on CPU. Dispatch exclusive SQLite plans after the local training reservation."""

import argparse, socket, shutil
import os, sys, subprocess as sp, fcntl, time, json, traceback, collections, shlex, concurrent.futures as cf
from scripts.ult_report.plans import (
    scripts,
    repo,
    base,
    folder,
    db,
    inventory,
    SQLiteJobStore,
    _validate_graph,
    check_job,
    check_artifact_isolation,
    check_artifact_flow,
    normalize_jobs,
    atomic_write,
)
from scripts.ult_report.summary import publish
from scripts.ult_report.progress import sample
from eval_scheduler.runtime import stop_requested
from pathlib import Path

os.chdir(repo)
arms = inventory()
priority = ["t12", "t24", "a00", "a01", "a06", "a07", "a08", "a09", "a10", "a15"]
order = priority + [k for k in arms if k not in priority]
q = repo / "logs/repairs/qwen35-dfm16/compare50"
host = "ucloud@ssh.cloud.sdu.dk"
remote = "/work/mimir/s24-a0"
rel = base.relative_to(repo)


worker = "dispatch"
num_gpus = 8
training = None
collector_only = False


def event(file, status, **kw):
    if file == "dispatch":
        file = worker
        kw.update(host=socket.gethostname(), num_gpus=num_gpus)
    atomic_write(
        base / (file + ".json"),
        dict(status=status, time=time.time(), pid=os.getpid(), **kw),
    )


def check(k):
    assert db(k).is_file()
    s = SQLiteJobStore(db(k))
    jobs = s.load_jobs()
    assert (
        len(jobs) == 259
        and normalize_jobs(jobs) == jobs
        and len({j.name for j in jobs}) == 20
    )
    _validate_graph(jobs)
    errors = check_artifact_flow(jobs, repo) + [
        e for j in jobs for e in check_job(j, repo)
    ]
    if errors:
        raise ValueError(errors[:2])
    return jobs


def model(k):
    return base / "exports" / arms[k]["name"]


def ready(k):
    return all(
        (model(k) / f).is_file()
        for f in [
            "reference.json",
            "parity.json",
            "model.safetensors",
            "scheduler_export_source.json",
        ]
    )


def collect():
    wanted = [k for k in order if not ready(k)]
    if not wanted:
        return True
    distant = [arms[k]["name"] for k in wanted if k not in ("t12", "t24")]
    local = [arms[k]["name"] for k in wanted if k in ("t12", "t24")]
    env = dict(
        os.environ,
        CUDA_VISIBLE_DEVICES="",
        OMP_NUM_THREADS="5",
        OPENBLAS_NUM_THREADS="1",
    )

    def cpu(*args):
        sp.run(list(map(str, args)), check=True, env=env, timeout=1800)

    if distant:
        for port in (2641,):
            try:
                ssh = f"ssh -o BatchMode=yes -o ConnectTimeout=8 -p {port}"
                command = f'cd {remote} && for n in {shlex.join(distant)}; do test -s checkpoints/sandwich/$n/checkpoint_state_step_50000.json && echo "$n"; done; true'
                available = sp.check_output(
                    [*ssh.split(), host, command], text=True, timeout=40
                ).splitlines()
                assert set(available) <= set(distant)
                for name in available:
                    if (base / "sources" / name / "ema.safetensors").exists():
                        continue
                    cpu(
                        *ssh.split(),
                        host,
                        f'cd {remote} && CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=3 /home/ucloud/miniforge3/envs/hrm/bin/python {rel}/extract.py {name}',
                    )
                    src = base / "sources" / name
                    src.mkdir(exist_ok=True, parents=True)
                    cpu(
                        "rsync",
                        "-a",
                        "-e",
                        ssh,
                        f"{host}:{remote}/{rel}/sources/{name}/",
                        str(src) + "/",
                    )
                break
            except Exception:
                traceback.print_exc()
    for name in local:
        if (
            repo / "checkpoints/sandwich" / name / "checkpoint_state_step_50000.json"
        ).exists():
            cpu(sys.executable, scripts / "extract.py", name)
    for k in wanted:
        name = arms[k]["name"]
        if not (base / "sources" / name / "ema.safetensors").is_file():
            continue
        try:
            cpu(sys.executable, scripts / "export.py", name)
            cpu(sys.executable, scripts / "qualify.py", "reference", model(k))
            print("qualified CPU", k, flush=True)
        except Exception:
            traceback.print_exc()
    return False


def reserved():
    if training:
        path = Path("/var/tmp") / training / "jobs.sqlite"
        if not path.is_file():
            return True
        store = SQLiteJobStore(path)
        jobs = store.load_jobs()
        return (not jobs or any(j.status != "done" for j in jobs)
                or bool(store.get_admin_lock())
                or stop_requested(repo / "logs/scheduler" / training))
    return (
        json.loads((q / "state.json").read_text())["status"]
        not in ("finished", "incomplete")
        or (q / "hold").exists()
    )


def free():
    a = sp.check_output(
        ["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader"],
        text=True,
        timeout=15,
    )
    used = sp.check_output(
        ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
        text=True,
        timeout=15,
    ).split()
    return not a.strip() and len(used) >= num_gpus and max(map(int, used[:num_gpus])) < 4096


def paused(k):
    return (
        (base / "hold").exists()
        or stop_requested(folder(k))
        or SQLiteJobStore(db(k)).get_admin_lock()
    )


def counts(k):
    return dict(
        collections.Counter(str(j.status) for j in SQLiteJobStore(db(k)).load_jobs())
    )


def launch(k):
    p = folder(k)
    env = dict(
        os.environ,
        OMP_NUM_THREADS="2",
        VLLM_WORKER_MULTIPROC_METHOD="spawn",
        VLLM_USE_FLASHINFER_SAMPLER="0",
        FLASHINFER_DISABLE_VERSION_CHECK="1",
    )
    cuda = Path("/home/ucloud/miniforge3/envs/audit")
    if (cuda / "bin/nvcc").is_file():
        env["CUDA_HOME"] = str(cuda)
        env["PATH"] = f"{Path(sys.executable).parent}:{cuda}/bin:" + env["PATH"]
        for key, sub in [("CPATH", "include"), ("LIBRARY_PATH", "lib")]:
            env[key] = f"{cuda}/targets/x86_64-linux/{sub}:{cuda}/{sub}" + (
                ":" + env[key] if env.get(key) else ""
            )
    env.update(HF_HUB_OFFLINE="1", HF_DATASETS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
    env["TMPDIR"] = f"/var/tmp/{p.name}/tmp"
    env["EVAL_SCHEDULER_TMP_ROOT"] = env["TMPDIR"] + "/clients"
    Path(env["EVAL_SCHEDULER_TMP_ROOT"]).mkdir(parents=True, exist_ok=True)
    check(k)
    assert ready(k)
    if paused(k) or reserved() or not free():
        return
    if not (model(k) / "gpu-parity.json").exists():
        event("dispatch", "gpu_parity", arm=k)
        with (p / "parity.log").open("a") as log:
            sp.run(
                [
                    "timeout",
                    "-k",
                    "30",
                    "900",
                    sys.executable,
                    str(scripts / "qualify.py"),
                    "gpu",
                    str(model(k)),
                ],
                stdout=log,
                stderr=sp.STDOUT,
                env=dict(env, CUDA_VISIBLE_DEVICES="0"),
                check=True,
            )
    if paused(k) or reserved() or not free():
        return
    with (p / "runner.log").open("a") as log:
        proc = sp.Popen(
            [
                sys.executable,
                "-m",
                "eval_scheduler",
                "run",
                "--plan-dir",
                str(p),
                "--gpus",
                ",".join(map(str, range(num_gpus))),
                "--persistent-vllm",
                "--backend",
                "sqlite",
                "--cpu-cores",
                str(min(256, 24 * num_gpus)) if training else "256",
                "--reserve-cores",
                "4" if training else "8",
                "--max-clients",
                "128",
                "--server-concurrency",
                "1024",
            ],
            env=env,
            stdout=log,
            stderr=sp.STDOUT,
        )
        progress = {}
        while proc.poll() is None:
            if training and num_gpus == 1:
                try:
                    progress = sample(p, model(k), proc, progress, lambda: paused(k) or reserved())
                except Exception as exc:
                    print("Progress unavailable", k, repr(exc), flush=True)
                    progress = {}
            event("dispatch", "evaluating", arm=k, counts=counts(k), runner=proc.pid)
            time.sleep(15)
    if paused(k):
        return
    if counts(k) != {"done": 259}:
        raise RuntimeError((k, counts(k)))
    with (base / "publish.lock").open("a") as out:
        fcntl.flock(out, fcntl.LOCK_EX)
        publish(k)


def claim(k):
    # A shared symlink assigns each endpoint to one host-local SQLite store.
    marker = folder(k) / "dispatch-owner"
    identity = worker + "-" + socket.gethostname()
    try:
        marker.symlink_to(identity)
    except FileExistsError:
        return marker.is_symlink() and os.readlink(marker) == identity
    return True


def stage(k):
    path = db(k)
    if path.exists():
        return
    if (folder(k) / "dispatch-owner").is_symlink() and os.readlink(folder(k) / "dispatch-owner") == worker + "-" + socket.gethostname():
        raise RuntimeError(f"Missing local database for assigned endpoint {k}")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".staging")
    shutil.copyfile(folder(k) / "state.backup.sqlite", tmp)
    tmp.replace(path)


def main():
    global worker, training, num_gpus, collector_only
    parser = argparse.ArgumentParser()
    parser.add_argument("--num-gpus", type=int, default=8)
    parser.add_argument("--after-training", choices=["s24-rtx-t12", "s24-rtx-t24"])
    parser.add_argument("--collector-only", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    training, num_gpus, collector_only = args.after_training, args.num_gpus, args.collector_only
    if num_gpus < 1 or (training and collector_only):
        parser.error("invalid GPU count or conflicting dispatcher modes")
    if training:
        worker += "-" + training
    lock = (base / (worker + ".lock")).open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if training or collector_only:
        for k in order:
            stage(k)
    jobs = [j for k in order for j in check(k)]
    assert not check_artifact_isolation(jobs, repo)
    assert arms == json.loads((base / "inventory.json").read_text())
    print("preflight", len(jobs), "jobs", flush=True)
    if args.check:
        return
    with cf.ThreadPoolExecutor(1) as pool:
        future = None
        while True:
            if not training and (future is None or future.done()):
                if future is not None:
                    try:
                        future.result()
                    except Exception:
                        traceback.print_exc()
                future = pool.submit(collect)
            remaining = [k for k in order if not (folder(k) / "report20.json").exists()]
            if not remaining:
                event("dispatch", "complete")
                return
            eligible = [
                k
                for k in remaining
                if ready(k) and not (folder(k) / "dispatch-error.json").exists()
            ]
            phase = (
                "collecting" if collector_only else
                ("waiting_for_training" if training else "waiting_for_qwen")
                if reserved()
                else "waiting_for_gpu"
                if not free()
                else "waiting_for_checkpoint"
            )
            if (base / "hold").exists():
                phase = "paused"
            event("dispatch", phase, ready=eligible, remaining=remaining)
            if eligible and phase == "waiting_for_checkpoint":
                try:
                    for k in eligible:
                        if not paused(k) and claim(k):
                            launch(k)
                            break
                except Exception:
                    traceback.print_exc()
                    atomic_write(
                        folder(k) / "dispatch-error.json",
                        dict(error=traceback.format_exc(), time=time.time()),
                    )
            time.sleep(60)


if __name__ == "__main__":
    main()
