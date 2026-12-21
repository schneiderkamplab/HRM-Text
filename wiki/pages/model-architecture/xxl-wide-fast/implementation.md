---
type: Experiment
title: XXL-wide implementation and BF16 qualification
description: XXL-wide implementation and BF16 qualification for XXL-wide training-only MFU implementation.
tags: [training, performance, mxfp8, cuda-graphs]
status: draft
last_updated: 2026-12-14
confidence: high
---

# XXL-wide implementation and BF16 qualification

[Back to XXL-wide training-only MFU implementation](../xxl-wide-fast.md)


User authorized a separate implementation on2026-11-21: remove unused paths,
fuse where meaningful, and reduce launch gaps while retaining training quality.
Worktree `/work/dfm/HRM-Text-wide-fast`, branch `experiment/xxl-wide-fast`,
starts from qualified MXFP8 commit7644331. Production is not modified/promoted.

## Baseline and acceptance

[MXFP8 qualification](../mxfp8-optimization.md) measured optimized wide GAS4
2.439–2.471s/update, approximately22% dense-FP8 MFU or24% precision-weighted
ideal-time utilization. Nsight's one complete common update shows7.7–10.8%
no recorded GPU activity, not proof all gaps are host overhead or removable.
Prefer end-to-end speed at equal model arithmetic over an inflated MFU number.

Retain native step1150000 checkpoint, FP32 master weights/moments/EMA/reductions,
BF16 residual recurrence and attention, packed PrefixLM semantics, H2/L3/BP8,
GAS4/global262144, lr_auto/module scaling and original schedule. Candidate
kernels must preserve shared-parameter accumulation and fresh activation/gradient
scales. Graph replay must refresh weights after optimizer updates; Python cache
invalidation during capture alone is insufficient. No automatic promotion.

## Implementation and current verification

`models/wide_fast/model.py` provides a training-only tensor core with unchanged
parameter names and block FSDP compatibility. It removes inference-cache,
carry, expert and diagnostic branches from the core and computes each level's
RoPE lookup once per invocation of the model rather than once per recurrence.
A thin legacy trainer adapter remains only at the boundary. The actual baseline
already has no persistent carry; removing its argument is not a claimed speedup.
Eight CPU tests passed: exact checkpoint keys/initialization, packed PrefixLM
reference outputs, input/shared-parameter gradients at BP2/5/8, no-grad behavior,
and rejection of unsupported paths. CPU attention tests use an independent
dense mask; native FA4/TE/distributed qualification is still required.

`models/wide_fast/residual_norm.py` implements opt-in Triton residual-add plus
RMSNorm forward/backward, retaining residual dtype rounding and FP32 reductions.
`models/wide_fast/precision.py` removes diagnostic bookkeeping and RNG forks
from deterministic optimized MXFP8 invocation; per-step weight cache logic is
retained. Neither change is yet accepted for full-size training. The graph smoke
covers the fused operator only, not the distributed training step.

GPU kernel smoke, actual MXFP8/FA4 model parity, graph-safe weight refresh,
checkpoint restart and full-size repeated timing remain qualification gates.
Before full-size GPU access, prepare/seal configs and scheduler reservation,
retain original deadline/restoration safeguards and derive current trainer
ownership from the live scheduler (do not reuse historical Ouro/T24 identities).

Primary references: [PyTorch CUDA Graph semantics](https://docs.pytorch.org/docs/2.11/notes/cuda.html#cuda-graphs)
and [Triton reduction/backward tutorial](https://triton-lang.org/main/getting-started/tutorials/05-layer-norm.html).

## Bounded native qualification completed

Artifacts: `logs/analysis/xxl-wide-fast-20261121` in the production checkout.
All three ordinary headroom smokes left production GPU process identities
unchanged; no holds, offload tests or production code changes were made.

- Kernel: FP32 max output/gradient error4.77e-7; BF16 width2560 output exact,
  gradient max absolute0.00390625. Changed-input graph forward/backward exact
  against the same fused eager operator; peak2.79MB.
- Model: native FA4+MXFP8,20 updates, exact unfused losses/all gradients/all
  parameters; model/optimizer/precision restore produces exact next update.
  MXFP8 without RNG forks preserves the model CUDA RNG. Same-state fused
  residual candidate has identical loss in this probe and gradient relative
  L2 difference0.003395. Peak501.9MB. No quality equivalence claim for fusion.
- Whole small-model forward/backward graph: three replays after explicit
  parameter perturbations and changed input IDs match eager loss and every
  gradient exactly. This checks captured quantized-weight refresh, not just
  replaying the original weights. Peak217.1MB. Optimizer is outside graph;
  distributed FSDP and changing packed shapes remain unqualified. A PyTorch
  AccumulateGrad stream mismatch warning occurred; investigate before treating
  this as a launch-gap improvement.

`TrainingGraph` rejects changed host metadata, shape, dtype, strides,
parameter/gradient storage, training mode and DTensor models. Each instance
owns one bucket; it does not allocate an unbounded graph cache. Capture must
contain weight quantization and gradient zeroing. `pretrain.py` has explicit
fast-core and fused-residual opt-ins on this branch only. No full-size speed
or MFU improvement has been established yet. OKF validation reports the
pre-existing oversized request-shared-eval-scheduler page and16 unresolved
artifact links in this worktree; the new page is conformant.

## Distributed and continuation qualification — next stage

Two-rank block FSDP, GAS4, FP32 gradient reductions: three updates match
reference outputs and all gradients exactly. Three CUDA graph replays after
changing input IDs and physical shard values also match eager loss and all
local gradients exactly. Artifacts: `xxl-wide-fast-20261121/distributed-r2`.
Both ranks exited normally; production GPU identities unchanged. This uses
small synthetic packs, not full-size packed-shape scheduling or optimizer
checkpoint qualification.

The initial distributed smoke wrote successful capture receipts but hung in
teardown while its NCCL graph remained alive. Only its identity-verified
experiment torchrun was terminated; production identities were unchanged.
Explicit `graph.reset()` before process-group destruction resolves this in r2.
The first attempt is incomplete, not a successful end-to-end test.

Added new core name to the automatic module-LR semantic whitelist; BP2/5/8
rates match baseline exactly. Nine CPU tests pass. Level calls retain hooks
for recurrence diagnostics; the lean MXFP8 adapter uses reference bookkeeping
only when disposable quantization probes explicitly enable it.

Prepared (not sealed/admitted) `xxl-wide-fast-campaign-20261121`: matched
optimized baseline, minimal core, residual fusion and reduce-overhead compile
arms. Original full schedule, lr_auto, GAS4, native checkpoint and frozen
batches are retained. Original budget origin1795180407.8831897 is unchanged;
deadline remains2026-11-21 13:13:27UTC. Current production trainer is derived
from scheduler metadata; no hold has been requested. Eight-rank compiled
actual-trainer save/resume qualification is running under bounded headroom.

Compiled first attempt: golden four-update run completed, and all eight traces
show native MXFP8 GEMMs and FP32 ReduceScatter (3456/39 per rank). Resume
correctly refused the smoke harness's conflicting `lr_auto=true` plus fixed
checkpoint-LR hold; this was a harness configuration error, not model failure.
The fast-core smoke now preserves automatic LR on resume, with hold disabled.
The corrected fresh attempt is `xxl-wide-fast-20261121/compiled-r2`.
The fast model also inherits checkpoint extra-key rejection so a richer
checkpoint cannot silently lose disabled features during DCP loading.

Corrected eight-rank compiled actual-trainer restart completed:131 native
tensors (model/optimizer/EMA) and all eight precision/RNG sidecars match
exactly. Native dispatch audit passed:3456 MXFP8 GEMMs and39 FP32 ReduceScatter
kernels per rank. Evidence is `compiled-r2/mxfp8/comparison.json` and
`compiled-r2/mxfp8/golden/profile/dispatch-audit.json`. CPU checkpoint comparison
needs the pinned CUDA/cuDNN library environment even with CUDA hidden, because
precision sidecars unpickle TE recipe classes; missing CUDNN_PATH failed import
before sidecar comparison, then the pinned environment completed successfully.

Packed-shape audit (`packed-shape-audit.json`) examines all80 microbatches per
rank for20 updates: every host-metadata combination is unique. Token/lens/offset
allocations are8192; actual sequence counts18–32, total real tokens7854–8192,
maximum real sequence length4096. A graph per raw batch would therefore have
no reuse here. `models/wide_fast/packing.py` is a candidate CPU preparer with
fixed sequence capacity and upper-bound lengths, repeated offsets for empty
slots, and false masks for existing token padding. Inputs/labels/positions are
unchanged; padding gains no artificial sequence or supervision. Native FA4
and changing-sequence-count graph qualification is in progress. Ten CPU tests
pass including packing boundary/mask and automatic-LR checks. Full-size MFU
acceptance remains outstanding.

Fixed-capacity native FA4/MXFP8 smoke passed: original vs normalized packed
metadata gives exact loss and all gradients. The same graph then handles a
change from two to three real sequences (four allocated slots), changed
prefix boundaries/positions, input IDs and parameter values, with exact eager
loss/gradient agreement. Peak239.7MB; production identities unchanged.
Artifact: `static-graph-result.json` and `static-graph-smoke-ownership.json`.
This is single-GPU evidence; next qualify fixed-capacity distributed GAS4 with
correct per-microbatch supervised-token weighting and optimizer updates, then
integrate the bounded graph runner into full-size scheduler-managed replays.


## BF16-first continuation — 2026-11-22

The user resumed with BF16 optimization first, then MXFP8. This supersedes the
MXFP8-first execution order above, not the shared checkpoint/quality safeguards.
The previous interrupted goal turn inspected current code without mutation;
this continuation implements and verifies the BF16 path.

Fast execution now accepts native BF16 projections (including no precision
adapter), retaining the lean MXFP8 adapter only for MXFP8. Twelve CPU tests pass.
The accumulated graph handles absent precision backends. Two-rank native BF16
GAS4 qualification passed three changing-pack updates with unequal supervision:
exact losses, shared gradients, model parameters, optimizer and EMA against the
actual trainer. Both ranks exited normally; production GPU process identities
were unchanged. Artifacts: `logs/analysis/xxl-wide-fast-bf16-20261122/update-graph`
and `ownership.json`. This proves small-model correctness, not full-size speed.

`scripts/prepare_wide_bf16_arms.py` writes four unreserved draft configurations:
compiled reference, compiled minimal core, explicit accumulated CUDA graph,
and graph plus residual/RMSNorm fusion. Automatic module learning rates and
native1391204-step schedule, GAS4/global262144 are preserved. The original
November21 13:13UTC campaign deadline has expired; a fresh bounded window was
requested explicitly before any full-size admission. Drafts neither reserve
GPUs nor extend that deadline. Native BF16 model/restart qualification is the
next gate; full-size timing/MFU and fusion numerical acceptance remain open.


BF16 native core qualification subsequently passed20 exact updates (loss, all
parameter gradients and model state), plus exact next-update replay after
restoring model/optimizer/precision state. Peak445.7MB; production identities
unchanged. The fusion probe is **not exact**: loss4.60201693→4.60003090 and
gradient relative L2 difference0.01183769 at identical starting state. Fusion
remains experimental pending full-size numerical and throughput measurements;
no quality acceptance follows from this small probe. Results: `model-result.json`
and `model-ownership.json` in the BF16 artifact directory. Production S24
continued to212575 without a watchdog incident during qualification. OKF
validation retains the existing oversized scheduler concept and14 link warnings.


### BF16 restart, measurement scope and compiler fusion follow-up

Eight-rank compiled BF16 GAS4 actual-trainer checkpoint restart passes exactly:
131 native model/optimizer/EMA tensors and all8 rank precision/RNG sidecars.
Artifact: `xxl-wide-fast-bf16-20261122/compiled-r8-v2/bf16/comparison.json`.
Each rank's three-step trace records3492 SM100 nvjet matrix kernels,576 native
FA4 BF16 forward kernels,39 FP32 ReduceScatter kernels and no MXFP8-named
kernels (`bf16-dispatch-audit.json`). These small-model trace counts are dispatch
proof, not full-size timing or MFU. Original production GPU identities remained
unchanged. The first harness attempt failed before GPU launch because the
isolated checkout lacks `training_suspend.progress`; corrected bounded log
parsing derives the trainer from current scheduler metadata instead of the old
hard-coded Ouro log. It rejects stale claims and explicit user pauses.

Replay timing now includes per-update CPU packing, H2D transfer, automatic LR
updates, forward/backward and optimizer completion. Frozen replay inputs stay
on CPU rather than preloading the whole corpus on GPU. Separate window timing
includes barriers, metric reductions and logging; graph capture and frozen-pack
disk reading are separately recorded. Result validation pins config hash and
arithmetic, rejects invalid timing and rank disagreement, and emits all-step,
updates11 onward and entire-window throughput plus peak memory. Sixteen CPU
tests pass; the revised full-size replay itself still awaits execution.

Matching the custom RMSNorm backward's operation order to PyTorch's decomposition
did not change the observed1.1838% relative gradient difference. That speculative
change was reverted; the unfused path remains the exact candidate. Evidence:
`model-order-result.json`. A fifth draft arm combines Inductor compilation with
explicit accumulated CUDA graphs (`configs-v2`); bounded native qualification
is in progress. No new full-size reservation or deadline extension was made.


Compiled-plus-graph qualification completed: two-rank GAS4, three changing-pack
updates match the compiled trainer exactly for loss, all gradients, parameters,
optimizer and EMA. Peak290721280 bytes per rank. Receipts:
`compiled-update-graph/rank_{0,1}.json`, `compiled-graph-ownership.json`.
Production S24 subsequently advanced to214895 with no watchdog incident.
The compiled graph is qualified at small scale only; native XXL-wide memory,
speed, MFU, numerical probes and final production restoration remain unproven.


### End-to-end BF16 replay qualification

The complete replay harness now passes eight-rank compiled vs compiled-graph
qualification: two updates in each of two independently restored windows,
identical loss trajectories across arms/windows/ranks, and131 exactly matching
native final model/optimizer/EMA tensors. Output includes real DCP final states,
config/manifest/arithmetic identities, timing windows and allocated/reserved
memory. Receipts: `xxl-wide-fast-bf16-20261122/replay-e2e-v2/comparison.json`,
per-arm `summary.json`, and `journal.json`. Production identities were unchanged;
S24 subsequently advanced to216750 without a watchdog incident.

Synthetic qualification is explicitly flagged, restricted to the existing
256-wide six-layer-or-smaller model,32-step schedule,GAS4/128 local tokens,
and a1GiB allocator cap per rank with6GiB free-memory preflight. The production
worker rejects synthetic results. Native replay independently requires the
2560-wide32-layer architecture,8 ranks,262144 global tokens and1391204-step
schedule. The first qualification attempt rejected a harness layer bound of4
before model construction; correcting it to the previously qualified6 layers
produced the v2 results, without changing any production training policy.

Startup-inclusive throughput adds capture/compilation time to window time,
so moving compilation into graph construction cannot masquerade as a cold-start
speedup. Warm update/window throughput is also retained. These capped shared-GPU
qualification timings establish correctness only, not XXL-wide MFU or speed.
Eighteen CPU tests pass. The native checkpoint inventory still selects1150000
by recorded optimizer step with metadata and all8 nonempty shards; this inventory
check is not a substitute for payload integrity verification before admission.
Full-size reservation remains pending the requested fresh time window.


### Read-only full-size admission audit — 2026-11-22

The actual native XXL-wide step1150000 payload passed complete DCP storage,
archive CRC, tensor coverage/shape and optimizer-group verification in31.25s:
131 model entries,130 optimizer parameters,657 total state entries, with
`model.zL_init` explicitly recognized as the persistent buffer. Metadata proves
all130 master parameters and their first/second moments/EMA remain FP32; the
initialization buffer is BF16. Evidence: `native-checkpoint-verification.json`
and `native-dtype-verification.json` in the BF16 artifact directory.

All640 frozen packs passed content hashes, exact8×80 rank/microbatch coverage,
1825981 supervised-token count, static-packing input/label/position equality,
and padding-mask exclusion. `frozen-replay-verification.json` binds manifest
SHA256fa4cfff8087074894699881575f56c1dc591aac5839537cd983513745cc265fc.

All five BF16 draft arms exactly preserve native LR/autoscaling inputs, original
1391204-step schedule, global262144/GAS4, betas, decay, EMA, master/residual
precision, block-FSDP policy, architecture dimensions and H2/L3/BP8 warmup.
`admission-preflight.json` binds each configuration hash and remains explicitly
`ready_to_launch=false`: fresh time-window authorization, final scheduler-owned
spec sealing, full-size measurements/numerical profiles and verified production
restoration are outstanding. These audits used no GPU reservation or training
suspension. No MFU or performance gain is inferred from them.


Full-size execution is blocked pending the user's answer to the fresh two-hour
scheduler-managed window request. This same expired-deadline condition remained
across more than three goal turns while independent BF16 qualification and input
verification were completed. On re-audit the isolated worktree is clean, native
restart/replay/input proofs pass, and admission remains false. The original
24-hour budget is over51 hours old; automatic goal continuations do not grant
a deadline extension. No reservation, production hold or automatic promotion
was made. Resume by authorizing a fresh bounded window, then rederive current
scheduler ownership, seal the spec and run the full-size measurement/probe and
restoration sequence. The goal is not complete.
