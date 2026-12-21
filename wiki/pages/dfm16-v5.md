---
type: Report
title: DFM16 review v5 with language-specific Gemma 4 screening
description: Calibration, expanded review, verified edits, reversible exclusions and split token storage.
tags: [dfm16, data, quality]
status: draft
last_updated: 2026-12-13
confidence: high
---
# DFM16 review v5

This December 13 candidate follows [v4](dfm16-pairs.md) and its
[linguistic validation](dfm16-linguistic-validation.md). Full DFM15 remains
the comparison parent. No source was overwritten and no training was launched.
[Metadata](../../data/dfm16/quality-revision/sampled_dfm16_review_v5/metadata.json)
keeps the qualification gate closed.

## Judge calibration and selection

Gemma 4 31B judged 100 previously unscreened conversations in each of 114
language and task groups, plus 1,042 disputed or flagged conversations.
It rejected 2,633 of the 11,400 fresh examples. This equal allocation
overrepresents smaller pools. The result is a screening count and cannot be
read as a corpus defect rate. Some of these examples were already held in v4.

The same language-specific instructions detected 73 of 76 constructed errors
and accepted 71 of 76 clean controls. On 380 additional paired DaLA spelling
examples the judge rejected 338 suspect inputs and accepted 306 reference
sentences. The latter are noisy references selected for a single substitution,
with dictionary checks where available. Neither probe establishes native accuracy.

For reversible model-only holds, require at least three correct judgments
out of four per class on constructed controls and 16 of 20 per class on DaLA.
These are exploratory triage thresholds. Czech, Estonian, Finnish, Faroese,
Icelandic, Romanian and Ukrainian missed one or more. No second-model vote
is required. Preserve the existing Faroese hold. The
[language table](../../data/dfm16/quality-revision/v5/languages.csv)
reports all 19 strata. The [unresolved queue](../../data/dfm16/quality-revision/v5/unresolved.jsonl)
contains 1,392 retained linguistic disagreements, including 503 Icelandic
and 477 Estonian. A separately repaired formatting error cannot resolve an
unrelated language concern.

## Changes and checks

* Scan all 875,000 conversations for exposed generator fields, role delimiters
  and literal task contracts. Exclude fenced code and avoid treating the
  generic type `<User>` as a role. Contract wording can be legitimate, so
  exclusions are reversible. The [ledger](../../data/dfm16/quality-revision/v5/ledger.jsonl)
  identifies overlapping reasons, original indices and prior policy bits.
* V4 retained 803,243 conversations. V5 sets aside another 8,596 whole
  conversations comprising 9,685 targets, retaining 794,647. Of the 144
  previously flagged synthetic conversations, 93 have verified language edits
  and 51 are held. The Danish negative pair at target 278963 is replaced
  with the previously held pair at 480741 in the same split. The correction
  changes an object pronoun to a subject. Every DaLA group remains balanced.
* Gemma 31B generated Nynorsk edits for 132 conversations. Only 107 matched
  the prescribed replacements exactly. The same model reread those examples,
  accepting 95. Two failed token or control checks. Independent verification
  here means checking the precise replacement against the earlier dictionary
  evidence and comparing all changed spans. No independent human review
  occurred. Unrelated errors can remain.
* Reviewing the unresolved queue uncovered malformed boxed prompts and six
  additional contextual defects. The final candidate supersedes the internal
  precheck. Remove an unmatched closing square bracket only after a terminal
  boxed instruction with no opening square bracket. V5 includes 4,640 such
  repairs, one overlapping a Nynorsk edit. This gives 4,732 distinct edited
  conversations. The output spans preserve the remaining text and all digits.
* [Epoch verification](../../data/dfm16/quality-revision/v5/verified.json)
  checks all memberships, paired DaLA labels, whole conversations, decoded
  changes including later history and token counts. The build compares all
  index arrays against the filtered and edited parent. Further packing and
  evaluation overlap checks are needed before training. Effects on Prelude
  require controlled experiments.

## Replay

Run each module with `python -m scripts.dfm16_v5.NAME` from the repository root.
Keep the frozen v4 and validation files. Store v5 evidence under
`data/dfm16/quality-revision/v5`. For deterministic replay reuse the frozen
model outputs. Fresh inference can differ and needs a separate work directory.

1. For new evidence run `audit`, `controls`, `holdout`, `lexicon`, `leaks`,
   `repair` and `patches` in order. The [shared pipeline](shared-audit-pipeline.md)
   uses binary reviews with thinking disabled and at most one retry.
2. Run `formatting`, `policy`, `report`, `build` and `verify`. Indices are
   projected from v3 because v5 restores one pair absent from v4.
3. The [split reader](../../split_tokens.py) maps the original immutable
   backing and a small separate token suffix. The filesystem did not support
   cloning with `cp --reflink=always`. Every instruction or response fits in
   one part. The [dataset loader](../../dataset_new.py) selects this reader
   only with `tokens.parts.json`. Tools assuming one `tokens.npy` need explicit
   split support before use. The historical single-file path remains intact.

## Follow-up on December 13

The [qualified derivative](dfm16-qualification.md) supersedes the pending
overlap and packing checks for the new selection. The draft and its original
queue remain frozen as evidence.
