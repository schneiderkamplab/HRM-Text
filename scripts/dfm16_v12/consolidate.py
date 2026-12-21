"""Nonrelease build with screened tool recoveries and verified v11 removals."""

import argparse
import csv
import shutil
from bisect import bisect_right
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from dfm12.io import digest
from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_qualify import pack
from scripts.dfm16_qualify.build import FIELDS, RANGES
from scripts.dfm16_v7.finish import read, sha, write
from scripts.dfm16_v8 import loader
from scripts.dfm16_v12 import label_overlay, trial_inputs
from scripts.dfm16_v12.pool import Q
from scripts.dfm16_v12.retained import BASE, OUT, bounds, load
from scripts.dfm16_v12.unique import P

COLS = ("rows", "sampled_tokens", "response_tokens")
STAGES = ("sampled_dfm16_release_v1_20261205", "sampled_dfm16_silo_finnish_v1_20261208")


def project(previous, current, indices):
    """Lift v11 ranks into the original order, then compress by remaining drops."""
    if any(
        v.ndim != 1 or np.any(v[1:] <= v[:-1]) or np.any(v < 0)
        for v in (previous, current, indices)
    ):
        raise ValueError("unordered positions")
    if len(np.setdiff1d(current, previous)):
        raise ValueError("new tool drops")
    lifted = indices + np.searchsorted(
        previous - np.arange(len(previous)), indices, side="right"
    )
    return lifted - np.searchsorted(current, lifted)


def remove_positions(ids, drops):
    if np.isin(ids, drops).any():
        raise ValueError("protected insertion")
    return ids - np.searchsorted(drops, ids)


def source_lookup(ranges):
    intervals = sorted((int(a), int(b), key) for key, (a, b) in ranges.items())
    starts = [a for a, _, _ in intervals]
    if any(
        a >= b or (i and intervals[i - 1][1] > a)
        for i, (a, b, _) in enumerate(intervals)
    ):
        raise ValueError("ambiguous response ranges")

    def lookup(offset):
        i = bisect_right(starts, int(offset)) - 1
        if i < 0 or int(offset) >= intervals[i][1]:
            raise ValueError(f"unmapped response at {offset}")
        return intervals[i][2]

    return lookup


def inventory(src, dest, removed, ranges, totals, labels=()):
    lookup = source_lookup(ranges)
    with (src / "inventory.csv").open() as f:
        rows = list(csv.DictReader(f))
    keyed = {(r["stage"], r["response_source"]): r for r in rows}
    if len(keyed) != len(rows):
        raise ValueError("duplicate inventory")
    for _, n, x, y in removed:
        key = lookup(x)
        row = keyed[key]
        for c, d in zip(COLS, (1, n + y, y), strict=True):
            row[c] = int(row[c]) - int(d)
            if row[c] < 0:
                raise ValueError("inventory underflow")
    for r in labels:
        key = lookup(r[2])
        for c in COLS[1:]:
            keyed[key][c] = int(keyed[key][c]) + int(r[6] - r[3])
    if [sum(int(r[c]) for r in rows) for c in COLS] != totals:
        raise ValueError("inventory totals")
    with (dest / "inventory.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def epoch(e, source, work, out, proof, ranges, labels):
    folder = f"epoch_{e}"
    src = source / folder
    dest = out / folder
    dest.mkdir()
    parent = BASE / folder
    item = proof["epochs"][e]
    ids = np.array(item["indices"], dtype=np.int64)
    byid = {r["id"]: r["coord"] for r in proof["targets"]}
    expected = []
    for evidence in item["evidence"]:
        ((identity, role),) = evidence
        if role != "response":
            raise ValueError("history overlap requires separate accounting")
        expected.append(byid[identity])
    if len(expected) != len(ids) or len(ids) != len(byid):
        raise ValueError("removal coverage")
    old = load(P, f"dropped-{e}")
    current = load(work, f"dropped-{e}")
    drops = project(old, current, ids)
    cols = list(FIELDS) + (["category_id"] if e == 0 else [])
    original = [load(parent, k) for k in cols]
    data = [load(src, k) for k in cols]
    if len(data[0]) - len(original[0]) != len(old) - len(current):
        raise ValueError("parent size")
    for i, arr in enumerate(data[:4]):
        if not np.array_equal(
            arr[drops], np.array(expected)[:, i]
        ) or not np.array_equal(arr[drops], original[i][ids]):
            raise ValueError("exclusion drift")
    added = np.setdiff1d(old, current)
    additions = added - current.searchsorted(added)
    cut = len(load(BASE, "tokens.base")) + len(load(BASE, "tokens.suffix"))
    recovered = load(work, "recovered")
    starts = cut + recovered[:, 6]
    actual = np.column_stack([v[additions] for v in data[:4]])
    expected_added = np.column_stack(
        [starts, recovered[:, 7], starts + recovered[:, 7], recovered[:, 8]]
    )
    if not np.array_equal(actual[actual[:, 0].argsort()], expected_added) or not np.all(
        data[0][additions] >= cut
    ):
        raise ValueError("wrong recovery positions")
    # Compare every untouched field, preserving the original row order across insertions.
    size = len(data[0]) - len(drops)
    totals = [size, 0, 0]
    ranks, replacements = label_overlay.positions(labels, e, original)
    moved = remove_positions(project(old, current, ranks), drops)
    delta = int((labels[:, 6] - labels[:, 3]).sum())
    for k, arr, prior in zip(cols, data, original, strict=True):
        target = np.lib.format.open_memmap(
            dest / (k + ".npy"), mode="w+", dtype=arr.dtype, shape=(size,)
        )
        cursor = 0
        for start in range(0, len(arr), 2000000):
            chunk = arr[start : start + 2000000]
            stop = start + len(chunk)
            lo, hi = additions.searchsorted([start, stop])
            keep = np.ones(len(chunk), bool)
            keep[additions[lo:hi] - start] = False
            if not np.array_equal(chunk[keep], prior[start - lo : stop - hi]):
                raise ValueError((e, k, start, "v11 drift"))
            keep[:] = True
            lo, hi = drops.searchsorted([start, stop])
            keep[drops[lo:hi] - start] = False
            n = len(chunk) - (hi - lo)
            target[cursor : cursor + n] = chunk[keep]
            cursor += n
        if k in FIELDS:
            target[moved] = replacements[:, list(FIELDS).index(k)]
        if cursor != size:
            raise ValueError("length")
        if k in ("inst_len", "resp_len"):
            total = int(target.sum(dtype=np.uint64))
            totals[1] += total
            if k == "resp_len":
                totals[2] = total
        del target
    previous = read(src / "review.json")
    if totals != [
        int(previous[c]) - int(item[key] if key else len(ids)) + (delta if key else 0)
        for c, key in zip(
            ("rows", "tokens", "response_tokens"),
            (None, "tokens", "labels"),
            strict=True,
        )
    ]:
        raise ValueError("delta")
    inventory(src, dest, expected, ranges, totals, labels)
    ins = load(src, "insertions").copy()
    check = load(parent, "insertions").copy()
    check[:, 0] = project(old, current, check[:, 0].astype(np.int64))
    if not np.array_equal(check, ins):
        raise ValueError("DaLA drift")
    ins[:, 0] = remove_positions(ins[:, 0], drops)
    np.save(dest / "insertions.npy", ins)
    np.save(
        pack.Q / f"edited-{e}.npy",
        np.sort(
            np.concatenate([remove_positions(load(work, f"edited-{e}"), drops), moved])
        ),
    )
    previous.update(
        rows=size,
        tokens=totals[1],
        response_tokens=totals[2],
        removed=previous["removed"] + len(ids),
        retained_excluded=len(ids),
        label_repairs=len(labels),
        label_delta=delta,
    )
    write(dest / "review.json", previous)
    print(previous, flush=True)
    pack.main(e)
    return previous


def main(stage, version, boxed=None, math_screened=False, editorial=None):
    folder, trial_stage = trial_inputs.variant(stage, math_screened, editorial)
    root = Q / stage / folder
    if editorial:
        from scripts.dfm16_v12.editorial_inputs import verify as verify_editorial

        verify_editorial(root)
    elif math_screened:
        trial_inputs.verify_math(root, stage)
    work = root / "rehearsal"
    source = BASE.parent / f"sampled_dfm16_v12_{trial_stage}_screened_rehearsal"
    exclusions = OUT / f"exclusions-{version}.json"
    proof = read(exclusions)
    if digest(proof)[:16] != version or proof["training_ready"]:
        raise ValueError("proposal identity")
    meta = read(source / "metadata.json")
    if meta["training_ready"] or len(read(work / "loader.json")) != 3:
        raise ValueError("rehearsal")
    tag = version if not boxed else f"{version}_boxed_{boxed}"
    label = f"{trial_stage}_{tag}"
    out = BASE.parent / f"sampled_dfm16_v12_{label}_trial"
    audit = root / f"trial-{tag}"
    arrays = read(work / "arrays.json")
    if set(arrays) != {
        str(p.relative_to(source)) for p in source.glob("epoch_*/*.npy")
    } or any(sha(source / f) != h for f, h in arrays.items()):
        raise ValueError("array drift")
    receipt = read(root / "receipt.json")
    patch = root / ("patch-831258" if stage == "initial" else "patch-493980")
    if sha(patch / "loader.json") != receipt["loader"] or (
        not math_screened
        and not editorial
        and sha(root.parent / "argument-screen.json") != receipt["screen"]
    ):
        raise ValueError("screen identity")
    pins = read(patch / "loader.json")
    if pins["tokens_sha256"] != sha(patch / "tokens.suffix.npy") or pins[
        "indices_sha256"
    ] != sha(patch / "rows.npy"):
        raise ValueError("patch identity")
    suffix = load(source, "tokens.suffix")
    old = load(BASE, "tokens.suffix")
    if not np.array_equal(suffix[: len(old)], old) or not np.array_equal(
        suffix[len(old) :], load(patch, "tokens.suffix")
    ):
        raise ValueError("suffix identity")
    recoveries = load(work, "recovered")
    if not np.array_equal(recoveries[:, [0, 1, 2, 3, 4, 6, 7, 8]], load(patch, "rows")):
        raise ValueError("recovery drift")
    coords = Coordinates(BASE / "removal-intervals.npy")
    ranges = {
        (s, repo): list(map(int, pair))
        for s in STAGES
        for repo, pair in bounds(s, coords)
    }
    if "residual_sha256" in proof:
        for r in read(RANGES)["ranges"]:
            if r["stage"] == "dfm12" and r["source"].startswith(
                "dfm12-multilingual-synthetic-"
            ):
                key = (r["stage"], r["source"])
                if key in ranges:
                    raise ValueError("duplicate synthetic source")
                ranges[key] = list(map(int, coords.project([r["start"], r["end"]])))
    lookup = source_lookup(ranges)
    for r in proof["targets"]:
        stage_name, _ = lookup(r["coord"][2])
        if (stage_name == "dfm12") != bool(
            set(r["reasons"])
            & {"raw_duplicate", "english_draft", "residual_inspection"}
        ):
            raise ValueError("wrong exclusion stage")
    audit.mkdir()
    out.mkdir()
    for f in (
        ("tokens.base.npy",) if boxed else ("tokens.base.npy", "tokens.suffix.npy")
    ):
        (out / f).symlink_to((source / f).resolve())
    for f in (
        "chat_template.jinja",
        "tokens.parts.json",
        "token-blocks.json",
        "removal-intervals.npy",
    ):
        shutil.copyfile(source / f, out / f)
    meta["tokenizer_info"]["chat_template_path"] = str(
        (out / "chat_template.jinja").resolve()
    )
    meta["index_parent"] = str(source)
    write(out / "metadata.json", meta)
    labels = (
        label_overlay.append(out, audit, suffix, boxed, version)
        if boxed
        else np.empty((0, 10), dtype=np.int64)
    )
    pack.OUT = loader.OUT = out
    pack.Q = loader.Q = audit
    (audit / "recovered.npy").symlink_to((work / "recovered.npy").resolve())
    with ThreadPoolExecutor(3) as pool:
        results = list(
            pool.map(
                lambda e: epoch(e, source, work, out, proof, ranges, labels), range(3)
            )
        )
    loader.main()
    write(
        audit / "trial.json",
        {
            "training_ready": False,
            "epochs": results,
            "exclusions": sha(exclusions),
            "loader": sha(audit / "loader.json"),
            "parent": sha(work / "arrays.json"),
            "arrays": {
                str(p.relative_to(out)): sha(p) for p in sorted(out.glob("epoch_*/*"))
            },
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    parser.add_argument("version")
    parser.add_argument("--boxed")
    parser.add_argument("--math-screened", action="store_true")
    parser.add_argument("--editorial")
    args = parser.parse_args()
    main(args.stage, args.version, args.boxed, args.math_screened, args.editorial)
