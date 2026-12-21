"""Upgrade untouched ULT20 plans on each independent SQLite host."""
from pathlib import Path
import argparse, tempfile, shutil
from scripts.ult_report import dispatch as d


def mixed(jobs):
    long = [j for j in jobs if j.action.value == "eval_dfm_ifeval"]
    short = [j for j in jobs if j.action.value == "eval_standard"]
    assert len(long) == 32 and len(short) == 85
    head = []
    for i in range(8):
        head.extend(long[4*i:4*i+4] + short[6*i:6*i+6])
    ids = {j.job_id for j in head}
    assert len(ids) == 80 and all(not j.deps for j in head)
    return head + [j for j in jobs if j.job_id not in ids]


def candidate(old):
    jobs = []
    for j in mixed(old):
        args = j.metadata["vllm_extra_args"].replace("--max-num-seqs 128 ", "--max-num-seqs 1024 ")
        assert "--max-num-seqs 1024 " in args and "--max-num-batched-tokens 16384" in args
        jobs.append(j.with_updates(metadata=dict(j.metadata, vllm_extra_args=args)))
    jobs = d.normalize_jobs(jobs)
    d._validate_graph(jobs)
    errors = d.check_artifact_flow(jobs, d.repo) + [e for j in jobs for e in d.check_job(j, d.repo)]
    if errors:
        raise ValueError(errors[:2])
    return jobs


def pristine(k):
    s, p = d.SQLiteJobStore(d.db(k)), d.folder(k)
    assert not s.get_admin_lock() and not d.stop_requested(p)
    assert not (p / "dispatch-owner").is_symlink() and not (p / "runner.log").exists()
    jobs = s.load_jobs()
    assert len(jobs) == 259 and all(j.status == "pending" and not j.attempt for j in jobs)
    return jobs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()
    old = {k: pristine(k) for k in d.order}
    plans = {k: candidate(v) for k,v in old.items()}
    assert not d.check_artifact_isolation([j for group in plans.values() for j in group], d.repo)
    if args.publish or args.local:
        assert args.publish != args.local
        for k, jobs in plans.items():
            s, p = d.SQLiteJobStore(d.db(k)), d.folder(k)
            assert pristine(k) == old[k]
            if args.local:
                with tempfile.TemporaryDirectory() as tmp:
                    snapshot = shutil.copyfile(p / "state.backup.sqlite", Path(tmp) / "copy.sqlite")
                    assert d.SQLiteJobStore(snapshot).load_jobs() == jobs
            backup = (p if args.publish else d.db(k).parent) / "before-rtx-mix.sqlite"
            if not backup.exists():
                s.backup(backup)
            s.import_jobs(jobs, preserve_runtime=True)
            assert s.load_jobs() == jobs
            if args.publish:
                s.export_tsv(p / "plan.tsv")
                s.backup(p / "state.backup.sqlite")
    print("verified", len(plans), "plans", sum(map(len,plans.values())), "jobs")


if __name__ == "__main__":
    main()
