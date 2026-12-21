"""Reconcile independent judgments with frozen v4 evidence and preserve abstentions."""

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from scripts.dfm16_validation.blind import (
    MODELS,
    OUT,
    ROOT,
    chats,
    corrections,
    read,
    sentences,
)
from scripts.dfm16_validation.extra import prior

QUOTES = {("grounded-instruct", i) for i in [6179, 13234, 13920, 16631, 19331]} | {
    ("multiturn", i) for i in [2872, 4386, 10220, 11433]
}


def rows(name):
    with (OUT / (name + ".jsonl")).open() as f:
        yield from map(json.loads, f)


def decision(row):
    if (
        row["model"] != MODELS[2]
        or row["decision"] not in ["accept", "reject", None]
        or row["attempt"] not in (1, 2)
    ):
        raise ValueError(row)
    return row["decision"] or "abstain"


def audit(name, source, summary):
    a = {}
    counts = Counter()
    for r in rows(name):
        d = decision(r)
        counts[r["expected"].split("/")[-1] + "_" + d] += 1
        if r["expected"] == "case":
            if r["id"] in a:
                raise ValueError(name)
            a[r["id"]] = r
    pending = set(a)
    for k, _, val in source():
        pending.remove(k)
        if (
            hashlib.sha256(json.dumps(val, sort_keys=True).encode()).hexdigest()
            != a[k]["sha256"]
        ):
            raise ValueError(k)
    if pending:
        raise ValueError(name)
    summary[name] = counts
    return {k: decision(v) for k, v in a.items()}


def main():
    summary = {}
    reviewers = {
        n: audit(n, source, summary)
        for n, source in [
            ("sentence", sentences),
            ("pair", corrections),
            ("chat", chats),
            ("prior", prior),
        ]
    }
    pred = {r["id"]: r["verdicts"] for r in read("predictions")}
    pairs = {r["id"]: r["verdicts"] for r in read("corrections")}
    screen = {r["id"]: r["decisions"] for r in read("synthetic-screen")}
    edits = {r["id"]: r["changes"] for r in rows("edits")}
    notes = {}
    for line in Path(__file__).with_name("notes.tsv").read_text().splitlines():
        key, status, reason = line.split("\t")
        if key in notes:
            raise ValueError(key)
        notes[key] = {"status": status, "reason": reason}
    m = np.load(ROOT / "policy.npy", "r")
    flags = defaultdict(list)
    for r in rows("phrases"):
        flags[r["id"]].append(r["phrase"])
    retained = Counter()
    stats = defaultdict(Counter)
    note_lang = defaultdict(set)
    with (OUT / "review.jsonl").open("w") as f:

        def emit(group, key, lang, bits, lookup=None, **details):
            note = notes.pop(lookup, None)
            if note:
                note_lang[group].add(lang)
            stats[group]["total"] += 1
            if bits == 0:
                stats[group]["retained"] += 1
            if note:
                stats[group][note["status"]] += 1
            print(
                json.dumps(
                    dict(
                        group=group,
                        id=key,
                        language=lang,
                        v4_bits=bits,
                        assessment=note,
                        **details,
                    ),
                    ensure_ascii=False,
                ),
                file=f,
            )

        for r in read("samples"):
            i = r["id"]
            k = str(i)
            mismatch = (
                i in pred
                and pred[i] != [["reject", "reject"], ["accept", "accept"]][r["label"]]
            )
            disputed = i in pairs and pairs[i] != ["accept", "accept"]
            if mismatch or disputed:
                emit(
                    "dala",
                    i,
                    r["language"],
                    int(m[i]),
                    k,
                    gemma_sentence=pred.get(i),
                    gemma_pair=pairs.get(i),
                    independent_sentence=reviewers["sentence"].get(k),
                    independent_pair=reviewers["pair"].get(k),
                    lexical_changes=edits.get(i),
                    label=r["label"],
                )
        for r in read("conversation-map"):
            k = r["id"]
            if k not in flags and k not in screen:
                continue
            bits = int(m[r["start"]])
            lang = r["language"]
            if k in flags:
                tag = (
                    "quote_or_example"
                    if lang == "nn" and (r["task"], r["index"]) in QUOTES
                    else "source_check"
                    if lang == "nn"
                    and (r["task"], r["index"]) == ("summary-rewrite", 6371)
                    else "language_risk"
                )
                emit(
                    "phrase_" + lang,
                    k,
                    lang,
                    bits,
                    phrases=flags[k],
                    classification=tag,
                    task=r["task"],
                    index=r["index"],
                    start=r["start"],
                    end=r["end"],
                    gemma=screen.get(k),
                    independent=reviewers["chat"].get(k),
                )
                stats["phrase_" + lang][tag] += 1
                if not bits:
                    retained[tag] += 1
            if k in screen and ("reject" in screen[k] or lang == "fo"):
                lookup = f"{lang}-{r['index']}" if r["task"] == "openhermes" else None
                emit(
                    "synthetic",
                    k,
                    lang,
                    bits,
                    lookup,
                    gemma=screen[k],
                    independent=reviewers["chat"][k],
                    task=r["task"],
                    index=r["index"],
                )
        for k, lang, _ in prior():
            emit("prior", k, lang, None, independent=reviewers["prior"][k])
        for r in read("repair-proposals"):
            emit(
                "edit",
                r["id"],
                "nn",
                None,
                independent=reviewers["chat"]["edit-" + r["id"]],
                remaining_bokmal="til rådighet" in r["messages"][0]["content"],
            )
    if (
        notes
        or len(note_lang["dala"]) != 50
        or len(note_lang["synthetic"]) != 19
        or len(flags) != stats["phrase_fo"]["total"] + stats["phrase_nn"]["total"]
    ):
        raise ValueError((notes, note_lang))
    nordic = defaultdict(Counter)
    for r in rows("nordic"):
        for model, vote in r["votes"].items():
            nordic[model][r["expected"] + "_" + str(vote)] += 1
    summary.update(
        groups=stats,
        retained_phrases=retained,
        notes_languages={k: len(v) for k, v in note_lang.items()},
        nordic=nordic,
    )
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
