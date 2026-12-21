---
type: Runbook
title: Prelude first50K on both Mimir2 instances
description: Authorized16-rank Prelude SFT with HSDP, multi-node CUDA suspension and queued XXL-wide continuation.
status: draft
confidence: high
last_updated: 2026-12-01
tags: [prelude, sft, multinode, scheduler, recovery]
---
# Prelude first50K on Mimir2

On2026-11-30 the user moved the first50K Prelude–Mimir SFT updates to both
Mimir2 instances (port2822), requested multi-node CUDA checkpointing without
waiting for full-size qualification, removed5K/10K/25K evaluations, and queued
XXL-wide continuation afterward. This supersedes the pending DFM after550K
handoff in [the earlier plan](prelude-mimir-sft-50k-schedule.md). All11025
pending duplicate after550K rows on DFM were marked skipped through the store;
the running Micro550K row was untouched and its600K terminal gates can release.

## Selected run

Remote root: `/work/mimir/HRM-Text/logs/training/prelude-mimir2-sft-20261130`.
Local preparation/evidence uses the same relative path under `/work/dfm/HRM-Text`.
Checkpoint root: `/work/mimir/HRM-Text/checkpoints/hrm/prelude-mimir-sft-mimir2`.
Export root: `/work/mimir/HRM-Text/exports/prelude-mimir-sft-mimir2`.
W&B remains `peter-sk-sdu/DFM5/prelude-mimir-sft-20261130`, display name
`prelude-mimir-sft`; no production updates existed in the superseded run.

- 16 ranks, HSDP mesh2×8,16384 packed input tokens/rank, GAS1,262144 global budget.
- 16384-token whole-example admission cap, causal attention and target-only loss.
- No transformer activation checkpointing or forward resharding;256-token
 target-only head chunks retain their loss recomputation.
- BF16 computation, FP32 master parameters/reductions/AdamW state, FA4 and compile.
- Fresh AdamW β=(0.9,0.95), ε=1e-8, no weight decay, clip1.0, no LR auto scaling.
- Exact full16-rank packing census:534406 updates for408409857 admitted rows,
 139629172096 input tokens; preserves the partial epoch tail.2843 overlength
 examples are dropped whole, with no truncation.
- LR0→1e-4 over5000 updates, immediate cosine to1e-5 at534406.50K is an execution
 stop, not the LR endpoint. This supersedes the534425-update32K/8-rank clock.
- Regular disk checkpoints every5000 updates, rolling recovery checkpoints
 every500 updates, and mandatory final50K save. CPU backups preserve evaluated
 checkpoints independently of GPU work.

## Scheduler and continuation

Authoritative SQLite: `/var/tmp/prelude-mimir2-sft-20261130/jobs.sqlite`.
Persistent backup: run-root `plan/state.backup.sqlite`.
One coordinator on node0 and a node1 authenticated evaluation worker on private
port29862 use persistent local vLLM pools. The28,664-row combined plan passed
artifact identity/flow, path and dependency checks and was published.
Baseline0 and50K evaluations retain DFM/IFEval/EuroEval/standard families.
There are no intermediate Prelude evaluation or suspension boundaries; the
CUDA/NCCL-shim hook remains enabled for explicitly requested runtime pauses.

XXL-wide resumes from its verified1170000 checkpoint after Prelude50K and its
actual GPU inference/export rows, in terminal mode. CPU publications never gate
training. Its remaining continuation/evaluation graph is copied into this sole
coordinator. The old XXL coordinator remains stopped. `resume_xxl.py` releases
only the exact recorded1170000 hold when the queued continuation is dispatched;
a newer hold must not be bypassed. The old plan's stop marker remains intact.

`trial-authorization.json` records the user's explicit CUDA trial authorization;
it is not a fabricated qualification receipt. The scheduler adapter accepts a
scoped trial tied to control root, checkpoint root and authorized50K limit,
while preserving the default full-size qualification gate for other launches.
Two focused tests cover the opt-in scope and default rejection behavior.
Run-specific recovery owns at most three attempts, retires only its exact
launcher, verifies all recorded remote ranks and GPUs drained, and restores the
latest complete model/AdamW/data-cursor checkpoint. It does not kill foreign
processes or clear unrelated holds. Uncertain remote cleanup fails closed.

## Preparation and qualification evidence

The exact downloaded snapshot and tokenizer IDs are reused from the prior
[fit qualification](prelude-mimir2-16k-qualification.md). The complete16K-selected
dataset is transferred separately. `data-manifest.json` checks every transferred
array, including token-store SHA256
`d11a95da558b2569d7d024347f1b9c31e59fe531e5868217308e81b429820ff8`.
Production launch waits for `data-ready.json`; baseline evaluation does not
need the training dataset. Frozen code, configuration, packing census, audited
plan, publication inputs and transfer receipts are retained under the run root.

The first tiny16-GPU HSDP/AdamW/EMA CUDA test completed one offload/restore cycle,
then failed during second-cycle checkpointing on node1. Its processes drained;
the original worker error lacked stderr. SSH worker diagnostics now preserve
stderr. A separate retry passed two cycles with exact final model, optimizer,
EMA and loss parity: offload43.39/44.01s, restore50.57/49.60s. This is small-model
evidence, not full-model qualification.

The first full-Prelude test failed in its test-only fingerprint routine because
scalar FP32 tensors cannot directly be viewed as bytes. Flattening before the
byte view fixes that issue; no CUDA suspension occurred in that attempt.
The retry checks exact per-rank model and AdamW fingerprints across suspension,
then continues optimizer updates. Results remain pending at this entry.

Baseline export is ready. Scheduler startup waits for disposable test cleanup,
not its numerical success. Dataset transfer/checksum verification and the
full-model test are in progress. **Publication is not evidence that baseline
inference or production optimizer updates have started.** Runtime receipts and
live progress must confirm those transitions.


## CUDA pass and baseline launch (2026-12-01)

Full-Prelude retry passed six updates with exact per-rank model and AdamW state
fingerprints across the step3 pause, then three successful further updates.
Offload74.148s, restore62.324s. Scope is full-model state preservation across one
pause, not a16-rank disk-restart qualification or long-duration pause test.
Evidence: `prelude-cuda-qualification/result.json` and16 `parity-rank*.json`
receipts. All test processes drained. This supersedes the pending result above.

Complete dataset transfer and SHA256 verification passed (`data-ready.json`).
The534406-update clock and16K admission view are ready for production.
Coordinator PID228543 and the remote worker started baseline evaluations.
Initially eight judged shards plus one independent shard occupied nine GPUs;
those completed and124 clients filled all16 GPUs. This was inherited
`judged-phase-complete` serialization, not a nine-GPU hardware limit.

## Remote transport incident and repair

At high client concurrency, three coordinator HTTP calls reset while the remote
worker continued computing. `RemoteEvalNode` latched uncertainty; the old pool
then raised a generic error for every newly dispatched client, causing a large
failure cascade (915 failed baseline rows in one snapshot). These are scheduler
failures, not evidence that Prelude failed those benchmarks. A short
maintenance stop considered for phase-gate edits was removed before this
incident; the runner returned to running without restart.

New dispatch was fenced and an owned soft stop installed to drain claims.
`repair_transport.py` waits for the old coordinator and both pools to drain,
queries the exact tokens of the three lost acknowledgements, preserves completed
results, resets other failed baseline rows and their downstream publication
rows, removes scheduling-only judged-phase barriers while retaining source and
export dependencies, and restarts the single coordinator/worker pair.
The script releases its administrative lock in `finally`; an unsuccessful
repair retains its owned stop rather than leaving an abandoned lock.

Transport changes: HTTP accept backlog256; at most eight simultaneous control
requests per remote adapter; bounded retries of same-token/fixed-generation
idempotent operations on transport errors; protocol/generation errors still
fail closed. An uncertain pool now defers unsubmitted jobs instead of failing
them. Tests cover a lost accepted-submit response, preserved one-time execution,
uncertain admission deferral and a64-client burst. Repair completion and resumed
inference still require live verification; do not treat a running service as
proof of evaluation progress.


First transport repair reconciled all three originally lost acknowledgements
as successful remote jobs and reset the remaining failed rows; already-published
CPU descendants are recomputed while successful inference is preserved. It also
removed13347 scheduling-only phase-gate edges across the combined continuation
plan. A restart-specific admission bug then rejected three new submissions:
the fresh worker starts closed, and a coordinator with no initial export/train
row previously never reopened it. Pool construction now performs a verified
remote drain/reopen before new admission; a regression covers restart directly
into evaluation. A second owned drain/restart is pending at this entry.

The full dataset checksum receipt and resolved Hydra configuration passed.
Prelude50K and XXL-wide1200000 remain pending under the sole coordinator;
production Prelude optimizer updates have not yet started.


Second repair completed and coordinator PID260030 started with a fresh worker.
Initial verified state:124 active clients,62 on the remote worker, remote
admission open, uncertainty false, no failed rows and no administrative lock or
stop marker. The first repair's three lost responses were all successful;
915 failed/cascade rows were reconciled/rearmed, followed by the three
restart-admission failures. Historical receipts are preserved under
`transport-repair-history/`.32 focused CPU tests pass. Successful inference
rows remain intact. Continued completed-example growth on both nodes is the
next verification, not implied by these admission counts.


## Post-repair progress verification (2026-12-01)

Coordinator260030 progressed from162 to195 completed baseline inference rows
with zero current failed baseline rows;124 clients and both eight-GPU pools
remain active. Saved Inspect sample records also grow, distinguishing slow
long generation from a scheduler stall. Some upstream task wrappers, including
MBPP, call `generate()` without an explicit token cap: observed completed
outputs reach the remaining16K context. The scheduler's model-info
`output_tokens=512` is not evidence that these requests are capped at512.
Benchmark budgets were not changed during monitoring. Full KV caches and
occasional preemption accompany these long requests, but completed examples
and generated tokens continue advancing. Production remains pending until the
baseline GPU block finishes; this entry is not a training-start receipt.

## Inference timeout retry loop and partial recovery (2026-12-01)

**Supersedes the interpretation above that busy GPUs plus increasing job counts
were sufficient evidence of healthy long-task progress.** Inspection of completed
sample `model` events revealed hundreds of hidden OpenAI read-timeout retries
(and some connect timeouts), although SQLite had no failed jobs. The default
client timeout was600s;128 connections per Inspect process and124 concurrent
jobs overloaded shared request queues. Some clients repeatedly retried while
other short jobs continued completing. Model metadata `output_tokens=512` does
not set an OpenAI request cap; those benchmark settings remain unchanged.

An owned dispatch fence and stop (`prelude-client-timeout-repair`) prevent new
claims during repair. Exact ledger-owned Inspect child processes received one
SIGINT to flush partial results; other active evaluations drain normally.
46 cancelled logs were archived and fully read/validated, retaining36104
completed sample/epoch records. `scripts/retry_dfm_inspect.py` uses Inspect's
`eval_retry` on these logs, updating only endpoint/model alias, transport timeout
and concurrency. A CPU mock test locally and on Mimir2 verifies that completed
samples are reused and only missing samples are generated. Runtime supports
`dfm_resume_log`, `dfm_resume_script` and `dfm_client_timeout` metadata.

Prepared restart:32 concurrent scheduler clients total,32 connections per DFM
client,3600s client timeout, vLLM64 sequences for0.95 generator allocation and48
for0.85 paired allocation. Model, benchmark prompts, sampling parameters and
output budgets are preserved. Completed inference stays done; interrupted
DFM rows resume from archived logs. `finish_timeout_repair.py` waits for owned
coordinator/worker drain, audits the modified plan, restarts one worker and one
coordinator, and releases its owned administrative fence even on failure.
A failed repair retains its owned stop. Live resumed progress and production
start are still pending at this entry.


The first timeout-repair publication attempt hit the store's deliberate
`Edit definitions separately from runtime state` guard; the transaction rolled
back, GPUs were drained, and the owned stop remained. The restart helper now
publishes definition changes first and status/attempt resets separately, only
after all claims have drained. The owned fence is reacquired explicitly on
retry. Standard OpenAI clients also use3600s timeout through the run-specific
benchmark configuration.21 focused runtime/transport tests pass; the mock
sample-reuse test also passes when endpoint/model alias changes.

Timeout repair restarted coordinator332234 and worker862408 after verified
empty GPUs on both nodes.667 completed inference jobs were retained;46 Inspect
partials retain36104 completed samples. The maintenance fence and stop were
cleared. First live verification:32 active jobs (16 remote), all16 GPUs active,
29 resume receipts loading29955 saved samples, and2407 newly completed sample
IDs beyond the archives. Sampled vLLM metrics show zero preemptions and32 queued
requests instead of hundreds. Job completion reached668; production remains
pending. Current hashes are in `deployed-source-hashes-post-timeout-repair.json`.

A sample-level audit corrects the recovery count above:36104 is the number of
archived records, not all completed results.31178 records are reusable successes;
4926 contain interrupted/error results with no output and must be regenerated.
Inspect's retry source explicitly excludes errored/invalidated samples. The
archives preserve both groups as evidence. Monitor new successful sample IDs
and model retry/error events, not just output-file record counts.

## Baseline shard coverage repair (2026-12-01)

Sample coverage inspection found a separate defect predating timeout recovery:
the two HellaSwag, BoolQ and ARC-Easy rows each evaluated their entire datasets
(10042,3270,2376 examples respectively). Upstream tasks ignore the scheduler's
DFM-specific shard arguments. MMLU-Pro's wrapper also called the upstream task
with its default random dataset shuffle before splitting: the first two3008-row
shards overlapped on753 IDs, leaving incomplete unique coverage across four rows.
This supersedes any assumption that scheduler shard counts prove disjoint coverage.

Prepared corrections disable MMLU-Pro's upstream shuffle before partitioning and
add shard-aware wrappers for the other three tasks, preserving upstream solvers,
scorers and generation settings. Four CPU coverage tests pass; an actual Inspect
mock retry test passes locally and on Mimir2, proving selected completed samples
are reused, excluded samples stay excluded and only missing samples generate.

The ten exact affected client claims were fenced and interrupted to flush logs;
unaffected inference continues. `shard-repair/` holds canonical datasets with
checksums, exact claim/signal receipts and archived partials. Retry sources are
being rebuilt from validated successful answers with disjoint explicit sample-ID
selections. Every retained input/choice/target must match its canonical example;
all source logs remain available. This entry records a repair in progress, not
successful publication or production training start. `monitor_active.py` adds
per-task sample-count snapshots alongside the existing progress monitors.

Repair publication completed at04:28CET without restarting the coordinator or
worker. All retained answers passed canonical input/choice/target validation.
Unique reusable answers: MMLU-Pro6162/12032, HellaSwag1326/10042,
BoolQ1903/3270, ARC-Easy879/2376. Overlapping records are retained in immutable
source logs; each new retry source selects a disjoint canonical ID partition.
Original cumulative token counters remain in archives; merged sources start with
empty cumulative usage to avoid attributing one source's totals to the union.

The run-specific suite config now selects the three shard-aware wrappers, also
fixing future50K evaluation dispatch. MMLU-Pro's stable source-order correction
is deployed. Graph, artifact-isolation and artifact-flow audits passed before
publication; `shard-repair/published.json` records updated jobs and source hashes.
The owned dispatch fence was released and all ten repaired clients were reclaimed.
Unrelated evaluations continued, reaching1022 completed inference rows with23
running and no failures. Actual resumed generation remains to be verified.

Live coverage verification subsequently passed for all ten logs: selected IDs
are pairwise disjoint within each task and their union equals its canonical full
dataset. Inspect's dataset `samples` records the full task size while its logged
`sample_ids` records the selected subset; compare these fields accordingly.
Receipt: `shard-repair/live-coverage-verification.json`. All16 GPUs are active
again, and MMLU-Pro logs have written records beyond their reusable-source counts.
18 wrapper/CLI tests pass, plus the real Inspect partition-resume mock on both
machines. Baseline completion and production training remain pending.

A follow-up six-client restart was unnecessary. Empty intermediate ZIP sample
counts were incorrectly interpreted as Inspect refusing reuse because the
synthetic logs retained `dataset.shuffled=true`. Direct inspection subsequently
proved all upstream examples already have stable IDs and `eval_log_sample_source`
returns saved answers even with that flag. Do not infer failed reuse from a
temporarily empty sample journal; test the actual source function first.
`shard-repair-v2/` preserves this follow-up's claims, partials and direct reuse
checks. Rebuilt canonical sources explicitly mark their canonical order and
retain additional successful answers: HellaSwag1359, BoolQ1936, ARC-Easy976.
The original disjoint-sharding correction remains necessary and verified.

### HellaSwag tail parallelism

Once the short-job queue drained, the two corrected HellaSwag shards still had
about8500 examples left and would dominate wall time while other GPUs became
idle. Replaced only this baseline task with16 scheduler inference units and16
matching CPU exports. Each selects627 or628 canonical IDs; total coverage remains
10042.1557 unique completed answers were validated and retained. The old two
inference/export pairs remain as superseded `skipped` history, not missing coverage.

`hellaswag-wide/published.json` records the replacement and dependency changes.
The existing merge reads16 shard directories; training waits on the16 new GPU
rows in terminal mode and not on their CPU exports. Graph, artifact isolation,
artifact flow and the normalized GPU-progress policy passed before publication.
Only two exact clients were interrupted; other inference and the coordinator/
worker stayed live. No prompts, output budgets or sampling parameters changed.
The global32-client limit remains. This changes baseline job counts:1059 required
inference rows plus two superseded historical rows, versus the original1045.

A subsequent30-minute sample-rate check showed two MMLU-Pro shards and PIQA
would dominate the remaining tail. Applied the same validated redistribution:
MMLU-Pro now has16 baseline units covering12032 IDs, retaining8518 successful
answers; PIQA-English has4 units covering1838 IDs, retaining979 successful
answers. `mmlu_pro-wide/` and `piqa_en-wide/` contain canonical datasets, original
claims/partials, checksum-bearing sources, coverage proofs and publication receipts.
Only the five selected clients were flushed. Other inference continued.

Each task's existing merge now uses the replacement directories; direct GPU gates
were rewired to new inference rows and CPU exports remain independent of training.
The original four MMLU-Pro and one PIQA inference rows (and their exports) remain
as superseded history. Required baseline inference is now1074 rows, plus seven
superseded historical inference rows. Global concurrency remains32; model,
generation settings, scoring, sample coverage and the50K training plan are unchanged.

At06:04CET on2026-12-01 all replacement inference clients had started. Their
actual Inspect headers (not only prepared source manifests) select exactly10042
HellaSwag IDs across16 shards,12032 MMLU-Pro IDs across16 shards, and1838 PIQA
IDs across4 shards, with no within-task overlap. Receipt:
`wide-live-coverage-latest.json` in the run root. Baseline inference stood at1043
complete and31 running, with no pending or failed rows; production remained
pending. Selection coverage is not yet a completion or scoring-success claim.

At06:22CET all16 replacement MMLU-Pro inference jobs were done. A full sample
record audit verified12032 unique IDs, exact agreement with every shard's selected
IDs, nonempty scores, and no sample errors; all16 Inspect headers report success.
Receipt: `mmlu-pro-completion-audit.json`. Other baseline tasks remained running;
this is task-level completion, not baseline or training-start completion.

At06:46CET the same full-record completion audit passed all16 HellaSwag shards
(10042 unique scored IDs) and all4 PIQA-English shards (1838 unique scored IDs).
Every selected ID has a score and no sample error; all headers report success.
Receipts: `hellaswag-completion-audit.json` and `piqa_en-completion-audit.json`.
Baseline stood at1070 complete with four BBH/ARC-Easy jobs running; production
was still pending.

## Production handoff verified (2026-12-01,07:06CET)

All1074 required baseline inference rows completed successfully. The seven
superseded historical inference rows remain skipped with replacement coverage
verified above. All696 completed DFM Inspect headers report success, with no
missing artifacts. All baseline result exports, merges, ten averages and the
report are done; administrative teardown rows may finish independently.

The existing scheduler dispatched the production trainer after clearing both
nodes' evaluation servers. Session `4c037a2419184607963e879482b20b19` registered
all16 CUDA-checkpoint ranks across `j-12485689-job-0` and `j-12485689-job-1`.
Observed79 actual optimizer updates, all with finite loss and gradient norm;
median of the latest30 update times was1.293seconds. All16 GPUs were active.
This supersedes every earlier pending-training snapshot on this page.

The selected16K causal target-only HSDP configuration remains in force. Regular
5000-step and rolling500-step disk checkpoints are configured; the checkpoint
backup worker is live. No production disk checkpoint is claimed at step79.
XXL-wide's1200000 continuation row remains pending behind the Prelude50K plan.
Evidence: `production-start-proof.json`, `completed-inspect-header-audit.json`,
`metrics.jsonl`, and the session's native `control/launches/*/launch.json`.

## Learning-rate review at6000 updates (2026-12-01)

User requested assessment, not a schedule change. Archived actual metrics in
`metrics-review-step6000.jsonl`. Arithmetic means of per-update metrics show:
steps501–1000 loss0.669608, token accuracy82.1328%, exact accuracy39.2519%;
steps2001–3000 loss0.724053,81.2760%,38.8811%; steps4001–5000
loss0.810390,80.0012%,37.0922%; steps5001–6000 loss0.842843,
79.5238%,36.5195%. Mean LR in these windows is1.5e-5,5e-5,9e-5,1e-4.
This sustained deterioration during warmup is evidence that1e-4 may be too
aggressive; it supersedes any interpretation of earlier finite-gradient reports
as evidence of good optimization. Finite gradients establish numerical stability
only. Batch/source/length variation and absence of fixed-batch validation prevent
causal attribution. Exact accuracy is teacher-forced correctness of every
supervised token within a packed example, not generated benchmark exact match.
Recommendation: investigate a2e-5 rate using controlled comparisons/fixed
validation; no production LR or scheduler change was made during this review.

LR comparison verified against both public v0.2 cards on2026-12-01: Prelude SFT
Propella and Prelude Marianna-midtrain SFT Propella both report peak8e-5,
3% warmup and linear decay over55892 updates/two epochs. Both use32 packed
32768-token sequences/update (1048576 nominal input tokens,4× this run's budget),
assistant-only AdamW with matching betas/epsilon/weight decay/clipping. These are
the SFT settings, not Marianna's earlier midtraining recipe. The original local
proposal in [Prelude preparation](prelude-dfm15-sft.md) was peak2e-5, approximately
1000-update token-based warmup, cosine to2e-6. The subsequently implemented plan
superseded that with peak1e-4/5000-update warmup/cosine to1e-5. Public references:
[Propella](https://huggingface.co/openeurollm/Prelude-SFT-Propella-Excellent-v0.2),
[Marianna + Propella](https://huggingface.co/openeurollm/Prelude-Marianna-midtrain-SFT-Propella-Excellent-v0.2).

## User-added10K suspend/eval/resume (2026-12-01)

The user's new request supersedes the earlier prohibition on10K evaluation.
Added2205 scheduler rows: a native10K suspension boundary plus the full2204-row
checkpoint evaluation/publication block, cloned from50K with isolated10K paths.
The continuation row waits on10K GPU inference/export in terminal mode; CPU
publication does not gate resume. The50K stop/evaluation and subsequent XXL-wide
continuation remain. LR and optimizer state are unchanged.

The live trainer received native queue boundary10000; future disk restarts inherit
`suspend_after_steps: [10000]`. At10K the scheduler verifies the disk checkpoint,
holds and CUDA-offloads both nodes, runs the full evaluation, then restores the
same session for continuation to50K. A12-hour offload lease is configured.
Graph, artifact isolation/flow and per-row path checks passed before publication.
Evidence is under `schedule-10k/` in the run root.

Changing the live boundary required coordinator replacement, preserving detached
launcher468229 and its16 ranks/session4c037a2419184607963e879482b20b19. Initial
replacement526258 correctly failed its remote drain guard because native trainer
GPU processes were present. Added a run-specific worker guard that permits only
validated local ranks of this exact session/launcher receipt and rejects foreign
GPU PIDs or identity/session mismatch. Positive and rejection fixtures passed.
Worker1373239 and coordinator526921 then reattached successfully; the native
trainer advanced past7734 without restart and the10K train row is running.
No GPU ownership check is disabled globally; the run-scoped guard is in
`reattach_guard.py`, invoked by `eval_entry.py` for the worker.

Language-accounting check: the sampled DFM15 metadata has no per-language token
census. The verified source-domain receipt at
`data/category_preparation/dfm15-epoch0-source-domains-20261020/receipt.json`
provides source-level epoch-zero instruction-plus-response exposure134516630734,
including repeated samples; its language/chat category is a task domain, not a
natural-language breakdown. Prelude's retokenized unfiltered epoch totals
139691134051 input tokens and50291221274 supervised tokens (`assembly.json`).
These totals must not be presented as per-language counts or compared with the
underlying unique token store without specifying the counting convention.

### Focused 5K and 10K comparison at the 10K break — 2026-12-01

Supersedes the full10K evaluation block above. User requested quick standard/DFM
benchmarks and knowledge tasks where base Prelude exceeded Mimir v1.8, with
EuroEval restricted to that knowledge-win list, and the same suite on the saved5K
checkpoint during the10K suspension. `select_5k_10k.py` installed85 isolated5K
rows and skipped2119 unwanted10K rows under an owned dispatch fence. Each
checkpoint has42 inference rows across17 tasks:

- DFM: mmlu_pro, triviaqa, arc_easy, arc_challenge, openbookqa, commonsense_qa,
  socialiqa, piqa_en, boolq, winogrande.
- Standard: MMLU, GSM8k, HellaSwag, ARC, Winogrande, BoolQ.
- EuroEval: trivia-et only.

Base summary `wandb/run-20261201_070636-prelude-mimir-sft-20261130/files/wandb-summary.json`
on Mimir2 versus the frozen v1.8 summary referenced in
`config/model_comparison_baselines.json` confirms MMLU-Pro accuracy50.482% versus
42.387%, TriviaQA F1 35.635% versus29.484%, and trivia-et accuracy23.667% versus
20.333%. The v1.8 summary's suite/headline checkpoint mismatch remains a caveat;
these are saved task-metric comparisons, not evidence of statistically significant
wins. Standard baseline generation timings include MMLU3m49s/shard,
GSM8k1m05s/shard and HellaSwag15m34s/shard. Several other baseline wall times
include prior transport stalls, so the two-checkpoint ETA is provisional.

10K GPU evaluation runs first;5K export/inference then runs in the same suspension.
The50K continuation has terminal gates on both checkpoints' GPU rows, while task
exports/merges remain independent CPU work. Full-suite averages/reports are
explicitly skipped for10K to avoid presenting a subset as a complete suite.
The existing5K disk checkpoint is `fsdp2_step_5000` with
`checkpoint_state_step_5000.json`. No trainer restart or LR edit occurred.
Full50K evaluation and the queued XXL-wide continuation remain unchanged.

Graph, artifact isolation/flow and per-row checks passed. After publication,
coordinator phase was running, native training advanced to9849, the administration
lock was released, and43 new5K GPU/export dependencies were present on50K
continuation. Receipts: `schedule-10k/focused-audit.json`,
`focused-installed.json`, and `before-focused.sqlite` in the run root.

2026-12-01 follow-up: user explicitly removed MMLU-Pro from both5K and10K.
This supersedes its inclusion in the17-task list above: each checkpoint now has
16 benchmarks and38 inference rows. All18 associated MMLU-Pro inference,
result-export and merge rows were pending and are now explicitly skipped.
Graph normalization/validation passed; the5K wait and50K continuation retain
terminal dependencies, so skipped MMLU-Pro rows cannot block evaluation or
training resume. The dispatch fence was released. Receipt:
`schedule-10k/removed-mmlu-pro.json`. Standard MMLU remains selected.

2026-12-01 11:36 CET verification: both focused checkpoint suites completed all
38 inference rows each without failures. Evaluation servers shut down and the
scheduler dispatched continuation to50K. Native metrics now reach11391 at about
1.31 seconds/update, confirming training progressed beyond the10K suspension.
This verifies the production evaluation/resume handoff, rather than only a
successful scheduler claim. Evidence: live `metrics.jsonl` and `plan/runner.log`.

### Focused checkpoint results — 2026-12-01

Merged0K/5K/10K comparison is archived locally at
`logs/analysis/prelude-0k-5k-10k-20261201/comparison.csv` with raw merged standard
and DFM metrics in `merged-results.json`. All three HF export receipts identify
the correct distinct checkpoint tags. Fourteen of16 accuracy/F1 task scores
fell from5K to10K; standard BoolQ and EuroEval trivia-et increased. Notable
5K→10K percentage-point changes: TriviaQA F1 −11.95, DFM ARC-Easy −16.41,
SocialIQA −15.92, CommonsenseQA −13.76, PIQA-English −10.55; standard MMLU
−3.53, HellaSwag −7.20, GSM8k −0.99. TriviaQA0K/5K/10K F1 is
35.63/37.63/25.68, so10K is also below the base checkpoint on this knowledge task.
This supports a real evaluation regression relative to5K, but does not isolate
LR causality or establish irreversible knowledge loss. No LR change was applied.

Base standard MMLU/HellaSwag/ARC/Winogrande/BoolQ scored0 with100% invalid
responses; interpret their0K→SFT gains as including answer-format compliance.
GSM8k invalid rate declined78.85%→6.90%→5.31%. EuroEval trivia-et accuracy
is23.67/24.17/28.00%; MCC is−0.31/−5.35/7.30 (100×MCC). Its accuracy intervals
overlap, so do not claim a statistically established accuracy improvement.
MMLU-Pro was excluded by explicit user instruction and has no5K/10K result.

### Two-LR comparison campaign — 2026-12-01

User superseded the direct high-LR continuation to50K with this order:

1. Existing high-LR run reaches15K and runs the same16-task quick suite (38
   inference rows; MMLU-Pro excluded).
2. Fresh base-initialized low-LR run reaches50K, with quick evaluations at5K,
   10K and15K and the established full50K evaluation block.
3. Original high-LR run resumes its own15K optimizer/data/schedule state and
   continues to50K with its existing final evaluation.
4. Previously queued XXL-wide continuation follows.

Low-LR run root is
`/work/mimir/HRM-Text/logs/training/prelude-mimir2-sft-lr2e5-20261201`, checkpoint
root `checkpoints/hrm/prelude-mimir-sft-lr2e5-mimir2`, W&B run
`prelude-mimir-sft-lr2e5-20261201` in DFM5. It imports the identical base snapshot,
uses fresh AdamW, identical seed/data ordering, causal target-only objective,
16K/rank and262144 global input tokens/update. Warmup is0→2e-5 over1000 updates,
followed immediately by cosine decay to2e-6 at534406 (full-epoch endpoint, not50K).
Executing the native `update_lr` function at0/500/1000/534406 verified
0/1e-5/2e-5/2e-6. Low-LR launch uses distinct rendezvous port29871 and separate
control/KVS/session/checkpoint/export/result paths.

The complete existing step0 evaluation directory was copied verbatim, with
`baseline-reuse.json` explaining provenance and identical initialization. The
existing CPU backfill publisher logged3472 metric keys into the new run; receipt
`baseline-published.json` and log `baseline-publication.log`. Embedded original
inference provenance is retained; this is reused baseline inference, not a new
measurement. No baseline GPU rerun is scheduled.

`prepare_campaign.py` created2513 new rows. Both-node per-row preflight, graph
validation and complete-plan artifact isolation/flow passed. `install_campaign.py`
replaced only the coordinator, preserved live trainer573905/session
`bc550c5602e74cc9a53ebe232cbf6556`, and submitted native boundary15000. A brief
shared-filesystem boundary-lock release delay after coordinator termination was
handled by bounded retry without unlinking the lock inode. Coordinator593821 and
worker1419805 reattached; at verification step12506 was advancing, the15K train
row was running, native queue had15000 pending, and administration was unlocked.
Future disk restarts inherit high-LR suspend boundaries[10000,15000]; low-LR
config includes[5000,10000,15000]. CPU publication never gates GPU progress.

The worker guard now recognizes only validated local native ranks from the two
explicitly authorized run roots, checking launch command, trial control scope,
session/rank membership and process identities. A live-owned-rank check and a
foreign-PID rejection fixture passed. High-LR15K offload lease is48hours while
low-LR work runs; its native session may remain offloaded, with regular disk
checkpoint fallback. Independent CPU backup worker594655 waits for high-LR15K;
low-LR backup schedule includes5K/10K/15K/25K/50K. Original high-LR50K and XXL-wide
rows remain pending behind the new GPU-only terminal gates.

Correction to the earlier10K resume narrative: further inspection of
`control/recovery-*.json` found CUDA checkpoint action failure on rank468646.
The authorized recovery path used the completed10K disk checkpoint and relaunched
trainer573905. Progress beyond10K proves recovery/continuity, **not** successful
in-place CUDA restoration. The new campaign retains CUDA-checkpoint attempts and
explicit disk fallback; no successful CUDA restore qualification is claimed.

Campaign receipts are under the low-LR root's `campaign/`: `audit.json`,
`node1-audit.json`, `candidate.json`, `before.sqlite`, `handoff-before.json`, and
`installed.json`. Preparation scripts and receipt copies are also kept in the
corresponding local `logs/training/` directory.

### Low-LR launch failure and revised25K crossover — 2026-12-01

The15K quick evaluation completed38/38 inference rows. The low-LR launcher then
failed before its first update: its Python checkpoint-discovery assignment still
pointed at the high-LR checkpoint directory, although training YAML and scheduler
metadata correctly used the isolated low-LR directory. The native optimizer/
schedule/data contract check rejected this unintended resume. Existing retries
exhausted, the four low-LR train rows became failed, and terminal GPU-progress
policy let high-LR continuation proceed. At15:24 CET high-LR reached20793;
low-LR had no metrics or saved checkpoint. This supersedes any assumption that
the installed queue actually completed the requested low-LR launch.

The launcher now reads checkpoint_path directly from its own training YAML and
asserts the isolated low-LR root. Its exact pre-launch Python AST was executed
on CPU: it selected the low-LR directory and produced an empty resume-override
list, confirming fresh-base initialization without launching any ranks. Do not
bypass the training-contract validator. Receipt and original launch evidence are
under the low-LR root's `repair-launch/`.

The user explicitly changed crossover to **after the25K quick evaluation**.
There was no20K evaluation. Revised order: high-LR to25K plus the same16-task
quick suite; low-LR0–50K with5K/10K/15K quick evaluations and full50K evaluation;
high-LR25–50K with its existing final evaluation; then XXL-wide. Extra high-LR
progress after15K is retained. The repair re-arms all four failed low-LR train
rows, retains CPU-independent GPU gates, and queues native high-LR25000 while
preserving the currently live trainer. No21500 handoff was installed; that was
an uninstalled preparation superseded by the user's25K instruction.

Repair verification at15:27 CET: coordinator680682 and worker1452385 are live;
existing trainer636042 advanced to20936. The25K train row is running, its38
quick inference rows are pending, native queue is[25000], all four low-LR train
rows are pending again, and the administration lock is released. Approximate25K
arrival is16:55 CET. Low-LR remains unstarted until this boundary/evaluation.

2026-12-01 follow-up: user requested high-LR20K evaluation **during the25K
break, before25K evaluation**, plus low-LR20K and25K quick evaluations. Installed
230 pending rows under an owned fence, with graph/artifact isolation/flow and
new-row preflight passing. High-LR20K wait depends on completing training to25K;
high-LR25K wait then gates on20K GPU export/inference in terminal mode. Low-LR
native config now suspends at[5000,10000,15000,20000,25000], with20K/25K train
markers and GPU-only continuation gates. The same16 tasks/38 inference rows are
used at each boundary. No current trainer restart was needed; verification found
step21081 advancing and administration unlocked. Receipts:
low-LR `add-20k-25k/{audit,installed}.json`; script `add_20k_25k.py`.

High-LR15K scores were retrieved from complete merged outputs and the matching
HF source receipt (`step_15000`). Comparison through15K is archived locally in
`logs/analysis/prelude-0k-5k-10k-20261201/through15k.json`. Twelve of16 scores
improved from10K; eight improved versus5K and eight declined. This qualifies the
previous broad-regression observation:10K was a dip, not evidence of monotonic
collapse. Knowledge retention remains a concern: TriviaQA F1 is35.63/37.63/
25.68/28.96 at0K/5K/10K/15K. At15K standard MMLU56.91 and HellaSwag62.43 still
trail5K60.62/69.56; DFM ARC-Easy86.66, ARC-Challenge77.90, CommonsenseQA71.58,
SocialIQA68.17 exceed5K. No LR or optimizer modification was made to the high-LR
run based on these results; the separately authorized low-LR comparison remains
queued after the25K evaluation break.

### TriviaQA matched-output diagnosis — 2026-12-01

CPU-only audit of all32 successful Inspect logs (8 shards ×4 checkpoints) found
17944 unique identical question IDs, questions and reference aliases per
checkpoint, no duplicates, and reproduced every stored F1 score using the
installed scorer. No GPU inference or training change was needed. Evidence:
`logs/analysis/prelude-triviaqa-20261201/` contains extraction/analysis scripts,
compact outputs, log receipts, `summary.json`, `summary.csv`, and reproducible
stratified review examples. Task: `dfm-evals/dfm_evals/tasks/gen5.py`, pinned
TriviaQA `rc.nocontext` validation revision0f7faf33a3908546c6fd5b73a660e0f8ff173c2f,
shuffle4242, temperature0. System prompt asks for as few words as possible.

The installed Inspect scorer uses normalized **word sets**, best over aliases,
on the **entire completion**, rounding each F1 to two decimals. It does not
extract a short answer or perform semantic judging. This explains why a correct
sentence containing the answer receives less credit than the bare answer.

| Diagnostic | 0K | 5K | 10K | 15K |
|---|---:|---:|---:|---:|
| Reported F1 (%) |35.63|37.63|25.68|28.96|
| Exact normalized word-set match (%) |21.49|29.31|13.52|20.05|
| Contains a normalized contiguous gold alias (%) |62.25|38.23|34.57|29.56|
| Optimistic alias-adjusted F1 (%) |64.55|42.97|39.19|34.58|
| Median answer words |11|2|9|2|
| Answers longer than8 words (%) |56.82|17.48|51.48|24.51|
| Token-limit termination (%) |16.71|0.14|0.40|0.26|

Alias-adjusted F1 awards1 whenever a whole normalized reference alias appears,
otherwise retains original F1. This is a deliberately optimistic formatting
counterfactual, **not semantic accuracy**: an answer can mention a correct entity
while contradicting it or adding false facts. Alias absence can also miss valid
synonyms/inflections or expose ambiguous/incomplete gold answers. Base alias
presence is especially inflated by runaway long responses (mean1725 words;
2998 token-limit terminations), so it must not be interpreted as62% base accuracy.

5K→10K raw F1 loss is11.95pp; optimistic formatting adjustment leaves3.78pp.
Thus verbosity is a substantial contributor at10K, alongside genuine wrong
answers. At15K the adjusted gap versus5K remains8.39pp, close to the raw8.68pp
loss. The10K→15K F1 rebound mainly reflects shorter answers and does not establish
knowledge recovery: alias presence falls34.57%→29.56%. Of5259 exact5K answers,
2921 fall below0.5 F1 at10K (1204 still contain an alias);2362 fall below0.5 at15K
(404 still contain an alias). A reproducible review of30 alias-loss examples
at each later checkpoint found many clear changed entities, plus some ambiguous
or semantically acceptable variants; do not label every lexical miss incorrect.

Concrete stored examples: Nicaragua language changes `Spanish`→`The official
language of Nicaragua is Spanish.` (format penalty). Girl with a Pearl Earring
changes5K `Johannes Vermeer`→15K `...Dutch artist Tracy Chevalier.` (wrong entity
relative to reference). Palais du Luxembourg city changes5K `Paris`→15K
`Brussels`. These cannot be repaired merely by trimming verbosity. Empty outputs
are zero at all SFT checkpoints; explicit uncertainty/refusal-like phrases and
thinking markers are negligible. Conclusions concern observed answer behavior;
this audit does not prove erased latent knowledge or isolate LR as the cause.

2026-12-01 17:43 CET live verification: high-LR reached25000 and its deferred20K
and25K quick evaluations both completed38/38 inference rows. The repaired
low-LR run has now actually started and advanced to1114, with LR approximately
2e-5 after its1000-update warmup; the scheduler is running its5K train boundary.
This supersedes the earlier unstarted/failed launch state. High-LR remains at25K
for continuation after low-LR50K and its evaluation.

2026-12-01 high-LR trend through25K: merged20K/25K metrics and corresponding HF
source receipts were verified; archive
`logs/analysis/prelude-0k-5k-10k-20261201/through25k.json`. Against5K,25K improves
10/16 task scores and declines on6/16; this is a task-dependent tradeoff rather
than uniform degradation. Standard GSM8k grows69.60→73.77, while MMLU declines
60.62→55.74, HellaSwag69.56→62.19 and ARC77.47→73.55. DFM ARC-Challenge improves
68.94→75.60, CommonsenseQA67.32→70.84 and SocialIQA66.63→69.29. TriviaQA remains
weak: F1 at5K/10K/15K/20K/25K is37.63/25.68/28.96/26.49/25.81;25K is11.82pp below
5K and9.82pp below base. DFM Winogrande drops63.89→59.00. EuroEval trivia-et
accuracy rises24.17→30.00. The earlier detailed output audit covered only through
15K, so later TriviaQA declines must not be assigned the same formatting/semantic
proportions without inspecting those later outputs. Low-LR comparison evaluations
have not yet completed; no claim of low-LR superiority is supported yet.


## Low-LR 50K–100K continuation and eval recovery — 2026-12-02

User requested fixing stalled50K evaluations and scheduling low-LR50K–100K
next, with no change to XXL. This supersedes the earlier immediate high-LR
25K–50K crossover: queue is now low-LR50K evaluation → low-LR50K–100K →
full100K evaluation → existing high-LR25K–50K/full evaluation → XXL.
XXL job definitions/dependencies are byte-for-byte unchanged in candidate audit.
No new intermediate evaluation boundaries were added.

Added2205 rows cloned from the existing full50K block, remapping checkpoint,
export, result and publication paths to100K. Complete graph, artifact isolation,
artifact flow and input preflight passed with zero issues. GPU-only terminal
gates retained via normalize_jobs; CPU publication does not gate continuation.
Training stop_after_step becomes100000; full-epoch534406-step schedule, LR2e-5,
1000-update warmup, optimizer and data remain unchanged. Launcher upper bound
now reads stop_after_step rather than hardcoding50000. Executed its actual
selection preamble CPU-only: selects step_50000 from the low-LR checkpoint
root, with optimizer metadata and shard extents verified.

Coordinator1245919 and drained worker1699943 installed after fixing a completed
remote-job error wrongly classified as transport uncertainty (see multi-node
evaluation runbook). One failed Danish idiom shard rearmed. Scripts/receipts
and before.sqlite are in logs/repairs/prelude-mimir2-eval-20261202/ on Mimir2.

Continuation admission receipt extended to100K under the explicit user request,
retaining mandatory disk checkpoints and existing CUDA/disk recovery behavior.
100K added to independent persistent backup worker. Post-restart verification:
completed50K rows rose483→505,32 active, zero failed, node1 uncertainty false;
queried vLLM metrics on both nodes show thousands of completed requests and
live requests. Failed idiom shard is running again.


### Low-LR50K results — 2026-12-02

Checkpoint-specific merged results and frozen summary evidence are archived in
`logs/analysis/prelude-low-50k-20261202/` with reproducible `build.py`.
Semantic-v1 at50K:standard77.88,DFM70.13,EuroEval69.87,Danish67.94,
Math/Code72.43,English76.48,overall68.09. Frozen Mimir v1.8 overall69.90,
EuroEval64.07.25K→50K is mixed:Winogrande improves (standard74.59→76.72;
DFM68.67→70.48),GSM8K86.96→85.29,TriviaQA F154.90→54.59,
Estonian Trivia27.83→23.00. Base standard zeros reflect answer-format failures.

Do not use unversioned task fields from the50K W&B summary:some retain copied
baseline metrics despite fresh50K aggregates. Read each checkpoint's
`merged_metrics.json` and assert step50000. The historical v1.8 task reference
is3.85M; its frozen headline averages are3.8M and suite averages3,768,319.
Keep this checkpoint mismatch explicit when comparing the two tables.


### Full low-LR epoch queued — 2026-12-02

User extended the low-LR continuation after100K evals through epoch end.
This supersedes the earlier100K→high-LR queue order:low-LR100K eval→
150K→200K→250K→300K→350K→400K→450K→500K→534,406, with the full
existing evaluation block at every boundary; then high-LR25K–50K and XXL.
XXL definitions remain unchanged.19,845 new rows passed graph, artifact
isolation/flow and both-node preflight. Existing active100K row and token were
preserved; dispatch fence released and training verified at54,137 afterward.

Next launch retains the full534,406-step schedule:1000 warmup,peak2e-5,
cosine floor2e-6. `stop_after_step` now534406; intermediate boundaries use
multi-node CUDA suspension, final boundary stops with a regular disk checkpoint.
The already-running100K launch retains its loaded configuration. Future launch
resume selection passed optimizer/shard checks. Independent backup coverage
extends to every new boundary. Evidence:`logs/repairs/prelude-full-epoch-20261202/`.
