---
type: Experiment
title: Single-state sandwich recurrent architecture
description: Single-state sandwich implementation, serving contract, and matched DFM11 experiment.
status: draft
last_updated: 2026-12-20
confidence: high
sources:
  - id: looped-part1
    resource: https://arxiv.org/abs/2610.23036
    title: 'Towards Looped Models Done Right, Part I: Topology, Input Injection, Recurrent-State Design'
---
# Single-state sandwich architecture

The user requested implementation and a queued experiment on 2026-11-15.
The selected variant is the paper's input-initialized, prelude-conditioned
single-state sandwich (`dense_middle_prelude_injection`), adapted to the
existing B-width comparison. Reference code: [ifm-ai/xllm-loop](https://github.com/ifm-ai/xllm-loop),
commit `755c7b3a91081fe0f83500eabd53bd2490b8b745`. This is an independent
implementation of the published equations using the repository's existing blocks.

## Architecture contract

Compute the prelude once, initialize the recurrent state to its output, then
inject that same prelude output before every core iteration. After the last
iteration, apply the coda and one final parameterless RMSNorm. No extra
normalization or detach is inserted between core iterations.

`state <- exp(-dt * exp(A_log)) * state + dt * W(prelude)`

Here `dt = softplus(dt_bias)`. W starts as identity; dt and A start at one.
All injection parameters train. Full backpropagation traverses all iterations.
The native implementation is `models/baselines/sandwich.py`, selected by
`arch/net@arch=sandwich`; the B preset supplies width1024 and8 heads.
The split is P3 / R6 repeated7 times / C3:12 resident blocks,48 block executions.
There are166723584 block parameters,1050624 injection parameters,
268435456 embedding and268435456 head parameters:704645120 total.

This matches the comparison's block-execution budget, not exact FLOPs or runtime:
seven injection projections add work. The paper uses a different P8/R12x8/C8
shape, GQA backbone, normalization/embedding/init details, optimizer, dataset,
sequence length and schedule. This experiment retains HRM-Text gated MHA,
parameterless norms, RoPE10000, LeCun initialization and scaled embeddings.
It is an architecture comparison, not a paper reproduction or claimed optimum.

## Serving and verification

Packed exports use `SandwichForCausalLM` with explicit depth fields and logical
layer count. The vLLM adapter allocates a distinct KV cache per logical block
execution while sharing core weights. It supports unquantized TP1/PP1 causal
or PrefixLM inference. Generic HF split-weight inference and MixedLM are not
implemented for this architecture and are rejected explicitly.

Serving uses the existing plugin wrapper, eager execution, disabled prefix
caching and disabled chunked prefill. This matches the established PrefixLM
serving contract. Full-size memory and throughput remain unmeasured; small
smokes do not establish their values.

Verification and scheduling receipts live in
`logs/diagnostics/sandwich-20261115/` and
`logs/scheduler/dfm11_architecture_comparison_20261110/sandwich-20261115/`.
Verification completed:

- 21 CPU regression tests passed: explicit unroll and full-gradient comparison,
  injection initialization, export validation, existing attention adapters and
  final-checkpoint accounting. Dependency deprecation warnings are pre-existing.
- Three small compiled CUDA optimizer updates passed with finite gradients
  throughout; peak allocated150898688 bytes.
- Actual vLLM cold-prefill plus cached generation for three simultaneous prompts,
  three tokens each: all nine greedy tokens match the FP32 native reference.
  With nontrivial injection weights, maximum absolute log-probability error was
  0.0034628 (BF16 serving; fixed tolerance0.04).
- Real pretrain/FSDP small-profile CUDA suspension: two offload/restore cycles,
  zero retained GPU memory while offloaded, exact final weights, optimizer/EMA
  and per-step metrics against uninterrupted training. This was a one-GPU
  functional test, not an eight-GPU capacity qualification.
- Whole-plan dry run:17632 new rows, no missing paths, no artifact collisions.
- Wiki validation retains the prior one oversized-page error and14 unresolved
  link warnings; no new wiki regressions.

The standalone serving smoke must use the scheduler's environment:
`VLLM_USE_FLASHINFER_SAMPLER=0 FLASHINFER_DISABLE_VERSION_CHECK=1`, plugin
PYTHONPATH, and `VLLM_WORKER_MULTIPROC_METHOD=spawn`. Without the sampler setting,
FlashInfer attempts a compiler-dependent JIT (and fails if nvcc is absent from
PATH). Production scheduler serving already sets these sampler flags.

## Experiment recipe and queue

Run ID: `sandwichB-dfm11-prefixlm-targetonly-epoch1`.
One DFM11 epoch, PrefixLM, target-only loss, seed0, batch262144, GAS1,
AdamATan2 LR3e-4,5000-step warmup then flat LR, LR-auto disabled, full BP.
The objective is the default chosen to compare with the strong Transformer
PrefixLM/target-only run. It uses the same sampled epoch and training recipe.

`scripts/schedule_dfm11_sandwich.py` prepares an append-only SQLite transaction
after the final Transformer MixedLM evaluation block. Existing queue order and
claimed definitions are preserved. New boundaries are50K,100K,150K,200K,250K,
300K,350K and epoch1, each with the complete existing evaluation block.
The393732 final-step estimate is rebound to the actual exhausted checkpoint
step by `finalize_transformer48_epoch.py`; no sampled data is truncated.
Consecutive boundaries retain the same trainer via CUDA offload/resume; the
existing recovery supervisor supports disk fallback. Paths, IDs, exports,
checkpoints and W&B logging are isolated from prior experiments.

Related: [objective ablations](../current-state/2026-11-14-dfm11-objective-ablation.md),
[queued MixedLM experiments](../current-state/2026-11-15-dfm11-mixedlm.md).

## Queued state verified on 2026-11-15

The transaction completed:17632 new rows (eight boundaries and their evaluation
blocks). Readback verified all141144 prior job definitions unchanged, all eight
new train markers pending, correct terminal dependencies, no barrier/teardown
gates, and no administrative lock. The first marker waits on the final
Transformer MixedLM block; later markers use this run's own preceding block.
The Transformer PrefixLM100K→150K training remained running.
`receipt.json`, `readback.json`, the SQLite backup and `additions.tsv` in the
schedule receipt directory record the actual installed plan. W&B project is
`DFM5`; the new run appears when training starts, not merely when queued.

Parameter comparison verified from actual configurations on 2026-11-15: ordinary
B has166723584 backbone and703594496 total trainable parameters; Sandwich B
has167774208 backbone and704645120 total. Both have268435456 embedding and
268435456 output-head parameters. The1050624 difference is entirely injection
(about0.1493% of B total); recurrence adds executions, not distinct block weights.

## Queue priority revised on 2026-11-15

The user superseded the earlier placement after MixedLM: complete all remaining
Transformer48 PrefixLM/target-only boundaries first (the100K→150K boundary
was already running), then the entire Sandwich B PrefixLM/target-only epoch.
After Sandwich, preserve the other runs' prior relative order: B causal
all-token/target-only rotation, Transformer48 causal/target-only, then the
B/Transformer MixedLM rotation. Evaluations remain between all boundaries.

The reorder updated only unclaimed pending training markers and their dependency
edges. Same-run boundaries retain in-memory CUDA resume; cross-model disk
handoff metadata now names the actual preceding unfinished run. Completed
predecessor epochs need no suspended-trainer handoff. Full graph validation and
changed-job path preflight passed. Readback verified the running trainer's
unchanged definition, the exact changed-row set, and no administrative lock.
Backup, old/new order and transaction receipts are in
`logs/scheduler/dfm11_architecture_comparison_20261110/reorder-prefix-sandwich-20261115/`.

### Subsequent insertion: Ouro after Sandwich (2026-11-15)

The user's next request supersedes the immediate post-Sandwich handoff described
above: the complete [fixed-loop Ouro experiment](ouro-fixed-loop.md) now runs
between Sandwich's final evaluation and B causal/target-only100K→150K.
Transformer PrefixLM retains first priority; the remaining relative order is
unchanged. The Ouro page contains the installed transaction/readback evidence.

## Proposed evolving cross-attention state (2026-11-26)

User requested a new Sandwich experiment after cross-attention training resumes:
initialize a token-aligned auxiliary state from embeddings, replace it with the
prelude output, then update it after each complete core iteration. Every block,
including prelude and coda, reads the current state through cross-attention,
similar to HRM's cross-state injection. This is a proposed experiment, not yet
implemented or queued; current production training must continue.

Recommended initial interpretation: hold the auxiliary state fixed within each
stage/core pass, take queries from the active stream and keys/values from that
snapshot, then replace the snapshot at stage boundaries. Preserve gradients
through updates. Replace the existing fixed-prelude diagonal injection for this
arm, keeping ordinary Transformer residual connections. A fixed-prelude
cross-attention control would separate the effect of attention from evolving
memory. Packed PrefixLM document boundaries and causal target visibility apply
to cross-attention as well; recurrent-depth KV caches need distinct identities.
Do not describe the state as a new independent H stack: it is a delayed snapshot
of the same stream unless a separate learned update is introduced.

Injection granularity verified2026-11-26: both local HRM-Text residual baseline
(`models/baselines/hrm_nocarry_bp_warmup.py`, recurrent block forward) and
[Sapient's original HRM reasoning module](https://github.com/sapientinc/HRM/blob/main/models/hrm/hrm_act_v1.py)
add the source once before iterating over the stack's Transformer layers.
Ordinary attention/MLP residual additions inside every layer are distinct from
recurrent-state injection. Local cross-state attention preserves that once-per-
stack placement; proposed every-layer Sandwich injection changes the granularity.


## Delayed-state experiment authorized (2026-11-26)

Supersedes the proposed every-block/evolving-source interpretation above. The
user settled on one cross-attention injection before each core pass and before
the coda, with a delayed source: loop1 receives embeddings, loop2 receives the
prelude output, loop3 receives loop1 output, and so on. Coda receives the final
loop output as its stream and the penultimate loop output as source. Prelude
has no injection; final normalization and head remain unchanged. Preserve all
gradients; no detach, independent H stack, or learned memory-update network.

Implementation is opt-in `sandwich_injection: delayed_cross_attention` in native
Sandwich, packed HF export and the vLLM Sandwich adapter. One shared cross-
attention module serves all core/coda injections, with independent KV cache slots
per invocation. Default diagonal Sandwich behavior remains unchanged.

Requested recipe matches the original B Sandwich: P3/R6x7/C3, width1024,
8 heads, 12 physical blocks/48 block executions, one DFM11 sampled epoch,
original262144-token vocabulary, PrefixLM/target-only, batch262144, GAS1,
full BP, AdamATan2 LR3e-4, warmup5000, flat remainder, LR-auto false, seed0,
BF16 forward/backward and FP32 training state. Cross-attention adds eight
attention executions; it is not a compute-matched comparison.

New identity: `sandwichB-delayed-cross-dfm11-prefixlm-targetonly-epoch1`.
Prepared append-only DFM scheduling script: `scripts/schedule_sandwich_delayed.py`.
The first boundary follows all1047 final GPU/wait/export rows of the current
DFM15-daen cross-attention three-epoch run in terminal mode. It does not wait
on CPU publication, does not change active claims and does not unpause
Transformer48. Boundaries50K through350K and epoch1 retain the full eval suite.

CPU correctness tests pass (nine): unchanged diagonal behavior, explicit delayed
unroll/full gradients, target causality, packed document isolation, distinct cache
slots, export contracts and native/serving cross-attention math parity. Actual GPU/serving parity and B-size capacity remain
pending. Mandatory first-launch wrapper `scripts/launch_qualified_sandwich.py`
runs tiny compiled updates, actual vLLM cached-decode parity and two full-size
B updates with W&B disabled before execing production. It refuses occupied GPUs;
failed qualification prevents production launch. No live trainer is suspended
for these tests. Qualification receipts are bound to config/code hashes.

Queue preparation/publication receipts live under
`logs/scheduler/dfm11_architecture_comparison_20261110/sandwich-delayed-20261126/`.
Only `published.json` establishes that insertion actually committed.

Queue publication/readback completed2026-11-26:17632 pending rows, eight training
markers,1047 final-cross-run GPU dependencies, no artifact collisions/path errors,
no administration lock. Active H3/L5 cross-attention200K claim preserved. The new
control root is registered for scheduler watchdog visibility. `published.json`
and `readback.json` confirm insertion. Nine CPU tests pass; actual GPU qualification
remains a mandatory first-launch gate. Parameter count708837376 versus704645120
for the diagonal baseline; shared injection has5242880 parameters.


### Second-priority update (2026-11-26)

The original predecessor described above is superseded: the user promoted
cross-Sandwich to second on DFM, immediately after the current sqrt-LR/full-BP18
cross run and its final GPU evaluations, before the original cross continuation
from155330. Both entry gates were atomically rewired in terminal mode; active
training was unchanged. Complete normalized DAG/artifact-isolation validation
and DB readback passed. Receipt:
`logs/repairs/sandwich-second-priority-20261126/verified.json`.
Recipe and first-launch GPU/serving qualification are unchanged.

## No-injection Sandwich24 topology sweep, December 15

The earlier diagonal injection remains the historical default. The opt-in
`sandwich_injection: none` path in [Sandwich](../../../models/baselines/sandwich.py)
has no injection module or parameters. It permits zero outer depths and retains
the final RMSNorm, with no extra normalization at shared-stack boundaries.
[Layouts A0 through A14](../../../scripts/sandwich24_layouts.py) are tuples
(prelude, middle, total passes, coda), all 12 physical and 24 logical blocks.
A0 is P3/M6×3/C3 without the historical S24 injection. A7 is P0/M12×2/C0.

The [SQLite plan](../../../logs/scheduler/s24-noinj-dfm11-50k/plan.tsv) runs
one arm on eight GPUs at a time after the Qwen 50K pair and its final depth
evaluation. [Preparation](../../../logs/training/s24-noinj-dfm11-50k/prepare.py)
uses the original S24 DFM11 PrefixLM target-only seed-0 recipe, 262144 input
tokens per update, GAS1, full BP, AdamATan2 and EMA. LR warms linearly to
3e-4 over 5000 steps and stays flat with LR-auto disabled. Stop at a regular
50000-step checkpoint with the full epoch schedule intact for continuation.
The detached [handoff](../../../logs/training/s24-noinj-dfm11-50k/handoff.sh)
waits on the predecessor and GPU release. Check runner.log in the plan folder
before considering a restart.

[Validation](../../../logs/training/s24-noinj-dfm11-50k/validation.py)
selects 300000 unique response offsets from the epoch tail, excluding the
maximum possible first 50K training prefix plus 10000 rows. This checks offset
overlap only. Each arm consumes 64 successive validation batches every 10K,
matched between arms at the same step. A longer continuation needs a fresh
holdout before reaching these tail rows. The [CPU tests](../../../tests/test_sandwich.py)
cover explicit unroll and gradient parity across all fifteen layouts. Plan
preflight, full-size meta construction, LR checks and sampled real batch mask
checks passed. GPU execution is pending. This training-only change does not
extend the historical vLLM export contract to no-injection layouts.

### Objective superseded before launch, December 15

The user switched A0–A14 to **causal attention with target-only loss**.
This supersedes the PrefixLM setting above for the new sweep only. All 15
jobs were pending with zero attempts. The [preflight](../../../logs/training/s24-noinj-dfm11-50k/causal.log)
checked that only arch.attn_type changed, recomposed the Hydra configs,
validated 24 logical blocks per arm and verified the command paths in SQLite.
The historical injected S24 used PrefixLM, so comparison against that run
changes both attention and injection.

### Dataset superseded before launch, December 15

A0–A14 now use [DFM15-decontaminated](../dfm15-plan/dfm15-decontaminated.md)
at `data/sampled_dfm15_decontaminated` with its original Gemma tokenizer.
No comparable verified DFM11-wide release was found. The [DFM11 post-training
subset](../dfm11-post-plan.md) uses different sampling and filtering criteria.
The original DFM11 handoff was retired with zero attempts and its plan stopped.
The [new plan](../../../logs/scheduler/s24-noinj-dfm15-decontaminated-50k/plan.tsv)
uses distinct run names and checkpoint roots, retaining causal target-only
training and the same topology, optimizer, 50K limit and flat LR after warmup.
The [handoff](../../../logs/training/s24-noinj-dfm15-decontaminated-50k/handoff.sh)
waits for the Qwen pair and final depth sweep.

[Validation split](../../../logs/training/s24-noinj-dfm15-decontaminated-50k/validation/split.json)
has 300000 distinct response offsets and 97050525 shifted input tokens. It
excludes offsets in the first 39824449 training rows plus a 10000-row margin.
The [checks](../../../logs/training/s24-noinj-dfm15-decontaminated-50k/prepare.py)
verify release receipts, removal interval digest, token and epoch array sizes.
[Loader checks](../../../logs/training/s24-noinj-dfm15-decontaminated-50k/data_check.log)
sample both training and validation. Historical S24 results also differ in
dataset, so they cannot isolate injection effects in this sweep.

### Queue precedence superseded, December 15 evening

The [DFM15-decontaminated handoff](../../../logs/training/s24-noinj-dfm15-decontaminated-50k/handoff.sh) now waits for the [adaptive Qwen continuation](../qwen35-dfm16-arms.md#adaptive-continuation-scheduled-december-15-evening), which itself follows the original Qwen pair and its final depth sweep. All fifteen Sandwich jobs retain their existing order and configs.

### Paper-inspired GQA sweep supersedes the gated MHA queue, December 15

The [active plan](../../../logs/scheduler/s24-gqa-dfm15-decontaminated-50k/plan.tsv)
orders A0, Transformer12, Transformer24, then A1 through A14. The earlier
DFM15 MHA handoff was stopped before any attempts. The [replacement](../../../logs/training/s24-gqa-dfm15-decontaminated-50k/handoff.sh)
retains the adaptive Qwen predecessor after the Qwen pair and depth sweeps.
Each run uses eight GPUs, 50K steps, the same native DFM15-decontaminated
sample and validation split, causal target-only objective, 5K warmup to
3e-4 and constant LR thereafter. No injection or learned recurrence gates.

All 17 models use width 1024, 16 query heads, four KV heads, head size 64,
no attention output gate, RoPE base 1M, pre-RMSNorm and SwiGLU width 2816.
This scales the [paper backbone](https://arxiv.org/html/2610.23036v1#A1)
to our width and retains our optimizer and corpus. [Attention](../../../models/layers.py)
keeps the previous gated behavior by default. Parameterless RMSNorm and
untied 262144-token input/output matrices give 672137216 total parameters
for the 12-block layouts and 807403520 for Transformer24. Both controls use
the native TransformerWrapper with independent blocks. Transformer12 matches
the parameter count. Transformer24 matches the 24 forward applications.

[Preparation](../../../logs/training/s24-gqa-dfm15-decontaminated-50k/prepare.py)
checks actual model shapes on meta. [CPU qualification](../../../logs/training/s24-gqa-dfm15-decontaminated-50k/check_cpu.py)
checks masked loss, gradients, causal visibility and packed isolation on
reduced shapes. [Reference tests](../../../tests/test_sandwich.py) compare
against causal SDPA with GQA. Thirty-two tests passed and three GPU tests
were skipped. GPU execution and HF export of this variant remain unqualified.

### Priority order supersedes the initial GQA sequence, December 15

All 17 runs were unclaimed when the [plan](../../../logs/scheduler/s24-gqa-dfm15-decontaminated-50k/plan.tsv)
and its predecessor dependencies changed. A0 → A1 → A6 compares a balanced
split with no prelude and no coda at fixed M6×3. A2 → A5 tests a single
outer layer on each side, then A3 → A4 fills in the near-balanced splits.
A7 → Transformer24 → Transformer12 gives whole-stack, compute-matched and
parameter-matched controls. A8–A14 follow these results so their allocations
can be revisited before launch. They vary core size and repetitions at fixed
24 applications. Scaling total compute at fixed core size is a separate study.
No automatic hold was introduced. The adaptive Qwen predecessor remains in place.

### Proposed compute scaling after the allocation sweep, December 15

Plan only. Keep the 17 scheduled jobs unchanged. Provisionally use A0
(P3/M6/C3), the symmetric reference. No new-run evidence favors it yet.
After the seven matched M6×3 runs, choose the split with the lowest 50K
supervised-token validation loss on the matched batches. Examine the 40K
ranking and exact accuracy for stability. Recheck close contenders on a
larger, common, disjoint validation set before committing the expensive runs.
Keep selection separate from final downstream test results.

Freeze the chosen P and C with P+C=6 and M=6. Only the number of passes R
changes, so logical depth is 6+6R. Each arm starts from scratch with the same
seed, initialization, token order, causal target-only objective and 50K recipe.
Keep all 12 physical blocks, full backpropagation, no injection, no attention
output gate and no extra inter-pass normalization. R=1 is the untied T12
computation because every physical block executes once. Verify matching
initialization, outputs and data before using T12 as its baseline. Reuse
the selected arm for R=3 and retain T24 as the untied 24-application control.

| Middle passes | Effective blocks | Block applications relative to R=3 | Priority |
|---:|---:|---:|---|
| 1 | 12 | 0.50× | Reuse T12 |
| 2 | 18 | 0.75× | Fill lower interval |
| 3 | 24 | 1.00× | Reuse selected arm |
| 4 | 30 | 1.25× | Fill upper interval |
| 5 | 36 | 1.50× | Fill upper interval |
| 7 | 48 | 2.00× | First new run |
| 11 | 72 | 3.00× | Deep extension |
| 15 | 96 | 4.00× | Deep extension |

Start with 48 to establish the 12/24/48 trend. Fill in 18, 30 and 36,
then reassess marginal gains and stability before 72 and 96. Six additional
runs would total 300000 updates at most, about 78.64B input-token slots.
Qualify memory and throughput at each new depth. If necessary use smaller
microbatches with accumulation or activation checkpointing while preserving
the effective global batch and data order. Record any such changes.

Report token-matched endpoint loss, exact accuracy, throughput, peak memory
and accelerator hours. Compare at matched cumulative measured compute using
saved checkpoints and a fixed validation sample where possible. Block ratios
exclude the fixed vocabulary head and other costs. Do not equate them to
end-to-end FLOPs. A depth sweep at inference on one checkpoint would answer
a different question. Check the selected split against at least one alternative
at 48 if claiming the best allocation transfers across depths.

### Single-GPU A0 on Mimir, December 16

The user moved A0 ahead of the DFM handoff to a single B200 on port 2576.
The isolated checkout is `/work/mimir/s24-a0`. The SQLite scheduler plan
is `logs/scheduler/s24-gqa-dfm15-decontaminated-50k` under that checkout.
The remote trainer permits the existing virtual packing option for Sandwich.
It runs eight 32768-token packs with gradient accumulation per update and
512 validation packs per check. This preserves the pack order and token budget
of eight ranks with one pack each and 64 validation batches per rank.
Floating-point reduction order can differ.

Reading the old Mimir token backing slowed substantially. We stopped that
rebuild and used an exact bounded cache from DFM15-decontaminated on DFM.
The [cache builder](../../../logs/training/s24-gqa-dfm15-decontaminated-50k/cache.py)
copies instructions and responses in epoch order without retokenizing.
The [assembler](../../../logs/training/s24-gqa-dfm15-decontaminated-50k/assemble.py)
rebases offsets and preserves lengths for the first 39834449 training rows
and all 300000 held-out rows. The cumulative shifted lengths exceed the
50K budget after 39824449 rows. The extra 10000 cover sampler lookahead.
All 41 chunk hashes and the first eight packed input, label and position
arrays for both splits matched. The metadata retains the parent epoch length
for the training schedule. **Before extending past 50K, restore the full
decontaminated epoch or extend this cache**. The parent epoch length alone
does not establish cache coverage.

The remote scheduler launched A0 and logged finite optimizer updates on the
B200. This supersedes the earlier single-queue order. The DFM scheduler now
has 16 pending jobs beginning with A1 after adaptive Qwen. Its original
17-job database is backed up as `before-single-a0.sqlite` in the plan
directory. Do not replay that database while A0 runs on Mimir. The remote
launcher is [start-cache.sh](../../../logs/training/s24-gqa-dfm15-decontaminated-50k/start-cache.sh).
Its [single-job generator](../../../logs/training/s24-gqa-dfm15-decontaminated-50k/single-cache.py)
is for initial publication only.

### All scheduled arms on minimir1, December 16

Supersedes the split placement above. **minimir1** is the single B200 on
SSH port 2576. A0 keeps its original scheduler. The other 16 jobs are in
`/work/mimir/s24-a0/logs/scheduler/s24-gqa-dfm15-decontaminated-50k-rest`.
The [handoff](../../../logs/training/s24-gqa-dfm15-decontaminated-50k/minimir-handoff.sh)
waits for A0 to be done and the GPU to be free. A1 through A14 and the two
controls retain the December 15 priority order. The
[generator](../../../logs/training/s24-gqa-dfm15-decontaminated-50k/minimir-plan.py)
uses the same 50K cache and eight virtual packs. The isolated trainer
`pretrain_minimir.py` also permits virtual packing for TransformerWrapper,
which has no recurrent carry. Both controls passed the model shape check.
The DFM handoff was stopped and its pending queue emptied after backup to
`logs/scheduler/s24-gqa-dfm15-decontaminated-50k/before-minimir1.sqlite`.
The proposed compute scaling runs remain unscheduled.

### Intermediate splits deferred on December 17

Supersedes the December 15 priority order. While A0 was active, all 16
unclaimed minimir1 follow-ups were reordered to A1 → A6 → A7 → Transformer24
→ Transformer12 → A8–A14 → A2 → A5 → A3 → A4. The intermediate splits
remain scheduled at the back. The previous database is saved as
`before-deferral.sqlite` in the follow-up plan directory.

### Fixed-depth sharing controls added December 17

The [minimir1 queue update](../../../logs/training/s24-gqa-dfm15-decontaminated-50k/add-sharing.py)
supersedes the tail of the order above. A14 now precedes A15 (0/6×4/0),
A16 (0/4×6/0), A17 (0/3×8/0), then A2, A5, A3 and A4. These three arms
use the A7 recipe for 50K each, reducing physical depth while keeping 24
layer applications. They are separate from the proposed variable-compute
study. The follow-up scheduler has 19 rows including A1. Its existing
running claim was verified unchanged. Use the updated SQLite backup for
recovery. The original 16-job handoff was for the initial launch only.

### RTX PRO 6000 feasibility check, December 17

Direct SSH from DFM timed out. The working route was
`ssh -J ucloud@ssh.cloud.sdu.dk:2576 -p 6387 ucloud@ssh.cloud.sdu.dk`.
The RTX PRO 6000 Blackwell Server Edition (SM120) node mounts DFM. Use
`/work/dfm/.home/miniforge3/envs/hrm/bin/python`. The usual home symlink
was absent. PyTorch 2.11.0+cu130 detected the GPU. The installed FA4
variable-length causal BF16 forward failed CuTe layout compilation in
pack_gqa.py and also in flash_fwd.py with pack_gqa=False. PyTorch
`torch.nn.attention.varlen.varlen_attn` with window_size=(-1,0) returned
finite outputs and Q/K/V gradients for eight 4096-token sequences, 16/4
heads, head dimension 64. This is a kernel smoke test only. T12 still
needs integration, numerical parity checks and a full optimizer-step
memory test before moving it from minimir1.

### T12 moved to micromir1, December 17

Supersedes the feasibility-only status and the queued T12 on minimir1.
**micromir1** is the RTX PRO 6000 Blackwell Server Edition node on port 6387. It runs the 50K T12 control from the shared DFM
checkout. Its [scheduler launch](../../../logs/training/s24-rtx-t12/run.sh)
uses plan `logs/scheduler/s24-rtx-t12` and node-local authority
`/var/tmp/s24-rtx-t12/jobs.sqlite`. The usual miniforge3 symlink was
created in the RTX account home. Checkpoints go to
`checkpoints/sandwich/s24-gqa-transformer12-dfm15-decontaminated-50k`.
The progress bar shows the parent epoch length. The configured stop is
50000 updates. The RTX node uses the full parent dataset and the same
held-out indices, eight virtual packs and 512 validation packs per check.

The isolated [SM120 attention implementation](../../../logs/training/s24-rtx-t12/code/models/rtx_causal.py)
runs eager PyTorch variable-length causal attention inside the compiled
trainer. The [GPU parity check](../../../logs/training/s24-rtx-t12/code/parity.py)
tested packed boundaries, causality and padding. Output and gradient relative
L2 errors versus FP32 per-example SDPA were below 0.0034. Production steps
used about 63 GiB on the device. Measure elapsed time including data waits
separately from training_seconds. Hardware and attention kernels differ
from minimir1, so throughput is not directly comparable.

After verified RTX updates, the [queue migration](../../../logs/training/s24-rtx-t12/retire-minimir-t12.py)
removed only the pending T12 job and linked A8 to T24. The minimir1
follow-up plan now contains 18 jobs. Its backup before migration is
`before-rtx-t12.sqlite`. Do not replay the backup while RTX T12 is active.

### micromir1 throughput diagnosis, December 17

T12 elapsed time per update rose from 3.915 s over steps 301–500 to
4.505 s over 1801–2000. The trainer's timed update stayed at 2.347 and
2.343 s respectively. The timer begins after collecting eight packs.
In a roughly 20-second live sample the sole training loader incurred 2210
major page faults and waited in folio_wait_bit_common for 160 of 400
observations. Mean GPU utilization was 54%. The loader reads scattered
rows from the 974 GiB parent tokens.npy on Weka. Prefer staging the
verified minimir1 bounded cache locally for this 50K run and checking
pack parity and checkpoint cursor compatibility before switching.

### Live index-aware caching on micromir1, December 17

Supersedes the suggestion to transfer the compact training cache for live
T12. The [read-ahead process](../../../logs/training/s24-rtx-t12/index_prefetch.py)
uses the existing loader's filesystem page cache. It replays the epoch-0
multipack sampler, checks the global row cursor against a completed ephemeral
checkpoint, follows the metrics step and preads page-aligned instruction and
response ranges up to 64 updates ahead. All eight virtual packs together
cover one contiguous interval of epoch rows. The token offsets need not be
contiguous. It does not modify the loader, dataset or checkpoint state.

Started during step 2152 without a restart. In a subsequent 20-second
sample GPU utilization averaged 99.5% and the loader incurred 12 major
faults, compared with 54% and 2210 previously. This is a node-local,
trainer-PID-bound process. If T12 restarts, launch again on micromir1 from
the repository root with the new rank-zero trainer PID after a complete
ephemeral checkpoint is available. Verify the cursor and lead in the log.

```bash
export PATH=/home/ucloud/miniforge3/envs/hrm/bin:$PATH
export TMPDIR=/var/tmp/hrm-eval-$UID
mkdir -p "$TMPDIR"
T=logs/training/s24-rtx-t12
setsid env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -u "$T/index_prefetch.py" "${TRAINER_PID:?}" >>"$T/index-prefetch.log" 2>&1 </dev/null &
```

### micromir1 read-ahead correction, December 18

Four updates supersede the December 17 default of 64. At T12 step 9559
the [page residency probe](../../../logs/training/s24-rtx-t12/cache_probe.log)
found 98.4% of pages resident at +64 but only 35.1% at +2, similar to
unprefetched +70. The logged lead measures reads issued, not retained pages.
Reading at +4 restored roughly 2.36 s/update during the trial.
The training DataLoader has one persistent worker with prefetch factor
eight. Eight 32,768-token packs cover one optimizer update. Pinned batch
memory does not protect the token file's page cache from eviction.

### A7 on Minimir', December 18

Supersedes A7's placement on minimir1. **Minimir'** is the single B200 on
SSH port 2501 at ssh.cloud.sdu.dk. It shares /work/mimir/s24-a0 and its
training and validation cache with minimir1 (2576). A7 runs 0 + 12×2 + 0
for 50K updates with the existing causal target-only configuration.
The scheduler plan is logs/scheduler/s24-minimir-prime-a07 on that mount.
Its SQLite authority is local to Minimir' at
/var/tmp/s24-minimir-prime-a07/jobs.sqlite. The plan directory contains
move.py and a snapshot of the original queue. On minimir1, Transformer24
now follows A6 directly. The old queue backup before-prime-a07.sqlite
includes A7 and must be reconciled before recovery to avoid duplicate writers.

### Ordered CPU prefetch for future ULT arms, December 18

Starting with Transformer24, all 15 pending minimir1 configs use
`dataloader_prefetch_threads: 8` and `dataloader_prefetch_factor: 64`.
Keep these settings when moving arms. A6, A7 and T12 retain their original
settings. The external T12 page warmer is independent. For new ULT runs
use the updated [dataset](../../../dataset_new.py) and
[trainer](../../../pretrain.py) together, including on RTX. Unrelated
runs retain serial loading by default.

One DataLoader worker per rank owns the sampler. Eight threads load packs
from read-only epoch arrays, yielding in sampler order. Each loader allows
57 PyTorch requests and up to seven further futures. Resume from the last
consumed cursor. Do not advance it to the last scheduled read.
The [unit tests](../../../tests/test_ordered_prefetch.py) check concurrency,
ordering, bounds, shutdown and errors. On the shared Mimir tree,
`/work/mimir/s24-a0/logs/training/prefetch8/check.py` matched 128 real
packs including metadata and 64 after resume at row 12660. CPU-only
checks on the deployed Transformer24 config also exercised training and
validation. GPU throughput remains to be measured at first dispatch.

### Transformer24 on Micromir', December 18

Supersedes T24's placement after A6. **Micromir'** is the RTX PRO 6000
Blackwell Server Edition on SSH port 6029 at ssh.cloud.sdu.dk, reachable
via minimir1 (2576). It uses the shared DFM checkout and the
[RTX T24 launcher](../../../logs/training/s24-rtx-t24/run.sh) with
plan logs/scheduler/s24-rtx-t24 and local /var/tmp/s24-rtx-t24/jobs.sqlite.
The 50K control uses the T12 SM120 attention implementation, 24 independent
blocks, no activation checkpointing, eight prefetch threads and a 64-pack
budget. The first updates took about 3.3 s each after compilation with
about 79 GiB GPU memory in use. No external page warmer was launched.
After confirming updates, the minimir1 queue was backed up to
before-rtx-t24.sqlite and linked A6 directly to A8. That backup includes
T24 and must be reconciled before recovery.

### Four-node ULT queue, December 18, 12:26 CET

Supersedes earlier follow-up orders, the single-node placement of the
remaining A arms and the proposed-only status of compute scaling.
The [queue builder](../../../logs/training/ult-20261218/distribute_ult.py)
preserved active claims and appended independent chains in each node's
existing SQLite scheduler. The [combined audit](../../../logs/training/ult-20261218/audit.py)
covered 26 distinct identities and artifact paths including completed A0
and A1. The pre-edit snapshots named before-ult-dec18.sqlite predate this
redistribution and must not be replayed independently.

| Node | Active | Next arms in dispatch order |
|---|---|---|
| minimir1 · B200 · 2576 | A6 | A9 → A14 → A11 → A2 → C4 → C6 |
| Minimir' · B200 · 2501 | A7 | A8 → A13 → A12 → A3 → C2 → C5 → C3 → C1 |
| micromir1 · RTX PRO 6000 · 6387 | T12 | A10 → A16 → A5 |
| Micromir' · RTX PRO 6000 · 6029 | T24 | A15 → A17 → A4 |

All follow-ups use eight loader threads, 64 packs, 50K updates and 512
validation packs every 10K steps. A9/A8/A10/A15 test four passes. A14/A13
test narrow cores and A16/A17 extend pure sharing. The 24-application
runs took about 1.21 s/update on B200 and 3.4 s/update for T24 on RTX.
The longer and higher-memory scaling runs stay on B200. All C runs
provisionally use A1 (0 + 6×R + 6), which led A0 and A6 at matched 30K
validation loss (1.534, 1.543, 1.564 respectively). C1–C6 use 2, 4, 5,
7, 11 and 15 passes for effective depths 18, 30, 36, 48, 72 and 96.
C5 and C6 use alternating activation checkpointing. Configurations,
execution orders and checkpoint wrapping passed CPU checks. GPU fit for
the deeper runs is still unmeasured. To change the provisional split,
replace only pending jobs with new identities and isolated artifact paths.

### T24 validation memory recovery, December 18

On Micromir' training reached 10K, then validation exhausted GPU memory at
14:19 CET. The full FP32 cross-entropy call requested 32 GiB with 31.51 GiB
free. The [T24 plan's LM head](../../../logs/training/s24-rtx-t24/code/models/lm_head.py)
now sums CE over 1024-token chunks only during no-gradient evaluation.
Training, masks, accuracy, loss denominator and the 512-pack validation
sample are unchanged. A synthetic CPU comparison matched within FP32
tolerance. The change also applies to the T24 plan's later RTX arms.
The [scheduler retry](../../../logs/training/s24-rtx-t24/retry9500.py)
restored the complete sharded ephemeral checkpoint at 9500, with 76000
consumed microbatches. The first 9501–10000 training records can occur
twice in metrics.jsonl. Prefer the latest record per step for comparisons.
Do not replay the pre-recovery plan snapshot or the original queue manifest.

The resumed T24 run passed 10K validation (loss 1.81816, exact accuracy 21.10%) and reached step 11970 on December 18, confirming the chunked evaluation fits on Micromir'.

### December 18, 21:31 CET priority revision

Supersedes the 12:26 B200 queue order. A1 led at 50K on validation loss,
while A9 trailed A1 at 10K. The next B200 pair tests one prefix layer
(A2) and the A1 core at seven passes (C4). Two new suffix-only runs keep
12 physical and 24 effective layers at the same 50K budget. A18 uses
0 + 3×5 + 9 and A19 uses 0 + 2×7 + 10.

- minimir1 runs A9 → A2 → C2 → A18 → A11 → C3 → C6 → A14.
- Minimir' runs A8 → C4 → A19 → A12 → A3 → C5 → C1 → A13.
- Both RTX chains remain unchanged.

The [revision](../../../logs/training/ult-20261218/evening/distribute_ult.py)
moved C4 to Minimir' and C2/C3 to minimir1, retaining active claims.
The [full audit](../../../logs/training/ult-20261218/evening/audit.py)
covers 28 distinct runs. The before-evening snapshots on each machine
are partial migration states and must not be replayed independently.

### ULT report evaluations on DFM, December 19

Supersedes the training-only restriction for ULT evaluation. The historical
Sandwich vLLM plugin still assumes injection and gated MHA. Use the
[ULT exporter](../../../scripts/ult_report/export.py) for these no-injection
causal GQA checkpoints. It materializes logical blocks in execution order
as BF16 Llama layers with independent logical KV, unit RMSNorm weights,
scaled embeddings and the original Gemma chat tokenizer. This preserves
the computation but duplicates tied parameters on disk and in serving.
Do not infer training parameter counts or native recurrent serving speeds
from this representation. Training uses a 4096-token
sequence limit and the evaluation server permits up to 16384 tokens for
long prompts using unchanged RoPE frequencies. Performance beyond the
trained length is extrapolation.

[Tables 2–4 and Appendix F](https://arxiv.org/abs/2608.13517) define the
20-task selection. The [plan builder](../../../scripts/ult_report/plans.py)
uses our Standard and DFM clients, the [report supplements](../../../scripts/ult_report/paper_tasks.py)
and greedy generation. This is a task/metric comparison using production
chat prompts. It does not claim exact reproduction of historical raw prompt
inference. Use the [summary](../../../scripts/ult_report/summary.py) for
scores on a 0–100 scale and an equal-weight mean over all 20 tasks.
MMLU uses 57 subjects. Angry Tweets uses accuracy over 1047 test rows,
Daisy uses exact match over 592 rows and Danish HellaSwag uses the
2048-row local HRM-test task. GovReport and Nordjylland News use 500
examples each with seed 4242. IFEval-da uses strict prompt accuracy.

All 28 50K EMA endpoints have individual SQLite queues under
`logs/scheduler/ult20-<arm>-50k-ema` with local databases in /var/tmp.
The [dispatcher](../../../scripts/ult_report/dispatch.py) collects complete
step_50000 checkpoints on CPU, via SSH ports 2576 or 2501 for the shared
Mimir tree. It waits for the existing compare50 Qwen reservation to finish
and all eight DFM GPUs to be free. It checks [vLLM parity](../../../scripts/ult_report/qualify.py)
before running each production plan. DFM-side state, exports, logs and
the eventual scores.csv are under `logs/training/ult-report20`.
Five initial CPU-qualified arms were T12, A1, A0, A6 and A7. The
first production GPU run is still pending. No new W&B runs are published.
Use the dispatcher state file dispatch.json and each plan's parity.log,
runner.log and report20.json to check progress. Failed arms have
dispatch-error.json and are skipped while other arms proceed. Inspect and
repair the failed jobs and verify owner status before clearing that marker.
A file named hold in the dispatcher state directory pauses new launches.
For recovery, first confirm the dispatcher and scheduler owners are gone.
From the repository root use the HRM environment with PYTHONPATH set to
the repository root and launch `setsid python -u scripts/ult_report/dispatch.py`
with stdin detached and output appended to dispatch.log. The lock prevents
duplicate dispatchers. Do not republish a live queue.

### Fifth ULT worker, 2026-12-19

This supersedes the December 18 assignments. Minimir1'' (B200, port 2020)
shares the Mimir cache and repository. Its scheduler plan
`s24-minimir1-double-prime` owns C2 → A15 → A19 → A16 → C3 → C1.
The other remaining queues are minimir1 A2 → A18 → A11 → C6 → A14,
Minimir' C4 → A12 → A3 → C5 → A13, micromir1 A10 → A5 and
Micromir' T24 → A17 → A4. Only unattempted jobs moved.
The [assignment audit](../../../logs/training/ult-20261219/audit.py)
uses snapshots from before C2 launch. Check live status in each node's
local SQLite store. The report collector uses these assignments and
can also reach the Mimir checkpoints through port 2020.

The RTX workers running A10 and T24 recovered from approximately
6 seconds per update to 3.3 with live_prefetch.py reading the epoch
index 11 updates ahead. These helpers are bound to the current trainer
PIDs and do not persist across trainer restarts.

### Sixth ULT worker, 2026-12-19

Supersedes the assignments for A17 and A13 above. Micromir1'' on port
6333 via minimir1 (2576) runs A17 then A13 on an RTX PRO 6000 using
the shared DFM T24 code and data. Micromir' now runs T24 then A4.
Minimir' runs C4 → A12 → A3 → C5. The [queue audit](../../../logs/training/ult-20261219-6333/audit.py)
uses the six-worker inventory before A17 launch. The SQLite plan is
s24-micromir1-double-prime. The report collector reads both moved
checkpoints locally on DFM. Check the W&B entity before new launches
because the shared DFM login changed on December 19.

### Seventh ULT worker, 2026-12-20

Supersedes the previous placements for A13, C3, A11 and A3. Minimir1'''
(B200, port 2678) shares the Mimir checkout and uses the SQLite
plan s24-minimir1-triple-prime with WANDB_ENTITY=peter-sk-sdu.
It runs A13 → C3 → A11 → A3. The [queue audit](../../../logs/training/ult-20261220-2678/audit.py)
records assignments immediately before A13 launch. The report collector
can also reach the Mimir checkpoints through port 2678.
The other B200 queues now run A18 → C6 → A14 (2576), C4 → A12 → C5
(2501) and C2 → A15 → A19 → A16 → C1 (2020).

Micromir1'' retains only A17. Suspending wandb-core blocked training at
step 221 once its socket filled. For future launches verify the entity
before dispatch and use offline logging if the destination is unresolved.

### Micromir1'' withdrawal, 2026-12-20

Supersedes the preceding A17 assignment and port 2678 order. The user
reported 6333 offline. Its DFM run stopped at 221 without checkpoint
weights or optimizer state. Preserve its logs and retire that queue if
the node returns. The new [assignment audit](../../../logs/training/ult-20261220-2678-a17/audit.py)
places A17 on Minimir1''' (2678) from initialization after A13,
before C3 → A11 → A3. The collector uses the Mimir checkpoint.

### RTX production evaluation handoff, 2026-12-20

Supersedes the eight-GPU DFM dispatch instructions above. A4 now follows
C1 on 2020 and A5 follows C5 on 2501. The [queue audit](../../../logs/training/ult-20261220-rtx/audit.py)
records the assignments. The two RTX training plans end with T24 on
6029 and A10 on 6387. Neither active job definition changed.

Run [dispatch.py](../../../scripts/ult_report/dispatch.py) on DFM with
`--collector-only` for CPU staging, extraction and reference generation.
Use `--num-gpus 1 --after-training s24-rtx-t24` on 6029 and
`--num-gpus 1 --after-training s24-rtx-t12` on 6387. Keep the existing
detached launch procedure and separate logs. Inspect dispatch-s24-rtx-t24.json
and dispatch-s24-rtx-t12.json under logs/training/ult-report20.
Both require a done local training plan and a free GPU. The shared hold
pauses both workers. Priority among ready exports is T12, T24, A0, A1, A6.
Each worker stages initial SQLite backups under local /var/tmp.
The dispatch-owner symlink in each plan records the worker and hostname
that exclusively own that endpoint. Inspect live state on that host.
Never remove ownership or relocate a database while a runner is active.
GPU parity must pass on the owner before serving. Both workers passed
CPU preflight for 7,252 rows. GPU checks await training completion.

### Additional Minimir host, 2026-12-20

Minimir1'''' is SSH port 2346. The previous Minimir1''' is port 2678.
Verified through `ssh -J ucloud@ssh.cloud.sdu.dk:2576 -p 2346 ucloud@ssh.cloud.sdu.dk hostname`.
Port 2346 returned `j-12522442-job-0`, a different job from the earlier
12522423 request. It has one B200 and sees /work/mimir/s24-a0.

### Five B200 queues, 2026-12-20

Supersedes the previous A17, A14, A4 and A5 assignments. The new
Minimir1'''' plan s24-minimir1-quad-prime on 2346 owns A17 → A14 → A4 → A5.
A17 starts from initialization because the withdrawn RTX run had no
checkpoint. W&B entity peter-sk-sdu was verified before launch.
The other remaining queues are A18 → C6 (2576), C4 → A12 → C5 (2501),
C2 → A15 → A19 → A16 → C1 (2020) and A13 → C3 → A11 → A3 (2678).
The [assignment audit](../../../logs/training/ult-20261220-2346/audit.py)
records the prelaunch state. All four moves stay on shared Mimir
storage with unchanged checkpoint identities. The RTX workers still
start production evaluations after T24 and A10.

See the [RTX evaluation runbook](ult-rtx-evaluations.md) for updated shard order, offline caches, GPU qualification and recovery.

### Sixth B200, 2026-12-20

Minimir1''''' on port 2491 via 2576 is j-12522447-job-0. Its
s24-minimir1-five plan runs C6 with alternating activation checkpointing.
This supersedes C6 on 2576 and the prior A12, A3 and A5 placements.
The [assignment audit](../../../logs/training/ult-20261220-2491/audit.py)
records the prelaunch state. The remaining queues are A18 → A12 → A3 → A5
(2576), C4 → C5 (2501), C2 → A15 → A19 → A16 → C1 (2020),
A13 → C3 → A11 (2678) and A17 → A14 → A4 (2346).
All checkpoints stay on shared Mimir storage.

Correction on 2491, December 20. C6 first failed in backward with
CheckpointError under compiled alternating recomputation. Eager
alternating ran out of memory. Both failed before step 1. Superseding
the earlier C5/C6 settings, use compile_train_batch false and full
activation checkpointing. C6 passed five updates at about 7 s per step
after warmup. Pending C5 passed config preflight only.
