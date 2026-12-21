"""Offline checks for every reviewed exchange, including unchanged parent votes."""

from collections import Counter

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_fo_edit.build import DIR, OUT, PIN
from scripts.dfm16_fo_edit.finish import revise
from scripts.dfm16_fo_edit.reserve import BASE, read
from scripts.dfm16_story_calibration import immutable


def check_task(p):
    q, a = [m["content"] for m in p["messages"]]
    head, body = q.split("\n\n", 1)
    s = p["reference"]
    assert head == p["head"] and digest([q, a]) == p["id"] and p["family"] == digest(s)
    if head.startswith("Translate"):
        assert body == s and a and a != body
    elif "Rætta" in head:
        assert (
            a == s
            and len(a) == len(body) + 1
            and any(a[:j] + a[j + 1 :] == body for j in range(len(a)))
        )
    elif "Halt" in head:
        assert body + " " + a == s
    elif "Fyll" in head:
        assert (
            body.count("<GAP>") == 1
            and body.replace("<GAP>", a) == s
            and len(a.split()) == 4
        )
    else:
        left, right = body.split("\n\n")
        assert right.removeprefix("[2] ") + " " + left.removeprefix("[1] ") == a == s


def accepted(folder):
    pins = load(folder / "pins.json")
    for f, h in pins.items():
        assert file_hash(folder / f) == h
    good = []
    for model in ["gemma-4-31b", "gemma-4-26b-a4b"]:
        name = f"vote-{model}.jsonl"
        assert name in pins
        good.append(
            {
                r["id"]
                for r in rows(folder / name)
                if r["model"] == model and r["decision"] == "accept"
            }
        )
    return good[0] & good[1]


def main():
    data, trace = revise()
    final = OUT / "final"
    assert trace == list(rows(OUT / "decisions.jsonl"))
    assert data == list(rows(final / "edition-packets.jsonl"))
    assert [{"messages": p["messages"]} for p in data] == list(
        rows(final / "edition-messages.jsonl")
    )
    good = [accepted(f) for f in (BASE / "audit", OUT / "audit", OUT / "resolution")]
    inputs = {p["id"]: p for p in read("input.jsonl")}
    for i, (p, t, o) in enumerate(
        zip(data, trace, read("final/edition-packets.jsonl"), strict=True), 1
    ):
        assert t["row"] == i and t["original"] == o["id"] == p["parent"]
        assert o["replaces"] == p["replaces"] and o["head"] == p["head"]
        check_task(p)
        if t["action"] == "keep":
            assert (
                p["messages"] == o["messages"]
                and inputs[p["id"]]["messages"] == p["messages"]
            )
        assert p["id"] in good[2 if "resolution" in t else int(t["action"] != "keep")]
    receipt = load(final / "edition-loader.json")
    render = load(final / "edition-render.json")
    assert (
        not render["overlap"] and not render["review"] and not receipt["training_ready"]
    )
    assert receipt["checked"] == len(data) == 1940
    assert receipt["tokens_sha256"] == file_hash(final / "tokens.suffix.npy")
    assert receipt["messages_sha256"] == file_hash(final / "edition-messages.jsonl")
    report = OUT / "summary.json"
    stats = Counter(t["action"] for t in trace)
    files = {
        str(f): file_hash(f)
        for folder in [DIR, OUT]
        for f in sorted(folder.rglob("*"))
        if f.is_file() and "__pycache__" not in f.parts and f != report
    }
    immutable(
        report,
        {
            "parent": PIN,
            "decisions": stats,
            "files": files,
            "training_ready": False,
            "distribution_ready": False,
        },
    )
    print(stats, len(files))


if __name__ == "__main__":
    main()
