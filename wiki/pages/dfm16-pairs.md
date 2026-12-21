---
type: Report
title: DFM16 paired DaLA and multilingual synthetic review
description: Rebuild and verification of the fourth review mixture and limits of Gemma screening.
tags: [dfm16, data, quality]
status: draft
last_updated: 2026-12-13
confidence: high
---
# DFM16 paired DaLA and multilingual synthetic review

On December 13 the fourth [DFM16 quality revision](dfm16-quality-revision.md)
superseded the epoch-zero balancing experiment for review. Its comparison parent
is full DFM15. The physical parent is review v3. Both originals and the prior
review indices remain intact. The [v4 metadata](../../data/dfm16/quality-revision/sampled_dfm16_review_v4/metadata.json)
disables training pending qualification. No training was launched.

## DaLA

The census covers 113,004,878 targets across 50 languages and 73 source groups,
including the legacy Danish splits. There were 42,906,826 negative and 13,635,735
positive labels. Grouping by language and token fingerprint found 51 targets in
conflicting groups and 10 duplicate flags. Flags can overlap. We held 382,916
legacy test and validation targets as a split precaution. A further 399,994
targets lacked a matching partner after the initial checks. An unmatched row
can result from sampling and does not establish a labeling error.

Token comparison verified 56,110,955 candidate pairs before screening. A
positive answer must copy the input in the correction task and a negative must
change it. This verifies consistency only. The corruption scan flagged 100
corrections containing suspect glyphs. Length changes alone did not trigger a
hold. Both judges saw 7,500 isolated sentences without labels and 3,748
changed corrections. They jointly disagreed with 237 negative and 416 positive
labels and rejected 56 corrections. Two sentence reviews remained incomplete.
Hold disputed pairs reversibly. In particular both judges accepted the Danish
input beginning “Ham blev afhørt” despite the valid correction to “Han”.
This illustrates false positives in the hold set.

The [sampling results](../../data/dfm16/quality-revision/pairs/balanced.csv)
retain the entire eligible minority class and uniformly subsample the majority
without replacement per version and language. This makes the constant-label
baseline 50% in every group without repeating rare examples. It also equalizes
copy and change counts. Of the 59,133,202 DaLA targets set aside, 58,348,654
are sampling decisions. The tradeoff is reduced corruption diversity and a
smaller contribution from languages with few clean examples. The candidate
retains 13,467,919 examples per label and 26,935,838 corrections. The
[Prelude observations](dfm16-quality-revision.md) motivated this test.
Only controlled training can establish the effect on model behavior.

## DFM12 synthetic

All 114 language and task exports and their metadata matched pinned hashes.
The [alignment report](../../data/dfm16/quality-revision/pairs/alignment.json)
covers 875,000 conversations and 1,573,886 assistant targets. Alignment checks
normalized assistant text and tool names, with no full comparison of serialized
tool arguments. All 39,471 integer references recomputed exactly and matched
the final boxed answers. This does not verify translation of the problem.

Gemma 4 31B and 26B-A4B independently screened 6,000 stratified conversations
plus 751 flagged cases for language, facts, meaning and instruction following.
The [breakdown](../../data/dfm16/quality-revision/pairs/synthetic-summary.json)
separates sampled results from targeted review. In the sample, 5,134 passed both,
680 split and 186 failed both. The models share a family. Neither agreement nor
these unweighted counts establish a population error rate. Both caught 190
injected arithmetic errors and 57 simple translation defects and accepted 19
clean translations. In the separate DaLA controls both accepted only 40 of 50
clean sentences. Native and external factual verification remain open.

Across all 75,000 math and code conversations, 1,850 exposed possible generator
fields before Python blocks and 12 had syntax flags, with 1,858 distinct cases.
The scan parses code without executing it. Another scan flagged 16 of 50,000
tool dialogues for mentioning missing arguments early, including guesses.
There were 30 number placeholders and 35 damaged Unicode flags. Hold the full
conversation for these risks and joint rejections. Neither of the two Gemma
Nynorsk rewrite proposals was admitted. One retained “til rådighet” despite
passing second-model review. V3's 70,000 Faroese conversations remain held
pending native qualification. V4 retains 803,243 conversations across the
other 18 languages, removing 1,757 additional conversations.

## Exposure relative to v3

The revision changes only DaLA and DFM12 synthetic indices. Each epoch loses
5,731,221,299 sampled tokens. Most of the reduction comes from class balancing.
The total is 153.339 billion tokens per epoch on average. Equal label counts
apply to examples. They do not imply equal loss contributions for variable-length
corrections or calibration at deployment.

| Pool | V3 assistant targets | V4 assistant targets | V3 response tokens | V4 response tokens |
| --- | ---: | ---: | ---: | ---: |
| DaLA | 113,004,878 | 53,871,676 | 2,332,368,762 | 1,064,600,904 |
| DFM12 synthetic | 1,451,005 | 1,449,176 | 175,621,988 | 175,030,476 |

## Reproduction and safeguards

From the repository root, run each module with `python -m scripts.dfm16_pairs.NAME`
in this order, substituting each name below. Use the existing v3 indices and
the original epoch inventories. Keep frozen decision files for exact replay.

1. Run `index`, `features`, `pairs`, `exact`, `corruption` and `project`.
2. Run `synthetic`, `link_synthetic`, `arithmetic`, `leakage` and `serialization`.
3. For fresh inference run `controls`, `contrast`, `language_review`, `review`
   and `repair` through the [shared pipeline](shared-audit-pipeline.md).
   Each journal permits one writer. Concurrent use of the same journal produced
   a lock error. Running again after the writer finished reused its decisions.
4. Run `policy`, `build` and `verify`. Preserve the files under
   `data/dfm16/quality-revision/pairs`. Each policy entry addresses the same
   index in `targets.npy`. Decode overlapping flags with
   [bits.json](../../data/dfm16/quality-revision/pairs/bits.json). Each epoch's
   excluded indices address v3. The build compares all surviving arrays with
   filtered v3 and checks source inventory totals. The [verification receipt](../../data/dfm16/quality-revision/pairs/verified.json)
   records the policy digest and independent response offset checks.

5. Run `freeze` once after verification. Check the original manifest using
   `sha256sum --quiet -c data/dfm16/quality-revision/pairs/SHA256SUMS`
   before replay. Rebuilding the policy from existing decisions requires no
   model calls. A new review can change the votes and needs a separate output
   directory to preserve the original decisions.

Before release, assess the cost of the sampling changes, review uncertain
language cases, repeat evaluation overlap checks and qualify packing. Keep
the three review epochs isolated from production scheduling.
