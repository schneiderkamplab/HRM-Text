"""Match held legacy turns to canonical source prefixes and sampled v11 keys."""

import hashlib
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from scripts.dfm16_v7.census import LOG
from scripts.dfm16_v11.screen import LEGACY, OUT, V8, S, V, load, original, rows
from scripts.dfm16_v11.screen import Q as P
from scripts.repair_dolci_tool_use import repaired_dolci_row

Q = P.parent / "v12"


def signatures(record):
    h = hashlib.sha256()
    for message in [record["tools"], *record["messages"]]:
        h.update(
            json.dumps(
                message, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode()
            + b"\n"
        )
        if isinstance(message, dict) and message.get("role") == "assistant":
            yield h.digest()


def index(i):
    src = Path(S[i]["path"])
    turns = load(V if i < 5550 else Q, f"turns-{i}")
    for short, name in [("a", "inst_len"), ("b", "resp_len")]:
        if not np.array_equal(turns[short], load(src, name)):
            raise ValueError((i, name))
    resp = load(src, "resp_start")
    ids = targets[targets[:, 1] == i]
    ordinal = resp.searchsorted(ids[:, 2] - S[i]["start"])
    if not np.array_equal(resp[ordinal], ids[:, 2] - S[i]["start"]):
        raise ValueError("offset")
    mapping = dict(zip(ordinal.tolist(), ids[:, 0].tolist(), strict=True))
    lookup = {(int(t["row"]), int(t["turn"])): u for u, t in enumerate(turns)}
    if len(lookup) != len(turns):
        raise ValueError("duplicated ordinal")
    records = []
    for row, r in enumerate(rows(original(i))):
        if r["source_id"] not in wanted:
            continue
        js = [n for n, m in enumerate(r["messages"]) if m["role"] == "assistant"]
        for n, (j, h) in enumerate(zip(js, signatures(r), strict=True)):
            u = lookup.get((row, j))
            k = mapping.get(u)
            status = (
                "not_tokenized"
                if u is None
                else "not_drawn"
                if k is None
                else "held"
                if k in held
                else "edited"
                if k in edits
                else "sampled"
            )
            if status == "sampled":
                a, b, x, y = keys[k]
                t = turns[u]
                if (b, y) != (t["a"], t["b"]):
                    status = "clipped"
                elif (
                    hashlib.blake2b(
                        base[a : a + b].tobytes() + base[x : x + y].tobytes(),
                        digest_size=16,
                    ).digest()
                    != t["hash"].tobytes()
                ):
                    raise ValueError(("span", k))
            records.append((r["source_id"], n, h, i, row, j, u, k, status))
    return records


def legacy(job):
    i, g, off = job
    group = pq.ParquetFile(original(i)).read_row_group(g, columns=["id", "messages"])
    out = []
    for z in range(len(group)):
        row = off + z
        if row not in groups[i]:
            continue
        r = group.slice(z, 1).to_pylist()[0]
        if len(groups[i][row]) == 0:
            continue
        repaired, reason = repaired_dolci_row(r)
        sig = list(signatures(repaired)) if repaired else []
        order = [n for n, m in enumerate(r["messages"]) if m["role"] == "assistant"]
        for j, k, u in groups[i][row]:
            n = order.index(j)
            candidates = refs.get((r["id"], n), [])
            exact = [v for v in candidates if n < len(sig) and v[0] == sig[n]]
            if not repaired:
                status = reason
            elif not exact:
                status = "different" if candidates else "missing_turn"
            else:
                status = min(
                    (v[-1] for v in exact),
                    key=[
                        "sampled",
                        "edited",
                        "clipped",
                        "held",
                        "not_drawn",
                        "not_tokenized",
                    ].index,
                )
            out.append([i, row, j, k, u, n, status, [list(v[1:]) for v in exact]])
    return out


if __name__ == "__main__":
    from scripts.dfm16_v7 import structured

    Q.mkdir(exist_ok=True)
    structured.V = Q
    missing = [i for i in (5550, 5551) if not (Q / f"turns-{i}.npy").exists()]
    if missing:
        structured.run(missing)
    groups = defaultdict(lambda: defaultdict(list))
    for (i, row, j, k, u), reason in rows(P / "screen.jsonl"):
        if reason == "repaired_source_id":
            groups[i][row].append((j, k, u))
    wanted = set()
    for i, rs in groups.items():
        ids = pq.read_table(original(i), columns=["id"])["id"].to_pylist()
        wanted.update(ids[r] for r in rs)
    targets = load(V, "targets")
    keys = load(LOG / "eligibility", "keys")
    base = load(OUT, "tokens.base")
    held = set(load(P, "holds")["k"].tolist())
    edits = set(load(P, "changes")[:, 0].tolist())
    refs = defaultdict(list)
    with ProcessPoolExecutor(8) as pool:
        for records in pool.map(index, range(5544, 5552)):
            for source, n, *entry in records:
                refs[source, n].append(entry)
    print("indexed", len(refs), len(wanted), flush=True)
    jobs = [
        (i, g, off)
        for i, start, g, off in json.loads((V8 / "jobs.json").read_text())
        if i in LEGACY
    ]
    counts = Counter()
    with ProcessPoolExecutor(24) as pool, (Q / "matches.jsonl").open("w") as out:
        for part in pool.map(legacy, jobs):
            for entry in part:
                counts[entry[6]] += 1
                print(json.dumps(entry), file=out)
    print(counts, flush=True)
    if sum(counts.values()) != 343478:
        raise ValueError("coverage")
    (Q / "matches.json").write_text(json.dumps(counts, indent=2))
