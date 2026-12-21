"""Build separate DFM16 review indices. Preserve the full parent except explicit quarantine."""

import csv
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_quality_candidate import BASE, OUT
from scripts.dfm16_quality_judges import PACKAGE, RELEASE, defects

KEYS = ("inst_start", "inst_len", "resp_start", "resp_len")
DEST = OUT / "sampled_dfm16_review_v3"


def lift(rows, positions):
    """Old row indices after interleaving additional rows at sorted positions."""
    return rows + np.searchsorted(
        positions - np.arange(len(positions)), rows, side="right"
    )


def additions(epoch, package=PACKAGE):
    stages = []
    root = BASE
    while root.name != "sampled_dfm16_release_v1_20261205":
        stages.append(root)
        root = Path(json.loads((root / "ready.json").read_text())["base"])
    start = 0
    for item in json.loads((root / "additions.json").read_text()):
        if item["repo_id"] == package:
            break
        start += item["sampled_rows"]
    else:
        raise ValueError(package)
    if (
        item["repeat"] != 1
        or item["excluded_rows"]
        or item["sampled_rows"] != (53080 if package == PACKAGE else 83803)
    ):
        raise ValueError(item)
    folder = root / f"epoch_{epoch}"
    positions = np.load(folder / "addition_positions.npy")
    rng = np.random.default_rng(16000 + epoch)
    size = len(np.load(folder / "inst_len.npy", "r"))
    if not np.array_equal(
        positions, np.sort(rng.choice(size, len(positions), replace=False))
    ):
        raise ValueError(root)
    permutation = rng.permutation(len(positions))
    selected = (permutation >= start) & (permutation < start + item["sampled_rows"])
    rows = positions[selected][np.argsort(permutation[selected])]
    for stage in reversed(stages):
        rows = lift(rows, np.load(stage / f"epoch_{epoch}" / "addition_positions.npy"))
    return rows


def decisions(epoch, arrays):
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    tokens = np.load(BASE / "tokens.npy", "r")
    rows = additions(epoch)
    records = []
    for r, part, index, year in defects():
        # Verify the full rendered user and assistant against the final epoch backing.
        pos = int(rows[part * 2048 + index])
        a, b, x, y = (int(v[pos]) for v in arrays[:4])
        for offset, length, msg in ((a, b, r["messages"][0]), (x, y, r["messages"][1])):
            if msg["content"] not in tok.decode(
                tokens[offset : offset + length].tolist()
            ):
                raise ValueError((epoch, pos, r["id"]))
        records.append(
            {
                "row": pos,
                "id": r["id"],
                "source": PACKAGE,
                "action": "quarantine",
                "part": part,
                "index": index,
                "user": "source lacks year",
                "assistant": f"adds unsupported year {year}",
                "severity": "major",
                "provenance": r["provenance"],
                "tokens": b + y,
                "response_tokens": y,
            }
        )
    icelandic = (
        "dfm16-danish-foundation-models-icelandic-dyna-instruct-euro-multisynth-r1"
    )
    with (RELEASE / "training-inputs" / (icelandic + "--00036.jsonl")).open() as f:
        row = json.loads(next(line for i, line in enumerate(f) if i == 307))
    if (
        row["id"]
        != "instructions:6f40851bf413a206f786763aecd8d1519131684e4cbbe929d4438b78e05ebf6b:1"
    ):
        raise ValueError(row["id"])
    icelandic_rows = additions(epoch, icelandic)
    pos = int(icelandic_rows[36 * 2048 + 307])
    a, b, x, y = (int(v[pos]) for v in arrays[:4])
    for offset, length, msg in ((a, b, row["messages"][0]), (x, y, row["messages"][1])):
        if msg["content"] not in tok.decode(tokens[offset : offset + length].tolist()):
            raise ValueError((epoch, pos, row["id"]))
    records.append(
        {
            "row": pos,
            "id": row["id"],
            "source": icelandic,
            "action": "quarantine",
            "part": 36,
            "index": 307,
            "user": "Asks for ferry travel advice",
            "assistant": "Baldur route incorrectly names Vestmannaeyjar instead of Brjanslaekur",
            "evidence": "https://www.ferja.is/en/our-ferries/baldur/price-list",
            "severity": "major",
            "provenance": row["provenance"],
            "tokens": b + y,
            "response_tokens": y,
        }
    )
    phrase = "Við deilum therefore"
    with (OUT / "icelandic-connectives.jsonl").open() as f:
        hits = [h for h in map(json.loads, f) if any(phrase in t for t in h["context"])]
    if len(hits) != 24:
        raise ValueError("Recheck Icelandic phrase cohort")
    for hit in hits:
        part = int(Path(hit["file"]).stem.split("--")[-1])
        index = hit["index"]
        with (RELEASE / "training-inputs" / hit["file"]).open() as f:
            row = json.loads(next(line for i, line in enumerate(f) if i == index))
        pos = int(icelandic_rows[part * 2048 + index])
        a, b, x, y = (int(v[pos]) for v in arrays[:4])
        target = row["messages"][row["target_message_index"]]["content"]
        if (
            row["id"] != hit["id"]
            or phrase not in target
            or target not in tok.decode(tokens[x : x + y].tolist())
        ):
            raise ValueError((epoch, pos, row["id"]))
        records.append(
            {
                "row": pos,
                "id": row["id"],
                "source": icelandic,
                "action": "quarantine",
                "part": part,
                "index": index,
                "user": "No automatic prompt decision",
                "assistant": "Unrequested English connective in Icelandic calculation",
                "evidence": phrase,
                "severity": "language defect",
                "provenance": row["provenance"],
                "tokens": b + y,
                "response_tokens": y,
            }
        )
    return records


def build(epoch):
    source = BASE / f"epoch_{epoch}"
    fields = (*KEYS, "category_id") if (source / "category_id.npy").exists() else KEYS
    arrays = [np.load(source / (k + ".npy"), "r") for k in fields]
    receipt = json.loads((OUT / f"draft-{epoch}.json").read_text())
    path = OUT / f"draft-{epoch}.npy"
    if sha256(path.read_bytes()).hexdigest() != receipt["exclusions_sha256"]:
        raise ValueError(path)
    reasons = np.load(path)
    # Bit 1 is the separate Prelude removal policy, never a DFM16 quality decision.
    inherited = reasons[(reasons[:, 1] & 2) != 0, 0]
    records = decisions(epoch, arrays)
    remove = np.sort(np.r_[inherited, [r["row"] for r in records]])
    if len(np.unique(remove)) != len(remove):
        raise ValueError("Overlapping exclusions")
    dest = DEST / source.name
    dest.mkdir()
    (dest / "decisions.json").write_text(
        json.dumps(records, indent=2, ensure_ascii=False)
    )
    np.save(dest / "excluded_parent_rows.npy", remove)
    count = len(arrays[0]) - len(remove)
    outputs = [
        np.lib.format.open_memmap(
            dest / (k + ".npy"), mode="w+", dtype=v.dtype, shape=(count,)
        )
        for k, v in zip(fields, arrays, strict=True)
    ]
    digest = sha256()
    cursor = total = supervised = 0
    for i in range(0, len(arrays[0]), 1000000):
        batch = [v[i : i + 1000000] for v in arrays]
        mask = np.ones(len(batch[0]), dtype=bool)
        left, right = remove.searchsorted([i, i + len(mask)])
        mask[remove[left:right] - i] = False
        stop = cursor + int(mask.sum())
        for j, (v, out) in enumerate(zip(batch, outputs)):
            if j < 4:
                digest.update(v)
            values = v[mask]
            out[cursor:stop] = values
            if not np.array_equal(out[cursor:stop], values):
                raise ValueError((epoch, i, j))
            if j in (1, 3):
                total += int(values.sum())
            if j == 3:
                supervised += int(values.sum())
        cursor = stop
    if cursor != count or digest.hexdigest() != receipt["index_sha256_interleaved_1M"]:
        raise ValueError(source)
    for out in outputs:
        out.flush()
    with (OUT / f"dfm16-{epoch}.csv").open() as f:
        inventory = list(csv.DictReader(f))
    for key, actual, field, col in (
        ("sampled_tokens", total, "tokens", 1),
        ("response_tokens", supervised, "response_tokens", 2),
    ):
        original = sum(int(r[key]) for r in inventory)
        removed = sum(r[field] for r in records) + sum(
            receipt["totals_by_reason"][i][col] for i in (2, 3)
        )
        if actual != original - removed:
            raise ValueError(key)
    result = {
        "epoch": epoch,
        "rows": count,
        "tokens": total,
        "response_tokens": supervised,
        "inherited_quarantine": len(inherited),
        "added_quarantine": len(records),
    }
    (dest / "review.json").write_text(json.dumps(result, indent=2))
    print(result, flush=True)
    return result


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True)
    for name in ("tokens.npy", "chat_template.jinja"):
        if not (DEST / name).exists():
            (DEST / name).symlink_to((BASE / name).resolve())
        if not (DEST / name).samefile(BASE / name):
            raise ValueError(name)
    results = []
    for epoch in range(3):
        path = DEST / f"epoch_{epoch}" / "review.json"
        results.append(json.loads(path.read_text()) if path.exists() else build(epoch))
    meta = json.loads((BASE / "metadata.json").read_text())
    meta.update(
        total_length=round(sum(r["tokens"] for r in results) / 3),
        vocab_size=None,
        qualification_required=True,
        training_ready=False,
    )
    (DEST / "metadata.json").write_text(json.dumps(meta, indent=2))
