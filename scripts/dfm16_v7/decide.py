"""Close holds by source conversation and admit only exact native terminal repairs."""

import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np

from scripts.dfm16_v6 import admit
from scripts.dfm16_v7.census import BASE, LOG, OUT, V, load
from scripts.dfm16_v7.source import S


def digest(a):
    return hashlib.blake2b(a, digest_size=16).digest()


def main():
    if (OUT / "metadata.json").exists():
        raise ValueError("immutable output")
    OUT.mkdir(exist_ok=True)
    flags = list(map(json.loads, (V / "flags.jsonl").open()))
    keys = load(LOG / "eligibility", "keys")
    base = load(BASE, "tokens.base")
    join = load(V, "join")
    targets = load(V, "targets")
    b = load(V, "boundary")
    suspect = set(
        targets[
            ((b & 254) != 0) & np.isin(targets[:, 1], [5532, 5533, 9514, 9515]), 0
        ].tolist()
    )
    recovered = {
        (i, n): (uid, x, y)
        for i, n, uid, x, y in map(json.loads, (V / "recovered.jsonl").open())
    }
    holds = []
    edits = {}
    audit = {}
    for i in sorted({i for i, u, k in flags} | {9515}, reverse=True):
        f = {k: u for ii, u, k in flags if ii == i}
        src = Path(S[i]["path"])
        part = join[join[:, 0].searchsorted(i) : join[:, 0].searchsorted(i + 1)]
        ks = part[:, 2]
        x = part[:, 1] - S[i]["start"]
        rx = load(src, "resp_start")
        u = rx.searchsorted(x)
        if not np.array_equal(rx[u], x) or not f.items() <= dict(zip(ks, u)).items():
            raise ValueError(("join", i))
        arr = keys[ks]
        traced = V / f"trace-{i}.json"
        trace = json.loads(traced.read_text()) if traced.exists() else {}
        legacy = i in (5532, 5533)
        file = V / f"{'dolci' if legacy else 'turns'}-{i}.npy"
        why = {}
        if file.exists():
            m = np.load(file)
            if not np.array_equal(m["a"], load(src, "inst_len")) or not np.array_equal(
                m["b"], load(src, "resp_len")
            ):
                raise ValueError(("replay", i))
            rows, turns = m["row"][u], m["turn"][u]
            if legacy:
                why = {int(n): r for n, r in trace["reasons"].items()}
            elif not S[i]["source"].startswith("dfm8-"):
                why = {int(r): v.decode() for r, v in zip(m["row"], m["reason"]) if v}
                for n in json.loads((V / "wire.json").read_text())[str(i)]["bad"]:
                    why.setdefault(n, "wire_validation")
        elif trace:
            m = load(V, f"raw-{i}")
            if len(m) != len(rx):
                raise ValueError(("map", i))
            rows, turns = m[u].T
        else:
            for k, j in f.items():
                holds.append((k, i, j, -1, -1, "unresolved_source"))
                audit[k] = [i, j, -1, -1, "unresolved_source"]
            continue
        selected = (
            np.isin(ks, list(f)) | np.isin(ks, list(suspect))
            if legacy or i in (9514, 9515)
            else np.isin(ks, list(f))
        )
        if legacy:
            selected |= np.isin(rows, [n for ii, n in recovered if ii == i])
        for z in np.flatnonzero(selected):
            k, j, n, t = map(int, (ks[z], u[z], rows[z], turns[z]))
            a, l, r, h = arr[z]
            if k in suspect:
                why.setdefault(n, "boundary")
            if file.exists():
                match = (
                    l == m[j]["a"]
                    and h == m[j]["b"]
                    and a + l == r
                    and digest(base[a : r + h]) == bytes(m[j]["hash"])
                )
            else:
                match = trace["records"].get(str(j), [None, None, False])[2]
            if not match:
                why.setdefault(n, "replay_difference")
            if (
                legacy
                and why.get(n) == "legacy_serialization"
                and (i, n) in recovered
                and match
                and t == 2
            ):
                uid, p, y = recovered[i, n]
                if np.array_equal(p, base[a : a + l]) and len(p) + len(y) <= 4097:
                    del why[n]
                    if not np.array_equal(y, base[r : r + h]):
                        edits[k] = (i, j, n, t, uid, p, y)
            if k in f:
                audit[k] = [i, j, n, t, "exact"]
        for z in np.flatnonzero(np.isin(rows, list(why))):
            k, j, n, t = map(int, (ks[z], u[z], rows[z], turns[z]))
            holds.append((k, i, j, n, t, why[n]))
            if k in audit:
                audit[k][-1] = why[n]
        print(i, len(holds), len(edits), flush=True)
    if set(audit) != {k for i, u, k in flags}:
        raise ValueError("coverage")
    suffix = load(BASE, "tokens.suffix")
    admit.OUT = OUT
    while True:
        off = len(suffix)
        parts = [suffix]
        changes = []
        for k, (i, j, n, t, uid, p, y) in sorted(edits.items()):
            a = len(base) + off
            changes.append((k, i, j, n, t, a, len(p), a + len(p), len(y)))
            parts.append(np.array(p + y, np.int32))
            off += len(p) + len(y)
        tokens = np.concatenate(parts)
        np.save(OUT / "tokens.suffix.npy", tokens)
        hits = admit.scan()
        if not hits:
            break
        before = len(edits)
        for k, i, j, n, t, a, l, x, h in changes:
            if any(
                left < x + h - len(base) and right > a - len(base)
                for left, right in hits
            ):
                del edits[k]
                holds.append((k, i, j, n, t, "overlap"))
                if k in audit:
                    audit[k][-1] = "overlap"
        if len(edits) == before:
            raise ValueError("inherited overlap")
    for k in edits:
        if k in audit:
            audit[k][-1] = "typed_repair"
    if set(edits) & {h[0] for h in holds}:
        raise ValueError("conflict")
    np.save(
        V / "holds.npy",
        np.array(
            holds,
            dtype=[
                ("k", "i8"),
                ("i", "i4"),
                ("u", "i4"),
                ("row", "i4"),
                ("turn", "i4"),
                ("reason", "S48"),
            ],
        ),
    )
    np.save(V / "changes.npy", np.array(changes, np.int64).reshape(-1, 9))
    (V / "audit.json").write_text(json.dumps(audit))
    print(
        len(audit),
        len(holds),
        len(edits),
        Counter(v[-1] for v in audit.values()),
        flush=True,
    )


if __name__ == "__main__":
    main()
