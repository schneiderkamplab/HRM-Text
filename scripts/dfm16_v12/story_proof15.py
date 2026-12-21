"""Verify original and edited review inputs against arbiter journals and the final export."""

import hashlib
import json

from audit_pipeline import review
from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_editorial_proof import read_votes
from scripts.dfm16_v12.story_recheck import MODELS, NAME, PROMPTS, ROOT, packets
from scripts.dfm16_v12.story_revisions15 import NEXT, build
from scripts.dfm16_v12.story_select15 import select

EDITION = "bilingual-screen-15"


def verify_journals(stem, items, pins):
    checks = {}
    ids = {k for k, _, _ in items}
    if not ids or len(ids) != len(items):
        raise ValueError("review identities")
    for kind, prompt in PROMPTS.items():
        for model in MODELS:
            stamp = hashlib.sha256(
                json.dumps([items, model, prompt, review.VERSION]).encode()
            ).hexdigest()
            journal = ROOT / "journal" / f"{model}-{stamp[:12]}.jsonl"
            out = ROOT / f"{stem}-{kind}-{model}.jsonl"
            last = read_votes(rows(journal), model, ids)
            if list(rows(out)) != [last[k] for k, _, _ in items]:
                raise ValueError("review export drift")
            checks[f"{kind}-{model}"] = {k: v["decision"] for k, v in last.items()}
            for f in (journal, out):
                pins[str(f.relative_to(ROOT))] = file_hash(f)
    return checks


def main():
    data, modified = build()
    decisions = load(ROOT / f"{NAME}-inspection.json")["decisions"]
    pins = {}
    prior = verify_journals(NAME, [(digest(p), None, p) for p in packets()], pins)
    for r in decisions:
        if sorted(r["review_flags"]) != sorted(
            k for k, v in prior.items() if v[r["sha256"]] != "accept"
        ):
            raise ValueError("review flags")
    revised = verify_journals(
        NEXT,
        [
            (p["id"], None, {k: p[k] for k in ("language", "task", "messages")})
            for p in modified
        ],
        pins,
    )
    selected, held, counts = select(data, decisions, revised)
    receipt = load(ROOT / f"{EDITION}-receipt.json")
    proof = receipt["proof"]
    rendered = receipt["render"]
    loader = load(ROOT / f"{EDITION}-loader.json")
    reuse = load(ROOT / f"{EDITION}-reuse.json")
    for files in (proof["pins"], reuse["hashes"]):
        for f, h in files.items():
            if file_hash(ROOT / f) != h or pins.setdefault(f, h) != h:
                raise ValueError("receipt drift")
    if (
        receipt["training_ready"]
        or receipt["status"] != "development_only"
        or proof["counts"] != counts
        or proof["held"] != held
        or list(rows(ROOT / f"{EDITION}-packets.jsonl")) != selected
        or list(rows(ROOT / f"{EDITION}-messages.jsonl"))
        != [{"messages": p["messages"]} for p in selected]
        or rendered != load(ROOT / f"{EDITION}-render.json")
        or rendered["overlap"]
        or rendered["review"]
        or loader["tokens_sha256"] != rendered["tokens_sha256"]
        or loader["labels"] != rendered["labels"]
        or loader["checked"] != sum(len(p["messages"]) // 2 for p in selected)
        or reuse["cross_answers"]
        or reuse["shared_phrases"]
        or reuse["repeated_requests"]
    ):
        raise ValueError("edition drift")
    for tag in ("messages.jsonl", "render.json", "reuse.json"):
        f = ROOT / f"{EDITION}-{tag}"
        pins[f.name] = file_hash(f)
    if (
        pins[f"{EDITION}-messages.jsonl"] != receipt["messages_sha256"]
        or receipt["messages_sha256"] != loader["messages_sha256"]
    ):
        raise ValueError("message hash")
    report = {
        "training_ready": False,
        "reviewed_original": len(decisions),
        "reviewed_edits": len(modified),
        "selected": len(selected),
        "held": len(held),
        "checked": loader["checked"],
        "pins": pins,
    }
    immutable(ROOT / f"{EDITION}-proof.json", report)
    print({k: v for k, v in report.items() if k != "pins"})


if __name__ == "__main__":
    main()
