import numpy as np

from dfm12.io import digest, rows
from scripts.dfm16_scale.backing import OUT
from scripts.dfm16_scale.inventory import arrays, sources
from scripts.dfm16_scale.sentinel import text
from scripts.dfm16_story_calibration import immutable_rows


def build():
    decode = text()
    data, _ = sources()
    original = list(rows(OUT / "sentinel-flags.jsonl"))
    notes = {
        3: "contradiction for a valid identity",
        16: "wrong equipment and directive identifier",
        17: "unsupported month and year",
        18: "unsupported year",
    }
    verified = []
    for i, reason in notes.items():
        p = original[i]
        a, b, x, y = p["coord"]
        q, s = decode(a, b), decode(x, y)
        if digest([q, s]) != p["sha"]:
            raise ValueError("span")
        epochs = []
        for e in range(3):
            fields = arrays(e)
            ix = np.flatnonzero(fields[2] == x)
            epochs.append([int(k) for k in ix if [v[k] for v in fields] == p["coord"]])
        verified.append(
            {
                "coord": p["coord"],
                "range": p["range"],
                "source": p["source"],
                "epochs": epochs,
                "reason": reason,
                "id": i,
                "prompt": q,
                "answer": s,
            }
        )
    immutable_rows(OUT / "manual.jsonl", verified)
    opus = []
    for p in rows(OUT / "live.jsonl"):
        if p["range"] >= len(data):
            continue
        src = data[p["range"]]["source"]
        if not src.startswith("opus_da_en_repaired__") or not p["mask"] & 5:
            continue
        a, b, x, y = p["coord"]
        q, s = decode(a, b), decode(x, y)
        if "�" not in q + s:
            raise ValueError("encoding")
        opus.append(
            {
                **p,
                "prompt": q,
                "answer": s,
                "source": src,
                "reason": "replacement character in translation",
            }
        )
    immutable_rows(OUT / "opus.jsonl", opus)
    print(len(opus), [r["epochs"] for r in verified])


if __name__ == "__main__":
    build()
