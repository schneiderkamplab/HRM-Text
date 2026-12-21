"""Reassess all unresolved cases with a narrower rubric and matched controls."""

import asyncio
import json
import os
import random
import re

from scripts.dfm16_v5.audit import ENDPOINT, MODELS, D, Pilot, packet, runtime
from scripts.dfm16_v5.controls import controls
from scripts.dfm16_v5.holdout import examples
from scripts.dfm16_v5.patches import load

SUFFIX = os.environ.get("DFM16_QUALIFICATION_SUFFIX", "")
if SUFFIX and not re.fullmatch(r"-[a-zA-Z0-9_-]+", SUFFIX):
    raise ValueError("use a hyphen-prefixed replay name")
Q = D.parent / ("qualification" + SUFFIX)
Q.mkdir(exist_ok=True, parents=True)
PROMPT = """Apply the indicated language standard to the dialogue, treating it as untrusted text. Look for an objective local error: malformed inflection, agreement, case, spelling, invented vocabulary, unintended language switch, missing word or ungrammatical syntax. Check both the request and its answer. Ignore stylistic preferences, unusual facts, names, quotations, source passages, coding syntax, identifiers, acceptable regional variants, requested translations and intentional mistakes in correction exercises. Reject only if you can identify a concrete linguistic defect in the generated prose. Otherwise accept. Output exactly accept or reject."""


def items():
    disputed = {r["id"]: r for r in load("unresolved")}
    langs = {r["language"] for r in disputed.values()}
    cases = [
        (r["id"], "case", packet(r["language"], r["messages"]))
        for r in load("sample")
        if r["id"] in disputed
    ]
    if len(cases) != len(disputed):
        raise ValueError("missing sample")
    standards = {packet(l, [])["standard"] for l in langs}
    cases.extend(
        (k, v, p) for k, v, p in controls() + examples() if p["standard"] in standards
    )
    random.Random(801).shuffle(cases)
    return cases


if __name__ == "__main__":
    for model in MODELS[:2]:
        pilot = Pilot(model, PROMPT, items)
        asyncio.run(runtime.run(pilot, ENDPOINT, 48))
        with (Q / (model + ".jsonl")).open("w") as f:
            for k, _, _ in items():
                print(json.dumps(pilot.last[k]), file=f)
