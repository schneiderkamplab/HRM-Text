"""Find suspect language spans, separately from requests and explicit source languages."""

import multiprocessing as mp
import re
from collections import Counter

import numpy as np

from dfm12.io import digest
from scripts.dfm16_scale import inventory, sentinel
from scripts.dfm16_scale.patch import DEST
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_ten.stories import ROOT

NORDIC = {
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
    "flere",
    "eller",
    "skal",
    "være",
    "bliver",
    "blev",
    "havde",
    "kunne",
    "efter",
    "fra",
    "deres",
    "sådan",
    "mellem",
    "derfor",
    "under",
    "ved",
    "kun",
    "når",
    "dem",
    "det",
    "den",
    "som",
    "har",
    "til",
    "med",
    "af",
    "en",
    "et",
    "men",
    "hvis",
    "hos",
    "ville",
    "gennem",
    "blant",
    "hva",
    "mye",
    "hvorfor",
    "noe",
    "noen",
    "bare",
    "etter",
    "over",
    "kommer",
    "finnes",
    "slik",
    "fordi",
    "deg",
    "seg",
    "hun",
    "dere",
    "vi",
    "for",
    "på",
    "av",
    "blir",
    "skjønner",
    "hvor",
    "går",
}
STRONG = {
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
    "kun",
    "når",
    "af",
    "hvis",
    "gennem",
    "blant",
    "hva",
    "mye",
    "hvorfor",
    "noe",
    "noen",
    "bare",
    "etter",
    "finnes",
    "slik",
    "deg",
    "seg",
    "hun",
    "dere",
    "av",
    "blir",
    "skjønner",
}
FO = {
    "tað",
    "sum",
    "við",
    "frá",
    "hevur",
    "varð",
    "fyri",
    "hann",
    "hon",
    "hava",
    "ella",
    "eisini",
    "eru",
    "tú",
    "ikki",
    "hjá",
    "tí",
    "teir",
    "okkum",
    "tær",
    "hetta",
    "til",
    "hesum",
    "eini",
    "úr",
    "tá",
    "vóru",
    "eg",
    "millum",
}


def side(q, a, name):
    q = q.split("<|turn>user\n")[-1].split("<turn|>")[0]
    a = a.split("<turn|>")[0]
    title, _, body = q.partition("\n\n")
    if "opus_da_en" in name:
        return "pair", q, a
    if (
        "Faroese into" in title
        or "fra færøsk" in title
        or ("Translate into English" in title and "fo-en" in name)
    ):
        return "fo-source", body, a
    if "into Faroese" in title or "til færøsk" in title:
        return "fo-target", a, q
    if "parallel" in name:
        return "context", q, a
    if "opus" in name:
        return "unknown", q, a
    return ("is-target" if "dfm16-is-" in name else "fo-target"), a, q


def suspect(t):
    w = set(re.findall(r"[^\W\d_]+", t.lower()))
    return len(w & STRONG) >= 2 and len(w & NORDIC) >= 4 and len(w & FO) <= 1


def scan(chunk):
    stats = Counter()
    out = []
    for a, b, x, y, j, i in chunk.tolist():
        name = data[j]["source"]
        q = decode(a, b)
        ans = decode(x, y)
        tag, t, u = side(q, ans, name)
        stats[tag] += 1
        why = None
        if tag == "pair":
            src = q.partition("\n\n")[2].split("<turn|>")[0]
            nums = lambda s: set(re.findall(r"(?<!\d)\d{4,}(?!\d)", s))
            if nums(src) != nums(ans) and nums(src) and nums(ans):
                why = "numbers"
            elif i % 997 == 0:
                why = "control"
        elif tag != "unknown" and (
            suspect(t) or (tag == "fo-target" and "Translate" not in q and suspect(u))
        ):
            why = "language"
        if why:
            out.append(
                {
                    "id": digest([a, b, x, y]),
                    "coord": [a, b, x, y],
                    "row": i,
                    "source": name,
                    "stage": data[j]["stage"],
                    "side": tag,
                    "reason": why,
                    "prompt": q,
                    "answer": ans,
                }
            )
    return stats, out


def main():
    global data, decode
    inventory.T = sentinel.T = DEST
    data, ends = inventory.sources()
    decode = sentinel.text()
    f = inventory.arrays(0)
    kinds = np.array(
        [
            0
            if "dala" in r["source"]
            else 2
            if "opus_da_en" in r["source"]
            else int(
                bool(
                    re.search(
                        "faroese|[-_]fo[-_.]|dfm16-is-|dfm16-mt-parallel", r["source"]
                    )
                )
            )
            for r in data
        ]
        + [0]
    )
    parts = []
    for start in range(0, len(f[0]), 4000000):
        j = ends.searchsorted(f[2][start : start + 4000000], side="right")
        code = kinds[j]
        ix = np.flatnonzero((code == 1) | ((code == 2) & (np.arange(len(j)) % 25 == 0)))
        parts.append(np.column_stack([j[ix], ix + start]))
    sel = np.concatenate(parts)
    a = np.column_stack([*[v[sel[:, 1]] for v in f], sel]).astype("i8")
    a = a[a[:, 2].argsort()]
    print(len(a), flush=True)
    stats = Counter()
    out = {}
    with mp.get_context("fork").Pool(16) as pool:
        for counts, rows in pool.imap(
            scan, [a[i : i + 2000] for i in range(0, len(a), 2000)]
        ):
            stats.update(counts)
            for p in rows:
                out[p["id"]] = p
    immutable_rows(ROOT / "suspects.jsonl", list(out.values()))
    report = {"counts": stats, "unique": Counter(p["reason"] for p in out.values())}
    immutable(ROOT / "languages.json", report)
    print(report)


if __name__ == "__main__":
    main()
