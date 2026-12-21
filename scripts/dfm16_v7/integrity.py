"""Reconcile each appended token against its source reconstruction and loss boundary."""

import json
from collections import Counter

import numpy as np

from scripts.dfm16_v7.census import BASE, OUT, V, load


def main():
    suffix = load(OUT, "tokens.suffix")
    start = len(load(BASE, "tokens.base"))
    offset = len(load(BASE, "tokens.suffix"))
    changes = load(V, "changes")
    first = {
        (i, n): np.array(p + t, np.int32)
        for i, n, uid, p, t in map(json.loads, (V / "recovered.jsonl").open())
    }
    second = {
        k: (i, u, j, loc, n, h)
        for k, i, u, j, c, loc, n, h, reason in map(
            json.loads, (V / "is-replay.jsonl").open()
        )
        if not reason
    }
    previous = None
    totals = Counter()
    for k, i, u, row, j, a, n, x, y in changes:
        if a != start + offset or x != a + n or n + y > 4097 or not n or not y:
            raise ValueError("span")
        if i in (5532, 5533):
            expected = first[i, row]
        else:
            ii, uu, jj, loc, l, h = second[k]
            if (i, u, j, n, y) != (ii, uu, jj, l, h):
                raise ValueError("source")
            if previous != i:
                part = np.fromfile(V / "is-parts" / f"{i}.bin", dtype="<i4")
                previous = i
            expected = part[loc : loc + n + y]
        if not np.array_equal(expected, suffix[offset : offset + n + y]):
            raise ValueError("tokens")
        response = expected[n:]
        if (
            51 in response
            or 50 in response[:-1]
            or 105 in response
            or 46 in response
            or 47 in response
        ):
            raise ValueError("role")
        if response[-1] == 50:
            if response[-2] != 49 or np.count_nonzero(
                response == 48
            ) != np.count_nonzero(response == 49):
                raise ValueError("call")
            totals["call"] += 1
        elif (
            response[-2:].tolist() == [106, 107]
            and 48 not in response
            and 49 not in response
        ):
            totals["answer"] += 1
        else:
            raise ValueError("end")
        offset += n + y
    if offset != len(suffix):
        raise ValueError("tail")
    print(totals)
    (V / "integrity.json").write_text(json.dumps(totals))


if __name__ == "__main__":
    main()
