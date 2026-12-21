---
type: Technical Note
title: FP8 compute with FP32 training state
description: Feasibility of selective FP8 linear compute on B200 while preserving master weights, optimizer state and recovery contracts.
status: draft
confidence: high
last_updated: 2026-11-20
tags: [precision, training, fp8, blackwell]
---
# FP8 training feasibility

**Scope update, 2026-11-20:** the user subsequently authorized bounded XXS
precision smoke tests in production GPU headroom. This supersedes the blanket
isolation recommendation below for those small numerical tests only. CUDA
offload/restore fault tests still require dedicated hardware. Preparation and
results are tracked in the [Mini precision experiment](mini-precision-experiment.md).

The user asked whether BF16 compute could be replaced with native FP8 while
retaining FP32 optimizer state. Hardware supports this: the local node reports
NVIDIA B200. This is feasible as selective mixed-precision GEMM compute, not a
change of `fwd_bwd_dtype` to a float8 dtype. No training configuration was changed.

Current implementation: `pretrain.py` retains FP32 FSDP master parameters under
`fsdp_params_precision=fp32`, uses BF16 compute parameters and master-dtype gradient
reduction, and constructs AdamATan2 over master parameters. Its moment tensors use
`zeros_like(p)`; the resume helper upcasts floating optimizer state to FP32. EMA
inherits the master dtype under the current FP32-parameter policy. Local training
Python has torch2.11.0; neither torchao nor Transformer Engine is installed.

The model uses custom `LinearInit(nn.Module)` with direct `F.linear`, rather than
standard `nn.Linear`. Thus the usual TorchAO automatic Linear conversion will not
cover these projections without integration work. The custom PrefixLM/FA4 path
also needs independent qualification; FP8 linear support does not imply its
attention kernels are FP8-capable or numerically qualified.

Suggested experimental partition: FP8/MXFP8 forward/backward matrix operands for
MLP and attention projections; BF16 residual/recurrent states and attention path;
FP32 master weights, optimizer moments, EMA and gradient reduction. Preserve current
high-precision norm/loss reductions and initially retain BF16 LM-head compute.
Do not quantize the persistent recurrent state to FP8 as part of the first trial.

NVIDIA Transformer Engine documents Blackwell-native MXFP8 block scaling (one
scale per32 elements). TorchAO documents stable rowwise float8 linear training
with torch.compile/FSDP2 support and prototype MXFP8 linear training. Either needs
an explicit compatible installation/integration; no package or throughput claim
was validated on this project's GPU workload. Smaller recurrence-heavy models may
benefit less than large published Transformer benchmarks because quantization,
communication, attention and unconverted work remain.

Before production: compare fixed checkpoint/data batches against BF16, including
multiple uses of shared recurrent modules; qualify activation/gradient scaling,
loss and gradient/update drift, finite values, throughput and peak memory. Run a
bounded convergence comparison and verify FP32 optimizer/EMA persistence, export,
checkpoint reload and cooperative suspension/recovery. Use an isolated admitted
GPU window; do not launch tests alongside active production trainers. Record any
precision transition as an experimental factor rather than silently changing an
ongoing architecture comparison.

Sources: local `pretrain.py`, `models/layers.py`, `models/adam_atan2.py` and installed
package metadata; [NVIDIA MXFP8](https://docs.nvidia.com/deeplearning/transformer-engine/features/low_precision_training/mxfp8/mxfp8.html)
and [TorchAO quantized training](https://docs.pytorch.org/ao/stable/workflows/training.html).

## Timing evidence and activation storage, 2026-11-20

No matching operator-time profile was found for the currently running Ouro and
Transformer48 jobs. The closest established profile is the older DFM8 XXL B200
post-output-fusion capture, documented in
[dfm8-xxl-mfu-baseline.md](dfm8-xxl-mfu-baseline.md): GEMMs account for36.9–42.6%
of summed kernel duration, FA4 for11–17%. This is a different model/geometry and
summed, potentially overlapping device time, not the current step's eligible
wall-clock fraction. It also includes GEMMs such as the output head that the
initial FP8 proposal excludes. Do not use it to promise a current speedup.
For illustration only, a true40% eligible wall-time fraction with2x faster
operations gives0.8x step duration /1.25x throughput, before quantization overhead.

Selected saved activations can use scaled FP8: this is separate from using FP8
operands transiently for GEMMs. A single quantized copy uses approximately half
the BF16 payload plus scales, but total peak memory savings depend on whether the
BF16 original remains live and whether separate row/column quantizations are
retained. MXFP8's layouts and recipe can require multiple representations. Keep
residual/recurrent states BF16 initially; quantize inputs at eligible linear
boundaries and save FP8 inputs for backward where the backend supports it. FP32
optimizer state does not need changing. Do not assume half the total VRAM or that
FP8 compute automatically reduces activation memory.

Primary reference: [Transformer Engine memory and transpose considerations](https://docs.nvidia.com/deeplearning/transformer-engine/features/low_precision_training/performance_considerations/performance_considerations.html).

Profiler implementation caveat found during inspection: `pretrain.py` initializes
`_prof=None` inside each training iteration, then starts/stops it only when the
configured step matches. As written, distinct PROF_START_STEP/PROF_STOP_STEP values
do not retain the profiler handle until export. Qualify/fix that lifecycle before
using a multistep capture; this inspection did not alter live training or the hook.

## NVFP4 alternative, 2026-11-20

NVFP4 is a supported Blackwell training recipe in Transformer Engine, not merely
an inference format. It can retain FP32 master/optimizer/EMA state and BF16
residual/recurrent state while using4-bit GEMM operands. NVIDIA's recipe combines
E2M1 values with hierarchical scaling, stochastic rounding and random Hadamard
transforms; it also uses2D weight scaling and selective higher-precision layers.
Published conventional-LLM convergence is evidence of feasibility, not validation
of these shared-weight recurrent models.

For a single1D activation representation,4-bit elements plus one8-bit scale per16
values cost4.5bits/value (about28% of BF16 payload), before the tensor-scale,
alignment, extra layouts and surviving high-precision copies. Total training memory
will not shrink to a quarter when FP32 optimizer/master state remains. Time spent
quantizing, transforming and rounding must be included in benchmarks, as must the
unconverted attention/head and communication time. Example only: with40% eligible
wall time,2x versus4x acceleration gives1.25x versus1.43x total throughput, not2x
versus4x. Neither operation speedup nor the40% fraction has been measured for the
current jobs.

Recommendation: make a common isolated BF16/FP8-or-MXFP8/NVFP4 linear-backend
comparison feasible, then measure actual shapes including cast/scale overhead and
qualify short-run numerical behavior and longer convergence. NVFP4 may be useful,
especially for activation storage, but is a higher-risk experimental arm rather
than a blanket dtype replacement. No NVFP4 installation, code integration or live
training change was made for this feasibility answer.

References: [Transformer Engine NVFP4](https://docs.nvidia.com/deeplearning/transformer-engine/features/low_precision_training/nvfp4/nvfp4.html),
[NVIDIA pretraining paper](https://arxiv.org/abs/2509.25149),
[shape-specific performance methodology](https://developer.nvidia.com/blog/how-to-optimize-transformer-based-models-for-low-precision-training).
