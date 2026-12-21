"""Audit every v10 held prefix blocked by a combined Dolci result."""

import hashlib
import json
import os
import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pyarrow.parquet as pq

from scripts.dfm16_v7.protocol import obj, parse_calls, typed
from scripts.dfm16_v8.recover import ERRORS, LEGACY, original, tools_from_messages
from scripts.dfm16_v9.screen import leaves, repaired
from scripts.dfm16_v10.triage import V8, S, V, load, rows

P = V.parent / "v10-audit"
TAG = os.environ.get("DFM16_V11_REPLAY", "")
if (TAG and not TAG.isalnum()) or V.name != "v7" or V8.name != "v8":
    raise ValueError("tag")
SUFFIX = "_" + TAG if TAG else ""
Q = V.parent / ("v11" + SUFFIX)
OUT = V.parent / ("sampled_dfm16_v11" + SUFFIX)
PARENT = V.parent / "sampled_dfm16_v10"


def writable():
    if (Q / "SHA256SUMS").exists() or (OUT / "metadata.json").exists():
        raise ValueError("frozen")
    Q.mkdir(exist_ok=True)


def anchor(functions, results):
    if len(functions) != len(results) or len(results) < 2:
        return False
    values = [leaves(f["arguments"]) for f in functions]
    outputs = list(map(leaves, results))
    for n, v in enumerate(values):
        unique = v - set().union(*(w for j, w in enumerate(values) if j != n))
        if not unique & outputs[n] or any(
            unique & w for j, w in enumerate(outputs) if j != n
        ):
            return False
    return True


def link(raw, tools, legacy):
    ms = []
    bundles = []
    names = [t["function"]["name"] for t in tools]
    for j, m in enumerate(raw):
        m = dict(m)
        if legacy and m.get("function_calls"):
            calls = parse_calls(m.pop("function_calls"), names)
            if m.get("tool_calls") or not calls:
                raise ValueError("calls")
            m["tool_calls"] = [
                {
                    "type": "function",
                    "id": f"local_{j}_{n}",
                    "function": {"name": name, "arguments": args},
                }
                for n, (name, args) in enumerate(calls)
            ]
        if m["role"] not in ("environment", "tool"):
            ms.append(m)
            continue
        if not ms or not ms[-1].get("tool_calls"):
            raise ValueError("orphan")
        calls = ms[-1]["tool_calls"]
        ids = [c["id"] for c in calls]
        if len(set(ids)) != len(ids) or not all(ids):
            raise ValueError("ids")
        if legacy:
            if m["role"] != "environment" or m.get("tool_call_id"):
                raise ValueError("unexpected_id")
        elif (
            m["role"] != "tool"
            or m.get("tool_call_id") != ids[0]
            or m.get("name") not in (None, "tool", calls[0]["function"]["name"])
        ):
            raise ValueError("id_conflict")
        lines = m["content"].splitlines() if len(ids) > 1 else [m["content"]]
        if len(lines) != len(ids):
            raise ValueError("count")
        results = [json.loads(line, object_pairs_hook=obj) for line in lines]
        if not all(isinstance(y, dict) and y for y in results):
            raise ValueError("shape")
        if len(ids) > 1:
            f = [
                {
                    "name": c["function"]["name"],
                    "arguments": typed(c["function"]["arguments"]),
                }
                for c in calls
            ]
            if not anchor(f, results):
                raise ValueError("ambiguous")
            if len(json.dumps([f, results])) > 4000:
                raise ValueError("length")
            bundles.append([f, results])
        ms.extend(
            {"role": "tool", "tool_call_id": key, "content": line}
            for key, line in zip(ids, lines, strict=True)
        )
    if not bundles:
        raise ValueError("no_bundle")
    if re.search(
        r"@|password|api_key|access_token|phone_number",
        json.dumps([ms, tools]),
        re.IGNORECASE,
    ):
        raise ValueError("screen")
    return ms, bundles


def shard(job):
    i, g, off = job
    legacy = i in LEGACY
    if legacy:
        data = (
            pq.ParquetFile(original(i))
            .read_row_group(g, columns=["id", "messages"])
            .to_pylist()
        )
    else:
        blob = Path(S[i]["path"].replace("/tokenized/", "/training/")).read_bytes()
        if hashlib.sha256(blob).hexdigest() != pins[str(i)]:
            raise ValueError("source changed")
        data = blob.splitlines()
    out = []
    for row, record in enumerate(data, off):
        if row not in groups[i]:
            continue
        r = record if legacy else json.loads(record)
        for k, u, j in groups[i][row]:
            key = [i, row, j, k, u]
            if legacy and r["id"] in existing:
                out.append([key, "repaired_source_id"])
                continue
            if (i, row) in denied or k in rejected:
                out.append([key, "prior_review"])
                continue
            raw = r["messages"][: j + 1]
            try:
                if raw[-1]["role"] != "assistant" or (
                    not legacy
                    and (r["target_message_index"] != j or len(r["messages"]) != j + 1)
                ):
                    raise ValueError("target")
                tools = tools_from_messages(raw) if legacy else r["tools"]
                _, bundles = link(raw, tools, legacy)
                out.append([key, "candidate", raw, tools, bundles])
            except ERRORS as e:
                out.append(
                    [key, str(e)[:32] if type(e) == ValueError else type(e).__name__]
                )
    return out


if __name__ == "__main__":
    writable()
    held = set(load(P, "holds")["k"].tolist())
    groups = defaultdict(lambda: defaultdict(list))
    for k, i, u, row, j, f, r in rows(P / "holds.jsonl"):
        if k in held and (
            (f == "icelandic" and r == "missing_result")
            or (f == "dolci" and r in ("bundle", "later_turn/bundle"))
        ):
            groups[i][row].append((k, u, j))
    denied = {(s[0], s[1]) for s, f, y in rows(V.parent / "v9/candidates.jsonl")}
    denied.difference_update(
        (i, row) for k, i, u, row, j, *_ in load(V.parent / "v9", "recovered").tolist()
    )
    rejected = {
        r[4] for r in rows(P / "prepared.jsonl") if r[3] == "ok" and r[4] in held
    }
    pins = json.loads((V / "is-sources.json").read_text())
    for i in LEGACY:
        if (
            hashlib.sha256(original(i).read_bytes()).hexdigest()
            != json.loads((V / f"trace-{i}.json").read_text())["sha256"]
        ):
            raise ValueError("legacy source changed")
    with ProcessPoolExecutor(8) as pool:
        existing = set().union(*pool.map(repaired, range(5544, 5552)))
    jobs = [
        (i, g, off)
        for i, start, g, off in json.loads((V8 / "jobs.json").read_text())
        if i in LEGACY
    ] + [(i, 0, 0) for i in sorted(groups) if i not in LEGACY]
    counts = defaultdict(Counter)
    with (
        ProcessPoolExecutor(24) as pool,
        (Q / "screen.jsonl").open("w") as ledger,
        (Q / "candidates.jsonl").open("w") as candidates,
    ):
        for records in pool.map(shard, jobs):
            for key, reason, *extra in records:
                counts["dolci" if key[0] in LEGACY else "icelandic"][reason] += 1
                print(json.dumps([key, reason]), file=ledger)
                if extra:
                    print(json.dumps([key, *extra]), file=candidates)
    print(counts)
    if (
        sum(counts["dolci"].values()) != 400290
        or sum(counts["icelandic"].values()) != 331842
    ):
        raise ValueError("coverage")
    (Q / "screen.json").write_text(json.dumps(counts, indent=2))
