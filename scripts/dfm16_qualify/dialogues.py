"""Reconcile serialized tool names, keys, values and schemas without executing any call."""

import gzip
import json
import re
from collections import Counter

import numpy as np
from jsonschema import Draft7Validator
from tokenizers import Tokenizer

from scripts.dfm16_qualify.build import DEST, ROOT, D, Q
from scripts.dfm16_v5.audit import SYN
from scripts.dfm16_v5.patches import read
from split_tokens import SplitTokens


def render(value):
    if isinstance(value, str):
        return '<|"|>' + value + '<|"|>'
    if isinstance(value, dict):
        return (
            "{"
            + ",".join(
                k + ":" + render(v)
                for k, v in sorted(value.items(), key=lambda x: x[0].lower())
            )
            + "}"
        )
    if isinstance(value, list):
        return "[" + ",".join(map(render, value)) + "]"
    return json.dumps(value, ensure_ascii=False)


def main():
    tok = Tokenizer.from_file(
        json.loads((DEST / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    tokens = SplitTokens(DEST)
    edits = json.loads((DEST / "edits.json").read_text())
    records = np.load(ROOT / "targets.npy", "r")
    policy = np.load(D / "policy.npy", "r")
    mapping = {
        r["id"]: r for r in read("conversation-map") if r["task"] == "tool-dialogue"
    }
    stats = Counter()
    with (Q / "dialogues.jsonl").open("w") as f:
        for path in sorted(SYN.glob("*.tool-dialogue.json")):
            with gzip.open(json.loads(path.read_text())["train"]) as stream:
                for r in map(json.loads, stream):
                    item = mapping.pop(r["id"])
                    stats["dialogues"] += 1
                    errors = set()
                    schemas = {
                        t["function"]["name"]: t["function"]["parameters"]
                        for t in r["tools"]
                    }
                    calls = [m for m in r["messages"] if m["role"] == "assistant"]
                    for i, m in zip(
                        range(item["start"], item["end"]), calls, strict=True
                    ):
                        if not m.get("tool_calls"):
                            continue
                        rec = records[i]
                        edit = edits.get(str(i), {})
                        x = int(edit.get("resp_start", rec["x"]))
                        y = int(edit.get("resp_len", rec["y"]))
                        answer = tok.decode(
                            tokens[x : x + y].tolist(), skip_special_tokens=False
                        )
                        expected = []
                        for c in m["tool_calls"]:
                            stats["calls"] += 1
                            fn = c["function"]
                            name, args = fn["name"], fn["arguments"]
                            if (
                                name not in schemas
                                or not Draft7Validator(schemas[name]).is_valid(args)
                                or set(args) - schemas[name]["properties"].keys()
                            ):
                                errors.add("schema")
                            expected.append("call:" + name + render(args))
                        if (
                            re.findall(
                                r"<\|tool_call>(.*?)<tool_call\|>", answer, re.DOTALL
                            )
                            != expected
                        ):
                            errors.add("serialization")
                    if errors:
                        live = not bool(policy[item["start"]])
                        stats.update(("live_" if live else "held_") + k for k in errors)
                        print(
                            json.dumps(
                                dict(**item, reasons=sorted(errors), was_live=live)
                            ),
                            file=f,
                        )
    if mapping or stats["dialogues"] != 50000:
        raise ValueError(stats)
    print(stats)
    (Q / "dialogues.json").write_text(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
