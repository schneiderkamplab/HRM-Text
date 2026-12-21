---
type: Report
title: DFM16 quality revision against the full DFM15 parent
description: Reversible review build, sampled exposure, DaLA class distributions and judge calibration.
tags: [dfm16, data, quality]
status: draft
last_updated: 2026-12-13
confidence: high
---
# DFM16 quality revision against DFM15

On December 12 the user clarified that **DFM16 is the revision target**. The
[full DFM15 baseline](dfm16-current-inventory.md) remains the comparison parent.
Preserve the historical DFM16 release, all addenda and original DFM15 data.
The [Prelude regression study](prelude-dfm15-sft/paired-regression.md) uses a
different, decontaminated derivative. Its regressions motivate tests but cannot
measure the quality change from DFM15 to DFM16.

## Review build

Local work is under `data/dfm16/quality-revision/`.
The independent index build `sampled_dfm16_review_v3` uses the final December 8
Silo Finnish backing by symlink. Keep that backing immutable. This is sampled
exclusion only. The physical token store retains excluded data and is unsuitable
for redistribution as a filtered corpus. The loader guard remains set to
`qualification_required=true`, `training_ready=false`. The chronology is DFM15,
initial DFM16, December 5 release, LumiOpen, Icelandic Dolci and Silo Finnish.

| Epoch zero | Assistant targets | Prompt plus response tokens | Response tokens |
|---|---:|---:|---:|
| Full DFM15 | 408,412,700 | 134,516,630,734 | 47,762,463,806 |
| DFM16 additions | 21,633,723 | 24,610,468,269 | 18,350,672,544 |
| Original DFM16 with addenda | 430,046,423 | 159,127,099,003 | 66,113,136,350 |
| Inherited quarantine | 122,881 | 56,247,674 | 15,028,399 |
| DFM16 row quarantine | 32 | 18,415 | 12,466 |
| Review v3 | 429,923,510 | 159,070,832,914 | 66,098,095,485 |

The [ranked additions](../../data/dfm16/quality-revision/additions-ranked.csv)
show UltraData and Silo Finnish thinking contribute 41.0% and 30.0% of new
response tokens. Prioritize both for further review. All 165 additions have
samples. There are 7,589 examples from 154 packages spanning 150 addition
entries, plus 723 sampled targets from the 15 initial entries. The separate
parent sample contains 10,750 targets across 209 groups including all 19 DFM12
synthetic languages. Target histories include context visible to the model.
They may omit future turns. Counts of targets include repetitions and multiple
assistant turns per conversation. Sample availability does not imply review.

* Temporarily withhold all six DFM12 Faroese multilingual synthetic shards.
  The pinned export contains 70,000 conversations. The scan found private-use
  characters in 29 of 6,000 math/code prompts. One requested a boxed answer
  with leaked placeholder delimiters around “number” even though 1496 was
  correct. Do not equate quarantine size with confirmed errors.
* Withhold seven DFM16 synthetic Faroese-to-English examples whose answers
  supply years absent from their source. Keep legitimate expansions of written
  decades out of automatic removal. The operator's [Baldur route](https://www.ferja.is/en/our-ferries/baldur/price-list)
  also contradicts the Icelandic EuroMultiSynth answer in upstream row 91128.
  V2 superseded the seven-row v1 draft by withholding this eighth example.
* V3 supersedes v2 after a fresh sample exposed the phrase “Við deilum
  therefore” in an Icelandic calculation. The scan of all 83,803 Icelandic
  EuroMultiSynth answers flagged 1,311 with possible English connectives.
  Quarantine only the 24 exact phrase matches from that screen. One answer
  included “therefore by” and others also had inflection errors, so a global
  replacement is insufficient. V3 fresh draws of 100 surviving rows from
  each affected addition had 200 distinct response offsets, intact end markers,
  no replacement characters and no recurrence of the phrase. These limited
  checks establish neither language quality nor correctness.
* Each epoch records exact added-row decisions and zero-based original row
  indices. Rebuilds filter either instruction or response overlap with the six
  ranges. Only bit 2 of the draft interval masks is a quality decision. Bit 1
  records a comparison with the separate Prelude removal policy. No other
  inherited removals were imported. Category indices exist only in epoch zero.
  Verify the 122,913 exclusions per epoch against the independently derived
  readback receipts. Row IDs refer to the unmodified final DFM16 epoch.

## Prior audit coverage confirmed December 13

**Superseded** — the earlier priority for deeper review based on volume alone.
Both sources completed candidate audits. Any further checks should measure
residual errors on accepted material before deciding whether to repeat an audit.

| Source | Candidates | Accepted | Rejected | Invalid or unresolved |
|---|---:|---:|---:|---:|
| [UltraData](dfm16-current-inventory.md#ultradata-accepted-only-preparation-2026-11-30) | 9,708,091 | 8,595,404 | 1,112,656 | 31 |
| [Silo Finnish](../../data/dfm16/silo-finnish-20261208/audited.json) | 4,602,901 | 3,895,594 | 707,302 | 5 |

UltraData accepted conversations produced 8,599,554 targets before overlap
reconciliation and 8,598,618 sampled targets. Silo Finnish direct and thinking
[packages](../../data/dfm16/silo-finnish-20261208/integration.json) account
for 3,895,594 sampled targets. The December 12 Gemma target screen covered
other families. The 100 samples drawn per source here span direct and thinking
packages and do not constitute a second full audit.

## Calibration and triage

The shared binary audit pipeline used the user-supplied gateway. On ten
constructed defective translations and seven selected unsupported-year cases,
the general prompt accepted 4 and 6 respectively for Gemma 31B, 2 and 6 for
Gemma 26B-A4B, and 5 and 7 for Mimir v1.8. The fidelity-specific prompt
accepted 0 and 0, 0 and 0, and 3 and 6 respectively. On ten constructed
clean examples it withheld 0, 1 and 0. These are tiny development controls.
The seven real cases informed prompt design. No judge is qualified for unattended
admission. On 300 additional random translations outside the year flags,
the Gemmas rejected 65 and 52 respectively. These are leads for adjudication.

The [separate target screen](../../data/dfm16/quality-revision/screen-counts.json)
covers 2,737 cases. Both Gemmas accepted 2,308, disagreed on 337 and rejected
92 together. Inspect Icelandic EuroMultiSynth (13 joint rejections in 50)
and Faroese Multi-Zebra (15 in 94). All 94 Faroese puzzles passed JSON and
attribute checks. A jointly rejected example with a Spanish teacher in house
one satisfies the decisive constraints. Structural validity alone cannot
verify all reasoning. Manual notes in `manual.jsonl` are provisional selected
cases. Independent native review and generator provenance checks remain open.

## DaLA class imbalance

The [epoch-zero census](../../data/dfm16/quality-revision/dala-labels.csv)
checked all 39,779,854 DFM12 and compact DFM13 v2 acceptability answers against
the tokenizer, including end markers. DFM12 had 50.64% “no” and v2 had 84.34%.
The Faroese v2 baseline had 697,885 “no” and 3,299 “yes” (99.53% negative).
Lithuanian was 91.52% negative and Albanian 90.09%. No label was changed.
The separate experimental `balance-held-out.npy` indexes review epoch zero.
It equalizes the two classes within each v2 subset by seeded subsampling,
holding out 19,491,876 majority targets. Its 58,475,628 response tokens must
be accounted for in matched-budget comparisons. Do not apply those coordinates
to other epochs or the differently tokenized Prelude run.

## Reproduction and limits

From the repository root run each module using `python -m scripts.dfm16_quality_NAME`
with the indicated suffix in place of NAME.

1. Run `inventory`, `targets`, `packages`, `candidate`, `icelandic`, `build`, `verify`, `fresh`,
   `report`, `dala`, then `balance`. Run `report --bundle` after the review steps to create `review-evidence.zip`. The build resumes completed epoch receipts.
   Verify before relying on them. The verifier compares every saved index
   against the original epoch, rederives exclusions and checks the backing.
2. Run `faroese` redirecting stdout to `data/dfm16/quality-revision/fo.jsonl`,
   then `scan`, `structure` and `notes`. The two network modules `judges` and
   `screen` use the shared pipeline and resume by content hash. The sampling
   seed strings retain the original project label for reproducibility.
3. For the distinct Prelude study run `exposure` and `replay`, then `replay TAG`
   for base, 50, 100, 150 and 200 with CUDA hidden. Use the euroeval environment
   for `score`. It reports only shared IDs. The base snapshot's original
   generation configuration uses incompatible EOS settings. The initial
   native-template diagnostic is isolated. Compare using the common adapted
   tokenizer, template and stop IDs 2, 4 and 15. Of 1,791 matched prompts,
   ScaLA-sq, Faroese semantic relations and FoSent yielded 64, 87 and 40.
   The other eight tasks yielded 200 each. EuroEval fallback labels may
   conceal malformed outputs. Inspect schema and cap counts separately.

On all 64 matched Albanian prompts, 50K predicted “jo” 35 times, 100K
64 times, 150K 62 times and 200K 64 times. On 200 Lithuanian prompts the
corresponding “ne” counts were 41, 103, 186 and 193. All these fine-tuned
answers met the JSON contract. The two shifts have different timing.
On December 13 the [completed replay report](../../data/dfm16/quality-revision/replay/scores.json)
confirmed all 1,791 prompts paired across five checkpoints. Luxembourgish
acceptability fell from 127/200 correct at 50K to 57/200 at 100K. Danish
ScaLA fell from 158/200 at 150K to 130/200 at 200K. These counts use
EuroEval extraction including fallback labels. The base often runs to the generation cap.

The median of the archived 10,000 updates starting at step 62,000 was 2.233 s
on eight GPUs. Five arms of 5,000 updates each would cost about 124 GPU-hours
before evaluations, export, startup and offload. Extending all five through
100K from 50K would cost about 1,240 GPU-hours. No training was launched.
This draft still requires fresh overlap checks, independent language and
repair validation, final sampling and packing qualification, and scheduler
preparation. No causal quality gain has been demonstrated.
