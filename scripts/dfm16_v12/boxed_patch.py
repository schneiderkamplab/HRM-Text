"""Stage exact Finnish label repairs separately from tool recoveries and all samples."""

import argparse
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v6 import admit
from scripts.dfm16_v12 import label_contracts
from scripts.dfm16_v12.retained_holds import scan
from scripts.dfm16_v12.silo_boxed import BASE, FIELDS, OUT, TOKENIZER, propose


def select(records, excluded):
    selected = {}
    for r in records:
        if r["status"] != "translated":
            continue
        coord = r["coord"]
        k = digest(coord)
        if k in excluded:
            continue
        item = selected.setdefault(
            k,
            {
                "id": k,
                "coord": coord,
                "epochs": [[], [], []],
                "sha256": r["sha256"],
                "delta": r["delta"],
            },
        )
        if (
            item["sha256"] != r["sha256"]
            or item["delta"] != r["delta"]
            or r["epoch"] not in (0, 1, 2)
        ):
            raise ValueError("inconsistent repair")
        item["epochs"][r["epoch"]].append(r["index"])
    if not selected or any(
        len(indices) != 1 for r in selected.values() for indices in r["epochs"]
    ):
        raise ValueError("coverage")
    return list(selected.values())


def main(version, alternate=False, expanded=False, contracts=False):
    suffix_name = (
        "-contracts"
        if contracts
        else "-expanded"
        if expanded
        else "-alternate"
        if alternate
        else ""
    )
    path = OUT / f"silo-boxed-01{suffix_name}.jsonl"
    proof = OUT / f"exclusions-{version}.json"
    proposal = load(proof)
    if digest(proposal)[:16] != version:
        raise ValueError("exclusions")
    excluded = {r["id"] for r in proposal["targets"]}
    selected = select(rows(path), excluded)
    expected = load(OUT / f"silo-boxed-01{suffix_name}.json")["counts_per_epoch"]
    if len(selected) != sum(
        n for key, n in expected.items() if key.endswith("/translated")
    ) - len(
        {digest(r["coord"]) for r in rows(path) if r["status"] == "translated"}
        & excluded
    ):
        raise ValueError("counts")
    for e in range(3):
        indices = [r["epochs"][e][0] for r in selected]
        coords = np.column_stack(
            [np.load(BASE / f"epoch_{e}" / (k + ".npy"), "r")[indices] for k in FIELDS]
        )
        if not np.array_equal(coords, [r["coord"] for r in selected]):
            raise ValueError("positions")
    hits = scan(selected)
    clean = [
        r
        for r in selected
        if all(hits[r["id"]][e] == [[r["epochs"][e][0], "response"]] for e in range(3))
    ]
    print("isolated", len(clean), len(selected), flush=True)
    total = sum(r["coord"][1] + r["coord"][3] + r["delta"] for r in clean)
    tok = Tokenizer.from_file(str(TOKENIZER))
    data = np.load(BASE / "tokens.base.npy", "r")

    def decode(v):
        return tok.decode(list(v), skip_special_tokens=False)

    final = OUT / f"boxed-patch-{version}{suffix_name}"
    counts = Counter()
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp)
        suffix = np.lib.format.open_memmap(
            work / "tokens.suffix.npy", mode="w+", dtype="<i4", shape=(total,)
        )
        index = []
        offset = 0
        for r in clean:
            a, b, x, y = r["coord"]
            prompt = decode(data[a : a + b].tolist())
            answer = decode(data[x : x + y].tolist())
            task, status, text = (
                label_contracts.propose(prompt, answer)
                if contracts
                else propose(prompt, answer, alternate=alternate, expanded=expanded)
            )
            if status != "translated" or digest(text) != r["sha256"]:
                raise ValueError("proposal drift")
            tokens = tok.encode(text, add_special_tokens=False).ids
            end = offset + b + len(tokens)
            suffix[offset : offset + b] = data[a : a + b]
            suffix[offset + b : end] = tokens
            if (
                len(tokens) != y + r["delta"]
                or b + len(tokens) > 4096
                or decode(suffix[offset + b : end].tolist()) != text
            ):
                raise ValueError("round trip")
            counts[task] += 1
            index.append(
                [a, b, x, y, offset, b, len(tokens), *(v[0] for v in r["epochs"])]
            )
            offset = end
        if offset != total:
            raise ValueError("size")
        del suffix
        np.save(work / "rows.npy", np.array(index, dtype=np.int64))
        admit.OUT = work
        overlaps = admit.scan()
        result = {
            "training_ready": False,
            "counts": counts,
            "tokens": total,
            "labels": sum(r[6] for r in index),
            "history_holds": len(selected) - len(clean),
            "overlaps": overlaps,
            "hashes": {
                f.name: file_hash(f)
                for f in (path, proof, work / "rows.npy", work / "tokens.suffix.npy")
            },
        }
        immutable(work / "receipt.json", result)
        if final.exists():
            if load(final / "receipt.json") != result or any(
                file_hash(final / f) != result["hashes"][f]
                for f in ("rows.npy", "tokens.suffix.npy")
            ):
                raise ValueError("patch drift")
        else:
            work.rename(final)
        print(counts, total, len(overlaps))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("version")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--alternate", action="store_true")
    group.add_argument("--expanded", action="store_true")
    group.add_argument("--contracts", action="store_true")
    args = parser.parse_args()
    main(args.version, args.alternate, args.expanded, args.contracts)
