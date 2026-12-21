"""Recompute the keyed targets and verify all language-model decisions before inclusion."""

import json
import re
from collections import Counter

from dfm12.io import digest, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_ten import practical as p
from scripts.dfm16_ten.edition import OLD, ROOT, export, normalized
from scripts.dfm16_v13 import verify


def main():
    tasks = {digest([l, t, s]): (l, t, s, a) for l, t, s, a in p.tasks()}
    pins = {}
    votes = []
    drafts = list(rows(p.DIR / "drafts.jsonl"))
    for tag, prompt, items in [
        (
            "writing",
            p.WRITE,
            [(k, None, l + " " + s) for k, (l, t, s, _) in tasks.items()],
        ),
        (
            "review",
            p.gaps.PROMPT
            + " Also check time arithmetic, exact format, and whether the follow-up unambiguously updates the original facts.",
            p.c.batch(drafts),
        ),
    ]:
        verify.ROOT = p.DIR / tag
        pins[tag] = {}
        votes.append(
            {
                m: verify.verify_batch(
                    "vote", m, prompt, items, pins[tag], tag == "writing"
                )
                for m in p.gaps.MODELS
            }
        )
    result = []
    seen = {
        normalized(r["messages"][0]["content"])
        for r in rows(OLD / "candidate/edition-packets.jsonl")
    }
    starts = Counter()
    for r in drafts:
        k, m = r["family"], r["author"]
        l, t, s, a = tasks[k]
        parts = [v.strip() for v in re.split(r"(?m)^\s*###\s*$", votes[0][m][k, m])]
        q, f = parts
        if p.c.record(l, t, k, "update", [q, a[0], f, a[1]], author=m, spec=s) != r:
            raise ValueError(k)
        if any(votes[1][model][r["id"], model] != "accept" for model in p.gaps.MODELS):
            continue
        if normalized(q) in seen or starts[normalized(f)] >= 2:
            continue
        if t == "structured" and any(
            json.loads(ans).keys() != json.loads(a[0]).keys() for ans in a
        ):
            raise ValueError(k)
        if t == "time" and not all(
            re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", ans) for ans in a
        ):
            raise ValueError(k)
        starts[normalized(f)] += 1
        seen.add(normalized(q))
        result.append(r)
    from scripts.dfm16_ten.format_fix import fixed

    verify.ROOT = ROOT / "format-fix"
    fixes = [r for d in drafts if (r := fixed(d))]
    pins["repair"] = {}
    scores = {
        m: verify.verify_batch(
            "vote",
            m,
            p.gaps.PROMPT
            + " Independently check end times, revised dates and the exact requested JSON key.",
            p.c.batch(fixes),
            pins["repair"],
        )
        for m in p.gaps.MODELS
    }
    fixed_data = [
        r for r in fixes if all(scores[m][r["id"], m] == "accept" for m in scores)
    ]
    if fixed_data != list(rows(verify.ROOT / "kept.jsonl")):
        raise ValueError("format fixes")
    checked = []
    seen = set()
    counts = Counter()
    for r in fixed_data + result:
        q, a, f, _b = [m["content"] for m in r["messages"]]
        if (
            r["family"] in seen
            or counts[normalized(f)] >= 2
            or counts[tuple(p.c.words(q)[:6])] >= 5
        ):
            continue
        if re.search(
            r"(?i)\ben JSON-objekt|JSON objekt|ingen anelse hvor|et JSON-format med nøglerne|<[^>]+>|###",
            q + " " + f,
        ):
            continue
        if r["group"] == "structured" and any(
            not re.search(r"""["'`“]""" + re.escape(k) + r"""["'`”]""", q)
            for k in json.loads(a)
        ):
            continue
        if "json" in q.lower() and not a.startswith("{"):
            continue
        if r["group"] == "time":
            times = re.findall(r"(?<!\d)\d{1,2}:\d{2}", q)
            if not times or times[0] not in r["spec"]:
                continue
            u, v = re.findall(r"(\d+) minutes", r["spec"])
            if u not in q or v not in f:
                continue
        if r["group"] == "calendar":
            u, v = re.findall(r"([+-]\d+) days", r["spec"])
            if u[1:] not in q or v[1:] not in f:
                continue
        seen.add(r["family"])
        counts[normalized(f)] += 1
        counts[tuple(p.c.words(q)[:6])] += 1
        checked.append(r)
    result = checked
    print(Counter((r["language"], r["group"]) for r in result))
    immutable(ROOT / "practical-pins.json", pins)
    export(result, ROOT / "practical-final")


if __name__ == "__main__":
    main()
