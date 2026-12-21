---
type: Report
title: Other evaluation overlap in MTC training corpora
description: Targeted retained-data overlap audit for standard MMLU, HellaSwag, DANSK, Nordjylland and other evaluation probes.
status: stable
confidence: high
last_updated: 2026-11-19
---
# Other evaluation overlap

Extends the [QA and treebank audit](mtc-benchmark-overlap.md). MTC v1 is DFM8,
v1.5 is DFM11, and v1.8 is DFM15. These are positive lower bounds, not a
complete corpus decontamination certificate. v1.8 findings below are inherited
v1.5 examples, not a fresh exhaustive scan of v1.8 additions.

## Confirmed retained examples

Exact means whitespace normalization only, preserving punctuation and case.

```text
Evaluation / matched content       MTC v1              MTC v1.5            MTC v1.8
MMLU question + all choices         Not established     ≥7128/14042 (50.8%) Inherits v1.5
MMLU above + correct answer         Not established     ≥7122/14042 (50.7%) Inherits v1.5
HellaSwag context + all choices     ≥512/10042 (5.1%)   ≥1278/10042 (12.7%) Inherits v1.5
DANSK test input                    ≥90/1024 (8.8%)     ≥51/1024 (5.0%)     Inherits v1.5
Nordjylland test article            ≥4/2048 (0.2%)      ≥4/2048 (0.2%)      Inherits v1.5
Nordjylland article + reference     Not established     ≥3/2048 (0.15%)     Inherits v1.5
```

**MMLU is standard MMLU, not MMLU-Pro.** The source is Natural Instructions
`posttrain_natural_instructions__train__task*_mmmlu_answer_generation_*`.
All 7,128 strict question-and-choice matches are in the actual DFM11 epoch-0
sample. For 7,122, retained training responses also give the benchmark-correct
answer letter after checking the option order. The initial punctuation-insensitive
candidate count was 7,137; this is superseded by the stricter counts above.
No corresponding match was found in the checked v1 candidate sources; that
is not proof that its entire mixture is MMLU-free.

HellaSwag uses the canonical 10,042-item English validation set. The v1 count
is verified against actual epoch-0 indices. The v1.5 count comes from the
uncapped, fully sampled 6,494-row Natural Instructions task1389 source.
Answer correctness was not counted for HellaSwag. Matching English items does
not quantify cross-language overlap in Danish HellaSwag.

DANSK measures sentence/input exposure, not reuse of NER annotations. Ignoring
case and punctuation increases the retained counts to 103/1024 for v1 and
60/1024 for v1.5. The decline reflects disabled old Oliver Kinch DynaWord
sources in DFM11; source-download overlap must not be copied between versions.
285 short DANSK test inputs were excluded by the minimum-20-normalized-character
rule. These results neither replicate nor refute another report's broader
DANSK contamination percentage.

Four Nordjylland articles occur in the active Oliver Kinch summarization
source. DFM11's repaired Nordjylland source additionally reproduces three
article/reference pairs. A fifth overlapping article is in validation.
The original Alexandra source being disabled does not eliminate the other
active source routes.

## Scoped zero-hit checks

The source scan covered 926 pinned files: Danish DynaWord transformations,
Oliver Kinch DynaWord instructions, 909 Danish-linked transformation files,
and two Danish summarization sources. Positive candidates were checked in
retained token spans under each version's active sampler policy; the repaired
Nordjylland and IFEval-verifier sources were additionally checked.

No matching inputs were found within that scope for Angry Tweets (EuroEval
2048 and paper 1047), SDU-Daisy (592), citizenship tests (525), Danish idioms
(808), IFEval-da (541), or Danish HellaSwag (2048). Short inputs were excluded:
32 EuroEval tweets, 16 paper tweets, 3 Daisy examples, and 5 citizenship questions.
The named English-source audit found no GSM8K test question matches (1319
probes) in its selected GSM8K sources. These are **scoped zero hits**, not
clean certificates: other sources, translations, paraphrases and partial
matches remain possible.

WMT, HumanEval/MBPP, MMLU-Pro, PIQA, Winogrande, ARC, BoolQ and other remaining
tasks have not received a comprehensive item-level audit here. A source name
or use of an official training split does not establish test contamination
or its absence.

## Score diagnostic, not causal attribution

The saved Mimir v1.5 2850K MMLU run can be aligned to all 14,042 canonical
items. Its official scorer uses the first uppercase character and assigns
0.25 to invalid predictions. Replaying that rule exactly reproduces the
published 67.4067084460903% score. The confirmed-overlap group scores 68.65%;
the group not matched by this targeted audit scores 66.13%. This difference
is not a causal estimate of contamination benefit: item difficulty differs,
and the unmatched group is not certified clean. Exact-letter-only scoring
would give 67.26% overall and must not replace the published metric silently.

## Historical policy context

The [existing rationale](mtc-benchmark-overlap.md) documents intentional
training-source admission, inherited retention and source-specific rather
than corpus-wide decontamination. Additional relevant precedents:

- [DFM10 plan](dfm10-plan.md): the earlier zero meaningful DaNE-to-DANSK
  comparison covered that source pair only; it did not cover DynaWord-derived
  sentences. The same page records zero identical Andersen train/validation
  chunks but all 71 validation works also represented in training chunks.
- [English recovery policy](data-mix-policy/english-eval-remediation-hypothesis.md):
  official benchmark training splits were admitted for capability recovery,
  with benchmark-adjacent labeling. Derivative instruction collections still
  require item-level held-out checks.
- [DFM10 reconciliation](dfm10-final-source-reconciliation.md): GSM8K/MATH
  test filtering of OpenMathInstruct2 is source-specific evidence.
- [Daisy candidate](dfm8-plan/danish-daisy-eval-candidate.md): Daisy was designated
  eval-only. Policy intent alone is not a measured absence of overlap.

## Reproduction and evidence

Artifacts and executable audit scripts:
`logs/diagnostics/mtc-other-evals-overlap-20261119/`.
`probes.json` pins probe paths and hashes; source manifest hashes were checked
against `/work/dfm/Mimir/MTCv1/direct-source-manifest.json`. Reconstruction
receipts under `/work/dfm/Mimir/builds/MTCv*-direct/verified.json` anchor corpus
identity. `retained-results.json` records active source policies and eligible
counts. Sampling checks respect 4097-token truncation and minimum response
length, and skip disabled sources.

- `source-results.json`, `source-hits.json`: source-level candidate evidence.
- `retained-results.json`, `retained-hits.json`: per-version retained Danish evidence.
- `english-epoch0.json`: actual sampled instruction offsets, checked against
  reconstructed source offsets and backing token-array sizes.
- `english-confirmed.json`, `english-exact-hits.json`: strict English matches.
- `mmlu-answer-check.json`: answer verification; intersect strict sampled IDs.
- `hellaswag-uncapped.json`: complete active task1389 overlap.
- `mmlu-stratified-official.json`: official-score replay and subgroup diagnostic.

Only audit artifacts and documentation changed. No training data, evaluation
scores, CSV exports or scheduler definitions were modified by this audit.
