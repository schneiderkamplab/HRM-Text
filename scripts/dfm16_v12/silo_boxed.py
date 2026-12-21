"""Inventory explicit English math labels translated into Finnish. Proposals only."""

import csv
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import digest
from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.residual_positions import FIELDS
from scripts.dfm16_v12.silo_labels import BASE, OUT, STAGE, TOKENIZER, bounds, load

CONTRACTS = (
    (
        "mc",
        r"Vastauksesi viimeisen rivin tulee olla seuraavassa muodossa: 'Answer: \boxed{A/B/C/D}'",
        "Vastaus:",
        "Answer:",
    ),
    (
        "final",
        r"Palauta lopullinen vastauksesi muodossa 'Final Answer: \boxed{<answer>}'",
        "Lopullinen vastaus:",
        "Final Answer:",
    ),
)


def propose(prompt, answer, *, alternate=False, expanded=False):
    if prompt.count("<|turn>user") != 1:
        return None
    matches = [c for c in CONTRACTS if c[1] in prompt]
    if len(matches) != 1:
        return None
    task, _, old, new = matches[0]
    visible = answer.rsplit("<channel|>", 1)[-1].removesuffix("<turn|>\n").rstrip()
    line = visible.split("\n")[-1].strip()
    if (
        (alternate or expanded)
        and task == "final"
        and line.startswith("Loppuvastaus: ")
    ):
        old = "Loppuvastaus:"
    if expanded and task == "final" and line.startswith("Lopputulos: "):
        old = "Lopputulos:"
    if line.startswith(new + r" \boxed{"):
        return task, "literal", None
    if (
        not line.startswith(old + r" \boxed{")
        or not line.endswith("}")
        or not answer.endswith("<turn|>\n")
    ):
        return task, "inspect", None
    value = line[len(old + r" \boxed{") : -1]
    if not value or (task == "mc" and value not in ("A", "B", "C", "D")):
        return task, "inspect", None
    before, match, after = answer.rpartition(line)
    if not match or after.strip() != "<turn|>":
        raise ValueError("tail")
    return task, "translated", before + new + line[len(old) :] + after


def main():
    tok = Tokenizer.from_file(str(TOKENIZER))
    data = load(BASE, "tokens.base")

    def encode(s):
        return tok.encode(s, add_special_tokens=False).ids

    def decode(a, b):
        return tok.decode(data[a : a + b].tolist(), skip_special_tokens=False)

    patterns = [encode(r"Answer: \boxed{"), encode(r" Answer: \boxed{")]
    cache = {}
    ledger = []
    for repo, (lo, hi) in bounds(STAGE, Coordinates(BASE / "removal-intervals.npy")):
        lo, hi = int(lo), int(hi)
        hits = []
        for i in range(lo - 4097, hi, 8000000):
            for pattern in patterns:
                match = i + np.flatnonzero(
                    data[i : min(i + 8000000, hi)] == pattern[-2]
                )
                for offset, token in enumerate(reversed(pattern[:-2]), 1):
                    match = match[data[match - offset] == token]
                hits.append(match)
        marks = np.unique(np.concatenate(hits))
        print(repo, len(marks), flush=True)
        reference = None
        for e in range(3):
            folder = BASE / f"epoch_{e}"
            a, b, x, y = [load(folder, k) for k in FIELDS]
            ids = np.flatnonzero((x >= lo) & (x < hi))
            with (folder / "inventory.csv").open() as f:
                expected = sum(
                    int(r["rows"])
                    for r in csv.DictReader(f)
                    if r["response_source"] == repo
                )
            if len(ids) != expected or a[ids].min() < lo - 4097:
                raise ValueError("range")
            start = a[ids]
            ids = ids[marks.searchsorted(start) < marks.searchsorted(start + b[ids])]
            seen = set()
            counts = Counter()
            for j in ids:
                key = tuple(int(v[j]) for v in (a, b, x, y))
                if key in seen:
                    raise ValueError("duplicate")
                seen.add(key)
                if not e:
                    aa, bb, xx, yy = key
                    answer = decode(xx, yy)
                    result = propose(decode(aa, bb), answer)
                    if result:
                        task, status, corrected = result
                        delta = None
                        if corrected:
                            original = encode(answer)
                            new = encode(corrected)
                            if (
                                original != data[xx : xx + yy].tolist()
                                or tok.decode(new, skip_special_tokens=False)
                                != corrected
                                or bb + len(new) > 4096
                            ):
                                status = "encoding_hold"
                            else:
                                delta = len(new) - yy
                        cache[key] = {
                            "task": task,
                            "status": status,
                            "delta": delta,
                            "sha256": digest(corrected) if corrected else None,
                        }
                if key in cache:
                    ledger.append(
                        {"coord": list(key), "epoch": e, "index": int(j), "repo": repo}
                        | cache[key]
                    )
                    counts[cache[key]["task"] + "/" + cache[key]["status"]] += 1
            if reference is not None and seen != reference:
                raise ValueError("rotation")
            reference = seen
            print(e, counts, flush=True)
    if not cache:
        raise ValueError("empty")
    immutable_rows(OUT / "silo-boxed-01.jsonl", ledger)
    immutable(
        OUT / "silo-boxed-01.json",
        {
            "training_ready": False,
            "counts_per_epoch": Counter(
                v["task"] + "/" + v["status"] for v in cache.values()
            ),
            "delta": sum(v["delta"] or 0 for v in cache.values()),
        },
    )


if __name__ == "__main__":
    main()
