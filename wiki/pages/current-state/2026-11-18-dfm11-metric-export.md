---
type: Report
title: DFM11 two-run metric export
status: stable
confidence: high
last_updated: 2026-11-19
---
# DFM11 two-run metric export


The requested comparison is Transformer48 causal/all-token
(`transformer48-dfm11-causal-alltokens-epoch1`) against the **later B
PrefixLM/target-only** recipe
(`B-dfm11-prefixlm-lrauto-bpwarmup-targetonly-epoch1`), not the original
full-backprop causal B described above. The later B recipe uses BP warmup
from 2 to 8 stack calls and LR-auto. Both selected runs reached the actual
first-epoch endpoint **393,997**; this supersedes the approximate 393,732-step
endpoint for completed-run reporting.

Saved configs and implementations establish 48 forward block applications
for each, but different attention masks, loss masks, backward schedules and
module learning rates. Thus this comparison measures complete training
recipes, not an isolated architecture effect or exact measured FLOP matching.
Transformer48 has 666,894,336 backbone / 1,203,765,248 total parameters;
B has 166,723,584 backbone / 703,594,496 total parameters. Embedding and head
are untied; gated attention projections are included.

For full metric exports, preserve original versioned namespaces, repeated
publications, and explicit optimizer-step coordinates. W&B `_step` is a
history cursor and must not be substituted for `train/step` or metric-scoped
`train_step`. The API's null placeholders represent absent keys; omit those
while retaining actual zeros. Separate current summary snapshots from history.
The requested deliverables are `/tmp/4danial.csv` and `/tmp/4danial.md`.

The export completed with **81,907 Transformer and 82,220 B history records**,
plus current summaries: **2,072,547 long-format metric observations** total
(305,299,701 bytes). Complete Parquet downloads
(`Run.download_history_exports(..., require_complete_history=True)`) reported
no live/unexported data or download errors. Sparse column-wise PyArrow reading
avoids the expensive null-cell conversion in `beta_scan_history`; large
regular history queries timed out. API `historyLineCount` counters understated
the downloaded record counts, so validation used actual complete Parquet row
counts and final history cursors. All 16 checkpoint headline values matched
the table receipts. CSV SHA-256:
`0c4b7ac3036e7ba17c1518ba5c97f34ffa1cdb976ba36fcf8796e22440e7b4a3`.

Parent: [DFM11 architecture comparison](2026-11-10-dfm11-architecture-comparison.md).

## Coverage against the Mimir v1.5 paper (2026-11-19)

Compared the CSV metric-key inventory for both runs against Tables 2–4 and
Appendix F of https://arxiv.org/html/2608.13517v3. The export contains task
namespaces corresponding to 19 of the 20 benchmark tasks. SDU-Daisy is absent
from both runs (no Daisy metric key). This is a full export of the selected
runs' logged metrics, not complete coverage of the paper's evaluations.

Task coverage does not establish identical scoring: Angry Tweets is logged
as macro F1/MCC, whereas Table 4 labels it accuracy; WMT is logged as
`chrf3pp`, while the paper labels it chrF. Paper-specific category averages
must not be equated with the current versioned headline averages. Exact
prompt, split, scoring and checkpoint coverage requires separate alignment.
The CSV includes only the two DFM11 comparison runs, not the paper's Mimir
v1/v1.5 or other reference-model scores, memorisation audits, or recurrence
ablations. The CSV remains unchanged.

## Supplemental paper-protocol evaluations (2026-11-19)

**Correction to the preceding coverage note:** the suggested WMT scorer
mismatch is superseded by direct inspection of `/work/dfm/HRM-test`.
`hf_danish_benchmark.py`, `custom_wmt24pp.py`, and the task's `scorers/chrf.py`
use **chrF3++**, `CHRF(char_order=6, word_order=2, beta=3)`. Scores are sentence
scores divided by 100 and averaged. The paper's chrF label is abbreviated;
`calculate_category_averages.py` selects `chrf3pp`. No WMT rescoring is needed
for this label distinction. This does not prove identical prompts/splits.

User-authorized supplemental queue: `scripts/supplement_4danial.py`, with
manifest, frozen source scorers, dataset snapshots, responses and receipts in
`logs/diagnostics/4danial-supplement-20261119/`. Both original CSV models are
included at 50K through 350K and actual epoch end 393,997: 16 checkpoints,
32 task runs, 26,224 total responses. SDU-Daisy uses the HRM-test prompt,
ASCII normalization and EM/F1/BLEU, all 592 train-split examples, 100 generated
tokens. Angry Tweets uses the HRM-test zero-shot prompt, all 1,047 DDSC test
examples, 16 generated tokens, and accuracy/macro-F1/MCC; invalid labels count
as incorrect. Seed 4242, greedy non-thinking native chat, 4,096-token context.
The saved EuroEval results used a mini dataset/validation/few-shot protocol
and do not retain reusable predictions in their model caches. Supplemental
Angry Tweets scores therefore are new evaluations, not rescored EuroEval data.

The detached worker waits for CUDA-resident training and 40 GiB free on one
GPU, budgets 40 GiB for its eager vLLM server, and uses concurrency 16. It
terminates only its private server session when training offloads or its own
stop file is requested. It never signals training or the main eval scheduler.
Completed sample responses are journaled and reused. An exclusive owner lock
prevents duplicate workers. Status: armed, waiting for training headroom at
launch; CPU dataset/model-path checks and scorer/CSV checks passed. GPU model
loading and generation remain to be verified after training resumes.

Each finished task automatically appends its metrics to `/tmp/4danial.csv`
with `record_type=supplement_hrmtest_v1` and metric prefix
`supplement_hrmtest_v1/`. Existing rows and W&B metrics are preserved; this is
not a W&B backfill and does not change existing headline averages. CSV updates
are atomic and idempotent. The original export checksum above describes the
original snapshot only; `csv-receipt.json` records the checksum after additions.
The markdown report is documentation, not a self-updating results table.

### Eight-GPU supplement execution (2026-11-19, supersedes initial sizing)

User explicitly approved all eight GPUs and up to 80 GB per GPU. Replaced the
single-GPU/40 GiB worker with eight concurrent checkpoint workers, each with
its own API/internal ports and cache directory. Runtime implementation cap is
80 GiB per GPU (81,920 MiB), reduced to measured free memory if lower. Training
must be CUDA-resident for 30 seconds before admission; the budget uses the
lowest observed free memory during that window. Each server uses 64 concurrent
requests, 64 sequences, and a 16,384-token batch budget. Each GPU processes one
Transformer checkpoint then its corresponding B checkpoint. All original
32 task runs, frozen datasets, scorers and output namespaces remain unchanged.

A shared telemetry poll avoids eight redundant nvidia-smi loops. CSV appends
are serialized and off-loop. TaskGroup cleanup cancels sibling workers and
releases their private server sessions on failure. Per-GPU state is recorded
in `gpu-N.status.json`; `runtime-config-v2.json` supersedes the initial sizing
fields in the frozen manifest. Three CPU tests passed: training admission and
memory bounds, disjoint checkpoint assignment, and independent launch ports,
GPU selection and memory configuration. GPU execution remains deferred until
training resumes; this is not yet a measured throughput result.

Supplement runtime follow-up: the initial eight-server attempt generated
saved responses but stopped on a transport ReadError. No training failure or
GPU OOM was observed. Added two bounded transport retries (three total attempts)
and structured cancellation of per-sample tasks; restarted from saved response
journals without discarding completed generations. Runtime log: `runner-v3.log`.

All 16 Transformer supplemental task results completed and were appended.
The switch to B initially encountered TIME_WAIT in the port-availability
probe. Enabled SO_REUSEADDR for that probe (a live listener still blocks
admission); the B tasks resumed under `runner-v4.log`. Existing journals and
CSV rows were reused without duplication. The new port behavior passed the
three supplemental CPU tests.

## Supplement complete (2026-11-19)

All 32 supplemental evaluations completed: both models at all eight checkpoints,
with Daisy and Angry Tweets at each checkpoint. The CSV now includes 160 unique
supplemental metric rows, verified against 32 model/checkpoint/task groups.
Metrics use the `supplement_hrmtest_v1` namespace and remain separate from the
original EuroEval protocol. CSV SHA256 after supplementation:
`8ab45929cda39a55660f0f8f525fe3e6b4834d92a9f79104fff2427c44b779d9`.

## 2026-11-19: IFEval Table 4 and GEC formatting audit

Table 4 uses IFEval-da `prompt_strict_acc`, confirmed by
`/work/dfm/HRM-test/calculate_category_averages.py` and
`model_cards/mimir_v1_5/publish/comparison_per_task.csv` (Mimir-2850K:
0.6635859519408502). `final_acc` averages prompt strict/loose and instruction
strict/loose accuracies; it is not the Table 4 metric.

GEC-DaLA official scoring strips surrounding whitespace then requires exact
reference equality. Transformer outputs overwhelmingly include literal
`Sætning: <corrected sentence>\nSvar:`. The task requests only the sentence,
so the official zero is a formatting failure, not evidence of zero correction
ability. An output-format-sensitive Danish advantage must not be described as
an unqualified grammatical correction advantage.

Diagnostic audit: 1,024 examples per checkpoint, eight checkpoints per model,
16,384 scored outputs. Same IDs, input prompts and references across models
and checkpoints; extracted corrupted inputs checked against sample metadata.
Only this anchored, target-independent wrapper is removed, identically for
both models: `Sætning:\s*(.*?)\s*\nSvar:\s*` (fullmatch, DOTALL).
No changes to sentence punctuation, case or grammar. Other formats remain
penalized; this is a post-hoc sensitivity analysis, not a new official score
or a comprehensive estimate of correction ability.

Percent exact match (T=Transformer48 causal/all-token, B=PrefixLM/target-only):

```text
Checkpoint   T raw  B raw  T unwrap B unwrap
step_50000     0.20   4.79  53.52   7.23
step_100000    0.00   0.98  65.82  56.35
step_150000    0.00  63.28  72.95  69.92
step_200000    0.00  34.67  71.78  36.62
step_250000    0.49  19.14  71.29  45.31
step_300000    0.00  43.85  74.22  59.47
step_350000    0.00  43.26  75.29  63.67
epoch_1        0.00  34.47  74.12  42.19
```

At epoch end, 987/1,024 Transformer outputs use that wrapper; 759 become
exact reference matches (74.12%). B changes from 353/1,024 (34.47%) to
432/1,024 (42.19%). All sampled inputs require correction, so these recovered
matches are not merely correct-input preservation. The B-minus-T gap changes
from +34.47 to -31.93 percentage points under this limited normalization.
For an equally weighted ten-task Danish mean this alone changes the gap by
6.64 percentage points; do not apply that adjustment to differently weighted
headlines. Report strict and diagnostic results separately, and use a
GEC-excluded aggregate as another sensitivity check before claiming Danish
language gains. The diagnostic rule was chosen after observing outputs;
a prospective standardized GEC evaluation is needed for a replacement metric.

Reproduction and full receipts:
`logs/diagnostics/4danial-gec-audit-20261119/{audit.py,results.json,examples.json,audit.log}`.
Run with `dfm-evals/.venv/bin/python logs/diagnostics/4danial-gec-audit-20261119/audit.py`.
Original official scores and `/tmp/4danial.csv` remain unchanged.

## 2026-11-19: benchmark overlap audit

The current dfm-evals MultiWikiQA test has2048/2048 question–answer matches in retained MTC training examples. EuroEval test has at least1945/2048. Shared retained sources also contain at least514/1024 grammatical DaLA/ScaLA sentences and542/1024 GEC clean references under punctuation/case-insensitive matching. These are overlap findings, separate from the earlier formatting diagnosis. See `wiki/pages/mtc-benchmark-overlap.md` for exact-match counts, source scope, per-release provenance and limitations. The original CSV remains unchanged.
