"""Reconcile Danish line edits against the original findings and both journals."""

from scripts.dfm16_quota import admit, fourth
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.supplement import HERE, register


def repaired(paths):
    labels = admit.notes(HERE / "patch04.txt")
    findings = admit.notes(HERE / "notes.tsv")
    paths.extend(
        HERE / name for name in ("patch04.txt", "patch04.py", "fourth.py", "lines.py")
    )
    folder = fourth.ROOT
    paths.extend(p for p in folder.rglob("*") if p.is_file())
    data = list(fourth.data())
    if data != s.read(folder / "drafts.jsonl"):
        raise ValueError("draft drift")
    checks = [s.old.build.verify_votes(*j) for j in s.jobs(folder, data, "da")]
    if len(checks) != 2:
        raise ValueError("axes")
    for p in data:
        i = p["review_index"]
        label, note = labels.pop(("da", i))
        action, finding = findings["da", i]
        if action != "edit":
            raise ValueError(i)
        yield (
            p,
            {
                "lang": "da",
                "index": i,
                "parent": p["parent"],
                "id": p["id"],
                "manual": label,
                "note": note,
                "finding": finding,
                "votes": [v[p["id"]] for v in checks],
            },
        )
    if labels:
        raise ValueError("labels")


if __name__ == "__main__":
    register("fourth", repaired)
