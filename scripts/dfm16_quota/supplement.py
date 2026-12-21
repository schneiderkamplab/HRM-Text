"""Append manually adjudicated repairs under the existing receipt lock."""

import fcntl
import sys

from dfm12.io import file_hash
from scripts.dfm16_quota import admit, third
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.edition import BOOK, HERE, replay
from scripts.dfm16_quota.status import TARGET, count


def title_repairs(paths):
    labels = admit.notes(HERE / "patch03.txt")
    paths.extend(HERE / name for name in ["patch03.txt", "patch03.py", "third.py"])
    paths.extend(p for p in third.ROOT.rglob("*") if p.is_file())
    for lang in ("da", "en"):
        folder = third.ROOT / lang
        data = list(third.candidates(lang))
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


def register(tag, stream):
    if not tag.isidentifier():
        raise ValueError(tag)
    with (BOOK / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        base, seen, parent = replay()
        totals = count(base)
        folder = BOOK / tag
        if folder.exists():
            raise ValueError("already exists")
        paths = [
            HERE / name
            for name in ("supplement.py", "edition.py", "total.py", "admit.py")
        ]
        stream = stream(paths)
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
    if sys.argv[1:] != ["third"]:
        raise ValueError("unknown batch")
    register("third", title_repairs)
