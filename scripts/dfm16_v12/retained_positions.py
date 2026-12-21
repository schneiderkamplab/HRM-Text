"""Verify retained review text against v11 and map each target to all exact draws."""

from collections import Counter, defaultdict

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.audit_results import MODELS, votes
from scripts.dfm16_v12.residual_positions import FIELDS, match
from scripts.dfm16_v12.retained import BASE, OUT, TOKENIZER


def checked(r, arrays, tokens, tok):
    i = int(r["id"].split("/")[-1])
    if i < 0 or r["id"] != f"v11/0/{i}":
        raise ValueError("identity")
    coord = tuple(int(v[i]) for v in arrays)
    for k, (start, n) in zip(
        ("prompt", "response"), (coord[:2], coord[2:]), strict=True
    ):
        if (
            start < 0
            or n <= 0
            or start + n > len(tokens)
            or tok.decode(tokens[start : start + n].tolist(), skip_special_tokens=False)
            != r[k]
        ):
            raise ValueError("render drift")
    return coord


def sample(data, limit=10):
    buckets = defaultdict(list)
    for r in data:
        buckets[r["source"], r["outcome"], r["thinking"]].append(r)
    result = []
    for group in buckets.values():
        result.extend(sorted(group, key=lambda r: digest(r["id"]))[:limit])
    return sorted(result, key=lambda r: digest(["blind", r["id"]]))


def main():
    arrays = [np.load(BASE / "epoch_0" / (k + ".npy"), "r") for k in FIELDS]
    tokens = np.load(BASE / "tokens.base.npy", "r")
    tok = Tokenizer.from_file(str(TOKENIZER))
    data = []
    packets = {}
    pins = {}
    for name in ("silo", "ultra"):
        path = OUT / (name + "-comparison.json")
        proof = load(path)
        pins[path.name] = file_hash(path)
        paths = [OUT / (name + ".jsonl"), *(OUT / f"{name}-{m}.jsonl" for m in MODELS)]
        if proof["models"] != list(MODELS) or proof["sha256"] != {
            p.name: file_hash(p) for p in paths
        }:
            raise ValueError("comparison drift")
        batch = list(rows(paths[0]))
        ids = {r["id"] for r in batch}
        if len(ids) != 2000 or len(batch) != len(ids) or ids.intersection(packets):
            raise ValueError("coverage")
        checks = [votes(p, m, ids) for p, m in zip(paths[1:], MODELS, strict=True)]
        counts = Counter()
        for r in batch:
            k = r["id"]
            outcome = "/".join(c[k] for c in checks)
            counts[outcome] += 1
            packets[k] = {f: r[f] for f in ("prompt", "response")}
            data.append(
                {
                    "id": k,
                    "source": name,
                    "outcome": outcome,
                    "thinking": r["thinking"],
                    "coord": checked(r, arrays, tokens, tok),
                    "epochs": [[], [], []],
                }
            )
        if counts != proof["totals"]:
            raise ValueError("outcome drift")
    coords = np.array([r["coord"] for r in data], dtype=np.uint64)
    for e in range(3):
        for i, j in match(BASE / f"epoch_{e}", coords):
            data[i]["epochs"][e].append(j)
        print(e, Counter(len(r["epochs"][e]) for r in data), flush=True)
    if any(int(r["id"].split("/")[-1]) not in r["epochs"][0] for r in data):
        raise ValueError("missing origin")
    chosen = sample(data)
    blind = [packets[r["id"]] for r in chosen]
    key = [
        {"index": i, "id": r["id"], "sha256": digest(blind[i])}
        for i, r in enumerate(chosen)
    ]
    outputs = {}
    for name, items in [("positions", data), ("blind", blind), ("key", key)]:
        path = OUT / f"retained-{name}.jsonl"
        immutable_rows(path, items)
        outputs[path.name] = file_hash(path)
    immutable(
        OUT / "retained-map.json",
        {
            "training_ready": False,
            "inputs": pins,
            "outputs": outputs,
            "inspection": len(key),
        },
    )
    print(len(key))


if __name__ == "__main__":
    main()
