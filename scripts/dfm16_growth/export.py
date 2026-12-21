"""Create a replacement candidate for the v13 writing suffix plus verified direct repairs."""

from collections import Counter
from unittest.mock import patch

from dfm12.io import file_hash, rows
from scripts.dfm16_growth import repair, review, stress
from scripts.dfm16_growth.draft import OLD, ROOT, briefs, w
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v13 import verify
from scripts.dfm16_v13.expansion import collection as c
from scripts.dfm16_v13.expansion import writing_export as export
from scripts.dfm16_v13.expansion.diversity import profile

NAME = "growth-01"


def select():
    parent = stress.old()
    data = review.edition()
    math = repair.build()
    b = briefs()
    audit = stress.cases()
    pins = {}
    with patch.object(w, "OUT", ROOT):
        for name, expected in [
            ("briefs", b),
            ("blind", w.blind(b)),
            ("edition", data),
            ("repairs", math),
        ]:
            path = ROOT / f"{name}.jsonl"
            if list(rows(path)) != expected:
                raise ValueError(name)
            pins[path.name] = file_hash(path)
    votes = {}
    with patch.object(verify, "ROOT", ROOT):
        for m in w.MODELS:
            for l, prompt in w.STYLE.items():
                verify.verify_batch("draft-" + l, m, prompt, w.items(b, l), pins, True)
            for tag, prompt, items in [
                *review.jobs(data),
                ("stress", stress.PROMPT, c.batch(audit)),
                ("math", repair.PROMPT, c.batch(math)),
            ]:
                votes[tag, m] = verify.verify_batch(tag, m, prompt, items, pins)
    flags = c.screen(data + math, parent + w.exp.reference())
    flags[parent[32]["id"]] = ["photographer also stopped for the photo"]
    flags[parent[30]["id"]] = ["unnatural socks substitution"]

    def check(p, tags):
        k = p["id"]
        for tag in tags:
            for m in w.MODELS:
                if votes[tag, m][k, m] != "accept":
                    flags.setdefault(k, []).append(tag + "/" + m)

    for p in parent:
        if p["group"] == "story":
            check(p, ["stress"])
    for p in data:
        check(
            p,
            ["language", "meaning"] + (["coherence"] if p["group"] == "story" else []),
        )
    for p in math:
        check(p, ["math"])
    accepted = [p for p in parent + data + math if p["id"] not in flags]
    if len(accepted) != len({p["family"] for p in accepted}):
        raise ValueError("family collision")

    def score(p):
        return all(votes["stress", m][p["id"], m] == "accept" for m in w.MODELS)

    report = {
        "prior": file_hash(OLD),
        "pins": pins,
        "held": flags,
        "training_ready": False,
        "distribution_ready": False,
        "stress": {
            label: Counter(
                "pass" if score(p) else "flag"
                for p in audit
                if ("group" in p) == edited
            )
            for label, edited in [("prior", True), ("raw", False)]
        },
        "new": Counter(
            p["language"] + "-" + p["group"]
            for p in data + math
            if p["id"] not in flags
        ),
        "kept": Counter(p["language"] + "-" + p["group"] for p in accepted),
        "diversity": {
            l: profile(
                [
                    p["messages"][1]["content"]
                    for p in accepted
                    if p["language"] == l and p["group"] == "story"
                ]
            )
            for l in w.STYLE
        },
    }
    return accepted, report


def main():
    data, report = select()
    print({k: v for k, v in report.items() if k not in ("pins", "held")}, flush=True)
    for name, batch in [
        ("writing", [p for p in data if p["group"] != "repair"]),
        ("repair", [p for p in data if p["group"] == "repair"]),
    ]:
        path = ROOT / f"{name}-messages.jsonl"
        immutable_rows(path, [{"messages": p["messages"]} for p in batch])
        report["pins"][path.name] = file_hash(path)
    immutable_rows(ROOT / f"{NAME}-packets.jsonl", data)
    path = ROOT / f"{NAME}-messages.jsonl"
    immutable_rows(path, [{"messages": p["messages"]} for p in data])
    with (
        patch.object(export, "OUT", ROOT),
        patch.object(export, "NAME", NAME),
        patch.object(export.story_loader, "ROOT", ROOT),
    ):
        render = export.render(data)
        if render["review"]:
            raise ValueError(render["review"])
        immutable(ROOT / f"{NAME}-render.json", render)
        immutable(
            ROOT / f"{NAME}-receipt.json",
            {**report, "render": render, "messages_sha256": file_hash(path)},
        )
        export.story_loader.main(NAME)
    print(len(data), len(render["targets"]), render["labels"])


if __name__ == "__main__":
    main()
