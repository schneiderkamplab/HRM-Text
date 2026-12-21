"""Generate English-only per-prompt facts once, outside the rollout loop."""
import asyncio
import json
from pathlib import Path
from audit_pipeline.runtime import run
from scripts import calibrate_faroese_reward as audit

ROOT=Path("logs/analysis/faroese-grpo-pilot-v1")
PROMPT="""Decompose the supplied English sentence into its minimal distinct translation obligations. Each line is a short English statement of one meaning the translation must preserve. Retain quantities, participants, polarity, time, modality and whether this is a question, instruction or greeting. For a very short sentence use one obligation. Do not invent facts or add explanations. Output one obligation per line, at most six, with no labels or numbering."""

async def main():
    directory=ROOT/"obligation-generation"
    directory.mkdir(exist_ok=True)
    audit.base.ROOT=directory
    rows=[json.loads(line) for split in ("train","development") for line in (ROOT/(split+"-prompts.jsonl")).read_text().splitlines()]
    jobs=[audit.job(str(row["id"]),"evidence",PROMPT,row["prompt"].split("\n\n",1)[1]) for row in rows]
    import hashlib
    audit.immutable(directory/"inputs.json",jobs)
    digest=hashlib.sha256((directory/"inputs.json").read_bytes()).hexdigest()
    await asyncio.gather(*(run(audit.Adapter(jobs[i::2],8800+i,digest),f"http://127.0.0.1:{8800+i}/v1",16,signals=False) for i in range(2)))
    results=[json.loads(line) for p in directory.glob("results-*.jsonl") for line in p.read_text().splitlines()]
    assert len({r["key"] for r in results})==len(rows)
    facts={r["id"]:[x.strip() for x in (r["value"] or "").splitlines() if x.strip()] for r in results}
    audit.immutable(directory/"candidate-facts.json",facts)
if __name__=="__main__":asyncio.run(main())
