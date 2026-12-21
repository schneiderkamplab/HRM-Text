"""One standalone production plan per ULT endpoint. No dispatch before parity."""

from pathlib import Path
import csv, json, sys, yaml, collections
from eval_scheduler.store import SQLiteJobStore, _validate_graph
from eval_scheduler.model import Job, JobStatus
from eval_scheduler.progress_policy import normalize_jobs
from eval_scheduler.preflight import check_job, check_artifact_isolation
from eval_scheduler.artifact_flow import check_artifact_flow
from training_suspend.protocol import atomic_write

repo = Path(__file__).resolve().parents[2]
scripts = Path(__file__).resolve().parent
base = repo / "logs/training/ult-report20"
prior = next((repo / "logs/scheduler").glob("external-prelude-9b-sft-v3-*dfm-full"))
previous = prior.name.removeprefix("external-").removesuffix("-dfm-full")
standard = "BoolQ Winogrande HellaSwag MMLU ARC DROP GSM8k MATH".split()
dfm = "govreport humaneval dala gec_dala piqa multi_wiki_qa wmt24pp_en_da nordjyllandnews ifeval-da".split()
extra = ["ult_angry_tweets", "ult_daisy", "ult_hellaswag_da"]


def folder(k):
    return repo / "logs/scheduler" / ("ult20-" + k + "-50k-ema")


def db(k):
    return Path("/var/tmp") / folder(k).name / "jobs.sqlite"


def inventory():
    groups = {}
    for node in ["a0", "mm", "b", "z", "new", "pp", "zz", "bbb", "four", "five", "sixb", "seven"]:
        for j in json.loads(
            (repo / "logs/training/ult-20261220-alltrain" / (node + ".json")).read_text()
        ):
            k = j["name"].split("-")[2].replace("transformer", "t")
            assert k not in groups
            groups[k] = dict(name=j["name"], node=node)
    assert len(groups) == 28
    return groups


def build(k, name, rows):
    p = folder(k)
    p.mkdir(exist_ok=True)
    model = base / "exports" / name
    model.mkdir(exist_ok=True)
    slug = p.name
    jobs = []
    for task in standard + dfm + extra:
        src = "dala" if task in extra else task
        families = ["standard"] if task in standard else ["dfm", "dfm_ifeval"]
        subset = [x for x in rows if x["name"] == src and x["family"] in families]
        assert subset and sum(x["action"].startswith("merge_") for x in subset) == 1, (
            task
        )
        ids = {
            x["job_id"]: f"{slug}-{task}-{x['action']}-{x['shard'] or 'all'}"
            for x in subset
        }
        for x in subset:
            row = Job.from_row(x)

            def adapt(t):
                return (
                    t.replace(str(prior), str(p))
                    .replace(previous, slug)
                    .replace("step_0", "step_50000")
                    .replace("/dala/", f"/{task}/")
                )

            m = json.loads(
                adapt(
                    json.dumps(row.metadata).replace(
                        row.metadata["external_model"], str(model)
                    )
                )
            )
            m.update(
                external_model=str(model),
                external_served_model_name=slug,
                ckpt_path=str(model),
                model_prefix=slug,
                release_model_name=slug,
                plan_dir=str(p),
                ckpt_tag="step_50000",
                checkpoint_tag="step_50000",
                eval_step=50000,
                eval_epoch=50000 / 510411,
                wandb_run_id=slug,
                wandb_run_name=slug,
                log_wandb=False,
                local_publication=True,
                archive_generations=True,
                dfm_evals_dir=str(repo / "dfm-evals"),
                vllm_python=str(scripts / "serve"),
                vllm_gpu_memory_utilization=0.95,
                vllm_max_model_len=16384,
                standard_config=str(base / "standard.yaml"),
                port_base=51400,
                vllm_extra_args="--enforce-eager --no-enable-prefix-caching --max-num-seqs 1024 --max-num-batched-tokens 16384 --generation-config vllm",
            )
            assert not m.get("judge_server_model")
            if task in extra + ["govreport", "nordjyllandnews"]:
                m.pop("dfm_task_args", None)
                m.update(
                    dfm_single_tasks_config=str(base / "extra.yaml"), dfm_suite=task
                )
            deps = tuple(ids[d] for d in row.deps if d in ids)
            assert bool(deps) == (not x["action"].startswith("eval_")), (
                task,
                x["action"],
                deps,
            )
            log = adapt(row.log_dir)
            if x["action"].startswith("merge_"):
                log = str(p / "results/merges" / task)
            jobs.append(
                row.with_updates(
                    job_id=ids[x["job_id"]],
                    name=task,
                    metadata=m,
                    log_dir=log,
                    deps=deps,
                    status=JobStatus.PENDING,
                    attempt=0,
                )
            )
    # Start long Danish IFEval generations alongside short standard shards.
    jobs.sort(key=lambda job: job.action.value != "eval_dfm_ifeval")
    jobs = normalize_jobs(jobs)
    _validate_graph(jobs)
    assert len({j.name for j in jobs}) == 20
    errors = check_artifact_flow(jobs, repo) + [
        e for j in jobs for e in check_job(j, repo)
    ]
    if errors:
        raise ValueError((len(errors), errors[:2]))
    return jobs


def main():
    assert (
        "return [log for log in logs if log is not None]"
        in next(
            (repo / "dfm-evals/.venv/lib").glob(
                "python*/site-packages/inspect_ai/log/_file.py"
            )
        ).read_text()
    )
    standard_yaml = yaml.safe_load(
        (repo / "evaluation/config/external_chat_benchmarking.yaml").read_text()
    )
    for item in standard_yaml["benchmarks"]:
        item.pop("special_shots", None)
    (base / "standard.yaml").write_text(yaml.safe_dump(standard_yaml, sort_keys=False))
    sets = {}
    for task in extra + ["govreport", "nordjyllandnews"]:
        entry = "report_danish" if task in extra else "report_summary"
        sets[task] = dict(
            description=task,
            tasks=[
                dict(
                    name=str(scripts / "paper_tasks.py") + "@" + entry,
                    args=["-T", "kind=" + task.removeprefix("ult_")],
                )
            ],
            args=["--model", "{{target_model}}", "--temperature", "0"],
        )
    (base / "extra.yaml").write_text(yaml.safe_dump(dict(sets=sets)))
    csv.field_size_limit(30000000)
    with (prior / "plan.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    groups = {k: build(k, v["name"], rows) for k, v in inventory().items()}
    errors = check_artifact_isolation(
        [j for jobs in groups.values() for j in jobs], repo
    )
    assert not errors, errors[:2]
    print(len(groups), collections.Counter(j.action for j in groups["a01"]))
    if "--publish" in sys.argv:
        for k, jobs in groups.items():
            path = db(k)
            path.parent.mkdir(exist_ok=True)
            s = SQLiteJobStore(path)
            if not s.load_jobs():
                s.import_jobs(jobs, preserve_runtime=False)
            assert s.load_jobs() == jobs
            p = folder(k)
            s.export_tsv(p / "plan.tsv")
            s.backup(p / "state.backup.sqlite")
            atomic_write(p / "database.json", dict(database=str(path)))
        atomic_write(base / "inventory.json", inventory())


if __name__ == "__main__":
    main()
