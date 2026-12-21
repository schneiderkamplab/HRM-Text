"""Descriptive paired results and surface diversity, with separate language summaries."""

from collections import Counter, defaultdict
from statistics import median

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.story_diversity import words
from scripts.dfm16_v12.story_gate import CONTROL, grams, proper
from scripts.dfm16_v12.story_names import CAST
from scripts.dfm16_v12.story_sources import normalized
from scripts.dfm16_v13.assessment import CRITERIA, controls
from scripts.dfm16_v13.experiment import LANGS, MODELS, ROOT
from scripts.dfm16_v13.paired import ARMS, read_stage


def vocabulary(text):
    return proper(text) | (
        {
            w.removesuffix("s") if w not in CAST and w.endswith("s") else w
            for w in words(text)
        }
        & CAST
    )


def openings(group, turn):
    starts = [words(p["messages"][turn]["content"]) for p in group]
    return {
        str(n): Counter(" ".join(w[:n]) for w in starts).most_common(5) for n in (1, 3)
    }


def diversity(group, refs, pairs):
    owners = defaultdict(set)
    flags = defaultdict(set)
    lengths = []
    names = defaultdict(set)
    ref_grams = {p["id"]: grams(p["messages"][1]["content"], 5) for p in refs}
    ref_names = {p["id"]: vocabulary(p["messages"][1]["content"]) for p in refs}
    all_reference = set().union(*ref_grams.values())
    for p in group:
        k = p["id"]
        pair = pairs[p["family"]]
        q, a = (m["content"] for m in p["messages"])
        n = len(words(a))
        lengths.append(n)
        if not n or n > 110:
            flags[k].add("length")
        if CONTROL.search(a):
            flags[k].add("control")
        new = grams(a, 5) - grams(q, 5)
        for g in new:
            owners["phrase", g].add(k)
        owners["duplicate", normalized(a)].add(k)
        if new & all_reference:
            flags[k].add("reference_overlap")
        if new & grams(pair["seed"], 5):
            flags[k].add("seed_overlap")
        candidates = vocabulary(a) - vocabulary(q)
        for word in candidates:
            names[word].add(k)
        for example in pair["examples"]:
            if new & ref_grams[example]:
                flags[k].add("matched_reference_overlap")
            if candidates & ref_names[example]:
                flags[k].add("matched_reference_name_hint")
    for (kind, _), ids in owners.items():
        if len(ids) > 1:
            for k in ids:
                flags[k].add(kind)
    recurring = {n: sorted(ids) for n, ids in sorted(names.items()) if len(ids) > 1}
    totals = Counter(f for fs in flags.values() for f in fs)
    return (
        {
            "n": len(group),
            "median_words": median(lengths),
            "answer_openings": openings(group, 1),
            "request_openings": openings(group, 0),
            "counts": totals,
            "distinct_shared_fivegrams": sum(
                len(ids) > 1 for (kind, _), ids in owners.items() if kind == "phrase"
            ),
            "recurring_name_hints": recurring,
        },
        flags,
    )


def paired_overlap(group):
    grouped = defaultdict(dict)
    for p in group:
        q, a = (m["content"] for m in p["messages"])
        grouped[p["family"]][p["arm"]] = grams(a, 5) - grams(q, 5)
    return sum(bool(pair["direct"] & pair["examples"]) for pair in grouped.values())


def contrast(pairs):
    tally = Counter()
    for pair in pairs:
        if set(pair) != set(ARMS):
            raise ValueError("incomplete pair")
        a, b = (pair[arm] for arm in ARMS)
        tally[
            "both"
            if a and b
            else "direct_only"
            if a
            else "examples_only"
            if b
            else "neither"
        ] += 1
    return {
        "n": tally.total(),
        "outcomes": tally,
        "difference_pp": round(
            100 * (tally["examples_only"] - tally["direct_only"]) / tally.total(), 2
        ),
    }


def main():
    proof = load(ROOT / "verified.json")
    if any(file_hash(ROOT / f) != h for f, h in proof["pins"].items()):
        raise ValueError("experiment drift")
    packets = list(rows(ROOT / "packets.jsonl"))
    refs = controls()
    pairs = {p["family"]: p for p in rows(ROOT / "pairs.jsonl")}
    votes = {kind: read_stage(kind) for kind in CRITERIA}
    results = {}
    diagnostics = []
    for lang in LANGS:
        ref = [r for r in refs if r["language"] == lang]
        summary = {"controls": {}, "arms": {}, "paired": {}}
        for m in MODELS:
            verdicts = [[v[r["id"], m] for v in votes.values()] for r in ref]
            summary["controls"][m] = {
                "n": len(ref),
                "all": sum(all(d == "accept" for d in row) for row in verdicts),
                "accepted": {
                    kind: sum(v[r["id"], m] == "accept" for r in ref)
                    for kind, v in votes.items()
                },
            }
        by_metric = defaultdict(lambda: defaultdict(dict))
        for arm in ARMS:
            group = [p for p in packets if p["language"] == lang and p["arm"] == arm]
            if Counter(p["writer"] for p in group) != {m: 125 for m in MODELS}:
                raise ValueError("balance")
            stats, flags = diversity(group, refs, pairs)
            counts = Counter()
            by_writer = defaultdict(Counter)
            for p in group:
                k = p["id"]
                writer = p["writer"]
                reviewer = MODELS[1 - MODELS.index(writer)]
                verdicts = {kind: v[k, reviewer] for kind, v in votes.items()}
                measurements = {kind: d == "accept" for kind, d in verdicts.items()}
                measurements["all"] = all(measurements.values())
                measurements["unresolved"] = None in verdicts.values()
                measurements["reused_phrase"] = "phrase" in flags[k]
                measurements["screen_pass"] = measurements["all"] and not flags[k]
                diagnostics.append(
                    {
                        "id": k,
                        "reviewer": reviewer,
                        "votes": verdicts,
                        "flags": sorted(flags[k]),
                        "screen_pass": measurements["screen_pass"],
                    }
                )
                for metric, yes in measurements.items():
                    counts[metric] += int(yes)
                    by_writer[writer][metric] += int(yes)
                    by_metric[metric][p["family"]][arm] = yes
            summary["arms"][arm] = {
                "diversity": stats,
                "counts": counts,
                "by_writer": by_writer,
            }
        summary["paired"] = {k: contrast(v.values()) for k, v in by_metric.items()}
        summary["within_pair_shared_fivegram"] = {
            model: paired_overlap(
                p for p in packets if p["language"] == lang and p["writer"] == model
            )
            for model in MODELS
        }
        results[lang] = summary
        print(lang, [(arm, dict(summary["arms"][arm]["counts"])) for arm in ARMS])
    immutable_rows(ROOT / "diagnostics.jsonl", diagnostics)
    immutable(
        ROOT / "results.json",
        {
            "training_ready": False,
            "verified": file_hash(ROOT / "verified.json"),
            "diagnostics": file_hash(ROOT / "diagnostics.jsonl"),
            "results": results,
        },
    )


if __name__ == "__main__":
    main()
