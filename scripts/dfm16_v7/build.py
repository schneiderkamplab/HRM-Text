"""Reproject v6 draws using exact identities. Preserve order and multiplicity."""

import csv
import hashlib
import json
import shutil
import sys

import numpy as np
from numba import njit

from scripts.dfm16_qualify import pack
from scripts.dfm16_qualify.build import FIELDS
from scripts.dfm16_v7.census import BASE, LOG, OUT, V, load
from scripts.dfm16_v7.source import S


@njit
def lookup(table, keys, a, n, x, y):
    idx = []
    ids = []
    for j in range(len(a)):
        z = (x[j] * 2654435761) & (len(table) - 1)
        while table[z]:
            k = table[z] - 1
            if (
                keys[k, 2] == x[j]
                and keys[k, 0] == a[j]
                and keys[k, 1] == n[j]
                and keys[k, 3] == y[j]
            ):
                idx.append(j)
                ids.append(k)
                break
            z = (z + 1) & (len(table) - 1)
    return np.array(idx, dtype=np.int64), np.array(ids, dtype=np.int64)


@njit
def make(keys):
    size = 1
    while size < len(keys) * 4:
        size *= 2
    table = np.zeros(size, np.int32)
    for k in range(len(keys)):
        z = (keys[k, 2] * 2654435761) & (size - 1)
        while table[z]:
            z = (z + 1) & (size - 1)
        table[z] = k + 1
    return table


def setup():
    if (OUT / "metadata.json").exists():
        raise ValueError("existing")
    meta = json.loads((BASE / "metadata.json").read_text())
    meta["v6_qualification_sha256"] = meta.pop("qualification_sha256")
    if (
        hashlib.sha256((BASE / "validated.json").read_bytes()).hexdigest()
        != meta["v6_qualification_sha256"]
    ):
        raise ValueError("parent")
    (OUT / "tokens.base.npy").symlink_to("../" + BASE.name + "/tokens.base.npy")
    for f in ("chat_template.jinja", "removal-intervals.npy", "token-blocks.json"):
        shutil.copyfile(BASE / f, OUT / f)
    m = json.loads((BASE / "tokens.parts.json").read_text())
    s = load(OUT, "tokens.suffix")
    old = load(BASE, "tokens.suffix")
    if not np.array_equal(s[: len(old)], old):
        raise ValueError("parent suffix")
    m.update(suffix_length=len(s), suffix_sha256=hashlib.sha256(s).hexdigest())
    (OUT / "tokens.parts.json").write_text(json.dumps(m, indent=2))
    meta.update(
        index_parent=str(BASE),
        review_parent=str(BASE),
        training_ready=False,
        qualification_required=True,
    )
    meta["tokenizer_info"]["chat_template_path"] = str(
        (OUT / "chat_template.jinja").resolve()
    )
    (OUT / "metadata.json").write_text(json.dumps(meta, indent=2))


def epoch(e):
    if (OUT / "validated.json").exists():
        raise ValueError("immutable")
    src = BASE / f"epoch_{e}"
    dest = OUT / src.name
    dest.mkdir(exist_ok=True)
    holds = load(V, "holds")
    changes = load(V, "changes")
    ids = np.r_[holds["k"], changes[:, 0]]
    keys = load(LOG / "eligibility", "keys")[ids]
    counts = load(LOG / "eligibility", "counts")[ids, e]
    if len(np.unique(ids)) != len(ids):
        raise ValueError("duplicate")
    table = make(keys)
    names = list(FIELDS) + (["category_id"] if e == 0 else [])
    data = [load(src, k) for k in names]
    total = len(data[0]) - int(counts[: len(holds)].sum())
    out = [
        np.lib.format.open_memmap(
            dest / (k + ".npy"), mode="w+", dtype=a.dtype, shape=(total,)
        )
        for k, a in zip(names, data)
    ]
    seen = np.zeros(len(ids), np.int64)
    drops = []
    edited = []
    cursor = 0
    limit = len(load(BASE, "tokens.base"))
    for start in range(0, len(data[0]), 2000000):
        batch = [v[start : start + 2000000] for v in data]
        ix, labels = lookup(table, keys, *[v.astype("i8") for v in batch[:4]])
        np.add.at(seen, labels, 1)
        hold = labels < len(holds)
        drops.append(start + ix[hold])
        keep = np.ones(len(batch[0]), bool)
        keep[ix[hold]] = False
        pos = ix[~hold] - ix[hold].searchsorted(ix[~hold])
        replacements = changes[labels[~hold] - len(holds), 5:]
        stop = cursor + keep.sum()
        for col, (a, b) in enumerate(zip(batch, out)):
            copy = a[keep]
            if col < 4:
                copy[pos] = replacements[:, col]
            b[cursor:stop] = copy
        edited.append(
            cursor
            + np.flatnonzero(
                (out[0][cursor:stop] >= limit) | (out[2][cursor:stop] >= limit)
            )
        )
        cursor = stop
        if start % 50000000 == 0:
            print(e, start, flush=True)
    if cursor != total or not np.array_equal(seen, counts):
        raise ValueError("draw count")
    drops = np.concatenate(drops)
    np.save(V / f"dropped-{e}.npy", drops)
    np.save(V / f"edited-{e}.npy", np.concatenate(edited))
    ins = load(src, "insertions").copy()
    if np.isin(ins[:, 0], drops).any():
        raise ValueError("DaLA")
    ins[:, 0] -= drops.searchsorted(ins[:, 0])
    np.save(dest / "insertions.npy", ins)
    rows = list(csv.DictReader((src / "inventory.csv").open()))
    keyed = {(r["stage"], r["response_source"]): r for r in rows}
    delta = -np.column_stack(
        [counts, (keys[:, 1] + keys[:, 3]) * counts, keys[:, 3] * counts]
    )
    delta[len(holds) :] += (
        np.column_stack(
            [
                np.ones(len(changes), np.int64),
                changes[:, 6] + changes[:, 8],
                changes[:, 8],
            ]
        )
        * counts[len(holds) :, None]
    )
    by = np.zeros((len(S), 3), np.int64)
    np.add.at(by, np.r_[holds["i"], changes[:, 1]], delta)
    cols = ["rows", "sampled_tokens", "response_tokens"]
    for i in np.flatnonzero(by.any(axis=1)):
        r = keyed[S[i]["stage"], S[i]["source"]]
        for k, d in zip(cols, by[i]):
            r[k] = int(r[k]) + int(d)
            if r[k] < 0:
                raise ValueError("inventory")
    with (dest / "inventory.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    totals = [sum(int(r[k]) for r in rows) for k in cols]
    if totals != [total, int(out[1].sum() + out[3].sum()), int(out[3].sum())]:
        raise ValueError("totals")
    receipt = {
        "epoch": e,
        "rows": total,
        "tokens": totals[1],
        "response_tokens": totals[2],
        "removed": len(drops),
        "repaired": int(counts[len(holds) :].sum()),
    }
    (dest / "review.json").write_text(json.dumps(receipt, indent=2))
    print(receipt, flush=True)
    pack.OUT = OUT
    pack.Q = V
    pack.main(e)


if __name__ == "__main__":
    if sys.argv[1] == "setup":
        setup()
    else:
        epoch(int(sys.argv[1]))
