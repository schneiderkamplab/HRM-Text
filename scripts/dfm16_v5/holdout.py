"""Fresh natural-context sensitivity check using unseen paired DaLA spelling edits."""

import json
import random

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_pairs.index import BASE
from scripts.dfm16_pairs.pairs import by_language
from scripts.dfm16_v5.audit import ROOT, RULES, D, packet, read, run
from scripts.dfm16_validation.lexical import DIR, Dictionary


def generate():
    data = np.load(ROOT / "targets.npy", "r")
    z = np.load(ROOT / "features.npy", "r")
    peers = np.load(ROOT / "peers.npy", "r")
    v = np.load(BASE / "tokens.npy", "r")
    mask = np.load(ROOT / "policy.npy", "r")
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    old = {r["id"] for r in read("samples")}
    items = []
    for lang in RULES:
        rng = random.Random("v5-holdout-" + lang)
        dictionary = Dictionary(lang) if (DIR / (lang + ".dic")).exists() else None
        ranges = by_language()[lang]
        n = 0
        for _ in range(50000):
            _, shard = rng.choice(ranges)
            i = rng.randrange(shard["left"], shard["right"])
            if mask[i] or i in old or z[i]["label"] != 0:
                continue
            r = data[i]
            co = data[peers[i]]
            src = tok.decode(
                v[
                    int(r["a"]) + int(z[i]["prefix"]) : int(r["a"]) + int(r["b"]) - 5
                ].tolist()
            )
            dst = tok.decode(v[int(co["x"]) : int(co["x"]) + int(co["y"]) - 2].tolist())
            if not 35 <= len(dst) <= 180:
                continue
            u = src.split()
            w = dst.split()
            if len(u) != len(w):
                continue
            change = [(a, b) for a, b in zip(u, w, strict=True) if a != b]
            if len(change) != 1:
                continue
            a, b = change[0]
            if not (
                a.isalpha()
                and b.isalpha()
                and a.islower()
                and b.islower()
                and len(b) >= 5
            ):
                continue
            if dictionary and (dictionary.check(a) or not dictionary.check(b)):
                continue
            items.append(
                {
                    "id": i,
                    "language": lang,
                    "original": src,
                    "reference": dst,
                    "dictionary": bool(dictionary),
                }
            )
            n += 1
            if n == 20:
                break
        if dictionary:
            dictionary.close()
        if n != 20:
            raise ValueError((lang, n))
    with (D / "natural.jsonl").open("w") as f:
        for item in items:
            print(json.dumps(item, ensure_ascii=False), file=f)


def examples():
    result = []
    for r in map(json.loads, (D / "natural.jsonl").open()):
        for slot, verdict in [("original", "reject"), ("reference", "accept")]:
            result.append(
                (
                    str(r["id"]) + "/" + slot,
                    verdict,
                    packet(r["language"], [{"role": "assistant", "content": r[slot]}]),
                )
            )
    random.Random(510).shuffle(result)
    return result


if __name__ == "__main__":
    generate()
    run("holdout", examples)
