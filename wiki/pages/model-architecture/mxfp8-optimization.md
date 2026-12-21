---
type: Experiment
title: MXFP8 optimization across XXS, B and XXL-wide
description: Opt-in projection caching, chunked output-head qualification and checkpoint-specific matched continuation preparation.
status: stable
confidence: high
last_updated: 2026-11-21
tags: [precision, mxfp8, training, qualification]
---
# MXFP8 optimization campaign

## Final findings and restoration — 2026-11-21

The campaign is complete. Five XXS20 and five B100 arms passed; six
XXL-wide20 configurations completed all numerical, timing and profile replays.
Five other wide configurations ended in documented OOM/stall feasibility
failures; they are not reported as completed20-update comparisons. Native
MXFP8 attention remains unsupported for packed `thd`; BF16 FA4 is retained.
Production was restored in place after the final372000 suspension; the receipt
records372010 and an independent live check reached372490. All ten original
process identities, scheduler claim0589850ec4224293886ccff3bd2d9b12 and
original393732 boundary were verified. Both experiment holds are absent;
only the original eight ranks own GPU memory. No production promotion occurred.

Repeated warm-window throughput (input tokens/s), with primary peak allocated
memory per GPU, maximum rank:

| Model/configuration | Warm window1 /2 | Peak GiB |
| --- | ---: | ---: |
| B BF16 | 851852 /860336 | 87.76 |
| B current MXFP8 | 893971 /891681 | 103.99 |
| B optimized projections | 909428 /909838 | 79.93 |
| XXL-wide BF16, GAS4 | 87884 /90026 | 147.26 |
| XXL-wide optimized projections, GAS4 | 105057 /106445 | 138.77 |
| XXL-wide optimized projections + MLP recompute, GAS4 | 83685 /81931 | 107.23 |
| XXL-wide optimized projections + chunked BF16 head, GAS4 | 98607 /100048 | 137.79 |
| XXL-wide optimized projections + MLP recompute + chunked BF16 head, GAS2 | 6008 /5965 | 172.44 |

Optimized projection caching is the strongest candidate: B gains about1.9%
versus current MXFP8 with23% less peak allocation; wide gains about19% versus
BF16. Current wide MXFP8 OOMed, so no speedup against that arm is claimed.
These gains exceed the observed two-window spread, which is descriptive and
not a statistical confidence interval. Extra MXFP8 output-head GEMMs did not
improve speed: B head-only687025/686412, combined763863/700509; wide
combined99837/103074. Wide head-only stalled before an update at high memory;
there was no OOM exception, so the failure is not classified as proven OOM.

For the user's XL/wide GAS objective, measurements were made on XXL-wide.
Recomputation saved31.54GiB at GAS4 but slowed it about22%. GAS2 without head
chunking OOMed, and GAS1 OOMed inside the MLP. Chunking the BF16 head made
GAS2 fit, but approximately6K tokens/s is far below optimized GAS4. Reject
these recomputation/lower-GAS configurations for the present speed goal.
The final GAS2 three-update profile spans131.56s and shows61.06s summed
`cudaLaunchKernel` calls,27.43s stream synchronization and106.54s summed
collective kernels. Corresponding GAS4 MLP-recompute launch calls took0.72s.
These overlapping durations locate launch/synchronization and collective
waiting; they do not prove the allocator or another precise underlying cause.
The slowdown also exists in unprofiled timing, so it is not just capture cost.

No nonfinite recurrent outputs occurred in completed probes. B current versus
optimized projection loss differences stayed within the observed repeat noise;
wide final projection trajectory KL versus BF16 was0.00408, and final GAS2
KL0.00440. B fixed validation in native arithmetic improved during100 updates,
but BF16 evaluation of the optimized arm's trained weights rose from1.07868
to1.07968, while BF16 training reached1.07794. Arithmetic adaptation and
short-run drift remain; these runs do not prove convergence or quality
preservation. Keep FP32 master weights, optimizer moments, EMA and gradient
reductions; optional lower-precision optimizer research is not a full-size
accepted result. Fresh activation/gradient scales remain per invocation.

Final artifacts are under `logs/analysis/mxfp8-final-report-20261121`:
`measurements.csv`/`summary.json` include all-step, updates11 onward, warm
windows, allocated/reserved memory and failure rows; `speed-memory.png/.svg`,
`xxs-artifact-coverage.json`, `production-resume-verification.json` and
`gas-profile-comparison.json` provide visualization and audits. Detailed saved
tensors, recurrence, numerical and B validation data remain in the linked
campaign report directories documented below. Final follow-up coverage audit
has no missing artifacts; native dispatch passes all eight ranks, including
10752 MXFP8 GEMMs and195 FP32 ReduceScatter kernels per final GAS2 rank.

**Historical chronology below:** preparation/pending statements and earlier
restorations describe their dated stages and are superseded by this final
status. The original worktree location below is also historical.

Implementation worktree: `/work/dfm/HRM-Text-mxfp8-opt`, branch
`experiment/mxfp8-optimization-20261120`, based on `75ede15` from the
[completed Mini comparison](mini-precision-experiment.md). Production code and
training configuration are not promoted by this experiment.

**Implementation location superseded (2026-11-21):** the original worktree
above remains historical evidence. Current qualification and incremental
implementation live in `/work/dfm/HRM-Text-mxfp8-next`, branch
`experiment/mxfp8-incremental-20261120`. Reporting/observation commits do not
change the sealed model runtime or promote changes into production.

The requested arms are BF16, current MXFP8, optimized projections, added MXFP8
head, and their combination. Native MXFP8 attention is unsupported for the
installed backend's packed `thd` layout: the TE attention selector explicitly
disables it. Retain the existing BF16 PrefixLM attention; do not report a
BF16 fallback as an MXFP8 attention result. Source/hash evidence is in
`logs/analysis/mxfp8-optimization-20261120/attention-capability.json`.

Projection optimization uses native deterministic MXFP8 autograd instead of
retaining the outer wrapper's output and detached input/weight leaves. TE
quantized weights are cached within an optimizer update and discarded on
step boundaries, parameter replacement/version/storage changes, and restart.
Activation and gradient quantization remain per invocation. Chunked output
heads compute CE in FP32 and recompute bounded logits in backward; alignment
padding does not contribute to loss or metrics. Both changes are opt-in.

## Verified native XXL-wide source

Latest complete candidate selected by native cursor metadata, checked storage
extents, and stored optimizer counters is
`checkpoints/dfm14/XXL-wide-from-dfm13-step870000`, tag `step_1150000`.
Its architecture is hidden size2560,20heads,32layers (not standard XXL).
There are131 model entries and130 optimizer parameters with complete moments
and EMA. Optimizer counters are1126436 and1150000: unequal per-parameter
counters do not by themselves invalidate a checkpoint. The maximum verifies
the global optimizer step. All eight native shards subsequently passed
finite-tensor inspection and SHA256 hashing; optimizer floating tensors are
FP32. Receipts: `wide-selection.json` and `wide-tensors.json` in the campaign
analysis directory.

Preserve `lr_auto=true`, automatic module LR ratios, original
`training_total_steps=1391204`, global batch262144, GAS4, local8192tokens,
H2/L3 recurrence, BP8 and original schedule position. Use only an execution
stop at1150020. The exact epoch3 row cursor218578133 and batch cursor1120000
were used to freeze80microbatches across8ranks, with complete disjoint source
row coverage and verified tensor serialization. Frozen manifest:
`data/experiments/mxfp8-optimization-20261120/wide-frozen/manifest.json`.

B independently retains the completed Mini experiment's constant saved-LR
policy and fixed module ratios, original native step1538766,100frozen updates
and64-pack fixed validation set. Never apply B's LR override to XXL-wide.

## Qualification status

Bounded XXS projection-only, head-only and combined native GEMM smokes pass
exact disk restart, shared recurrent-gradient accumulation, FP32 master/
optimizer/EMA checks and truncated recurrence. CPU tests cover aligned,
unaligned, empty and masked chunked losses, gradient parity, cache invalidation,
configuration policy and exact mid-epoch accumulation replay. The37-test
precision/control regression selection passed; additional accumulation tests
also passed. Full-size continuation configs have been prepared with
`ready_to_launch=false` pending compiled/distributed/head qualification.

The20-update XXS comparison is in progress. Historical harness failures are
retained: an ownership check initially counted the smoke process itself, and
JSON serialization lacked handling of TE recipe enums. Both were corrected.
Earlier diagnostic snapshots retained optimizer copies on GPU; the corrected
measurement harness keeps them on CPU to avoid polluting primary memory peaks.
Co-located XXS timing is not an isolated throughput claim. Full-size runs must
use separate compiler caches, scheduler-managed reservation, the original
pause-budget origin1795180407.8831897 and previously consumed recovery count2.
No production hold or full-size launch has occurred during preparation.

## Completed XXS and compiled qualification

All five supported XXS arms completed20updates, exact restart, probes at
0/1/10/20 and three repeated timing windows. Authoritative receipts are under
`xxs20-r3/`. Current MXFP8 and optimized projection losses match exactly across
all20updates; head-only and combined losses likewise match. An independent
comparison verifies all26 first-update parameter gradients exactly against
the previous current-MXFP8 smoke on identical27-tensor initialization.

Optimized projections reduce primary allocated peak from242388992 to208738304
bytes and initial observed saved-autograd peak from119900436 to61901076bytes.
Combined allocated peak is191047680bytes; BF16 is164517888bytes at this small
256-token vocabulary. Repeated timing ranges overlap, so no throughput gain is
accepted from co-tenancy. Native quantizer instrumentation observes96 activation,
96 weight and96 gradient quantizations in current MXFP8 versus96/24/96 for
optimized projections. Combined adds8 activation invocations (including head
recomputation), one physical cached weight and4 gradient invocations.

Eight-rank compiled combined-head restart passes all131 native tensors and all
precision/RNG sidecars with both single-unit and transformer-block FSDP. Each
rank trace contains912 native MXFP8 GEMMs and only FP32 ReduceScatter kernels.
End-to-end bounded paired probes, repeated timing and allocator/operator
replays pass both fixed-LR and automatic-LR paths. A further GAS4 compiled
restart is being qualified before full-size reservation.48 CPU tests pass.

OKF validation still reports the pre-existing51441-byte
`request-shared-eval-scheduler.md` concept and pre-existing unresolved artifact
links; the newly added experiment page introduces no conformance error.

## Full-size campaign admission

GAS4 compiled transformer-block FSDP now passes exact restart for all131
native tensors and all8 precision/RNG sidecars. Each rank profile contains
3648 native MXFP8 GEMMs and39 FP32 ReduceScatter events. The earlier GAS4
fixture exposed a legacy `GAS=1` trainer guard; it was replaced by equality
with the frozen manifest's recorded accumulation count. The successful
receipt is `compiled-combined-block-gas4-r2/mxfp8/comparison.json`.

Implementation is committed as43518e6; a8cd183 additionally pins dataset
metadata in campaign seals. B and XXL-wide specs are sealed under
`logs/analysis/mxfp8-B-campaign-20261120/spec.json` and
`logs/analysis/mxfp8-wide-campaign-20261120/spec.json`. Independent cache
directories cover Inductor, Triton, CUDA, CuTe DSL and FA4 for each arm/stage.

The B controller has acquired its own hold and requested349000 from observed
348500, below the unchanged350000 production boundary. State is `wait_ready`;
no full-size trajectory is claimed complete. The immutable original deadline
origin and consumed recovery count remain unchanged. XXL-wide is prepared,
not launched. The original production scheduler claim is retained.

B reached349000 and offloaded with zero remaining owned GPU allocation. The
isolated SQLite campaign is running under the original exclusive parent
lease. BF16 completed all100 native continuation updates with finite telemetry
and FP32 optimizer/EMA, and sealed its selected checkpoints. Initial64-pack
validation is exactly1.078682200202548 in both arithmetic modes, matching the
prior Mini baseline. Diagnostics and other arms are still in progress.

B BF16 completed all100updates and all validation/probe/performance stages.
Fixed validation loss was1.078682200202548 initially and1.0779694765253807
at update100 (BF16/native agree). All8 full-size BF16 traces contain zero
MXFP8 GEMMs and3 FP32 ReduceScatter events each. Current MXFP8 also completed
100primary updates with finite loss; its diagnostics remain in progress.
These are short-run loss directions, not convergence evidence.

## Campaign interruption and production restoration

On2026-11-20 the B controller ended its first attempt during the current-MXFP8
update1 probe: GPU inventory observed an exiting CUDA PID as a zombie and
propagated that process-identity exception. All24 rank/comparison JSON files
for the probe existed, but the worker had not completed its success receipt.
This is a supervisor exit race, not evidence of numerical or kernel failure.

Supersedes the earlier in-progress state: the campaign is stopped. BF16 has
all100updates and required diagnostics; current MXFP8 has100primary updates
but incomplete diagnostics. Optimized projections, head and combined B arms
were not run. XXL-wide was not launched. Its previously sealed spec is now
marked not ready because the supervisor fix requires resealing and the shared
recovery allowance remains2/2. The original deadline has not been reset.

The controller drained only campaign processes, removed its holds, restored
the original production ranks in place, and verified optimizer step349005.
Receipt: `logs/analysis/mxfp8-B-campaign-20261120/restoration.json`.
Production identities are unchanged. Published partial results are under
`logs/analysis/mxfp8-B-campaign-20261120/reports/attempt_001/`; that report
intentionally includes only fully qualified BF16, with `primary_complete=false`.
No optimization is accepted or promoted from these incomplete B results.

The supervisor fix discards a GPU-inventory entry only after confirming it
is zombie or absent. Live process identity/ownership failures still propagate;
unknown inaccessible processes are not adopted. CPU regression tests exercise
exit, disappearance, live PID mismatch and inaccessible ownership. Any new
B attempt needs explicit authorization to extend the consumed recovery
allowance; checkpoint/data preparation and the original deadline remain valid.

Post-fix supervisor/restoration CPU regression:11passed in79.45seconds.
Production subsequently advanced to349400 with its original identities.

## Authorized completion at364000

On2026-11-20 the user explicitly authorized suspending production at364000,
finishing all experiments, then resuming and reporting. This supersedes the
permission blocker above for one new managed completion attempt. The existing
deadline1795266807.8831897 and consumed automatic recovery count2 are retained.
At observed363660, the campaign-owned hold and364000 request were registered
below the unchanged393732 scheduler boundary. Production keeps its existing
`ouro-dfm11-epoch_1-train` claim.

The combined campaign is prepared under
`logs/analysis/mxfp8-completion-364k-20261120/`. One supervisor owns restoration
and a normalized SQLite sub-plan runs B then XXL-wide under the same pause.
Both model workloads retain separate outputs, matched data/state and independent
compiler caches. All five B arms are replayed for a complete matched report.
XXL-wide retains its native1150000 checkpoint, automatic LR schedule and GAS4.
No additional production supervisor or CUDA fault test is introduced.

Completion campaign731943d passed12controller CPU tests and reached exactly364000, generation9. Offload verified zero remaining owned GPU allocation; the nested SQLite plan has started B BF16. Original scheduler claim and production identities remain retained.

## XXL-wide GAS follow-up preparation

The user prioritizes end-to-end speed without significant quality loss and
limits GAS reduction targets to XL and XXL-wide, measured first on XXL-wide.
Smaller sizes are correctness fixtures only. Keep the sealed current campaign
at GAS4; lower-GAS candidates are independent follow-up configurations.

`/work/dfm/HRM-Text-mxfp8-next` contains opt-in MLP recomputation and BF16
moment-storage candidates, with FP32 masters, moment-update arithmetic, EMA
and gradient accumulation. Neither candidate is GPU-qualified or promoted.
Seven focused CPU tests pass, including exact optimizer restart and shared
recurrent/injection gradient parity under MLP recomputation.

`data/experiments/mxfp8-incremental-20261120/regroup-audit.json` verifies
GAS2/local16384 and GAS1/local32768 preserve all15517 complete sequences,
positions, supervision masks, source rows and optimizer-update membership
from the20-update eight-rank GAS4/local8192 replay. Only padding is removed
when joining microbatches. Global batch remains262144.

Twelve draft configurations under
`logs/analysis/mxfp8-incremental-20261120/wide-gas-preparation/` cover BF16,
optimized projections and combined head at GAS4/2/1, plus MLP recomputation
for optimized projections. They retain the native1150000 checkpoint,
`lr_auto=true`, schedule1391204,20-update execution stop, H2/L3 and BP8.
All validate against PretrainConfig, but remain `ready_to_launch=false` until
selected candidates pass distributed qualification and scheduler admission.
Memory savings alone are not acceptance; compare full optimizer-update
throughput and numerical behavior with equal cache conditions.

Interim completion-campaign evidence (2026-11-20): B BF16, current MXFP8 and
optimized projections each have100updates plus all required diagnostics.
Eight-rank dispatch audit confirms1728 native MXFP8 GEMMs per profile rank
for both MXFP8 arms and FP32 ReduceScatter throughout; BF16 has no MXFP8
GEMMs. Receipt: completion campaign `B/attempts/001/native-dispatch-audit.json`.
`B/validated-arms-interim-assessment.json` retains timing, memory, fixed-set
validation and same-BF16-state numerical probes. At update100 the current
and optimized same-state gradient relative-L2 errors are0.329864 and0.329959,
with update errors0.096406 and0.096441; no nonfinite recurrent elements. These
compare arithmetic on the BF16 trajectory state, not trained-arm weight drift.
Head/combined and XXL-wide remain incomplete; no promotion or restoration
completion is claimed. Follow-up preparation commit84b7e2c passes23 CPU tests.

B head arm completed100updates and all diagnostics in the364K campaign.
Its two warm timing windows measure687025 and686412tokens/s, versus
893971/891681 for current MXFP8 and909428/909838 for optimized projections.
Thus the chunked MXFP8 head is about23% slower than current MXFP8 on B;
its memory reduction does not meet the speed-first acceptance criterion.
Final fixed-set native validation loss is1.085279 (initial1.088541), versus
1.084119 for optimized projections. Results establish short-run behavior
only. All eight rank timing receipts agree. Combined B has started;
XXL-wide performance remains unmeasured at this point.

All five B arms in the364K campaign have now completed100updates and their
validation/probe/performance stages. Combined B allocates66.852GiB peak and
measures789348tokens/s on primary updates11onward. Its two warm repeated
windows are763863 and700509tokens/s: appreciable variability, both slower
than current MXFP8. Final validation is1.079554 in BF16 arithmetic and
1.085481 native. Do not accept combined B for speed based on memory savings.
The scheduler has handed off to XXL-wide BF16 primary training; the original
production trainer remains offloaded at364000. Native kernel audit for the
combined B profile and all wide results remain pending at this point.

## XXL-wide accounting failure and managed restoration

Supersedes the inference that the first wide primary would immediately
qualify: BF16 completed20updates, but the checker correctly rejected its
input-token telemetry. `pretrain.py` logged only the final microbatch's
`global_batch_totlen`, while supervised tokens covered all four microbatches.
Update1 recorded64506 input tokens versus258846 in the frozen update, with
matching92121 supervised tokens. This undercounts primary throughput by
approximately four; do not use uncorrected wide token/s. Native replay and
optimizer-update counts are not shown wrong by this logging defect.

Current MXFP8 then failed with CUDA OOM at GAS4: GPU capacity178.39GiB,
approximately173.26GiB PyTorch allocation plus allocator/driver overhead.
Optimized projections fit, completed20updates, and peaked139.12GiB allocated;
its qualification encounters the same token-accounting bug. BF16 peak is
147.36GiB. These are feasibility observations, not complete wide qualification.

The isolated follow-up code sums input counts across all microbatches, keeping
resume cursors separate, with GAS4 rejection/replay regression coverage. It
also fixes composite-worker terminal handling: an all-failed final workload
must publish parent completion rather than repeatedly restarting the scheduler
and stranding production. Six focused worker/replay tests pass.

At1795205108 the campaign supervisor alone was terminated intentionally; its
existing live launcher entered the already-qualified restoration path using
the preserved recovery budget. No production process was signalled. Receipt:
completion campaign `manual-restoration-reason.json`. State entered `restore`;
the generic controller error says helper recovery attempts exhausted, while
the receipt records the deliberate accounting-fix reason. Verify actual
original-rank progress before claiming restoration. Corrected full-size
qualification and lower-GAS experiments remain outstanding.

Restoration is now verified: `restoration.json` records364010 and all10
original process identities validated while the native training log advanced
to364100. The original scheduler/production training is running again.
All five B native-dispatch audits pass on all eight ranks, including combined
head GEMMs and FP32 ReduceScatter. Wide qualification remains incomplete.

The follow-up selective-MLP-recomputation XXS smoke completed20updates and
exact model/optimizer restart with unchanged production owners, under the
1GiB cap. Receipt: `logs/analysis/mxfp8-incremental-20261120/xxs-recompute/`.
Compiled eight-rank GAS4 telemetry/restart qualification is now running as
a bounded ordinary training smoke, not a CUDA offload/fault test. The harness
checks each actual trainer row against the complete frozen accumulated token
count, including resumed updates, before full-size re-admission.

## Corrected wide and GAS campaign preparation

Both compiled eight-rank native restart checks now pass exact equality for
all131 native tensors and all eight precision/RNG sidecars: GAS4 combined
head with corrected token accounting, and GAS2 optimized projections with
selective MLP recomputation. Dispatch audits show3648 and2016 native MXFP8
GEMMs respectively per rank, with39 FP32 ReduceScatter events. All66 CPU
precision/control/replay/optimizer regression tests pass in88.64seconds.
TE sidecar CPU comparison requires the pinned CUDA/CUDNN library environment
even with `CUDA_VISIBLE_DEVICES=''`; the initial missing-cuDNN comparison
command was rerun successfully with that environment.

A new draft is prepared under
`logs/analysis/mxfp8-wide-gas-completion-20261120/`: the original five GAS4
arms, optimized MLP recomputation at GAS4, optimized GAS2 without
recomputation, and optimized MLP recomputation at GAS2/GAS1. All preserve
the native checkpoint, automatic LR, schedule, global batch and exact frozen
per-update examples. Feasibility failures remain explicit outcomes.

All corrected wide arms will use expandable allocator segments equally;
this retries the near-capacity current-MXFP8 failure without conflating its
earlier default-allocator OOM with a hard capacity conclusion. A bounded
allocator XXS check is pending before sealing. Original pause-budget origin
1795180407.8831897 and recovery count2 remain unchanged. No GPU reservation
is created by the draft; production remains running during preparation.

The common expandable-allocator XXS check passed20updates and exact restart.
Corrected campaign47a09d8 is sealed with1343 immutable files under
`logs/analysis/mxfp8-wide-gas-completion-20261120/`. Launcher2064174 passed
input preflight and requested367000 through the existing scheduler-managed
production lease; controller state is `wait_ready`, without errors. Original
deadline1795266807.8831897 and consumed recovery count2 are retained.
Nine arms cover the five original arithmetic configurations plus optimized
MLP recomputation at GAS4, optimized GAS2, and MLP recomputation at GAS2/GAS1.
All use equal expandable-segment allocation and independent compiler caches.
Do not edit its sealed runtime code while this campaign is active.

## Legacy optimizer metadata correction after367K handoff

The367000 offload reached generation10, but full-size loading failed before
any new update: DCP's planner raised `TypeError: cannot pickle code objects`.
The new optional `moment_dtype` optimizer-group field was requested from
legacy metadata that contains no such key. New-to-new compiled restart tests
had not exercised this compatibility boundary.

The campaign supervisor alone was deliberately terminated to use its live
launcher's managed restoration path, preventing repeated per-arm load failures.
Production restoration is verified at367010 and subsequent live step367425,
with all10 original process identities intact. Receipt lives in the wide-GAS
campaign's `restoration.json`; its `manual-restoration-reason.json` preserves
the actual cause behind the generic recovery-exhaustion controller message.

The fix preserves the legacy optimizer-group format when no moment policy is
explicitly selected, and excludes only the absent optional policy key from
DCP load requests while retaining the configured storage policy. A CPU native
DCP test loads the same legacy checkpoint into default FP32 and opt-in BF16
moment optimizers, checking model, moments and FP32 EMA. Eleven focused tests
pass. A bounded eight-rank resume from the actual pre-change compiled GAS4
checkpoint is running; the next sealer requires its exact-state receipt and
the refreshed full CPU regression suite before admission.

The actual pre-change compiled GAS4 checkpoint now resumes successfully with
exact equality for all131 native tensors and all8 precision/RNG sidecars,
under the expandable allocator. Complete4096-token GAS4 telemetry is verified
for resumed updates3/4. Receipt:
`mxfp8-incremental-20261120/legacy-native-gas4-resume/result.json`.
The first full-suite legacy test picked up the production checkout's cached
`pretrain` module from scheduler tests; explicit worktree module loading fixed
test isolation. The refreshed full suite passes67tests in89.79seconds.
The replacement draft is `mxfp8-wide-gas-completion-20261120-r2`; sealing now
requires both the real legacy-native proof and refreshed regression receipt.

Replacement campaigna2a4c7b is sealed with1345 immutable files. Launcher
2080579 passed preflight and requested369000; state is `wait_ready`, with no
error. Monitor `/var/tmp/mxfp8_wide_gas_r2_status.py`. The failed367K campaign
is terminal and restored; only this replacement controller owns the pending
experiment hold. Runtime code is sealed again and must remain unchanged
while the replacement is active.

The replacement reached369000/generation11 and entered its isolated BF16
primary after verified offload. First XXL-wide update1150001 records258846
input tokens and92121 supervised tokens, exactly matching the frozen GAS4
update; loss0.8621722459793091 matches the earlier BF16 first update. Thus
the legacy native load and accumulated-token fixes are exercised on the actual
wide model. Full20-update qualification and all remaining arms are still
pending; do not infer completion from this first-update check.

### Corrected wide baseline and current-MXFP8 feasibility

The 369K campaign `mxfp8-wide-gas-completion-20261120-r2` qualified
BF16 with all20 updates, four numerical probes and performance replay.
Primary updates11–20 reached approximately89145 input tokens/s, with
147.26GiB peak allocated memory and final loss0.95398438. These corrected
whole-update counts supersede the earlier last-microbatch throughput figures.
Current MXFP8 failed before qualifying20 updates even with the common
`expandable_segments:True` allocator: a4GiB allocation encountered3.11GiB
free, with172.76GiB PyTorch-allocated on a178.39GiB GPU. This is feasibility
evidence, not a completed timing comparison. The controller proceeded to
optimized projections in attempt2; original production remains cooperatively
offloaded pending completion/restoration.

Optimized projections completed20 corrected XXL-wide primary updates in
attempt2: primary throughput55227 tokens/s including cold startup and106291
tokens/s for updates11–20, versus BF1652347/89145 respectively. Peak allocated
memory was138.77GiB versus147.26GiB; neither primary logged nonfinite state.
This approximately19% warm-primary gain remains provisional pending repeated
timing and numerical qualification. BF16 replay warm windows measured87884
and90026 tokens/s.

The corrected BF16 dispatch audit passed on all eight ranks: zero native
MXFP8 kernels and195 FP32 ReduceScatter kernels per profiled rank. Receipt:
`mxfp8-wide-gas-completion-20261120-r2/native-dispatch-audit.json`.

The corrected optimized-projection initialization probe completed on all
eight ranks. Its aggregated same-state gradient relative L2 was0.268839,
update relative L2 was0.152637, output KL0.00159585 and top-token agreement
0.990168; recorded recurrent outputs contained no nonfinite values. These
are short-run arithmetic differences, not proof of unchanged quality. Rank0
quantization counts were512 activation/128 weight/512 gradient conversions,
confirming step-local weight reuse with fresh invocation operands. Bounded
rank0 retained-storage peak was56.829GiB versus BF1662.437GiB; optimized
roles included44.459GiB activations,5.789GiB quantized layouts,0.213GiB scales
and6.367GiB parameters. These probe storage figures are not whole-training
allocator peaks. The update1 probe is now running.

At update10, the optimized-wide same-state probe reported KL0.00120769,
top-token agreement0.990896 and update relative L2 error0.129147. The actual
trained-trajectory comparison had KL0.00246434, agreement0.989439 and update
relative L2 error0.300429. The difference between these comparisons matters:
small immediate quantization error does not establish unchanged optimization
trajectory. All24 update10 probe artifacts completed; update20 followed.

All optimized-wide probes0/1/10/20 completed24 artifacts each. At update20,
same-state KL was0.00120843 and update relative L2 error0.129446; trained
trajectory KL grew to0.00407629, gradient relative L2 error0.628689 and update
relative L2 error0.380395, with top-token agreement0.986769. This observed
trajectory drift prevents claiming unchanged quality from output agreement
alone. Performance replay followed; full qualification still awaited timing.

Optimized projections now have `validated_20_steps` status in attempt2. Warm
repeated windows measured105057/106445 input tokens/s versus BF1687884/90026,
an approximately18–20% matched-window gain exceeding observed within-arm
window spread. The allocator peak was138.77GiB versus147.26GiB. Numerical
trajectory drift above remains a qualification limitation; this is speed
evidence, not long-run quality acceptance or production promotion. The
head-only primary run started next. Native trace audit remains pending and
will run outside timed stages.

### Head-only stall and bounded handoff

The corrected wide head-only primary made no optimizer-update progress for
over five minutes. GPU0 was idle with rank0 waiting and unchanged user CPU,
while seven other ranks remained GPU-busy; all GPUs held approximately
178.1–178.2GiB (MiB display182329–182453) near capacity. No OOM exception
was logged, so this is a high-memory distributed stall, not a proven OOM.
Read-only stack inspection failed because ptrace was unavailable. After
recording identity/start-tick/boot-ID checks and diagnostic evidence in
`mxfp8-wide-gas-completion-20261120-r2/head-stall-intervention.json`, only
the owned experiment torchrun process group2143501 received SIGTERM. All
eight experimental rank PIDs were verified gone. The controller recorded
the arm failed and launched combined primary in attempt3 without touching
production processes or consuming another helper recovery. Head-only has
no qualified20-update result; do not assign it throughput or quality values.

The corrected optimized-projection native-dispatch audit passed on all eight
ranks:18432 native MXFP8 GEMMs and195 FP32 ReduceScatter kernels per profiled
rank. Receipt is the campaign-root `native-dispatch-audit.json`.

Combined projections+head completed20 primary updates in attempt3:58338
tokens/s all-step,102500 for updates11–20,139.58GiB peak allocated and final
loss0.95711315. Compared with optimized projections alone, this preliminary
measurement is slower and slightly higher-memory. Its initialization
same-state KL was0.00236910 versus optimized0.00159585, and top-token
agreement0.985798 versus0.990168. All initialization probe passes completed;
remaining probes/repeated timing are required before final assessment.

Combined has now qualified20 updates plus all four probes and performance
replay. Warm windows were99837/103074 tokens/s, both below projections-only
105057/106445, with139.58GiB peak allocation versus138.77GiB. This favors
retaining BF16 output-head arithmetic on wide for the measured speed goal.
Final combined same-state KL was0.00186093; trained-trajectory KL0.00435675,
top-token agreement0.986404 and update relative L2 error0.354210. These mixed
numerical differences do not establish a quality improvement. The controller
next started `optimized_mlp_gas4` to measure recomputation overhead before
the global-batch-equivalent GAS2/GAS1 arms. Combined native audit is pending.

### Selective MLP recomputation at original GAS4

`optimized_mlp_gas4` completed20 primary updates with107.23GiB peak allocated
memory versus optimized projections138.77GiB, saving31.54GiB. Primary
throughput was53381 tokens/s including cold startup and82527 for updates11–20
versus55227/106291 without recomputation. Thus the warm-primary overhead
is approximately22.4%; memory savings alone do not meet the user's overall
speed objective. Lower-GAS measurements must show a sufficient net benefit.
Final primary loss was0.95619321. All numerical probes and repeated windows
remain required before full qualification.

Combined native dispatch passed on all eight ranks, with18576–18612 native
MXFP8 GEMMs (rank-dependent head chunks) and195 FP32 ReduceScatter kernels
per profile. Selective-recompute initialization output KL0.00159585 and
agreement0.990168 matched projections-only, while bounded rank0 retained
storage peak fell from56.829GiB to35.368GiB. Its optimizer-update relative
L2 error was0.152433 versus projections-only0.152637. The trajectory pass
remained active; these probe values do not replace repeated speed checks.

The recompute initialization probe completed all24 artifacts. Rank0 recorded
768 activation/289 weight/512 gradient quantizations versus projections-only
512/128/512. Thus recomputation incurs additional conversion work as well as
GEMMs; the measured counts do not by themselves identify each cache miss's
cause. The cache key intentionally includes generation, storage pointer,
version, shape/stride, dtype/device and grad mode for correctness. No live
cache policy was changed. Recorded recurrent outputs contained no nonfinites.

The GAS4 recomputation arm now has `validated_20_steps` status: all96 probe
artifacts and repeated timings completed. Warm windows83685/81931 tokens/s
confirm a20–23% slowdown relative to projections-only105057/106445. All four
same-state output KL/agreement pairs matched projections-only; final actual
trajectory KL was0.00479427 and update relative L2 error0.389056. GAS2
without recomputation launched next in attempt3. The retained global batch
and schedule remain unchanged; only per-rank microbatch grouping changes.

GAS2 without recomputation failed with CUDA OOM before a qualified update:
rank6 needed80MiB with7.94MiB free,175.83GiB PyTorch-allocated and243.98MiB
reserved-but-unallocated on178.39GiB hardware. This is a feasibility failure,
not a20-update throughput result. The managed controller advanced to
`optimized_mlp_gas2` in attempt4.

GAS2 with selective recomputation also failed before qualifying an update:
its compiled forward requested the full BF16 logits tensor of shape
(16384,262144),8GiB, with7.37GiB free and168.31GiB PyTorch-allocated. The
trace identifies logits materialization rather than a generic core OOM.
GAS1 with recomputation failed earlier inside `F.silu(gate) * up`, requesting
432MiB with339.94MiB free and175.63GiB allocated. The campaign entered
managed restoration after all nine arms reached terminal outcomes.

A targeted follow-up is warranted for GAS2: existing `arch.head_chunk_size`
can bound logits while retaining BF16 head GEMMs (independent of
`precision_output_head`). This has not yet been measured in combination
with the wider microbatch. Prepare/qualify it before another scheduler
reservation; let the current production restoration finish first. GAS1's
pre-head core OOM is not addressed by this proposed head-only change.

The nine-arm campaign restored production at369005; all10 original process
identities were verified, followed by live progress to369205. Its report is
under `mxfp8-wide-gas-completion-20261120-r2/reports/attempt_001`.

The targeted follow-up draft is `mxfp8-wide-chunked-head-20261120`, with
`chunked_bf16_head_gas4` and `chunked_bf16_head_mlp_gas2`. Both retain BF16
head GEMMs with1024-row chunks and FP32 CE, optimized MXFP8 projections,
FP32 persistent state, the same native wide checkpoint, global batch and
schedule. Sealed BF16 trajectory receipts are reused for probes. The
original deadline/budget origin remains unchanged. It is not ready to
reserve GPUs until CPU,20-update bounded XXS and compiled eight-rank
save/resume qualification passes. Harness flags now independently select
head chunk size without enabling MXFP8 head arithmetic.

Both bounded chunked-BF16-head XXS checks passed20 updates with exact restart,
with and without MLP recomputation. Native head quantization remained off;
production GPU owners were unchanged. CPU head/masking/incremental tests
also passed. Receipts are in `mxfp8-chunked-bf16-20261120`; compiled eight-rank
GAS4/GAS2 qualification is still required before sealing the follow-up.

The completed nine-arm artifact audit confirms full primary/probe/timing/
profile/native-dispatch coverage for all four successful arms, with only
the five explicitly failed arms incomplete. Recompute dispatch had21504
native MXFP8 GEMMs and195 FP32 ReduceScatter kernels per rank. Production
was subsequently observed at369940.

The targeted two-arm follow-up passed all qualification:21 CPU tests, two
20-update XXS exact restarts, and compiled GAS4/GAS2 eight-rank native
save/resume comparisons (131 tensors and eight sidecars each) plus native
MXFP8/FP32-reduction dispatch audits. Production remained running through
these bounded checks (observed370795 afterward). Preparation commit
`ba2edd3` adds independent BF16-head chunk selection to qualification
harnesses and seals external BF16 trajectory references.

`mxfp8-wide-chunked-head-20261120` is sealed and detached launcher2185790
is verifying files before requesting its scheduler-managed boundary.
Monitor `/var/tmp/mxfp8_wide_chunked_status.py`. Original budget origin
1795180407.8831897 and two previously consumed helper recoveries are retained.

The follow-up preflight verified1250 sealed files and requested372000,
entering `wait_ready` with no error/restoration blocker. The original
393732 production schedule boundary and scheduler claim are retained.
Runtime is sealed again; do not edit it while this follow-up is active.

The follow-up reached372000/generation12, completed the native boundary
checkpoint and cooperatively offloaded the original ranks. Scheduler attempt1
then started `chunked_bf16_head_gas4`; controller phase is `run` without
error or restoration blocker. This two-arm follow-up is the final targeted
comparison before restoring production again.

The chunked-BF16-head GAS4 primary completed20 updates:54994 tokens/s
all-step,101512 for updates11–20,137.79GiB peak allocated and final
loss0.95590252. Compared with original optimized projections106291 tokens/s
and138.77GiB, this is a small memory saving with a preliminary speed cost.
Its potential value is avoiding GAS2's full-logits allocation. Numerical
probes began using the previously sealed BF16 reference trajectories.

The chunked-BF16-head initialization probe completed all24 artifacts.
Same-state output KL0.00159585 and agreement0.990168 matched original
optimized projections; update relative L2 error0.152535 versus0.152637
was nearly unchanged. The update1 probe is live. This isolates chunking
from the extra arithmetic error observed when quantizing the head itself.

Consolidated full-size CSV/JSON and speed/memory PNG/SVG artifacts are being
prepared under `mxfp8-final-report-20261121`. Reporter commit `4bdc291` reads
qualified trajectories and two warm windows directly, retaining failed and
pending outcomes as unmeasured rows. Initial output matched all nine
qualified B/wide results and was visually inspected. It must be regenerated
after the two active follow-up arms finish; current artifacts are interim.

Chunked BF16-head GAS4 is fully qualified:20 updates, all four numerical
probes and repeated timing/profile replays. Warm windows98607/100048 tokens/s
are approximately6% below unchunked optimized105057/106445. All four
same-state output KL/agreement pairs match the unchunked arm. Final
trajectory KL0.00396388 and update relative L2 error0.346983 remain
short-run measurements. The controller started the final
`chunked_bf16_head_mlp_gas2` primary next. Native dispatch audit is pending
until the primary timing interval has ended.

The B-only artifact-coverage audit was rerun: no missing primary, probe,
fixed-validation, timing/profile or dispatch evidence for all five100-update
arms. Its restoration receipt is in the parent composite campaign root.

GAS2 with chunked BF16 head and MLP recomputation fits, reaching172.44GiB
peak allocated memory, but the initial updates take45–48seconds each.
Most recorded time is in the forward interval. Compiler-cache artifacts
were unchanged across those updates; host available memory was2.7TB with
no swap. Several rank threads waited in `os_acquire_rwlock_write` while
GPU activity was low. This is driver-wait evidence, not yet proof of the
allocation mechanism; the disposable trace must distinguish the cause.

The sealed supervisor ignores `optimizer_step` events from performance
replay stdout, although the replay emits one after each completed globally
synchronized timing update. Short earlier replays hid this accounting gap.
Standalone observer PID2203428, code commit
`c53e184`, which translates only unique rank-zero events from the validated
live owned performance process into `diagnostic_batch` records in
`observed-timing-progress.log`. This does not change workers, seals, holds,
stall thresholds or the original deadline; no completion means no progress
record. Parser checks reject malformed/nonzero-rank events. It exits when
the controller leaves execution for restoration.

The final GAS2 primary completed all20 updates with no nonfinite state:
5600 tokens/s all-step,5623 tokens/s for updates11–20,172.442GiB peak
allocated and175.686GiB peak reserved. Final training loss was0.95634592.
The slowdown persisted across warm updates, typically42–51seconds per
update; it is not merely cold compilation. This configuration fits but
does not meet the overall speed goal versus optimized GAS4 at106291
tokens/s. Numerical probes, repeated timing and profile-based attribution
remain pending; do not infer the precise driver/allocation cause yet.

The final XXS artifact audit verified all five20-update arms, exact restart,
probes0/1/10/20,60 timing updates each and unchanged production ownership.
Native MXFP8 kernels were present for all MXFP8 arms; projection and head
paired losses were exact in the original XXS comparison. Receipt:
`mxfp8-final-report-20261121/xxs-artifact-coverage.json`. XXS timings remain
co-tenancy evidence, not isolated speed acceptance.

The chunked-BF16-head GAS4 dispatch audit passed all eight ranks:18432
native MXFP8 projection GEMMs and195 FP32 ReduceScatter kernels each.
The final GAS2 initialization probe completed all24 artifacts; its
same-state KL0.00159585 and top-token agreement0.990168 match earlier
projections-only probes. Update1 then started.

The final GAS2 update1 probe completed all24 artifacts with zero nonfinite
recurrent outputs across eight ranks. Same-state output KL0.00139455,
update relative L2 error0.139698; trajectory KL0.00131033, update relative
L2 error0.167498. The controller handed off to update10 (worker2212352,
eight live ranks verified); update20 and repeated timing remain pending.

All four final GAS2 probes now have24 artifacts each and zero nonfinite
recurrent outputs. Update10 trajectory KL0.00256903/update relative L2
0.310971; update20 same-state KL0.00120843/update relative L2 0.129754,
trajectory KL0.00440447/agreement0.988832/update relative L2 0.365369.
The final performance replay started with eight live ranks (worker2217646).
The consolidated report was refreshed to ten qualified full-size arms; GAS2
remains pending until timing/profile completion and native dispatch audit.

Timing observation fix (2026-11-21): distributed stdout concatenated all
eight complete optimizer-step JSON objects on one line, so the original
line-wise observer missed genuine progress. Commit `d5de04a` decodes complete
concatenated objects and rejects malformed/nonzero-rank/bool fields. Only
the observer was restarted (PID2219347); sealed workers and deadline were
unchanged. Its first two unique timing completions were verified against
the live performance worker2217646.

### Optimized projection profile breakdown (2026-11-21)

The qualified wide GAS4 rank0 three-update trace has13.711s summed GPU
kernel durations: collectives51.22%, GEMMs19.20%, elementwise12.74%,
attention9.16%, casting/scaling3.70%, other/specialized optimizer3.98%.
Across eight ranks collective share ranges31.12–55.08%; rank0 collective
sums comprise5.447s AllGather,1.208s FP32 AllReduce and0.323s FP32
ReduceScatter. This is overlapping kernel time, including collective waiting,
not wall-time attribution or pure network transfer. Unprofiled warm update
means were2.471/2.439s. Optimizer work also appears under elementwise/other;
its dedicated kernel label alone understates it. B rank0 kernel shares are
GEMM28.74%, elementwise28.81%, attention19.41%, casting/scaling7.65%,
collectives6.11%, remaining9.27%. Sources: each optimized_projections arm's
`performance/rank_*/result.json` and raw operator traces. The next profiling
priority is exposed FSDP AllGather/waiting and launch gaps, not assuming all
collective duration is removable communication cost.

### Nsight follow-up completed 2026-11-21

Nsight Systems2026.5.1 captured the optimized wide GAS4 replay on all eight
ranks with CUDA/NVTX/NCCL/OSRT tracing; CPU perf sampling is unavailable.
Bounded two-rank ordinary tracing preserved production ownership;24 CPU
control/replay tests passed. Initial preflight refused the retired Ouro control
root before taking a hold. The corrected reservation used current T24, paused
at65000 and restored65005; live65500, all original identities, claim and100K
boundary were independently verified. Root:
`logs/analysis/mxfp8-nsight-wide-20261121-r2`; qualification is in
`logs/analysis/mxfp8-nsight-20261121-qualification`. Guard commit `10ef94c`
binds the production control root to the claimed scheduler job.

Collector startup omitted early boundaries on some ranks: only update3 is
fully bounded across all eight. Its approximately2.506s wall time comprises
84.2–86.6% noncollective GPU activity (including overlapping communication),
3.1–7.0% collective-only activity and7.7–10.8% no recorded GPU activity.
Thus the earlier51% summed collective-kernel share is not exposed wall time.
Three-update before/capture/after means were2.374/2.784/2.643s; capture was
5–17% slower than the adjacent short windows. These are preliminary observations,
not a removable-time or distributed critical-path proof. `nsight-summary.json`,
`nsight-overlap.png/.svg`, per-rank SQLite/NSYS reports and
`resume-verification.json` retain the evidence. A future longer capture should
warm collection itself before its measured NVTX ranges.
