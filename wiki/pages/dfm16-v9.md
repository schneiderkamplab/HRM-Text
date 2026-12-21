---
type: Runbook
title: DFM16 v9 parallel result review
description: Calibrated Gemma pair verification, source checks, resumable semantic review and isolated admission patches for held Dolci turns.
tags: [dfm16, gemma4, tool-calling, data-quality]
status: draft
last_updated: 2026-12-14
confidence: high
---
# DFM16 v9 parallel result review

This pass revisits [v8](dfm16-v8.md) holds on legacy Dolci turns after a parallel call. The original observation has no per-call IDs. Local IDs in proposed repairs denote inferred links, never recovered upstream IDs. Keep this experiment separate from training and the historical releases.

## Evidence and limits

Of 79,754 bundles, 69,662 matched a source ID in a separate repaired Dolci source. The [screen](../../scripts/dfm16_v9/screen.py) excludes those IDs to limit duplicate exposure. This is conservative because a source ID alone does not prove that the exact target was sampled. Across the original set, 36,058 bundles had exactly two calls. For each of 4,404 matches a distinct string argument appeared only in its corresponding result as a complete JSON value. Of those, 517 had no matching repaired source ID and 489 passed the length and content screen. All 489 were consistent with the original order. Order alone was never a matching condition.

Gemma 4 31B and 26B-A4B independently judged the proposed pairing, its swap and an intentionally ambiguous pairing with one result duplicated. Requests hide source IDs and vary presentation order. The [decision rule](../../scripts/dfm16_v9/decision.py) requires both models to accept the proposal and reject both alternatives. These judges share a model family and can make correlated errors.

| ID-linked controls | Tested | Jointly cleared | Cleared swap |
|---|---:|---:|---:|
| DFM11 mixed operations | 300 | 261 | 0 |
| DFM11 repeated names, separate shards | 42 | 4 | 0 |
| Repaired Dolci repeated names with distinct argument evidence | 300 | 270 | 0 |

These are controls for the matcher, not held-out model-training benchmarks. In particular, repaired Dolci links are reference assignments and may contain upstream errors. The test on duplicated results is easier than many real ambiguities. No inference about unanchored bundles follows from these results.

## Review and admission

The [calibration journal summary](../../data/dfm16/quality-revision/v9/calibration.json) records 454 passing candidate pairs. [Source replay](../../scripts/dfm16_v9/prepare.py) rejected 52 for schema mismatches. Of 402 remaining conversations four were withheld by the content screen, leaving 796 whole-conversation reviews. Reconstruct only the next held target. Preserve source observation text, confirm the prior Gemma span and check that observations are masked.

The initial gateway stopped accepting connections after 132 full reviews. The [partial patch](../../data/dfm16/quality-revision/v9/patch-132/receipt.json) covers 38 jointly approved targets. Both exclusion registries and the [production loader check](../../data/dfm16/quality-revision/v9/patch-132/loader.json) passed. This is a local patch, not an epoch sample. The assembler refuses incomplete journals.

## Completed review on December 14

The resumed run supersedes the partial patch above. Both models returned via the arbiter and completed the remaining 664 requests. Of 398 conversations, 354 received two approvals, 28 split and 16 received two rejections. The [complete patch](../../data/dfm16/quality-revision/v9/patch-796/receipt.json) includes the first 38 approvals. It restores 242 answers and 112 follow-on call targets, including 296 targets after same-name calls. The remaining 921,880 unique holds include 17,196 previously flagged by the converter.

Each epoch gains 354 draws, 303,231 tokens and 27,097 supervised tokens relative to v8. The patch and the full 991,928,084-token suffix cleared both exclusion scans. Preserve the shared v6 base, DFM15 decontamination exclusions, stricter sample exclusions and prior DaLA rotations. CPU checks cannot establish whether these changes affect Prelude scores.

## Offline reproduction

From the repository root in the HRM environment, use a fresh alphanumeric tag. The [replay script](../../scripts/dfm16_v9/replay.py) checks v8 and five journal digests, then generates separate evidence and sample directories. It needs no model service. A separate replay through admission reproduced the candidates, calibration, prepared records, patch receipt, rows and tokens byte for byte.

```bash
DFM16_V9_REPLAY=check01 python -m scripts.dfm16_v9.replay
```

For live reviews the [journal](../../scripts/dfm16_v9/judge.py) uses `DFM_ARBITER_URL` including `/v1` and resumes by source, model, review kind and request digest. Leave outstanding requests pending during outages. Keep sealed journals immutable.

## Sample verification

The [v9 receipt](../../data/dfm16/quality-revision/sampled_dfm16_v9/validated.json) records three completed epochs. Full draw comparisons and CPU loader checks passed, including 1,143,985 suffix draws per epoch, packed batches and tails. The sample remains local with training and distribution disabled.
