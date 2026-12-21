"""Find triage hits in each v12 epoch and compare both decoded turns."""

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import digest, rows
from scripts.dfm15_audit.manifest import TOKENIZER
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v13.arithmetic import OUT, SOURCE

BASE = SOURCE.parents[1]
FIELDS = ("inst_start", "inst_len", "resp_start", "resp_len")


def arrays(v, e):
    return [
        np.load(BASE / f"sampled_dfm16_v{v}/epoch_{e}/{k}.npy", mmap_mode="r")
        for k in FIELDS
    ]


def main():
    old = arrays(11, 0)
    tokens = np.load(BASE / "sampled_dfm16_v12/tokens.base.npy", mmap_mode="r")
    tok = Tokenizer.from_file(str(TOKENIZER))
    results = []
    for hit in rows(OUT / "suspects.jsonl"):
        k = hit["id"]
        i = int(k.split("/")[-1])
        key = [int(a[i]) for a in old]
        (p,) = (r for r in rows(SOURCE / (hit["source"] + ".jsonl")) if r["id"] == k)
        for field, (offset, n) in zip(
            ("prompt", "response"), (key[:2], key[2:]), strict=True
        ):
            if (
                tok.decode(
                    tokens[offset : offset + n].tolist(), skip_special_tokens=False
                )
                != p[field]
            ):
                raise ValueError("decode")
        positions = []
        for e in range(3):
            data = arrays(12, e)
            ix = np.flatnonzero(data[2] == key[2])
            positions.append([int(j) for j in ix if [a[j] for a in data] == key])
        results.append({**hit, "coord": key, "epochs": positions, "packet": digest(p)})
    print(results)
    immutable_rows(OUT / "located.jsonl", results)


if __name__ == "__main__":
    main()
