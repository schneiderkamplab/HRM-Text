"""Extend the sealed sample without changing inherited draws or their order."""

import csv
import hashlib
import json
import shutil
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

BASE = Path("data/sampled_dfm16_quality_v2_20261217")
OUT = Path("data/sampled_dfm16_story5_v1")
PUB = Path("data/dfm16/quality-revision/story5-01/publication/metadata")
FIELDS = ["inst_start", "inst_len", "resp_start", "resp_len", "category_id"]


def read(p):
    return json.loads(p.read_text())


def write(p, v):
    p.write_text(json.dumps(v, indent=2) + "\n")


def load(p):
    return np.load(p, "r")


def main():
    from scripts.dfm16_v13.expansion.trial import shift, transform

    OUT.mkdir()
    for name in [
        "chat_template.jinja",
        "tokens.base.npy",
        "removal-intervals.npy",
        "token-blocks.json",
    ]:
        if not (OUT / name).exists():
            (OUT / name).symlink_to((BASE / name).resolve())
    parts = read(BASE / "tokens.parts.json")
    base = parts["base_length"]
    old = load(BASE / "tokens.suffix.npy")
    extra = load(PUB / "tokens.npy")
    offset = base + len(old)
    suffix = np.lib.format.open_memmap(
        OUT / "tokens.suffix.npy", "w+", old.dtype, (len(old) + len(extra),)
    )
    suffix[: len(old)] = old
    suffix[len(old) :] = extra
    suffix.flush()
    parts.update(
        suffix_length=len(suffix), suffix_sha256=hashlib.sha256(suffix).hexdigest()
    )
    write(OUT / "tokens.parts.json", parts)
    with (PUB / "selection.jsonl").open() as f:
        sel = {r["id"]: r for r in map(json.loads, f)}
    draws = []
    totals = Counter()

    def key(a, b, c, d):
        return hashlib.sha256(a[b : b + c + d]).digest(), c, d

    expected = Counter()
    for i, _, a, b, c in read(PUB / "render.json")["targets"]:
        r = sel[i]
        n = 5 - int(r["existing"])
        if n == 4:
            expected[key(extra, a, b, c)] += 1
        draws.extend([[offset + a, b, offset + a + b, c, 2]] * n)
        totals.setdefault((r["language"], n), Counter()).update(
            rows=n, tokens=n * (b + c), response_tokens=n * c
        )
    assert len(draws) == 99458 and len(expected) == 657

    def epoch(e):
        src = BASE / f"epoch_{e}"
        dst = OUT / src.name
        dst.mkdir(exist_ok=True)
        review = read(src / "review.json")
        rng = np.random.default_rng(162100 + e)
        size = review["rows"] + len(draws)
        pos = np.sort(rng.choice(size, len(draws), replace=False))
        vals = rng.permutation(np.array(draws))
        np.save(OUT / f"edited-{e}.npy", pos)
        for j, name in enumerate(FIELDS):
            f = src / (name + ".npy")
            if not f.exists() and j == 4:
                continue
            arr = load(f)
            out = np.lib.format.open_memmap(dst / f.name, "w+", arr.dtype, (size,))
            transform(out, arr, np.array([], dtype=np.int64), pos, vals[:, j])
            out.flush()
            assert np.array_equal(out[pos], vals[:, j])
        ins = load(src / "insertions.npy").copy()
        ins[:, 0] = shift(ins[:, 0], pos)
        np.save(dst / "insertions.npy", ins)
        shutil.copyfile(src / "inventory.csv", dst / "inventory.csv")
        with (dst / "inventory.csv").open("a") as f:
            for (lang, n), v in totals.items():
                csv.writer(f).writerow(
                    [
                        "story5",
                        f"simplestories-{lang}-{n}extra",
                        v["rows"],
                        v["tokens"],
                        v["response_tokens"],
                        n,
                        v["rows"] // n,
                    ]
                )
                for k in v:
                    review[k] += v[k]
        write(dst / "review.json", review)
        a, b, c, d = [load(dst / (x + ".npy")) for x in FIELDS[:4]]
        assert (
            int(d.sum()) == review["response_tokens"]
            and int(b.sum()) + int(d.sum()) == review["tokens"]
        )
        found = Counter()
        lengths = {x[1:] for x in expected}
        for start in range(0, size, 2000000):
            u = a[start : start + 2000000]
            ix = np.flatnonzero((u >= base) & (u < offset)) + start
            for x, y, z, t in zip(
                a[ix].tolist(), b[ix].tolist(), c[ix].tolist(), d[ix].tolist()
            ):
                if (y, t) in lengths and x + y == z:
                    k = key(old, x - base, y, t)
                    if k in expected:
                        found[k] += 1
        print(e, review["tokens"], sum(found.values()), flush=True)
        assert found == expected
        return review

    with ThreadPoolExecutor(3) as pool:
        reviews = list(pool.map(epoch, range(3)))
    meta = read(BASE / "metadata.json")
    meta.pop("qualification_sha256")
    meta.update(
        training_ready=False,
        qualification_required=True,
        index_parent=str(BASE),
        total_length=round(sum(r["tokens"] for r in reviews) / 3),
        story5_exposures=5,
    )
    meta["tokenizer_info"]["chat_template_path"] = str(
        (OUT / "chat_template.jinja").absolute()
    )
    write(OUT / "metadata.json", meta)


if __name__ == "__main__":
    main()
