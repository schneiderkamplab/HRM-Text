---
type: Runbook
title: DFM16 v8 recovery of tool supervision
description: Source evidence, exclusions and reproducible recovery of complete Gemma turns from the v7 quarantine.
tags: [dfm16, gemma4, tool-calling, data-quality]
status: draft
last_updated: 2026-12-14
confidence: high
---
# DFM16 v8 recovery of tool supervision

On December 14 the [v8 candidate](../../data/dfm16/quality-revision/sampled_dfm16_v8/metadata.json) superseded the blanket [v7 conversation holds](dfm16-v7.md) for verified prefixes. Historical samples remain unchanged. This revision only admits identities previously drawn under [v6](dfm16-v6.md) and then held in v7. It inherits the DFM15-decontaminated floor, v6 physical cuts, stricter sample exclusions, agreement caps and DaLA rotations. Keep this candidate local and training gated.

| Source | Held in v7 | Recovered | Re-encoded | Still held |
|---|---:|---:|---:|---:|
| Original Dolci | 1,076,997 | 625,900 | 621,534 | 451,097 |
| Nemotron interactive and search | 449,628 | 355,489 | 0 | 94,139 |
| Icelandic Dolci | 435,608 | 74,231 | 73,823 | 361,377 |
| Other | 15,621 | 0 | 0 | 15,621 |
| **Total** | **1,977,854** | **1,055,620** | **695,357** | **922,234** |

The [integrity report](../../data/dfm16/quality-revision/v8/integrity.json) counts 645,203 restored call targets and 410,417 answers. Of these, 360,263 retained their original token IDs. Reason codes in the remaining holds are inherited from v7 and can describe a defect elsewhere in the conversation. Consult the per-turn ledgers for the recovery decision.

## Admission rules

* [Original Dolci](../../scripts/dfm16_v8/recover.py) permits a local association only for one schema-validated call immediately followed by one environment message containing a nonempty JSON object. The locally derived ID links the two original messages and carries no claim of an upstream ID. A complete call can stand alone at the native opening result marker. Keep the call even when a later result cannot be bound. Stop at the first unreliable target in that conversation. Neither observations nor prose answers are generated.
* The [bundle survey](../../data/dfm16/quality-revision/v8/bundles.json) found 79,754 first ambiguous bundles, including 41,393 with repeated function names. For 77,245, the count of newline-separated JSON records equaled the number of calls. No source call IDs were available. Equal counts cannot establish correspondence. Even the one object keyed by distinct function names lacks explicit IDs. Dependent turns remain held. Of the original four name differences, verified standalone calls at shard 5533 ordinals 231479 and 488963 were restored. The later call at 231483 and the directions case at 5532 ordinal 107848 remain held.
* Nemotron prefixes must replay exactly with all earlier observations associated by ID. The reasoning channel must equal the original reasoning text. No truncated target is restored. The first failing turn stops subsequent recovery.
* [Icelandic prefixes](../../scripts/dfm16_v8/icelandic.py) were previously grouped by first user message and tools. Each eligible standalone source prefix now passes its own replay, schema and history checks. No target requiring a guessed result is admitted.
* The appended backing preserves the v7 suffix and shares the immutable v6 base by relative symlink. Both overlap registries ran on the entire 991,624,853-token suffix with zero hits. The [verifier](../../scripts/dfm16_v8/verify.py) checks the v7 hold partition, old suffix, new spans, original v6 draw multiplicity, retained fields, recomputed removal intervals and all 47 excluded source ranges. Never sample directly from backing storage.

## Draws and verification

Every epoch regained 1,055,620 draws, 1,770,482,660 prompt and response tokens, and 100,406,220 supervised response tokens. The CPU packing configuration remains eight ranks, 16,384 tokens per rank, accumulation two and complete epoch tails.

| Epoch | Draws | Prompt and target tokens | Cumulative updates |
|---|---:|---:|---:|
| 0 | 366,609,056 | 151,017,642,220 | 578,085 |
| 1 | 366,608,977 | 151,016,933,867 | 1,156,156 |
| 2 | 366,608,855 | 151,017,234,857 | 1,734,238 |

The [loader](../../scripts/dfm16_v8/loader.py) stages temporary metadata for CPU verification. Each epoch checks all 1,143,631 suffix-backed draws and 360,263 unchanged recoveries against expected inputs, labels and positions, plus production batches at the beginning, midpoint and tail.

## Reproduction and limits

Run from the repository root with a fresh alphanumeric replay tag. Keep the v6 and v7 directories, pinned structured inputs, source manifests and eligibility arrays available. The [replay](../../scripts/dfm16_v8/replay.py) uses bounded CPU workers. Each line in `v8/parts/*.jsonl` records eligibility key, source, tokenized ordinal, raw row, turn, status, part, token offset and prompt and response lengths. The [admission summary](../../data/dfm16/quality-revision/v8/admission.json) records attempts and exclusions.

```bash
python -m pytest -q tests/test_dfm16_v{6,7,8}.py
DFM16_V8_REPLAY=check01 python -m scripts.dfm16_v8.replay
```

The converter snapshot now contains 240,853 distinct flags. Of these, 3,481 intersect restored identities and 17,204 remain held. Other flagged identities already retained in v7 were outside this recovery pass. Full reconciliation of that larger cohort and held-out tool evaluation remain open. No downstream performance claim follows from CPU validation.

## Arbiter feasibility probe, December 14

Both Gemma models responded through the arbiter port 8000 gateway using the [shared review contract](shared-audit-pipeline.md). Three synthetic two-city weather controls tested correct, swapped and underdetermined assignments. With separate call and result arrays, 31B accepted the swapped assignment and 26B-A4B accepted the underdetermined assignment. With explicit pair objects and task-specific rejection rules both passed all three. This tiny prompt sensitivity check provides no corpus accuracy estimate. Calibrate on held-out ID-linked examples with hidden IDs and shuffled results before using judgments for recovery. No v8 decisions changed.
