---
type: Report
title: DFM16 local research edition of December 17
description: Data qualification, release location, Faroese substitutions, story exclusions and verification.
tags: [dfm16, data-quality, multilingual]
status: draft
last_updated: 2026-12-22
confidence: high
---
# DFM16 local research edition of December 17

## December 17 local research edition v2

The [v2 qualification](../../data/sampled_dfm16_quality_v2_20261217/validated.json)
supersedes the v1 recommendation below for local research. The separate
path is `data/sampled_dfm16_quality_v2_20261217`. Preserve the v1 release
and the backing directories. There is no distribution approval or
training launch. The [full story adjudication](dfm16-ten.md#december-17-follow-up-adjudication)
supersedes blanket quarantine only for the 301 reviewed selections.
Keep the other 19,699 out of this edition. The full 10,000 per language
are drafts, not an accepted quota. Japanese and Hindi stay in development.

The [comparison](../../data/dfm16/quality-revision/rescue-01/variety/combined/delta.json)
checked all v1 draws, including the 1,467 Faroese substitutions, across
all three epochs. The randomized placement of edition draws changes.
Each epoch adds 602 targets, 87,053 sampled tokens and 34,155 labels.
The new total is 395 story conversations with 735 targets per epoch.
In the receipts the inherited 133 are under `story_targets`, while the
additional 602 are counted within 4,085 `scale_targets`. The latter
also include 3,483 prior targets. No nine-word story span matches the
94 original conversations or 600 held-out dialogues. The checked
Faroese references did not occur in the new messages.

| Epoch | Draws | Sampled tokens | Supervised tokens | Cumulative updates |
| --- | ---: | ---: | ---: | ---: |
| 0 | 366,415,191 | 150,758,240,534 | 64,065,918,694 | 577,087 |
| 1 | 366,417,179 | 150,757,638,437 | 64,065,090,703 | 1,154,169 |
| 2 | 366,416,047 | 150,757,810,585 | 64,065,878,693 | 1,731,250 |

Use the same packing settings as v1. The v2 build checked both spans
of every draw against the exclusion policy, scanned the revised suffix
against both benchmark sets, reused the verified v1 shared backing
identity and read back 1,259,198 suffix draws per epoch. See the
[readback](../../data/dfm16/quality-revision/rescue-01/variety/combined/audit/checked.json)
and [source credits](../../data/dfm16/quality-revision/rescue-01/variety/combined/sources.json).
No training impact has been measured.

Run `python -m scripts.dfm16_rescue.seal --verify` in hrm from the
repository root to verify the local release. For offline editorial
replay run the `build` module, then `mix check` for the reviewed wording
and full readback. The build used `mix`, `mix floor`, `delta` and
`seal`. The earlier `trial` module produced the superseded draft with
more repeated Danish wording. Do not mix in either preview.

The [v2 manifest](../../data/dfm16/quality-revision/rescue-01/variety/combined/manifest.json)
covers 170 files and three output receipts. Its SHA-256 is
`f2a6d46394bd673765981c36b053109a97e7cbcc2b5713215bf1776091f6acc1`.

## Superseded v1 recommendation

Use `data/sampled_dfm16_quality_v1_20261217` for local research with
the [qualified packing settings](../../data/sampled_dfm16_quality_v1_20261217/validated.json).
This edition supersedes the earlier trials for that use. The data gate
is open only on this separate view. Keep the parent trials,
`final-01/sample`, shared v6 backing and original template in place.
No training was started or scheduled. Distribution remains disabled.

## Selection

The [December 17 trial](dfm16-ten.md) superseded the previous plan to
keep the 2,000 expanded dialogues. Its 20,000 Danish and English drafts
remain quarantined. The mixed sample keeps the earlier [94 editorial
conversations](dfm16-v12-editorial.md#local-cpu-qualification-on-december-16)
with 133 story targets per epoch. Keep the Japanese and Hindi development
material separate. The Danish calibration findings rule out promotion on
automated votes alone. Japanese remains the next pilot language.

All original 1,940 Faroese holds stand. The [manual review](dfm16-ten.md#faroese-row-review-on-december-17)
was an assistant editorial pass. Nobody certified it as native human
review. The review preview is superseded for mixing by the
[selection ledger](../../data/dfm16/quality-revision/final-01/choices.jsonl).
For each original and edited passage, search both sides of draws with a
Faroese source name, including Sprotin and DaLA, after case folding and
collapsing whitespace. This covers 1,473,151 draws per epoch. The test
cannot exclude paraphrases or reuse in unnamed mixed sources.

* Hold 353 with other source matches, including all 170 reversed Sprotin
  translations. Leave paired DaLA supervision intact. Hold another 117
  without a live source, two ambiguous cases and one partial match.
* Substitute exercises for 1,467 existing synthetic translations per
  epoch. Require the exact original rendered prompt and answer, identical
  coordinates across epochs and no second match. These swaps preserve
  exposure to each passage while moving supervision from English to
  Faroese. They reduce translation coverage. They do not restore any
  previously rejected draw. The packet field `replaces` points to the
  original recovery task, while the selection ledger identifies the
  actual translation withdrawn.
* Of these exercises 852 were retained, 535 edited and 80 replaced in
  review. The result has 594 continuations, 569 spelling exercises, 303
  gap tasks and one ordering exercise. Only the Faroese side of the
  already sampled training pairs is adapted. Preserve the [source credits
  and restrictions](../../data/dfm16/quality-revision/final-01/sources.json).
  This local research decision grants no redistribution rights.

The [selected packets](../../data/dfm16/quality-revision/final-01/selected/edition-packets.jsonl)
also keep all 1,482 previously selected non-story conversations. The
combined addition supplies 3,483 targets and 111,608 answer tokens per
epoch. The intermediate `candidate` folder includes the held examples.

## CPU qualification

The sample has 1,099,246,611 draws across three epochs, 452,273,428,397
sampled tokens and 192,196,785,625 supervised tokens. Draws include
repeats. Pack with target-only labels, 16,384 tokens per rank, eight
ranks, two accumulation steps, retained tails and no dropped final batch.
Recount for other settings. Category routing is outside this qualification.
Only epoch zero includes category IDs.

| Epoch | Draws | Sampled tokens | Supervised tokens | Cumulative updates |
| --- | ---: | ---: | ---: | ---: |
| 0 | 366,414,589 | 150,758,153,481 | 64,065,884,539 | 577,086 |
| 1 | 366,416,577 | 150,757,551,384 | 64,065,056,548 | 1,154,169 |
| 2 | 366,415,445 | 150,757,723,532 | 64,065,844,538 | 1,731,248 |

The [backing receipt](../../data/dfm16/quality-revision/final-01/backing.json)
covers all 17,684 blocks of the shared 293,763,365,724-token base.
The [exclusion replay](../../data/dfm16/quality-revision/final-01/floor.json)
checked both spans of every draw, reproduced the 151,035 physical cuts
and tested the base spans against 19,331 additional DaLA intervals.
The earlier repair suffix had no normalized matches for the selected
Faroese references. The full 1,187,022,960-token revised suffix passed
both benchmark scans. These checks cover known patterns and intervals.
They cannot establish absence of all contamination.

The [readback](../../data/dfm16/quality-revision/final-01/audit/checked.json)
checked all epoch streams against the common v13 parent after exclusions,
all 3,141 DaLA placements per epoch and packing cursors. The loader
tested all 1,258,596 suffix-backed draws per epoch and ordinary batches.
No model benefit has been measured.

## Verification

The [independent comparison](../../data/dfm16/quality-revision/final-01/delta.json)
against the ten trial reproduced the old suffix prefix and the retained
streams after accounting for the swaps and randomized insertion positions.
The final loader reread the 3,483 edition targets and ordinary start,
middle and tail batches in each epoch. The [manifest](../../data/dfm16/quality-revision/final-01/manifest.json)
covers 90 files plus three output receipts. Its SHA-256 is
`0c224413543b710df2e4ea4220c92c1003c7bde8491926b77e6c331b86ab3153`.

From the repository root in hrm, run `python -m scripts.dfm16_final.seal --verify`.
This rechecks the inventory, links, saved backing identity, receipts and
loader. For a full shared-base rehash run `python -m scripts.dfm16_final.backing`
as well. The original build used the modules `overlap`, `backing`, `edition`,
`select`, `suffix`, `trial`, `floor`, `delta` and `seal` under
`scripts.dfm16_final`. Use `trial check` to replay readback without rebuilding.
The builder and sealer refuse to replace existing samples. The v12,
v13 expansion, scale, ten, recovery and Faroese editorial manifests were
verified separately. The regression suite passed 286 tests with two
SWIG deprecation warnings.

## Epoch zero token accounting (2026-12-21)

Compare [original inventory](../../data/dfm16/quality-revision/dfm16-0.csv)
with [sealed inventory](../../data/sampled_dfm16_quality_v2_20261217/epoch_0/inventory.csv).
The five sampled_dfm16 stages retain 23,956,356,278 of 24,610,468,269
prompt plus response tokens. The full sample shrank by 8,368,858,469
tokens including balancing, substitutions and length changes. This is
a net reduction. See [DaLA sampling](dfm16-pairs.md).

Summing inst_len and resp_len at the v2 audit edited-0.npy indices gives
1,187,257,364 tokens. Subtract 204,058 DaLA insertion tokens and
480,669 scale-01 and bilingual-screen-15 tokens, then include the
153,702 Faroese substitutions again to get 1,186,726,339 tokens in
repaired or substituted examples. This counts whole draws, including
unchanged context. The native-repair stage already existed in DFM15.

### Language attribution of retained additions

The [epoch zero breakdown](../../reports/dfm16/epoch0-additions-by-source.csv)
groups the five addition stages by source route. Combine Norwegian varieties
and assign translation tasks to their named route. Separate bilingual
Europarl, UltraData (8,916,556,048 tokens) and other untagged sources
(4,502,334,520). The Finnish route includes 6,222,482,918 Silo thinking
tokens with [English reasoning](dfm16-release-preparation.md).
Language groups describe datasets, not detected languages of individual tokens.

## DFM16-European cap proposal (2026-12-21)

Inherit the sealed v2 draws and quality exclusions. Apply caps without
backfill. The [cap summary](../../reports/dfm16/european/summary.json)
and [epoch zero table](../../reports/dfm16/european/caps-0.csv) are sizing
artifacts only. The original unmaterialized proposal is superseded by the
December 21 materialization below. Recompute the estimates
with `python scripts/dfm16_european_ultra.py` followed by
`python scripts/dfm16_european.py`. All three parent inventories reconcile
with their review totals. Use the same epoch number for the caps CSV
and inventory. Values are maximum inherited draws per source, with an
additional mandatory UltraData language cap in the summary.

The proposed language convention includes English, Ukrainian and Russian
and excludes Turkish. Explicit non-European routes, including identified
FLAN tasks and translation pairs, lose 3.616B epoch-zero tokens. For
UltraData, estimate the English fraction from prepared language tags,
expanding each conversation once per assistant target and weighting by
tokenized lengths before final filtering. The [counts](../../reports/dfm16/european/ultradata.json)
reconcile with 8,599,554 targets and 8,947,949,742 tokens. Actual selection
requires the language tags to be joined to surviving draws. The source-only
fallback excludes all UltraData and reconstruction. Other mixed sources
and translations can still contain non-European text. These are route caps,
not a text-level language guarantee.

Epoch zero estimates in billions of sampled and response tokens respectively
are 146.49 and 62.09 for language caps, 134.22 and 56.09 for ten percent
retention of reconstruction and mixed text transformations, and 132.86 and
55.42 for zero retention. The latter two affect 10.497B explicit denoising,
span filling, prefix continuation and reordering tokens plus 3.137B
text-derived DFM12 and DynaWord tokens. Estimates use proportional lengths
before per-source rounding. Preserve DaLA and editing tasks separately.
No post-training performance comparison has been run.

## Materialized European and standard samples (2026-12-21)

These samples supersede the cap estimates above for the five-exposure mix.
The December 17 parent remains unchanged. Use the named data configurations
[dfm16_story5](../../config/data/dfm16_story5.yaml) for
`data/sampled_dfm16_story5_v1` and
[dfm16_european](../../config/data/dfm16_european.yaml) for
`data/sampled_dfm16_european_v2`. The unqualified European v1 trial is
superseded because taking the first draws within each source concentrated
the transformed tasks at the start. Only use a sample with completed
`validated.json` and `training_ready`. No training launch or redistribution
approval for the full mix follows from these checks.

The [story publication and recovery notes](dfm16-release-preparation.md#december-21-simplestories-and-sample-recovery)
cover the first 5,000 accepted multi-turn dialogues per language. Standard
adds 99,458 draws to account for 657 previously admitted targets. The
European sample inherits those draws unchanged. The
[story content check](../../reports/dfm16/european/story-exposures.json)
counts 100,115 assistant draws, 17,472,270 sampled tokens and 7,018,660
response tokens in each epoch. The 78 legacy single-turn conversations
remain outside that quota.

Run `python -m scripts.dfm16_european` on standard, then run modules under
`scripts.dfm16_eu` in order with `python -m` using `index`, `ultra`, `build`,
`report`, `stories` and `qualify` on a fresh output. Each affected inventory
entry must reconcile with the inherited response coordinates, row counts,
sampled and supervised tokens. UltraData uses its retained assistant offsets
to recover original language tags, excluding 816,970 Chinese draws per epoch.
Other zero caps are source-level. Mixed-language prompts and translation
tasks can still contain non-European text. For each transformed source
retain floor(rows / 10) without replacement with NumPy seed [162121, epoch,
inventory row], then preserve the original order of all surviving draws.
The removed positions and counts by original epoch decile are saved with
the sample. The backing token array remains shared and includes unused text.

The [sampled distribution](../../reports/dfm16/european/sampled.csv)
has separate breakdowns by stage, origin, policy and source family. Sum
within one breakdown only. Epoch zero has 134,238,146,708 tokens including
56,094,576,572 response tokens. All three epochs have 402,708,140,210
sampled tokens, including 168,280,000,883 supervised. These totals count
repeated draws with their prompts before the autoregressive shift.

Use `python -m scripts.dfm16_eu.cache data/restored_european` for the
local fast path. The cache uses hard links in
`data/dfm16/rebuild-european-v2` and restores by linking immutable arrays.
Keep the cache intact. The size and timestamp check avoids rescanning
the full backing file. Offline block verification is available separately.

[Routing labels for epoch zero](../../reports/dfm16/european/routing-epoch0.json)
cover general or uncertain sources (50.91%), math, code and agent tasks
(33.99%), and language, chat and translation (15.10%). These are inherited
source labels. Only epoch zero has a category array. Use the ordinary
target-only loader for the three-epoch schedule.

## NorPrelude full-store preparation on December 21

The user requested one epoch on job 12524677 (SSH 2201, 16 B200s) using
the same unlooped low-LR settings as [Prelude](prelude-dfm15-sft.md).
The user explicitly requires the Mimir-compatible European edition for
later training. Keep its Gemma arrays, indices, links and rebuild cache
intact. The sampled-only trial was stopped and superseded before use.

The [source rebuild](../../logs/repairs/norprelude-european/store.py)
uses the [DFM16 source-index subdivision](qwen35-dfm16-arms.md) with
256 CPU workers, 96,417 shards, and a separate
[European suffix conversion](../../logs/repairs/norprelude-european/suffix.py).
The physical base is shared with v6 and its removal intervals have the same
digest. European eligibility is determined separately using the three
validated v2 draw streams. They contain 423,600,549 distinct span tuples,
including 292,800,087 in epoch zero. Only the first epoch is requested
for training. The isolated destination is
`data/experiments/norprelude-european-v2-store`. Do not use partial output.

The requested ltg/norprelude-base-experimental branch
`stable-lr_step-1220702_scandinavian-88` resolved to
`89b4fa35a639bf6cb6d7f2792c4666c5f0ddcb59`. All 20 files passed
hash checks. The tokenizer.json matches the original Prelude hash
`7bed2e96a75b62c8bc3b19129fa1089941200aa685b5a9f38ca29d781d6c89c5`,
so the existing adapted Prelude special slots can preserve the source
markers. The [CPU check](../../logs/repairs/norprelude-european/verify_hf.py)
matched all 399 tensors and returned maximum absolute logit difference
0.00002695 for the short comparison against HF.

### NorPrelude launch verification, 2026-12-21

Full conversion completed with 748,407,102 converted rows across 96,417
shards. The inherited cuts removed 21,731,120 rows. None of the 70,675
empty-side exceptions occurred in the eligible draws. The projection
restored 140,253 capped responses from raw sources. The Mimir-compatible
store and indices remain intact. Of 336,908,903 epoch-zero draws, 3,712
exceeded the 16,384 input limit and were excluded whole. The 336,905,191
remaining draws give 134,205,487,627 shifted input tokens and 513,739
packed updates including the partial tail.

On port 2201 the two local caches and persistent copy under
`/work/mimir/HRM-Text/data/norprelude-dfm16-european-v2` passed verification.
The SQLite plan in `logs/training/norprelude-dfm16-european/plan` dispatched
at 18:07 CET. Both nodes were active and optimizer updates advanced past
step 20 by 18:10. See `logs/repairs/norprelude-european/publish.log` on
the coordinator for loader and copy checks.

### Matched Prelude control on 2026-12-21

The requested 280K handoff supersedes the proposed DFM15 300K evaluation
handoff on port 2540. The hold on the DFM15 control root prevents automatic
restoration at the inserted suspension. Preserve the regular checkpoint
and the pending 300K row for any later user-requested continuation.
The [handoff](../../logs/repairs/prelude-eu16/transition.py) uses the
scheduler's owned fence and cooperative coordinator exit after all 16
ranks suspend and the 280K checkpoint passes the DCP extent check.
The [launcher](../../logs/repairs/prelude-eu16/switch.sh) starts the
independent SQLite plan only after GPU release.

The fresh control run is `logs/training/prelude-dfm16-european` on Mimir.
The local base weight SHA-256
`b96c999fd1ec4b314f6c383331fdb76751b90d6ca3702cb4dc609aaec6aeb1b1`
matches [OpenEuroLLM Prelude base](https://huggingface.co/openeurollm/prelude-base/tree/39a614cf71b5a8e92d3ffb533d103739e8106124).
The pinned training snapshot remains bc971693. Both caches passed checksum
and loader checks. The 24,255-row plan passed preflight. Training YAML
matches NorPrelude except for base snapshot and run-specific identities
and paths. Both warm up for 1,000 updates to 2e-5 and decay by cosine to
2e-6 at step 513,739 on the same packs. The existing NorPrelude run on
port 2201 continues independently.

## GSM8K format audit at 50K, 2026-12-22

The three Prelude runs have the same 1,319 GSM8K questions and references.
The scheduler uses the bare question and 512 output tokens. The direct
condition is ignored by OpenAIEngine. The scorer expects a boxed number
or a wholly numeric response after stripping currency and commas. The
external Qwen comparison uses a different explicit final-integer prompt
and extractor. Treat its GSM8K comparisons as protocol-dependent.

| 50K | Correct | Invalid | Exact Final Conclusion heading | Extra correct with bold fallback |
|---|---:|---:|---:|---:|
| Prelude DFM15-decontaminated | 1134 | 66 | 0 | 14 |
| Prelude DFM16-European | 591 | 668 | 269 | 519 |
| NorPrelude DFM16-European | 480 | 768 | 382 | 605 |

Diagnostic only. On originally invalid responses take the last single-line
Markdown bold span, remove commas, require exactly one signed decimal or
integer and compare its value to gold. This can extract intermediate values.
Keep the official scores separate. All occurrences of the heading in the
two European runs were invalid under the official parser.

Epoch-zero response offsets mapped to source ranges show unchanged
GSM-Symbolic draws (3,425 English and 10,500 Danish). In the converted
store all 3,799 English source responses used boxes and all 2,100 Danish
ones used four hashes. Neither used the heading. The new UltraData-SFT-2605
source contributes 7,764,412 European epoch draws. Replaying the 16-way
pack allocator through 50K consumed 32,784,546 draws. Matching original
response offsets to UltraData conversion indexes found 47,823 distinct
responses with the exact heading token sequence [7371, 27687, 155044]
among 756,743 matched UltraData rows. This is a plausible source of
style transfer. A controlled ablation would be needed for attribution.

### Matched final-integer rerun, 2026-12-22

Both DFM16-European 50K exports ran the GSM8k entry from
[evaluation/config/external_chat_benchmarking.yaml](../../evaluation/config/external_chat_benchmarking.yaml)
on NorPrelude's 16 GPUs. The isolated distributed plan and outputs are
under `/work/mimir/HRM-Text/logs/repairs/norprelude-european/gsm50-final`.
The scheduler completed 16 shards and two merges. The sorted prompt and
reference pairs match the saved Qwen 3.5 9B no-thinking run for every
question. Counts below use the 1,319 saved outputs per model directly.

| Model | Correct | Invalid | Accuracy |
|---|---:|---:|---:|
| Prelude DFM16-European 50K | 1133 | 99 | 85.90% |
| NorPrelude DFM16-European 50K | 1106 | 11 | 83.85% |
| Qwen 3.5 9B no thinking | 1093 | 190 | 82.87% |

The explicit instruction and extractor changed together. The extractor
also accepts alternate answer labels and falls back to the existing
numeric scorer. These are separate protocol results. Keep the original
headline series unchanged. The DFM15 checkpoint has not been rerun with
this protocol in this experiment.
