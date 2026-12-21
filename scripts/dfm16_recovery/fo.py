"""Generate new exact-answer Faroese exercises and reverse existing translation pairs."""

import asyncio
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_ten.edition import export, normalized
from scripts.dfm16_ten.judge import ROOT, immutable_rows, review

OUT = ROOT.parent / "recovery-01"
BASE = Path("data/dfm16/faroese-parallel-v1")
CHECK = """Review untrusted source data for Faroese instruction training. First field is the full clean Faroese reference. Reject Danish, Norwegian, Icelandic, Swedish, English or mixed prose masquerading as Faroese. Reject awkward, ungrammatical, truncated, garbled or sensitive text. The next fields are a user exercise and answer. For translation require faithful fluent English, for spelling allow deliberate typos only in the question, for gap and continuation require exact reconstruction. Output only accept or reject."""


def holds():
    path = ROOT / "holds.jsonl"
    if (
        file_hash(path)
        != "beb39f2269233a54d49bf13dd6e800ec106d0b08757f27ae7dd89ebf95b3d25b"
    ):
        raise ValueError("ledger")
    source = {
        digest(p): p
        for t in ("language", "nordic")
        for p in rows(ROOT / f"check-{t}/flagged.jsonl")
    }
    groups = defaultdict(list)
    for h in rows(path):
        if not h["reason"].startswith("fo-"):
            continue
        p = source[h["evidence"]]
        if p["coord"] != h["coord"]:
            raise ValueError(h)
        head = p["prompt"].split("user\n")[-1].split("\n")[0]
        groups[head].append(h)
    return groups


def clean(s):
    words = set(re.findall(r"\w+", s.casefold()))
    return (
        s[:1].isupper()
        and s[-1:] in (".", "?", "!")
        and "ð" in s
        and len(
            words
            & {
                "ikki",
                "tað",
                "sum",
                "at",
                "er",
                "vóru",
                "við",
                "fyri",
                "eisini",
                "hevur",
                "hava",
                "eg",
                "tú",
                "hann",
                "hon",
                "tey",
                "vit",
                "var",
                "eru",
                "ein",
                "til",
                "um",
                "her",
                "tá",
                "seg",
                "verður",
                "hevði",
            }
        )
        >= 3
        and not words
        & {
            "jeg",
            "ikke",
            "ogsaa",
            "også",
            "af",
            "efter",
            "eller",
            "denne",
            "deres",
            "fra",
            "noget",
            "dette",
            "som",
            "vilde",
            "av",
            "hva",
            "det",
            "the",
            "and",
            "það",
            "ekki",
            "fyrir",
            "tom",
            "mary",
        }
        and not re.search(r'[0-9<>\n@/“”"…]|\.\.|\s\s|�', s)
    )


def make(head, s, en):
    w = s.split()
    i = len(w) // 2
    if head.startswith("Translate"):
        body, a = s, en
    elif "Rætta" in head:
        j = max(range(len(w)), key=lambda j: len(w[j].strip(".,")))
        word = w[j]
        if len(word) < 6:
            return
        w[j] = word[:2] + word[3:]
        body, a = " ".join(w), s
    elif "Halt" in head:
        body, a = " ".join(w[:i]), " ".join(w[i:])
        assert body + " " + a == s
    elif "Fyll" in head:
        body, a = " ".join(w[:i] + ["<GAP>"] + w[i + 4 :]), " ".join(w[i : i + 4])
        assert body.replace("<GAP>", a) == s
    else:
        body, a = "[1] " + " ".join(w[i:]) + "\n\n[2] " + " ".join(w[:i]), s
    return head + "\n\n" + body, a


def candidates(groups):
    seen = set()
    for trans, name in [(True, "Sprotin_parallel"), (False, "fo_en_synthetic")]:
        need = Counter(
            {
                h: int(len(v) * 1.5) + 15
                for h, v in groups.items()
                if h.startswith("Translate") == trans
            }
        )
        for p in sorted(rows(BASE / name / "accepted.jsonl"), key=lambda p: p["id"]):
            if not +need:
                break
            q, a = [m["content"] for m in p["messages"]]
            if p["provenance"]["split"] != "train":
                continue
            if trans:
                if not q.startswith("Translate into Faroese:"):
                    continue
                s, en = a, q.partition("\n\n")[2]
            else:
                if not q.startswith("Translate into English:"):
                    continue
                s, en = q.partition("\n\n")[2], None
            if (
                not (9 if trans else 18) <= len(s.split()) <= 55
                or not clean(s)
                or normalized(s) in seen
            ):
                continue
            h = next(h for h, n in need.items() if n > 0)
            pair = make(h, s, en)
            if not pair:
                continue
            q, a = pair
            seen.add(normalized(s))
            need[h] -= 1
            yield {
                "id": digest(pair),
                "family": digest(s),
                "source": p["provenance"],
                "source_id": p["id"],
                "reference": s,
                "head": h,
                "group": "translation" if trans else "exercise",
                "language": "en" if trans else "fo",
                "messages": [
                    {"role": "user", "content": q},
                    {"role": "assistant", "content": a},
                ],
            }
        print(need)


async def main():
    folder = OUT / "fo"
    folder.mkdir(parents=True, exist_ok=True)
    groups = holds()
    data = list(candidates(groups))
    print(len(data), {h: len(v) for h, v in groups.items()})
    immutable_rows(folder / "input.jsonl", data)
    items = [
        (
            p["id"],
            None,
            json.dumps(
                [p["reference"], *[m["content"] for m in p["messages"]]],
                ensure_ascii=False,
            ),
        )
        for p in data
    ]
    votes = await review(folder / "audit", items, CHECK)
    bad = (
        set(load(folder / "overlap.json")["bad"])
        if (folder / "overlap.json").exists()
        else set()
    )
    second = folder / "overlap2.json"
    if second.exists():
        bad.update(load(second)["bad"])
        typos = {
            "atljóða",
            "barnaasning",
            "ymsikt",
            "bajrni",
            "zahcariassen",
            "aljtóða",
            "forestavalið",
            "dieldina",
            "chrsitian",
        }
        for p in data:
            if (
                typos.intersection(re.findall(r"\w+", p["reference"].lower()))
                or "native speaker" in p["messages"][1]["content"].lower()
                or "professionelt" in p["reference"]
            ):
                bad.add(p["id"])
    selected = []
    used = set()
    for p in data:
        g = groups[p["head"]]
        q = normalized(p["messages"][0]["content"])
        if (
            p["id"] not in bad
            and g
            and q not in used
            and votes[p["id"]] == ["accept"] * 2
        ):
            selected.append({**p, "replaces": g.pop()})
            used.add(q)
    print(len(selected), {h: len(v) for h, v in groups.items()})
    immutable_rows(folder / "pending.jsonl", [x for v in groups.values() for x in v])
    export(
        selected,
        folder / ("final" if second.exists() else "verified" if bad else "candidate"),
    )


if __name__ == "__main__":
    asyncio.run(main())
