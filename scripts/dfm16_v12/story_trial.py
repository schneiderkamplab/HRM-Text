"""Insert edition 15 once per epoch in an isolated CPU trial."""

import argparse
import csv
import hashlib
import shutil
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from dfm12.io import rows
from scripts.dfm16_qualify import pack
from scripts.dfm16_qualify.build import FIELDS
from scripts.dfm16_v6 import admit
from scripts.dfm16_v7.finish import read, sha, write
from scripts.dfm16_v8 import loader
from scripts.dfm16_v12 import story_loader, story_proof15
from scripts.dfm16_v12.pool import Q
from scripts.dfm16_v12.retained import BASE, load
from scripts.dfm16_v12.story_proof15 import EDITION, ROOT

VERSION = "4b39d41fb06e8782_boxed_52a496111f7b42c3"


def paths(stage, editorial=None):
    from scripts.dfm16_v12 import trial_inputs

    folder, label = trial_inputs.variant(stage, editorial is None, editorial)
    if editorial:
        from scripts.dfm16_v12.editorial_inputs import verify as verify_editorial

        verify_editorial(Q / stage / folder)
    prior = Q / stage / folder / f"trial-{VERSION}"
    stem = f"sampled_dfm16_v12_{label}_{VERSION}"
    return (
        prior,
        BASE.parent / (stem + "_trial"),
        prior.with_name(prior.name + "_stories15"),
        BASE.parent / (stem + "_stories15_trial"),
    )


def shift(indices, positions):
    return indices.astype(np.int64) + np.searchsorted(
        positions - np.arange(len(positions)), indices, side="right"
    )


def scatter(dst, src, positions, values):
    start = 0
    for i, (p, v) in enumerate(zip(positions, values, strict=True)):
        dst[start:p] = src[start - i : p - i]
        dst[p] = v
        start = p + 1
    dst[start:] = src[start - len(positions) :]


def inventory(details):
    tags = {
        r["id"]: (r["language"], r["task"])
        for r in rows(ROOT / f"{EDITION}-packets.jsonl")
    }
    groups = defaultdict(lambda: np.zeros(3, dtype=np.int64))
    for k, _, _, a, b in details:
        groups[tags[k]] += (1, a + b, b)
    return [
        [EDITION, f"simplestories-{lang}-{task}", *v, 1, v[0]]
        for (lang, task), v in sorted(groups.items())
    ]


def main(stage, editorial=None):
    prior, source, audit, out = paths(stage, editorial)
    check = read(prior / "checked.json")
    meta = read(source / "metadata.json")
    if check["training_ready"] is not False or meta["training_ready"] is not False:
        raise ValueError("trial only")
    story_proof15.main()
    tokens, details = story_loader.main(EDITION)
    parts = read(source / "tokens.parts.json")
    old = load(source, "tokens.suffix")
    render = read(ROOT / f"{EDITION}-render.json")
    if (
        sha(source / "token-blocks.json")
        != read(Q.parent / "lineage-01.json")["block_index"]
        or sha(source / "chat_template.jinja") != render["template_sha256"]
        or (source / "tokens.base.npy").resolve()
        != (BASE / "tokens.base.npy").resolve()
        or sha(source / "removal-intervals.npy") != sha(BASE / "removal-intervals.npy")
        or len(old) != parts["suffix_length"]
        or hashlib.sha256(old).hexdigest() != parts["suffix_sha256"]
    ):
        raise ValueError("parent tokens")
    for folder, pins in [
        (prior, check["hashes"]),
        (source, read(prior / "trial.json")["arrays"]),
    ]:
        for name, h in pins.items():
            if sha(folder / name) != h:
                raise ValueError(name)
    audit.mkdir()
    out.mkdir()
    (audit / "recovered.npy").symlink_to((prior / "recovered.npy").resolve())
    (out / "tokens.base.npy").symlink_to((source / "tokens.base.npy").resolve())
    for name in ("chat_template.jinja", "token-blocks.json", "removal-intervals.npy"):
        shutil.copyfile(source / name, out / name)
    suffix = np.lib.format.open_memmap(
        out / "tokens.suffix.npy", "w+", dtype="<i4", shape=(len(old) + len(tokens),)
    )
    suffix[: len(old)] = old
    suffix[len(old) :] = tokens
    suffix.flush()
    parts.update(
        suffix_length=len(suffix), suffix_sha256=hashlib.sha256(suffix).hexdigest()
    )
    write(out / "tokens.parts.json", parts)
    admit.OUT = out
    if admit.scan():
        raise ValueError("benchmark overlap")
    a, b, c = np.array([r[2:] for r in details], dtype=np.int64).T
    a += parts["base_length"] + len(old)
    values = dict(
        zip(FIELDS, [a, b, a + b, c], strict=True), category_id=np.full(len(a), 2)
    )
    pack.OUT = loader.OUT = out
    pack.Q = loader.Q = audit

    def epoch(e):
        src, dest = source / f"epoch_{e}", out / f"epoch_{e}"
        dest.mkdir()
        info = read(src / "review.json")
        n = info["rows"] + len(a)
        rng = np.random.default_rng(16121500 + e)
        pos = np.sort(rng.choice(n, len(a), replace=False))
        order = rng.permutation(len(a))
        np.save(audit / f"stories-{e}.npy", np.column_stack([pos, order]))
        for field, v in values.items():
            if field == "category_id" and not (src / "category_id.npy").exists():
                continue
            arr = load(src, field)
            dst = np.lib.format.open_memmap(
                dest / (field + ".npy"), "w+", dtype=arr.dtype, shape=(n,)
            )
            scatter(dst, arr, pos, v[order])
            dst.flush()
            del dst
        ins = load(src, "insertions").copy()
        ins[:, 0] = shift(ins[:, 0], pos)
        np.save(dest / "insertions.npy", ins)
        np.save(
            audit / f"edited-{e}.npy",
            np.sort(np.concatenate([pos, shift(load(prior, f"edited-{e}"), pos)])),
        )
        shutil.copyfile(src / "inventory.csv", dest / "inventory.csv")
        with (dest / "inventory.csv").open("a", newline="") as f:
            csv.writer(f).writerows(inventory(details))
        info.update(
            rows=n,
            tokens=info["tokens"] + len(tokens),
            response_tokens=info["response_tokens"] + int(c.sum()),
            story_targets=len(a),
        )
        write(dest / "review.json", info)
        print(info, flush=True)
        pack.main(e)
        return info

    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(epoch, range(3)))
    meta["tokenizer_info"]["chat_template_path"] = str(
        (out / "chat_template.jinja").resolve()
    )
    meta.update(
        total_length=round(sum(r["tokens"] for r in results) / 3),
        index_parent=str(source),
    )
    write(out / "metadata.json", meta)
    loader.main()
    write(
        audit / "trial.json",
        {
            "training_ready": False,
            "epochs": results,
            "parent": sha(prior / "checked.json"),
            "proof": sha(ROOT / f"{EDITION}-proof.json"),
            "loader": sha(audit / "loader.json"),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    parser.add_argument("--editorial")
    args = parser.parse_args()
    main(args.stage, args.editorial)
