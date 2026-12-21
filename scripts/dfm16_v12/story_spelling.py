"""Measure Danish dictionary coverage against blind inspection. No automatic exclusions."""

import csv
from collections import Counter
from pathlib import Path

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.da_fidelity import verify
from scripts.dfm16_v12.story_danish_pilot import NAME, ROOT, WRITER
from scripts.dfm16_validation.lexical import DIR, Dictionary, words


def unknown(source, text, check):
    names = {w for w in words(source) if w.istitle()}
    return sorted(
        {
            w
            for w in words(text)
            if w not in names and not check(w) and not check(w.lower())
        }
    )


def main():
    source = ROOT / f"{NAME}-briefs.jsonl"
    originals = {
        p["id"]: p["original"]
        for p in rows(source)
        if p["task"] in ("summary", "rewrite", "qa")
    }
    path = ROOT / f"{NAME}-translation-{WRITER}.jsonl"
    if not path.exists():
        from scripts.dfm16_v12.da_fidelity import journal

        path = journal(originals)
    notes = Path(__file__).with_name("da_fidelity.tsv")
    with notes.open() as stream:
        pairs, results = verify(
            originals, rows(path), csv.DictReader(stream, delimiter="\t")
        )
    dictionary = Dictionary("da")
    try:
        flags = {k: unknown(originals[k], pairs[k], dictionary.check) for k in results}
    finally:
        dictionary.close()
    counts = Counter(
        f"{results[k]}/{'flag' if v else 'none'}" for k, v in flags.items()
    )
    report = {
        "training_ready": False,
        "counts": counts,
        "unknown": flags,
        "hashes": {
            f.name: file_hash(f)
            for f in (
                source,
                notes,
                DIR / "da.dic",
                DIR / "da.aff",
                DIR / "usr/lib/x86_64-linux-gnu/libhunspell-1.7.so.0",
            )
        },
    }
    immutable(ROOT / f"{NAME}-spelling-{digest(report)[:16]}.json", report)
    print(counts)
    print({k: v for k, v in flags.items() if v})


if __name__ == "__main__":
    main()
