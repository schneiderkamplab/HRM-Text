"""Stage the next accepted SimpleStories ranks, excluding the frozen DFM16 prefix."""
from collections import Counter
from pathlib import Path

from dfm12.io import file_hash, load, rows
from scripts.dfm16_quota.edition import BOOK, replay
from scripts.dfm16_story5.publish import PIN, OUT
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_ten.edition import export


def main():
    selection = OUT / "metadata/selection.jsonl"
    if file_hash(selection) != PIN:
        raise ValueError("DFM16 selection changed")
    inherited = list(rows(selection))
    data, _, parent = replay()
    receipt = next(p for p in sorted(BOOK.glob("*.jsonl"), reverse=True)
                   if file_hash(p) == parent)
    folder = Path("data/dfm17/simplestories") / receipt.stem
    folder.mkdir(parents=True, exist_ok=True)
    counts, prefix, extra, ranks = Counter(), [], [], []
    for order, p in enumerate(data):
        lang = p["language"]
        if len(p["messages"]) < 4 or lang not in ("da", "en"):
            continue
        counts[lang] += 1
        entry = dict(order=order, id=p["id"], language=lang, family=p["family"],
                     targets=len(p["messages"]) // 2)
        if counts[lang] <= 5000:
            prefix.append(dict(entry, existing=order < 395))
        elif counts[lang] <= 10000:
            extra.append(p)
            ranks.append(dict(entry, rank=counts[lang]))
    if prefix != inherited or len(prefix) != 10000:
        raise ValueError("DFM16 prefix mismatch")
    for field in ("family", "id"):
        if len({r[field] for r in prefix + ranks}) != len(prefix) + len(ranks):
            raise ValueError(field)
    immutable_rows(folder / "selection.jsonl", ranks)
    print(receipt, counts, len(extra), flush=True)
    export(extra, folder)
    render = load(folder / "edition-render.json")
    loader = load(folder / "edition-loader.json")
    targets = render["targets"]
    if (render["overlap"] or render["review"] or loader["checked"] != len(targets)
            or file_hash(folder / "tokens.suffix.npy") != loader["tokens_sha256"]
            or Counter(t[0] for t in targets) != {r["id"]: r["targets"] for r in ranks}):
        raise ValueError("render or loader mismatch")
    draws = folder / "epoch-targets.jsonl"
    immutable_rows(draws, targets * 5)
    if Counter(map(tuple, rows(draws))) != Counter({tuple(t): 5 for t in targets}):
        raise ValueError("exposure mismatch")
    report = dict(receipt=receipt.name, sha256=parent, dfm16_selection=PIN,
                  ranks_sha256=file_hash(folder / "selection.jsonl"),
                  dialogues=Counter(r["language"] for r in ranks),
                  targets=len(targets), draws_per_epoch=len(targets)*5,
                  draws_sha256=file_hash(draws), exposures=5, training_ready=False,
                  quota_filled=len(extra)==10000)
    immutable(folder / "stage.json", report)
    print(report)


if __name__ == "__main__":
    main()
