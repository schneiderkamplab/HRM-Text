"""Offline qualification for the follow-up pilot. No inclusion by default."""

from pathlib import Path

from dfm12.io import digest, file_hash
from scripts.dfm16_quota import pilot as p
from scripts.dfm16_quota import repair, status
from scripts.dfm16_quota.screen import jobs, old, read, write

HERE = Path("scripts/dfm16_quota")


def replay(lang, seeds):
    folder = p.PILOT / lang
    p.verify.ROOT = folder
    pins = {}
    result = {}
    batch = [s for s in seeds if s["language"] == lang]
    for m in p.g.MODELS:
        items = [
            (s["id"], None, p.TASKS[lang][int(s["id"][3:]) % 4] + "\n" + s["seed"])
            for s in batch
            if s["author"] == m
        ]
        result.update(
            p.verify.verify_batch("vote", m, p.PROMPTS[lang], items, pins, True)
        )
    if [pins] != read(folder / "pins.jsonl"):
        raise ValueError("writer pins")
    data = []
    for s in batch:
        m = s["author"]
        q = p.unpack(s, "edit" if lang == "en" else "da", result[s["id"], m], m)
        if q:
            data.append({**q, "id": digest([s["family"], q["messages"]])})
    if data != read(folder / "drafts.jsonl"):
        raise ValueError("draft drift")
    return data


def labels(name, data):
    bykey = {}
    for line in (HERE / f"pilot-{name}.txt").read_text().splitlines():
        key, label, note = line.split(maxsplit=2)
        if key in bykey or label not in ("pass", "edit", "hold"):
            raise ValueError(line)
        bykey[key] = (label, note)
    if {r["seed_id"][3:] for r in data} != set(bykey):
        raise ValueError("coverage")
    return bykey


def main():
    base = status.baseline()
    seen = old.blocked()
    for r in base:
        seen.update(old.marks(r))
    seeds = p.seeds()
    if seeds != read(p.PILOT / "seeds.jsonl"):
        raise ValueError("seeds")
    selected = []
    ledger = []
    for name in ("da", "en", "repairs", "english"):
        folder = p.PILOT / name
        lang = "en" if name in ("en", "english") else "da"
        data = (
            list(repair.candidates(lang))
            if name in ("repairs", "english")
            else replay(name, seeds)
        )
        if data != read(folder / "drafts.jsonl"):
            raise ValueError("drift")
        manual = labels(name, data)
        checks = [old.build.verify_votes(*j) for j in jobs(folder, data, lang)]
        if len(checks) != 2:
            raise ValueError("axes")
        for q in data:
            label, note = manual[q["seed_id"][3:]]
            votes = [v[q["id"]] for v in checks]
            auto = old.build.eligible(q, votes)
            action = label
            if label == "pass":
                if auto not in ("intact", "edited"):
                    action = auto
                elif seen & old.marks(q):
                    action = "duplicate"
                else:
                    action = "selected"
                    selected.append(q)
                    seen.update(old.marks(q))
            ledger.append(
                {
                    "id": q["id"],
                    "seed": q["seed_id"],
                    "batch": name,
                    "manual": label,
                    "note": note,
                    "votes": votes,
                    "action": action,
                }
            )
    write(p.PILOT / "ledger.jsonl", ledger)
    print(status.count(base + selected), flush=True)
    old.export(selected, p.PILOT / "selected")
    manifest = p.PILOT / "manifest.jsonl"
    paths = [
        status.ROOT / "manifest.jsonl",
        *HERE.glob("pilot-*.txt"),
        *(
            HERE / f"{m}.py"
            for m in ("pilot", "repair", "english", "status", "qualify", "screen")
        ),
        *[x for x in p.PILOT.rglob("*") if x.is_file() and x != manifest],
    ]
    write(manifest, [{"path": str(x), "sha256": file_hash(x)} for x in sorted(paths)])


if __name__ == "__main__":
    main()
