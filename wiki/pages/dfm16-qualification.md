---
type: Report
title: DFM16 v5 data qualification
description: Residual review, benchmark exclusions, exact sampler counts and CPU loader checks.
tags: [dfm16, data, quality]
status: draft
last_updated: 2026-12-13
confidence: high
---
# DFM16 v5 data qualification

The [qualified derivative](../../data/dfm16/quality-revision/sampled_dfm16_v5_qualified/validated.json)
supersedes the outstanding data checks on the [v5 draft](dfm16-v5.md).
The draft remains disabled. The comparison parent is full DFM15. The
derivative shares the original physical backing, including withheld content
and agreement sources. Keep it internal. No training or scheduler change
took place. Qualification applies to data and ordinary target-only packing.
It establishes no model improvement or causal explanation of Prelude scores.

## Residual review

* Gemma 4 31B and 26B-A4B independently reread the 1,392 disagreements.
  Both rejected 717, split on 504 and accepted 171. The narrower rubric
  rejected 39 and 49 of 144 reference controls respectively and missed
  14 and 17 of 144 suspect controls. Controls include noisy DaLA references.
  Some joint accepts still contained faulty wording or broken math prompts.
  Hold all 1,392 reversibly. These are uncertain cases, not a defect count.
* Among 75,000 math and code conversations, another screen identified
  2,141 retained prompts containing their numeric boxed answer, 942 with
  damaged box syntax and 44 with conflicting examples. Reasons overlap.
  The [decisions](../../data/dfm16/quality-revision/qualification/decisions.json)
  cover 4,480 newly withheld conversations. Overlap filtering removed 13 more.
  Of 875,000 original conversations, 790,154 remain in 18 languages.
  The six Faroese synthetic exports remain held. All 165 DFM16 additions
  retain rows in epoch zero, including UltraData and Silo Finnish.
* All 875,000 canonical training row hashes match the pinned audit exports.
  The [production protocol](dfm12-european-synthetic-production.md) used
  Gemma 4 26B-A4B as teacher and auditor. Family overlap limits independence.
  No export record establishes native certification. All 57,172 calls in
  50,000 dialogues preserve names and arguments and pass declared schema
  checks. This cannot establish intent, truth or fluency.
* Keep complete pairs and conversations. Seed 161205 subsamples excess
  majority pairs without replacement within family. The [selection](../../data/dfm16/quality-revision/qualification/selection.json)
  retains 13,467,834 per label and 26,935,668 corrections in 73 groups
  covering 50 languages. The [original DaLA census](dfm16-pairs.md) found
  42,906,826 negatives versus 13,635,735 positives. Example balance does
  not imply equal token weights.

## Evaluation overlap

The inherited 264,134,952,845 tokens matched DFM15 byte for byte.
Two runs of the same removal algorithm reproduced the [combined-20](dfm15-plan/benchmark-overlap.md)
checksum. Include HumanEval near matches, the complete HLE match,
answer-relevant HLE fragments and refreshed Danish holdout hits. The
separate DFM15 agreement-source ban was outside this comparison.

The additions and repair suffix were scanned against 324,352 distinct
normalized fields from 492,871 registry records and 2,158 text-only HLE
items. A second sweep covered the entire backing and suffix with 59,000
patterns from EU-MMLU, 50 First Facts, refreshed DaLA, Prelude replay
and a Hungarian registry gap. The other registry gap was blank.
Hold whole examples even for generic matches. The 39,430 addition hits
and 60,254 supplemental hits count raw occurrences. Neither suffix scan
matched. The combined policy has 151,033 merged intervals. Readback found
zero retained instruction or response intersections across all epochs.

The new matching rule ignores whitespace and folds case using token
spellings. It requires 31 normalized bytes and eight distinct byte values.
Short or low-diversity strings, paraphrases, image content, some Unicode
variants and matches across discontiguous spans can escape detection.
A match can also be incidental. This is a conservative exposure reduction.

## CPU handoff

| Epoch | Rows | Sampled tokens | Response tokens | Updates | Cumulative |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 370,479,014 | 153,104,882,808 | 64,792,443,990 | 586,088 | 586,088 |
| 1 | 370,478,971 | 153,104,136,873 | 64,791,412,190 | 586,092 | 1,172,180 |
| 2 | 370,478,821 | 153,104,343,526 | 64,792,255,512 | 586,087 | 1,758,267 |

Use eight ranks, 16,384 tokens per rank, accumulation two, global budget
262,144, preserve_epoch_tail true and drop_last_batch false. The last update
of epoch two uses one microbatch. The maximum row length after shifting is
4,096. The production allocator covered all rows. Tests checked the rank
partition at the beginning, every 100,000 microbatches and the end. The
[loader check](../../data/dfm16/quality-revision/qualification/loader.json)
compared inputs, positions and masked labels for all 4,744 edited rows per
epoch plus ordinary batches. Only epoch zero has categories. Recount for
different packing. The suggested 50K and epoch boundaries are offline
estimates for scheduler preparation. No GPU or training behavior was tested.

## Replay

From the repository root use `python -m scripts.dfm16_qualify.NAME`.
Set `DFM16_QUALIFICATION_SUFFIX=-replay` to isolate both output directories.
Work under `data/dfm16/quality-revision/qualification-replay`. Keep the
[original receipts](../../data/dfm16/quality-revision/qualification/SHA256SUMS)
and v5 draft. Check both manifests with `sha256sum --quiet -c` from the root.
The large backing has separate block hashes in prefix.json and additions.json.

1. Copy the two frozen Gemma JSONL journals into the replay directory.
   Run resolve only for a new model review. Then run decisions, dialogues,
   provenance, length, prefix, backing and inherited. The optional local_bounds
   cross-check used a temporary copy of the historical SQLite evidence.
2. Run scan, supplements, bounds and select. Use the pinned local benchmark
   cache and keep private offsets internal. Parallel raw hit order can vary.
   The merged bounds and selection are sorted or indexed in parent order.
   In withdraw.npy, bits 1, 2, 4, 8 and 16 denote overlap, review, conversation
   closure, partner closure and rebalancing. Reason counts overlap.
3. Run build and verify. Run pack with each positional epoch number 0, 1, 2.
   Run loader and finish with CUDA disabled. Each updates array records the
   exclusive row cursor and cumulative shifted tokens after every update.
   Compare the new index checksums with the original. The metadata and
   validation receipt include paths that distinguish replays.

## Superseded source policy for subsequent candidates

On December 13 the user required at least DFM15-decontaminated exclusions.
[V6](dfm16-v6.md) implements this stricter policy. V5 retains agreement
sources as historical evidence and does not satisfy the new minimum.
