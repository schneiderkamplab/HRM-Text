"""Reassess supervision in the original order, including all earlier turns."""

import asyncio

from scripts.dfm16_v9 import judge
from scripts.dfm16_v12 import campaign
from scripts.dfm16_v12.pool import Q


def requests(items):
    for source, ms, tools in items:
        for model in judge.MODELS:
            req = judge.payload({"tools": tools, "messages": ms}, model)
            req["messages"][0]["content"] += (
                " Evaluate this synthetic example as given. Follow the actual tool descriptions, arguments and ID bindings. "
                "Check every dependent claim, entity, number, unit and action against earlier evidence. Recompute arithmetic. "
                "Reject incorrect attributions, ungrounded claims, malformed calls, poor language or missing requested details. "
                "Results need not echo identifiers. Multiple possible assignments are fine if the given one works. "
                "A final assistant tool call may await its result. Do not require a final prose answer at that stage."
            )
            yield [source, model, "quality", judge.digest(req)], req


if __name__ == "__main__":
    campaign.Q = Q
    campaign.journal = Q / "reviews.jsonl"
    campaign.requests = requests
    asyncio.run(campaign.run())
