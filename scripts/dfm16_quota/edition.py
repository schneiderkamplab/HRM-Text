"""Append reviewed batches to a chained registry of isolated local supplements."""

import sys
from pathlib import Path

from dfm12.io import file_hash
from scripts.dfm16_quota import admit, nextedit, total
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.status import TARGET, count

HERE = Path("scripts/dfm16_quota")
BOOK = s.ROOT / "verified"


def replay():
    data = total.current()
    seen = s.old.blocked()
    for p in data:
        seen.update(s.old.marks(p))
    parent = total.PINS
    for i, receipt in enumerate(sorted(BOOK.glob("*.jsonl"))):
        if receipt.stem != f"{i:05}":
            raise ValueError("gap")
        (r,) = s.read(receipt)
        if r["parent"] != parent:
            raise ValueError("chain")
        folder = BOOK / r["folder"]
        rows = total.a.checked(folder, r["sha256"])
        if [p["id"] for p in rows] != [
            x["id"]
            for x in s.read(folder / "ledger.jsonl")
            if x["action"] == "selected"
        ]:
            raise ValueError("ledger")
        for p in rows:
            keys = s.old.marks(p)
            if keys & seen:
                raise ValueError("duplicate")
            seen.update(keys)
            data.append(p)
        if dict(count(data)) != r["totals"]:
            raise ValueError("totals")
        parent = file_hash(receipt)
    return data, seen, parent


def title_repairs(paths):
    labels = admit.notes(HERE / "titlepatch.txt")
    paths.extend(
        HERE / name for name in ["titlepatch.txt", "titlepatch.py", "nextedit.py"]
    )
    paths.extend(p for p in nextedit.ROOT.rglob("*") if p.is_file())
    for lang in ("da", "en"):
        folder = nextedit.ROOT / lang
        data = list(nextedit.candidates(lang))
        if data != s.read(folder / "drafts.jsonl"):
            raise ValueError("draft drift")
        checks = [s.old.build.verify_votes(*j) for j in s.jobs(folder, data, lang)]
        if len(checks) != 2:
            raise ValueError("checks")
        for p in data:
            i = p["review_index"]
            label, note = labels.pop((lang, i))
            yield (
                p,
                {
                    "lang": lang,
                    "index": i,
                    "parent": p["parent"],
                    "id": p["id"],
                    "manual": label,
                    "note": note,
                    "votes": [v[p["id"]] for v in checks],
                },
            )
    if labels:
        raise ValueError("labels")


def main(tag):
    import fcntl

    BOOK.mkdir(exist_ok=True)
    with (BOOK / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        base, seen, parent = replay()
        totals = count(base)
        print("before", totals, flush=True)
        if tag == "verify":
            return
        if tag in {s.read(p)[0]["folder"] for p in BOOK.glob("*.jsonl")}:
            raise ValueError("already registered")
        paths = [HERE / "edition.py", HERE / "total.py", HERE / "admit.py"]
        if tag == "titles":
            stream = title_repairs(paths)
        else:
            start, lang = tag.split("-")
            if (
                lang not in ("da", "en")
                or tag != f"{int(start):05}-{lang}"
                or int(start) < 256
            ):
                raise ValueError(tag)
            paths.extend(
                p
                for p in (s.ROOT / tag).rglob("*")
                if p.is_file() and p.name != "manual.jsonl"
            )
            stream = admit.reconcile(lang, int(start), admit.notes(HERE / "notes.tsv"))
        data = []
        ledger = []
        for p, r in stream:
            r["action"] = r["manual"]
            if r["manual"] == "pass":
                lang = p["language"]
                if s.old.build.eligible(p, r["votes"]) not in ("edited", "intact"):
                    r["action"] = "review-disagreement"
                elif totals[lang] >= TARGET:
                    r["action"] = "reserve"
                elif seen & s.old.marks(p):
                    r["action"] = "duplicate"
                else:
                    seen.update(s.old.marks(p))
                    r["action"] = "selected"
                    data.append(p)
                    totals[lang] += 1
            ledger.append(r)
        if not data or totals != count(base + data):
            raise ValueError("selection")
        folder = BOOK / tag
        folder.mkdir(exist_ok=True)
        s.write(folder / "ledger.jsonl", ledger)
        s.old.export(data, folder / "selected")
        m = folder / "manifest.jsonl"
        paths.extend(x for x in folder.rglob("*") if x.is_file() and x != m)
        s.write(m, [{"path": str(x), "sha256": file_hash(x)} for x in sorted(paths)])
        index = len(list(BOOK.glob("*.jsonl")))
        s.write(
            BOOK / f"{index:05}.jsonl",
            [
                {
                    "parent": parent,
                    "folder": tag,
                    "sha256": file_hash(m),
                    "totals": dict(totals),
                }
            ],
        )
        print("after", totals)


if __name__ == "__main__":
    main(sys.argv[1])
