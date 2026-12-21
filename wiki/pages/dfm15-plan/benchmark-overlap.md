---
type: Runbook
title: DFM15 evaluation overlap audit
description: Reproduce the receipt-derived benchmark inventory, partition scan, and selection evidence for the original DFM15 mixture.
status: draft
confidence: high
last_updated: 2026-12-09
tags: [dfm15, evaluation, contamination]
---

# DFM15 evaluation overlap audit

The original DFM15 step-550,000 snapshot under
`logs/scheduler/B_dfm15_gemma4_epoch1_20261103` enumerates 441 suite/task
combinations. Its pilot contains the following distinct records.

| Runner and task | Scored | Demonstrations |
| --- | ---: | ---: |
| Standard MMLU | 14,042 | 282 distinct rendered items |
| DFM MultiWikiQA, Danish | 2,048 | 0 |
| EuroEval MultiWikiQA, Danish | 256 | 0 |
| DFM DaLA and GEC DaLA | 2,048 and 1,024 | 0 |
| DFM DaLA v2 and GEC DaLA v2, Danish | 2,000 each | 0 |

DFM MultiWikiQA used the public-source reconstructed test split. EuroEval used
the mini validation Arrow cache at revision
`c3e8cd6dc3f9a880cc890d350b2529275737ddd1`. Its 256 questions share 204
article identifiers. The audit uses validation row position plus article ID
and checks both question and passage against the recorded requests.

The transferred backing has 264,134,952,845 int32 tokens. Source ownership comes
from the [complete recovered range manifest](../dfm15-metadata-routing-sidecar.md).
The three epoch joins use independent instruction and response ranges, including
repeated selections. Checkpoint-specific exposure also depends on training
progress and sample ordering.

Run from the repository root with the HRM Python environment. Each audit output
directory holds one benchmark manifest. Supply a separate output directory
and `--full-registry` when preparing the wider registry.

```bash
audit=outputs/dfm15-contamination-audit
python -m scripts.dfm15_audit.manifest "$audit"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false \
  python -m scripts.dfm15_audit.scan "$audit" --near --calibrate
```

The calibration includes the coordinator in the 256-process budget. It uses
256 disjoint 131,072-token windows. Pool startup, cache warmth and shared
storage affect its estimate. Use the recorded worker count with
`python -m scripts.dfm15_audit.scan "$audit" --near --workers N`.
Resuming requires the same partition boundaries. The initial December 6 pilot used
1,048,576-token partitions up to offset 16,777,216, then 16,777,216-token
partitions from that offset. The byte-fallback repair restarted the full
pilot in 16,777,216-token partitions from zero. Each completed partition has a SHA-256 receipt.

```bash
python -m scripts.dfm15_audit.report "$audit" "$identity"
python -m scripts.dfm15_audit.review "$audit"
```

The report accepts partial scans and records every unscanned interval.
`evidence.jsonl` contains benchmark fields and token coordinates.
`epoch-occurrences.csv` identifies individual selected rows.
`coverage.csv` distinguishes task gaps and partial searches. Review stem-only
overlap, common phrases, and near matches before drawing conclusions. The
near matcher retrieves up to four distinctive four-word anchors per field and
verifies the entire field by character similarity. It has limited recall for
short sentences, truncations, translations and substantial paraphrases.

## Verified partial results on December 6

Two source-targeted windows plus the first 16,777,216 tokens covered
50,331,648 stored tokens. In the Danish MultiWikiQA training shard, all
2,048 DFM test items and 245 of 256 EuroEval validation items had the question
and passage in a selected training instruction and an expected answer in its
paired target. These are lower bounds from physically located examples.
The eleven remaining EuroEval items had shared passage evidence in those
windows. Sample-selection rows establish scheduled exposure across DFM15
epochs. They do not identify which examples a particular checkpoint consumed.

The targeted windows contained verified selected answer supervision for 7,554
of the 14,042 scored MMLU items and 277 of the 282 distinct demonstrations.
Natural Instructions MMLU data uses inline options such as
`(A)text (B)text`. Match their texts before interpreting a target letter.
The Gemma byte fallback decoder can emit one replacement character per invalid
byte token. The scanner verifies reconstructed text against the pinned decoder
before mapping character evidence to token spans.

The wider manifest recovered 492,871 records across all 441 suite/task
combinations. Two item-level gaps remain in that inventory: a whitespace-only
SentiNews validation record and a Hungarian IFEval test row whose text could
not be reconciled to a submitted request.

## Combined registry run

The combined run uses one index for all 441 suite/task combinations and keeps
each physical field occurrence once. Each registry field links back to every
associated benchmark item. The 256-window calibration produced identical
partition checksums with 16, 32, 64, 128 and 254 workers. The coordinator and
driver occupy the two other process slots. The selected pool had 32 workers.
The measured rate of about 6.12 million tokens/s gave a 12-hour scan estimate.
The estimate excludes epoch joins and evidence verification.

```bash
python -m scripts.dfm15_audit.run outputs/dfm15-contamination-registry \
  --full-registry --prepared
```

Omit `--prepared` to regenerate the manifest from the step-550,000 snapshot.
`run.json` records the current phase and matcher identity. Receipts under
`partitions/<identity>/` give each finished interval, runtime and checksum.
The driver locks its output directory, verifies the completed interval
coverage, joins all three epochs and publishes `coverage.csv` and
`evidence.sqlite`. The latter exposes the item-level `matches` view,
one-to-many `selected_matches` view, decoded answer witnesses and benchmark
fields. A same-identity rerun reuses finished partition and publication work.

The combined matcher searches whole lines for fields of eight characters or
fewer and for punctuation-only fields. It retrieves complete MMLU option
lists independently of the stem. Longer near-match fields use an anchor's
position to estimate alignment and check the whole field. Long truncations
and translations remain outside the verified recall envelope. Answer
verification requires a replayable selected input and target. Very short
isolated labels remain candidates for review. The evidence table distinguishes
role in the stored text from assistant history and target in a selected row.

For example, the following query returns saved witnesses for scored Danish
DFM MultiWikiQA items. The interval coordinates index the shared token array.

```sql
SELECT benchmark_id, source, token_start, token_end, witness_epoch,
       witness_row, selected_target
FROM matches
WHERE task = 'multi_wiki_qa' AND use = 'scored'
  AND review_status = 'verified selected answer';
```

### Traced example from MMLU astronomy

The scored Andromeda distance question appears in the astronomy test receipt
and in Natural Instructions task 666. The upstream
[task definition](https://github.com/allenai/natural-instructions/blob/master/tasks/task666_mmmlu_answer_generation_astronomy.json)
attributes the task to MMLU. Line 4 of the acquired
`train/task666_mmmlu_answer_generation_astronomy_train.jsonl` contains the
question, four options and target C. Its file hash matches the
`Muennighoff/natural-instructions` acquisition in the DFM9 lock at revision
`a29a9757125f4bb1c26445ad0d2ef7d9b2cc9c4c`.

DFM9 converted the task definition and inputs to a direct instruction and
copied the target to the response. The DFM10 and DFM11 tokenized shard paths
both resolve to DFM9's original shard. All 27,397 tokens match DFM15's
inherited interval [214373165766, 214373193163). The instruction and target
were selected together in epoch rows 302739271, 6953926 and 374280602 for
epochs 0, 1 and 2 respectively. The three response tokens are C, turn end,
and newline. The replay record at
`outputs/dfm15-contamination-audit/mmlu-andromeda.json` includes the full
evaluation prompt, decoded training instruction, target and source provenance.

The stratified pilot review found that two Danish QA near matches changed
*fødested* (place of birth) to *fødselsdato* (date of birth) for
the same named person. DaLA near matches included grammatical changes such
as *Solet* versus *Solen*. Treat similarity as retrieval evidence only.
Selected MMLU responses can also contain a common stem phrase incidental to
the training target. The review decisions and exact spans are in
`outputs/dfm15-contamination-audit/pilot-review-sample.json`.

### Archived MMLU predictions checked on 2026-12-06

All 14,042 archived prompts and gold records at XL steps 3,750,000 and
3,850,000 matched the audit edition item by item. Using the validated
sample's 7,554 question, choices and correct-target witnesses, step
3,750,000 scored 5,312/7,554 on verified overlaps and 4,313/6,488 on
items without a verified overlap. Step 3,850,000 scored 5,347/7,554
and 4,361/6,488 respectively. Both comparisons use stored
`scoring_generation` against the gold answer. The release step is
3,800,000. See [checkpoint provenance](../benchmark-charts.md) and
`outputs/dfm15-contamination-registry/validated-sample/archived-mmlu-split.json`.

Prelude SFT step 150,000 has all four original MMLU generation shards in
the Mimir2 return campaign. All 14,042 prompts and gold records matched the
archived XL edition. The same DFM15 overlap split gives 5,469/7,554 versus
4,472/6,488, with 9,941/14,042 correct overall. Removing verified overlaps
reduces pooled accuracy by 1.87 percentage points. The archived merged
metric is 71.28%. The counts, merged metric and predictions are under
`outputs/dfm15-contamination-registry/validated-sample/prelude-sft-150k/`.
Giving each of the 57 subjects equal weight yields 71.77% on verified
overlaps and 72.07% on the remaining questions. Both groups cover all
subjects. The pooled advantage reverses under subject weighting.

On 2026-12-06 the Mimir node archive supplied the exact XL release step
3,800,000 predictions at `logs/eval/dfm15_XL/step_3800000/standard_shards/MMLU`.
This supersedes the earlier local-only availability finding. All 14,042
prompts and gold records matched the audit edition. Giving all 57 subjects
equal weight, accuracy was 69.77% overall, 70.17% for verified overlaps
and 67.50% for remaining items. Removing overlaps therefore lowers the
score by 2.27 percentage points. Per-subject counts and accuracies are in
`outputs/dfm15-contamination-registry/validated-sample/mimir-v1.8-3800000/subject-scores.csv`.

The combined registry already covers the underlying tasks for the 57 distinct
metric keys in the headline definitions, including the separately registered
DFM Danish IFEval runner. Danish, English, Math/Code, Overall and suite
aggregation require no additional corpus pass. On December 6 the sustained
calibration superseded the short-window recommendation of 32 workers. The
run resumed with 220 workers using the same verified partition receipts.


## Completed verification on December 6

The final [evaluation dataset report](contaminated-evaluation-datasets-2026-12-06.md) supersedes the pilot counts and provisional score splits above. All 15,744 partitions and three epoch joins are complete. Verification used 64 CPU workers, one evidence writer, and 5,502 disjoint item and corpus-position ranges per pass. Splitting common prompts across physical spans removed the serial bottleneck. Use `DFM15_AUDIT_VERIFY_WORKERS=64` with the full-registry driver to select parallel verification. A separate evidence database records completed ranges so a retry can reuse them.


## Decontaminated derivative feasibility, December 6

A read-only baseline preview combined selected-answer witnesses, stored-answer
witnesses and recorded paired-input matches across all benchmark item uses,
including demonstrations. It expanded 36,009 distinct evidence spans to
whole BOS-delimited training examples within their source boundaries. Merging
adjacent and overlapping removals gave 14,911 intervals covering 9,907,622
stored tokens. Dropping every epoch row whose instruction or response
intersects those intervals would remove 51,968 / 51,986 / 51,962 rows in
epochs 0 / 1 / 2 respectively. This is a feasibility measurement. The
corpus also contains passage-only matches, and the final removal policy
determines the size of the derivative. [Preview counts](../../../outputs/dfm15-contamination-registry/decontamination-baseline.json) · [Original-coordinate intervals](../../../outputs/dfm15-contamination-registry/decontamination-baseline-intervals.npy)


### Additional removal for verbatim passages and long questions

The December 6 read-only comparison used exact raw-text matches for scored
items and demonstrations, then removed whole examples and counted every
intersecting scheduled row across three epochs. Full passage/context matches
were eligible at any length. The main question/prompt cutoff was at least
20 words with at least eight distinct case-insensitive words. Source texts for
EuroEval reading comprehension and summarization count as passages. The
calculation deduplicates overlaps between passage, prompt and baseline matches.

| Additional rule | Additional stored tokens | Additional rows in epoch 0 |
| --- | ---: | ---: |
| Passages | 48,029,537 | 128,792 |
| 20-word prompts | 20,127,672 | 27,460 |
| Passages and 12-word prompts | 106,527,168 | 223,988 |
| Passages and 20-word prompts | 67,257,769 | 154,563 |
| Passages and 32-word prompts | 59,759,540 | 142,321 |

[All epoch counts](../../../outputs/dfm15-contamination-registry/verbatim-removal-impact.json) · [Measurement script](../../../scripts/dfm15_audit/removal_impact.py)

## DFM XL training handoff (2026-12-06)

The three-epoch DFM-Mimir-v1.8-decontaminated run uses the replacement dataset with policy `combined_20_no_agreement_sources`. The earlier `combined_20` publication is superseded for this run. Both generations have three epoch directories. Check the policy and the zero source caps in `validated.json` before using packing counts to set BP warmup and LR decay boundaries. The [scheduler preparation script](../../../logs/repairs/dfm15-xl-decontaminated/prepare.py) checks the row and token totals for each epoch, uses eight ranks and two accumulation microbatches, and builds one full evaluation block per epoch.

On December 6 the requested 50K full-evaluation cadence superseded the epoch-only evaluation plan. The active DFM authority is `logs/scheduler/DFM-Mimir-v1.8-decontaminated-50k`, with full evaluations at every multiple of 50,000 and all three epoch ends. The coordinator reattached to the original supervisor and submitted the additional boundaries to the live trainer.

## Humanity’s Last Exam text-only test split

On 2026-12-09 a separate scan covered all 264,134,952,845 original DFM15 tokens and all 2,158 public HLE questions without an image (revision `5a81a4c7271a2a2a312b9a690f0c2fde837e4c29`). One complete chemistry question matched verbatim, HLE ID `66ecddac93c4bf17acb6c106`. The repaired Sapient SciBench training source contains its 36-token question at original offsets [214491945980, 214491946016). Each original epoch selected it once as an instruction paired with the HLE answer (zero-based sample rows 393319632, 242738342 and 173986233 respectively). The derivative’s removal interval [214491945822, 214491946048) fully covers the only occurrence.

A case-folded, whitespace-insensitive search also checked 513 multiple-choice stems, 2,128 full supplied rationales of at least 64 normalized bytes, and the HLE canary. Only the chemistry question matched. A separate exact-token search found partial runs of at least 48 tokens for 11 other questions. The largest fraction shared by any one run was 226 of 603 tokens. These fragments alone do not establish question-and-answer exposure. Paraphrases and the 342 image-dependent questions were outside this check.

The scan logs, query-ID map and candidate offsets are under `outputs/dfm15-contamination-registry/hle-text-only/`. [Public HLE dataset](https://huggingface.co/datasets/cais/hle)

### Assessment of surviving HLE fragments

Coverage counts distinct HLE token positions across all surviving exact runs of at least 48 tokens. Different runs may come from different training examples. IDs use the pinned public split.

| HLE ID | Covered / question tokens | Assessment | Evidence |
| --- | ---: | --- | --- |
| `66ed458ed841eb51a985ca8d` | 187/520 | Programming precursor | Bit++ statement and execution rules recur in coding data. HLE adds program review and resource bounds. |
| `66eeea0187ec4a6a04092e78` | 49/413 | Programming precursor | The single-entry matrix contest problem supplies the input description. HLE generalizes the matrix and asks for a minimum-memory implementation. |
| `66f28a89f1256af80477e15d` | 66/963 | Programming precursor | The Theatre Square paving problem appears inside a larger code-analysis task with changed constraints. |
| `66f5fd3235147083021a66c6` | 52/151 | Incidental | A standard bivariate cubic expansion appears in an unrelated coefficient-counting discussion. |
| `6713c9a779d53f49034d45a0` | 347/653 | Incidental | Common integer sequences account for long token runs. |
| `671bb0b0863984716ffe8850` | 76/475 | Shared passage | Hebrew training text contains the marked biblical verse underlying one of two stress-analysis questions. The shared verse supplies relevant diacritics. |
| `6720e064a9e1d1cc990cc8e0` | 452/603 | Answer-relevant supervision | Tasksource CONDAQA includes both candidate documents and labeled comprehension examples about the very fact varied between them. HLE asks for a document ranking. |
| `6726c7e9d2ad475e400669c7` | 104/888 | Incidental | A numbered 5-by-5 grid supplies coordinate labels. The hit does not demonstrate the requested grid transformation. |
| `672e24f117ed86a6ef9def55` | 73/557 | Programming precursor | The word-abbreviation rule and examples recur in coding data. HLE changes the length condition and asks about a specific C implementation. |
| `672f6cfd609b665328565e5c` | 185/228 | Programming precursor | Most of the case-insensitive comparison contest statement recurs. HLE adds a minimum-memory question. |
| `672f72e3609b665328565e6b` | 173/297 | Programming precursor | The sum-sorting contest statement recurs. HLE changes the allowed digits and asks about minimum memory. |

All 11 items have a surviving fragment inside an actual DFM15-decontaminated epoch-0 sample. Sample row and instruction/response evidence is in `outputs/dfm15-contamination-registry/hle-text-only/fragment-epoch-0-examples.tsv`.

### HumanEval near-match review

The near-only counts cover 17 distinct underlying HumanEval IDs. Both task renderings flagged 68 and 152. HumanEval alone flagged 81. HumanEval+ additionally flagged 3, 11, 24, 27, 63, 82, 88, 100, 101, 126, 139, 148, 153, and 154 as near-only. This classification is per rendering. The near matcher requires a normalized whole-prompt fuzzy ratio of at least 88/100. Representative spans reproduce recognizable benchmark problems, including docstrings with corrupted spelling submitted for correction, altered type names, function signatures, and worked examples. Each listed task/item has a fully selected near span in original DFM15. All recorded near-only spans for these items are disjoint from the decontamination removal intervals. This verifies survival in the derivative backing. Paired correct implementations and derivative epoch selections were not established by this check.
