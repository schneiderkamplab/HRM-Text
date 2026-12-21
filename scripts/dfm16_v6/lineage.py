"""Reconcile synthetic IDs and serialized replacement fields with the qualified parent."""

import json
import re
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_qualify.build import ROOT, D
from scripts.dfm16_v6.admit import valid_math
from scripts.dfm16_v6.compact import OUT, V5, Q, V, guard, load
from scripts.dfm16_v6.generate import rows


def main():
    new = {r["id"]: r for r in rows(V / "admitted.jsonl")}
    if len(new) != sum(
        json.loads((V / "admission.json").read_text())["cases"].values()
    ):
        raise ValueError("count")
    decisions = [r["id"] for r in rows(V / "decisions.jsonl") if r["reason"] is None]
    if sorted(decisions) != sorted(new):
        raise ValueError("ledger")
    disputed = {r["id"] for r in rows(D / "unresolved.jsonl")}
    disputed_outcomes = Counter()
    parts = json.loads((OUT / "tokens.parts.json").read_text())
    suffix = load(OUT, "tokens.suffix")
    tok = Tokenizer.from_file(
        json.loads((V5 / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )

    def decode(a, b):
        i = a - parts["base_length"]
        if i < 559842 or i + b > len(suffix):
            raise ValueError("address")
        return tok.decode(suffix[i : i + b].tolist(), skip_special_tokens=False)

    held = (load(D, "policy") != 0) | (load(Q, "withdraw") != 0)
    additional = np.zeros(len(held), bool)
    additional[load(V, "strict-drop")] = True
    strict = load(V, "strict-targets")
    overlap = load(V, "overlap")
    languages = Counter()
    stats = Counter()
    for r in rows(ROOT / "conversation-map.jsonl"):
        j, h = r["start"], r["end"]
        k = r["id"]
        stats["original"] += 1
        if h > j + 1 and (
            np.any(held[j:h] != held[j]) or np.any(additional[j:h] != additional[j])
        ):
            raise ValueError("partial")
        if k in disputed:
            disputed_outcomes[new[k]["kind"] if k in new else "held"] += 1
        if k in new:
            edit = new.pop(k)
            if (
                not held[j]
                or strict[j]
                or overlap[j]
                or (j, h, r["language"])
                != (edit["start"], edit["end"], edit["language"])
            ):
                raise ValueError("membership")
            a, b, x, y = edit["fields"]
            if (
                decode(a, b)
                != "<bos><|turn>user\n" + edit["prompt"] + "<turn|>\n<|turn>model\n"
                or decode(x, y) != edit["answer"] + "<turn|>\n"
            ):
                raise ValueError("encoding")
            if edit["kind"] == "math" and not valid_math(
                edit["prompt"], edit["answer"]
            ):
                raise ValueError("arithmetic")
            if edit["kind"] == "retrieval":
                text = edit["prompt"].split("\n\n")[1]
                if [
                    s for s in re.split(r"(?<=\.) ", text) if edit["word"] in s.split()
                ] != [edit["answer"]]:
                    raise ValueError("retrieval")
            stats[edit["kind"]] += 1
        elif held[j]:
            continue
        elif additional[j]:
            stats["additional_holds"] += 1
            continue
        else:
            stats["inherited"] += 1
        languages[r["language"]] += 1
        stats["targets"] += h - j
    if (
        new
        or stats["original"] != 875000
        or len(languages) != 19
        or sum(disputed_outcomes.values()) != 1392
    ):
        raise ValueError("coverage")
    result = {
        "by_language": languages,
        "counts": stats,
        "previous_disputes": disputed_outcomes,
        "conversations": sum(languages.values()),
    }
    print(result, flush=True)
    (V / "lineage.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    guard()
    main()
