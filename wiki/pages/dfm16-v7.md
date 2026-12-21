---
type: Runbook
title: DFM16 v7 Gemma tool supervision
description: Reproduce the local Gemma repair candidate, understand the source holds and check the remaining release gates.
tags: [dfm16, gemma4, tool-calling, data-quality]
status: draft
last_updated: 2026-12-14
confidence: high
---
# DFM16 v7 Gemma tool supervision

The [v7 candidate](../../data/dfm16/quality-revision/sampled_dfm16_v7/metadata.json) addresses the [Gemma tool-call investigation](dfm16-gemma4-tool-calling.md) on top of [v6](dfm16-v6.md). Keep it local. Training remains gated. The converter continues to process additional shards. This snapshot covers 20,285 distinct flagged identities and a separate survey of all 9,714,267 eligible v6 identities with native tool markers.

## Decisions on December 13

* Of the frozen conversion flags, 6,804 retained an exact native replay, four received typed repairs and 13,477 were held. The [audit](../../data/dfm16/quality-revision/v7/audit.json) maps each identity to source index, tokenized ordinal, raw row, turn and final decision. For 23 unresolved source matches only the tokenized identity is available. These were withheld individually. Sibling coverage for those cases remains unverified.
* The directions example maps to Dolci shard 5532, raw row 68301, turn 4. The three brace-path examples map to shard 5533, rows 42458 (turns 2 and 10) and 89908 (turn 2). All lack original IDs linking observations to calls. Hold their conversations, even when the path itself parses.
* Replaying both raw Dolci shards reproduced the stored prompt and answer lengths for 1,226,092 turns. Only terminal calls with unambiguous schema-bound arguments and an unchanged prompt were eligible for new supervision. This recovered 10,000 v6 identities. No guessed result IDs or generated observations were used.
* The broader review held conversations containing incomplete tool-bearing targets at 4,097 tokens in Nemotron interactive and search data. The 88,245 suspect targets led to 449,628 holds including siblings. The native template permits an opening response marker at the end of a target and no new model header after a result. In a bounded SWE probe, 768 of 768 original turns matched, including 512 with calls and prose. This probe cannot establish semantic correctness for every SWE history.
* The Icelandic Dolci audit checked all 882,588 selected tool-bearing identities. A generic tool name is ignored only when the observation carries an ID. Missing results, ambiguous types, schema failures and replay defects block the affected group. For prefix-expanded source records the group key hashes the first user message and tools. This conservative proxy can join independent conversations. Of these identities, 435,608 were held, 430,389 re-rendered with typed arguments and 16,591 retained. Prior observations remain in prompts. Answer-only targets must exactly match their old labels.
* Across the entire revision 1,977,854 distinct identities are held. The 440,389 replacements comprise 227,853 call targets and 212,536 answers with corrected history. The [integrity check](../../scripts/dfm16_v7/integrity.py) compares each appended span to its source reconstruction and checks label boundaries. Both the 324,352-pattern and 59,000-pattern exclusion scans returned zero hits on the complete revised suffix.

The [token comparison](../../scripts/dfm16_v7/compare.py) found **438,716 changed sequences**. Of the 440,389 replacements, 82,991 changed only the answer, 213,128 changed only the prompt, 142,597 changed both and 1,673 were already token-identical. The receipt field `repaired` counts replacements including the identical replays.

Independent Draft 7 validation on 16,313 distinct surviving Icelandic parameter declarations found two metadata defects. The [schema patch](../../scripts/dfm16_v7/schema_patch.py) removes a redundant Boolean requirement already in the enclosing required list and makes a description list explicit as the same string Gemma renders. Both corrected declarations validate and reproduce the original prompts and targets token for token. The corrections live in `schema-patches.json`.

## Sample and exclusions

The [builder](../../scripts/dfm16_v7/build.py) retains the immutable v6 base by relative symlink and preserves the old suffix as a prefix of its own suffix. The full logical backing needs both directories. Tool holds are enforced in the epoch indices. Old held spans remain on the historical backing. Never sample directly from that backing or export it.

Each draw is matched on all four coordinates. New indices preserve v6 order and multiplicity for survivors, without replacement draws for holds. This inherits the DFM15-decontaminated physical cuts, stricter v6 exclusions, agreement caps, DaLA rotations and prior edits. The [independent comparison](../../scripts/dfm16_v7/verify.py) reconstructs parent row ranks after deletion and checks all fields, replacement identities and multiplicities. The v6 inventory's eligible pool column is historical. Use the revised draw and token columns for exposure.

| Epoch | Draws | Prompt and target tokens | Removed draws | Repaired draws |
|---|---:|---:|---:|---:|
| 0 | 365,553,436 | 149,247,159,560 | 2,013,448 | 440,389 |
| 1 | 365,553,357 | 149,246,451,207 | 2,013,447 | 440,389 |
| 2 | 365,553,235 | 149,246,752,197 | 2,013,454 | 440,389 |

At eight ranks, 16,384 tokens per rank, accumulation two and preserved tails, the CPU packing census gives **1,713,766 updates** across the three epochs. Cumulative boundaries are 571,258, 1,142,509 and 1,713,766. Do not reuse the v6 schedule.

The [CPU receipt](../../data/dfm16/quality-revision/sampled_dfm16_v7/validated.json) records successful loader comparisons for 448,358, 448,385 and 448,366 rows respectively. Each includes all 448,274 suffix-backed draws in that epoch and separate production batches at the beginning, middle and tail. The comparison used an isolated staging copy of the metadata. The published candidate retains its training gate. The 151,035 merged physical intervals matched the recomputed policy and all 47 agreement-excluded ranges contributed zero draws.

## Replay and release gates

Run from the repository root in the HRM environment. The [replay command](../../scripts/dfm16_v7/replay.py) requires a fresh tag and creates isolated sibling directories. It consumes the pinned flags, the v6 sample, original source shards and the converter's source manifests and eligibility arrays. It requires substantial CPU, RAM and disk space.

```bash
python -m pytest -q tests/test_dfm16_v7.py tests/test_dfm16_v6.py
python -m scripts.dfm16_v7.delta
DFM16_V7_REPLAY=check01 python -m scripts.dfm16_v7.replay
```

The directory containing the [frozen flags](../../data/dfm16/quality-revision/v7/flags.jsonl) also contains holds, changes, source traces, raw-to-tokenized maps, reconstruction ledgers and epoch receipts. Offsets and ordinals are zero-based. The first-pass staging sample ending in `.initial` predates the Icelandic pass and is superseded.

Before promotion, reconcile the converter's final eligibility ledger against the frozen snapshot and resolve any new native tool issues. At 23:08 CET on December 13 the 36 later flags comprised 27 OpenThoughts examples, one scientific summary, six WildChat examples and two DFM12 examples. None contained native tool markers. Recheck unresolved source provenance and validate held-out call validity, argument accuracy and multi-turn completion before claiming a benefit. No training or causal comparison with Prelude has been performed.

## December 14 follow-up

[DFM16 v8](dfm16-v8.md) supersedes the whole-conversation exclusion for independently verified prefixes. The counts above describe the immutable v7 snapshot.
