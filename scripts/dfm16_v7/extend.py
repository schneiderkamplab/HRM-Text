"""Append native Icelandic repairs and quarantine whole affected conversation groups."""

import json
from collections import Counter

import numpy as np

from scripts.dfm16_v6 import admit
from scripts.dfm16_v7.census import BASE, OUT, V, load


def main():
    if (OUT / "validated.json").exists():
        raise ValueError("published")
    stage = V / "prior"
    if not stage.exists():
        stage.mkdir()
        for name in ("holds.npy", "changes.npy"):
            (V / name).rename(stage / name)
        (OUT / "tokens.suffix.npy").rename(stage / "tokens.suffix.npy")
    if (OUT / "metadata.json").exists():
        raise ValueError("build in clean directory")
    old = load(stage, "tokens.suffix")
    holds = load(stage, "holds")
    changes = load(stage, "changes")
    limit = len(load(BASE, "tokens.base"))
    bad = {}
    modify = set()
    for k, i, u, j, c, r in map(json.loads, (V / "is.jsonl").open()):
        if r == "raw_arguments":
            modify.add(k)
        elif r:
            bad.setdefault(c, r)
    records = list(map(json.loads, (V / "is-replay.jsonl").open()))
    for k, i, u, j, c, off, n, h, reason in records:
        if reason:
            bad.setdefault(c, reason)
    admit.OUT = OUT
    while True:
        off = len(old)
        size = off + sum(
            r[6] + r[7] for r in records if r[4] not in bad and r[0] in modify
        )
        out = np.lib.format.open_memmap(
            OUT / "tokens.suffix.npy", mode="w+", dtype="<i4", shape=(size,)
        )
        out[:off] = old
        previous = None
        added = []
        groups = []
        for k, i, u, j, c, loc, n, h, _ in records:
            if c in bad or k not in modify:
                continue
            if previous != i:
                part = np.fromfile(V / "is-parts" / f"{i}.bin", dtype="<i4")
                previous = i
            out[off : off + n + h] = part[loc : loc + n + h]
            added.append((k, i, u, u, j, limit + off, n, limit + off + n, h))
            groups.append(c)
            off += n + h
        if off != size:
            raise ValueError("length")
        del out
        hits = admit.scan()
        print(len(added), size, len(hits), flush=True)
        if not hits:
            break
        before = len(bad)
        ends = np.asarray([r[7] + r[8] - limit for r in added])
        for a, b in hits:
            for z in range(
                ends.searchsorted(a, "right"), min(len(ends), ends.searchsorted(b) + 1)
            ):
                bad[groups[z]] = "overlap"
        if len(bad) == before:
            raise ValueError("scan")
    extra = []
    seen = {r[0] for r in records}
    for k, i, u, j, c, r in map(json.loads, (V / "is.jsonl").open()):
        if c in bad:
            extra.append((k, i, u, u, j, bad[c]))
        elif k not in seen:
            raise ValueError("coverage")
    print(len(extra), Counter(r[-1] for r in extra), flush=True)
    t = load(V, "targets")
    b = load(V, "boundary")
    for k, i, raw in t[((t[:, 1] == 5234) | (t[:, 1] == 5235)) & (b != 0)]:
        from pathlib import Path

        from scripts.dfm16_v7.source import S

        m = load(V, f"turns-{i}")
        u = load(Path(S[i]["path"]), "resp_start").searchsorted(raw - S[i]["start"])
        part = load(V, "join")
        sub = part[part[:, 0].searchsorted(i) : part[:, 0].searchsorted(i + 1)]
        selected = load(Path(S[i]["path"]), "resp_start").searchsorted(
            sub[:, 1] - S[i]["start"]
        )
        for z in np.flatnonzero(m["row"][selected] == m[u]["row"]):
            v = selected[z]
            if sub[z, 2] not in holds["k"]:
                extra.append((sub[z, 2], i, v, m[v]["row"], m[v]["turn"], "boundary"))
    np.save(
        V / "holds.npy", np.concatenate([holds, np.array(extra, dtype=holds.dtype)])
    )
    np.save(V / "changes.npy", np.vstack([changes, np.array(added, np.int64)]))


def reconcile():
    """Conversation closure takes precedence over a target-only exact replay."""
    audit = json.loads((V / "audit.json").read_text())
    holds = load(V, "holds")
    for row in holds[np.isin(holds["k"], [int(k) for k in audit])]:
        audit[str(row["k"])][-1] = row["reason"].decode()
    (V / "audit.json").write_text(json.dumps(audit))


if __name__ == "__main__":
    main()
    reconcile()
