"""Exclusive cross-process lock serializing W&B writers resuming the same run.

Concurrent average writers resuming the same W&B run can allocate the same
next internal history step; the server keeps one row and the other writer's
payload is silently dropped (see wiki: dfm8 suite-average history repair
2026-07-28; dfm15 100K block 2026-11-03). Holding this lock from run resume
until finish makes the resume->log->finish section mutually exclusive per
run id. The lock is advisory (flock) and is released automatically if a
writer crashes; a hung writer blocks successors, which surfaces as a stuck
post row in the scheduler monitor.
"""
from __future__ import annotations

import configparser
from pathlib import Path
from urllib.parse import urlparse
import fcntl
import os
from contextlib import contextmanager


def validate_wandb_endpoint():
    """Reject the known web-only URL before acquiring a publication lease."""
    settings = configparser.ConfigParser()
    config_dir = Path(os.environ.get("WANDB_CONFIG_DIR", str(Path.home() / ".config/wandb")))
    settings.read([str(config_dir / "settings"), "wandb/settings"])
    endpoint = os.environ.get("WANDB_BASE_URL") or settings.get("default", "base_url", fallback="https://api.wandb.ai")
    parsed = urlparse(endpoint)
    if parsed.hostname == "forge.coreweave.com":
        raise ValueError("W&B publication is configured with the CoreWeave web UI URL. "
                         "Use https://api.wandb.ai for the existing DFM5 runs; "
                         "the web UI /wandb/graphql endpoint returns HTTP 405.")


@contextmanager
def wandb_writer_lock(run_id: str):
    validate_wandb_endpoint()
    lock_path = os.environ.get("WANDB_WRITER_LOCK", f"/tmp/wandb_writer_{run_id}.lock")
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o666)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
