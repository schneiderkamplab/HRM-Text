"""Preview source edits before audit. A repeated match is advisory, never a vote."""

import sys


def preview(turns, changes):
    names = ("request", "story", "follow-up", "answer")
    for old, new in zip(changes[::2], changes[1::2], strict=True):
        counts = {
            name: turn.count(old)
            for name, turn in zip(names, turns, strict=True)
            if old in turn
        }
        if not old or old == new or not counts:
            raise ValueError(old)
        yield old, counts
        turns = [turn.replace(old, new) for turn in turns]


def main(lang, start):
    from scripts.dfm16_quota import english_revision, source_repair

    module = {"da": source_repair, "en": english_revision}[lang]
    _, rows, _ = module.build(start)
    prefix = "revised" if lang == "da" else "english_revision"
    edits = source_repair.HERE / f"{prefix}_{start}.txt"
    drafts = source_repair.s.ROOT / f"source_{start}" / lang / "drafts.jsonl"
    original = {p["seed_id"]: p for p in source_repair.s.read(drafts)}
    for line, row in zip(edits.read_text().splitlines(), rows, strict=True):
        key, *changes = line.split("|")
        turns = [m["content"] for m in original[key]["messages"]]
        for old, counts in preview(turns, changes):
            flag = "multiple" if sum(counts.values()) > 1 else "single"
            print(key, flag, counts, repr(old))
        print("|".join(m["content"] for m in row["messages"]))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
