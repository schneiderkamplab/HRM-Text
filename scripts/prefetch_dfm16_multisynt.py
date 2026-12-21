"""Fetch the frozen native shards and build reference indexes ahead of GPU work."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from scripts.prepare_dfm16_multisynt_capped import ROOT, adapter
from dfm12.io import load, write_json

def prepare(job):
    adapter.fetch(job['repo'], job['revision'], job['file'])
    db = adapter.english_index(job)
    if db is not None:
        db.close()

if __name__ == '__main__':
    adapter.ROOT = ROOT
    jobs = load(ROOT / 'file-plan.json')['jobs']
    errors = []
    with ThreadPoolExecutor(max_workers=12) as pool:
        pending = {pool.submit(prepare, job): job for job in reversed(jobs)}
        for count, future in enumerate(as_completed(pending), 1):
            try:
                future.result()
            except Exception as error:
                errors.append(dict(file=pending[future]['file'], error=type(error).__name__))
            write_json(ROOT / 'prefetch-status.json', dict(completed=count, total=len(jobs), errors=errors))
