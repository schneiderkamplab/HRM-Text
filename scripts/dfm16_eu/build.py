"""Apply source caps to the shuffled standard draws, preserving relative order."""

import csv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from scripts.dfm16_story5.build import FIELDS, load, read, write

from .index import BASE, ULTRA, P, caps

DEST = Path("data/sampled_dfm16_european_v2")


def epoch(e):
    src = BASE / f"epoch_{e}"
    dst = DEST / src.name
    dst.mkdir(exist_ok=True)
    rows = caps(e)
    with (src / "inventory.csv").open() as f:
        inv = list(csv.DictReader(f))
    ix = load(P / f"ix-{e}.npy")
    labels = load(P / f"labels-{e}.npy")
    order = np.argsort(labels, kind="stable")
    counts = np.bincount(labels, minlength=len(rows))
    assert all(
        r["response_source"] == i["response_source"]
        and r["stage"] == i["stage"]
        and int(i["rows"]) == int(r["parent_rows"])
        for r, i in zip(rows, inv, strict=True)
    )
    drop = np.zeros(len(ix), bool)
    a, b = [load(src / f"{k}_len.npy")[ix] for k in ("inst", "resp")]
    start = 0
    for j, (r, i, n) in enumerate(zip(rows, inv, counts, strict=True)):
        if not n:
            assert r["posttrain"] == r["parent_rows"]
            continue
        ids = order[start : start + n]
        start += n
        assert (
            n == int(i["rows"])
            and b[ids].sum() == int(i["response_tokens"])
            and (a[ids] + b[ids]).sum() == int(i["sampled_tokens"])
        ), (j, i)
        if i["response_source"] == ULTRA:
            lang = load(P / "ultra.npy")
            assert (lang[1:, 0] > lang[:-1, 0]).all()
            x = load(src / "resp_start.npy")[ix[ids]]
            loc = np.searchsorted(lang[:, 0], x)
            assert np.array_equal(lang[loc, 0], x)
            drop[ids] = lang[loc, 1] != 1
            print(e, "ultra removed", drop[ids].sum(), flush=True)
        else:
            retain = int(r["posttrain"])
            drop[ids] = True
            if retain:
                selected = np.random.default_rng([162121, e, j]).choice(
                    ids, retain, replace=False
                )
                drop[selected] = False
        keep = ids[~drop[ids]]
        i.update(
            rows=len(keep),
            sampled_tokens=int((a[keep] + b[keep]).sum()),
            response_tokens=int(b[keep].sum()),
        )
    assert start == len(ix)
    transformed = np.array(
        [r["group"] in ("text_transform", "reconstruction") for r in rows]
    )[labels]
    bins = np.histogram(
        ix[transformed & ~drop], bins=10, range=(0, read(src / "review.json")["rows"])
    )[0]
    assert bins.max() < 1.05 * bins.min()
    write(DEST / f"transformed-deciles-{e}.json", bins.tolist())
    removed = ix[drop]
    np.save(DEST / f"removed-{e}.npy", removed)
    with (dst / "inventory.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=inv[0].keys())
        w.writeheader()
        w.writerows(inv)
    review = read(src / "review.json")
    size = review["rows"] - len(removed)
    review.update(
        rows=size,
        tokens=review["tokens"] - int((a[drop] + b[drop]).sum()),
        response_tokens=review["response_tokens"] - int(b[drop].sum()),
        european_removed=len(removed),
    )
    for k, z in [
        ("rows", "rows"),
        ("tokens", "sampled_tokens"),
        ("response_tokens", "response_tokens"),
    ]:
        assert review[k] == sum(int(i[z]) for i in inv)
    print(e, size, review["tokens"], review["response_tokens"], flush=True)
    write(dst / "review.json", review)

    def project(pos):
        assert not np.intersect1d(pos, removed, assume_unique=True).size
        return pos - removed.searchsorted(pos)

    ins = load(src / "insertions.npy").copy()
    ins[:, 0] = project(ins[:, 0])
    np.save(dst / "insertions.npy", ins)
    orig = load(BASE / f"edited-{e}.npy")
    edited = project(orig)
    np.save(DEST / f"edited-{e}.npy", edited)
    for k in FIELDS:
        if k == "category_id" and e:
            continue
        name = k + ".npy"
        arr = load(src / name)
        out = np.lib.format.open_memmap(dst / name, "w+", arr.dtype, (size,))
        cursor = 0
        for s in range(0, len(arr), 4000000):
            stop = min(s + 4000000, len(arr))
            lo, hi = removed.searchsorted([s, stop])
            kept = np.delete(arr[s:stop], removed[lo:hi] - s)
            out[cursor : cursor + len(kept)] = kept
            cursor += len(kept)
        out.flush()
        assert cursor == size and np.array_equal(arr[orig], out[edited])
        if k == "resp_len":
            assert int(out.sum()) == review["response_tokens"]
        if k == "inst_len":
            assert int(out.sum()) == review["tokens"] - review["response_tokens"]
    return review


def main():
    meta = read(BASE / "metadata.json")
    assert meta["training_ready"]
    DEST.mkdir(exist_ok=True)
    assert not (DEST / "metadata.json").exists()
    for p in BASE.iterdir():
        if (
            p.name.startswith(("tokens.", "chat_template", "removal-", "token-blocks"))
            and not (DEST / p.name).exists()
        ):
            (DEST / p.name).symlink_to(p.absolute())
    with ThreadPoolExecutor(3) as pool:
        reports = list(pool.map(epoch, range(3)))
    meta.pop("qualification_sha256")
    meta.update(
        index_parent=str(BASE),
        profile="posttrain",
        training_ready=False,
        qualification_required=True,
        total_length=round(sum(x["tokens"] for x in reports) / 3),
    )
    meta["tokenizer_info"]["chat_template_path"] = str(
        (DEST / "chat_template.jinja").absolute()
    )
    write(DEST / "metadata.json", meta)


if __name__ == "__main__":
    main()
