"""Apply the three independently verified deltas to an isolated CPU trial."""

import csv
import hashlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_qualify import pack
from scripts.dfm16_qualify.build import FIELDS
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v6 import admit
from scripts.dfm16_v7.source import S
from scripts.dfm16_v8 import loader
from scripts.dfm16_v12.final_readback import LOG, ORIGINAL, lift
from scripts.dfm16_v12.seal import WORK, P, partition
from scripts.dfm16_v12.story_trial import paths, shift
from scripts.dfm16_v13.expansion import index, tools
from scripts.dfm16_v13.expansion import writing_export as writing
from scripts.dfm16_v13.expansion.writers import ROOT

BASE = index.DEST
EXCLUSIONS = index.OUT / "exclusions.jsonl"
EXCLUSION_PIN = "8d84300705465f47fa7885703bd232b9fb911908bfa54ffcb60229fb7070cd3c"
OUT = ROOT.parent / "sampled_dfm16_v13_trial01"
AUDIT = ROOT / "trial-01"
TOOL = tools.OUT / "verified" / tools.PATCH
TEXT = writing.OUT


def array(folder, k):
    return np.load(folder / (k + ".npy"), mmap_mode="r")


def parents():
    parent = load(BASE / "validated.json")
    if (
        file_hash(BASE / "validated.json") != index.PIN
        or load(BASE / "metadata.json")["training_ready"]
        or load(BASE / "metadata.json")["qualification_sha256"] != index.PIN
    ):
        raise ValueError("base")

    def check(item):
        f, h = item
        if file_hash(BASE / f) != h:
            raise ValueError(f)

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(check, parent["files"].items()))
    for k in ("holds", "changes"):
        if file_hash(WORK / f"{k}.npy") != parent[k + "_sha256"]:
            raise ValueError(k)
    output = load(TOOL.parent / "receipt.json")
    rendered = load(TEXT / f"{writing.NAME}-render.json")
    checks = load(TEXT / f"{writing.NAME}-loader.json")
    toolcheck = load(TOOL / "loader.json")
    if (
        output["training_ready"]
        or output["overlap"]
        or rendered["overlap"]
        or rendered["review"]
        or rendered["training_ready"]
        or checks["checked"] != len(rendered["targets"])
        or checks["messages_sha256"]
        != file_hash(TEXT / f"{writing.NAME}-messages.jsonl")
        or rendered["packets_sha256"]
        != file_hash(TEXT / f"{writing.NAME}-packets.jsonl")
        or rendered["tokens_sha256"] != file_hash(TEXT / "tokens.suffix.npy")
        or checks["tokens_sha256"] != rendered["tokens_sha256"]
        or output["loader"] != file_hash(TOOL / "loader.json")
        or toolcheck["indices_sha256"] != file_hash(TOOL / "rows.npy")
        or toolcheck["tokens_sha256"] != file_hash(TOOL / "tokens.suffix.npy")
        or toolcheck["checked"] != output["rows"]
    ):
        raise ValueError("patch")
    if file_hash(EXCLUSIONS) != EXCLUSION_PIN:
        raise ValueError("exclusions")
    return parent


def ledger(patch, cut):
    held = array(WORK, "holds")
    prior = array(WORK, "changes")
    selected = np.isin(held["k"], patch[:, 0])
    if {tuple(r.tolist()[:5]) for r in held[selected]} != {tuple(r[:5]) for r in patch}:
        raise ValueError("hold identity")
    remaining = held[~selected]
    starts = cut + patch[:, 5]
    added = np.column_stack(
        [patch[:, :5], starts, patch[:, 6], starts + patch[:, 6], patch[:, 7]]
    )
    updated = np.vstack([prior, added])
    partition(held, remaining, prior, updated, patch, cut)
    np.save(AUDIT / "holds.npy", remaining)
    np.save(AUDIT / "changes.npy", updated)
    np.save(
        AUDIT / "recovered.npy",
        np.column_stack(
            [patch[:, :5], np.zeros(len(patch), dtype=np.int64), patch[:, 5:]]
        ),
    )


def placements(e, patch, n, removed, extra):
    # Restore tools at their source ranks, including earlier label-preserving overlays.
    prior = array(WORK, f"dropped-{e}")
    keys = array(LOG / "eligibility", "keys")[patch[:, 0]]
    source = ORIGINAL / f"epoch_{e}"
    x = array(source, "resp_start")
    possible = prior[np.isin(x[prior], keys[:, 2])]
    lookup = {tuple(key): i for i, key in enumerate(keys)}
    raw = np.column_stack([array(source, k)[possible] for k in FIELDS])
    matched = [
        (int(pos), lookup[tuple(key)])
        for pos, key in zip(possible, raw, strict=True)
        if tuple(key) in lookup
    ]
    if sorted(i for _, i in matched) != list(range(len(patch))):
        raise ValueError("recovery multiplicity")
    original, order = np.array(matched).T
    exclusions = load(tools.PARENT / "residual-01/exclusions-4b39d41fb06e8782.json")[
        "epochs"
    ][e]["indices"]
    old_excluded = lift(np.asarray(exclusions), array(P, f"dropped-{e}"))
    if np.intersect1d(original, old_excluded).size:
        raise ValueError("original rank excluded")
    previous = paths("combined", "reviewed-tools-01")[2]
    old_stories = array(previous, f"stories-{e}")[:, 0]
    before = shift(
        original - prior.searchsorted(original) - old_excluded.searchsorted(original),
        old_stories,
    )
    rank = before - removed.searchsorted(before) + np.arange(len(order))
    rng = np.random.default_rng(16121700 + e)
    fresh = np.sort(rng.choice(n, extra, replace=False))
    positions = np.r_[shift(rank, fresh), fresh]
    indices = np.r_[order, len(patch) + rng.permutation(extra)]
    cats = np.r_[
        array(source, "category_id")[original] if e == 0 else np.zeros(len(order)),
        np.full(extra, 2),
    ]
    sort = positions.argsort()
    return positions[sort], indices[sort], cats[sort]


def inventory(src, excluded, patch, details):
    with (src / "inventory.csv").open() as f:
        records = list(csv.reader(f))
    by = {(r[0], r[1]): r for r in records[1:]}

    def update(row, sign, a, b):
        for i, v in enumerate((1, a + b, b), 2):
            row[i] = str(int(row[i]) + sign * int(v))

    for p in excluded:
        (r,) = (r for r in records[1:] if r[1] == p["source"])
        update(r, -1, p["coord"][1], p["coord"][3])
    for r in patch:
        s = S[int(r[1])]
        update(by[s["stage"], s["source"]], 1, r[6], r[7])
    items = {p["id"]: p for p in rows(TEXT / f"{writing.NAME}-packets.jsonl")}
    groups = defaultdict(lambda: [0, 0, 0])
    for k, i, _, a, b in details:
        p = items[k]
        task = p["task"] if i else ("creative" if p["group"] == "story" else "draft")
        label = "-".join((p["group"], p["language"], task))
        g = groups[label]
        g[0] += 1
        g[1] += a + b
        g[2] += b
    return records + [
        ["v13-editorial", k, *map(str, g), "1", str(g[0])]
        for k, g in sorted(groups.items())
    ]


def transform(dst, src, removed, positions, values):
    if (
        len(dst) != len(src) - len(removed) + len(positions)
        or len(values) != len(positions)
        or any(
            len(ix) and (ix[0] < 0 or ix[-1] >= n or (np.diff(ix) <= 0).any())
            for ix, n in ((positions, len(dst)), (removed, len(src)))
        )
    ):
        raise ValueError("ranks")
    # Write contiguous inherited spans, punctuated by individual edits.
    i = j = 0
    for start in range(0, len(src), 2000000):
        end = min(start + 2000000, len(src))
        a, b = removed.searchsorted([start, end])
        kept = np.delete(src[start:end], removed[a:b] - start)
        stop = lift(np.array([end - b]), positions)[0] if end < len(src) else len(dst)
        h = positions.searchsorted(stop)
        mask = np.ones(stop - j, bool)
        mask[positions[i:h] - j] = False
        dst[j:stop][mask] = kept
        dst[positions[i:h]] = values[i:h]
        i, j = h, stop
    if i != len(positions) or j != len(dst):
        raise ValueError("cursor")


def epoch(e, patch, spans, details, limit):
    src = BASE / f"epoch_{e}"
    dest = OUT / src.name
    dest.mkdir()
    info = load(src / "review.json")
    excluded = sorted(rows(EXCLUSIONS), key=lambda p: p["epochs"][e])
    removed = np.array([p["epochs"][e] for p in excluded])
    if not np.array_equal(
        np.column_stack([array(src, k)[removed] for k in FIELDS]),
        [p["coord"] for p in excluded],
    ):
        raise ValueError("removal")
    n = info["rows"] - len(removed) + len(spans)
    pos, order, cat = placements(e, patch, n, removed, len(details))
    np.save(AUDIT / f"placement-{e}.npy", np.column_stack([pos, order]))
    np.save(AUDIT / f"removed-{e}.npy", removed)
    for i, k in enumerate([*FIELDS, "category_id"]):
        if i == 4 and e:
            continue
        parent = array(src, k)
        arr = np.lib.format.open_memmap(
            dest / f"{k}.npy", "w+", dtype=parent.dtype, shape=(n,)
        )
        transform(arr, parent, removed, pos, spans[order, i] if i < 4 else cat)
        arr.flush()
        del arr
    ins = array(src, "insertions").copy()
    if np.intersect1d(ins[:, 0], removed).size:
        raise ValueError("DaLA")
    ins[:, 0] = shift(ins[:, 0].astype(np.int64) - removed.searchsorted(ins[:, 0]), pos)
    np.save(dest / "insertions.npy", ins)
    edited = np.flatnonzero(array(dest, "inst_start") >= limit)
    if not np.all(np.isin(pos, edited)):
        raise ValueError("suffix")
    np.save(AUDIT / f"edited-{e}.npy", edited)
    records = inventory(src, excluded, patch, details)
    with (dest / "inventory.csv").open("w", newline="") as f:
        csv.writer(f).writerows(records)
    delta = spans[:, [1, 3]].sum(axis=0) - np.array([p["coord"] for p in excluded])[
        :, [1, 3]
    ].sum(axis=0)
    info.update(
        rows=n,
        tokens=info["tokens"] + int(delta.sum()),
        response_tokens=info["response_tokens"] + int(delta[1]),
        removed=info["removed"] - len(patch),
        repaired=info["repaired"] + len(patch),
        retained_excluded=info["retained_excluded"] + len(removed),
        v13_writing=len(details),
        v13_tools=len(patch),
        v13_math_exclusions=len(removed),
    )
    for i, k in enumerate(("rows", "tokens", "response_tokens"), 2):
        if sum(int(r[i]) for r in records[1:]) != info[k]:
            raise ValueError(k)
    immutable(dest / "review.json", info)
    print(info, flush=True)
    pack.main(e)
    return info


def main():
    parents()
    if OUT.exists() or AUDIT.exists():
        raise ValueError("use a fresh trial")
    patch = array(TOOL, "rows")
    details = load(TEXT / f"{writing.NAME}-render.json")["targets"]
    parts = load(BASE / "tokens.parts.json")
    cut = parts["base_length"] + parts["suffix_length"]
    a, b, c = patch[:, 5:].T
    aa, bb, cc = np.array([r[2:] for r in details]).T
    a = a + cut
    aa = aa + cut + len(array(TOOL, "tokens.suffix"))
    spans = np.vstack(
        [np.column_stack([a, b, a + b, c]), np.column_stack([aa, bb, aa + bb, cc])]
    )
    if not np.array_equal(
        spans[:, 0], cut + np.r_[0, np.cumsum(spans[:-1, 1] + spans[:-1, 3])]
    ):
        raise ValueError("contiguity")
    for e in range(3):
        places = placements(
            e,
            patch,
            load(BASE / f"epoch_{e}/review.json")["rows"]
            + len(spans)
            - len(list(rows(EXCLUSIONS))),
            np.sort([r["epochs"][e] for r in rows(EXCLUSIONS)]),
            len(details),
        )
        print("placements", e, len(places[0]), flush=True)
    OUT.mkdir()
    AUDIT.mkdir()
    ledger(patch, cut)
    for name in (
        "tokens.base.npy",
        "chat_template.jinja",
        "removal-intervals.npy",
        "token-blocks.json",
    ):
        (OUT / name).symlink_to((BASE / name).resolve())
    size = parts["suffix_length"] + int(spans[:, [1, 3]].sum())
    suffix = np.lib.format.open_memmap(
        OUT / "tokens.suffix.npy", "w+", shape=(size,), dtype="<i4"
    )
    offset = 0
    for folder in (BASE, TOOL, TEXT):
        part = array(folder, "tokens.suffix")
        suffix[offset : offset + len(part)] = part
        offset += len(part)
    if offset != len(suffix):
        raise ValueError("size")
    suffix.flush()
    parts.update(suffix_length=size, suffix_sha256=hashlib.sha256(suffix).hexdigest())
    immutable(OUT / "tokens.parts.json", parts)
    admit.OUT = OUT
    pack.OUT = loader.OUT = OUT
    pack.Q = loader.Q = AUDIT
    with ThreadPoolExecutor(4) as pool:
        scan = pool.submit(admit.scan)
        reports = list(
            pool.map(
                lambda e: epoch(e, patch, spans, details, parts["base_length"]),
                range(3),
            )
        )
        if scan.result():
            raise ValueError("benchmark hit")
    meta = load(BASE / "metadata.json")
    meta["tokenizer_info"]["chat_template_path"] = str(
        (OUT / "chat_template.jinja").absolute()
    )
    meta["parent_qualification_sha256"] = meta.pop("qualification_sha256")
    meta.update(
        total_length=round(sum(r["tokens"] for r in reports) / 3),
        index_parent=str(BASE),
        distribution_ready=False,
        training_ready=False,
    )
    immutable(OUT / "metadata.json", meta)
    loader.main()
    immutable(
        AUDIT / "trial.json",
        {
            "training_ready": False,
            "distribution_ready": False,
            "parent": index.PIN,
            "overlap": 0,
            "epochs": reports,
            "pins": {
                str(p): file_hash(p)
                for p in (
                    AUDIT / "loader.json",
                    TEXT / f"{writing.NAME}-receipt.json",
                    TOOL.parent / "receipt.json",
                    EXCLUSIONS.with_suffix(".json"),
                    AUDIT / "holds.npy",
                    AUDIT / "changes.npy",
                )
            },
        },
    )


if __name__ == "__main__":
    main()
