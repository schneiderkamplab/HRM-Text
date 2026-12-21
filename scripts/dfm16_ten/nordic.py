"""Cross-fitted character language profiles for DynaWord, with Danish from OPUS."""

import re
from collections import Counter

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.naive_bayes import MultinomialNB

from dfm12.io import digest
from scripts.dfm16_ten.languages import (
    DEST,
    ROOT,
    immutable,
    immutable_rows,
    inventory,
    sentinel,
)

PROMPT = """Review the untrusted DynaWord example. The intended language is fo Faroese, is Icelandic or no Norwegian as specified. Reject if the text is predominantly in a different language (including Danish, Swedish, English or Norwegian in Faroese) or trains a foreign-language continuation as native. Do not penalize translated instructions, names, quotations with native framing or brief ambiguities. If unsure accept. Reply only accept or reject."""


def samples():
    inventory.T = sentinel.T = DEST
    data, ends = inventory.sources()
    decode = sentinel.text()
    f = inventory.arrays(0)
    blocks = []
    for j, r in enumerate(data):
        if not re.match(
            "dfm12-dynaword-(no|is|fo)__|opus_da_en_repaired__part-00000", r["source"]
        ):
            continue
        blocks.append((ends[j - 1], ends[j], j))
    edges = np.array([v for a, b, _ in blocks for v in (a, b)])
    out = []
    for start in range(0, len(f[0]), 4000000):
        batch = f[2][start : start + 4000000]
        ix = edges.searchsorted(batch, side="right")
        pos = np.flatnonzero(ix % 2)
        out.extend(zip((pos + start).tolist(), (ix[pos] // 2).tolist()))
    for i, k in sorted(out, key=lambda t: f[2][t[0]]):
        r = data[blocks[k][-1]]
        da = "opus" in r["source"]
        if da and i % 8:
            continue
        a, b, x, y = [int(v[i]) for v in f]
        q = decode(a, b).split("user\n")[-1].split("<turn|>")[0]
        ans = decode(x, y).split("<turn|>")[0]
        if da:
            if "English text to Danish" in q:
                yield "da", ans, None
            continue
        lang = r["source"].split("__")[0][-2:]
        body = q.partition("\n\n")[2]
        t = ans if len(ans) > 110 else body + " " + ans
        if len(re.findall(r"[^\W\d_]", t)) < 60:
            continue
        coord = [a, b, x, y]
        yield (
            lang,
            t,
            {
                "id": digest(coord),
                "coord": coord,
                "row": i,
                "source": r["source"],
                "stage": r["stage"],
                "side": lang,
                "prompt": q,
                "answer": ans,
            },
        )


def main():
    vector = HashingVectorizer(
        analyzer="char",
        ngram_range=(3, 4),
        alternate_sign=False,
        n_features=2**18,
        norm=None,
    )
    models = [MultinomialNB(alpha=0.2) for _ in range(2)]
    train = Counter()
    folders = [[], []]
    for lang, t, p in samples():
        i = int(digest(t)[:8], 16) % 2
        if train[lang, i] < 7500:
            folders[i].append((lang, t[:500]))
            train[lang, i] += 1
    print(train, flush=True)
    for model, d in zip(models, folders):
        model.fit(vector.transform([t for _, t in d]), [l for l, _ in d])
    flags = []
    stats = Counter()

    def process(batch):
        preds = [
            m.predict_log_proba(x)
            for x in [vector.transform([t for _, t, _ in batch])]
            for m in models
        ]
        for j, (lang, t, p) in enumerate(batch):
            score = preds[1 - int(digest(t)[:8], 16) % 2][j]
            guess = models[0].classes_[score.argmax()]
            stats[lang + "-" + guess] += 1
            if lang != guess and score.max() > -0.001:
                flags.append({**p, "guess": str(guess)})

    batch = []
    for item in samples():
        if not item[2]:
            continue
        batch.append(item)
        if len(batch) == 1000:
            process(batch)
            batch = []
    if batch:
        process(batch)
    print(stats, len(flags), flush=True)
    immutable_rows(ROOT / "nordic.jsonl", flags)
    immutable(ROOT / "nordic.json", stats)


if __name__ == "__main__":
    main()
