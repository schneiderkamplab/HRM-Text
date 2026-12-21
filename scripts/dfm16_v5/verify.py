"""Read the completed candidate independently of its writer and reconcile every edit."""

import hashlib
import json
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_pairs.pairs import by_language
from scripts.dfm16_v5.audit import read
from scripts.dfm16_v5.build import DEST, FIELDS, PARENT, ROOT, V4, D, SplitTokens
from scripts.dfm16_v5.patches import load
from scripts.dfm16_v5.repair import canonical


def verify():
    m = np.load(D / "policy.npy", "r")
    old = np.load(ROOT / "policy.npy", "r")
    a = np.load(ROOT / "targets.npy", "r")
    z = np.load(ROOT / "features.npy", "r")
    peers = np.load(ROOT / "peers.npy", "r")
    meta = json.loads((DEST / "metadata.json").read_text())
    if (
        meta["training_ready"]
        or not meta["qualification_required"]
        or hashlib.sha256(m).hexdigest() != meta["review_policy_sha256"]
    ):
        raise ValueError("metadata")
    if set(np.flatnonzero((old != 0) & (m == 0))) != {480741, int(peers[480741])}:
        raise ValueError("unexpected reinstatement")
    if not (DEST / "tokens.base.npy").samefile(V4 / "tokens.npy"):
        raise ValueError("wrong backing")
    tokens = SplitTokens(DEST)
    tok = Tokenizer.from_file(meta["tokenizer_info"]["tokenizer_path"])
    label_counts = Counter()
    for lang, shards in by_language().items():
        totals = Counter()
        for family, s in shards:
            sl = slice(s["left"], s["right"])
            ids = s["left"] + np.flatnonzero(m[sl] == 0)
            if np.any(peers[ids] < 0) or np.any(m[peers[ids]]):
                raise ValueError(lang)
            totals[family] += (
                np.bincount(z["label"][ids], minlength=3)[0]
                - np.bincount(z["label"][ids], minlength=3)[1]
            )
            for k, n in enumerate(np.bincount(z["label"][ids], minlength=3)):
                label_counts[k] += int(n)
        if any(totals.values()):
            raise ValueError(lang)
    if label_counts[0] != label_counts[1] or label_counts[2] != 2 * label_counts[0]:
        raise ValueError("label totals")
    ledger = {r["id"]: r for r in load("ledger")}
    synthetic = Counter()
    repaired = {}
    language_edits = set()
    brackets = set()
    for r in read("conversation-map"):
        s, h = r["start"], r["end"]
        if h > s + 1 and not np.all(m[s:h] == m[s]):
            raise ValueError("partial conversation")
        change = ledger.get(r["id"])
        if change:
            if change["after"] != m[s] or change["before"] != old[s]:
                raise ValueError(r["id"])
            if change["repaired"]:
                language_edits.update(range(s, h))
            if change["formatted"]:
                brackets.add(s)
            if change["repaired"] or change["formatted"]:
                repaired[r["id"]] = range(s, h)
        elif old[s] != m[s]:
            raise ValueError("unlogged")
        if not m[s]:
            synthetic["retained"] += 1
            synthetic["targets"] += h - s
            if r["language"] == "fo":
                raise ValueError("prior quarantine")
    if any(
        not m[int(k)] if k.isdigit() else not ledger[k]["after"] and k not in repaired
        for k in (
            json.loads(line)["id"]
            for line in (D.parent / "validation/retained-risks.jsonl").open()
        )
    ):
        raise ValueError("untreated known risk")
    all_rows = np.array(sorted(i for indices in repaired.values() for i in indices))
    receipts = []
    for epoch in range(3):
        path = DEST / f"epoch_{epoch}"
        arrays = [np.load(path / (key + ".npy"), "r") for key in FIELDS]
        mapping = np.load(ROOT / f"epoch-{epoch}.npy", "r")
        excluded = np.load(path / "excluded_parent_rows.npy", "r")
        size = len(np.load(PARENT / path.name / "resp_start.npy", "r"))
        if len(arrays[0]) + len(excluded) != size:
            raise ValueError("count")
        live = np.ones(size, dtype=bool)
        live[excluded] = False
        if not np.array_equal((mapping >= 0) & live[mapping], m == 0):
            raise ValueError("membership")
        pos = mapping[all_rows]
        positions = pos - excluded.searchsorted(pos)
        suffix_spans = []
        for i, j in zip(all_rows, positions, strict=True):
            for l, b, start, length in [
                ("a", "b", arrays[0], arrays[1]),
                ("x", "y", arrays[2], arrays[3]),
            ]:
                left, n = int(a[i][l]), int(a[i][b])
                new, n2 = int(start[j]), int(length[j])
                before = tok.decode(
                    tokens.base[left : left + n].tolist(), skip_special_tokens=False
                )
                after = tok.decode(
                    tokens[new : new + n2].tolist(), skip_special_tokens=False
                )
                expected = canonical(before) if i in language_edits else before
                if i in brackets and l == "a":
                    if (
                        expected.count("]") != 1
                        or "[" in expected
                        or "}]<turn|>" not in expected.rstrip()
                        and "}]<turn|>" not in "".join(expected.split())
                    ):
                        raise ValueError("format marker")
                    expected = expected.replace("]", "")
                if after != expected:
                    raise ValueError((epoch, i, l))
                if new >= len(tokens.base):
                    suffix_spans.append((new, new + n2))
        cursor = len(tokens.base)
        for start, end in sorted(suffix_spans):
            if start != cursor:
                raise ValueError("patch overlap or gap")
            cursor = end
        if cursor != len(tokens.base) + len(tokens.suffix):
            raise ValueError("unused patch")
        if sum(
            np.count_nonzero(v >= len(tokens.base)) for v in [arrays[0], arrays[2]]
        ) != len(suffix_spans):
            raise ValueError("unexpected patch")
        receipt = json.loads((path / "review.json").read_text())
        if (
            int(arrays[1].sum() + arrays[3].sum()) != receipt["tokens"]
            or int(arrays[3].sum()) != receipt["response_tokens"]
        ):
            raise ValueError(epoch)
        receipts.append(receipt)
        print(epoch, receipt, flush=True)
    (D / "verified.json").write_text(
        json.dumps(
            {
                "dala": dict(label_counts),
                "synthetic": synthetic,
                "repairs": len(repaired),
                "changed_spans": len(suffix_spans),
                "epochs": receipts,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    verify()
