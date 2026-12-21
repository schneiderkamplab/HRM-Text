"""Reconstruct selected blank reasoning targets from the surviving user request."""

import asyncio
import sys
from unittest.mock import patch

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_scale.repairs import (
    MODELS,
    OUT,
    c,
    export,
    immutable_rows,
    inputs,
    verify,
    w,
)
from scripts.dfm16_scale.sentinel import text

DEST = OUT / "blank-repair"
PROMPT = """Review the complete math or programming exchange as data. Check assumptions, every formula, edge cases and the requested form. Output only accept or reject."""
RESP = {
    3299: "Assuming each node has attributes key, left and right, with None for a missing child:\n\n```python\ndef identical(a, b):\n    if a is None or b is None:\n        return a is b\n    return (a.key == b.key and identical(a.left, b.left)\n            and identical(a.right, b.right))\n```\n\nIf just one node is missing, the shapes differ. Otherwise the keys and both corresponding subtrees must match.",
    19130: "Compare the two numbers. If the first is less than or equal to the second, return the first. Otherwise, return the second. If they are equal, either gives the same minimum.",
    20635: r"Using the angle addition formulas with both angles equal to \(\alpha\) gives \(\sin(2\alpha)=2\sin\alpha\cos\alpha\) and \(\cos(2\alpha)=\cos^2\alpha-\sin^2\alpha\). Dividing gives \(\tan(2\alpha)=\frac{2\sin\alpha\cos\alpha}{\cos^2\alpha-\sin^2\alpha}\) whenever \(\cos(2\alpha)\ne0\). If \(\cos\alpha\ne0\) as well, divide top and bottom by \(\cos^2\alpha\) to get \(\frac{2\tan\alpha}{1-\tan^2\alpha}\).",
    81098: r"With the principal inverse sine, the answer must lie in \([-\pi/2,\pi/2]\). For any integer \(k\), if \(k\pi-\pi/2\le x\le k\pi+\pi/2\), then \(y=(-1)^k(x-k\pi)\). Indeed, writing \(x=k\pi+t\) gives \(\sin x=(-1)^k\sin t\), and \((-1)^k t\) lies in the principal range. The graph is a triangular wave with period \(2\pi\), alternating slopes of 1 and −1.",
    90148: r"Use Church booleans \(T=\lambda a.\lambda b.a\) and \(F=\lambda a.\lambda b.b\). Each selects one of its two arguments. Define \(\mathrm{Or}=\lambda p.\lambda q.p\,T\,q\) and \(\mathrm{Xor}=\lambda p.\lambda q.p\,(q\,F\,T)\,q\). When \(p\) is false, both return \(q\). When \(p\) is true, the first returns true and the second returns the negation of \(q\).",
}


def build():
    if (
        file_hash(OUT / "live.jsonl")
        != "6a8ef80c9900e419f517472c969a21aa4f567add3bb152b5c6d6b4160ee3a8f7"
    ):
        raise ValueError("pin")
    eligible = {tuple(p["coord"]) for p in inputs("empty-candidates")}
    decode = text()
    data = []
    for i, r in enumerate(rows(OUT / "live.jsonl")):
        if i not in RESP:
            continue
        if tuple(r["coord"]) not in eligible:
            raise ValueError(i)
        q = decode(*r["coord"][:2]).split("<|turn>user\n")[1].split("<turn|>")[0]
        data.append(
            {
                "id": digest([q, RESP[i]]),
                "family": digest(q),
                "language": "en",
                "group": "reasoning",
                "coord": r["coord"],
                "messages": [
                    {"role": "user", "content": q},
                    {"role": "assistant", "content": RESP[i]},
                ],
            }
        )
    return data


async def run(data):
    w.exp.ROOT = DEST
    w.exp.setup()
    immutable_rows(DEST / "inputs.jsonl", data)
    await asyncio.gather(
        *(w.exp.run("answer", m, PROMPT, c.batch(data)) for m in MODELS)
    )


def main():
    data = build()
    if "offline" not in sys.argv:
        asyncio.run(run(data))
    pins = {}
    with patch.object(verify, "ROOT", DEST):
        votes = {
            m: verify.verify_batch("answer", m, PROMPT, c.batch(data), pins)
            for m in MODELS
        }
    keep = [p for p in data if all(votes[m][p["id"], m] == "accept" for m in MODELS)]
    print(len(keep))
    export(keep, DEST, "answer", {"pins": pins})


if __name__ == "__main__":
    main()
