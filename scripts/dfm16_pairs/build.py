"""Write a training-disabled index over the original backing file and verify every retained span."""

import csv
import hashlib
import json

import numpy as np

from scripts.dfm16_pairs.index import FIELDS, OUT, ROOT
from scripts.dfm16_quality_build import DEST as PARENT

DEST = OUT / "sampled_dfm16_review_v4"
KEYS = ("rows", "sampled_tokens", "response_tokens")


def reductions(mask):
    a = np.load(ROOT / "targets.npy", "r")
    amounts = {}
    for s in json.loads((ROOT / "shards.json").read_text()):
        sl = slice(s["left"], s["right"])
        keep = (mask[sl] != 0) & ((mask[sl] & 4096) == 0)
        if keep.any():
            r = a[sl][keep]
            amounts[s["name"]] = (
                len(r),
                int(r["b"].sum() + r["y"].sum()),
                int(r["y"].sum()),
            )
    return amounts


def inventory(epoch, amounts, folder):
    with (OUT / f"review-inventory-{epoch}.csv").open() as f:
        rows = list(csv.DictReader(f))
    pending = amounts.copy()
    for r in rows:
        counts = pending.pop(r["response_source"], None)
        if counts:
            for k, n in zip(KEYS, counts, strict=True):
                r[k] = int(r[k]) - n
                if r[k] < 0:
                    raise ValueError(r)
    if pending:
        raise ValueError(next(iter(pending)))
    with (folder / "inventory.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    return tuple(sum(int(r[k]) for r in rows) for k in KEYS)


def batches(size, exclude):
    for i in range(0, size, 1000000):
        mask = np.ones(min(1000000, size - i), dtype=bool)
        l, h = exclude.searchsorted(np.asarray([i, i + len(mask)], dtype=exclude.dtype))
        mask[exclude[l:h] - i] = False
        yield slice(i, i + len(mask)), mask


def build(epoch, policy, amounts, signature):
    source = PARENT / f"epoch_{epoch}"
    folder = DEST / source.name
    folder.mkdir(exist_ok=True)
    receipt = folder / "review.json"
    if receipt.exists():
        info = json.loads(receipt.read_text())
        if info["policy_sha256"] != signature:
            raise ValueError("Different policy")
        return info
    mapping = np.load(ROOT / f"epoch-{epoch}.npy", "r")
    if not np.array_equal(mapping < 0, (policy & 4096) != 0):
        raise ValueError("prior exclusions")
    remove = np.sort(mapping[(policy != 0) & (mapping >= 0)])
    if np.any(np.diff(remove) <= 0):
        raise ValueError("duplicate exclusion")
    np.save(folder / "excluded_parent_rows.npy", remove)
    keys = list(FIELDS)
    if (source / "category_id.npy").exists():
        keys.append("category_id")
    arrays = [np.load(source / (k + ".npy"), "r") for k in keys]
    count, tokens, supervised = inventory(epoch, amounts, folder)
    size = len(arrays[0])
    if size - len(remove) != count or remove[-1] >= size:
        raise ValueError(epoch)
    for k, v in zip(keys, arrays, strict=True):
        path = folder / (k + ".npy")
        out = np.lib.format.open_memmap(path, mode="w+", dtype=v.dtype, shape=(count,))
        cursor = 0
        for sl, keep in batches(size, remove):
            part = v[sl][keep]
            out[cursor : cursor + len(part)] = part
            cursor += len(part)
        out.flush()
        del out
        actual = np.load(path, "r")
        cursor = 0
        for sl, keep in batches(size, remove):
            part = v[sl][keep]
            if not np.array_equal(part, actual[cursor : cursor + len(part)]):
                raise ValueError(k)
            cursor += len(part)
        if cursor != count:
            raise ValueError(k)
        if k == "resp_len" and actual.sum() != supervised:
            raise ValueError(k)
        if k == "inst_len" and actual.sum() != tokens - supervised:
            raise ValueError(k)
    info = {
        "epoch": epoch,
        "rows": count,
        "tokens": tokens,
        "response_tokens": supervised,
        "excluded": len(remove),
        "policy_sha256": signature,
    }
    receipt.write_text(json.dumps(info, indent=2))
    print(info, flush=True)
    return info


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True)
    policy = np.load(ROOT / "policy.npy", "r")
    signature = hashlib.sha256(policy).hexdigest()
    changes = reductions(policy)
    for name in ("tokens.npy", "chat_template.jinja"):
        if not (DEST / name).exists():
            (DEST / name).symlink_to((PARENT / name).resolve())
        if not (DEST / name).samefile(PARENT / name):
            raise ValueError(name)
    results = [build(e, policy, changes, signature) for e in range(3)]
    meta = json.loads((PARENT / "metadata.json").read_text())
    meta.update(
        total_length=round(sum(r["tokens"] for r in results) / 3),
        training_ready=False,
        qualification_required=True,
        review_parent=str(PARENT),
        review_policy_sha256=signature,
    )
    (DEST / "metadata.json").write_text(json.dumps(meta, indent=2))
