"""Require a recorded editorial decision for every unanimous survivor in each completed shard."""

import sys
from pathlib import Path

from dfm12.io import file_hash
from scripts.dfm16_quota import account
from scripts.dfm16_quota import screen as s

HERE = Path("scripts/dfm16_quota")


def notes(path):
    out = {}
    for line in path.read_text().splitlines():
        lang, i, action, reason = line.split(maxsplit=3)
        key = (lang, int(i))
        if key in out or action not in ("pass", "edit", "hold"):
            raise ValueError(line)
        out[key] = (action, reason)
    return out


def reconcile(lang, start, labels):
    data = s.ordered(s.untouched(), lang)
    if data != s.read(s.ROOT / f"{lang}.jsonl"):
        raise ValueError("deck")
    batch = data[start : start + 256]
    folder = s.ROOT / f"{start:05}-{lang}"
    checks = [s.old.build.verify_votes(*j) for j in s.jobs(folder, batch, lang)]
    if not batch or start % 256 or len(checks) != 2:
        raise ValueError("axes")
    for i, p in enumerate(batch, start):
        votes = [c[p["id"]] for c in checks]
        if s.old.build.eligible(p, votes) != "intact":
            continue
        action, reason = labels[lang, i]
        yield (
            p,
            {
                "lang": lang,
                "index": i,
                "id": p["id"],
                "votes": votes,
                "manual": action,
                "note": reason,
            },
        )


def revisions(labels):
    from scripts.dfm16_quota import edit

    batch = list(edit.data())
    if batch != s.read(edit.ROOT / "drafts.jsonl"):
        raise ValueError("revisions")
    checks = [s.old.build.verify_votes(*j) for j in s.jobs(edit.ROOT, batch, "da")]
    if len(checks) != 2:
        raise ValueError("checks")
    decisions = {}
    for line in (HERE / "patch01.txt").read_text().splitlines():
        i, label, note = line.split(maxsplit=2)
        if int(i) in decisions or label not in ("pass", "hold"):
            raise ValueError(line)
        decisions[int(i)] = label, note
    if set(decisions) != {p["review_index"] for p in batch}:
        raise ValueError("coverage")
    for p in batch:
        i = p["review_index"]
        if labels["da", i][0] == "pass":
            raise ValueError("already clean")
        label, note = decisions[i]
        votes = [c[p["id"]] for c in checks]
        yield (
            p,
            {
                "lang": "da",
                "index": i,
                "id": p["id"],
                "parent": p["parent"],
                "votes": votes,
                "manual": label,
                "note": note,
            },
        )


def main(tag):
    base = account.current()
    folder = s.ROOT / "admitted" / tag
    folder.mkdir(exist_ok=True, parents=True)
    seen = s.old.blocked()
    for p in base:
        seen.update(s.old.marks(p))
    ledger = []
    data = []
    labels = notes(HERE / "notes.tsv")
    paths = [s.ROOT / "pilot/manifest.jsonl", HERE / "account.py", HERE / "admit.py"]
    for part in tag.split("+"):
        if part == "editorial-01":
            stream = revisions(labels)
            paths.extend(
                HERE / name for name in ("patch01.txt", "patch01.py", "edit.py")
            )
        else:
            start, lang = part.split("-")
            if part != f"{int(start):05}-{lang}" or lang not in ("da", "en"):
                raise ValueError(part)
            stream = reconcile(lang, int(start), labels)
        for p, r in stream:
            r["action"] = r["manual"]
            if r["manual"] == "pass":
                if s.old.build.eligible(p, r["votes"]) not in ("edited", "intact"):
                    r["action"] = "review-disagreement"
                elif s.old.marks(p) & seen:
                    r["action"] = "duplicate"
                else:
                    seen.update(s.old.marks(p))
                    r["action"] = "selected"
                    data.append(p)
            ledger.append(r)
        paths.extend(
            x
            for x in (s.ROOT / part).rglob("*")
            if x.is_file() and x.name != "manual.jsonl"
        )
    s.write(folder / "ledger.jsonl", ledger)
    print(account.count(base + data), flush=True)
    if data:
        s.old.export(data, folder / "selected")
    m = folder / "manifest.jsonl"
    paths.extend(x for x in folder.rglob("*") if x.is_file() and x != m)
    s.write(m, [{"path": str(x), "sha256": file_hash(x)} for x in sorted(paths)])


if __name__ == "__main__":
    main(sys.argv[1])
