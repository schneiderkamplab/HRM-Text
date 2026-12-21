import random

from scripts.dfm16_recovery.fo import OUT, ROOT, immutable_rows, rows


def draw():
    rng = random.Random(1712)
    prev = {
        p.get("family")
        for f in (ROOT / "editorial").glob("key-*.jsonl")
        for p in rows(f)
    }
    pool = [
        p
        for p in rows(ROOT / "selection.jsonl")
        if p["language"] == "da" and p["family"] not in prev
    ]
    da = rng.sample(pool, 8)
    ja = [p for p in rows(ROOT / "probe/diagnostic.jsonl") if p["language"] == "ja"]
    batch = (
        da
        + rng.sample([p for p in ja if p["votes"] == ["accept"] * 2], 5)
        + rng.sample([p for p in ja if p["votes"] != ["accept"] * 2], 2)
    )
    rng.shuffle(batch)
    immutable_rows(
        OUT / "blind.jsonl",
        [
            p["parts"] if "parts" in p else [m["content"] for m in p["messages"]]
            for p in batch
        ],
    )
    immutable_rows(OUT / "key.jsonl", batch)


if __name__ == "__main__":
    draw()
