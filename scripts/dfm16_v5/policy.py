"""Combine frozen v4 exclusions, contextual language evidence and reversible primary holds."""

import json
from collections import Counter, defaultdict

import numpy as np

from scripts.dfm16_v5.audit import MODELS, ROOT, RULES, D, read, rows
from scripts.dfm16_v5.controls import controls
from scripts.dfm16_v5.formatting import OBSERVED
from scripts.dfm16_v5.holdout import examples
from scripts.dfm16_v5.patches import load

FLAGS = {
    "export": 65536,
    "contract": 131072,
    "language": 262144,
    "primary": 524288,
    "incomplete": 1048576,
}


def decisions(name, expected):
    result = {}
    for r in load(name):
        if (
            r["id"] in result
            or r["model"] != MODELS[0]
            or r["decision"] not in ["accept", "reject", None]
            or r["attempt"] not in [1, 2]
        ):
            raise ValueError(r)
        result[r["id"]] = r["decision"]
    if set(result) != expected:
        raise ValueError(name)
    return result


def calibration():
    summary = {k: Counter() for k in RULES}
    langs = {str(r["id"]): r["language"] for r in load("natural")}
    for name, items in [("calibration", controls()), ("holdout", examples())]:
        votes = decisions(name, {key for key, _, _ in items})
        for key, label, _ in items:
            first = key.split("/")[0]
            lang = first if name == "calibration" else langs[first]
            summary[lang][name + "_" + label] += int(votes[key] == label)
    return summary


def trusted(stats):
    # Triage only. Require sensitivity and specificity on both sets before model-only holds.
    return all(
        stats[name + "_" + label] >= minimum
        for name, minimum in [("calibration", 3), ("holdout", 16)]
        for label in ("accept", "reject")
    )


def leak(r):
    if r["reason"] == "contract":
        return "contract"
    if r["reason"] == "vullu":
        return "language"
    if r["reason"] == "role":
        return (
            "export"
            if r["marker"]
            in (
                "</assistant>",
                "</user>",
                "</explanation>",
                "<explanation>",
                "<reasoning>",
                "<assistant>",
            )
            else None
        )
    if (
        r["reason"] == "field"
        and r["marker"].split('"')[-2]
        in ("assistant", "assistant_response", "explanation", "code")
        and r["task"] != "openhermes"
    ):
        return "export"
    return None


def main():
    m = np.load(ROOT / "policy.npy").astype(np.uint32)
    a = np.load(ROOT / "targets.npy", "r")
    peer = np.load(ROOT / "peers.npy", "r")
    labels = np.load(ROOT / "features.npy", "r")["label"]
    # Directly adjudicated replacement within the identical Danish negative stratum.
    if a[278963]["rid"] != a[480741]["rid"]:
        raise ValueError("stratum")
    for i, old, new in [(278963, 0, FLAGS["language"]), (480741, 128, 0)]:
        j = int(peer[i])
        if (
            j < 0
            or peer[j] != i
            or labels[i] != 0
            or labels[j] != 2
            or not np.all(m[[i, j]] == old)
        ):
            raise ValueError(i)
        m[[i, j]] = new
    samples = {r["id"]: r for r in load("sample")}
    primary = decisions("primary", set(samples))
    quality = calibration()
    flags = defaultdict(set)
    for r in load("leaks"):
        tag = leak(r)
        if tag:
            flags[r["id"]].add(tag)
    repairs = {r["id"]: r for r in load("patches") if r.get("patches")}
    formatted = set()
    for r in load("format"):
        if r.get("patches"):
            formatted.add(r["id"])
        else:
            flags[r["id"]].add("contract")
    for r in samples.values():
        if (r["language"], r["task"], r["index"]) in OBSERVED:
            flags[r["id"]].add("language")
    for r in rows("retained-risks"):
        if r["id"] != "278963" and r["id"] not in repairs:
            flags[r["id"]].add("language")
    report = defaultdict(Counter)
    n = 0
    seen = set()
    with (D / "ledger.jsonl").open("w") as f:
        for r in read("conversation-map"):
            k = r["id"]
            lang = r["language"]
            s = report[lang]
            n += 1
            s["total"] += 1
            left, right = r["start"], r["end"]
            old = int(m[left])
            if old == 0:
                s["before"] += 1
            reasons = flags.get(k, set()).copy()
            if k in samples:
                sample = samples[k]
                if (sample["language"], sample["task"], sample["index"]) != (
                    lang,
                    r["task"],
                    r["index"],
                ):
                    raise ValueError(k)
                vote = primary[k]
                s[sample["group"] + "_" + str(vote)] += 1
                if k not in repairs:
                    if vote is None:
                        reasons.add("incomplete")
                    elif vote == "reject":
                        if trusted(quality[lang]):
                            reasons.add("primary")
                        elif not old and not reasons:
                            s["unresolved"] += 1
            if reasons:
                m[left:right] |= sum(FLAGS[tag] for tag in reasons)
            current = int(m[left])
            included = k in repairs and not current
            if included:
                s["repaired"] += 1
            if not current:
                s["after"] += 1
            if not old and current:
                s["held"] += 1
                s["targets_held"] += right - left
                s.update(reasons)
            if k in formatted and not current:
                s["formatted"] += 1
            if reasons or k in samples or k in formatted:
                seen.add(k)
                print(
                    json.dumps(
                        {
                            "id": k,
                            "language": lang,
                            "task": r["task"],
                            "index": r["index"],
                            "start": left,
                            "end": right,
                            "before": old,
                            "after": current,
                            "primary": primary.get(k),
                            "group": samples[k]["group"] if k in samples else None,
                            "reasons": sorted(reasons),
                            "repaired": included,
                            "formatted": k in formatted and not current,
                        }
                    ),
                    file=f,
                )
    if (
        n != 875000
        or seen != set(flags) | set(samples) | formatted
        or not set(repairs) <= set(samples)
    ):
        raise ValueError("coverage")
    for lang in RULES:
        if sum(v for k, v in report[lang].items() if k.startswith("fresh_")) != 600:
            raise ValueError(lang)
    np.save(D / "policy.npy", m)
    (D / "summary.json").write_text(
        json.dumps(
            {
                "flags": FLAGS,
                "calibration": quality,
                "eligible_for_primary_hold": [
                    k for k in quality if trusted(quality[k])
                ],
                "by_language": report,
                "totals": sum(report.values(), Counter()),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
