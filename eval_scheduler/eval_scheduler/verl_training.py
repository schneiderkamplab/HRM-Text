"""Run veRL within the scheduler GPU lease and verify its FSDP checkpoint."""
from pathlib import Path
import os

def run(job, gpus):
    from .runtime import run_command
    if not gpus or len(gpus) != job.metadata["verl_world_size"]:
        raise ValueError("veRL GPU allocation disagrees with FSDP world size")
    step = job.metadata["stop_after_step"]
    root = Path(job.metadata["ckpt_path"])
    checkpoint = root / f"global_step_{step}"
    files = [checkpoint / "data.pt"]
    for rank in range(len(gpus)):
        for kind in ("model", "optim", "extra_state"):
            files.append(checkpoint / "actor" / f"{kind}_world_size_{len(gpus)}_rank_{rank}.pt")
    def ready():
        marker = root / "latest_checkpointed_iteration.txt"
        return (marker.is_file() and marker.read_text().strip()==str(step)
                and all(f.is_file() and f.stat().st_size for f in files))
    if ready():
        return 0
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=",".join(map(str,gpus)))
    rc = run_command(job.metadata["command"], log_path=Path(job.log_dir)/"verl.log", env=env)
    return rc or (0 if ready() else 4)
