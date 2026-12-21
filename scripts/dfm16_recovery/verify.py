"""Reconcile source, model votes, task identity and one-to-one replacement coverage."""

from collections import Counter
from pathlib import Path

from scripts.dfm16_recovery.editor import cases
from scripts.dfm16_recovery.fo import (
    BASE,
    OUT,
    digest,
    file_hash,
    holds,
    load,
    make,
    rows,
)
from scripts.dfm16_ten.edition import immutable, immutable_rows


def main():
    folder = OUT / "fo"
    final = folder / "final"
    groups = holds()
    expected = {tuple(h["coord"]): (head, h) for head, v in groups.items() for h in v}
    data = list(rows(final / "edition-packets.jsonl"))
    assert len(data) == len(expected) == len({p["family"] for p in data}) == 1940
    votes = []
    for f in [folder / "audit", OUT / "stories/audit", OUT / "stories/danish"]:
        for name, sha in load(f / "pins.json").items():
            assert file_hash(f / name) == sha
        if f == folder / "audit":
            votes = [
                {p["id"]: p["decision"] for p in rows(path)}
                for path in f.glob("vote-*.jsonl")
            ]
    assert len(votes) == 2
    source = {p["source_id"]: p for p in data}
    assert len(source) == 1940
    for name in ["Sprotin_parallel", "fo_en_synthetic"]:
        for rec in rows(BASE / name / "accepted.jsonl"):
            p = source.pop(rec["id"], None)
            if not p:
                continue
            assert rec["provenance"] == p["source"] and p["source"]["split"] == "train"
            q, a = [m["content"] for m in rec["messages"]]
            s, en = (
                (a, q.partition("\n\n")[2])
                if name == "Sprotin_parallel"
                else (q.partition("\n\n")[2], None)
            )
            head, h = expected.pop(tuple(p["replaces"]["coord"]))
            assert s == p["reference"] and p["replaces"] == h and head == p["head"]
            pair = make(head, s, en)
            assert (
                pair == tuple(m["content"] for m in p["messages"])
                and digest(pair) == p["id"]
            )
            assert all(v[p["id"]] == "accept" for v in votes)
    assert not source and not expected
    for f, n in [(final, 1940), (OUT / "stories/preview", 24)]:
        check = load(f / "edition-loader.json")
        assert check["checked"] == n and check["training_ready"] is False
        assert not load(f / "edition-render.json")["overlap"]
        assert file_hash(f / "tokens.suffix.npy") == check["tokens_sha256"]
        assert file_hash(f / "edition-messages.jsonl") == check["messages_sha256"]
    caseset = {digest(t) for _, _, t, _ in cases()}
    assert caseset == {p["id"] for p in rows(OUT / "stories/decisions.jsonl")}
    immutable_rows(
        OUT / "stories/holds.jsonl",
        [
            {"id": p["id"], "family": p["family"], "label": label}
            for arm, p, _, label in cases()
            if arm == "original" and label != "pass"
        ],
    )
    manifest = OUT / "checksums.json"
    paths = [
        p
        for d in [OUT, Path("scripts/dfm16_recovery")]
        for p in d.rglob("*")
        if p.is_file() and p != manifest and "__pycache__" not in p.parts
    ]
    immutable(
        manifest,
        {
            "training_ready": False,
            "distribution_ready": False,
            "files": {str(p): file_hash(p) for p in sorted(paths)},
        },
    )
    print(Counter(p["head"] for p in data), len(paths))


if __name__ == "__main__":
    main()
