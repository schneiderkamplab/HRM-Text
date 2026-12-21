"""Recover interrupted inherited diagnostics from locked journals by model."""

import argparse
import asyncio

from audit_pipeline.runtime import EndpointUnavailable
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_v12 import inherited, residual_review
from scripts.dfm16_v12.audit_results import MODELS, OUT, report
from scripts.dfm16_v12.quality_streams import Service, judge


async def resume(name, model):
    path = OUT / (("" if name == "residual" else name + "-") + model + ".jsonl")
    while not path.exists():
        cpu = judge.Offload("probe")
        probe = Service(model, cpu)
        try:
            await probe.ready()
        finally:
            for client in probe.clients:
                await client.client.aclose()
            cpu.close()
        try:
            if name == "residual":
                await residual_review.review(model)
            else:
                await inherited.run(model, [name])
        except EndpointUnavailable:
            print(model, name, "interrupted", flush=True)
            await asyncio.sleep(60)
            continue
        if not path.exists():
            raise ValueError("review did not finalize")


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=("dala", "rotated", "residual"))
    name = parser.parse_args().name
    judges.OUT = OUT / "journal"
    await asyncio.gather(*(resume(name, m) for m in MODELS))
    if name == "residual":
        report(OUT, ["held", "fresh"], "")
    else:
        report(OUT, [name], name + "-")


if __name__ == "__main__":
    asyncio.run(main())
