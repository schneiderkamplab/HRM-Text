"""Withdraw only coordinate-bound examples with corroborating evidence."""

import re
from collections import Counter

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_ten.edition import OLD, ROOT, export, immutable, normalized
from scripts.dfm16_ten.judge import immutable_rows
from scripts.dfm16_ten.languages import DEST, FO, STRONG, inventory, sentinel
from scripts.dfm16_ten.more_math import EXTRA, answers
from scripts.dfm16_ten.translations import clean, numbers, years

SIGNALS = {
    "DANISH": {
        "jeg",
        "mig",
        "ikke",
        "også",
        "hvordan",
        "hvilken",
        "hvilke",
        "hvad",
        "denne",
        "disse",
        "dette",
        "noget",
        "meget",
        "nogle",
        "være",
        "bliver",
        "blev",
        "havde",
        "kunne",
        "efter",
        "deres",
        "sådan",
        "mellem",
        "derfor",
        "når",
        "af",
        "hvis",
        "gennem",
        "hvor",
        "fra",
        "det",
        "på",
        "til",
        "men",
        "kan",
        "der",
        "skal",
        "ved",
        "en",
        "eller",
        "for",
        "at",
        "de",
        "med",
        "et",
        "den",
        "som",
        "har",
        "om",
        "og",
        "lov",
        "er",
    },
    "BOKMAL": {
        "ikke",
        "jeg",
        "også",
        "noe",
        "etter",
        "uten",
        "av",
        "fra",
        "mellom",
        "til",
        "om",
        "kan",
        "som",
        "for",
        "er",
        "på",
        "hvordan",
        "dette",
        "en",
        "de",
        "og",
        "at",
        "eller",
        "hva",
        "skal",
        "ved",
        "det",
        "den",
        "så",
        "har",
        "med",
        "et",
        "slik",
        "blir",
    },
    "NYNORSK": {
        "ikkje",
        "også",
        "noko",
        "etter",
        "utan",
        "av",
        "frå",
        "mellom",
        "til",
        "om",
        "kan",
        "som",
        "for",
        "er",
        "på",
        "dette",
        "ein",
        "dei",
        "og",
        "at",
        "eller",
        "kva",
        "skal",
        "ved",
        "det",
        "den",
        "så",
        "har",
        "med",
        "eit",
        "slik",
        "blir",
    },
    "ENGLISH": {
        "that",
        "this",
        "these",
        "those",
        "with",
        "when",
        "were",
        "will",
        "have",
        "your",
        "has",
        "are",
        "for",
        "the",
        "they",
        "from",
        "which",
        "and",
        "his",
        "her",
        "their",
        "would",
        "could",
        "should",
        "was",
        "not",
        "said",
        "there",
        "being",
        "each",
        "into",
        "such",
        "shall",
        "been",
        "where",
        "between",
    },
    "SWEDISH": {
        "det",
        "och",
        "är",
        "med",
        "eller",
        "för",
        "till",
        "på",
        "från",
        "inte",
        "av",
        "som",
        "ska",
        "har",
        "också",
        "han",
        "hon",
        "den",
        "kan",
        "att",
        "detta",
        "vid",
    },
    "GERMAN": {
        "der",
        "die",
        "und",
        "das",
        "für",
        "zu",
        "auch",
        "den",
        "im",
        "mit",
        "von",
        "ein",
        "auf",
        "nicht",
        "des",
        "ist",
        "dem",
        "eine",
        "werden",
        "einer",
        "sich",
        "sie",
    },
    "FRENCH": {
        "les",
        "est",
        "sur",
        "une",
        "dans",
        "de",
        "des",
        "avec",
        "et",
        "pour",
        "du",
        "pas",
        "au",
        "sont",
        "que",
        "qui",
        "en",
        "par",
        "le",
        "la",
        "nous",
        "il",
    },
    "SPANISH": {
        "las",
        "los",
        "es",
        "una",
        "de",
        "con",
        "para",
        "del",
        "por",
        "como",
        "en",
        "que",
        "se",
        "la",
        "el",
        "un",
        "su",
        "sus",
        "al",
        "más",
    },
}


def evidence(p):
    t = (
        p["answer"]
        if len(p["answer"]) > 110
        else p["prompt"].partition("\n\n")[2] + " " + p["answer"]
    )
    words = set(re.findall(r"[^\W\d_]+", t.casefold()))
    lang = p["detected"]
    if lang not in SIGNALS or len(words & SIGNALS[lang]) < 5:
        return False
    if p["side"] == "fo" and len(words & (FO - {"til", "sum", "eg", "ella", "av"})) > 1:
        return False
    if lang == "DANISH" and not words & {
        "af",
        "ikke",
        "jeg",
        "fra",
        "mellem",
        "efter",
        "deres",
        "den",
        "som",
        "eller",
        "hvor",
        "ved",
        "dette",
    }:
        return False
    if lang in ("BOKMAL", "NYNORSK") and not words & {
        "av",
        "ikke",
        "etter",
        "de",
        "seg",
        "hva",
        "uten",
        "blir",
        "fra",
        "den",
        "mellom",
        "noko",
        "frå",
        "eller",
        "på",
        "med",
    }:
        return False
    return not (
        p["side"] == "no"
        and not len(
            words
            & {
                "af",
                "efter",
                "gennem",
                "også",
                "hvad",
                "fra",
                "mellem",
                "nogen",
                "bliver",
                "noget",
            }
        )
        >= 2
    )


def flagged(tag):
    folder = ROOT / ("check-" + tag)
    for k, v in load(folder / "pins.json").items():
        if file_hash(folder / k) != v:
            raise ValueError(k)
    votes = [
        {p["id"]: p["decision"] for p in rows(path)}
        for path in folder.glob("vote-*.jsonl")
    ]
    if len(votes) != 2:
        raise ValueError(tag)
    actual = [
        p
        for p in rows(folder / "input.jsonl")
        if all(d[p["id"]] == "reject" for d in votes)
    ]
    if actual != list(rows(folder / "flagged.jsonl")):
        raise ValueError(tag)
    return actual


def main():
    holds = {}

    def add(p, reason):
        holds[tuple(p["coord"])] = {
            k: p[k] for k in ("coord", "row", "source", "stage")
        } | {"reason": reason, "evidence": digest(p)}

    a = list(rows(ROOT / "check-math/input.jsonl"))
    for i in [*answers(), *EXTRA]:
        add(a[i], "math")
    from scripts.dfm16_ten.semantic import FIX

    manual = {
        p["id"] for i, p in enumerate(rows(ROOT / "check-pair/input.jsonl")) if i in FIX
    }
    for p in flagged("pair"):
        if p["id"] in manual:
            add(p, "semantic-or-ocr")
        q = clean(p)
        s = p["answer"].split("<turn|>")[0]
        if (
            len(q.partition("\n\n")[2].split()) >= 4
            and years(q) != years(s)
            and numbers(q) != numbers(s)
            and (
                years(q) - years(s)
                and years(s) - years(q)
                or not re.search(r"\d[ .,]\d{3}", q + s)
            )
        ):
            add(p, "translation-year")
    for p in flagged("language"):
        if (
            p["side"] == "fo-source"
            and len(set(p["prompt"].lower().split()) & STRONG) >= 2
        ):
            add(p, "fo-source-nordic")
        if (
            "dynaword-fo" in p["source"]
            and len(set(p["answer"].lower().split()) & STRONG) >= 3
        ):
            add(p, "fo-target-nordic")
    for p in flagged("nordic"):
        if evidence(p):
            add(p, p["side"] + "-" + p["detected"])
    inventory.T = sentinel.T = DEST
    data, ends = inventory.sources()
    fields = inventory.arrays(0)
    for coord, p in holds.items():
        key = tuple(int(v[p["row"]]) for v in fields)
        src = data[ends.searchsorted(coord[2], side="right")]
        if key != coord or p["source"] != src["source"] or p["stage"] != src["stage"]:
            raise ValueError(p)
    keep = []
    seen = {
        normalized(p["messages"][0]["content"])
        for p in rows(OLD / "candidate/edition-packets.jsonl")
    }
    for name in ["math-fix", "more-math", "translation-fix", "semantic"]:
        for p in rows(ROOT / name / "kept.jsonl"):
            k = tuple(p["coord"])
            q = normalized(p["messages"][0]["content"])
            if k not in holds or q in seen:
                continue
            if "replacement" in holds[k]:
                raise ValueError(k)
            seen.add(q)
            holds[k]["replacement"] = p["id"]
            keep.append(p)
    ledger = ROOT / "holds.jsonl"
    immutable_rows(ledger, list(holds.values()))
    report = {
        "ledger": file_hash(ledger),
        "held": len(holds),
        "reason": Counter(p["reason"] for p in holds.values()),
        "repaired": Counter(p["group"] for p in keep),
    }
    print(report)
    immutable(ROOT / "changes.json", report)
    export(keep, ROOT / "repairs")


if __name__ == "__main__":
    main()
