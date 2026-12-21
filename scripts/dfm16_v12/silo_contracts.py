"""Find embedded multiple-choice answers and additional explicit label contracts."""

import csv
import re
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.residual_positions import FIELDS
from scripts.dfm16_v12.silo_boxed import CONTRACTS
from scripts.dfm16_v12.silo_labels import BASE, OUT, STAGE, TOKENIZER, bounds, load
from scripts.dfm16_v12.ultra_format import REQUEST

PLAIN = "Vastauksesi viimeisen rivin tulee olla seuraavassa muodossa: 'Answer: A/B/C/D'"
HEADER = PLAIN.split("A/B/C/D")[0]
EMBEDDED = re.compile(
    r"(?:^|\n)\s*(?:Answer|Vastaus):\s*(?:\\boxed\{([A-Z])\}|([A-Z]))\s*$"
)


def classify(prompt, answer):
    if prompt.count("<|turn>user") != 1:
        return None
    request = prompt.split("<|turn>user", 1)[1].split("<turn|>", 1)[0].strip()
    visible = answer.rsplit("<channel|>", 1)[-1].removesuffix("<turn|>\n").strip()
    last = visible.split("\n")[-1].strip()
    if HEADER in request:
        leaked = EMBEDDED.search(request)
        if leaked:
            target = EMBEDDED.search(visible)
            if not target:
                return "embedded_unknown"
            return (
                "embedded_same"
                if next(filter(None, leaked.groups()))
                == next(filter(None, target.groups()))
                else "embedded_conflict"
            )
        if HEADER + "A/B/" in request:
            if re.fullmatch(r"Vastaus: [A-Z]", last):
                return "plain_translated"
            if re.fullmatch(r"Answer: [A-Z]", last):
                return "plain_literal"
            return "plain_inspect"
        if CONTRACTS[0][1] in request:
            return "boxed_no_leak"
        if re.fullmatch(r"Vastaus: \\boxed\{[A-Z]\}", last):
            return "other_boxed_translated"
        return "other_inspect"
    if request.endswith(REQUEST) and CONTRACTS[1][1] not in request:
        if last.startswith(
            (
                r"Lopullinen vastaus: \boxed{",
                r"Loppuvastaus: \boxed{",
                r"Lopputulos: \boxed{",
            )
        ) and last.endswith("}"):
            return "mixed_translated"
        return (
            "mixed_literal"
            if last.startswith(r"Final Answer: \boxed{")
            else "mixed_inspect"
        )
    return None


def main():
    tok = Tokenizer.from_file(str(TOKENIZER))
    data = load(BASE, "tokens.base")

    def encode(s):
        return tok.encode(s, add_special_tokens=False).ids

    def decode(a, b):
        return tok.decode(data[a : a + b].tolist(), skip_special_tokens=False)

    patterns = [encode("Answer:"), encode(" Answer:")]
    cache = {}
    ledger = []
    for repo, (lo, hi) in bounds(STAGE, Coordinates(BASE / "removal-intervals.npy")):
        lo, hi = int(lo), int(hi)
        hits = []
        for i in range(lo - 4097, hi, 8000000):
            for pattern in patterns:
                match = i + np.flatnonzero(data[i : min(i + 8000000, hi)] == pattern[0])
                for offset, token in enumerate(pattern[1:], 1):
                    match = match[data[match + offset] == token]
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
                    prompt = decode(aa, bb)
                    if any(s in prompt for s in (HEADER, REQUEST)):
                        status = classify(prompt, decode(xx, yy))
                        if status:
                            cache[key] = status
                if key in cache:
                    ledger.append(
                        {
                            "coord": list(key),
                            "epoch": e,
                            "index": int(j),
                            "repo": repo,
                            "status": cache[key],
                        }
                    )
                    counts[cache[key]] += 1
            if reference is not None and seen != reference:
                raise ValueError("rotation")
            reference = seen
            print(e, counts, flush=True)
    if not cache:
        raise ValueError("empty")
    immutable_rows(OUT / "silo-contracts-02.jsonl", ledger)
    immutable(
        OUT / "silo-contracts-02.json",
        {"training_ready": False, "counts_per_epoch": Counter(cache.values())},
    )


if __name__ == "__main__":
    main()
