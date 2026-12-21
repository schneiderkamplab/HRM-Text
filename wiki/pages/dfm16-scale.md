---
type: Runbook
title: DFM16 bilingual scale and inherited-data audit
description: Reproduce the story campaign, coverage of current inherited draws, replacement links and local candidate checks.
tags: [dfm16, data-quality, multilingual]
status: draft
confidence: high
last_updated: 2026-12-17
---
# DFM16 bilingual scale and inherited-data audit

December 17 work follows [growth batch 01](dfm16-v13-expansion.md#growth-batch-01-on-december-17).
Keep both v13 trials and v12 unchanged. Paths below are relative to
`data/dfm16/quality-revision`. Run from the repository root in the hrm
environment with `python -m scripts.dfm16_scale.MODULE`. Reports and
candidates are local and disabled for training and distribution.

## Inherited coverage

The [inventory](../../data/dfm16/quality-revision/inherited-scale-01/inventory.json)
counts 34,907 stage and source combinations across all three epochs of
`sampled_dfm16_v13_trial02`. Of these, 34,874 contribute at least one
draw. Earlier generations are inherited through the DFM11 and later
stages. Source names include DFM4 and DFM8. Do not infer the original
release of every source from the current stage name. The audit uses
current sampled coordinates regardless of the historical version name.

- `inventory` projects 47,483 physical ranges through the removal map,
  reconciles all three inventories and collects the first epoch-zero
  draw per represented range. `sentinel` inspects 43,223 draws including
  a suffix sample. There are 34,826 distinct represented base source
  keys. Two DFM12 entries use [earlier Faroese replacements](dfm16-v6.md#recovery).
  The remaining 46 entries are the bilingual and editorial patches.
  One draw is useful for detecting systematic problems but cannot
  establish a source's accuracy.
- `backing`, `project`, `diagnose`, `triage` and `loops` check physical
  token warnings against all 1,099,577,373 draws. Checks cover empty
  targets, replacement characters and long periodic runs. A physical
  hit without a live draw cannot produce an exclusion. The detector
  for periods dividing eight is intentionally narrow. Retain the
  [other leads](../../data/dfm16/quality-revision/inherited-scale-01/diagnosis.json)
  for inspection. Interpret text defects in context, particularly
  requested repetition, legitimate markup and empty extraction sets.
- `coverage` binds 56,253 empty reading or reasoning targets, 3,794
  damaged OPUS pairs, and four inspected errors. These include the
  wrong equipment in a directive translation and unsupported date
  details. The original prompt or answer containing a replacement
  character cannot be recovered with a blind character substitution.
  Reconstruct only from clean context. `blank` and `repairs` produced
  37 independently reviewed direct targets. Preserve source holds for
  ambiguous cases. Replacements enter once per epoch, even when the
  defective original was repeated.
- `math_sample` draws a deterministic stratified epoch-zero sample of
  1,933,718 rows across 1,327 source ranges. Only 26,304 have checkable
  expressions, producing 98 leads. `math_fix` verifies ten erroneous
  solutions against their full stored context and arithmetic, including
  bad workings with correct final answers. Four direct replacements
  passed both reviewers. Leave the other six out of the candidate.
  No general error rate follows from this sample.
- `runaway` holds 1,077 answers from selected source families where at
  least 512 tokens repeat with period dividing eight, covering over
  40 percent of the answer and ending within two tokens of the end.
  It checks for repetition requests and copied input patterns. This
  language heuristic may miss intentional examples. No automatic
  removal of all periodic text is warranted.

## New supervision

The DFM16 release additions named English structured and structured
recovery contain only 12 and 16 sampled rows respectively in epoch zero.
The named calendar additions are English. Other sources can contain
similar tasks. `gaps` builds date changes and structured updates with
missing values, zero counts and corrections. Twenty-four out of 36
exchanges passed both reviews and the [loader](../../data/dfm16/quality-revision/structured-scale-01/structured-loader.json).
Dates are computed directly. Count updates use individually authored
answer keys with machine-checked JSON types and keys.

The story campaign uses the [shared audit pipeline](shared-audit-pipeline.md)
with Gemma 4 31B and 26B A4B via the arbiter. Of the prior 54 accepted
stories, only 43 with follow-ups count toward the goal. Each additional family gets one new
four-turn dialogue. Both models separately review language and meaning.
At this scale the models alternate drafting responsibility. This
supersedes paired drafting for the new batch. It does not provide
independent native-speaker validation. The authors also act as judges.
Exact edits, quotations, source leakage, repeated openings, names,
phrases and similar requests receive additional deterministic checks.

Use `generate 0 2600 1900`, `variety 2600 1150 450` and `contextual`
for the recorded batch. Run `screen` concurrently, with `screen once`
for a final drain. The finish marker is only for stopping an idle
reader after generation. The original high concurrency triggered HTTP
503s. The recorded retry settings use 30 concurrent requests per writer
stream and 18 per review stream. `resume.sh` restarts only after
endpoint failure. Existing completed votes are replayed. Generate new
families and paths for a future batch. Reuse of the same paths is for
recovery or offline verification only.

## Candidate assembly

Use `proof` and `edition` to reproduce selection and the audited
messages. The other exports support offline replay with `gaps offline`,
`repairs offline`, `blank offline` and `math_fix offline`. Use `patch`
for the original removal ledger and `trial` only once for a fresh
sample. The builder additionally applies the math and runaway ledgers.
It supersedes exactly 105 v13 writing targets and retains earlier
v12 writing, tool recovery and DaLA insertions. Never append the new
edition to a trial already containing it.

## Results on December 17

Use `changes` to reconcile the [three ledgers and 41 direct repairs](../../data/dfm16/quality-revision/inherited-scale-01/changes.json).
Across epochs the candidate withdraws 106,793, 107,039 and 106,940
defective draws, representing 61,138 unique coordinates. Of these
61,097 have no replacement. This is a conservative hold, including
cases that might be recoverable from a clean upstream source.

The [story selection](../../data/dfm16/quality-revision/v13-scale-01/selection.json)
uses the following counts. New drafts are independent of prior stories.

| Language | Drafts | Parsed | Four approvals | Selected new | Prior with follow-up |
|---|---:|---:|---:|---:|---:|
| Danish | 4,200 | 3,889 | 2,285 | 978 | 22 |
| English | 3,200 | 2,902 | 2,214 | 979 | 21 |

The initial preview included eleven single-request stories. Its interrupted
trial under `superseded-scale-preview` is superseded and incomplete.
The final [Danish](../../data/dfm16/quality-revision/v13-scale-01/candidate/stories-da.jsonl)
and [English](../../data/dfm16/quality-revision/v13-scale-01/candidate/stories-en.jsonl)
exports each contain 1,000 four-message dialogues. Four-word story
openings have 925 and 936 distinct values respectively. Request
openings remain more concentrated, with 395 Danish prompts starting
with “Skriv” and 231 English ones with “Write”. The 26B model drafted
774 and 788 of these dialogues respectively, including both extra
streams. Treat those skews as limitations for further growth.

Spot checks found unsupported details in summaries and Danish agreement
errors after model approval. The selector holds identified examples,
filters a recurring Danish punctuation issue, and prioritizes uncommon
three-word request openings before resolving conflicts. Model acceptance
rates cannot measure native quality. Further expansion should prioritize
natural Danish request variation and blind review of grounded follow-ups.

The final edition adds 24 new structured or calendar exchanges split
evenly by language, 41 repairs and 32 previous non-story exchanges.
The [loader](../../data/dfm16/quality-revision/v13-scale-01/candidate/edition-loader.json)
checked all 4,148 targets across 2,097 conversations, with 281,303
answer tokens. Both benchmark scans returned zero hits.

## Local sample verification

The training-disabled `sampled_dfm16_scale_trial01` has 1,099,268,730
draws. The [independent readback](../../data/dfm16/quality-revision/scale-trial-01/checked.json)
checked the unchanged streams, inserted spans, inventories, placement
of 3,141 DaLA entries per epoch, packing coverage and 1,259,261
suffix draws per epoch. Epoch ends are 577,093, 1,154,179 and
1,731,263 updates. Run `readback` for the CPU checks and
`manifest --verify` to validate the pinned files after `manifest`.
The shared backing files depend on the parent sample. Keep the parent
and verify its pinned inventory with
`python -m scripts.dfm16_v13.expansion.manifest --verify`.
