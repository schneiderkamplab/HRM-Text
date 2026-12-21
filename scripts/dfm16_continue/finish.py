"""Reconcile both rounds against the exact text reviewed."""
from collections import Counter
from pathlib import Path

from dfm12.io import file_hash
from scripts.dfm16_continue.danish import (
    MANIFEST,
    OUT,
    ROOT,
    D,
    candidates,
    jobs,
    read,
    revisions,
    variety,
    write,
)
from scripts.dfm16_rescue import build
from scripts.dfm16_ten.edition import export, normalized
from scripts.dfm16_v13.experiment import reference

HERE = Path("scripts/dfm16_continue")
JURY = OUT / "manifest.jsonl"


def marks(p):
    q, s = p["messages"][:2]
    return {
        ("family", p["family"]),
        ("prompt", normalized(q["content"])),
        *(("span", g) for g in build.grams(s["content"], 9)),
    }


def blocked():
    old = reference() + read(variety.FOLDER / "selected/edition-packets.jsonl")
    source = read(D / "selection.jsonl")
    test = [
        source[r["line"] - 1]
        for r in read(variety.FOLDER / "ledger.jsonl")
        if r["action"] == "evaluation"
    ]
    if (len(old), len(test)) != (395, 600):
        raise ValueError((len(old), len(test)))
    return set().union(*(marks(p) for p in old + test))


def reconcile(folder, data, labels):
    write(folder / "candidates.jsonl", data)
    reviews = {}
    for line in (HERE / labels).read_text().splitlines():
        i, label, note = line.split(maxsplit=2)
        if int(i) in reviews or label not in ("pass", "hold", "revise"):
            raise ValueError(line)
        reviews[int(i)] = (label, note)
    if set(reviews) != {p["review_index"] for p in data}:
        raise ValueError(labels)
    checks = [build.verify_votes(*job) for job in jobs(data, folder)]
    if len(checks) != 2:
        raise ValueError("missing axis")
    for p in data:
        i = p["review_index"]
        label, note = reviews[i]
        votes = [v[p["id"]] for v in checks]
        yield {
            "index": i,
            "id": p["id"],
            "parent": p["parent"],
            "manual": label,
            "note": note,
            "votes": votes,
            "automated": build.eligible(p, votes),
        }


def select(r, p, seen):
    if r["manual"] != "pass":
        return r["manual"]
    if r["automated"] != "edited":
        return r["automated"]
    keys = marks(p)
    if keys & seen:
        return "duplicate"
    seen.update(keys)
    return "selected"


def main():
    if (
        file_hash(JURY)
        != "c354ba1b7c2785fd7b6e65f1751f48fd02dc2c31602b7d199458c173cc770a3c"
    ):
        raise ValueError("jury")
    build.check_manifest()
    data = list(candidates())
    second = list(revisions(data))
    ledger = list(reconcile(ROOT, data, "decisions.txt"))
    if {r["id"] for r in ledger if r["manual"] == "revise"} != {
        p["previous"] for p in second
    }:
        raise ValueError("revisions")
    ledger.extend(reconcile(ROOT / "second", second, "second.txt"))
    seen = blocked()
    selected = []
    for r, p in zip(ledger, data + second, strict=True):
        r["action"] = select(r, p, seen)
        if r["action"] == "selected":
            selected.append(p)
    print(Counter((r["action"], r["automated"]) for r in ledger), flush=True)
    write(ROOT / "ledger.jsonl", ledger)
    export(selected, ROOT / "selected")
    manifest = ROOT / "manifest.jsonl"
    paths = [
        MANIFEST,
        JURY,
        Path("tests/test_dfm16_continue.py"),
        *HERE.glob("*.py"),
        *HERE.glob("*.txt"),
        *(p for p in ROOT.rglob("*") if p.is_file() and p != manifest),
    ]
    write(manifest, [{"path": str(p), "sha256": file_hash(p)} for p in sorted(paths)])


if __name__ == "__main__":
    main()
