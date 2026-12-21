---
type: Report
title: MTC v1, v1.5 and v1.8 benchmark overlap audit
description: Positive overlap evidence for MultiWikiQA and Danish treebank-derived evaluations, separating upstream sources from retained training examples.
status: stable
confidence: high
last_updated: 2026-11-19
---
# MTC benchmark overlap audit

The user requested an overlap audit, independent of output-format scoring.
The [Munin 2.0 release note](https://foundationmodels.dk/news/2026/11/18/munin-20-release-note.html)
compares **Mimir v1.5**, not all three releases, and reports roughly95% QA
question/answer overlap and near-complete grammatical DaLA/ScaLA overlap.
Its public prose does not specify sufficient matching/normalization details
or publish item-level matches to reproduce its exact scan. This audit uses
explicit methods and preserves positive item-level evidence.

## Release mapping and scope

MTCv1=DFM8, MTCv1.5=DFM11, MTCv1.8=DFM15. Direct reconstruction manifests and
matched full-array receipts exist under `/work/dfm/Mimir/MTCv*/` and
`builds/MTCv*-direct/verified.json`.
MTCv1.8 incorporates the verified v1.5 sampled rows with additions; its
reasoning repairs do not target the QA/transformation sources examined here.
The model checkpoints have a longer continual-training history; corpus
membership does not itself establish when an individual checkpoint consumed
an item or the causal effect on its score.

## MultiWikiQA: direct question–answer reuse

Source:
`data/converted_sources/oliverkinch_multi_wiki_qa_high_quality/da/train-00000-of-00001.parquet`.
There are4,767 converted QA rows,4,594 of which survive the4097-token sampler.
Decoded retained instruction and response token spans reproduce these counts:

```text
Evaluation split                 Matches/total   MTCv1   MTCv1.5   MTCv1.8
EuroEval test                    1945/2048        ≥94.97% ≥94.97%   ≥94.97%
EuroEval validation               245/256         ≥95.70% ≥95.70%   ≥95.70%
Current dfm-evals custom test     2048/2048        100.00% 100.00%   100.00%
```

Questions and at least one reference answer match after whitespace
normalization; matching a context passage alone does not count. The first two
rows are positive lower bounds from this source, not claims that no other
source contains the remaining items. Both cached EuroEval dataset revisions
produce the same source-match counts. Actual current-harness logs contain
2,048 unique matched sample IDs. Its seed4242 mini split is constructed from
the **train split of the very same public source**, not EuroEval's frozen
split. Calling this split `test` did not make it held out from MTC.

The QA task has identical token arrays in the two checked source trees,
repeat10 and no per-file selection cap; complete retained-row permutations
are consumed by the sampler. v1.8 inherits these rows unchanged. These are
corpus-exposure findings, not merely downloaded-file matches.

## DaLA, ScaLA and GEC: distinguish upstream from final mixture

The cached `giannor/dala` and `EuroEval/dala` test rows are identical.
DaLA and ScaLA have the same1,024 grammatical test sentences but different
corruptions. Thus their positive grammatical matches are overlapping evidence,
not independent leaked examples.

Two matching rules were evaluated: (1) collapse whitespace, preserving case
and punctuation; (2) remove non-word characters and lowercase. The second
rule can erase punctuation-only corruptions; its counts must not be described
as literal byte matches or used as evidence of identical incorrect labels.

```text
Test subset (1024 items each)       Upstream treebank       Retained common sources
                                   Whitespace / normalized Whitespace / normalized
DaLA grammatical                    895 / 1013              ≥461 / ≥514
ScaLA grammatical                   895 / 1013              ≥461 / ≥514
GEC-DaLA clean references            892 / 1014              ≥498 / ≥542
```

Upstream is the536-document DynaWord `depbank/depbank.parquet` component.
The near99% result is reproducible **there**, but that component's presence
on disk is not proof that all of it survived final corpus selection.

For retained-source evidence, scanned924 pinned source shards:11 DynaWord
transformation shards,4 Oliver Kinch instruction files, and909 Danish-linked
transformation shards. Verified their source hashes, then decoded retained
instruction/response spans from61 candidate tokenized tasks, applying the
actual4097-token filtering/truncation rules. A second58-task pass isolates
transformation tasks retained in both v1 and v1.5: all five token/index arrays
are identical across those two trees, the prefixes use repeat3 without caps,
and v1.8 preserves those rows. This establishes the common lower bounds in
the table for **all three releases**. Other source families and v1.5 additions
were not exhaustively searched, so unmatched examples are **not certified
clean** and these numbers do not refute a larger whole-corpus overlap.

The broader v1 retained pass found474/529 grammatical matches and503/547 GEC
reference matches (whitespace/normalized). Do not transfer those exact counts
to v1.5: the old Oliver Kinch instruction prefixes have `max_per_file: 0` in
DFM11 and are replaced by repaired sources. Keeping their tokenized files does
not mean they are selected. This is why source files alone are insufficient.

The report's near-complete DaLA/ScaLA claim is independently reproduced for the
upstream treebank, but **not yet as a whole-final-mixture percentage**. Confirmed
retained exposure is at least50.20% of grammatical DaLA/ScaLA sentences and
52.93% of GEC references with normalization, or45.02%/48.63% with whitespace
normalization alone. No corruption–correction pair reuse is inferred from a
clean-reference match.

## Interpretation and receipts

MultiWikiQA in the current harness cannot measure held-out generalization
against these MTC releases. The three treebank tasks also have demonstrable
retained-text exposure. Report them as overlap-affected; an aggregate omitting
them is a useful sensitivity analysis. This audit does not measure the score
inflation or establish that remaining benchmarks are clean. No official
scores, CSV values, benchmark definitions or training data were changed.

Scripts, source snapshots, hashes, item-level matches, retained-token evidence
and summary JSON are in
`logs/diagnostics/mtc-overlap-20261119/`:

- `audit_sources.py`, `source-results.json`, `source-matches.json`
- `audit_qa_retained.py`, `qa-retained.json`, `qa-current-harness.json`
- `audit_training_text.py`, `audit_instruction_text.py`, `audit_transformation_text.py`
- `audit_retained_sentences.py`, `audit_shared_retained.py`, corresponding results/hits
- `audit_upstream_treebank.py`, `upstream-treebank-results.json`

Run QA with `dfm-evals/.venv/bin/python`; the other scans use
`/home/ucloud/miniforge3/envs/hrm/bin/python` (pyarrow, tokenizers, pyahocorasick).
The source audits are targeted, sequential CPU scans; no full sampled token
backing was streamed and no GPU training was paused for this audit.

## Historical wiki rationale and warnings (traced 2026-11-19)

The historical record documents deliberate source admission and some explicit
acceptance of non-held-out diagnostics. It does not establish an intention to
inflate results or knowledge of today's measured overlap percentages.

1. [Oliver Kinch source policy](data-mix-policy/oliver-kinch-source-policy.md)
   (reviewed May21) explicitly admits Wikipedia-derived
   `multi-wiki-qa-high-quality-subset` as public Danish QA. The rationale is
   useful Danish instruction material with public provenance, not a certified
   disjoint evaluation split. [DFM4 sampling history](data-mix-policy/dfm4-paragraph-reordering-and-summarization.md)
   records repeat20 reduced to10 on June1. The [June22 DFM6 analysis](dfm6-plan/dfm6-multiwikiqa-early-checkpoint-behavior.md)
   explicitly recognizes that the same named QA source is trained with
   repeat10 while interpreting MultiWikiQA evaluation scores. This establishes
   known source reuse, not a historical item-level95% overlap measurement.
2. The [DFM10 source review](dfm10-plan.md) explicitly warns that additional
   MultiWikiQA and synthetic-hallucination derivatives overlap the existing
   evaluation and inherited Oliver Kinch subset. It blocks adding those new
   derivatives without a new decision; it does not record removal of the
   already inherited QA source. The current split-construction error is
   established by the code/token audit above, not by an earlier wiki admission
   that the custom test was100% trained on.
3. [DynaWord expansion policy](data-mix-policy/expansion-policy-for-common-pile-and-danish-dynaword-exports.md)
   (June18) preserves accepted seed rows and broadens source-balanced sampling
   across DynaWord components for denoising, span filling, continuation and
   paragraph reordering. Compact exports retain only `messages`, with provenance
   tracked in aggregate. This explains a route for shared source sentences and
   weakened per-row traceability; this page does not explicitly name depbank
   contamination or certify its absence.
4. [DFM8 linguistic acceptability/GEC decision](dfm8-plan/danish-linguistic-acceptability-and-gec-data.md)
   (July9) deliberately includes **all train/validation/test rows** of
   `giannor/dala_tv2r_it` and `giannor/gec_dala_tv2r_it` to improve grammar
   sensitivity. It explicitly requires labeling corresponding evaluations
   train-contaminated. [Build requirements](dfm8-plan/build-requirements.md)
   and [implementation gates](dfm8-plan/implementation-plan.md) repeat the
   labeling requirement and propose independent replacement diagnostics.
   **Scope caveat:** these are TV2R derivatives, not the dependency-treebank
   benchmarks audited above; this policy is evidence of intentional split
   inclusion and reporting requirements, not proof of the particular
   DaLA/ScaLA treebank overlap mechanism.
5. [DFM6 core direction](dfm6-plan/core-direction.md) requires inherited
   accepted families to remain unless explicitly removed for safety, quality,
   contamination or licensing. This helps explain persistence across releases.
   [Contamination planning](dfm6-plan/main-challenges.md) calls for practical
   held-out deduplication and split checks, but is not a completion certificate.
   The [August29 grounded-generation audit](mimir-v1-evaluation-gap-analysis.md)
   explicitly limits its decontamination to normalized exact matches for that
   new campaign; it does not retroactively certify the inherited corpus.

The evidence supports **source admission for training utility, inherited
retention, incomplete protection across independently assembled benchmark
splits, and reporting requirements that need to be carried into metric
interpretation**. Do not present licensing/source-quality review or a
campaign-specific decontamination pass as whole-corpus benchmark separation.

## Broader evaluation audit

See [other evaluation overlap](mtc-other-benchmark-overlap.md) for retained
standard MMLU, English HellaSwag, DANSK and Nordjylland findings, scoped
zero-hit checks, and reproducible artifacts.
