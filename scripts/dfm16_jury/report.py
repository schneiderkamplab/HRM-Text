"""Reconstruct the frozen comparison and a local review queue."""

import hashlib
import json
from collections import Counter
from pathlib import Path

from scripts.dfm16_jury import deck, rules, sample
from scripts.dfm16_jury.sample import HERE, OUT, D, read, write

HOLDS = D.parent / "recovery-01/stories/holds.jsonl"
MODELS = ("gemma-4-31b", "gemma-4-26b-a4b")


def freeze():
    for line in (OUT / "freeze.txt").read_text().splitlines():
        expected, name = line.split()
        raw = Path(name).read_bytes()
        if name.endswith("labels.txt"):
            raw = b"".join(raw.splitlines(keepends=True)[:24])
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(name)
    sample.main()
    labs = rules.labels()
    if len(labs) != 1000:
        raise ValueError("incomplete review")
    key = read(OUT / "key.jsonl")
    reviewed = [{**p, **labs[p["i"]], "flags": rules.flags(p)} for p in key]
    write(
        OUT / "dev.jsonl",
        [{"i": p["i"], "id": p["id"], **labs[p["i"]]} for p in key[:600]],
    )
    write(OUT / "reviewed.jsonl", reviewed)
    return reviewed


def votes(folder, tag, group):
    from scripts.dfm16_jury import audit, editor
    from scripts.dfm16_v13 import verify

    verify.ROOT = folder
    generic = tag in audit.CHECKS
    prompt = audit.PREFIX + audit.CHECKS[tag] if generic else editor.PROMPTS[tag]
    items = [
        (
            p["id"],
            None,
            json.dumps(
                [m["content"] for m in p["messages"][: 4 if generic else 2]],
                ensure_ascii=False,
            ),
        )
        for p in group
    ]
    pins = {}
    result = {k: [] for k, _, _ in items}
    for model in MODELS if folder.parent.name == "sample" else MODELS[:1]:
        last = verify.verify_batch("vote", model, prompt, items, pins)
        for k, history in result.items():
            history.append(last[k, model])
    if pins != json.loads((folder / "pins.json").read_text()):
        raise ValueError(folder)
    if folder.parent.name == "sample":
        saved = read(folder / "votes.jsonl")
        if len(saved) != len(group) or result != {r["id"]: r["votes"] for r in saved}:
            raise ValueError(tag)
    return result


def count(group):
    return dict(Counter(r["label"] for r in group))


def evaluate(data):
    all_votes = {
        tag: votes(
            OUT / "sample" / tag,
            tag,
            [p for p in data if tag not in ("da", "en") or p["language"] == tag],
        )
        for tag in ("copy", "plot", "fit", "da", "en")
    }
    metrics = []
    for lang in ("da", "en"):
        for fold in ("dev", "test"):
            group = [p for p in data if p["language"] == lang and p["fold"] == fold]
            result = {
                "language": lang,
                "fold": fold,
                "baseline": count(group),
                "tags": Counter(t for p in group for t in p["tags"]),
                "rules_only": count(p for p in group if not p["flags"]),
            }
            for tag in ("copy", "plot", "fit", lang):
                for i, model in enumerate(MODELS):
                    result[tag + "-" + model] = {
                        str(d): count(
                            p for p in group if all_votes[tag][p["id"]][i] == d
                        )
                        for d in ("accept", "reject", None)
                    }
            subset = [
                p
                for p in group
                if not p["flags"] and all_votes[lang][p["id"]][0] == "accept"
            ]
            result["combined"] = count(subset)
            result["missed_holds"] = [p["i"] for p in subset if p["label"] == "hold"]
            result["missed_tags"] = Counter(t for p in subset for t in p["tags"])
            metrics.append(result)
            print(
                lang,
                fold,
                result["baseline"],
                result["combined"],
                result["missed_holds"],
            )
    write(OUT / "metrics.jsonl", metrics)
    return {p["id"]: all_votes[p["language"]][p["id"]][0] for p in data}


def priority(flags, vote):
    if flags:
        return "inspect-rules"
    if vote is None:
        return "missing-vote"
    if vote == "accept":
        return "review-first"
    if vote == "reject":
        return "inspect-editor"
    raise ValueError(vote)


def queue(data, decisions):
    source = read(D / "selection.jsonl")
    families = {r["family"] for r in source}
    ids = {r["id"] for r in source}
    holds = {
        r["id"]: r for r in read(HOLDS) if r["family"] in families or r["id"] in ids
    }
    reviewed = {r["id"]: r for r in data}
    rest = [p for p in source if p["id"] not in holds and p["id"] not in reviewed]
    if (
        len(families) != 20000
        or len(ids) != 20000
        or len(rest) != 18992
        or len(holds) != 8
    ):
        raise ValueError("coverage")
    for lang in ("da", "en"):
        batch = [p for p in rest if p["language"] == lang]
        decisions.update(
            {k: v[0] for k, v in votes(OUT / "route" / lang, lang, batch).items()}
        )
    rows = []
    for line, p in enumerate(source, 1):
        k = p["id"]
        flags = rules.flags(p)
        if k in holds:
            if holds[k]["family"] != p["family"]:
                raise ValueError(k)
            route = "prior-hold"
        elif k in reviewed:
            route = "sample-" + reviewed[k]["fold"]
        else:
            route = priority(flags, decisions[k])
        rows.append(
            {
                "line": line,
                "id": k,
                "family": p["family"],
                "language": p["language"],
                "route": route,
                "flags": flags,
                "editor": decisions.get(k),
                "review_index": reviewed[k]["i"] if k in reviewed else None,
            }
        )
    write(OUT / "queue.jsonl", rows)
    summary = []
    for lang in ("da", "en"):
        group = [r for r in rows if r["language"] == lang]
        unseen = [
            r
            for r in group
            if r["route"]
            in ("review-first", "inspect-rules", "inspect-editor", "missing-vote")
        ]
        result = {
            "language": lang,
            "routes": Counter(r["route"] for r in group),
            "flags": Counter(t for r in unseen for t in r["flags"]),
            "unseen_votes": Counter(str(r["editor"]) for r in unseen),
        }
        summary.append(result)
        print(result)
    write(OUT / "counts.jsonl", summary)
    excluded = {r["id"] for f in (D / "editorial").glob("key-*.jsonl") for r in read(f)}
    excluded.update(r["id"] for r in read(OUT / "proposals.jsonl"))
    deck.build(rows, source, excluded)


def check_manifest():
    manifest = OUT / "manifest.jsonl"
    if manifest.exists():
        for record in read(manifest):
            path = Path(record["path"])
            if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
                raise ValueError(f"changed since review: {path}")


def seal():
    files = [
        D / "selection.jsonl",
        HOLDS,
        *(D / "editorial").glob("key-*.jsonl"),
        Path("tests/test_dfm16_jury.py"),
        *HERE.glob("*.py"),
        HERE / "labels.txt",
        HERE / "protocol.md",
        OUT / "freeze.txt",
        *OUT.rglob("*.jsonl"),
        *OUT.rglob("pins.json"),
    ]
    write(
        OUT / "manifest.jsonl",
        [
            {
                "path": str(p.resolve().relative_to(Path.cwd())),
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            }
            for p in sorted(files)
            if p.name != "manifest.jsonl"
        ],
    )


if __name__ == "__main__":
    from scripts.dfm16_jury.repairs import proposals

    check_manifest()
    data = freeze()
    decisions = evaluate(data)
    write(OUT / "proposals.jsonl", proposals(data))
    queue(data, decisions)
    seal()
