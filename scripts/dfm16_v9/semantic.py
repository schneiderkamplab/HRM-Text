"""Both judges independently review complete native conversations before admission."""

import asyncio
import json
import re

from scripts.dfm16_v9.judge import MODELS, Q, digest, payload, run


def requests(items):
    for i, row, j, status, k, u, p, t, ms, tools in items:
        if re.search(
            r"@|password|api_key|access_token|phone_number",
            json.dumps(ms),
            re.IGNORECASE,
        ):
            continue
        for model in MODELS:
            req = payload({"messages": ms, "tools": tools}, model)
            req["messages"][0]["content"] += (
                " Check that the observations correspond to the individual calls, and all subsequent reasoning and answers use those results correctly. The conversation may end with a new assistant tool call awaiting a result."
            )
            yield [[i, row, j], model, "full", digest(req)], req


def records():
    return [r for r in map(json.loads, (Q / "prepared.jsonl").open()) if r[3] == "ok"]


if __name__ == "__main__":
    asyncio.run(run("semantic", records(), requests))
