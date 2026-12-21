"""Build the training-disabled scale sample from trial 02, preserving unaffected rows."""

import csv
import hashlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_qualify import pack
from scripts.dfm16_scale.edition import FOLDER, NAME
from scripts.dfm16_scale.inventory import FIELDS
from scripts.dfm16_scale.patch import AUDIT, DEST, OUT, T, array
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v6 import admit
from scripts.dfm16_v8 import loader
from scripts.dfm16_v12.story_trial import shift
from scripts.dfm16_v13.expansion.trial import transform


def parent():
    receipt = load(OUT / "preflight.json")
    if (
        any(file_hash(OUT / k) != v for k, v in receipt["pins"].items())
        or receipt["trial"]
        != "a87568ac434c532de81cd94f2e8bf2a73375e81ad6cf44863e75da2508fb9ff7"
        or file_hash(OUT / "exclusions.jsonl") != receipt["ledger"]
    ):
        raise ValueError("preflight")
    if load(T / "metadata.json")["training_ready"] is not False:
        raise ValueError("parent")
    return receipt


def removal(e):
    data = list(rows(OUT / f"remaining-{e}.jsonl"))
    by = {(r[0], r[1]): r for r in data[1:]}
    extra = []
    folder = T / f"epoch_{e}"
    for p in [
        *rows(OUT / "math-repair/exclusions.jsonl"),
        *rows(OUT / "runaway.jsonl"),
    ]:
        for i in p["epochs"][e]:
            if [array(folder, k)[i] for k in FIELDS] != p["coord"]:
                raise ValueError("math")
            extra.append(i)
            record = by[p["stage"], p["source"]]
            _, b, _, y = p["coord"]
            for j, n in enumerate([1, b + y, y], 2):
                record[j] = str(int(record[j]) - n)
                if int(record[j]) < 0:
                    raise ValueError(record)
    removed = np.sort(np.r_[array(OUT, f"removed-{e}"), np.array(extra, dtype="i8")])
    if (
        np.any(np.diff(removed) <= 0)
        or np.intersect1d(array(folder, "insertions")[:, 0], removed).size
    ):
        raise ValueError("removed")
    return removed, data


def inputs():
    receipt = parent()
    render = load(FOLDER / f"{NAME}-render.json")
    check = load(FOLDER / f"{NAME}-loader.json")
    if (
        render["review"]
        or render["overlap"]
        or check["checked"] != len(render["targets"])
        or render["tokens_sha256"] != file_hash(FOLDER / "tokens.suffix.npy")
        or check["tokens_sha256"] != render["tokens_sha256"]
        or render["packets_sha256"] != file_hash(FOLDER / f"{NAME}-packets.jsonl")
    ):
        raise ValueError("edition")
    packets = {p["id"]: p for p in rows(FOLDER / f"{NAME}-packets.jsonl")}
    labels = set(load(OUT / "exclusions.json")["replacements"])
    labels.update(
        r["replacement"]
        for r in rows(OUT / "math-repair/exclusions.jsonl")
        if r["replacement"]
    )
    if not labels <= packets.keys():
        raise ValueError("missing repairs")
    spans = []
    inventory = defaultdict(lambda: [0, 0, 0])
    offset = receipt["cut"]
    for k, i, start, b, y in render["targets"]:
        p = packets[k]
        g = p["group"]
        cat = 1 if g in ("math", "repair", "reasoning", "structured", "calendar") else 2
        if start + receipt["cut"] != offset:
            raise ValueError("gap")
        spans.append([offset, b, offset + b, y, cat])
        offset += b + y
        rec = inventory[f"{g}-{p['language']}"]
        for j, n in enumerate([1, b + y, y]):
            rec[j] += n
    if offset - receipt["cut"] != len(array(FOLDER, "tokens.suffix")):
        raise ValueError("suffix")
    return np.array(spans, dtype="i8"), [
        ["scale-01", k, *map(str, v), "1", str(v[0])]
        for k, v in sorted(inventory.items())
    ]


def epoch(e, spans, added, base_length):
    src = T / f"epoch_{e}"
    dest = DEST / src.name
    dest.mkdir()
    removed, records = removal(e)
    records.extend(added)
    info = load(src / "review.json")
    n = info["rows"] - len(removed) + len(spans)
    rng = np.random.default_rng(2026121700 + e)
    pos = np.sort(rng.choice(n, len(spans), replace=False))
    order = rng.permutation(len(pos))
    np.save(AUDIT / f"placement-{e}.npy", np.column_stack([pos, order]))
    for j, k in enumerate([*FIELDS, "category_id"]):
        if j == 4 and e:
            continue
        parent_field = array(src, k)
        arr = np.lib.format.open_memmap(
            dest / (k + ".npy"), "w+", dtype=parent_field.dtype, shape=(n,)
        )
        transform(arr, parent_field, removed, pos, spans[order, j])
        arr.flush()
        del arr
    ins = array(src, "insertions").copy()
    ins[:, 0] = shift(ins[:, 0].astype(np.int64) - removed.searchsorted(ins[:, 0]), pos)
    np.save(dest / "insertions.npy", ins)
    edited = np.flatnonzero(
        (array(dest, "inst_start") >= base_length)
        | (array(dest, "resp_start") >= base_length)
    )
    np.save(AUDIT / f"edited-{e}.npy", edited)
    with (dest / "inventory.csv").open("w", newline="") as f:
        csv.writer(f).writerows(records)
    counts = [sum(int(r[j]) for r in records[1:]) for j in (2, 3, 4)]
    if counts[0] != n:
        raise ValueError("row count")
    info.update(
        rows=n,
        tokens=counts[1],
        response_tokens=counts[2],
        v13_writing=0,
        scale_targets=len(spans),
        superseded=105,
        scale_exclusions=len(removed) - 105,
    )
    immutable(dest / "review.json", info)
    print(info, flush=True)
    pack.main(e)
    return info


def main():
    spans, added = inputs()
    parts = load(T / "tokens.parts.json")
    cut = parent()["cut"] - parts["base_length"]
    for e in range(3):
        removal(e)
    if AUDIT.exists() or DEST.exists():
        raise ValueError("existing trial")
    DEST.mkdir()
    AUDIT.mkdir()
    for name in (
        "tokens.base.npy",
        "chat_template.jinja",
        "removal-intervals.npy",
        "token-blocks.json",
    ):
        (DEST / name).symlink_to((T / name).resolve())
    size = cut + len(array(FOLDER, "tokens.suffix"))
    suffix = np.lib.format.open_memmap(
        DEST / "tokens.suffix.npy", "w+", shape=(size,), dtype="<i4"
    )
    suffix[:cut] = array(T, "tokens.suffix")[:cut]
    suffix[cut:] = array(FOLDER, "tokens.suffix")
    suffix.flush()
    parts.update(suffix_length=size, suffix_sha256=hashlib.sha256(suffix).hexdigest())
    immutable(DEST / "tokens.parts.json", parts)
    pack.OUT = admit.OUT = loader.OUT = DEST
    pack.Q = loader.Q = AUDIT
    # No extra restored base-only tool histories. Both sides of each suffix draw are checked.
    np.save(AUDIT / "recovered.npy", np.empty((0, 9), dtype="i8"))
    with ThreadPoolExecutor(4) as pool:
        scan = pool.submit(admit.scan)
        reports = list(
            pool.map(lambda e: epoch(e, spans, added, parts["base_length"]), range(3))
        )
        if scan.result():
            raise ValueError("benchmark hit")
    meta = load(T / "metadata.json")
    meta["tokenizer_info"]["chat_template_path"] = str(
        (DEST / "chat_template.jinja").absolute()
    )
    meta.update(
        total_length=round(sum(r["tokens"] for r in reports) / 3),
        index_parent=str(T),
        training_ready=False,
        distribution_ready=False,
    )
    immutable(DEST / "metadata.json", meta)
    loader.main()
    immutable(
        AUDIT / "trial.json",
        {
            "training_ready": False,
            "distribution_ready": False,
            "overlap": 0,
            "epochs": reports,
            "pins": {
                str(p): file_hash(p)
                for p in (
                    AUDIT / "loader.json",
                    OUT / "math-repair/exclusions.jsonl",
                    OUT / "runaway.jsonl",
                    OUT / "preflight.json",
                    FOLDER / f"{NAME}-receipt.json",
                    DEST / "metadata.json",
                    DEST / "tokens.parts.json",
                )
            },
        },
    )


if __name__ == "__main__":
    main()
