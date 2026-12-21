"""Measure editor yield on every parsed proposal, including model vetoes."""

import sys
from collections import Counter
from functools import partial

from scripts.dfm16_quota import admit, recheck
from scripts.dfm16_quota import copyedit as c
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.supplement import HERE, register


def reconcile(paths, lang):
    folder = c.ROOT / lang
    file = HERE / f"copy-{lang}.txt"
    labels = admit.notes(file)
    paths.extend([file, HERE / "edited.py", HERE / "copyedit.py", HERE / "recheck.py"])
    paths.extend(p for p in folder.rglob("*") if p.is_file())
    data = recheck.drafts(lang)
    findings = {p["id"]: n for p, n in c.inputs(lang)}
    checks = [s.old.build.verify_votes(*j) for j in s.jobs(folder, data, lang)]
    if len(checks) != 2:
        raise ValueError("axes")
    survivors = []
    stats = Counter()
    for i, p in enumerate(data):
        label, note = labels.pop((lang, i))
        votes = [v[p["id"]] for v in checks]
        ok = s.old.build.eligible(p, votes) == "edited"
        if ok:
            survivors.append(p)
        stats[ok, label] += 1
        if p["parent"] not in findings or p["language"] != lang:
            raise ValueError("source mismatch")
        if label == "pass" and p["messages"][1]["content"].startswith(
            p["messages"][0]["content"].split("\n\n")[-1]
        ):
            raise ValueError("prompt echo")
        yield (
            p,
            {
                "lang": lang,
                "index": i,
                "parent": p["parent"],
                "id": p["id"],
                "author": p["author"],
                "finding": findings[p["parent"]],
                "manual": label,
                "note": note,
                "votes": votes,
            },
        )
    if labels or survivors != s.read(folder / "manual.jsonl"):
        raise ValueError("coverage")
    print(stats, flush=True)


if __name__ == "__main__":
    lang = sys.argv[1]
    if lang not in ("da", "en"):
        raise ValueError(lang)
    register("copy_" + lang, partial(reconcile, lang=lang))
