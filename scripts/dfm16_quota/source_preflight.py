"""Check fresh source adaptations for registry and within-batch overlaps before audit."""

import sys

from scripts.dfm16_quota import edition, source_batch
from scripts.dfm16_quota import screen as s


def conflicts(rows, seen):
    local = set()
    for row in rows:
        keys = s.old.marks(row)
        for scope, existing in (("registry", seen), ("batch", local)):
            for kind, value in sorted(keys & existing):
                yield (
                    row["seed_id"],
                    scope,
                    kind,
                    " ".join(value) if kind == "span" else "",
                )
        local.update(keys)


def main(start):
    _, groups = source_batch.build(start)
    _, seen, receipt = edition.replay()
    print("Registry", receipt)
    rows = [row for group in groups.values() for row in group]
    matches = list(conflicts(rows, seen))
    for match in matches:
        print(*match)
    if matches:
        raise SystemExit(1)
    for row in rows:
        print(row["seed_id"], "|".join(m["content"] for m in row["messages"]))


if __name__ == "__main__":
    main(int(sys.argv[1]))
