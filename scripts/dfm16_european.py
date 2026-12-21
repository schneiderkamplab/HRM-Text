"""Plan caps on sealed DFM16 draws. No resampling or redistribution."""

import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

BASE = Path("data/sampled_dfm16_story5_v1")
OUT = Path("reports/dfm16/european")
ULTRA = "openbmb/UltraData-SFT-2605"
EXCLUDE = ["ar", "fa", "he", "hi", "id", "ja", "ko", "tr", "vi", "zh"]
FLAN = re.compile(
    r"(?:^|[_-])(?:gu|so|tl|ig|kn|ht|alt|wiki_cloze_or|wiki_cloze_as|ar|fa|he|hi|ja|ko|tr|vi|zh|th|yo|guj|khm|lo|sw|bn|ta|te|ur|ml|mr|pa|zhcn|zh_tw|chinese|japanese|korean|arabic|persian|hindi|vietnamese|indonesian|turkish|thai|swahili|bengali|gujarati|oriya|tamil|malayalam|marathi|telugu|punjabi|urdu|yoruba|xhosa|xhosanavy|menyo20k|pib_translation)(?:[_.-]|$)"
)


def group(source):
    s = source.lower()
    name = s.split("__")[0].split("/")[-1]
    if source == ULTRA:
        return "ultradata"
    if name.startswith(("dfm13_", "dfm14_", "dfm14-", "dfm16-")):
        for code in re.split("[-_]", name):
            if code in EXCLUDE:
                return "zero_" + code
    if name == "nemotron_multilingual" and (m := re.search("_(ja|zh)_translated", s)):
        return "zero_" + m[1]
    if name.startswith(
        ("flan", "sapient-synth-flan", "posttrain_natural_instructions")
    ) and FLAN.search(s):
        return "zero_flan"
    if re.search(
        "denoising|span[-_]filling|prefix[-_]continuation|paragraph[-_]reordering|text-block-reordering",
        name,
    ):
        return "reconstruction"
    if name.startswith(("dfm12-text-", "dfm12-dynaword-")) or name.endswith(
        ("-dynaword-r1",)
    ):
        return "text_transform"
    if name.startswith(
        ("transformations-", "dfm11-folketingets-dokumenter-error-correction")
    ):
        return "editing"
    if "dala_v2" in name or name.startswith("dfm12-dala-"):
        return "dala"
    return "inherit"


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    plan = {
        "parent": str(BASE),
        "excluded_codes": EXCLUDE,
        "redistribute": False,
        "ultradata_language_caps": {"en": "inherit", "zh": 0, "unknown": 0},
        "unit": "maximum inherited draws",
        "epochs": {},
    }
    ultra = json.loads((OUT / "ultradata.json").read_text())
    for i in range(3):
        folder = BASE / f"epoch_{i}"
        inventory = folder / "inventory.csv"
        tally = {}
        with inventory.open() as f, (OUT / f"caps-{i}.csv").open("w") as out:
            w = csv.writer(out)
            w.writerow(
                [
                    "stage",
                    "response_source",
                    "group",
                    "parent_rows",
                    "language_only",
                    "posttrain",
                    "no_transform",
                    "source_only_fallback",
                ]
            )
            for r in csv.DictReader(f):
                source = r["response_source"]
                g = group(source)
                n = int(r["rows"])
                keep = 0 if g.startswith("zero_") else n
                transform = g in {"reconstruction", "text_transform"}
                w.writerow(
                    [
                        r["stage"],
                        source,
                        g,
                        n,
                        keep,
                        keep // 10 if transform else keep,
                        0 if transform else keep,
                        0 if transform or g == "ultradata" else keep,
                    ]
                )
                tally.setdefault(g, Counter()).update(
                    rows=n,
                    tokens=int(r["sampled_tokens"]),
                    response_tokens=int(r["response_tokens"]),
                )
        ref = json.loads((folder / "review.json").read_text())
        assert all(
            sum(a[k] for a in tally.values()) == ref[k]
            for k in ("rows", "tokens", "response_tokens")
        )
        estimates = {}
        for profile, fraction in (
            ("language_only", 1),
            ("posttrain", 0.1),
            ("no_transform", 0),
            ("source_only_fallback", 0),
        ):
            totals = Counter()
            for group_name, counts in tally.items():
                if group_name.startswith("zero_"):
                    continue
                for k, count in counts.items():
                    weight = 1
                    if group_name in {"reconstruction", "text_transform"}:
                        weight = fraction
                    if group_name == "ultradata":
                        weight = (
                            0
                            if profile == "source_only_fallback"
                            else ultra["en"][k] / sum(v[k] for v in ultra.values())
                        )
                    totals[k] += count * weight
            estimates[profile] = {k: round(v) for k, v in totals.items()}
        plan["epochs"][i] = {
            "estimates": estimates,
            "inventory_sha256": hashlib.sha256(inventory.read_bytes()).hexdigest(),
            "groups": tally,
        }
    (OUT / "summary.json").write_text(json.dumps(plan, indent=2) + "\n")
    for g, v in plan["epochs"][0]["groups"].items():
        print(g, v["tokens"], v["response_tokens"])


if __name__ == "__main__":
    main()
