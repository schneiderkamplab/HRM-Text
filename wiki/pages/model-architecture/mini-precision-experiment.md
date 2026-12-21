---
type: Experiment
title: Matched Mini precision experiment results
description: Completed matched 100-update v1.8 Mini precision comparison, fourth-epoch provenance, diagnostics and verified production restoration.
status: stable
confidence: high
last_updated: 2026-11-20
tags: [precision, training, mini, provenance]
---
# Matched Mini precision experiment

**Current outcome (2026-11-20):** BF16, FP8, MXFP8 and NVFP4 each completed
100 matched updates and all scheduled diagnostics. Native MXFP4 is unsupported
by the pinned backend. Production resumed from memory at step336005 with the
original process identities and scheduler claim preserved. See the completed
results below; earlier preparation and failed attempts remain historical evidence.

**Historical preparation state — superseded by the completed run:**

The requested comparison is 100 matched optimizer updates each in BF16, FP8,
MXFP8, native MXFP4 if supported, and NVFP4. Each arm must restore the same
native model, optimizer and EMA state. Production may only be suspended after
preparation and qualification; the pause is limited to 24 hours. No arm was
launched and no production scheduler, hold, environment or trainer was changed
during this provenance audit. At that initial provenance gate all five arms were deferred. This historical
status is superseded by the qualification sections below: native MXFP4 is
unsupported by the pinned backend; the four supported Mini trajectories remain
unlaunched.

## Verified local provenance, 2026-11-20

The release staging script and EuroEval manifest identify
`checkpoints/hrm_v2/B-dfm15-gemma4-epoch1`, tag `epoch_3`, actual step
**1538766**, as the source of `DFM-Mimir-v1.8-Mini`. The historical campaign
directory says `1538769`; that was the planned step, not a different checkpoint
to substitute. The scheduler's `final-epoch3-repair-20261109/receipt.json`
records the correction. Release publication context is in the
[EuroEval runbook](../../entities/scripts/euroeval-local-checkpoint-evaluation.md).

The native `fsdp2_epoch_3` directory exists with eight shards and `.metadata`.
CPU inspection found 51 model entries and optimizer state for 50 parameters:
50 each of `exp_avg`, `exp_avg_sq`, `param_ema` and `step`. Tensor metadata
reports 250 FP32 tensors and one BF16 tensor. All metadata-referenced storage
extents fit their files. SHA256s were recorded for all native files. These
checks do not replace full tensor loading, finite-value checks, or a numerical
comparison between native EMA and exported tensors.

The resolved export is `exports/B_dfm15_gemma4_step_1538766_ema_hf`.
Its weights hash matches the staged release receipt:
`89cb3d372fe93a221cded94ae19e3817617f8cc983662cb51c08670935de7e10`.
The raw Gemma4 tokenizer also matches the release receipt:
`12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6`.
The native save schema contains model and optimizer state; experiment RNG
streams still need explicit pinning and subsequent checkpoint persistence.

CPU decoding of the native parameter-group records on 2026-11-20 found one
group with LR `1.0000000024477991e-05`, betas `(0.9, 0.95)`, weight decay `0.1`
and EMA `0.9999`. The exact values are retained in
`logs/analysis/mini-precision-preflight-20261120/optimizer-groups.json`.
The requested experiment must hold that saved nonzero LR constant, rather
than recomputing a continuation schedule from the original base LR.

## Blocking continuation-data ambiguity

**Superseded policy decision, 2026-11-20:** the user requested sampling a fourth
epoch. Preparation now uses a deterministic sample without replacement from
the finalized `epoch_2` occurrence pool, retaining complete repaired row tuples
and their exact multiplicities. This is an explicit experimental continuation
recipe, not reconstructed upstream RNG history or a modulo loader fallback.
The historical missing-data finding below remains accurate for the original
dataset. Completion evidence is recorded below when publication finishes.

Native metadata points to
`incoming/mimir-xl-20261015/data/sampled_dfm15`, with epoch 3 complete and
`batch_in_epoch=0`. `pretrain.resolve_resume_state` maps `epoch_3` to training
epoch 4, and the loader selects zero-based data directory `epoch_3`.
Only `epoch_0`, `epoch_1` and `epoch_2` exist at that pinned dataset path.
The next directory lacks all four required arrays: `inst_start.npy`,
`inst_len.npy`, `resp_start.npy`, `resp_len.npy`.

`dataset_new.V1Dataset._load_dataset_before_epoch_begin` advances the epoch
index literally; it has no modulo/wraparound policy. Consequently, the plan's
instruction to follow the original deterministic rollover cannot silently be
implemented by reusing `epoch_0`. A pinned fourth-epoch dataset or an explicit
experimental reuse policy is needed before the next 100 batches can be frozen.
At that audit, the user was asked which to use and no data was regenerated or
substituted. The subsequent fourth-epoch request and preparation are below.

Audit script and machine-readable evidence are retained at
`logs/analysis/mini-precision-preflight-20261120/{audit.py,receipt.json}`.
Reproduce with:

```bash
CUDA_VISIBLE_DEVICES='' /home/ucloud/miniforge3/envs/hrm/bin/python \
  logs/analysis/mini-precision-preflight-20261120/audit.py
```

Implementation, backend installation, profiler repair, numerical/GPU tests,
fixed held-out data, scheduler campaign and production handoff remain pending.
This audit is neither a completed precision experiment nor a resume approval.
See [precision feasibility](fp8-training-feasibility.md) for the integration
and profiler issues that remain to be addressed after resolving the data gate.

## Fourth-epoch preparation, 2026-11-20

`scripts/sample_continuation_epoch.py` uses NumPy PCG64 seed **15003** to produce
a full permutation of finalized `epoch_2` occurrences. It checks the inherited
verification receipt, complete-row bounds/context limits and token total;
records input hashes and file identities; and verifies every persisted output
tuple against `source_rows.npy`. It fails on source mutation or an existing
destination. The output is an isolated dataset view sharing the original token
bank and earlier epoch directories. The original dataset is not modified.

This preserves source repetitions, native-reasoning repairs and conditioned
answers exactly. It does not select previously unused examples from upstream
source reservoirs. Categories are retained if a source sidecar exists; the
current source epoch has none, so category coverage is explicitly unavailable.

`scripts/freeze_precision_batches.py` uses the native CPU loader and Multipack
allocator to freeze 100 optimizer batches across eight ranks, with 32,768
tokens/rank, target-only masks and GAS1. It records exact row assignments,
source-row IDs, input/label/position/PrefixLM tensors, scalar metadata and file
hashes. Every distributed batch is checked for disjoint complete row coverage,
and every serialized array is compared to the loader output. These frozen
training batches are not a held-out validation set.

Three focused CPU tests pass, covering repeat/mapping preservation,
deterministic chunk-independent sampling, invalid source rejection,
no-overwrite publication and native distributed packing/mask serialization.
No GPU test or production handoff is part of this data preparation.

Fourth-epoch publication completed at
`data/experiments/mini-precision-20261120/sampled_dfm15_epoch4/epoch_3`:
**408,412,532 occurrences**, **134,516,078,539 tokens** before the autoregressive
shift (**134,107,666,007** after). Full output hashes, source hashes, seed,
NumPy version and validation evidence are in `sampling-receipt.json` there.
The original checkpoint data path remains unchanged; the experiment must use
this explicitly recorded dataset view. The source-row mapping SHA256 is
`0a567dff3f071885bbe95d9c29975c95d433a856192b4a04cc4b796c488df1ea`.

```bash
CUDA_VISIBLE_DEVICES='' /home/ucloud/miniforge3/envs/hrm/bin/python \
  scripts/sample_continuation_epoch.py \
  --base incoming/mimir-xl-20261015/data/sampled_dfm15 \
  --output data/experiments/mini-precision-20261120/sampled_dfm15_epoch4 \
  --seed 15003
```

The command refuses an existing output; use a new destination when reproducing.

The 100-step replay subsequently completed and was sealed read-only at
`data/experiments/mini-precision-20261120/frozen_batches`: **800 rank-batches**,
**26,150,214 actual input tokens**, **9,417,251 supervised tokens**, and
**79,732 packed source occurrences**. Every rank partition and serialized
native tensor was verified. `data-ready.json` links the immutable sampling and
batch manifests; the batch-manifest SHA256 is
`f9a851f05aa23ca812a6cdb92ebe6a5683f364aed5b98be6e87dc0cf92eef83d`.

Initial serial mmap token reads were too slow. The freezer now prefetches only
selected token spans, merging adjacent ranges with at most4KiB gaps and64KiB
spans, using128 I/O readers. It then uses the unchanged native packing/loading
code. The early slow attempt was stopped and retained separately; only the
completed `frozen_batches/manifest.json` is authoritative.

## Authorized XXS headroom smoke, 2026-11-20

The user explicitly permitted XXS smoke tests in available GPU headroom.
This authorizes bounded numerical/kernel tests alongside production, not CUDA
offload/restore fault tests or standalone production Mini training. No
production hold, scheduler row or training configuration was modified.

Precision implementation is isolated in worktree
`/work/dfm/HRM-Text-mini-precision`, branch
`experiment/mini-precision-20261120`, based on `34b83f2`. The environment is
`/var/tmp/mini-precision-20261120/venv`, initially inheriting the read-only HRM
packages; new dependencies are installed only in this venv. Transformer Engine
was initially pinned to 2.21.0 with the CUDA13 core (superseded below). Cold shared-storage compiler headers
made the initial extension build extremely slow; a local copy of the same
`torch==2.11.0+cu130` wheel is being installed to remove that I/O dependency.
The first build was stopped; logs remain under the environment's parent.

GPU7 had 86,437 MiB free during admission. The XXS harness requires a 4 GiB
PyTorch cap plus 16 GiB free safety margin. It uses the XXS backbone, H2/L3,
BP8, a reduced 256-token vocabulary and two 64-token packed sequences. This is
not the released Mini checkpoint or a convergence/throughput comparison.

BF16 passed three optimizer steps plus a step-2 restart replay. Losses were
6.15838623, 6.07221317 and 5.98918200, with exact restart loss, gradients and
parameters. Master parameters, optimizer moments and EMA remained FP32; native
state-dict keys and model CUDA RNG were unchanged. Peak allocated memory was
268,051,968 bytes (about256MiB); the process exited and released its GPU memory.
Results, checkpoints and a CUDA activity trace are under
`logs/analysis/mini-precision-xxs-20261120/bf16/`. Two isolated CPU backend tests
also passed. Low-precision GPU results remain pending dependency installation.

The opt-in linear adapter preserves native parameter names and uses separate
quantization RNG scopes for forward and native TE backward. It is experimental:
shared recurrence, deterministic restart, native kernel dispatch, compilation
and distributed/FSDP behavior must be qualified before any Mini launch. The
isolated `pretrain.py` now retains its profiler handle across steps and exports
partial traces on ordinary early termination; production code is unchanged.

## Completed XXS qualification, 2026-11-20

This supersedes the pending dependency and numerical-smoke status above.
TE 2.21 built after copying the identical Torch wheel to local scratch, but its
new cuBLAS requirement and CuTe dependency conflicted with the existing FA4
stack. Those private trial dependencies were removed. The working isolated
stack is TE Python/core/Torch **2.18.0**, Torch **2.11.0+cu130**, cuBLAS
**13.1.0.3**, CuTe **4.5.2**, cuDNN frontend **1.25.0**. Torch's version and
git revision match production; production packages were not modified.
Building required the CUDA13 toolkit plus explicit NCCL/cuDNN include paths.
Runtime needs CUDA_HOME, CUDNN_PATH and the CUDA/cuDNN/NCCL library paths;
these also apply to CPU checkpoint analysis that unpickles TE recipe objects.

The stronger sequential smoke completed in
`logs/analysis/mini-precision-xxs-20261120/qualified/`. BF16, FP8,
MXFP8 and NVFP4 passed three updates, exact disk-checkpoint step-2 replay,
and an additional BP5 detach-boundary update. MXFP4 is unsupported by the
pinned native backend; no simulated arm was substituted. All low-precision
arms covered 24 physical projections and 96 recurrent invocations per full
forward. Parameters, optimizer and EMA stayed FP32; recurrent states stayed
BF16. Native keys and model RNG remained unchanged. Quantizer state and its
independent RNG were restored successfully.

The final admission budget supersedes the exploratory 4GiB cap: **1GiB Torch
cap +1GiB context allowance +4GiB safety margin**, checked against actual free
memory and resident scheduler generator/judge budgets before every arm.
Production independently reached its scheduled step300000 boundary and entered
evaluation during preparation. No experiment hold or production suspension was
requested. After the smoke all eight original trainer PIDs retained their
start identities; every smoke worker exited. This is not a claim that the
production optimizer advances while its mandatory evaluation runs.

CUDA traces contain native `nvjet_sm100_qqtst`/`qrtst` kernels for FP8,
`qqtst` with `Avec32UE8M0_Bvec32UE8M0` for MXFP8, and `ootst` with
`Avec16UE4M3_Bvec16UE4M3` for NVFP4. NVFP4 also records Hadamard and stochastic
cast kernels. BF16 GEMMs remain for the intentionally excluded output head.
Raw traces and full kernel names are retained. Per-call forward/backward
correlation and full Mini dimension coverage still require qualification.

The CPU comparison script in the isolated checkout produces
`same-state-comparison.json` and CSV from the common initial weights and the
98 supervised synthetic tokens. These are smoke statistics, not Mini results:

| Format | Logit KL from BF16 | Top-token agreement | Gradient cosine | Update cosine |
|---|---:|---:|---:|---:|
| FP8 | 0.003337 | 88.78% | 0.98964 | 0.90247 |
| MXFP8 | 0.003343 | 84.69% | 0.99151 | 0.91121 |
| NVFP4 | 0.050421 | 53.06% | 0.87486 | 0.65701 |

No throughput conclusion is drawn from co-located XXS runs. The Mini campaign
still needs distributed/compile qualification, the fixed evaluation selection,
full diagnostics and scheduler deadline/recovery integration before a pause.

## Full native tensor audit, 2026-11-20

The read-only CPU audit loaded all **251** native tensors, verified every value
finite and confirmed all model parameters, optimizer moments and EMA are FP32.
The sole BF16 tensor is the existing `model.model.zL_init` buffer. The earlier
metadata-only limitation is superseded: applying the production converter to
the native EMA produces **51 tensors exactly equal** to the released BF16
export. The converter source hash and tensor shapes/dtypes are recorded in
`logs/analysis/mini-precision-preflight-20261120/tensor-audit.json`.
This establishes tensor identity, not yet a qualified distributed restart.

## Campaign controls in preparation

`precision_experiment/control.py` in the isolated checkout provides a locked,
atomic, fsync-backed journal with an immutable 24-hour suspension clock,
30-minute admission cutoff and 15-minute restoration threshold. It fails closed
on clock rollback, preserves campaign-owned hold identity, requires unchanged
production identities and clear GPU ownership for restoration, and tracks only
useful progress. Five CPU tests pass, including helper interruption, restart,
five-minute diagnosis, ten-minute confirmed-stall recovery, two attempts and
two-minute backoff. These are policy primitives, **not a connected scheduler
campaign runner**; no production-control action has been taken through them.

## Fixed evaluation selection, 2026-11-20

No separate held-out DFM15 corpus was found. After asking the user and stating
the default policy, preparation reserved 64 native 4096-token packed bins after
the replay rows, rejecting every candidate whose instruction or response token
span overlaps the training replay. The result is **262,144 input tokens**,
**84,459 supervised tokens**, **735 source occurrences**, sealed at
`data/experiments/mini-precision-20261120/validation64/manifest.json`.
This is held out from the 100-step experiment only; the original model may have
trained on these examples. Category coverage is unavailable because the
finalized source epoch has no category sidecar. A separately supplied validation
corpus would supersede this selection before the primary campaign.

## FSDP qualification progress, 2026-11-20

The single-rank native FSDP2 smoke passed BF16, FP8, MXFP8 and NVFP4, using
BF16 parameter views, FP32 gradient reduction/master/optimizer/EMA and exact
disk state/gradient/loss restart. Artifacts are under
`logs/analysis/mini-precision-xxs-20261120/fsdp-single/`. No embedding dtype
emulation hook is used in this check: FSDP supplies the actual casting boundary.
This supersedes the single-device-only qualification limitation for **one rank**;
multiple ranks and compilation remain separate gates.

Independent validation re-read all 800 training and 64 evaluation file hashes
and verified no token-span overlap. The evaluation manifest SHA256 is
`e3b60e84b9ad4c4b25ee5823a30faccdeb5c8550974aea5fa48fde448df9fe54`.
The observed production evaluation server completed another 14,311 requests
between safety snapshots; `evaluation-progress.json` records the counters.

Two-rank FSDP2 subsequently passed all four supported formats with exact
per-rank loss, gradients and parameter restart; receipts are in
`logs/analysis/mini-precision-xxs-20261120/fsdp-two/`. The test uses the same
synthetic batch on both ranks and does not qualify the eight-rank Mini replay,
compilation or performance. Both smoke GPUs passed combined resident-budget
checks, and the controller verified no residual experiment GPU process.

The isolated trainer now accepts an opt-in `precision_backend` and saves
per-rank quantizer, dedicated quantization RNG, Torch CPU/CUDA, Python and NumPy
RNG state in `precision_<tag>.<rank>.pt` sidecars before checkpoint metadata is
published. Missing sidecars fail closed on precision resumes. First use of the
old native checkpoint requires explicit `precision_initialize_from_native=true`
and pins model RNG to `seed + rank`; the quantization stream uses
`precision_quantization_seed + rank`. Backend changes on training resume are
rejected. Default training stays unchanged. The current opt-in path requires
single-unit FSDP, FP32 master/reduction/EMA, eager execution and no activation
checkpointing; unsupported combinations raise instead of silently falling back.
Shadow stability passes preserve the backend state and invocation diagnostics.
The pretrain integration itself has not yet received an end-to-end GPU run.

The explicit `experiment_hold_checkpoint_lrs=true` policy captures every
restored optimizer group's positive checkpoint LR and reapplies it unchanged
at each update. Zero/nonfinite saved LRs require offline provenance resolution;
no fresh LR or schedule is guessed. Automatic module-rate changes are rejected
with this policy. The original Mini checkpoint's saved rate is positive, so
this policy is directly applicable. This opt-in path is not yet executed by a
primary Mini campaign.

Latest verification: **19 isolated CPU tests passed** across precision backend,
quantization replay preservation, RNG sidecars, durable controls, LR policy and
existing stability diagnostics, plus **3 data-preparation tests passed** in the
main checkout. The stability test fixture needed an explicit empty architecture
to match the existing cycle-scheduler contract. OKF validation retains the
pre-existing one oversized-concept error and 14 link warnings; no new error
was introduced. Production `pretrain.py` still matches its initial audit hash.

Remaining launch gates: end-to-end opt-in trainer save/resume, eight-rank Mini
and compilation qualification, full measurement/probe/plot integration, and a
scheduler-connected campaign/recovery controller. No production pause has been
requested and no 100-step Mini result is claimed.

## End-to-end trainer continuation, 2026-11-20

The actual isolated pretrain entrypoint now passes four-update uninterrupted
versus step2-to-step4 disk-resume comparison for BF16, FP8, MXFP8 and NVFP4.
All **131 XXS native tensors** and all saved quantizer/Torch CPU/CUDA/Python/
NumPy RNG fields match exactly. Resumed runs also execute shadow stability
passes; they do not change the final model, optimizer, EMA or RNG. Receipts:
`logs/analysis/mini-precision-xxs-20261120/pretrain/comparison.json`.

This test exposed and repaired a genuine restart issue: DataLoader iterator
creation consumed the model CPU RNG. Opt-in experiment loaders now use a
separate seeded generator. Initial failed synthetic fixtures were also corrected
for the loader's tokenizer-metadata and autoregressive sequence-length
contracts; those receipts remain in `pretrain-invalid-metadata` and
`pretrain-invalid-context`. The earlier CPU-RNG mismatch run is preserved at
`pretrain-rng-mismatch`. No production files were changed.

The hash-verified `FrozenReplayDataset` is integrated with native row-cursor
resume, exact rank/epoch/GAS checks and preloaded tensors. Corrupt hashes,
missing steps, mismatched distributed layout and non-boundary resume cursors
are rejected. Native tensor/mask parity and immutable cache behavior pass CPU
tests. The successful end-to-end rerun uses this frozen-loader path.

A bounded **FP8 compiled** trainer probe also passes exact native/RNG restart.
Its multi-step trace contains compiled regions and native FP8 GEMMs;
`pretrain-compiled-fp8/fp8/dispatch-audit.json` records the dispatch evidence.
This is not yet qualification of every recipe, eight ranks or Mini shapes.

A configuration audit found `lr_auto=true` in the native Mini config. Turning
it off without pinning the effective ratios would change training. Draft
continuation configs preserve embedding/head scale1, H scale1/2 and L scale1/6,
while holding the saved optimizer-group base LR constant. CPU configuration
tests cover this policy. The draft is explicitly **not ready to launch**.

Replay-only quantization probes now observe actual native TE quantizer calls,
including backward scopes, scales and rowwise dequantization error. The initial
attempt used unsupported Python shallow-copy on TE storage objects; the fixed
probe reconstructs bounds through TE's own storage metadata and dequantizer.
All three low-precision probes pass exact uninstrumented-versus-instrumented
loss, gradient, parameter and optimizer parity, with **288 quantizer calls**
and no unavailable rowwise details in the XXS check. Artifacts are under
`probes-native-storage/`. Columnwise transformed reconstruction is not claimed.

Per-step scalar telemetry measures actual weight-decayed updates with at most
one parameter-shard snapshot, checks finite FP32 optimizer/EMA state, and
records gradient/weight/update norms, token counts, CUDA phase elapsed times
and max-rank allocated/reserved peaks. CPU tests confirm unchanged optimizer
arithmetic; end-to-end GPU telemetry qualification remains pending. Replay-only
recurrence and saved-autograd-storage probes and a paired trajectory report
builder are implemented, with explicit accounting limits and CPU tests.

**Token-count correction:** the sealed validation manifest's 262,144 `tokens`
are allocated packed slots, not all non-padding tokens. The 64 packs contain
**231,220 non-padding input tokens** and **84,459 supervised tokens**. This
supersedes the earlier wording “262,144 input tokens”; the immutable manifest
has not been rewritten.

Production independently finished its scheduled evaluation block and resumed;
optimizer progress was observed from step317985 through318720 during bounded
smokes. No campaign pause or production hold was requested.


## Compiled telemetry and isolated evaluation, 2026-11-20

A combined compiled BF16/telemetry smoke initially terminated with SIGSEGV.
Moving CUDA event construction out of compiled forward/backward code and
recording pre-created events through a compiler-disabled helper eliminated the
failure in the rerun. The rerun matches all 131 native checkpoint tensors and
all precision/RNG sidecar fields exactly across disk restart. Historical failed
artifacts remain at `pretrain-compiled-telemetry`; the successful BF16 receipt
is `pretrain-compiled-events-isolated/comparison.json`. Low-precision compiled
telemetry checks are being qualified separately; this is not a Mini result.

An explicit `bf16_execution` context now bypasses existing precision adapters
on the same physical parameters for isolated arithmetic comparisons, restores
adapters even after exceptions, and rejects accidental installation of a second
backend. A new fixed-pack validation worker loads native model/optimizer state
read-only and evaluates raw trained weights in both BF16 and native arithmetic.
It enforces manifest and pack hashes, 64 distinct pack entries, supervision
counts, and equal distributed forward counts. GPU qualification is pending.

The trace summarizer records raw kernel names and heuristic categories, summed
kernel duration, per-device union of active intervals, and observed device
span. It explicitly does not label any of these as wall-clock critical-path
time. CPU tests cover overlapping kernels and validation identity rejection.
The current isolated CPU suite passes 31 tests. Production continued advancing
past step320800; no campaign hold, pause or scheduler edit was made.


Follow-up: FP8, MXFP8 and NVFP4 compiled scalar-telemetry restart checks also
pass exact equality for all 131 tensors and RNG/quantizer fields. Each three-step
low-precision trace contains **864 native FP8/FP4 GEMMs**; the BF16 trace has
zero low-precision GEMMs. Raw names and overlapping-kernel accounting are in
`pretrain-compiled-telemetry-lowprecision/*/golden/profile/summary.json` and the
BF16 counterpart. These traces are smoke probes, not throughput measurements.

The validation replay now passes all four formats over 64 synthetic packs in
both BF16 and native arithmetic. BF16 arithmetic mode switching is exactly
identical for the BF16 arm. An initial scalar-type fixture failure was repaired
by retaining native scalar tensors; historical failure is in `validation-replay`
and passing results in `validation-replay-tensors`. The actual sealed 64-pack
Mini validation corpus has not yet been evaluated. Separate paired replay and
validation/recurrence/memory report builders are implemented; full campaign
measurement qualification remains pending.


## Full qualification before campaign handoff, 2026-11-20

Supersedes the pending qualification statements above: all four supported arms
now pass eight-rank compiled trainer restart with distinct frozen rank batches,
exact equality of all 131 XXS native checkpoint tensors and every rank's
quantization/RNG sidecar. Receipts are under
`logs/analysis/mini-precision-xxs-20261120/pretrain-eight-compiled-fullfixture`.
Native Mini projection-shape tests cover all 48 eligible physical modules and
four matrix shapes. These remain smoke tests, not full Mini trajectories.

Disposable paired replay, 64-pack validation, repeated timing and separate
operator/allocator captures pass BF16, FP8, MXFP8 and NVFP4. The pinned TE 2.18
backend has no native MXFP4 training recipe; that arm is unsupported. Fused
G/Q/K/V projection gate-logit rows participate in low precision; sigmoid and
gating products remain BF16. Quantization probes report rowwise native storage
without claiming reconstruction of columnwise Hadamard layouts.

The campaign uses full frozen rank batches for numerical probes. Capacity
preflight reserves 1 TiB host RAM after estimated production memory offload.
Validation is held out from this experiment, not necessarily original training.
Primary telemetry is checked against each frozen batch's exact input and
supervised-token counts before an arm can be marked validated.

The isolated campaign controller retains the original scheduler's exclusive
training claim and uses a campaign-owned cooperative hold below its existing
mandatory boundary. An isolated SQLite sub-plan runs only after verified
checkpoint/offload receipts. No claimed production row, evaluation clock, or
weekend policy is edited. Restoration goes through the original supervisor,
requires unchanged original process identities and advancing optimizer steps,
and fails closed on unknown GPU owners. CPU fake-controller tests cover normal
restoration, unexpected ownership, scheduler failure, OOM, compilation stalls
and exhausted recovery; they do not perform CUDA fault injection.

At this preparation checkpoint production continued past step331800 without a
campaign hold. Final evidence sealing and the real campaign handoff remain
pending; no 100-step Mini result exists yet.


### Campaign admitted, 2026-11-20

The isolated implementation is committed as `6103112`. Final CPU qualification
passes 45 precision/stability tests and three fourth-epoch data tests. The
sealed campaign specification is
`logs/analysis/mini-precision-campaign-20261120/spec.json` (2,963 immutable input
and code receipts). Capacity checks passed with about 1.22 TiB local scratch
and 2.58 TiB available host RAM before the estimated 0.74 TiB offload.

The managed launcher requested suspension at **333000**, observed from
production step332180, strictly below its existing mandatory350000 boundary.
Only the campaign-owned hold and cooperative request were added; the original
production claim token remains unchanged. State is `wait_ready`; the 24-hour
pause clock has not started yet. Full Mini trajectories remain pending.


### First full campaign attempt: diagnostic OOM and verified restoration

The333000 suspension and memory offload succeeded. BF16 completed all100
matched optimizer updates with finite telemetry and intact FP32 optimizer/EMA.
Six selected checkpoints were sealed. Initial64-pack validation gave loss
1.0786822002, perplexity2.9408016087 and supervised-token accuracy0.7618726246;
BF16/native modes agreed exactly.

The full32768-token instrumented eager paired replay then exhausted GPU memory
in backward (32 GiB allocation with28.42 GiB free on rank4). This supersedes
the assumption that full frozen rank batches would fit detailed probes: the
compiled primary path peaked near87.65 GiB, while instrumented eager replay
reached145.58 GiB allocated before its failed allocation. CPU capacity alone
does not qualify this GPU footprint.

The operator stopped the attempt through its completion/drain signal. The
controller drained only campaign workers, released its own hold, and restored
the original production trainer from memory. `restoration.json` verifies the
original identities and advancing step333005; supervisor state is complete.
BF16 is recorded failed diagnostic qualification despite its100 completed
training updates; FP8/MXFP8/NVFP4 are deferred and nativeMXFP4 unsupported. No
winning precision was promoted. Historical artifacts remain under
`logs/analysis/mini-precision-campaign-20261120`.

The revised probe policy selects complete leading sequences up to4096tokens
from each rank's first frozen batch, identically across checkpoints and
arithmetic modes. Primary training retains all original100 full batches. A
fresh campaign must use a new sealed spec; prior ownership may only be archived
when its exact release receipt exists, never by silently clearing a live hold.


Revised implementation commits `48e1189` and `68c5bdc` bound diagnostic
sequences and retain the first suspension's budget origin across retries.
The full CPU suite passes46tests, including verified prior-hold release before
a fresh campaign. A second campaign may not reset the original24-hour deadline;
its spec records `budget_origin=1795180407.8831897`. Production remains active
during this preparation.


The revised `mini-precision-campaign-20261120-r2` controller requested335000
from observed334000. Read-only scheduler inspection found no pending/running
335000 jobs. Thirteen additional recovery/control tests pass after deadline
preservation. `probe-selection.json` records the exact eight complete leading
sequences (3199–3973tokens per rank), IDs and supervision counts. The sealed
spec uses the original first-attempt suspension as its budget origin.


### Revised probe qualified; ownership race found and restored

At335000 the revised campaign offloaded successfully and BF16 completed100
updates again. Compared with the first run, token identities/counts match and
the first loss is exact, but later loss differences reach0.0002484322
(mean absolute0.0000771284). Full Mini repeatability is therefore not bitwise,
superseding any inference from exact XXS restart tests. The cause is not yet
isolated; `bf16-repeat-comparison.json` and its CSV preserve the evidence.

The4096-token bounded initial probe completed all three modes on all eight
ranks without OOM. BF16 self-comparison has exact logits (KL0, agreement1),
but gradient relative error0.0073836871 and cosine0.9999728166, and update
relative error0.0028130629. These are observed arithmetic/repeatability floors
and must accompany low-precision numerical comparisons.

During worker exit, `/proc/1441560/environ` returned PermissionError to the
campaign ownership scan. The controller conservatively drained and restored
production; its receipt verifies original identities and step335005. All
requested formats are recorded deferred for this attempt except unsupported
MXFP4. The original deadline remains unchanged.

The ownership fix accepts inaccessible environment data only for an already
recorded campaign PID whose full process identity still validates; unknown
owners still fail closed. Process disappearance during descendant enumeration
or signalling is treated as successful disappearance, never new ownership.
The next sealed attempt records both prior recoveries as used, so it cannot
restart the recovery budget.


Final retry preparation: commit `cf85b26`,47full CPU tests plus9controller
rerun tests passed. The sealed `mini-precision-campaign-20261120-r3` spec
retains the original deadline and sets `recoveries_already_used=2`. Its
controller requested336000 from observed335630 and is waiting for readiness.
No further recovery allowance is created by this fresh artifact namespace.


### First fully validated arm in final retry

The336000 offload succeeded with zero remaining production GPU allocation.
Final-retry BF16 is `validated_100_steps`: all100updates, six sealed selected
checkpoints, seven eight-rank paired probes, five64-pack validation points,
30repeated timing updates per rank, and three-step operator/allocator captures.
Final validation loss1.0780918673, perplexity2.9390660692, accuracy0.7622278265.
Timed-core throughput is457313tokens/s over all100updates and844967tokens/s
over11–100; compilation outlier update1 is retained. Peak allocated memory
is94232188928bytes. These are baseline measurements, not a precision speedup
claim. FP8 has now started from the original native checkpoint.


Timing interpretation: all arms use the campaign's recorded shared Inductor,
Triton and CUDA cache directories in sequential BF16→FP8→MXFP8→NVFP4 order.
Later arms can reuse common compiled kernels. Consequently all100-update
throughput includes order-dependent compilation/cache warmth; it is reported
with startup/outliers, not interpreted as pure precision speedup. Updates11–100
and isolated repeated timing windows are the primary steady-state comparison.
Raw phase and end-to-end timing receipts preserve the distinction.


## Completed matched comparison, 2026-11-20

Final campaign: `logs/analysis/mini-precision-campaign-20261120-r3`.
All four supported arms are `validated_100_steps`; native MXFP4 is unsupported
by TE2.18's available training recipes. The isolated scheduler row is `done`.
Every arm independently restored raw native v1.8 Mini step1538766 with its
original optimizer and EMA, and consumed the same100frozen full batches.

| Arm | Input tokens/s, updates11–100 | Relative throughput | Peak allocated GiB | Final validation loss, BF16 arithmetic | Final native-arithmetic loss |
| --- | ---: | ---: | ---: | ---: | ---: |
| BF16 | 844967 | 1.0000 | 87.76 | 1.078092 | 1.078092 |
| FP8 | 860654 | 1.0186 | 103.06 | 1.079601 | 1.084624 |
| MXFP8 | 878788 | 1.0400 | 104.05 | 1.079619 | 1.084125 |
| NVFP4 | 823136 | 0.9742 | 99.49 | 1.138468 | 1.203867 |

These are results of this integration, not general claims that a numerical
format is inherently faster or smaller. Lower-precision arms retained extra
higher-precision and quantized storage. In the initial fixed probe, FP8/MXFP8
gradient cosines versus BF16 were0.9491/0.9549; NVFP4 was0.1452 with relative
gradient error9.4723. NVFP4 stayed finite throughout100updates; its worse finite
loss was retained rather than used as an abort condition.

Production restoration was verified at336005. All eight trainer ranks and
the original launcher/supervisor identities survived; schedulerPID3956326 and
the350000training claim token remained unchanged. The campaign row is done,
not abandoned running. Restoration completed5109.215seconds (85.15minutes)
after the first suspension's immutable budget origin, including both earlier
failed attempts and intervening production progress. Only campaign-owned holds
were released. No precision was promoted to production.

Reports live under `reports/attempt_001`: paired-loss, validation and recurrence
curves plus CSVs. `extended` adds per-step CSV, kernel/module audits, repeated
timing tables and memory/kernel breakdown plots. Raw JSONL, per-rank probes,
all24selected checkpoint receipts and operator/allocator traces remain in
`attempts/001`. Data-tool source copies and hashes are retained in `data-tools`.

Final audit qualification recognizes full-size NVFP4's native CUTLASS
`gemm_block_scaled_ue4m3xf4_ue4m3xf4` kernels in addition to the NVJET signatures
seen in small smokes. The first export's narrower name matcher rejected that
trace; its log/script are retained, and the corrected CPU-only audit preserves
the training artifacts. This was an audit classifier issue, not a new GPU run.

Implementation for the successful campaign is commit `cf85b26` in the isolated
worktree. Commit `75ede15` additionally preserves the previously tested sampling
utilities and reusable final export CLI without changing campaign execution
code. Validation passed47precision/stability CPU tests, nine additional final
controller tests, and three data tests in both original and isolated locations.

Limits:100updates do not establish long-run convergence. Validation is held out
only from this experiment and has no category sidecars. Detailed numerical
probes use the recorded complete-sequence subset, not the full training batch.
Three independently compiled BF16 runs show maximum pairwise loss variation
0.0002484322 despite identical frozen inputs and pinned RNG; the cause remains
unisolated. Compiler caches are shared sequentially, so all100-update timing
retains cache/compilation ordering effects. First-update excess is an estimate
of startup/compilation overhead, not an isolated compiler-wall measurement.
Kernel sums and eager-probe saved storage must not be confused with wall-clock
critical-path time or full primary allocator peaks.


The corrected final audit passes all32rank traces: each low-precision rank
contains1728native forward/backward GEMMs across its three-step capture; BF16
contains zero low-precision GEMMs. All ranks use FP32 ReduceScatter kernels.
The physical-module audit observes forward and backward quantization on every
one of48eligible modules for all low-precision ranks, with no eligible-module
fallbacks. Extended export hashes were verified and the memory/validation
plots visually checked. Production subsequently advanced beyond336645.

OKF validation retains the pre-existing unrelated oversized
`request-shared-eval-scheduler.md` page (51441bytes) and14link warnings; this
experiment page remains below the50000-byte limit.


Final completion receipt: `completion.json` records production advancing to
**337280**, unchanged original process identities, and exclusive GPU ownership
by the original eight trainer ranks. `measurement-manifest.json` seals973
measurement/report files (checkpoint payload hashes remain in their individual
receipts), SHA256
`578d4379350f4409055ebb0315c5fec72d8c2dfa442a468bd9cff1ed46d19c3b`.
The isolated implementation worktree is clean at `75ede15`.
