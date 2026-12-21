"""Reconcile all synthetic assistant targets with complete pinned conversations."""

import gzip
import hashlib
import json
import re
import unicodedata
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_pairs.index import BASE, ROOT
from scripts.dfm16_pairs.synthetic import SYN


def norm(s):
    return " ".join(unicodedata.normalize("NFC", s).split())


def link():
    arrays = np.load(ROOT / "targets.npy", "r")
    tokens = np.load(BASE / "tokens.npy", "r")
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    seen = {}
    totals = {}
    with (
        (ROOT / "conversation-map.jsonl").open("w") as f,
        (ROOT / "alignment-review.jsonl").open("w") as errors,
    ):
        for shard in json.loads((ROOT / "shards.json").read_text()):
            if "multilingual-synthetic" not in shard["name"]:
                continue
            key, task = shard["name"].split("__train-")
            lang = key.split("-")[-1]
            task = task.removesuffix(".jsonl.gz")
            meta = json.loads((SYN / f"{lang}.{task}.json").read_text())
            counts = Counter()
            start = shard["left"]
            with (
                gzip.open(meta["train"]) as data,
                gzip.open(meta["metadata"]) as provenance,
            ):
                for index, (line, evidence) in enumerate(
                    zip(data, provenance, strict=True)
                ):
                    r = json.loads(line)
                    messages = r["messages"]
                    flags = set()
                    calls = [m for m in messages if m["role"] == "assistant"]
                    end = start + len(calls)
                    if not calls or end > shard["right"]:
                        raise ValueError(r["id"])
                    for rec, m in zip(arrays[start:end], calls, strict=True):
                        x, y = int(rec["x"]), int(rec["y"])
                        answer = tok.decode(
                            tokens[x : x + y].tolist(), skip_special_tokens=False
                        )
                        if m.get("tool_calls"):
                            matched = all(
                                ("call:" + call["function"]["name"] + "{") in answer
                                for call in m["tool_calls"]
                            )
                        else:
                            matched = norm(m["content"]) == norm(
                                answer.removesuffix("<turn|>\n")
                            )
                        if not matched:
                            flags.add("check_alignment")
                            print(
                                json.dumps(
                                    {
                                        "id": r["id"],
                                        "index": index,
                                        "lang": lang,
                                        "task": task,
                                        "expected": str(m)[:250],
                                        "actual": answer[:250],
                                    },
                                    ensure_ascii=False,
                                ),
                                file=errors,
                            )
                    content = json.dumps(
                        [messages, r["tools"]], ensure_ascii=False, sort_keys=True
                    )
                    digest = hashlib.sha256(content.encode()).digest()
                    first = seen.setdefault(digest, r["id"])
                    if first != r["id"]:
                        flags.add("exact_duplicate")
                    if "\ue001number\ue001" in content:
                        flags.add("number_placeholder")
                    if "\ufffd" in content:
                        flags.add("damaged_unicode")
                    if task == "math-code":
                        ev = json.loads(evidence)
                        if ev["id"] != r["id"]:
                            raise ValueError(r["id"])
                        ref = ev["provenance"].get("reference") or {}
                        if type(ref.get("answer")) is int:
                            box = re.findall(
                                r"\\boxed\{(-?\d+)\}", calls[-1]["content"]
                            )
                            counts["math"] += 1
                            if not box:
                                flags.add("unparsed_answer")
                            elif int(box[-1]) != ref["answer"]:
                                flags.add("answer_mismatch")
                    counts.update(flags)
                    counts["conversations"] += 1
                    counts["targets"] += len(calls)
                    print(
                        json.dumps(
                            {
                                "id": r["id"],
                                "language": lang,
                                "task": task,
                                "index": index,
                                "start": start,
                                "end": end,
                                "flags": sorted(flags),
                                "first": first if first != r["id"] else None,
                            }
                        ),
                        file=f,
                    )
                    start = end
            if start != shard["right"]:
                raise ValueError(shard)
            totals[lang + "/" + task] = counts
            print(lang, task, counts, flush=True)
    (ROOT / "alignment.json").write_text(json.dumps(totals, indent=2))


if __name__ == "__main__":
    link()
