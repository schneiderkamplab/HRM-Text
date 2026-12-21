"""Surface collection collisions, format defects and source leakage before review."""

import re
from collections import defaultdict
from itertools import chain

from scripts.dfm16_v12.story_diversity import words
from scripts.dfm16_v12.story_sources import normalized

TOKEN = re.compile(r"[^\W\d_]+")
CONTROL = re.compile(
    r"<\|[^>]*\|>|<(?:start_of_turn|end_of_turn|think|bos|eos)>|^\s*(Editor|Redaktør):|\x00",
    re.MULTILINE,
)


def grams(text, n=7):
    tokens = words(text)
    return {tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


def proper(text):
    # Only mid-sentence capitalized words are hints. A reviewer resolves false positives.
    return {
        m[0].casefold()
        for m in TOKEN.finditer(text)
        if len(m[0]) >= 3
        and m[0].istitle()
        and m.start() > 0
        and "\n" not in text[len(text[: m.start()].rstrip()) : m.start()]
        and text[: m.start()].rstrip()[-1:].islower()
    }


def collision_index(data, demonstrations=()):
    index = defaultdict(set)
    flags = defaultdict(set)
    exemplars = set(chain.from_iterable(grams(t) for t in demonstrations))
    for p in data:
        key = p["id"]
        ms = p["messages"]
        lang = p["language"]
        index[("family", p["family"])].add(key)
        index[("request", lang, normalized(ms[0]["content"]))].add(key)
        for turn in ms[1::2]:
            answer = turn["content"]
            index[("answer", lang, normalized(answer))].add(key)
            if p["task"] not in ("creative", "revision"):
                continue
            for phrase in grams(answer):
                if phrase in exemplars:
                    flags[key].add("demonstration")
                index[("passage", lang, phrase)].add(key)
            for name in proper(answer):
                index[("name", lang, name)].add(key)
            opening = tuple(words(answer)[:5])
            if len(opening) == 5:
                index[("opening", lang, opening)].add(key)
    for (reason, *detail), keys in index.items():
        if len(keys) > 1:
            for k in keys:
                flags[k].add(reason + " " + str(detail[-1]))
    return {k: sorted(v) for k, v in sorted(flags.items())}


def validate(p):
    ms = p["messages"]
    if (
        len(ms) < 2
        or len(ms) % 2
        or any(
            set(m) != {"role", "content"}
            or m["role"] != ("user", "assistant")[i % 2]
            or not m["content"].strip()
            or CONTROL.search(m["content"])
            for i, m in enumerate(ms)
        )
    ):
        raise ValueError("invalid dialogue")
    task = p["task"]
    if task not in ("creative", "revision", "summary", "rewrite", "qa"):
        raise ValueError("unknown task")
    if (task == "revision" and len(ms) not in (6, 8, 10)) or (
        task != "revision" and len(ms) != 2
    ):
        raise ValueError("turn count")
    source = p["source"]
    user = ms[0]["content"]
    if task in ("summary", "rewrite", "qa"):
        flat, passage = " ".join(user.split()), " ".join(source.split())
        if (
            not passage
            or flat.count(passage) != 1
            or not flat.endswith(passage)
            or flat == passage
        ):
            raise ValueError("visible source")
        if task == "qa" and (not p.get("evidence") or p["evidence"] not in source):
            raise ValueError("missing evidence")
    elif source:
        raise ValueError("unexpected source")
    for i in range(1, len(ms), 2):
        answer = ms[i]["content"]
        if i >= 3 and normalized(answer) == normalized(ms[i - 2]["content"]):
            raise ValueError("unchanged revision")
        if source and normalized(answer) == normalized(source):
            raise ValueError("copy")
        if task == "qa":
            for quote in re.finditer(r'»([^«]+)«|“([^”]+)”|"([^"]+)"', answer):
                if next(x for x in quote.groups() if x is not None) not in source:
                    raise ValueError("unsupported quotation")
        if p.get("note") and p["note"] in answer:
            raise ValueError("editor leak")
        if p.get("speakers"):
            labels = {s + ":" for s in p["speakers"]}
            seen = set()
            for line in answer.splitlines():
                if not line.strip():
                    continue
                tag, sep, body = line.partition(":")
                if not sep or not body.strip() or tag.strip() + ":" not in labels:
                    raise ValueError("dialogue only")
                seen.add(tag.strip() + ":")
            if seen != labels:
                raise ValueError("missing speaker")


def repeated_requests(data, threshold=3):
    """Count distinct conversations, stripping visible sources and separating follow-ups."""
    groups = defaultdict(set)
    for p in data:
        for i, m in enumerate(p["messages"][::2]):
            prompt = m["content"]
            if not i and p["source"]:
                prompt = prompt.removesuffix(p["source"])
            tokens = words(prompt)
            if len(tokens) >= 5:
                groups[
                    (p["language"], "follow" if i else "initial", " ".join(tokens[:5]))
                ].add(p["id"])
    return [
        {"language": lang, "turn": turn, "opening": opening, "ids": sorted(ids)}
        for (lang, turn, opening), ids in sorted(groups.items())
        if len(ids) >= threshold
    ]
