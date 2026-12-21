"""Opt-in bounded eval execution; exact-claim cancellation, never GPU restoration."""
from contextlib import contextmanager
import json
from pathlib import Path
import threading
import time

from .cluster_protocol import atomic_json
from .inference_progress import sample_runtime
from .ownership import JobCancelled


class ProgressClock:
    def __init__(self, now, *, startup_seconds, idle_seconds, max_seconds):
        self.started = self.progress = now
        self.startup, self.idle, self.maximum = startup_seconds, idle_seconds, max_seconds
        self.counters = {}

    def check(self, now, counters):
        # A new server's pre-existing count is not progress by this claim.
        if any(key in self.counters and value > self.counters[key]
               for key, value in counters.items()):
            self.progress = now
        self.counters.update(counters)
        if now - self.started >= self.maximum:
            return 'evaluation wall-clock limit exceeded'
        if now - self.started >= self.startup and now - self.progress >= self.idle:
            return 'no inference progress within evaluation limit'
        return None


@contextmanager
def evaluation_guard(plan_dir, job, token, pool):
    path = Path(plan_dir) / 'eval-liveness.json'
    if not path.exists():
        yield
        return
    config = json.loads(path.read_text())
    limits = {key: float(config[key]) for key in ('startup_seconds', 'idle_seconds', 'max_seconds')}
    if any(value <= 0 or value == float('inf') or value != value for value in limits.values()):
        raise ValueError('Evaluation liveness limits must be finite and positive')
    clock = ProgressClock(time.monotonic(), **limits)
    stop = threading.Event()
    expired = []
    cancel_path = Path(plan_dir) / 'watchdog-cancel' / (token + '.json')

    def monitor():
        while not stop.wait(5):
            try:
                counters, errors = sample_runtime({'shared': pool.snapshot_state()}, {job.job_id})
            except Exception as exc:
                counters, errors = {}, [str(exc)]
            reason = clock.check(time.monotonic(), counters)
            if reason:
                expired.append(reason)
                atomic_json(cancel_path, dict(token=token, job_id=job.job_id,
                    reason=reason, owner='eval-liveness', time=time.time(), metrics_errors=errors))
                return
    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()
    try:
        yield
        if expired:
            raise JobCancelled(expired[0])
    finally:
        stop.set()
        thread.join(timeout=30)
