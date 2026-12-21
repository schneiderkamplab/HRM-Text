---
type: Plan
title: Mimir v1.8 BenchMax campaign
description: Live decisions, split policy, GRPO execution and interpretation of deliberate benchmark exposure.
tags: [mimir, grpo, benchmax, evaluation, contamination]
status: draft
last_updated: 2026-12-20
confidence: high
---
# Mimir v1.8 BenchMax campaign

For the clean C experiment, see [Benchmaxxing done right](mimir-benchmax-c-hybrid.md). The planned C run starts from the original parent and keeps both A and B held out.

[Set C](mimir-benchmax-c.md) tracks the new training corpus that reserves both A and B for evaluation.

**Completed December 17** — Run A finished 1,000 updates and all production tasks. [Final comparison and Qwen handoff](#final-comparison-and-qwen-handoff-december-17).

**Launch, December 16** — Corrected smoke and all three surveys passed. The scheduler dispatched full Run A from the parent at 06:51 CET. By 06:58 all eight GPUs had participated in baseline inference and two training updates had produced 1,024 rollouts. [Campaign log](../../logs/scheduler/mimir-benchmax-a-v1-full/train/verl.log)

The experiment asks how far direct benchmark reward can raise Mimir's score, how much of that gain survives rewording, and how much carries to held-out problems. All scores from this campaign must carry a deliberate benchmark-exposure label. Keep these artifacts separate from release evaluation. Earlier pretraining exposure may affect either fold.

## Design and decisions

| Date | Decision | Evidence or reason |
|---|---|---|
| Dec 16 | Start each stage from the original Mimir v1.8 3.8M parent | The previous joint run gained one net solve between updates 300 and 600 on a narrow panel. A common starting point isolates this intervention. [Parent and earlier run](mimir-verl-preparation.md) |
| Dec 16 | Reserve about half of each entry before augmentation | Fold A receives direct optimization. Fold B measures within-benchmark generalization. [Eligible counts](../../logs/analysis/mimir-benchmax-a-v1/coverage.csv) |
| Dec 16 | Include 439 of 441 suite/task entries and four GSM-Symbolic language tracks | Defer GovReport for context cost and generative Talemaader for judge dependence. Retain free-form generation, including summaries and Andersen modernization. [Registry](dfm15-plan/benchmark-overlap.md) |
| Dec 16 | Require reference solutions to pass the isolated code runner | 940 of 963 passed. Exclude the other 23, including any affected by runtime restrictions. [Reference checks](../../logs/analysis/mimir-benchmax-a-v1/code_checks.json) |
| Dec 16 | Compare sampling temperatures 0.6, 0.9 and 1.2 | Prior pilots used 0.7 and the joint run used 0.9. Run A is configured at 0.9. Survey results will inform later choices. |
| Dec 16 | Repeat smoke qualification after a missing math score | Math-Verify uses signal timers that fail on veRL reward threads. A subprocess now owns the timer. Correct and incorrect fraction checks passed from a worker thread. [Scorer](../../logs/analysis/mimir-benchmax-a-v1/reward.py) |

## Qualification results

On December 16 the initial smoke completed an update but scored only 11 of 12 baseline cases. The corrected run supersedes it for qualification. Both corrected validation dumps contain all 12 case IDs. The update produced 64 groups of eight completions. Of those, 43 had varying rewards, 15 were all zero and six were constant positive. The scheduler verified the training state and all eight ranks' model, optimizer and extra-state files. The 12 cases exercise the reward paths and are too small for capability conclusions. [Corrected validation](../../logs/analysis/mimir-benchmax-a-v1/smoke2/validation/1.metrics.json) · [Handoff record](../../logs/analysis/mimir-benchmax-a-v1/handoff.log)

The December 16 dispatch uses a validation batch of 16 prompts for the surveys and 512 for Run A. This puts up to 512 completions in flight per validation batch, the same count exercised in the smoke training step. These command-line overrides supersede the prepared YAML batch sizes. The survey measurements precede any full Run A update.

## What the folds contain

There are 249,301 eligible A rows and 249,272 B rows. The [builder](../../logs/analysis/mimir-benchmax-a-v1/build.py) links normalized inputs, repeated passages, original and Plus code IDs, paired DaLA records and selected translation indices. The 100 GSM-Symbolic source families follow their original GSM8K assignments. Each of English, Danish, Faroese and Swedish has 1,000 symbolic variants per side. Unidentified translations and semantic duplicates can still cross folds.

The [training sample](../../logs/analysis/mimir-benchmax-a-v1/materialize.py) has 64,000 draws with replacement. Math receives 20%, code 15%, instructions and tools 15%, knowledge 15%, QA 10%, classification and NER 10%, translation and correction 10%, and other generation 5%. Of the draws, 45,962 use original inputs, including symbolic instances, 17,078 change wording, 939 rotate choices and 21 use question paraphrase rules. Most rewordings change the instruction. A broader independent paraphrase set remains open work.

## Execution and measurement

| Stage | Protocol | Required evidence |
|---|---|---|
| Smoke | One update, eight B200s, twelve reward modes | 12 scores before and after, 512 training completions, varied rewards and complete eight-rank checkpoint |
| Survey | One A item per entry per temperature, 32 responses each | 14,176 responses per temperature. Compare mean reward, best reward, mixed groups and all-zero groups. |
| Run A | 1,000 updates with 64 prompts and eight completions each, learning rate 5e-7 and KL coefficient 0.01 | Greedy baseline and validation every 50 updates, with checkpoint and per-item output verification |

The [scheduler handoff](../../logs/analysis/mimir-benchmax-a-v1/handoff.py) checks smoke results before dispatching the [campaign](../../logs/analysis/mimir-benchmax-a-v1/campaign). The [runbook](../../logs/analysis/mimir-benchmax-a-v1/README.md) records the CPU preparation and proxy scorers. Use the [report script](../../logs/analysis/mimir-benchmax-a-v1/report.py) for complete dumps. Local diagnostics have no W&B publication.

The fixed panel has 886 scheduled training originals, 886 B originals, 356 unseen variants of A and 357 variants of B. Scheduled A items may enter training late. Compare equal-weight task averages against step zero. The memorization gap is the A gain minus the B gain on matched tasks. Use held-out performance and variant robustness to select candidates. Two originals per side per entry give noisy task-level estimates. Best-of-32 measures sampled headroom and can reward chance guessing on short option lists.

## Sampling evidence

Each row averages one sampled prompt from each of 443 entries. Mixed@8 estimates the probability of observing more than one reward among eight draws sampled without replacement from each group of 32. The all-zero column counts prompts with zero reward on every draw. Scores average different reward functions and use a different weighting from the training mix.

| Temperature | Completions | Mean reward | Oracle@32 | Mixed@32 | Mixed@8 | All zero |
|---|---:|---:|---:|---:|---:|---:|
| [0.6](../../logs/analysis/mimir-benchmax-a-v1/survey-0.6/validation/survey-summary.json) | 14,176 | 0.4796 | 0.6167 | 43.3% | 32.9% | 33.6% |
| [0.9](../../logs/analysis/mimir-benchmax-a-v1/survey-0.9/validation/survey-summary.json) | 14,176 | 0.4379 | 0.6259 | 56.0% | 44.3% | 32.5% |
| [1.2](../../logs/analysis/mimir-benchmax-a-v1/survey-1.2/validation/survey-summary.json) | 14,176 | 0.2716 | 0.5649 | 61.4% | 50.9% | 35.9% |

**December 16, training temperature.** Retain 0.9 for Run A. Across the 42,528 scored samples it produced the highest mean best-of-32 reward and more mixed groups than 0.6. The 1.2 survey had greater variation but zero passes on four coding questions across 128 draws. Math mean reward fell to 0.042 on six prompts at 1.2. The small family samples leave task-specific optima uncertain. Use strict rewards consistently for the survey and Run A. Track output-format sensitivity separately.

**December 16, format audit.** Keep survey rewards fixed for a paired comparison. All 1,056 NER completions scored zero at 0.6. A separate parser could align 504 token/tag outputs exactly to their source tokens. Of those, 263 would receive positive entity F1. For 3,424 grammaticality completions, 3,020 replied yes or no and 2,373 of these matched the expected polarity. Treat format sensitivity as a confound when interpreting low rewards. [Audit counts](../../logs/analysis/mimir-benchmax-a-v1/survey-0.6/validation/format-audit.json)

**December 16, runtime.** The 0.6 Ray dashboard exceeded the Unix socket path limit. Its workers completed the survey. Shorter scratch paths under /var/tmp apply to subsequent surveys. Track live reward calls from Ray's metrics exporter and verify final counts from scored dumps.

## Following training

Run `watch -n 5 'tail -12 logs/analysis/mimir-benchmax-a-v1/full/updates.csv'` from the repository. The read-only [tracker](../../logs/analysis/mimir-benchmax-a-v1/updates.py) runs with `--follow` and rebuilds the [CSV](../../logs/analysis/mimir-benchmax-a-v1/full/updates.csv) from completed steps. It checks 64 prompt IDs with eight samples each and matches the trainer’s mean reward. Mixed groups have unequal rewards. Zero and flat positive groups have constant reward and supply no within-group advantage. Perfect counts groups scoring 1 on all eight draws and is a subset of flat positive. Best8 averages each prompt’s maximum. Prompt composition changes every step, so use fixed panels for progress comparisons.

## All-zero collection for SFT

December 16 decision. Collect training groups with eight zero rewards while keeping Run A unchanged. [Collector](../../logs/analysis/mimir-benchmax-a-v1/collect_zeros.py) runs with `--follow` after the updates tracker. [Counts](../../logs/analysis/mimir-benchmax-a-v1/full/zeros/summary.json) reconcile against each completed update. The adjacent events.jsonl indexes rollout IDs. The file `pool.jsonl` groups failures by stripped prompt and exact scoring reference, retaining all matching fold A sources and positive steps.

[Candidate conversations](../../logs/analysis/mimir-benchmax-a-v1/full/zeros/sft_candidates.jsonl) require one matching A source, no observed positive attempt for that key and a reference-derived answer scoring 1. Include choice, label, NER, correction, QA and boxed math answers. Code tests, tool constraints and instruction checks need demonstrations. Review format sensitivity and source permissions before downstream use. These are deliberately exposed benchmark examples. Training on them would be a separate intervention.

## Run A results

The parent completed all 2,485 greedy panel items. Equal-weight task reward was 0.4827 on scheduled A originals and 0.5038 on B originals. A variants scored 0.4304 and B variants 0.4664. Compare changes from each population’s baseline because the starting scores differ. A scheduled item may still be unseen at an early checkpoint. Run `python logs/analysis/mimir-benchmax-a-v1/panel_trend.py` after complete validation dumps to refresh the [family and overall trends](../../logs/analysis/mimir-benchmax-a-v1/full/trend.csv).

### Checkpoint history

Scores are task means on a 100-point scale. Adjusted columns also credit yes/no for correct/incorrect on grammar tasks. [Adjusted results for all four panels](../../logs/analysis/mimir-benchmax-a-v1/full/grammar-adjusted.csv). Evaluation zeroes count greedy responses across all four panels. Rollout columns cover the preceding 50 updates (3,200 groups).

| Step | A | B | A adjusted | B adjusted | A variants | B variants | Eval zeroes | Mean reward | All zero | Perfect |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 48.27 | 50.38 | 64.63 | 66.18 | 43.04 | 46.64 | 1139 | — | — | — |
| 50 | 49.37 | 50.74 | 65.51 | 66.65 | 44.47 | 46.37 | 1125 | 0.475 | 718 | 423 |
| 100 | 50.26 | 52.28 | 66.62 | 67.97 | 46.40 | 48.27 | 1088 | 0.502 | 736 | 520 |
| 150 | 51.31 | 52.87 | 67.23 | 68.22 | 48.35 | 49.48 | 1065 | 0.533 | 722 | 680 |
| 200 | 53.38 | 55.68 | 67.15 | 69.56 | 50.23 | 50.20 | 1015 | 0.577 | 667 | 864 |
| 250 | 57.51 | 58.90 | 68.01 | 69.18 | 50.82 | 50.49 | 944 | 0.602 | 626 | 1001 |
| 300 | 62.33 | 63.88 | 69.10 | 70.20 | 53.50 | 52.76 | 842 | 0.627 | 620 | 1121 |
| 350 | 69.78 | 71.17 | 69.89 | 71.40 | 53.93 | 53.73 | 710 | 0.634 | 633 | 1198 |
| 400 | 70.47 | 71.07 | 70.47 | 71.07 | 55.53 | 54.88 | 693 | 0.637 | 594 | 1202 |
| 450 | 71.13 | 71.75 | 71.13 | 71.75 | 56.70 | 55.41 | 679 | 0.652 | 526 | 1220 |
| 500 | 71.68 | 73.00 | 71.68 | 73.00 | 57.55 | 56.85 | 654 | 0.699 | 427 | 1402 |
| 550 | 71.76 | 72.46 | 71.76 | 72.46 | 57.69 | 57.16 | 656 | 0.688 | 477 | 1386 |
| 600 | 71.52 | 73.33 | 71.52 | 73.33 | 58.67 | 58.19 | 644 | 0.713 | 417 | 1492 |
| 650 | 71.87 | 73.16 | 71.87 | 73.16 | 59.01 | 58.07 | 641 | 0.711 | 432 | 1529 |
| 700 | 72.18 | 72.71 | 72.18 | 72.71 | 60.10 | 58.32 | 637 | 0.713 | 440 | 1540 |
| 750 | 72.03 | 73.21 | 72.03 | 73.21 | 60.90 | 58.01 | 633 | 0.738 | 383 | 1631 |
| 800 | 72.94 | 73.82 | 72.94 | 73.82 | 61.44 | 58.27 | 619 | 0.733 | 426 | 1653 |
| 850 | 73.50 | 73.33 | 73.50 | 73.33 | 62.31 | 60.02 | 607 | 0.744 | 399 | 1675 |
| 900 | 73.26 | 73.64 | 73.26 | 73.64 | 62.84 | 60.28 | 605 | 0.748 | 415 | 1725 |
| 950 | 73.05 | 73.59 | 73.05 | 73.59 | 63.64 | 60.55 | 608 | 0.740 | 419 | 1653 |
| 1000 | 73.18 | 73.66 | 73.18 | 73.66 | 64.73 | 62.67 | 594 | 0.753 | 403 | 1724 |

### Step 50, December 16 at 07:56 CET

All 2,485 items scored. Scheduled A originals gained 1.10 reward points on a 100-point scale and A variants gained 1.43. B originals gained 0.36 and B variants lost 0.27. Transfer remains uncertain. The first 50 updates yielded 718 all-zero groups, 579 unique keys, 18 keys with some success elsewhere and 375 candidate conversations before retries.

The optimizer counter reached 50. [Direct comparison](../../logs/analysis/mimir-benchmax-a-v1/full/checkpoints/weight_change_50.json) of all eight shards against the frozen BF16 parent found 1,512,547,169 changed FP32 values and 77,322,537 changed after BF16 rounding across 1,786,775,040 values. Relative L2 drift was 0.0158%. Only model.z_L_init remained identical. Reproduce with `python logs/analysis/mimir-benchmax-a-v1/weight_change.py full 50`.

## Proposed follow-up, December 16

Keep Run A continuous as the control. A candidate branch would use each 50-step checkpoint to retry distinct fold A failures on frozen weights at 0.9. At step 28 there were 341 distinct keys without a positive attempt, 214 with a reference-derived target. At that rate a full 64 fresh draws per failure would add about 39,000 generations per 50 updates against 25,600 training generations. Count actual GPU-hours as lengths and verification costs differ.

Retry in rounds of 8, 8, 16 and 32, stopping on recovery. Separate partial from full credit and audit scorer failures. Early stopping supports a binary recovery count but biases estimates of per-draw reward. Only verified persistent failures enter the SFT queue. Recheck leftovers, balance families and try one or two assistant-only updates of 32 examples globally at 1e-7 as an initial experiment. Retire trained examples and refresh rollout weights. Compare held-out B, variants, independent retention and cost with the control. No intervention is scheduled.

**December 16 revision.** One fresh retry of eight per unresolved prompt supersedes the proposed routine 64-draw search above. Sample from the latest frozen checkpoint at 0.9 with independent seeds. At the step 28 rate, new failures alone add about 4,900 generations per segment (19% of training draws). Track backlog cost separately. Prioritize repeated failures, check targets and recheck untrained leftovers. Reserve 64 draws for a diagnostic subset. The second group measures recovery under the usual sampling budget. Both sampling noise and intervening updates can cause recovery.

## Full fold B via production evaluation

December 16 decision. Compare the parent with step 400 on all 249,272 eligible B originals (187,977 DFM, 270 DFM IFEval, 34,211 EuroEval, 22,814 standard, 4,000 symbolic). The frozen inventory had 498,740 rows before final filtering. This is roughly half of that inventory. Production editions can differ in task coverage and example counts. The earlier 3–4 hours per checkpoint extrapolated in-training validation only.

[Preparation](../../logs/analysis/mimir-benchmax-a-v1/prepare_b.py) checks every task count, A/B group separation and exact agreement on all 886 panel B originals. [Queue controller](../../logs/analysis/mimir-benchmax-a-v1/queue_b.py) exports step 400 on CPU and prepares [64 standard shards per model](../../logs/analysis/mimir-benchmax-a-v1/plan_b.py). Release only after Run A completes and all GPUs drain. Use persistent vLLM and the production OpenAIEngine, greedy sampling, one answer per original, 1,024 output tokens. The [standard benchmark adapter](../../evaluation/benchmarks.py) saves generations with UIDs. [CPU scoring](../../logs/analysis/mimir-benchmax-a-v1/score_b.py) checks every UID and prompt, then reports strict, grammar alias and aligned NER sensitivity separately. Replaying all 1,772 held-out originals at steps 0 and 350 reproduced every strict score. Preserve the deliberate exposure label and keep results out of production leaderboards.

**December 16 handoff revision.** The operator superseded the wait until 1,000. Run A has no cooperative pause hook. The scheduler blocked new dispatch, [verification](../../logs/analysis/mimir-benchmax-a-v1/check400.py) loaded all 25 training files and checked all eight optimizers and schedulers at 400, and the complete 2,485-row validation passed before the veRL driver stopped. The training row returned to pending. Preserve [through400.log](../../logs/scheduler/mimir-benchmax-a-v1-full/train/through400.log) because a retry opens verl.log in write mode. The full B runner started at 14:58 CET. [Resume controller](../../logs/analysis/mimir-benchmax-a-v1/resume400.py) waits for terminal inference and GPU release, verifies the exact scheduler stop request and resumes via the existing SQLite plan from step 400. CPU scoring continues independently. Disk resume may change the sampling trajectory.

### Full B results at step 400

December 16, 14:58:24–15:11:53 CET. All 128 production shards finished, yielding 498,544 responses across eight GPUs. The earlier veRL time estimate is superseded for this production workload. The first CPU aggregation expected exactly one scoring mode per task. BBH mixes choice and QA. Re-running [scoring](../../logs/analysis/mimir-benchmax-a-v1/score_b.py) on the saved shards after grouping by task verified 249,272 distinct UIDs per model. The macro average counts BBH once. Family diagnostics include both modes. [Comparison](../../logs/analysis/mimir-benchmax-a-v1/production-b/comparison.csv) and [paired task scores](../../logs/analysis/mimir-benchmax-a-v1/production-b/paired-tasks.csv).

| Full B | Parent | Step 400 |
|---|---:|---:|
| Strict reward × 100 | 48.61 | 70.76 |
| With grammar aliases | 65.06 | 70.79 |
| Excluding labels | 61.90 | 66.45 |
| Math | 58.35 | 86.71 |
| Code | 42.28 | 66.58 |
| Greedy zeroes | 113,528 | 42,236 |

Rerunning the panel originals through production changed 13/886 parent and 18/886 step-400 scores by more than 1e-5. Mean shifts were −0.171 and +0.035 points respectively. Keep comparisons within pipeline. [Exposure audit](../../logs/analysis/mimir-benchmax-a-v1/production-b/exposure-400.json) matched all 25,600 training groups to the plan and found no exact or normalized B prompts. All 64,000 planned draws had zero B source UID, linked group or normalized prompt matches. The audit cannot rule out semantic duplicates or prior training exposure.

### Verified restart from 400

The first restart failed before training because the initial weight check expected the parent. For resume, [launch-full](../../logs/analysis/mimir-benchmax-a-v1/launch-full) points MIMIR_FO_PACKED_PARENT at the packed step-400 export when the checkpoint marker is 400. This checks rollout weight transfer. The reference stays on the original parent. Future disk resumes need the matching packed export. Attempt 3 loaded step 400 and completed steps 401 and 402 with 512 responses each. On greedy revalidation, 59 of 2,485 scores differed and the mean shifted −0.023 points. Both copies are in production-b/panel400-{before,after}-resume.jsonl. Keep the first for the longitudinal panel.

## Full fold A comparison at the step-450 handoff

December 16. The operator requested a second disk handoff at 450. The comparison uses the same parent and step-400 model paths and identity tags as full B, with separate A outputs. The step-450 export required the repository root on PYTHONPATH. One speculative step-451 dump was archived outside training results. [Queue](../../logs/analysis/mimir-benchmax-a-v1/queue_a.py) finished all 128 inference shards between 16:20:52 and 16:34:32. [Resume](../../logs/analysis/mimir-benchmax-a-v1/resume450.py) uses the matching packed step-450 verification weights, superseding the earlier step-400 startup setting.

[Full A](../../logs/analysis/mimir-benchmax-a-v1/production-a/comparison.csv) covered 249,301 unique originals per model. The 443-task mean rose from 49.10 to 71.92 and greedy zeroes fell from 112,970 to 40,987. Grammar-adjusted gain was 6.31 points versus 5.72 on B. [Exposure classification](../../logs/analysis/mimir-benchmax-a-v1/exposure_a.py) used only training through step 400. It matched stripped original prompts and linked groups via prompt and reward reference. Of all A originals, 11,807 were seen verbatim, 34,112 only through a linked item and 203,382 had no recorded exposure.

| Exposure | Strict gain | Grammar-adjusted gain |
|---|---:|---:|
| Exact A | 27.39 | 5.81 |
| Linked A | 25.84 | 5.20 |
| Unseen A | 26.48 | 5.44 |
| B | 26.58 | 5.61 |

[These gains](../../logs/analysis/mimir-benchmax-a-v1/production-a/common-tasks.csv) use the 342 tasks represented in every group. The small average excess on exact examples cannot establish absence of memorization. Sampling probabilities and difficulty vary within tasks.

## Throughput and zero-reward diagnostics

December 16. The step-450 resume reproduced all 64 prompt inputs of the archived step-451 rollout. The 451–500 window had 427 all-zero groups compared with 526 in 401–450. [Family audit](../../logs/analysis/mimir-benchmax-a-v1/why_zeros.py) attributes 92 fewer zeroes to BFCL-v2, which has only 121 eligible A originals and 4,684 scheduled draws. Fixed-panel zeroes fell by 25, driven mainly by labels, choice and instruction following.

[GPU samples](../../logs/analysis/mimir-benchmax-a-v1/gpu-sample.csv) around step 510 cover 155 seconds. Average device utilization was 68.9%, peak memory 88,937 MiB per device. Fifty updates averaged 67.8 seconds including 22.8 generation, 14.2 old-policy plus reference passes and 28.7 actor update. An untested next option is actor microbatch 2 and scoring microbatches 4 instead of 1 and 2, preserving the global batch. Check padding and peak memory on long inputs.

### December 16 microbatch decision at step 550

Two [isolated scheduler pilots](../../logs/analysis/mimir-benchmax-a-v1/speed_plan.py) resumed step 500 and saved separate 505 checkpoints. [Matched comparisons](../../logs/analysis/mimir-benchmax-a-v1/speed_compare.py) check prompt and reference multiplicities on all 2,048 draws in updates 502–505. Responses can vary. Exclude startup update 501. One 2/4 response was replaced by padding when two threads tried to register the same EuroEval module. Serialized first-load registration in reward.py and checked 256 concurrent calls. No pilot updates feed Run A.

| Actor / scoring per GPU | Seconds per update | Actor plus both log-prob passes | Peak sampled device memory |
|---|---:|---:|---:|
| 1 / 2 | 70.89 | 45.90 | 87 GiB in earlier sample |
| 2 / 4 | 61.26 | 35.22 | 121 GiB |
| 4 / 8 | 60.05 | 31.34 | 172 GiB |

Select 2/4 from step 551. The extra 1.2 seconds saved at 4/8 left only about 7 GiB free. This supersedes 1/2. Keep 64 prompts × 8 responses, token-mean normalization over the global batch, one optimizer update and the original LR, KL reference and sampling settings. [Resume launcher](../../logs/analysis/mimir-benchmax-a-v1/speed_resume.py) uses the verified step-550 packed export for the rollout integrity check. The original YAML records the starting sizes. The launcher passes the new sizes through Hydra.

## Production A/B comparison, December 16

Use the full 441-task production suite and report the usual headline separately. Generate once per model where necessary. Recompute metrics inside each fold and retain the original pooled production computation for joined scores. The earlier BenchMax proxy comparison uses different prompts and grading. Across the 441 task templates the [request audit](../../logs/analysis/mimir-benchmax-a-v1/normal/request-audit.csv) found 28,776 prompt matches and zero candidates meeting even the initial generation settings check.

The [frozen split map](../../logs/analysis/mimir-benchmax-a-v1/normal/foldmap.py) covers 492,544 production IDs. Flag 1,804 supplemental IDs separately, comprising 808 generative Talemåder, 973 GovReport, 22 ARC and one EuroEval IFEval-da. Within each task alternate these IDs by SHA-256 order for a reproducible breakdown. Exclude them from claims about the original held-out cohort.

The initial local-only conclusion that the whole parent needed inference is superseded. The user identified the Mimir host on SSH port 2576. The [archive inventory](../../logs/analysis/mimir-benchmax-a-v1/normal/recover.list) under /work/mimir/HRM-Text contains 699 Inspect archives, 85 standard generation files and two scored IFEval files. [Recovery](../../logs/analysis/mimir-benchmax-a-v1/normal/recover.sh) includes the wave34 directory described in [benchmark comparisons](benchmark-charts/comparisons.md). Verify sample IDs and scores before reuse. The other 259 EuroEval tasks have aggregate results and no files in their model caches. Preserve per-iteration IDs, predictions and references on fresh runs using the [EuroEval wrapper](../../logs/analysis/mimir-benchmax-a-v1/normal/euro_wrapper.py).

### Fresh base and step 500, December 16

The user chose a fresh rerun of both models at the step-600 pause. This supersedes the proposed step-400 production comparison and partial reuse for the base. [Handoff](../../logs/analysis/mimir-benchmax-a-v1/handoff600.py) verifies the checkpoint and panel before interrupting, and resumes 2/4 training from disk once inference drains. [Production plan](../../logs/analysis/mimir-benchmax-a-v1/normal/fresh_plan.py) has 4,372 scheduler rows, including 1,045 inference jobs per model. The [archive comparison](../../logs/analysis/mimir-benchmax-a-v1/normal/compare_fresh.py) reproduced 69.897232% for the 3.8M semantic-v1 headline. Keep the 435 retained primary keys plus the six additional production tasks separate from the eight-section headline.

Recovery copied 1,491 files. [ID audit](../../logs/analysis/mimir-benchmax-a-v1/normal/verified.csv) found only 8,231 unique MMLU-Pro and 8,167 unique SQuAD IDs among 12,032 and 11,873 archived samples respectively. The old shards overlapped. Current MMLU-Pro already partitions stable inputs. Disable pre-shard shuffle for SQuAD too. All five partition tests passed. The full source adds 3,811 MMLU-Pro and 3,763 SQuAD IDs to the split registry. This supersedes the preliminary 492,544 count above. The expanded map has 500,118 IDs including 9,378 [supplemental IDs](../../logs/analysis/mimir-benchmax-a-v1/normal/supplemental.json). Historical coverage differences can affect base reproduction.

Preserve standard generations, Inspect archives, paired native proxy requests and responses, IFEval per-occurrence results and bootstrap draws, and EuroEval predictions, references, ordered Parquet samples and fold scores. [Split scoring](../../logs/analysis/mimir-benchmax-a-v1/normal/split_scores.py) checks pooled scores before reporting. CPU replay reproduced all 172 archived DFM tasks and eight standard tasks within the production rounding tolerance. The old batched IFEval rows alone missed English accuracy by 0.157 points and Danish by 0.011. Retaining actual outcomes per draw reproduced both on replay. A mock API ScaLA-da run preserved all 2,560 sampled positions across ten iterations and matched the official per-iteration metrics. The native proxy and startup tests passed 21 cases.

### Production results, December 16

Both models dispatched together at 19:49 CET. All 4,372 jobs succeeded by 21:11. Each model retains 699 Inspect archives, 85 standard generation files, 261 EuroEval generation logs, 259 iteration archives and two batched IFEval bootstrap files in the [scheduler plan](../../logs/scheduler/mimir-benchmax-a-v1-normal-all-500-fresh/plan.tsv). This is a deliberate exposure experiment.

| Production measure | Fresh parent | Run A step 500 | Change in points |
| --- | ---: | ---: | ---: |
| Headline A | 70.51 | 73.26 | +2.75 |
| Headline B | 68.74 | 70.59 | +1.84 |
| Headline joined as published by the current scorer | 68.49 | 70.76 | +2.27 |
| Headline joined after aligning BFCL descriptions | 69.62 | 71.92 | +2.29 |
| Macro across all 441 primary scores, joined | 72.05 | 73.81 | +1.76 |
| Macro across 441 primary scores, A | 72.42 | 74.47 | +2.05 |
| Macro across 441 primary scores, B | 71.78 | 73.25 | +1.47 |
| Original B alone, 439 tasks with original IDs | 71.82 | 73.29 | +1.48 |

[Headline breakdown](../../logs/analysis/mimir-benchmax-a-v1/normal/headline-ab.csv), [BFCL sensitivity](../../logs/analysis/mimir-benchmax-a-v1/normal/headline-aligned.csv), [441 tasks](../../logs/analysis/mimir-benchmax-a-v1/normal/tasks-ab.csv), [all metrics](../../logs/analysis/mimir-benchmax-a-v1/normal/production-all-metrics.csv). Across 441 primary scores, 272 rose, 158 fell, 11 tied and median gain was 0.30 points. All eight headline section means rose. The fresh runs match each other's prompting. The 3.8M archive used few-shot prompting on 220 EuroEval tasks where these runs used zero-shot, including 15 headline tasks. Do not treat 69.90 as a matched control.

BFCL production uses original function-description order after predictions and labels have been reordered by cache status. [Replay](../../logs/analysis/mimir-benchmax-a-v1/normal/bfcl.py) on the matching ordered metadata reproduced both folds in all 10 iterations. Across 2,500 draws per model, official BFCL was 42.20 and 42.76, aligned BFCL was 78.44 and 79.72. Use the aligned joined score for consistency with fold scoring. Keep raw production metrics for comparison.

Sentinews index 174 adds one supplemental ID, superseding 500,118 with 500,119 mapped IDs and 9,379 supplemental. [Replay](../../logs/analysis/mimir-benchmax-a-v1/normal/repair_sent.py) verified all iterations against production. English MultiIFEval rejected the relation `exactly` in nine iterations on both models. Like the archive it reports one successful iteration. Coverage is 319 of 522 mapped items for that task. Other tasks have no missing mapped IDs. See [base coverage](../../logs/analysis/mimir-benchmax-a-v1/normal/coverage-0.csv) and [step 500 coverage](../../logs/analysis/mimir-benchmax-a-v1/normal/coverage-500.csv).

### Step 1,000 handoff, December 16

The user requested completion of Run A, full evaluation at 1,000, then continuation of the Qwen adaptive arm. The [handoff](../../logs/analysis/mimir-benchmax-a-v1/normal/finish1000.py) is waiting for the Run A scheduler. Check 25 checkpoint files and 2,485 panel samples, export the step-1,000 actor and validate the [441-task plan](../../logs/analysis/mimir-benchmax-a-v1/normal/plan1000.py) against prior jobs before dispatch. Compare to the same fresh base and step 500, using the [family breakdown](../../logs/analysis/mimir-benchmax-a-v1/normal/families.csv). The [Qwen adaptive](qwen35-dfm16-arms.md) scheduler, launcher, supervisor and eight offloaded ranks were verified at 20,335. After inference drains and all GPUs are free, release only the matching manual hold and request in-place restoration by that supervisor. Verify new training metrics. CPU merges and publication continue independently.

### Final comparison and Qwen handoff, December 17

The [handoff log](../../logs/analysis/mimir-benchmax-a-v1/normal/finish1000.log) supersedes the earlier waiting state. Run A completed every step through 1,000. The scheduler verified 25 training files and all 2,485 panel samples. Across [512,000 rollouts](../../logs/analysis/mimir-benchmax-a-v1/production-b/exposure-1000.json), 64,000 prompt groups matched the plan with no exact or normalized B prompt hits. Earlier training exposure remains unknown. There were 10,480 all-zero groups, 403 in the final 50 updates. The [collector](../../logs/analysis/mimir-benchmax-a-v1/full/zeros/summary.json) retained 4,366 candidate demonstrations before any retry or quality review.

[Full production evaluation](../../logs/scheduler/mimir-benchmax-a-v1-normal-all-1000-fresh/plan.tsv) ran 03:51–04:26 CET. All 2,186 jobs succeeded including 1,045 inference jobs. The [comparison](../../logs/analysis/mimir-benchmax-a-v1/normal/report-1000.log) uses the matched fresh base. Scores reflect deliberate benchmark exposure.

| Measure | Base | Step 500 | Step 1,000 | Change since 500 |
| --- | ---: | ---: | ---: | ---: |
| [Production headline](../../logs/analysis/mimir-benchmax-a-v1/normal/final-headline-joined.csv) | 68.49 | 70.76 | 71.91 | +1.15 |
| [Headline with aligned BFCL](../../logs/analysis/mimir-benchmax-a-v1/normal/final-headline-aligned.csv) | 69.62 | 71.92 | 73.10 | +1.19 |
| [A headline](../../logs/analysis/mimir-benchmax-a-v1/normal/final-headline-A.csv) | 70.51 | 73.26 | 74.44 | +1.18 |
| [B headline](../../logs/analysis/mimir-benchmax-a-v1/normal/final-headline-B.csv) | 68.74 | 70.59 | 71.78 | +1.19 |
| [441-task macro](../../logs/analysis/mimir-benchmax-a-v1/normal/final-tasks-joined.csv) | 72.05 | 73.81 | 74.71 | +0.90 |

All eight headline sections improved from 500. Code4 rose 2.41 points and Math2 rose 1.66. Across individual tasks, 241 rose, 182 declined and 18 tied. Review per-task [A](../../logs/analysis/mimir-benchmax-a-v1/normal/final-tasks-A.csv) and [B](../../logs/analysis/mimir-benchmax-a-v1/normal/final-tasks-B.csv) before selecting follow-ups. The same English MultiIFEval limitation affected all three runs, leaving 203 mapped items outside the single successful iteration. [Coverage](../../logs/analysis/mimir-benchmax-a-v1/normal/coverage-1000.csv) verified every other task. The BFCL replay yielded 82.72 versus 44.72 in the unaligned scorer.

The existing [adaptive Qwen scheduler](qwen35-dfm16-arms.md) resumed in place from 20,335 after all inference completed and devices drained. All eight ranks consumed their resume receipts. Consecutive metrics through 20,349 confirmed progress.

## Next decisions

Use Run A to decide whether to run the complementary fold, an exact-only ablation, demonstration warm-up on consistently failed questions, or unrestricted benchmark training. Independent transfer and broad retention require additional evaluation outside the optimized population. Append dated evidence and identify any superseded decision when changing course.

### All-zero trajectory through 1,000, December 17

Counting [zero events](../../logs/analysis/mimir-benchmax-a-v1/full/zeros/events.jsonl) in consecutive 50-update windows of 3,200 groups yields 718, 736, 722, 667, 626, 620, 633, 594, 526, 427, 477, 417, 432, 440, 383, 426, 399, 415, 419 and 403. The first 500 updates averaged 19.59% all-zero versus 13.16% for the second half. The final five windows ranged from 12.47% to 13.31%. Each event represents eight unsuccessful samples on one training occurrence. Repeated prompts and changing task mix limit interpretation.

[Task rates](../../logs/analysis/mimir-benchmax-a-v1/full/zeros/by-task.csv) and [reward modes](../../logs/analysis/mimir-benchmax-a-v1/full/zeros/by-mode.csv) use [actual groups](../../logs/analysis/mimir-benchmax-a-v1/zero_rates.py) matched by prompt and reference. Ambiguous task matches remain separate. From updates 1–250 to 751–1,000, BFCL-v2 fell from 99.0% all-zero to 19.4%, NER from 99.5% to 79.5%, and code from 18.7% to 13.2%. Multiple choice rose from 9.7% to 18.0%. BFCL-v2 accounted for 2,615 zero events on just 121 distinct prompts. Audit NER reward formatting before interpreting persistent zeroes as capability failures.

### Immediate zero-event SFT proposal, December 17

For the proposed 500 fork, immediate collection supersedes the earlier retry plan. Start with an empty FIFO, collect every eight-zero group, enqueue each occurrence with a verified assistant target, and retain unresolved groups separately. No repeat rollout or future positive filter. Replaying [events](../../logs/analysis/mimir-benchmax-a-v1/full/zeros/events.jsonl) from 501–1,000 against the [target pool](../../logs/analysis/mimir-benchmax-a-v1/full/zeros/pool.jsonl) gives 4,211 events, 2,787 with scorer-accepted targets. Batch 32 would first trigger at 506 and yield 87 full updates with three rows carried. This estimates cadence under the old policy. Tool, code, instruction and ambiguous records still require target construction or review. The [fixed panel](../../logs/analysis/mimir-benchmax-a-v1/full/trend.csv) held choice score rose from 70.3% to 71.5% between 500 and 1,000 despite more training zeroes.

[Reference audit](../../logs/analysis/mimir-benchmax-a-v1/reference_audit.py) clarifies the earlier target limitation. All 121 unique BFCL zero records admit a serialized call accepted by the scorer using the first permitted argument values. All 230 code records have matching task IDs with nonempty solutions in the local Arrow sources. Verify prompt alignment and run the matching tests before using code. IFEval stores constraints, which require a separate compliant answer. The 87-batch estimate excludes all three families.

### IFEval teacher bank, December 17

[Preparation](../../logs/analysis/mimir-benchmax-a-v1/ifeval_prepare.py) selected all 10,326 eligible IFEval A source rows across 40 tasks, deduplicated to 10,081 prompt and constraint keys. No normalized prompt or group overlapped B. Of 3,848 distinct keys sampled in Run A, 3,104 had a locally passing Mimir candidate after filtering. Prioritize the 261 keys with zero events, then other sampled prompts, then the remaining eligible A prompts. Reuse includes later Run A successes. A fork at 500 using this bank must disclose this offline supervision from the completed control.

The [worker](../../logs/analysis/mimir-benchmax-a-v1/ifeval_teacher.py) uses the user-designated endpoint on port 8000. Both Gemma 4 models must accept a reused Mimir answer. For new answers, gemma-4-31b and gemma-4-26b-a4b alternate generation and the other model reviews. Every accepted answer must pass all local constraints. Up to five teacher attempts are allowed, with failure feedback. Unresolved keys stay out of [verified answers](../../logs/analysis/mimir-benchmax-a-v1/ifeval-sft/verified.jsonl). Run [the audit](../../logs/analysis/mimir-benchmax-a-v1/ifeval_audit.py) from the analysis directory to recheck reviewer identity, approval, provenance and local scores. Model review cannot establish factual accuracy. Match SFT examples by prompt and serialized truth key, exclusively on an A training zero event.

### Scheduled immediate SFT fork, December 17

The [hybrid plan](../../logs/analysis/mimir-benchmax-a-v1/hybrid_plan.py) supersedes the proposal above. The user chose 500 additional GRPO updates from global 500 through 1,000. The eight-GPU SQLite job is mimir-benchmax-a-v1-hybrid-500-1000. Keep Run A's parent reference, batch 64 by eight, temperature 0.9, KL 0.01, constant 5e-7 actor LR, 2/4 microbatches, data cursor and 50-step checkpoint and panel intervals. The [handoff](../../logs/repairs/qwen35-dfm16/sequence_hybrid.py) dispatches after Adaptive A's 30K sweep and frozen first-exit probes, ahead of Adaptive B then C.

The [collector](../../logs/analysis/mimir-benchmax-a-v1/hybrid/runtime/hybrid_zero.py) starts empty. After each GRPO update, every all-zero occurrence is recorded, including repeats. Every 32 ready examples cause a separate actor optimizer step before checkpointing and rollout weight synchronization. SFT uses the same optimizer and response-only token CE at unit temperature with prompt boundaries preserved for PrefixLM. The GRPO scheduler counter stays fixed during SFT. Unavailable teacher answers and overlength rows remain queued separately. Per-update JSON records preserve residuals and batch identities. The [reference bank](../../logs/analysis/mimir-benchmax-a-v1/hybrid_bank.py) passed all 471 code tests by source ID and includes the train variants. [CPU replay](../../logs/analysis/mimir-benchmax-a-v1/hybrid/test.log) on archived 501–1,000 accounted for 4,211 zeroes with 127 simulated batches, 22 ready and 125 deferred at replay time. It verified gradients on the answer mask. Actual cadence depends on new rollouts and teacher availability. Distributed optimizer execution awaits GPU handoff.

December 17 launch verification supersedes the pending distributed execution note. The [hybrid run](../../logs/analysis/mimir-benchmax-a-v1/hybrid/zero-sft/1000.json) performed its first three distributed SFT updates at 503, 506 and 510 with finite losses 0.8592, 0.5219 and 0.5460. GRPO continued through 511 with six examples carried and none deferred.

### Teacher priority and KL diagnostics, December 17

The [priority worker](../../logs/analysis/mimir-benchmax-a-v1/ifeval_priority.py) supersedes the original teacher worker. It first retries 46 unresolved historical IFEval zero keys from 501–1,000, then prioritizes remaining training prompts by Run A occurrence, other sampled prompts and finally the rest of A. Newly waiting hybrid keys jump the queue. Already dispatched requests can finish. Failed teacher attempts may use a revised draft and deterministic case, punctuation or quote repair before local verification and independent Gemma review. The first two historical misses recovered, taking coverage from 77 to 79 of 123.

The [KL audit](../../logs/analysis/mimir-benchmax-a-v1/kl_audit.py) extracts the reference penalty separately from actor/ppo_kl. At coefficient 0.01, BenchMax A's weighted term averaged 0.000340 over steps 901–1,000, versus 0.005917 for Faroese temperature 0.7 over 814–913. [Window statistics](../../logs/analysis/mimir-benchmax-a-v1/kl_audit.csv) compare scalar loss magnitudes only. Centered advantages can cancel in the logged policy loss. Neither the ratio nor PPO clipping measures the causal impact of KL on progress. The hybrid's separate SFT step has no explicit KL term.

### Candidate relaxed-KL fork, December 17

Keep a second hybrid fork from Run A step 500 through global step 1,000 as an unscheduled option. The proposed coefficient is 0.001 versus the current 0.01. Confirm the value before launch. To isolate KL, retain the hybrid GRPO settings, the immediate 32-example SFT rule and the same reference model. Replay teacher availability by step where possible to avoid confounding the comparison with a more complete answer bank. Compare held-out B scores, broad capability retention, entropy, mixed and all-zero groups, and SFT update counts. The current run and GPU queue remain unchanged.

### Residual zeroes at 950, December 17

The [rollout audit](../../logs/analysis/mimir-benchmax-a-v1/hybrid_zeros.py) covers 3,200 training groups in steps 901–950. [Hybrid](../../logs/analysis/mimir-benchmax-a-v1/hybrid/hybrid-zeros-901-950.csv) had 299 zero events versus 419 in [original GRPO](../../logs/analysis/mimir-benchmax-a-v1/hybrid/full-zeros-901-950.csv). NER accounted for 80 of 146 groups. All eight outputs were structurally invalid on 37 of those, including 34 with wrong tag counts throughout. Original GRPO had 82 structurally invalid zero groups. Multiple choice fell from 89 to 45 failures, with identical answers across all eight draws on 27 of the remaining 45. BFCL had 37 zero events on 18 distinct prompts. Cross-task zero rates depend on scorer strictness and sampled task mix. These diagnostics cannot isolate language proficiency from knowledge.

### Hybrid RL follow-up ideas, December 17

These four proposals are unscheduled. The step-950 audit suggests testing whether more informative SFT targets and better output constraints reduce persistent failures. Keep training examples in fold A and evaluate on held-out B and its paraphrases.

1. **Token-aligned NER.** Require exactly one valid BIO tag per input token during decoding. In 34 of 80 all-zero NER groups every rollout had the wrong tag count. Track invalid lengths separately from entity-level F1 to see whether valid formatting also improves recognition.
2. **Worked solutions for mathematics and coding.** Compare verified worked examples with the current boxed math answers and canonical code. Explain the algorithm and cover edge cases in coding demonstrations. Preserve the expected final-answer format and run the code tests. Compare held-out correctness and response length at the same rollout budget.
3. **Explanations for multiple choice.** In 27 of 45 all-zero groups the model gave the same wrong answer eight times. Test SFT examples that explain the decisive fact or reasoning step before giving the correct option. Use a separate explanation prompt for SFT so ordinary evaluation can still require a single letter. Track accuracy, invalid answers and repeated identical mistakes.
4. **Matched multilingual reasoning, especially Faroese.** Use the same symbolic math problems, numbers and answers in Faroese, Danish, English and Swedish. Keep all translations of a problem in one fold. The observed zero counts were 6/99, 1/105, 0/95 and 0/108 respectively on independently sampled problems. Compare paired outcomes to separate language effects from problem difficulty.

## Matched branch outcome audit on 21 December 2026

The [two-page comparison](../../reports/rl-ab/rl-ab.pdf) and [LaTeX source](../../reports/rl-ab/rl-ab.tex) supersede the partial step-950 comparison for the final outcome. Under `logs/analysis/mimir-benchmax-a-v1`, group the full and hybrid rollout records by the UID prefix before the last two underscores. The per-step input multisets matched for all updates 501 through 1,000. Each branch had 32,000 groups of eight. Full GRPO recorded 4,211 all-zero groups and the hybrid recorded 3,343. The [hybrid state](../../logs/analysis/mimir-benchmax-a-v1/hybrid/zero-sft/1000.json) records 103 SFT updates of 32 examples, 11 queued and 36 waiting.

On original B panel items, compute per-task score means using the sample IDs in panel.parquet and each validation/1000.jsonl. In first-appearance order in the full validation log, take hybrid minus full times 100. NumPy default_rng(42).choice over this vector with shape (10000,443) and replacement gives 2.5th and 97.5th percentiles of the row means of −1.40 and +1.99. The point estimate is +0.29. The interval describes task variation only. This is separate from the full production B gain of 3.04 for GRPO over the parent. The hybrid needs a matched production evaluation.
