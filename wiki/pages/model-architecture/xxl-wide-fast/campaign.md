---
type: Experiment
title: Full-size BF16 campaign and replay results
description: Full-size BF16 campaign and replay results for XXL-wide training-only MFU implementation.
tags: [training, performance, mxfp8, cuda-graphs]
status: draft
last_updated: 2026-12-14
confidence: high
---

# Full-size BF16 campaign and replay results

[Back to XXL-wide training-only MFU implementation](../xxl-wide-fast.md)

## Authorized BF16 full-size campaign — 2026-11-22

**Supersedes the blocked-window entry above:** the user answered “go ahead” and
reactivated the goal. A fresh7200-second budget is authorized. The controller,
launcher and worker now honor `max_pause_seconds`; it is immutable after
suspension and cannot exceed the original24-hour ceiling. Twenty-four control,
supervisor, launcher and worker tests passed, including shortened-budget restart
and forced restoration. Implementation commit:d133668; isolated model code
remains unpromoted.

Sealed campaign: `logs/analysis/xxl-wide-bf16-campaign-20261122/spec.json`.
Budget origin1795374637.1169064 gives a fixed deadline21:10:37UTC, with15 minutes
reserved for restoration (20:55:37UTC). Current production ownership is S24's
`s24-dfm11-step_300000-train` lease; the campaign requested254000 below that
scheduled boundary. Complete checkpoint readiness was observed and the supervisor
entered offload. The original training supervisor retains restoration ownership;
no production definitions or evaluation clocks were edited. Detached campaign
launcher PID1252559/start_ticks235674151 owns the run.

Five matched arms: compiled baseline, compiled minimal core, compiled graph,
eager graph, and experimental residual fusion plus graph. Each uses three
independently restored20-update windows, identical frozen batches, separate cold
compiler-cache directories, original automatic LR/schedule/GAS4/recurrence,
and FP32 master/optimizer/EMA state. Diagnostic scheduler completion points to
the verified input checkpoint; it does not misrepresent a diagnostic final-state
artifact as a resumable production checkpoint. Capacity preflight leaves over
1TiB host reserve after estimated offload and sufficient local/shared disk.

For eventual MFU reporting, `compute_model_flops.py` and `model-flops.json` derive
projection work directly from checkpoint matrix shapes (including gated QKV),
all128 recurrent layer invocations and full BP8, plus exact packed PrefixLM
allowed pairs. The resulting model work is19.199–19.553PFLOP/update. Allocated
projection tokens and useful unpadded work are both recorded. Optimizer,
normalization, activations, softmax and communication are excluded by this model
FLOP convention. The denominator is18PFLOP/s dense BF16 for eight B200s, half the
36PFLOP/s sparse specification in NVIDIA's
[HGX specifications](https://www.nvidia.com/en-us/data-center/hgx/), rechecked
on November22. This is a calculation basis, not a measured MFU result yet.


Full offload was verified and the nested SQLite scheduler admitted the campaign.
Attempt1 stopped before model execution because the diagnostic source-checkpoint
completion marker disagreed with the worker's appended `stop_after_step` parser.
The spec now explicitly uses zero primary-training updates and20 measurement
updates per window; measured replay length remains hard-validated at20×3.
`diagnostic-dispatch-correction.json` records the exact spec change. No immutable
model/input, deadline, lease or recovery budget changed. The existing supervisor
used one recovery and attempt2 is running BF16 baseline. Future preparation was
corrected in11fcd53; the live sealed model/worker files were not edited.

At the latest observation baseline window0 reached18/20 real updates, recent
updates2.77–3.05s, allocated peak about158.12GB, reserved about164.81GB. These
are preliminary measurements; no comparative speed/MFU or numerical acceptance
is claimed. Mimir independently remained healthy at335170. Production S24 stays
offloaded at254000 until the campaign supervisor drains workers and verifies
in-place continuation. The fixed21:10UTC deadline remains unchanged.


BF16 baseline completed all three full-size20-update windows in attempt2.
Cold all-step average5.268s includes compilation; warmed whole-update windows
average2.8373 and2.8546s (91.5K and91.0K actual tokens/s). Updates11–20 range
2.7907–2.8729s in those warmed windows. Peak allocation147.263GiB and reserve
153.492GiB. Recurrence-aware allocated-token model MFU37.69–37.92%; useful
unpadded model MFU37.35–37.58% for the warmed complete windows. Baseline
repeat loss spread reaches0.00040296; full-size numerical comparison must use
this empirical context rather than assume exactness from XXS qualification.
Artifacts: baseline `summary.json`, `timing-mfu-summary.json` and
`repeat-loss-variation.json`. Minimal-core measurement is running; no candidate
acceptance, full numerical profile completion or production restoration claim
is made at this point.


Minimal-core BF16 also completed20×3. Warm complete-window averages2.8168 and
2.8256s versus baseline2.8373/2.8546s; the small difference overlaps variability
in updates11 onward, so it is not accepted as a robust speed gain. Peak reserved
and allocated memory are unchanged. Maximum matched-window loss difference
0.0003750 is within the baseline's observed0.0004030 repeat spread. Evidence:
`baseline-fast-loss-comparison.json` and the timing/MFU summary.

Compiled-graph BF16 has completed its first full-size20-update window. Recent
updates remain around2.78–2.83s; wait for all windows before comparison. Captured
private-pool memory is a crucial measurement caveat: live allocated counters
show only about11.27GB after capture while reserved memory is166.53GB and sampled
GPU usage about161403MiB on nonzero ranks (163707MiB on rank0). Do not claim an
activation-memory reduction from the post-capture allocated counter. Capture
peak statistics and saved-tensor analysis belong in disposable profile replays.

A bounded-memory CPU DCP state comparator was prepared for use after GPU timings;
it passed on the existing eight-rank synthetic compiled-vs-graph checkpoints
with zero differences across859 tensor chunks. It does not replace full
activation/gradient probes. Artifact: `state-comparator-qualification.json`.
No live sealed worker/model files changed during this measurement turn.


### Completed BF16 campaign and rewrite direction — 2026-11-22

All three compiled arms completed three independently restored20-update windows.
Compiled graph warmed whole-update means were2.8088/2.7980s versus baseline
2.8373/2.8546s; useful model MFU37.96/38.10%. Updates11 onward were
2.7948/2.7914/2.7921s across all three graph windows. This is not a robust
large improvement. Capture cost90.8–96.4s per window and reserved GPU memory
153.9–155.2GiB must be reported; post-capture allocated counters alone are
misleading. No recompilation-limit warnings were found in the completed logs.

Both eager-graph arms (with and without residual fusion) failed with CUDA OOM:
an8GiB allocation requested when about1.7GiB was free on nonzero ranks.
They do not provide valid throughput results. The campaign completed automatic
in-place production restoration at254005, retaining all original rank identities
(`xxl-wide-bf16-campaign-20261122/restoration.json`). Mimir independently
advanced to339465; both watchdogs were enabled with live owners and no incident.
The original21:10:37UTC deadline and one used recovery remain in force for
any follow-up campaign; restoration reserve begins20:55:37UTC.

User steering: prioritize a radical execution/dataflow rewrite rather than
further compile-option tuning or graph wrapping. Investigate eliminated full
vocabulary-logit materialization, larger compatible GEMM packing, recurrent
shared-weight gradient scheduling and fused Blackwell GEMM epilogues. Existing
QKV/gating and SwiGLU gate/up projections are already packed; do not claim those
as new work. Recurrence dependencies prohibit blindly batching successive
forward invocations. A language switch alone is not evidence of faster kernels.
End-to-end tokens/s and unchanged-quality evidence remain acceptance criteria;
removing redundant FLOPs must not artificially inflate the MFU numerator.

A disposable profile wrapper now records update packing/H2D through optimizer
completion and CUDA graph nodes, with graph-construction memory peaks separate
from replay peaks. Three CPU tests pass; native qualification is in progress.
It is diagnostic only and is not part of production or speed measurements.


The native final-state comparator checked4291 chunks after20 updates. Compiled
graph versus baseline: model relativeL2=0.0042013, first moment=0.37341,
second moment=0.058044, EMA=3.63e-6; optimizer steps match exactly and all
state is finite. Matched loss differences remain<=0.0003272, but small loss
differences do not establish state/gradient equivalence. These nonzero state
differences require comparison against compiled minimal-core and repeated native
reference variability before numerical acceptance. Synthetic exactness does not
supersede this full-size evidence. Artifact:`baseline-compiled-graph-final-state.json`.
The eager-graph OOM traceback points specifically to FP32 cross-entropy over
full vocabulary logits, motivating streamed loss as a memory/dataflow candidate.


The baseline-versus-minimal-core final-state comparison also has nonzero
relativeL2 differences: model0.0040128, first moment0.29481, second moment
0.043853 and EMA3.48e-6. This prevents attributing all graph-versus-baseline
state differences to CUDA capture. Both comparisons need reference repeat-state
variation and targeted gradients; loss agreement alone remains insufficient.

Disposable Nsight qualification passed all8 ranks with individual CUDA graph
nodes and construction peaks recorded; all8 reports exist. Follow-up campaign
`logs/analysis/xxl-wide-bf16-profile-20261122/spec.json` inherited the original
budget origin1795374637.1169064 and recovery count1. It profiles baseline and
compiled graph at updates11–13, after10 warmups; production suspension256000.
Code commit:b239f08. These traces do not supply speed-acceptance timings.

A separate packed SwiGLU prototype now targets a persistent Blackwell GEMM
with the activation in the GEMM epilogue. Native [gate;up] weights map to
32-column interleaved [up,gate] tiles; a per-update cache reuses the packed copy
and rejects weight mutation. Checkpoint layout stays native. The locally pinned
NVIDIA MIT kernel is vendored with its license/source hash and one change:
round GEMM accumulators through BF16 before FP32 SwiGLU, matching the compiled
reference projection boundary. Two CPU tests pass for packing/gradient meaning
and shared-weight cache invalidation. GPU forward/backward, model/restart and
end-to-end speed are unqualified. Source:
[NVIDIA fused GEMM/SwiGLU](https://docs.nvidia.com/deeplearning/cudnn/v1.19.1/fe-oss-apis/gemm_fusions/gemm_swiglu.html).

Cross-attention scheduling audit: neither live node's SQLite plan contains
cross-attention/CRM2/CRM3 jobs at2026-11-22 audit time. Existing
[CRM2](../crm2-latent-compressed-experimental-path.md) and
[CRM3](../crm3-latent-compressed-experimental-path.md) latent exchange prototypes
are not a direct residual-injection ablation. Such an architecture experiment
must independently enforce packed PrefixLM non-leakage and evaluate quality;
it is not checkpoint-equivalent execution optimization.


Whole-update weight residency passed exact two-rank compiled GAS4 qualification
for3 updates: losses, shared gradients, parameters, native optimizer and EMA.
The implementation retains FSDP compute weights across all recurrent/backward
uses and microbatches, then recursively reshards before the native FP32 optimizer.
It preserves no_sync accumulation and summed FP32 reduction. Artifact:
`xxl-wide-fast-bf16-20261122/resident-qualification/rank_{0,1}.json`.
New full-size campaign `xxl-wide-bf16-resident-20261122` compares a fresh baseline
against residency (three20-update windows), inheriting original21:10:37UTC
deadline and recovery count1. No new time budget or production promotion.

Packed SwiGLU GPU qualification passed at(128,256,512) and(512,2560,6912),
including two shared-weight invocations. Outputs matched exactly; maximum
activation-gradient relativeL2 was0.0001781 and weight-gradient0.00001415.
Peak761790464bytes, all original production owners unchanged. This is bounded
kernel evidence, not full-model or throughput acceptance. Code:c14ba8e.

The baseline Nsight updates12/13 contain only13.8/13.6ms with no recorded GPU
activity over2.79/2.78s. There are516 all-gathers per update (summed0.306/0.372s),
and SwiGLU backward alone about0.130s. Overlap prevents adding these as speedup
estimates. Whole trace totals are polluted by profiler startup skew; use matched
NVTX windows. The graph report exists but has only191 kernels and no update
NVTX ranges/graph launches on rank0; it is **incomplete for timing analysis**,
despite completed replay and nonempty report files. Do not call graph profile
coverage qualified. Its construction peak counters are usable instrumentation:
allocated160181158400, reserved173637894144bytes. Production restored at256005.

### Whole-update BF16 residency results (2026-11-22)

Completed three independently restored 20-update windows per arm in
`logs/analysis/xxl-wide-bf16-resident-20261122`. Warm full-window means:
reference 2.84554/2.84936 s (91.24/91.12K tokens/s), resident
2.63049/2.66180 s (98.70/97.54K tokens/s). Useful BF16 MFU rises from
37.47/37.42% to 40.53/40.05%, using the same 18 PFLOP/s denominator.
This is approximately 7–8% throughput gain; no long-run quality claim.
Peak allocated memory remains147.26 GiB, reserved153.49→153.94 GiB.
All-step cold means5.325→5.023 s include first-window compilation.
Updates11–20 warm means2.792/2.857→2.621/2.648 s.

Matched loss maximum difference0.0003834. Full-state relativeL2 for resident
versus fresh reference: model0.004190, first moment0.3018, second moment0.03564,
EMA3.618e-6; counters exact and tensors finite. Independent baseline-repeat
comparison:0.004101,0.3876,0.05656,3.506e-6 respectively. Differences are similar
in scale to baseline replay variation; this is not exact state equivalence or
long-run quality acceptance. Original production identities restored at259005;
subsequent local progress observed262015. Mimir production observed348645.
No optimization promoted to production.

The compiler-visible packed GEMM/SwiGLU prototype is now integrated in the
isolated worktree (`models/wide_fast/fused_mlp.py`, `wide_fused_replay.py`).
Compiled kernel-level shared-weight tests pass. The two-rank recurrent/GAS4
qualification **failed its gradient tolerance**:1–2 of98304 elements differed
by1.52588e-5, above1e-5 absolute tolerance. Do not describe this as fully
qualified or infer speed gains. Keep original failure evidence under
`fused-update-qualification/launch.log`; diagnose BF16 derivative rounding and
compare against baseline numerical variability before full-size admission.
Next priorities: profile residency's remaining collectives; fuse backward
SwiGLU with adjacent GEMM; address loss/logit memory before testing lower GAS.

### Fused BF16 numerical diagnosis (2026-11-22,20:35 UTC)

A three-update diagnostic now records every tensor comparison instead of
stopping at the first failure; original1% relative/1e-5 absolute tolerances
remain unchanged and failed receipts stay failed. Native SiLU backward and
non-fast forward exp/division did not improve the result:99/486 comparisons
failed on rank0 and108/486 on rank1. First-update maximum gradient relativeL2
was0.000613; by update3 it reached0.02153. Parameter relativeL2 remained below
9e-6; metrics passed tolerance. All tensors finite. These are numerical
qualification failures, not evidence of long-run quality loss. The unnecessary
non-fast forward change was reverted after identical diagnostic results.

First32 actual fused calls per rank matched native GEMM and output exactly;
this does not prove later calls match. An all-forward-call diagnostic was
launched to check that gap. Artifacts: `fused-update-complete-diagnostic`,
`fused-update-qualification-r4`, `fused-update-all-forward-diagnostic` beneath
`logs/analysis/xxl-wide-fast-bf16-20261122`. `diagnose_fused_update.py` and
`qualify_fused_update.py --report-only` reproduce the disposable investigations.
Shared-weight packing/cache CPU tests pass. Added6GiB free-memory preflight,
1GiB per-process allocator cap and production-owner identity verification.

### Backward isolation follow-up (2026-11-22)

All96 actual forward calls per rank in the failed first-update replay matched
native GEMM projections and SwiGLU outputs exactly. A derivative-only check at
512×13824 and activation scales0.1,1,10 was also exact. A fresh native resident
control using the same three-update distributed harness was exact on both
ranks (all486 comparisons per rank), so the fused discrepancy is not explained
by this control's numerical noise.

`diagnose_fused_kernel.py` further compares the compiled direct derivative and
its two GEMMs with native autograd: both input/weight gradients match exactly
at128×256×512 and512×2560×6912. The custom-op path still differs slightly even
for a single invocation at the larger shape (inputgrad relativeL2 4.29e-5,
weightgrad1.61e-5), despite exact saved projection tensors. At the small shape,
a single invocation is exact but two shared invocations produce a small
weight-gradient difference. Next investigation: compare AOTAutograd/Inductor
lowering of the registered custom-op backward with the exact direct function;
do not attribute the discrepancy solely to shared-gradient summation.

Receipts: `swiglu-derivative.json`, `fused-kernel-backward-diagnostic.json`,
`fused-single-kernel-backward-diagnostic.json`, `fused-saved-projection-diagnostic.json`,
and `fused-update-baseline-control/rank_*.json` beneath the BF16 analysis root.
The first diagnostic comparison exceeded its1GiB allocator cap; chunked
32768-element error reductions fixed the diagnostic without increasing the
cap. No new full-size campaign was admitted. Mimir350K inference subsequently
showed nine completed inference rows, with no failed rows in that block at
inspection; native production/evaluation continues independently.

### Fused BF16 backward corrected (2026-11-22)

**Supersedes the unresolved backward qualification status above.** The direct
compiled backward is now called through a separate custom-op boundary.
AOTAutograd had lowered the inlined registered backward differently from the
otherwise exact direct function. With fresh compiler caches, the separate
backward matches native input/weight gradients exactly at both tested shapes.
More importantly, both ranks of the three-update, GAS4 recurrent training
qualification now match **all486 comparisons exactly**: losses, gradients,
parameters, optimizer and EMA. The original thresholds were not relaxed.

Cache finding: reusing the existing custom-op name after changing its
registered autograd implementation reused an old compiled backward. Generated
code from a fresh-cache replay confirmed dispatch to the new backward op.
The namespace is now `wide_fused_v2`, with an explicit instruction to version
it whenever registered autograd semantics change. A second full recurrent
qualification with normal caching enabled also passed all comparisons exactly.
Earlier same-cache negative comparisons of edited backward variants are
inconclusive about those edits; preserve them as historical test output, not
proof that fresh versions failed.

Evidence under the BF16 analysis root: `fused-opaque-cold-backward-diagnostic.json`,
`fused-update-opaque-cold/rank_*.json`, and
`fused-update-v2-cache-qualification/rank_*.json`; emitted code is under
`/var/tmp/wide-fused-opaque-backward-20261122`. The separate backward still uses
native GEMMs; it is a numerical baseline for deeper backward fusion, not a
claim of one fully fused backward kernel. Full-size throughput, memory,
checkpoint restart and graph qualification for this combined implementation
remain outstanding. No new full-size stage was admitted after the original
20:40:37 UTC admission cutoff and no production promotion occurred.

### Fresh-process fused checkpoint continuation (2026-11-22)

`qualify_fused_update.py` now has separate `--checkpoint-phase save|restore`
modes with an explicit disposable `--checkpoint-root`. Two ranks ran four
matched updates exactly, writing native DCP at step3 and the uninterrupted
reference at step4. Those workers exited. A fresh torchrun process group then
loaded the step3 model/optimizer/EMA, rebuilt fused modules and empty packed
weight/kernel caches, and replayed step4 against the saved step4 reference.
Both ranks passed **all136 restored comparisons exactly**, including metrics,
model parameters and every tensor optimizer/EMA state. Original production
owner identities remained unchanged; allocator cap stayed1GiB per process.

Receipts: `fused-restart-save/rank_*.json` (four updates,648 comparisons each)
and `fused-restart-restore/rank_*.json` under the BF16 analysis root. Disposable
DCP root: `/var/tmp/wide-fused-restart-20261122`. This qualifies native tensor
checkpoint continuation with deterministic replay batches; it does not add a
new production data-cursor/RNG checkpoint implementation or independently
qualify full-size restart/graph execution. Full-size fused speed remains
unmeasured and no additional scheduler reservation was started.

### Combined resident/fused CUDA graph qualification (2026-11-22)

Added `ResidentFusedGraph`: retain BF16 compute weights across the full GAS
backward, start a fresh packed cache inside each warmup/capture, include first
packing operations in the captured GPU work, explicitly reshard all FSDP
owners before returning, and keep the native FP32 optimizer outside capture.
Consequently replay refreshes packed weights from newly gathered master-weight
values instead of reusing a packed snapshot from capture time.

Two-rank compiled qualification passed three updates with GAS4, unequal
supervision and changing packed PrefixLM layouts: **exact losses, gradients,
parameters, optimizer and EMA**. Peak allocated228225024bytes per rank.
Production owner identities were unchanged. Receipt:
`fused-graph-qualification/rank_*.json` under the BF16 analysis root. The matched
`wide_fused_replay` wrapper now accepts `--graph` and uses this implementation.
Twenty-three relevant CPU packing/replay/profile tests pass.

An eight-rank wrapper qualification was launched separately as
`fused-replay-e2e-v1`, native/fused/fused-graph arms, two independently restored
windows of two updates, equal fresh compiler caches and1GiB allocator caps.
At this writing the baseline arm was still compiling; it is **not yet a passed
end-to-end qualification**. Launcher `/var/tmp/run-wide-fused-replay-qualification.py`
uses a240-second per-arm bound and records owner identities/return codes in
`journal.json`. Revalidate the actual process/result before continuing; do not
restart merely because an observation call times out. Co-located timings are
not performance results. Full-size measurement remains unperformed.

### Eight-rank combined replay passed; renewed window pending (2026-11-22)

The shared-filesystem compiler-cache attempt `fused-replay-e2e-v1` hit its
240-second baseline-arm bound before any measured update. Launcher and workers
exited; all original production owner identities survived. This was a timeout,
not a numerical rejection. The identical configuration previously completed
in about51seconds. Retry `fused-replay-e2e-v2` moved compiler caches to local
`/var/tmp`, added90-second repeated Python stack dumps via
`precision_experiment.diagnostic_entry`, retained the240-second per-arm bound,
and imposed a21:08 UTC global stop. Baseline/fused first updates completed in
about33seconds. This supports local compiler scratch operationally; it is not
an isolated proof of the timeout's cause.

All three arms—compiled native BF16, resident fused BF16, and resident fused
BF16 with graphs—completed on eight ranks. Two independently restored windows
of two updates had identical losses/token counts across every arm/window/rank.
Streaming native DCP comparison found **all final model/optimizer/EMA tensors
exactly equal**, with unchanged original production owner identities. Receipt:
`fused-replay-e2e-v2/comparison.json`. These are bounded synthetic qualifications,
not XXL-wide timing or memory results.

Prepared (not launched/reserved) full-size plan:
`logs/analysis/xxl-wide-bf16-fused-proposal-20261122/proposal.json`, four arms
(baseline, residency, fused residency, fused residency+graph),3×20 updates each,
native XXL-wide step1150000 and original schedule/LR/GAS, independent local
compiler caches, two-hour maximum pause, mandatory restoration, no promotion.
A renewed scheduler window was requested because the previous fixed admission
cutoff had elapsed. Approval is pending; do not treat elapsed waiting as approval.

Further-kernel finding: the installed cuDNN grouped dSwiGLU API accepts FP4/FP8
A/B dtypes with scale tensors, not BF16; it cannot directly supply standard-BF16
backward fusion. Source inspected:
`cudnn/grouped_gemm/grouped_gemm_dswiglu/api.py`, dtype checks aroundline242.

### Profile acceptance and radical-gain limits (2026-11-22)

The isolated implementation now has `precision_experiment.trace_validation`:
read-only SQLite checks require closed update NVTX ranges and kernels inside
all requested ranges; graph claims additionally require graph-launch API events
and graph-node kernels. Seven CPU tests pass. Historical baseline capture
passes; the historical compiled-graph capture fails because all three requested
update ranges are absent. This is currently a postprocessing gate, not yet
wired into the profiling worker's completion status.

Baseline update12 has516 all-gathers (summed kernel duration0.306309s),65 FP32
reduce-scatters (0.049737s), and8 FP32 all-reduces (0.004432s), from the rank0
Nsight SQLite trace. Thus repeated gradient reduction is not demonstrated as a
large remaining opportunity: current reductions already approximately match
unique parameter owners. These overlapping durations are not additive wall-time
savings. Near-zero idle time (~0.5%) also limits launch-gap-only improvements.
At19.2PF useful work and18PF/s dense BF16 peak,60% MFU requires~1.78s/update,
70%~1.52s, versus measured residency~2.65s. These are arithmetic targets,
not forecasts. Prioritize measured GEMM/backward fusion and larger microbatches
(lower GAS for XL/XXL-wide), with the existing schedule/quality controls.

### All-rank profile acceptance gate (2026-11-22)

Superseding the earlier postprocessing-only limitation: the scheduler-owned
BF16 profile worker now exports every rank through its existing supervised
runner and requires semantic SQLite validation before marking an arm profiled.
Each rank must contain updates11–13 with kernels; graph arms additionally
require graph launches and graph-node kernels. Validation receipts are written
for failures as well as successes. Resuming an already-profiled arm revalidates
its captures, so a historical status cannot bypass the gate. Failure follows
the existing worker-failure/restoration path; no new reservation was taken.

Nine focused CPU tests pass. Read-only regression on the historical rank0
artifacts accepts BF16 baseline and rejects compiled graph (all three requested
update ranges absent). This strengthens diagnostic acceptance, not performance
evidence; full-size fused BF16 timing still awaits a renewed authorized window.

### Down-projection backward / SwiGLU epilogue prototype (2026-11-22)

Added isolated Triton `models/wide_fast/swiglu_backward_gemm.py`; not installed
in training. It computes down-projection input-gradient GEMM and emits native
[gate;up] derivatives directly, reading the existing packed forward activations.
This removes materialization of the intermediate BF16 GEMM result. FP32 GEMM
accumulation is rounded to BF16 before the derivative; native parameter and
checkpoint layouts remain unchanged. No full-model fusion is claimed.

Bounded B200 qualification tested tail shape33×127×96, small128×256×512, and
wide512×2560×6912. All unrounded-epilogue results passed the explicit kernel-only
relative-L2 ceiling1e-4 against compiled native. Adding BF16 rounding between
derivative operations worsened agreement (~0.285% relative L2), demonstrating
why eager intermediate rounding is not the compiled reference contract.
Results are non-bitwise, so model/optimizer/shared-weight/restart/graph replay
qualification remains mandatory before training integration. No speed evidence
comes from this co-located run. Original production GPU owners survived and
the qualification process exited. Evidence:
`logs/analysis/xxl-wide-backward-fusion-20261122/qualification.json`.

### Whole-MLP backward integration, restart and graph parity (2026-11-22)

Added opt-in `fused_backward_mlp` with separately versioned `wide_fused_v3`
forward/backward custom ops. Native parameter keys remain unchanged. The
backward fuses down-projection input-gradient GEMM with dSwiGLU; input and
parameter-gradient GEMMs remain separate. Saved forward product also supplies
the down-weight gradient. Forward-only v2 fusion remains independently usable.

The initial approximate epilogue passed isolated operator tolerance but failed
two-rank recurrent training:123/129 elementwise checks failed by rank, gradient
relative L2 reached~2.2% at update3. It was **not accepted**. Native GEMM and
derivative operations inside the same v3 boundary matched exactly, localizing
the problem to the kernel. Inspecting generated Inductor code revealed native
`libdevice.exp`, division for SiLU, and left-associated derivative products.
Replacing approximate exponential and reassociated products with those exact
operations fixed the discrepancy; this supersedes the preliminary prototype
numerical status, not its historical failed evidence.

Corrected results: shared-MLP outputs and all four gradients are exact at
128×256×512 and512×2560×6912. Two-rank GAS4/changing packed PrefixLM replay
passes486 exact checks per rank across3 updates. Four-update save phase passes
648 checks/rank; fresh workers restore native DCP step3 and reproduce reference
step4 in136 exact model/optimizer/EMA/metric checks per rank. The new explicit
`ResidentBackwardFusedGraph` passes3 updates with exact losses, gradients,
parameters, optimizer and EMA; peak allocated228225024bytes/rank. All original
production owner identities survived and qualification processes exited.

Matched replay accepts `--backward-fusion` and records that execution variant.
Eight-rank wrapper qualification and full-size timing/memory/numerical windows
remain outstanding; no speed gain or promotion is inferred. All receipts,
including the rejected original attempt, are under
`logs/analysis/xxl-wide-backward-integration-20261122/`.

### Eight-rank backward-fused replay qualification (2026-11-22)

Native BF16, resident whole-MLP fusion, and the same fusion with CUDA graphs
completed through the actual replay wrapper on8 ranks. Each arm independently
restored the same checkpoint and frozen batches for2 windows of2 updates.
Every window/rank had exact losses and token counts. Final native DCP comparison
found zero differing model/optimizer/EMA tensors across859 chunks per candidate,
including exact optimizer metadata. Candidate results explicitly record
`backward_fusion=true`; all original production PID/start identities survived.
All qualification GPU workers exited. This is synthetic bounded correctness
evidence, not full-size memory or speed acceptance.

Evidence: `logs/analysis/xxl-wide-fast-bf16-20261122/backward-replay-e2e-v1/`
contains the comparison receipt, owner journal, configs, result/checkpoint files,
and copied launcher/comparison scripts. CPU comparison requires the main
checkout on PYTHONPATH because the historical comparison helper imports
`training_suspend.recovery.FileSlice`, absent from this isolated snapshot.

Added `precision_experiment.wide_backward_replay` so the scheduler can select
the qualified backward-fused implementation without changing the existing
replay command builder. It forwards through the tested parser with the explicit
backward-fusion flag; CLI help succeeds.

The unreserved full-size draft still has4 selected arms. Its checkpoint and
telemetry paths now have distinct per-arm namespaces instead of referencing an
old campaign. Two backward-fused options are listed separately, not silently
added to the requested window. Config hashes were refreshed; native schedule,
lr_auto, global batch, GAS4 and XXL-wide dimensions were rechecked.
`launchable=false` remains: a renewed scheduler window, final selection/sealing,
full-size measurements and verified production restoration remain required.

### Identical-data GAS2 preparation (2026-11-22)

Added `models/wide_fast/microbatch_merge.py` for CPU-only raw frozen-pack
repacking. It combines adjacent microbatches within one optimizer update,
compacts valid tokens before padding, and preserves token/label/position order
and all PrefixLM sequence boundaries. Padding cannot remain between source
packs because cumulative sequence offsets describe contiguous valid tokens.
Unsupported fields, inconsistent boundaries/length bounds, mismatched dtypes
and supervised padding are rejected instead of silently changing semantics.
The caller retains original manifest records for provenance/accounting.

Six CPU tests pass, including padded unequal-length packs, block-diagonal
PrefixLM visibility and full H2/L3/BP8 recurrent-model shared gradients against
separate microbatch execution. This is mathematical/data qualification, not a
small-model GAS performance experiment or BF16 optimizer qualification.

`scripts/audit_merged_replay.py` verified all640 native XXL-wide frozen packs
and their hashes:8 ranks×20 updates, GAS4→2 produces320 merged packs while
preserving1825981 supervised tokens,5192615 valid tokens and5242880 allocated
token slots. Maximum merged sequence count is59, fitting a64-slot graph
metadata capacity; the sequence-length bound remains4096. Global allocation
is still262144 tokens/update. Source manifest hash remains
fa4cfff8087074894699881575f56c1dc591aac5839537cd983513745cc265fc.

Audit receipt: `logs/analysis/xxl-wide-gas2-20261122/data-audit.json`. No GPU was
reserved and no live training configuration was changed. GAS2 replay integration,
BF16 gradient/optimizer/EMA/restart/graph qualification, memory headroom and
end-to-end throughput still require measurement. Do not infer a speed gain or
that larger activations fit from this CPU audit.

### Explicit GAS2 replay integration (2026-11-22)

Supersedes the integration-pending statement above: the replay harness now
supports explicitly selected GAS2 for full-size eight-rank BF16 XXL-wide only.
It reads the same four original packs per update and merges adjacent pairs
inside measured preparation time; original manifest records remain the token
accounting source. Static graph capacity grows to 16384 tokens/64 sequences.
Native schedule, automatic LR, optimizer restoration and update membership are
unchanged. Native DCP loading does not impose a GAS4 configuration gate.

The scheduler entry point is
`precision_experiment.wide_backward_gas2_replay`; no live plan was changed.
Result acceptance checks source GAS, execution GAS and repacking identity, and
rejects rank disagreement. Sixteen CPU tests pass across replay and merge tests;
entry-point help and diff checks pass. These tests do not qualify full-size
BF16 numerical behavior, graph replay, memory fit or speed. Those measurements
remain pending a renewed scheduler window; the expired campaign is not reused.

GAS2 follow-up: verified native LM loss uses the globally averaged supervised
count as divisor and accumulation multiplies by that count divided by the
update total. Pair merging therefore preserves update normalization in exact
arithmetic (BF16 rounding still needs full-size measurement). Per-microbatch
cycle sampling is now explicitly rejected for GAS2 because changing the number
of draws changes training semantics. Eager and static-graph CPU preparation
checks cover unequal supervision, sequence offsets and prefix/causal masks.
Replay/merge suite:19 tests pass. No GPU launch or production change.

### GAS2 full-size candidate prepared (2026-11-22)

`scripts/prepare_wide_gas2_candidate.py` now derives and validates an isolated
candidate from the backward-fused GAS4 configuration. The actual generated
receipt is `logs/analysis/xxl-wide-gas2-20261122/candidate-v1/preparation.json`
in the main checkout. Native PretrainConfig validation and full-size replay
shape checks pass. Exactly four fields change: GAS, run name, checkpoint output
and telemetry output. All architecture, LR/schedule, global batch, optimizer,
EMA and recurrence fields are identical. Frozen manifest SHA256 is verified.
The candidate uses16384 tokens and64 sequence slots per rank/microbatch.

The script refuses to overwrite a prepared candidate. Its receipt explicitly
sets launchable=false and records remaining memory, BF16 numerical, restart,
graph and timing qualification. It does not change any scheduler plan or select
an additional arm. The renewed full-size reservation remains outstanding.

### Resume acceptance correction (2026-11-22)

The matched-measurement worker previously trusted a stored `profiled` status
on restart. It now revalidates rank results against the current config hash,
manifest identity, checkpoint/tag, precision, GAS policy and complete timing
coverage before reuse. Missing final-state metadata also rejects acceptance.
This is a metadata-presence check, not proof of every DCP shard's completeness.
Failure records an explicit revalidation error and stops the workload. Fresh
and resumed results use the same validation path. Summary JSON now retains
source GAS, execution GAS and repacking identity. Twenty replay/merge CPU tests
pass, including tampered checkpoint/GAS/config receipts and missing final state.
No scheduler or production configuration was changed.

### Renewed four-arm window authorized (2026-11-22)

The user explicitly authorized a fresh two-hour scheduler-managed comparison:
BF16 baseline, fused forward/backward, fused graph replay, and GAS2, three
independently restored20-update windows each, no promotion and production
restoration. Preparation lives at
`logs/analysis/xxl-wide-bf16-fused-campaign-renewed-20261122` in the main checkout.
The campaign builder selects these four arms with isolated outputs and caches.
A prelaunch integration correction adds explicit `merge_source_gas=4` for the
GAS2 worker; generic campaign replay still requires matching source/execution
GAS. The exception is restricted to BF16 wide_fast diagnostics and the dedicated
GAS2 module. Twenty campaign-worker/replay tests pass. Preparation hashes native
checkpoint shards and code before any production hold is acquired.

Renewed campaign preparation completed and detached supervisor launcher PID
1382223 / supervisor PID1382224 were verified live. Deadline is2026-11-23
00:16:44UTC (two hours from budget origin); restoration reserve remains enabled.
Initial immutable-file verification precedes acquiring the production hold.
Current scheduler parent lease is`s24-dfm11-step_300000-train`. Capacity receipt
records2.88TB host available,0.498TB estimated CUDA offload,204TB shared free and
1.28TB local free. This is launch evidence only, not completed measurements or
verified restoration; monitor supervisor-state.json and actual owned processes.

### Renewed campaign results observed (2026-11-23 04:17UTC)

Supervisor phase is complete and restoration receipt records optimizer step
297005; original Ouro rank PIDs333328–333335 are again training, observed at
389895/393732 (~5.4updates/s). Campaign report complete=false: baseline, fused
backward and fused graph completed three20-update windows, but GAS2 failed OOM
(175.38GiB PyTorch allocated on178.39GiB GPUs). No promotion is justified.
Warm updates11–20 averaged2.796–2.859s baseline,3.077–3.098s fused backward,
3.073–3.082s fused graph. Using the existing19.2PF/update and18PF/s denominator,
useful MFU is37.3–38.2%,34.4–34.7%,34.6–34.7% respectively. Fusion is slower;
graphs do not recover it. Final losses are around0.954 across arms, but full-size
parameter/optimizer comparison is still outstanding; do not claim numerical
qualification from loss alone. Existing resident-only result remains the best
measured candidate (~2.63–2.66s). GAS2 requires activation-memory reduction
before another meaningful timing trial. Evidence is the renewed campaign's
attempts/001/*/measurements/rank_0/result.json and GAS2 replay.log.

Remote live inspection also confirms cross-state B training has started on
Mimir (rank PIDs2229789–2229796):49590/393732,~3.44updates/s,lr_auto=true,
BP2→8 warmup and recurrent_cross_attention=true. First50K HF/vLLM evaluation
rows remain pending; SQLite counts17631 pending and1 running cross-state rows.

### Latest production source checkpoint audit — 2026-11-30

Latest XXL-wide native checkpoint found in DFM checkpoint/incoming inventory:
`/work/dfm/HRM-Text/checkpoints/dfm14/XXL-wide-from-dfm13-step870000`,
tag `step_1150000`. Sidecar declares regular sharded checkpoint, step1150000,
epoch3, eight ranks, no carry, GAS4, batch262144. Config is hidden2560,
32layers/20heads, H2/L3, BP8, lr_auto=true. All eight DCP shards exist, totaling
65,437,929,161bytes (~60.94GiB);4297 metadata storage ranges are within file
bounds. Metadata contains model and optimizer state, and two independently read
optimizer step tensors equal1150000. This is structural/readability verification,
not a full model restore or full-file checksum. No XXL-wide checkpoint directory
was found in Mimir2's canonical `/work/mimir/HRM-Text/checkpoints` tree; do not
substitute its standard XXL checkpoints. Audit receipt:
`logs/analysis/xxl-wide-checkpoint-audit-20261130/verified.json`.
