"""Reconcile unchanged and revised reviews. Quarantine disagreements without fallback."""

from collections import Counter

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_v12.audit_results import votes
from scripts.dfm16_v12.story_edition import package
from scripts.dfm16_v12.story_names import audit
from scripts.dfm16_v12.story_revisions15 import MODELS, NAME, NEXT, PROMPTS, ROOT, build


def select(data, decisions, checks):
    selected = []
    held = {}
    counts = Counter()
    changed = {r["id"] for r in decisions if "replacement" in r}
    if set(checks) != {f"{kind}-{m}" for kind in PROMPTS for m in MODELS} or any(
        v.keys() != changed for v in checks.values()
    ):
        raise ValueError("review coverage")
    for p, r in zip(data, decisions, strict=True):
        k = p["id"]
        if k != r["id"]:
            raise ValueError("identity")
        if k in changed:
            if digest(p) != r["replacement"]:
                raise ValueError("changed replacement")
            flags = [name for name, v in checks.items() if v[k] != "accept"]
        else:
            if r["decision"] != "clear" or r["sha256"] != digest(
                {key: p[key] for key in ("language", "task", "messages")}
            ):
                raise ValueError("unreviewed")
            flags = r["review_flags"]
        if flags:
            held[k] = flags
        else:
            selected.append(p)
            counts["edited" if k in changed else "unchanged"] += 1
    return selected, held, counts


def main():
    data, modified = build()
    inspection = ROOT / f"{NAME}-inspection.json"
    packets = ROOT / f"{NEXT}-packets.jsonl"
    if list(rows(packets)) != modified:
        raise ValueError("revisions changed")
    files = [inspection, packets]
    checks = {}
    for kind in PROMPTS:
        for model in MODELS:
            key = f"{kind}-{model}"
            path = ROOT / f"{NEXT}-{key}.jsonl"
            checks[key] = votes(path, model, {p["id"] for p in modified})
            files.append(path)
    selected, held, counts = select(data, load(inspection)["decisions"], checks)
    if audit(selected, [])["recurring"]:
        raise ValueError("cast")
    print(counts, held, flush=True)
    package(
        "bilingual-screen-15",
        selected,
        {"pins": {f.name: file_hash(f) for f in files}, "held": held, "counts": counts},
    )


if __name__ == "__main__":
    main()
