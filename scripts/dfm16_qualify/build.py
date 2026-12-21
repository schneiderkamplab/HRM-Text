"""Project v5 withdrawals without changing any input files or the order of survivors."""

import csv
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from scripts.dfm15_audit.manifest import RANGES, digest
from scripts.dfm16_pairs.build import KEYS
from scripts.dfm16_qualify.resolve import SUFFIX
from scripts.dfm16_qualify.select import ROOT, D, Lookup, Q
from scripts.dfm16_quality_build import lift
from scripts.dfm16_quality_candidate import BASE
from scripts.dfm16_v5.build import DEST, FIELDS, PARENT, batches

OUT = Q.parent / ("sampled_dfm16_v5_qualified" + SUFFIX)


def load(folder, key):
    return np.load(folder / (key + ".npy"), "r")


def inventory(folder, removed, arrays):
    parent = DEST / folder.name
    rows = list(csv.DictReader((parent / "inventory.csv").open()))
    keys = {(r["stage"], r["response_source"]): i for i, r in enumerate(rows)}
    idx = lift(
        lift(removed, load(parent, "excluded_parent_rows")),
        load(PARENT / folder.name, "excluded_parent_rows"),
    )
    offsets = load(BASE / folder.name, "resp_start")[idx]
    ownership = np.full(len(idx), -1)
    root = BASE
    epoch = int(folder.name[-1])
    while (root / "additions.json").exists():
        stage = root / folder.name
        positions = load(stage, "addition_positions")
        pos = positions.searchsorted(idx)
        active = ownership < 0
        hit = active & (positions[pos.clip(max=len(positions) - 1)] == idx)
        if hit.any():
            rng = np.random.default_rng(16000 + epoch)
            if not np.array_equal(
                positions,
                np.sort(
                    rng.choice(
                        len(load(stage, "resp_len")), len(positions), replace=False
                    )
                ),
            ):
                raise ValueError(root)
            order = rng.permutation(len(positions))
            additions = json.loads((root / "additions.json").read_text())
            limits = np.cumsum([r["sampled_rows"] for r in additions])
            owners = np.array([keys[root.name, r["repo_id"]] for r in additions])
            ownership[hit] = owners[limits.searchsorted(order[pos[hit]], "right")]
        idx[active] -= pos[active]
        root = Path(json.loads((root / "ready.json").read_text())["base"])
    ranges = json.loads(RANGES.read_text())["ranges"]
    ends = np.array([r["end"] for r in ranges], dtype="uint64")
    active = ownership < 0
    if not np.array_equal(active, offsets < ends[-1]):
        raise ValueError("addition membership")
    owners = np.array([keys.get((r["stage"], r["source"]), -1) for r in ranges])
    ownership[active] = owners[ends.searchsorted(offsets[active], "right")]
    if (ownership < 0).any():
        raise ValueError("unknown source")
    b, y = arrays[1][removed], arrays[3][removed]
    totals = []
    for key, w in zip(KEYS, [None, b + y, y], strict=True):
        loss = np.bincount(ownership, weights=w, minlength=len(rows))
        for r, v in zip(rows, loss, strict=True):
            r[key] = int(r[key]) - int(v)
            if r[key] < 0:
                raise ValueError(r)
        totals.append(sum(r[key] for r in rows))
    with (folder / "inventory.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    return totals


def epoch(e, lookup, withdraw):
    src = DEST / f"epoch_{e}"
    folder = OUT / src.name
    folder.mkdir(exist_ok=True)
    names = list(FIELDS) + (
        ["category_id"] if (src / "category_id.npy").exists() else []
    )
    arrays = [load(src, k) for k in names]
    n = len(arrays[0])
    mask = np.zeros(n, bool)
    for i in range(0, n, 1000000):
        a, b, x, y = [v[i : i + 1000000] for v in arrays[:4]]
        mask[i + lookup.hits(a, b)] = True
        mask[i + lookup.hits(x, y)] = True
    physical = np.flatnonzero(mask).astype("int32")
    np.save(Q / f"physical-{e}.npy", physical)
    mapping = load(ROOT, f"epoch-{e}")
    exc = load(src, "excluded_parent_rows")
    positions = mapping[withdraw != 0]
    if (positions < 0).any():
        raise ValueError("absent")
    mask[positions - exc.searchsorted(positions)] = True
    removed = np.flatnonzero(mask).astype("int32")
    np.save(folder / "excluded_parent_rows.npy", removed)
    # Lift the complete selection to v3 and check every target, including reinstatements.
    live = np.ones(n + len(exc), bool)
    live[exc] = False
    live[lift(removed, exc)] = False
    if not np.array_equal(
        (mapping >= 0) & live[mapping], (load(D, "policy") == 0) & (withdraw == 0)
    ):
        raise ValueError("membership")
    count, total, resp = inventory(folder, removed, arrays)
    if count != n - len(removed):
        raise ValueError("count")
    print(e, count, total, resp, len(physical), flush=True)
    for k, v in zip(names, arrays, strict=True):
        path = folder / (k + ".npy")
        out = np.lib.format.open_memmap(path, mode="w+", dtype=v.dtype, shape=(count,))
        cursor = 0
        for sl, keep in batches(n, removed):
            part = v[sl][keep]
            out[cursor : cursor + len(part)] = part
            cursor += len(part)
        if cursor != count:
            raise ValueError(k)
        out.flush()
        del out
        print(e, k, flush=True)
    info = {
        "epoch": e,
        "rows": count,
        "tokens": total,
        "response_tokens": resp,
        "removed": len(removed),
        "physical": len(physical),
    }
    (folder / "review.json").write_text(json.dumps(info, indent=2))
    return info


def main():
    OUT.mkdir(exist_ok=True)
    if (OUT / "metadata.json").exists() and json.loads(
        (OUT / "metadata.json").read_text()
    )["training_ready"]:
        raise ValueError("frozen output")
    for key in [
        "tokens.base.npy",
        "tokens.suffix.npy",
        "tokens.parts.json",
        "chat_template.jinja",
    ]:
        p = OUT / key
        if not p.exists():
            p.symlink_to((DEST / key).resolve())
        if not p.samefile(DEST / key):
            raise ValueError(key)
    withdraw = load(Q, "withdraw")
    edits = {
        k: v
        for k, v in json.loads((DEST / "edits.json").read_text()).items()
        if not withdraw[int(k)]
    }
    (OUT / "edits.json").write_text(json.dumps(edits, indent=2))
    meta = json.loads((DEST / "metadata.json").read_text())
    meta["parent_sampling"] = meta.pop("dfm16_sampling")
    meta.update(
        review_parent=str(DEST),
        index_parent=str(DEST),
        withdraw_sha256=digest(Q / "withdraw.npy"),
        bounds_sha256=digest(Q / "bounds.npy"),
        qualification_required=True,
        training_ready=False,
    )
    (OUT / "metadata.json").write_text(json.dumps(meta, indent=2))
    lookup = Lookup(load(Q, "bounds"), 296679337414 + 559842)
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(lambda e: epoch(e, lookup, withdraw), range(3)))
    meta.update(total_length=round(sum(r["tokens"] for r in results) / 3))
    (OUT / "metadata.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
