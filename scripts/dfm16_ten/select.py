"""Conservative bilingual selection with explicit anti-repetition and format limits."""

import json
import re
from collections import Counter, defaultdict

from dfm12.io import digest, rows
from scripts.dfm16_scale.generate import MODELS, w
from scripts.dfm16_scale.screen import RUBRICS, c, key, stream
from scripts.dfm16_ten.stories import OLD, ROOT, screen
from scripts.dfm16_v12.story_gate import grams, proper


def ballots():
    votes = {}
    for m in MODELS:
        for tag in RUBRICS:
            with (ROOT / f"{tag}-{m}.jsonl").open() as f:
                for line in f:
                    if not line.endswith("\n"):
                        break
                    r = json.loads(line)
                    if r["model"] != m:
                        raise ValueError("review model")
                    votes[m, r["id"]] = r["decision"]
    return votes


def content(p, i):
    return p["messages"][i]["content"]


def choose(data, existing, reference, goal=10000):
    accepted = []
    keys = set()
    counts = Counter()
    held = {}
    recent = defaultdict(list)

    def fingerprints(t):
        return set(grams(t, 3))

    def add(p, force=False):
        lang = p["language"]
        q, s = content(p, 0), content(p, 1)
        words = c.words(s)
        marks = {
            ("family", p["family"]),
            ("request", c.normalized(q)),
            ("answer", c.normalized(s)),
        }
        marks.update(("seven", g) for g in grams(s, 7))
        marks.update(("name", n) for n in proper(s) if n not in {"i", "jeg"})
        marks.update([("opening", tuple(words[:5])), ("ending", tuple(words[-5:]))])
        query = fingerprints(q)
        if not force:
            if re.search(
                r"(?i)\b(?:first word|reader context|seed text|første ord skal|læserkontekst|###)\b",
                q,
            ):
                return "editorial"
            if lang == "da" and any(
                "som om," in m["content"].lower() for m in p["messages"]
            ):
                return "punctuation"
            nearby = Counter(i for g in query for i in recent[g])
            if any(
                n >= 5 and 3 * n >= 2 * min(len(query), size)
                for (_, size), n in nearby.items()
            ):
                return "near-request"
            if any(
                re.search(
                    r"\\n|<[^>]{0,40}>|\[.*?placeholder.*?\]|(?:^|\n)\s*(?:reader|user|assistant|bruger|forfatter|question|answer|story|request|follow.up|svar|spørgsmål|historie)\s*:",
                    m["content"],
                    re.IGNORECASE,
                )
                for m in p["messages"]
            ):
                return "format"
            if len(c.words(q)) < 3 or len(words) < 23:
                return "short"
            caps = [
                (("prefix", lang, tuple(c.words(q)[:3])), 60),
                (("first", lang, c.words(q)[0]), 700),
                (("follow", lang, c.normalized(content(p, 2))), 24),
                (("followanswer", lang, c.normalized(content(p, 3))), 16),
                (("form", lang, p["form"]), 480),
                (("task", lang, p["task"]), 2300),
                (("start", lang, tuple(words[:3])), 16),
                (("q", lang, tuple(c.words(q)[:5])), 30),
            ]
            caps.extend((("five", lang, g), 9) for g in grams(s, 5))
            if collision := keys & marks:
                return min(k for k, v in collision)
            for k, lim in caps:
                if counts[k] >= lim:
                    return k[0]
            for k, lim in caps:
                counts[k] += 1
        for g in query:
            recent[g].append((p["id"], len(query)))
        keys.update(marks)

    for p in reference:
        add(p, True)
    for p in existing:
        if p["group"] == "story" and len(p["messages"]) == 4:
            add(p, True)
            accepted.append(p)
            counts[p["language"]] += 1

    # Give less common request openings first choice of conflicting stories.
    def prefix(p):
        return p["language"], tuple(c.words(content(p, 0))[:3])

    frequency = Counter(map(prefix, data))
    for p in sorted(data, key=lambda p: (frequency[prefix(p)], digest(p["id"]))):
        l = p["language"]
        if counts[l] >= goal:
            continue
        reason = add(p)
        if reason:
            held[p["id"]] = reason
        else:
            accepted.append(p)
            counts[l] += 1
    return accepted, held


def status():
    screen.ROOT = ROOT
    votes = ballots()
    seeds = {p["id"]: p for p in rows(ROOT / "seeds.jsonl")}
    data = list(stream(seeds))
    stats = defaultdict(Counter)
    keep = []
    for p in data:
        st = stats[p["language"]]
        st["parsed"] += 1
        v = [votes.get((m, key(p, t))) for m in MODELS for t in RUBRICS]
        if "reject" in v:
            st["reject"] += 1
        elif None in v:
            st["pending"] += 1
        else:
            st["passed"] += 1
            keep.append(p)
    selected, held = choose(
        keep, list(rows(OLD / "selection.jsonl")), w.exp.reference()
    )
    print(
        dict(stats),
        Counter(held.values()),
        Counter(p["language"] for p in selected),
        flush=True,
    )
    return selected, held


if __name__ == "__main__":
    status()
