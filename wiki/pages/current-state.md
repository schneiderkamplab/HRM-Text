---
type: Knowledge Collection
title: Current State
description: Local repository state, active operations, and verified commands.
tags:
- operations
- training
- evaluation
- runtime
status: stable
last_updated: '2026-12-08'
confidence: high
collection_type: Operational Journal
---
# Current State

The detailed sections of this collection are maintained as separate OKF concepts.

## Current Mimir SSH ports

Checked from DFM (`j-12490146-job-0`) on 2026-12-08 at 09:58 CET. Connect with `ssh -p PORT ucloud@ssh.cloud.sdu.dk`. Both GPU instances mount `/work/mimir/HRM-Text`.

| Instance | Port | Job hostname | Status and role |
|---|---:|---|---|
| Mimir | 2649 | `j-12496864-job-0` | Direct login verified. Eight B200s for unlooped Prelude-SFT. |
| Mimir′ | 2653 | `j-12496880-job-0` | Direct login verified. Eight B200s for the 72-layer Prelude experiments. |
| MimirCPU | 2898 | `j-12496861-job-0` | Shared-filesystem relay used earlier on December 8. The 09:58 connection check timed out. |

On December 9, CPU instance `j-12499194-job-0` on port **2920** superseded the December 8 CPU endpoint. Direct login from DFM and reads of `/work/mimir/HRM-Text` were verified during [checkpoint and evaluation recovery](benchmark-charts.md#public-checkpoint-evaluation-archives-december-9-2026).

These entries supersede the earlier port assignments for current connections. Port 2808 presented a different SSH host key from job `j-12496642-job-0`; the earlier verified route to that job used 2898 as a jump host and `10.36.19.224:22` internally. [Prelude migration runbook](model-architecture/prelude-single-node-migration.md) · [Loop experiment](prelude-dfm15-sft.md)

## 2026-11-04 Epoch-2 WSD Extension For B-dfm15-gemma4

[Open the dedicated concept](current-state/2026-11-04-epoch2-wsd-extension-b-dfm15-gemma4.md).

## 2026-08-29 DFM8 XXL 200K Eval Recovery

[Open the dedicated concept](current-state/2026-08-29-dfm8-xxl-200k-eval-recovery.md).

## 2026-08-29 Mimir HF Export Tokenizer Path

[Open the dedicated concept](current-state/2026-08-29-mimir-hf-export-tokenizer-path.md).

## 2026-08-26 Eval Monitor Live Progress Sources

[Open the dedicated concept](current-state/2026-08-26-eval-monitor-inspect-progress.md).

## `hrm-cu132` FA4 and Triton Recovery

[Open the dedicated concept](hrm-cu132-fa4-triton-recovery.md).

## 2026-07-11 DFM8 Pre-Training Gate

[Open the dedicated concept](current-state/2026-07-11-dfm8-pre-training-gate.md).

## 2026-07-11 DFM8-XL W&B Preparation

[Open the dedicated concept](current-state/2026-07-11-dfm8-xl-w-b-preparation.md).

## 2026-06-18 Clean DFM5-L 650K/700K vLLM Eval Scheduler

[Open the dedicated concept](current-state/2026-06-18-clean-dfm5-l-650k-700k-vllm-eval-scheduler.md).

## 2026-06-18 Batched vLLM IFEval Scheduler Path

[Open the dedicated concept](current-state/2026-06-18-batched-vllm-ifeval-scheduler-path.md).

## 2026-06-18 DFM5-L 650K vLLM Full Eval Launch

[Open the dedicated concept](current-state/2026-06-18-dfm5-l-650k-vllm-full-eval-launch.md).

## 2026-06-16 Eval Scheduler EuroEval Monitor Progress Fix

[Open the dedicated concept](current-state/2026-06-16-eval-scheduler-euroeval-monitor-progress-fix.md).

## 2026-06-16 DFM5 L 350K/400K Wait-Based Full Eval Scheduler

[Open the dedicated concept](current-state/2026-06-16-dfm5-l-350k-400k-wait-based-full-eval-scheduler.md).

## 2026-06-16 DFM5 L 300K Full Eval

[Open the dedicated concept](current-state/2026-06-16-dfm5-l-300k-full-eval.md).

## 2026-06-15 Original Sapient L Backfill Into DFM5

[Open the dedicated concept](current-state/2026-06-15-original-sapient-l-backfill-into-dfm5.md).

## 2026-06-15 GSM8k Smoke Error Analysis

[Open the dedicated concept](current-state/2026-06-15-gsm8k-smoke-error-analysis.md).

## 2026-06-15 DFM5 L 250K Full Eval

[Open the dedicated concept](current-state/2026-06-15-dfm5-l-250k-full-eval.md).

## 2026-06-14 DFM5 L 50K Full Eval

[Open the dedicated concept](current-state/2026-06-14-dfm5-l-50k-full-eval.md).

## 2026-06-12 HRM DFM Headline Workspace

[Open the dedicated concept](current-state/2026-06-12-hrm-dfm-headline-workspace.md).

## 2026-06-12 Original Sapient L EuroEval

[Open the dedicated concept](current-state/2026-06-12-original-sapient-l-euroeval.md).

## 2026-06-14 EuroEval Scheduling Fix

[Open the dedicated concept](current-state/2026-06-14-euroeval-scheduling-fix.md).

## 2026-06-12 DFM4 XL-DDP Corrected W&B History

[Open the dedicated concept](current-state/2026-06-12-dfm4-xl-ddp-corrected-w-b-history.md).

## 2026-06-10 DFM4 XL-DDP Step 700K EMA Lite Eval Grooming

[Open the dedicated concept](current-state/2026-06-10-dfm4-xl-ddp-step-700k-ema-lite-eval-grooming.md).

## 2026-06-08 DFM4 XL-DDP BoolQ/PIQA EMA Gap

[Open the dedicated concept](current-state/2026-06-08-dfm4-xl-ddp-boolq-piqa-ema-gap.md).

## 2026-06-08 DFM4 XL-DDP Full Eval W&B Prefixes

[Open the dedicated concept](current-state/2026-06-08-dfm4-xl-ddp-full-eval-w-b-prefixes.md).

## 2026-06-09 Posttrain Generated Dataset Size

[Open the dedicated concept](current-state/2026-06-09-posttrain-generated-dataset-size.md).

## 2026-06-08 Ephemeral Training Checkpoints

[Open the dedicated concept](current-state/2026-06-08-ephemeral-training-checkpoints.md).

## 2026-06-08 DFM4 XL-DDP Step 650K Lite Eval Launch

[Open the dedicated concept](current-state/2026-06-08-dfm4-xl-ddp-step-650k-lite-eval-launch.md).

## 2026-06-08 DFM4 XL-DDP Lite Eval Step 600K Talemaader Rerun

[Open the dedicated concept](current-state/2026-06-08-dfm4-xl-ddp-lite-eval-step-600k-talemaader-rerun.md).

## 2026-06-04 Post-Training Transformation Refine Dataset

[Open the dedicated concept](current-state/2026-06-04-post-training-transformation-refine-dataset.md).

## 2026-06-04 DFM4 XL-DDP Step 250K Lite Eval

[Open the dedicated concept](current-state/2026-06-04-dfm4-xl-ddp-step-250k-lite-eval.md).

## 2026-06-06 DFM4 XL-DDP Step 400K No-EMA Lite Eval

[Open the dedicated concept](current-state/2026-06-06-dfm4-xl-ddp-step-400k-no-ema-lite-eval.md).

## 2026-06-06 DFM4 XL-DDP Step 450K No-EMA Lite Eval

[Open the dedicated concept](current-state/2026-06-06-dfm4-xl-ddp-step-450k-no-ema-lite-eval.md).

## 2026-06-04 DFM4 XL-DDP Step 300K No-EMA Lite Eval

[Open the dedicated concept](current-state/2026-06-04-dfm4-xl-ddp-step-300k-no-ema-lite-eval.md).

## 2026-06-04 DFM4 XL-DDP Step 200K Diagnostics

[Open the dedicated concept](current-state/2026-06-04-dfm4-xl-ddp-step-200k-diagnostics.md).

## Environment

[Open the dedicated concept](current-state/environment.md).

## Dependency State

[Open the dedicated concept](current-state/dependency-state.md).

## Code Adaptation State

[Open the dedicated concept](current-state/code-adaptation-state.md).

## Data State

[Open the dedicated concept](current-state/data-state.md).

## Active Work

[Open the dedicated concept](current-state/active-work.md).

## Filesystem / Scratch State

[Open the dedicated concept](current-state/filesystem-scratch-state.md).

## Possible `data_io` Relocation

[Open the dedicated concept](current-state/possible-dataio-relocation.md).

## `dfm-evals` Location

[Open the dedicated concept](current-state/dfm-evals-location.md).

## Mixed Corpus Next Commands

[Open the dedicated concept](current-state/mixed-corpus-next-commands.md).

## DFM Mix Sampling

[Open the dedicated concept](current-state/dfm-mix-sampling.md).

## DFM L Training

[Open the dedicated concept](current-state/dfm-l-training.md).

## DFM L CP1 Evaluation Queue

[Open the dedicated concept](current-state/dfm-l-cp1-evaluation-queue.md).

## DFM L CP2 Evaluation Queue

[Open the dedicated concept](current-state/dfm-l-cp2-evaluation-queue.md).

## 2026-06-06 Posttrain Synthetic Audit Plan

[Open the dedicated concept](current-state/2026-06-06-posttrain-synthetic-audit-plan.md).

## 2026-06-10 Expert Dataset Export Package

[Open the dedicated concept](current-state/2026-06-10-expert-dataset-export-package.md).

## 2026-06-10 Reordering Expert Audit Plan

[Open the dedicated concept](current-state/2026-06-10-reordering-expert-audit-plan.md).

## 2026-06-11 DBC Author/Article Audit Plan

[Open the dedicated concept](current-state/2026-06-11-dbc-author-article-audit-plan.md).

## 2026-06-11 Export Dataset Audit/Recreation Setup

[Open the dedicated concept](current-state/2026-06-11-export-dataset-audit-recreation-setup.md).

## 2026-06-11 Transformation Export Self-Contained Assessment

[Open the dedicated concept](current-state/2026-06-11-transformation-export-self-contained-assessment.md).

## 2026-06-11 Transformation Export Reproducibility Update

[Open the dedicated concept](current-state/2026-06-11-transformation-export-reproducibility-update.md).

## 2026-06-11 Export Audit Rebalance Plan

[Open the dedicated concept](current-state/2026-06-11-export-audit-rebalance-plan.md).

## 2026-06-12 Exact Epoch Checkpoint Steps For Relogging

[Open the dedicated concept](current-state/2026-06-12-exact-epoch-checkpoint-steps-for-relogging.md).

## 2026-06-12 HRM DFM Clean W&B Relog Project

[Open the dedicated concept](current-state/2026-06-12-hrm-dfm-clean-w-b-relog-project.md).

## 2026-06-12 Export Audit Generation Status

[Open the dedicated concept](current-state/2026-06-12-export-audit-generation-status.md).

## DFM5 XXS Runtime Observation

[Open the dedicated concept](current-state/dfm5-xxs-runtime-observation.md).

## DFM5 XXS Step-50K Full Eval

[Open the dedicated concept](current-state/dfm5-xxs-step-50k-full-eval.md).
## Recovered Historical Anchor Forwarders

### DFM5-L 700K vLLM Scheduler Recovery, 2026-06-19

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm5-l-700k-vllm-scheduler-recovery-2026-06-19).

### Canonical DFM5-L vLLM Eval Settings, 2026-06-19

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#canonical-dfm5-l-vllm-eval-settings-2026-06-19).

### DFM5-L Eval Report Through 750K, 2026-06-19

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm5-l-eval-report-through-750k-2026-06-19).

### DFM5-L 800K vLLM Eval Inserted Before 850K, 2026-06-19

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm5-l-800k-vllm-eval-inserted-before-850k-2026-06-19).

### DFM5-L 900K vLLM Eval Launch, 2026-06-20

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm5-l-900k-vllm-eval-launch-2026-06-20).

### DFM8-XL 1250K-1450K Eval Scheduler, 2026-07-14

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm8-xl-1250k-1450k-eval-scheduler-2026-07-14).

### DFM8 XL Step 1350K Qualitative Smoke

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm8-xl-step-1350k-qualitative-smoke).

### DFM8 Seventh Epoch Sampling

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm8-seventh-epoch-sampling).

### DFM8 XL Future Eval Plan Extension

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm8-xl-future-eval-plan-extension).

### DFM8 XL Latest Resume Point

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm8-xl-latest-resume-point).

### DFM8 XL 1600K+ Eval Scheduler Restart

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm8-xl-1600k-eval-scheduler-restart).

### DFM8 XL 1600K Eval Failures

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm8-xl-1600k-eval-failures).

### Current GSM8k Eval Prompt Contract

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#current-gsm8k-eval-prompt-contract).

### DFM8 XL Resume Point, 2026-07-24

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm8-xl-resume-point-2026-07-24).

### DFM8 L Resume Point, 2026-07-24

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm8-l-resume-point-2026-07-24).

### DFM8 L 50K/100K Evaluation Plan, 2026-07-25

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm8-l-50k-100k-evaluation-plan-2026-07-25).

### Demand-Driven Persistent vLLM Comparison, 2026-07-25

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#demand-driven-persistent-vllm-comparison-2026-07-25).

### DFM8 L Suite-Average History Repair, 2026-07-25

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm8-l-suite-average-history-repair-2026-07-25).

### 2026-08-07 FlexOlmo Comparison Evals — Complete Results

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#2026-08-07-flexolmo-comparison-evals-complete-results).

### 2026-08-07 DFM8 L Epoch 3 Training Restart

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#2026-08-07-dfm8-l-epoch-3-training-restart).

### 2026-08-10 DFM8 L Epoch 3 Recovery From Step 720000

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#2026-08-10-dfm8-l-epoch-3-recovery-from-step-720000).

### DFM8 L Campaign Historical Failure Count (2026-08-10)

[Open the recovered concept collection](current-state/dfm5-xxs-step-50k-full-eval.md#dfm8-l-campaign-historical-failure-count-2026-08-10).
