"""Publish only complete, equally weighted report tasks with sample-count checks."""

import json, statistics, csv
from scripts.ult_report.plans import inventory, folder, base, standard, atomic_write

english = "BoolQ Winogrande HellaSwag MMLU ARC DROP govreport".split()
mathcode = ["GSM8k", "MATH", "humaneval"]
danish = "ult_angry_tweets dala gec_dala piqa ult_daisy multi_wiki_qa wmt24pp_en_da nordjyllandnews ifeval-da ult_hellaswag_da".split()
tasks = english + mathcode + danish
counts = dict(
    zip(
        tasks,
        [
            3270,
            1267,
            10042,
            14042,
            1172,
            9536,
            500,
            1319,
            5000,
            164,
            1047,
            2048,
            1024,
            108,
            592,
            2048,
            960,
            500,
            541,
            2048,
        ],
        strict=True,
    )
)
keys = dict(
    zip(
        ["govreport", "humaneval"] + danish,
        [
            "rouge1/mean",
            "verify_sanitized/accuracy",
            "accuracy",
            "linguistic-acceptability/dfm_evals_macro_f1",
            "exact_match/mean",
            "piqa_scorer/accuracy",
            "exact_match/mean",
            "exact_match/mean",
            "chrf3pp/mean",
            "chrf3pp/mean",
            "instruction_following/prompt_strict_acc",
            "accuracy",
        ],
        strict=True,
    )
)


def read(p, t):
    if t in standard:
        f = p / "log_root/standard_shards" / t / "merged_metrics.json"
    elif t == "ifeval-da":
        f = p / "dfm_log_root/merged_ifeval_da_metrics.json"
    else:
        f = p / "dfm_log_root" / t / "merged_metrics.json"
    data = json.loads(f.read_text())
    m = data["metrics"]
    if t in standard:
        n = (
            sum(v for k, v in m.items() if "/n_" in k)
            if t == "MMLU"
            else m[f"eval/{t}/n"]
        )
        key = f"eval/{t}/" + ("f1" if t == "DROP" else "acc")
    else:
        n = data["num_samples"]
        key = "dfm_eval/" + t.replace("wmt24pp_en_da", "wmt24pp-en-da") + "/" + keys[t]
    value = m[key] * (1 if t == "nordjyllandnews" else 100)
    if n != counts[t] or not 0 <= value <= 100:
        raise ValueError((t, n, value))
    return value


def publish(k):
    p = folder(k)
    x = {t: read(p / "results", t) for t in tasks}
    row = {
        "arm": k,
        "step": 50000,
        **{
            d: statistics.mean(x[t] for t in ts)
            for d, ts in [
                ("Overall", tasks),
                ("English", english),
                ("Math/Code", mathcode),
                ("Danish", danish),
            ]
        },
        **x,
    }
    atomic_write(p / "report20.json", row)
    rows = [
        json.loads(f.read_text())
        for label in inventory()
        if (f := folder(label) / "report20.json").exists()
    ]
    tmp = base / "scores.tmp"
    with tmp.open("w") as stream:
        w = csv.DictWriter(stream, fieldnames=row.keys())
        w.writeheader()
        w.writerows(sorted(rows, key=lambda a: -a["Overall"]))
    tmp.replace(base / "scores.csv")
