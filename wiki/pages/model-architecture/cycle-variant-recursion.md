---
type: Runbook
title: Budget-bounded mixed recurrence
status: draft
confidence: high
last_updated: 2026-11-24
tags: [training, recurrence, backpropagation, qualification]
---
# Budget-bounded mixed recurrence

The default-off implementation samples positive H/L cycle counts per microbatch
for the stateless `hrm_nocarry_bp_warmup` baseline. This is separate from
[MixedLM attention](../current-state/2026-11-15-dfm11-mixedlm.md). No training
queue or current experiment has been changed.

## Semantics and interface

Set `arch.cycle_variants=full_budget`; `off` preserves fixed-depth training.
`arch.cycle_variant_seed=null` uses the run seed. Sampler version1 is recorded
as `arch.cycle_sampler_version` and in each checkpoint's `cycle_sampling`
metadata. The pool contains all positive `(H,L)` with `H*(L+1) <= bp_steps`.
BP16 has34 schemes; BP15 has30. The existing BP warmup controls the current
pool, and draws are uniform with replacement. A SHA-256-derived seed keyed by
sampler version, run seed, optimizer-step counter and one-based microbatch index
feeds a private Python RNG, so ranks and resumed steps draw the same schemes.

Forward overrides consume explicit `H_cycles` and `L_cycles` arguments. All
calls in each selected scheme are differentiable; the effective forward BP is
its actual call count. Stored nominal H/L counts still define evaluation and
HF export. Override pairs cannot be used with inference caches. Causal,
PrefixLM and MixedLM attention are supported; other architectures are rejected
at configuration validation. There is no runtime memory-driven budget fallback.

LR-auto uses the supervised-token-weighted **mean** of actual H and L backward
calls across the accumulation group, using the same globally averaged token
counts and weights as the training loss. It does not divide by summed counts
or apply a second GAS factor. Explicit module LR overrides take precedence.
A diagnostic shadow pass reproduces the draws without replacing the real
optimizer's effective LR counts. Logged `train/cycles/*` metrics include call
means, cycle means, budget and per-scheme counts for the reported step.

## Prewarm and continuation

With compilation enabled, `cycle_variants_prewarm=true` pre-warms every distinct
scheme in the maximum pool on the retained first real accumulation group. It
runs forward/backward only, restores RNG, buffers and pre-existing gradients,
and consumes no extra loader rows or optimizer steps. Per-rank reports are
written to `cycle_prewarm.rank*.json` in the checkpoint directory. They record
wall time, graph counts, compiler-cache limit and memory. Different future
packing shapes may still compile additional graphs.

The compiler cache is increased for the pool and representative batches unless
`TORCH_DYNAMO_CACHE_SIZE` is explicit; an explicit insufficient limit is rejected
instead of silently overriding it. `cycle_variants_prewarm=false` is available
for diagnostic use; the full memory qualifier forces pre-warm on.

Resume checks mode, sampler version, seed, BP range/warmup schedule and GAS
against checkpoint metadata. Legacy checkpoints with the feature disabled
remain compatible. An intentional change requires
`cycle_variants_allow_resume_change=true`, prints the old/new contract, and
records `cycle_sampling_continuation` in subsequent checkpoints. It does not
bypass the existing data, optimizer or carry checks.

## Memory qualification command

Use the HRM environment and a **resolved** training configuration:

```bash
/home/ucloud/miniforge3/envs/hrm/bin/python scripts/qualify_cycle_variants.py \
  --config logs/training/B_dfm11_prefixlm_lrauto_bpwarmup_20261111/resolved-config.yaml \
  --output logs/diagnostics/cycle-variants-full-NEW \
  --gpus 0,1,2,3,4,5,6,7
```

Default mode performs a dry run. Add `--execute` only with dedicated idle GPUs.
It refuses occupied GPUs (exit75), does not signal their jobs, and does not
reserve GPUs from the eval scheduler. If another workload appears during the
qualification, only the qualifier is stopped. Use a new output directory for
each invocation; receipts are not overwritten.

BP16 is tested first in fresh torchrun processes with the supplied architecture,
optimizer/EMA, FSDP, precision, activation checkpointing and token capacity.
The worker uses an actual sampled batch plus full-token-capacity long-sequence
and dense64-token layouts. It pre-warms all schemes, performs an optimizer step
for every scheme/layout, then100 mixed optimizer steps. It records allocated,
reserved and sampled device-wide memory on all ranks, compilation overhead,
throughput, the resolved recipe and software/data-metadata hashes. The small
synthetic layouts test memory, not language quality.

A pass requires at least2GiB physical GPU headroom on **every** GPU, no OOM,
complete rank reports and no monitoring errors. If BP16 fails for memory, BP15
is tested in fresh processes. Compiler/runtime errors or missing evidence stop
qualification; they do not justify a lower-budget fallback. If both budgets
fail, the report says unqualified. Batch size, context, precision and activation
checkpointing are never silently reduced. A selected budget applies only to the
measured recipe, not automatically to another objective, context or architecture.

## Verification and current limitation

Evidence directory: `logs/diagnostics/cycle-variants-20261115/`.

- CPU tests cover actual fixed-depth versus sampled gradients for all three
  attention modes, weighted accumulation, compiled steps, warmup, nominal export,
  checkpoint guard/override behavior, old-checkpoint compatibility and replay.
- Two-rank CPU/Gloo training checks rank-aligned draws and unequal per-rank
  supervised-token populations against a manually reduced gradient oracle.
- `cuda-suspend/result.json`: compiled single-GPU FSDP, all34 schemes pre-warmed,
  two real CUDA offload/restore cycles, exact model, optimizer/EMA and metrics.
- `cuda-suspend-two/result.json`: same parity on two GPUs, using **test-only
  legacy NCCL settings**. This does not replace the production NCCL-shim
  qualification documented in the [suspension runbook](../cooperative-cuda-suspension.md).
- `qualification-worker-small/rank0.json`: actual GPU worker exercised all34
  schemes over3 layouts plus100 mixed optimizer steps (202 updates total),
  passing on the small model. This is a worker smoke, **not full-size B memory
  qualification**.
- `full-recipe-admission/report.json`: the full B PrefixLM/target-only recipe
  passed configuration preflight, but all eight GPUs were occupied. No full-size
  workers launched and no budget was selected. **BP16 versus BP15 remains
  unqualified until the full-size experiment can run on idle GPUs.**

The historical plan was recovered from OpenCode session
`ses_e5b0ebcfbffenu0ot2vkh0mhj1` (November4). Its BP15-only choice and summed-GAS
LR divisors are superseded by the November15 user-approved BP16-first policy and
weighted-mean implementation. Historical memory estimates are not fit evidence.

## Dedicated validation pause authorized (2026-11-16)

The user requested the active Transformer PrefixLM trainer suspend at232000,
validate sampled recurrence and the prepared architectures, then resume the same
trainer from memory. The232000 request was accepted into the live control queue;
an explicit hold prevents the scheduler from restoring it during validation.
Only PrefixLM/target-only sampled recurrence is requested. Select BP16 first,
fallback to BP15 only on measured memory failure, and insert that experiment
after all three Embla runs and before the remaining ablations. Preserve the
existing trainer processes and release the hold after validation resources drain.
This is an authorized temporary validation pause, not cancellation of training.

The232000 pause completed: generation3, original trainer PIDs1273677–1273684,
regular `checkpoint_state_step_232000.json`, and verified CUDA offload to4MiB
per GPU. The first BP16 admission deferred because one regression test used
CUDA; no workers launched. The42-test architecture/recurrence suite then passed.
Dedicated full-size qualification was launched in
`logs/diagnostics/cycle-variants-232k-full-v2-20261116`; its result remains pending.
The existing managed supervisor owns restoration; no second recovery watcher
was started. The active control hold remains until qualification jobs drain.

BP16 full-size prewarm completed on all ranks:34 schemes,3 representative layouts,
85.47s on rank0,32 compiled graphs, peak allocated166719262208 bytes and peak
reserved178738167808 bytes. Optimizer/mixed-step qualification is still running;
these prewarm numbers alone do not select a budget. The post-Embla insertion
script is prepared at `scripts/schedule_dfm11_cycles.py`; it requires a qualified
report, unchanged source/software hashes and complete eight-rank results.

### BP16 selected by full-size validation (2026-11-16)

The pending budget decision above is now superseded: BP16 qualified at
`logs/diagnostics/cycle-variants-232k-full-v2-20261116/report.json`.
All8 ranks completed34 schemes across3 layouts and100 mixed optimizer steps.
Minimum sampled device headroom was10832MiB on every GPU, with no monitor errors.
Peak allocated was155.27GiB; sampled-update throughput was about2.43 steps/s
(0.412s/step). These measurements are qualification-layout throughput, not a
prediction for the full epoch. BP15 was not tried because BP16 passed.

The selected experiment remains B PrefixLM/target-only, full-budget sampling,
LR-auto with supervised-token-weighted call counts and the existing BP warmup.
Place it after the three Embla epochs and before remaining ablations. Queue
insertion is pending Embla's full-size validation and insertion.

## Queue and restoration verified

The BP16 PrefixLM/target-only experiment is now queued after looped Embla and
before remaining ablations, with17632 rows,50K/final eval blocks and committed
readback. Its launch uses dedicated GPUs, not the historical B template's
co-tenancy setting. The original Transformer resumed from memory at232000 and
was observed beyond233K. See [final232K validation](validation-232k-20261116.md).
This supersedes earlier statements that no queue changes or budget selection
had occurred. Full-size validation is a capacity/correctness result, not evidence
of training quality or convergence.

### Quality-first B recommendation, not a queued experiment (2026-11-24)

User asked for stronger fixed-parameter B without compute matching. Proposed
first candidate:H4/L3, six layers per stack,16 stack calls/96 block applications,
full BP16 after BP warmup and lr_auto=true. This is a hypothesis, not a measured
optimum; retain H2/L3 control and consider H6/L3 only after depth-scaling checks.
Prefer more H updates before greatly increasing L: more opportunities for
bidirectional state exchange is the architectural rationale, not empirical proof.
Do not claim equivalence to96 independently parameterized transformer layers.

Read-only epoch1 headline reconstruction:Transformer24 36.61,B24 H2/L1 34.65,
B H2/L3 warmup/LR-auto40.06,Transformer48 40.48. The B24 run has lr_auto=false
and BP4 from initialization, while B H2/L3 uses warmup/LR-auto; therefore this
is NOT a controlled estimate of the causal effect of increasing L cycles.
Source configurations:`scripts/schedule_budget24.py`; metrics from each
checkpoint's completed atomic average inputs. Variable-depth training is a
subsequent candidate, not evidence that inference-only extra cycles improve
this model. Existing full_budget sampling is uniform over H/L pairs and is not
a fixed-L outer-cycle curriculum. No run scheduled by this recommendation.

### H4/L3 and H3/L4 GAS1 capacity readback (2026-11-24)

Re-read full-size November16 report and all eight rank records: both H4/L3
and H3/L4 are explicitly present in the qualified BP16 scheme pool and
optimizer observations. Recipe is BF16 B,8 GPUs,FSDP FP32 parameters,
global262144/local32768 tokens,GAS1,no activation checkpointing. Campaign
peak155.27GiB allocated/166.46GiB reserved; sampled device headroom10832MiB.
These are campaign-wide peaks, not separate per-scheme peak measurements.
This establishes bounded fit for residual-addition B; cross-attention injection
and later software changes require their own qualification.

## Reduced-vocabulary fixed H3/L5 benchmark (2026-11-24)

User requested a disposable 100-update comparison of residual and bidirectional
cross-attention injection on DFM, after cooperative in-memory suspension and
with production restoration. This is fixed H3/L5 (18 stack calls), full BP18,
GAS1, global262144 tokens, BF16, FP32 FSDP/AdamATan2/EMA, lr_auto=true, no
activation checkpointing and no W&B initialization. Fresh models and the same
seed/batches establish performance only, not continuation quality.

The existing `data_io/trained_tokenizers/mimir_mini_en_da/tokenizer.json` has
65536 entries. `scripts/prepare_h3l5_benchmark_data.py` retokenized a seeded
subset of the admitted DFM11 mixture, preserving special tokens and separate
prompt/response boundaries; it does not impose DA/EN-only language selection.
`data/benchmarks/h3l5-daen-20261124` contains56504 examples,26600629 usable
shifted tokens and26657133 stored tokens. All eight ranks passed a CPU dataloader
preflight for100 full32768-token batches. Provenance and array hashes are in
its `receipt.json`; source data/tokenizers are unchanged.

Preparation: `scripts/prepare_h3l5_benchmark.py`; measurement worker:
`scripts/benchmark_h3l5.py`; receipts/configs:
`logs/analysis/b-h3l5-daen-20261124`. Uses the existing wide-fast campaign
supervisor under the original scheduler's exclusive training lease, with a
90-minute maximum pause and retained15-minute restoration reserve. The isolated
scheduler-plan helper accepts an explicit campaign command; its default is
unchanged. Diagnostic completion references the declared existing700K native
checkpoint and is not a saved benchmark model. Nine control/hold tests pass.
GPU measurements and verified production restoration are pending.

The initial719K suspension/offload succeeded, but its diagnostic command failed
before GPU initialization because the scheduler appends `stop_after_step`.
The wrapper now validates that positional scheduler override explicitly.
Original production processes were restored and advanced to719010; the first
campaign is complete with failed benchmark outcomes, not performance results.
The requalified retry is `logs/analysis/b-h3l5-daen-20261124-r2`, targeting720K;
it retains the first pause's time origin. Four cross-state CPU tests and tiny
full-BP18 forward/backward checks for both variants pass. The explicit scheduler
command was checked without GPU initialization before retry admission.

### Completed qualification and restoration

Retry completed100 updates per arm at720K, with identical batch hashes on all
8 ranks and finite losses throughout. No W&B calls were made. Same-seed shared
weights preserve baseline initialization through the cross-state constructor's
RNG fork. Timing is maximum across ranks per update, including data preparation
and synchronized compute, excluding setup before the update loop.

| Fixed H3/L5, vocab65536, GAS1 | Residual addition | Cross-attention |
|---|---:|---:|
| Mean seconds/update,1–100 including cold compilation |1.03987|1.09867|
| Mean seconds/update,11–100 |0.51122|0.54532|
| Median seconds/update,11–100 |0.50269|0.53861|
| Ten-update window means after update10 |0.49982–0.57898|0.53424–0.59419|
| Padded input tokens/second,11–100 |512782|480717|
| Peak allocated GiB/rank |158.00971|173.29688|
| Peak reserved GiB/rank |158.47852|173.61719|
| Minimum sampled device free GiB |17.89252|2.75385|
| Token-weighted training loss,updates1–10 |11.58753|11.57256|
| Token-weighted training loss,updates91–100 |10.76147|10.61031|
| Training loss,update100 |10.63678|10.46665|

Cross-attention takes6.67% longer per update and adds15.29GiB peak allocated
memory. Both fit on these8 B200s, but cross-attention's2.75GiB sampled free
headroom is narrow. This is one100-step run per arm, not independent repeated
qualification across all future batches. Fresh models use the normal5000-step
LR warmup (base LR0.0003, lr_auto=true); fullBP18 starts immediately. Lower
cross-attention training loss at100 updates is not a downstream-quality claim.

The original production identities survived both suspensions and the final
restoration receipt confirms advancing optimizer step720005. Campaign phase
is `complete`, report complete=true, and the original750K scheduler handoff is
preserved. Detailed results, loss aggregation and restored process identities:
`logs/analysis/b-h3l5-daen-20261124-r2/measurement-report.json` and
`restoration.json`. The prior pending-measurement statements above are
superseded by these completed results.

## B mixed-recurrence 50K results and evaluation repair (2026-11-24)

Mimir's B cycle-sampling run reached50K and continued toward100K. Its exported
50K EMA model evaluates with fixed H2/L3 (`L_bp_cycles=[3,3]`), not a sweep of
inference recurrence schemes. Complete standard-suite results versus DFM's
fixed H2/L3 residual run with BP warmup at the same50K point (percent):

| Standard task | Mixed recurrence | Fixed residual, BP warmup |
|---|---:|---:|
| ARC |25.43|24.57|
| HellaSwag |28.91|28.36|
| MMLU |29.49|31.53|
| Winogrande |50.20|50.59|
| BoolQ |37.83|43.76|
| DROP F1 |31.93|29.09|
| GSM8K |15.09|17.74|
| MATH |6.48|6.92|

There is no complete overall50K aggregate yet. Available base DFM results
include IFEval-DA final31.17, English PIQA49.46, CommonsenseQA20.56 and CoQA
F1 42.44. These are separately defined metrics, not additional rows to average
naively with the standard suite. Read-only evidence is retained locally in
`logs/repairs/bcycles-50k-20261124/scores.json`;121 completed EuroEval merge
artifacts are in `completed-merged-results.json`.

Investigation corrected the initial broad tokenizer-error diagnosis: all393
failed scheduler rows ended in `RUN_EXCEPTION ... TimeoutExpired` while
acquiring/replacing vLLM servers (253 DFM,140 EuroEval). Some preceding
GovReport/Nordjyllandnews client logs show BERTScore's XLM-R tokenizer failing
to load, causing shared replicas to become tainted. This is the scoring model,
not the trained model's tokenizer. The vocabulary error did not reproduce in
a CPU-only cached-load test; its original transient trigger remains unproven.

`shared_pool._provision` now converts bounded server cleanup/startup
`subprocess.TimeoutExpired` to admission deferral, retaining and fencing the
old lease until exit is confirmed. No new inference or replacement is admitted
onto an unconfirmed process. This prevents one slow cleanup from consuming
hundreds of unrelated evaluation jobs. Regression includes repeated cleanup
timeouts, preserved ownership, no replacement launch, and eventual recovery.
35 shared-pool/server-pool/artifact tests pass on DFM and Mimir.

BERTScore uses the complete locally cached XLM-R snapshot directly when
available, with the original17-layer setting and unchanged slow tokenizer;
it retains the existing resolution behavior if the cache is unavailable.
CPU English/Danish parity verified identical token IDs and bit-exact P/R/F1
for four examples. Receipt: `bertscore-parity.json`. This removes remote
metadata resolution from the cached scorer path without changing scores.
The existing authoritative-snapshot serialization fix was also deployed to
Mimir, whose runner was repeatedly rejecting legacy contracts during TSV
snapshot export; actual plan edits retain normal validation.

`scripts/repair_bcycles_50k.py` passed a disposable DB simulation, complete-plan
artifact isolation, and all393 job input preflights. Installed retries retain
original50K artifact identity and are assigned to the next100K suspension.
The100K wait head depends terminally on those393 retries; the subsequent150K
training row waits on GPU inference only, including repairs. Two checkpoint
clocks retain the existing3600-second allowance each and bounded cleanup;
CPU merges/averages/reporting do not gate training. One historical deadline
fence was archived and cleared for the explicit retry. Administration lock is
released, and the running100K training row/claim was verified unchanged.

The managed reload helper has requested scheduler drain while the active
trainer continues toward100K, so the corrected scheduler starts before repair
admission. It uses the already-complete50K train row as its immediate drain
trigger, retains the original runner command/environment, never signals the
trainer, and clears only its unchanged stop request on relaunch. On inspection
Mimir continued past77025; reload state is `draining_runner`. Retry execution
and final aggregation remain pending until the100K handoff. Remote receipts:
`/work/mimir/HRM-Text/logs/repairs/bcycles-50k-20261124/installed.json` and the
plan's `gpu-progress-runtime-reload/status.json`. Do not describe the reruns as
completed before observing their actual inference progress and terminal rows.
