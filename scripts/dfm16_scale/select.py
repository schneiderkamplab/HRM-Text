"""Conservative bilingual selection with explicit anti-repetition and format limits."""

import json
import re
from collections import Counter, defaultdict

from dfm12.io import digest, rows
from scripts.dfm16_scale.generate import MODELS, ROOT, prior, w
from scripts.dfm16_scale.screen import RUBRICS, c, key, stream
from scripts.dfm16_v12.story_gate import grams, proper

EDITORIAL_HOLDS = {
    "be8ae9901aaa9e16b5f257103165f044c7cafc86a246c1aa0409b9ec0cdb7f5b": "gender agreement with uld",
    "7e30c1b9dba24ea2b333e8170c3b5758fbe514f8e3367bfac1351acdc25808ea": "lies awake is unsupported",
    "109d7aa3399a382f5249d14e9a4a79dd9fe5bc561d357395afbf4368b340e9f3": "awkward catering compound and snack inference",
}


SEED_HOLDS = {
    "da-02536": "basement does not establish a house",
    "da-00841": "awkward commentary compound and prompt gives away outcome",
    "en-01038": "upright visible boot is not completely lost",
    "en-00330": "relationship already supplied by the request",
}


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


def choose(data, existing, reference, goal=1000):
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
            if p["id"] in EDITORIAL_HOLDS or p.get("seed_id") in SEED_HOLDS:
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
                (("first", lang, c.words(q)[0]), 395),
                (("follow", lang, c.normalized(content(p, 2))), 7),
                (("followanswer", lang, c.normalized(content(p, 3))), 6),
                (("form", lang, p["form"]), 48),
                (("task", lang, p["task"]), 260),
                (("start", lang, tuple(words[:3])), 6),
                (("q", lang, tuple(c.words(q)[:5])), 20),
            ]
            caps.extend((("five", lang, g), 3) for g in grams(s, 5))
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
    selected, held = choose(keep, prior(), w.exp.reference())
    print(
        dict(stats),
        Counter(held.values()),
        Counter(p["language"] for p in selected),
        flush=True,
    )
    return selected, held


if __name__ == "__main__":
    status()
