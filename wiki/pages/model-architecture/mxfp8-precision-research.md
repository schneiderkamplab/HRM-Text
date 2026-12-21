---
type: Research Note
title: Precision policy beyond MXFP8 GEMMs
description: Primary-source review of low-precision weights, optimizer states, EMA and communication, including 2026 model reports.
status: draft
confidence: medium
last_updated: 2026-11-21
tags: [mxfp8, optimizer, precision, research]
---
# Precision policy beyond MXFP8 GEMMs

Research requested during the [MXFP8 campaign](mxfp8-optimization.md).
This is a recommendation for subsequent qualification, not a change to the
active experiment or production. Sources were inspected on2026-11-20.

## Recommendation for HRM-Text

BF16 optimizer moments are a credible next experiment. Keep FP32 master
weights, gradient accumulation/reductions and EMA initially. Quantized GEMM
operands, saved activation layouts and parameter communication offer separate
opportunities without changing the optimizer's accumulation behavior.

The active B and XXL-wide checkpoints use AdamATan2, beta1=0.9, beta2=0.95
and EMA=0.9999. The native optimizer updates moments and EMA in place and has
no stochastic rounding/error compensation. Casting its buffers alone is not
an implementation of the research algorithms below. AdamW results do not
establish AdamATan2 equivalence.

The EMA update adds0.0001 of the parameter-to-EMA difference. Inference from
this rule: BF16 storage is especially vulnerable to rounding away each tiny
increment, even when the arithmetic temporary is FP32. Around1, adjacent BF16
values are0.0078125 apart, while an EMA difference of0.01 produces an increment
of0.000001. FP32 storage, offloading, or a separately qualified compensated
representation is preferable to a naive BF16 cast.

Native DCP metadata counts703594496 optimizer elements for B and4089446400
for XXL-wide. Under ideal eight-way sharding, FP32-to-BF16 conversion of both
moments saves0.328 and1.904GiB per rank respectively; FP8 moments save0.491
and2.856GiB before scale/metadata overhead. These are persistent-state estimates,
not total peak-memory predictions. Receipt:
`logs/analysis/mxfp8-completion-364k-20261120/optimizer-storage-estimate.json`.
The current FP32 model parameters themselves are the master state; do not
count a second independent FP32 master copy when estimating our memory.

## Evidence from large-scale recipes and newer models

- [DeepSeek-V3, section3.3.3](https://arxiv.org/html/2412.19437v2): BF16 AdamW
  moments with FP32 master weights and accumulation gradients. This is concrete
  large-scale evidence for reducing moments independently of the master state.
- [DeepSeek-V4, section5.2.1](https://arxiv.org/html/2606.19348v1): its FP4 QAT
  path retains FP32 masters, quantizes expert weights to FP4 and reconstructs
  FP8 operands for training. This does not mean its optimizer is FP4.
- [Gemma4 report](https://arxiv.org/html/2607.02770v1) distinguishes QAT
  deployment formats from training infrastructure. A
  [Google maintainer](https://huggingface.co/google/gemma-4-31B-it/discussions/13)
  confirms BF16 pretraining. Neither source inspected establishes the moment,
  master or EMA storage dtype; checkpoint config dtype alone is insufficient.
- [Qwen3.8-Next report](https://arxiv.org/html/2608.30320v1) describes FP8
  residual-state storage under inference efficiency. The official report and
  [2.4T-A95B card](https://huggingface.co/Qwen/Qwen3.8-2.4T-A95B) inspected do
  not establish master/moment/EMA dtypes. Do not infer them from FP8 downloads.
- [Nemotron3 Ultra, sections2.2 and2.7](https://arxiv.org/html/2606.15007v1)
  uses NVFP4 selectively. It reports divergence after reducing shared output
  gradient accumulation to BF16, losing small auxiliary-head contributions;
  restoring FP32 stabilized that incident. This supports retaining FP32
  accumulation for our shared recurrent parameters, not a claim of identical
  failure mechanisms.

## More aggressive methods and their limits

[BF16 stochastic rounding](https://arxiv.org/html/2502.20566v1) demonstrates
full-BF16 state with a modified optimizer update on models up to6.7B, with
method-specific LR tuning. It is evidence of feasibility, not a drop-in
replacement for our checkpoint continuation policy.

[COAT](https://arxiv.org/html/2410.19313v2) compresses optimizer states and
activations using specialized range expansion and mixed quantization
granularity. FP8 state storage need not use the same MXFP8 representation as
Tensor Core operands, and optimizer updates still need suitable arithmetic.

[ECO](https://arxiv.org/html/2601.22101v1) removes FP32 masters by injecting
quantization error into optimizer state. Evidence includes1B Gemma-style
pretraining on40B tokens,2.1B MoE pretraining and16B MoE fine-tuning. Combined
with stochastic rounding it approaches master-weight baselines; naive master
removal performs worse. This is promising research at a different scale and
optimizer recipe, not proof for our recurrent continuation.

[Current Megatron documentation](https://github.com/NVIDIA/Megatron-LM/blob/main/docs/user-guide/features/low_precision_training.md)
exposes lower-precision moments and quantized parameter gathering. Those
capabilities are version-specific and have not been integrated into our custom
AdamATan2/FSDP path. The active environment remains TE2.18.

[TE MXFP8 documentation](https://docs.nvidia.com/deeplearning/transformer-engine/features/low_precision_training/mxfp8/mxfp8.html)
describes quantized all-gather and independent row/column quantization from
higher-precision data. Keeping quantized operands through storage/communication
is plausible; eliminating every BF16/FP32 boundary is neither necessary nor
established. Normalization, softmax, loss, residual/recurrent addition and
long-lived accumulation require their own numerical qualification.

## Subsequent experimental order

1. Finish the unchanged GEMM/head campaign and inspect wide-model bottlenecks.
2. Test BF16 first/second moments with FP32 update arithmetic, master weights,
   EMA and gradient accumulation; verify resumed buffer dtypes explicitly.
3. Qualify quantized parameter all-gather and saved-activation retention/fusion.
4. Treat master-free stochastic/compensated updates and compressed EMA as
   separate algorithms needing longer schedule-aware comparisons.

Twenty or100updates can reject immediate failures but cannot validate late-LR
stagnation, long-horizon EMA behavior or convergence. No production promotion
is implied by this note.

## Activation follow-up

The user specifically asked about activations. Distinguish quantized GEMM
operands, retained backward layouts, and the residual/recurrent state. Native
TE already quantizes operands afresh; the optimized wrapper removes redundant
retained tensors. B rank0 initialization probe saved-storage peak falls from
19133087772 to14637056028bytes (17.8 to13.6GiB), while full primary allocation
falls from104.0 to79.9GiB. The probe uses a bounded sequence subset, so its
breakdown is not a full-batch peak estimate.

Prioritize selective MLP-intermediate storage, redundant BF16-copy removal,
fused quantization and recomputation. Treat repeated residual/recurrent
rounding separately from GEMM quantization. Chunked-head arms already target
vocabulary-sized logits through recomputation with FP32 cross-entropy.
Further activation changes are future qualification work, not modifications
to the running matched campaign.

## Speed-first GAS follow-up (2026-11-20)

User clarification supersedes any implication that memory savings alone justify
recomputation: optimize overall update throughput without significant quality
loss. GAS reduction targets XL and XXL-wide only; measure on XXL-wide first,
not standard XXL or smaller models. Existing full/H/L block checkpointing is
already available. MLP-only recomputation is a separate candidate, not an
automatic recommendation.

Compare XXL-wide GAS4/local8192 against GAS2/local16384 and, if memory permits,
GAS1/local32768 across eight ranks at unchanged global batch262144. Preserve
identical per-update sequences, target masks, PrefixLM boundaries, native
checkpoint, automatic module LR schedule, recurrence, injection and backward
truncation. Keep the active sealed GAS4 campaign unchanged. Quantized saved
activation and conversion improvements remain preferable when they improve
speed without recomputation; accept recomputation only for measured end-to-end
gains or negligible overhead. Smaller models are correctness checks only.

Follow-up code is isolated in `/work/dfm/HRM-Text-mxfp8-next`. CPU preparation
joins complete frozen microbatches within each rank/update, removes only
padding, rebuilds sequence offsets and retains source provenance. Candidate
GAS manifests live under `data/experiments/mxfp8-incremental-20261120/`.
They are preparation artifacts, not completed GPU measurements. Any full-size
follow-up requires a prepared scheduler-managed reservation and the existing
deadline/ownership/restoration safeguards; do not extend the current hold by
mutating its sealed workloads.

## Language, graph replay and fusion recommendation — 2026-11-21

Following the Nsight result, recommend retaining PyTorch and testing graph
replay before a model rewrite. The experimental entrypoint already exposes
`compile_train_batch_mode=reduce-overhead`, but measured optimized arms used
`default`; graph replay has not been qualified for this distributed MXFP8
path. CUDA Graphs replay many kernels in one host submission; they do not fuse
those kernels. Graph-safe buffers, packed-shape buckets, recurrence/BP paths,
FSDP collectives and fresh per-invocation quantization scales require explicit
qualification. Python cache invalidation must not be silently elided on replay.

Use Triton for suitable elementwise/reduction fusion, CuTe DSL or C++ CUDA/
CUTLASS for specialized Blackwell tensor-core kernels, retaining the existing
attention/GEMM kernels where measured performance is better. A whole distributed
training step as one persistent kernel is not the recommended optimization
target: cross-layer/global synchronization, bandwidth and occupancy remain.
Rust can host CUDA calls (e.g. cudarc) but does not intrinsically fuse kernels
or eliminate device dependencies. If a native runtime becomes justified by
measured residual host overhead, C++ with CUDA Graphs/CUTLASS/NCCL is the
preferred targeted implementation over rebuilding training in Rust.

The single common Nsight update's8–11% gaps would imply approximately9–12%
ideal speedup if all were removed, holding other work fixed. This is conditional
arithmetic, not a forecast or proof that Python caused the gaps. Fusion can
separately reduce memory traffic. No framework migration or GPU run was made
for this recommendation.

Primary sources checked: [PyTorch2.11 CUDA Graphs](https://docs.pytorch.org/docs/2.11/notes/cuda.html#cuda-graphs),
[CUTLASS Python/CuTe overview](https://docs.nvidia.com/cutlass/latest/media/docs/pythonDSL/overview.html),
[cudarc CUDA bindings](https://docs.rs/cudarc/latest/cudarc/).

## Optimized XXL-wide MFU estimate — 2026-11-21

For the qualified optimized projections GAS4 run, two unprofiled warm windows
reach21.56–21.84% model-FLOP utilization against the eight-B200 **dense FP8**
peak36PFLOP/s. Precision-weighted ideal-time utilization is23.88–24.19%,
using36PFLOP/s for recurrent projections and18PFLOP/s for BF16 attention/head.
The BF16-equivalent rate is43.12–43.69%; do not label that the actual FP8 MFU.
The matched BF16 baseline is36.07–36.95% against the dense BF16 peak, while
being slower (2.883–2.954s versus2.439–2.471s per update).

This is a dominant algorithmic matrix-FLOP estimate, not hardware counters.
D2560/I6912,16H+16L stored blocks, H2/L3/BP8 yield128 gradient-bearing block
visits. Per-token projection cost is `6*128*(5*D^2+3*D*I)`; the full BF16
head adds `6*D*262144`. The actual first10 frozen updates contain2595699 real
tokens and2585201150 allowed PrefixLM pairs. Attention adds12*D*128 FLOPs
per allowed pair (backward twice forward). Average total19.1763PFLOP/update:
17.1146 projections,1.04517 head,1.01654 attention. Padding, scalar/optimizer
work and implementation recomputation are excluded. No checkpoint/profile
or compile-startup time enters the warm-window denominator.

Reproducible ledger: `logs/analysis/mxfp8-final-report-20261121/mfu-estimate.json`;
script: `HRM-Text-mxfp8-next/scripts/estimate_mxfp8_mfu.py`.
[NVIDIA HGX specifications](https://www.nvidia.com/en-us/data-center/hgx/)
label the B20072FP8/36BF16 board figures as sparse and dense as half of those.
This estimate is for XXL-wide, distinct from the older standard-XXL MFU note.
