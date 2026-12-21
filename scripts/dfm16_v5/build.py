"""Reproject all decisions from v3 because v5 reinstates a validated v4 exclusion."""

import hashlib
import json

import numpy as np

from scripts.dfm16_pairs.build import DEST as V4
from scripts.dfm16_pairs.build import FIELDS, PARENT, batches, inventory, reductions
from scripts.dfm16_v5.formatting import combined
from scripts.dfm16_v5.patches import ROOT, D
from split_tokens import SplitTokens

DEST = D.parent / "sampled_dfm16_review_v5"


def storage(m):
    base = np.load(V4 / "tokens.npy", "r")
    records = np.load(ROOT / "targets.npy", "r")
    shards = {
        r["rid"]: r["name"] for r in json.loads((ROOT / "shards.json").read_text())
    }
    amounts = reductions(m)
    suffix = []
    edits = {}
    for r in combined():
        if "error" in r or m[r["start"]]:
            continue
        for change in r["patches"]:
            idx = r["start"] + change["offset"]
            rec = records[idx]
            kind = change["kind"]
            if m[idx] or idx >= r["end"]:
                raise ValueError(idx)
            length = int(rec["b" if kind == "inst" else "y"])
            vals = change["tokens"]
            if change["old_length"] != length or len(vals) == 0:
                raise ValueError(idx)
            offset = len(base) + len(suffix)
            suffix.extend(vals)
            fields = edits.setdefault(idx, {})
            if kind + "_start" in fields:
                raise ValueError(idx)
            fields[kind + "_start"] = offset
            fields[kind + "_len"] = len(vals)
            key = shards[int(rec["rid"])]
            n, t, y = amounts.get(key, (0, 0, 0))
            amounts[key] = (
                n,
                t + length - len(vals),
                y + (length - len(vals) if kind == "resp" else 0),
            )
    for idx, fields in edits.items():
        rec = records[idx]
        if (
            fields.get("inst_len", int(rec["b"]))
            + fields.get("resp_len", int(rec["y"]))
            > 4097
        ):
            raise ValueError(idx)
    extra = np.array(suffix, dtype=base.dtype)
    np.save(DEST / "tokens.suffix.npy", extra)
    parts = {
        "format": "base-suffix-v1",
        "base_length": len(base),
        "suffix_length": len(extra),
        "dtype": base.dtype.str,
        "suffix_sha256": hashlib.sha256(extra).hexdigest(),
    }
    (DEST / "tokens.parts.json").write_text(json.dumps(parts, indent=2))
    (DEST / "edits.json").write_text(json.dumps(edits, indent=2))
    SplitTokens(DEST)
    return amounts, edits


def changes(tweaks, key):
    return {i: r[key] for i, r in tweaks.items() if key in r}


def epoch(e, m, amounts, edits, digest):
    source = PARENT / f"epoch_{e}"
    folder = DEST / source.name
    folder.mkdir(exist_ok=True)
    receipt = folder / "review.json"
    if receipt.exists():
        r = json.loads(receipt.read_text())
        if r["digest"] != digest:
            raise ValueError("Different policy or edits")
        return r
    mapping = np.load(ROOT / f"epoch-{e}.npy", "r")
    if not np.array_equal(mapping < 0, (m & 4096) != 0):
        raise ValueError("prior exclusions")
    remove = np.sort(mapping[(m != 0) & (mapping >= 0)])
    if np.any(np.diff(remove) <= 0):
        raise ValueError("duplicate exclusion")
    np.save(folder / "excluded_parent_rows.npy", remove)
    count, total, resp = inventory(e, amounts, folder)
    keys = list(FIELDS)
    if (source / "category_id.npy").exists():
        keys.append("category_id")
    positions = {}
    for i, fields in edits.items():
        pos = int(mapping[i])
        if pos < 0 or m[i]:
            raise ValueError(i)
        positions[pos - int(remove.searchsorted(np.int32(pos)))] = fields
    if len(positions) != len(edits):
        raise ValueError("collision")
    for key in keys:
        v = np.load(source / (key + ".npy"), "r")
        if len(v) != count + len(remove) or remove[-1] >= len(v):
            raise ValueError(key)
        path = folder / (key + ".npy")
        out = np.lib.format.open_memmap(path, mode="w+", dtype=v.dtype, shape=(count,))
        cursor = 0
        for sl, keep in batches(len(v), remove):
            part = v[sl][keep]
            out[cursor : cursor + len(part)] = part
            cursor += len(part)
        delta = changes(positions, key)
        for i, value in delta.items():
            out[i] = value
        if cursor != count:
            raise ValueError(key)
        out.flush()
        del out
        actual = np.load(path, "r")
        cursor = 0
        for sl, keep in batches(len(v), remove):
            part = v[sl][keep]
            stop = cursor + len(part)
            for i, value in delta.items():
                if cursor <= i < stop:
                    part[i - cursor] = value
            if not np.array_equal(actual[cursor:stop], part):
                raise ValueError((key, cursor))
            cursor = stop
        if key == "inst_len" and actual.sum() != total - resp:
            raise ValueError(key)
        if key == "resp_len" and actual.sum() != resp:
            raise ValueError(key)
    info = {
        "epoch": e,
        "rows": count,
        "tokens": total,
        "response_tokens": resp,
        "edited_rows": len(edits),
        "digest": digest,
    }
    receipt.write_text(json.dumps(info, indent=2))
    print(info, flush=True)
    return info


def main():
    DEST.mkdir(exist_ok=True, parents=True)
    for name, src in [
        ("tokens.base.npy", "tokens.npy"),
        ("chat_template.jinja", "chat_template.jinja"),
    ]:
        if not (DEST / name).exists():
            (DEST / name).symlink_to((V4 / src).resolve())
        if not (DEST / name).samefile(PARENT / src):
            raise ValueError(name)
    m = np.load(D / "policy.npy", "r")
    h = hashlib.sha256(m)
    h.update((D / "patches.jsonl").read_bytes())
    h.update((D / "format.jsonl").read_bytes())
    signature = h.hexdigest()
    for receipt in DEST.glob("epoch_*/review.json"):
        if json.loads(receipt.read_text())["digest"] != signature:
            raise ValueError("preserve existing build")
    amounts, edits = storage(m)
    results = [epoch(e, m, amounts, edits, signature) for e in range(3)]
    meta = json.loads((V4 / "metadata.json").read_text())
    meta.update(
        total_length=round(sum(r["tokens"] for r in results) / 3),
        review_parent=str(V4),
        index_parent=str(PARENT),
        review_policy_sha256=hashlib.sha256(m).hexdigest(),
        training_ready=False,
        qualification_required=True,
        token_storage="base-suffix-v1",
    )
    (DEST / "metadata.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
