"""Reconcile blinded verdicts and stage synthetic assignments for further checks."""

import json
import re
import sys
from collections import Counter, defaultdict

from scripts.dfm16_v11 import prepare as prep
from scripts.dfm16_v12 import replay
from scripts.dfm16_v12.bind import Q, judge, requests, rows, variants


def unsupported(ms):
    known = set()
    for m in ms:
        numbers = set(
            re.findall(r"(?<!\w)[+−-]?\d+(?:[.,]\d+)*", str(m.get("content", "")))
        )
        if m["role"] == "assistant":
            if numbers - known:
                return True
        elif m["role"] in ("tool", "user"):
            known.update(numbers)
    return False


def decide(votes, n):
    if len(votes) != 2 * n:
        return "pending", []
    accepted = []
    for i in range(n):
        values = {votes[i, m] for m in judge.MODELS}
        if values == {"accept"}:
            accepted.append(i)
        elif values != {"reject"}:
            return "disputed", []
    if not accepted:
        return "none", []
    if len(accepted) > 1:
        return "multiple", accepted
    return ("original" if accepted == [0] else "reassigned"), accepted


def resolve(snapshot=False):
    if not snapshot:
        replay.init()
    votes = defaultdict(dict)
    for s, m, i, h, v in rows(Q / "assignment-reviews.jsonl"):
        d = votes[tuple(s)]
        if (i, m) in d:
            raise ValueError("duplicate vote")
        d[i, m] = (h, v)
    counts = Counter()
    outcomes = Counter()
    staged = []
    label = "preview" if snapshot else "resolved"
    with (Q / (label + ".jsonl")).open("w") as ledger:
        for r in rows(Q / "bindings.jsonl"):
            if snapshot and not votes:
                break
            key = tuple(r[:3])
            d = votes.pop(key, {})
            if len(d) != 2 * r[10]:
                if snapshot:
                    continue
                raise ValueError("incomplete")
            checked = {}
            for (s, m, i, h), req in requests([(r[:3], r[8], r[9])]):
                if d[i, m][0] != h:
                    raise ValueError("digest")
                checked[i, m] = d[i, m][1]
            reason, accepted = decide(checked, r[10])
            counts[reason] += 1
            status = reason
            if reason == "reassigned":
                status = "manual_binding_review"
            elif len(accepted) == 1:
                perm, ms = list(variants(r[8]))[accepted[0]]
                if unsupported(ms):
                    status = "numeric_review"
                elif not snapshot:
                    if any(
                        prep.digest([ms[: n + 1], r[9]]) in prep.denied
                        for n, m in enumerate(ms)
                        if m["role"] == "assistant"
                    ):
                        status = "prior_rejection"
                    else:
                        p, t = prep.encode(
                            ms, r[9], len(ms) - 1, prep.tok, prep.template
                        )
                        if t != r[7] or p.count(51) != r[6].count(51):
                            raise ValueError("loss boundary")
                        staged.append((r[4], perm))
            outcomes[status] += 1
            print(json.dumps([r[:3], r[4], reason, accepted, status]), file=ledger)
    if votes:
        raise ValueError("orphan review")
    if not snapshot:
        if sum(counts.values()) != json.loads((Q / "bindings.json").read_text())["ok"]:
            raise ValueError("coverage")
        (Q / "proposed-bindings.json").write_text(json.dumps(staged))
    result = {
        "review": counts,
        "after_numeric_screen": outcomes,
        "training_ready": False,
    }
    print(result)
    (Q / (label + ".json")).write_text(json.dumps(result))


if __name__ == "__main__":
    resolve("--snapshot" in sys.argv)
