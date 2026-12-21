"""Invert compaction and reconcile every retained row, rotation and insertion."""

import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from numba import njit

from scripts.dfm16_qualify.build import FIELDS, RANGES, ROOT, D
from scripts.dfm16_qualify.select import Lookup, by_language
from scripts.dfm16_v6.compact import OUT, V5, Q, V, guard, load, policy
from scripts.dfm16_v6.generate import rows


@njit(nogil=True)
def invert(starts, lengths, cuts, prefix, table):
    original = np.empty_like(starts)
    for i in range(len(starts)):
        left = starts[i]
        j = table[left >> 15]
        while j < len(cuts) and cuts[j] <= left:
            j += 1
        if j < len(cuts) and left + lengths[i] > cuts[j]:
            raise ValueError("straddles removal")
        original[i] = left + prefix[j]
    return original


def inverse(bounds, end=296681000000):
    lo, hi = bounds.T.copy()
    prefix = np.r_[np.uint64(0), (hi - lo).cumsum()]
    cuts = lo - prefix[:-1]
    return (
        cuts,
        prefix,
        cuts.searchsorted(np.arange(0, end, 32768, dtype=np.uint64), "right").astype(
            np.int32
        ),
    )


def indices(n, omit):
    keep = np.ones(n, bool)
    keep[omit] = False
    if n - keep.sum() != len(omit):
        raise ValueError("nonunique")
    return np.flatnonzero(keep).astype(np.int32)


def epoch(e, coords, strict):
    dest = OUT / f"epoch_{e}"
    src = V5 / dest.name
    info = json.loads((dest / "review.json").read_text())
    names = list(FIELDS) + (["category_id"] if not e else [])
    orig = [load(src, k) for k in names]
    actual = [load(dest, k) for k in names]
    n = info["rows"]
    if any(len(x) != n for x in actual):
        raise ValueError("count")
    admitted = {r["start"]: r["fields"] for r in rows(V / "admitted.jsonl")}
    ins = load(dest, "insertions")
    records = load(ROOT, "targets")
    if set(ins[:, 1]) != set(admitted) or len(ins) != len(admitted):
        raise ValueError("insertions")
    fields = np.array([admitted[i] for i in ins[:, 1]], np.uint64)
    if not np.array_equal(np.column_stack([v[ins[:, 0]] for v in actual[:4]]), fields):
        raise ValueError("fields")
    if not e:
        categories = np.array(
            [r["category"] for r in json.loads(RANGES.read_text())["ranges"]]
        )
        if not np.array_equal(
            categories[records["rid"][ins[:, 1]]], actual[4][ins[:, 0]]
        ):
            raise ValueError("category")
    old = indices(len(orig[0]), load(V, f"removed-{e}"))
    new = indices(n, ins[:, 0])
    if len(old) != len(new):
        raise ValueError("parent")
    swaps = load(V, f"swaps-{e}")
    offsets = swaps[:, 0].copy()
    count = 0
    for start in range(0, len(old), 1000000):
        prior = old[start : start + 1000000]
        after = new[start : start + 1000000]
        l, h = offsets.searchsorted(np.array([prior[0], prior[-1] + 1], dtype=np.int32))
        block = swaps[l:h]
        pos = prior.searchsorted(block[:, 0])
        if not np.array_equal(prior[pos], block[:, 0]):
            raise ValueError("swap ordinal")
        before = records[block[:, 1]]
        changed = records[block[:, 2]]
        count += len(block)
        for j, key in enumerate("abxy"):
            expected = orig[j][prior]
            if not np.array_equal(expected[pos], before[key]):
                raise ValueError("parent identity")
            expected[pos] = changed[key]
            result = actual[j][after]
            if j in (0, 2):
                size = actual[j + 1][after]
                result = invert(result, size, *coords)
                if len(strict.hits(result, size)):
                    raise ValueError("DaLA registry")
            if not np.array_equal(result, expected):
                raise ValueError((e, start, key))
        if not e and not np.array_equal(orig[4][prior], actual[4][after]):
            raise ValueError("routing")
    if count != len(swaps):
        raise ValueError("swaps")
    parts = json.loads((OUT / "tokens.parts.json").read_text())
    limit = parts["base_length"]
    end = limit + parts["suffix_length"]
    edited = []
    for i in range(0, n, 1000000):
        a, b, x, y = [v[i : i + 1000000] for v in actual[:4]]
        if not b.all() or not y.all() or np.any(b + y > 4097):
            raise ValueError("length")
        for s, z in [(a, b), (x, y)]:
            if np.any((s >= end) | (s + z > end) | ((s < limit) & (s + z > limit))):
                raise ValueError("storage")
        edited.append(i + np.flatnonzero((a >= limit) | (x >= limit)))
    idx = np.concatenate(edited)
    if len(idx) != 4744 + len(ins):
        raise ValueError("suffix use")
    np.save(V / f"edited-{e}.npy", idx)
    if (
        int(actual[3].sum()) != info["response_tokens"]
        or int(actual[1].sum()) + info["response_tokens"] != info["tokens"]
    ):
        raise ValueError("tokens")
    print(info, flush=True)
    return dict(**info, edited_rows=len(idx))


def balance():
    policy5 = load(D, "policy")
    base = (policy5 == 0) & (load(Q, "withdraw") == 0)
    base[load(V, "strict-drop")] = False
    peers = load(ROOT, "peers")
    labels = load(ROOT, "features")["label"]
    blocked = load(V, "strict-targets") | load(V, "overlap")
    reports = []
    unique = np.zeros(len(base), bool)
    for e in range(3):
        live = base.copy()
        swaps = load(V, f"swaps-{e}")
        old, new = swaps[:, 1], swaps[:, 2]
        if not live[old].all() or live[new].any() or np.any(policy5[new] != 512):
            raise ValueError("swap eligibility")
        live[old] = False
        live[new] = True
        if (live & blocked).any() or live.sum() != base.sum():
            raise ValueError("exposure")
        families = {}
        for shards in by_language().values():
            for family, s in shards:
                sl = slice(s["left"], s["right"])
                ids = s["left"] + np.flatnonzero(live[sl])
                if np.any(peers[ids] < 0) or not live[peers[ids]].all():
                    raise ValueError(family)
                families.setdefault(family, np.zeros(3, np.int64))[:] += np.bincount(
                    labels[ids], minlength=3
                )
                unique[ids[labels[ids] == 0]] = True
        if len(families) != 73 or any(
            a != b or c != 2 * a or not a for a, b, c in families.values()
        ):
            raise ValueError("balance")
        reports.append({k: v.tolist() for k, v in families.items()})
    if reports[1:] != [reports[0]] * 2:
        raise ValueError("distribution")
    (V / "balance.json").write_text(
        json.dumps(
            {"families": reports[0], "unique_negative": int(unique.sum())}, indent=2
        )
    )
    print(np.sum(list(reports[0].values()), axis=0), unique.sum(), flush=True)


def main():
    coords = inverse(policy())
    strict = Lookup(load(V, "strict"), 296681000000)
    with ThreadPoolExecutor(4) as pool:
        check = pool.submit(balance)
        results = list(pool.map(lambda e: epoch(e, coords, strict), range(3)))
        check.result()
    (V / "verified.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    guard()
    main()
