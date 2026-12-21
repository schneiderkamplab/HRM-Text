"""Measure incremental repair screening on the original unanimous pool."""

from collections import Counter

from scripts.dfm16_quota import contrast as d


def compare(rows, votes, labels):
    results = {}
    for rule in (False, True):
        for name, indices in (
            ("original", ()),
            ("paired", (0, 1)),
            *((m, (i,)) for i, m in enumerate(d.c.g.MODELS)),
        ):
            counts = Counter()
            for row in rows:
                clean = labels[row["id"]] == "pass"
                keep = (not rule or not d.echo(row)) and all(
                    votes[row["id"]][i] == "accept" for i in indices
                )
                counts[keep, clean] += 1
            results[name, rule] = [
                counts[k]
                for k in ((True, True), (True, False), (False, True), (False, False))
            ]
    return results


def main():
    data = d.recheck.drafts("da")
    votes = d.s.old.build.verify_votes(d.ROOT, list(d.build(data)), d.PROMPT)
    notes = d.admit.notes(d.admit.HERE / "copy-da.txt")
    labels = {p["id"]: notes["da", i][0] for i, p in enumerate(data)}
    rows = [p for p, _ in d.recheck.survivors("da")]
    print(
        "screen, drop echo, retained clean, retained defective, removed clean, removed defective"
    )
    for key, v in compare(rows, votes, labels).items():
        print(*key, *v, sep=", ")


if __name__ == "__main__":
    main()
