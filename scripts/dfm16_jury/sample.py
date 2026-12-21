import hashlib
import json
from pathlib import Path

D = Path("data/dfm16/quality-revision/ten-01")
OUT = D.parent / "jury-01"
HERE = Path(__file__).parent


def read(p):
    return list(map(json.loads, p.open()))


def write(p, v):
    s = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in v)
    if p.exists():
        if p.read_text() != s:
            raise ValueError(p)
    else:
        p.write_text(s)


def main():
    OUT.mkdir(exist_ok=True)
    src = D / "selection.jsonl"
    if (
        hashlib.sha256(src.read_bytes()).hexdigest()
        != "ee96fd6c8940faeb44cae4e83a39a560636b0525658962d40db6841d2845983e"
    ):
        raise ValueError(src)
    prior = {
        r.get("family")
        for p in [
            *(D / "editorial").glob("key-*.jsonl"),
            D.parent / "recovery-01/stories/holds.jsonl",
        ]
        for r in read(p)
    }
    data = read(src)
    groups = []
    for lang in ["da", "en"]:
        pool = [r for r in data if r["language"] == lang and r["family"] not in prior]
        pool.sort(
            key=lambda r: hashlib.sha256(("jury-01/" + r["family"]).encode()).digest()
        )
        groups.append(pool[:500])
    sample = [r for pair in zip(*groups, strict=True) for r in pair]
    if len({r["family"] for r in sample}) != 1000:
        raise ValueError("families")
    write(
        OUT / "key.jsonl",
        [
            {**r, "i": i, "fold": "dev" if i <= 600 else "test"}
            for i, r in enumerate(sample, 1)
        ],
    )
    write(OUT / "blind.jsonl", [[m["content"] for m in r["messages"]] for r in sample])


if __name__ == "__main__":
    main()
