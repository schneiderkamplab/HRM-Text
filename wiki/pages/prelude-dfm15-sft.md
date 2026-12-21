---
type: Plan
title: Prelude DFM15 SFT and deferred middle-layer looping experiment
description: Preparation for one unlooped target-only DFM15 epoch and a separately recorded four-pass sandwich ablation.
tags: [prelude, dfm15, sft, recurrence]
status: draft
last_updated: 2026-12-14
confidence: medium
---
# Prelude DFM15 SFT preparation

## Authorized scope and recorded experiment

User requested preparation of unlooped Prelude SFT on one epoch of full DFM15,
retokenized into a separate copy. No GPU training, scheduling, or full corpus
conversion has been launched. Existing Micro/Mini-Helpful runs are unchanged.

Separately record the requested sandwich experiment:12 prefix layers,12 shared
middle layers executed four times total (three extra passes),12 suffix layers.
This gives72 layer applications from36 distinct layers. Four total traversals
is the stated interpretation of “looped4 times”; it is not five traversals.
This supersedes the earlier proposed two-pass experiment as the user's recorded
loop count. Implementation and launch are deferred until after unlooped preparation.

The discussed alpha introduction is a proposed mechanism, not a qualified recipe:
h1=F(prefix), followed by hi+1=hi+alpha*(F(hi)-hi) for three extra passes. Alpha0
recovers the original unlooped middle stack; alpha1 gives four full passes.
Warmup duration is undecided. Full backpropagation through shared invocations and
pass-specific learned gates are qualification choices, not established results.

## Prepared artifacts

`config/experiments/prelude_dfm15_sft_proposal.json` is explicitly non-launchable.
Model/config/tokenizer-metadata/chat-template hashes are pinned in
`logs/repairs/prelude-dfm15-sft-20261130/model-lock.json` at HF Prelude-base commit
`bc971693b7c3a0928d88aaac758aa56f9ff20b72`. Weights and tokenizer vocabulary have
not yet been downloaded. Architecture check confirms36 Qwen3 layers.

Source epoch0 has408412700 sampled rows,86754166928 prompt tokens and47762463806
response tokens under the current tokenizer. Preserve source multiplicities,
reasoning modes and target boundaries while converting chat structure. Actual
Prelude input and supervised token counts, truncation policy and total updates
must be verified after retokenization. Use causal attention, isolated packed
examples and target-only labels; target masking does not imply PrefixLM attention.

## Proposed unlooped learning-rate schedule

Provisional full-weight AdamW recipe: initial LR0, linear warmup to2e-5 over
262144000 actual nonpadding input tokens (about1000 updates at262144 tokens/update),
then cosine decay immediately to2e-6 at the end of the single retokenized epoch.
No constant plateau, HRM invocation scaling or warmup restart after resumption.
This is a hypothesis for qualification, not a measured optimal LR. A fresh
optimizer is needed for HF weights; retaining the scalar LR alone does not
preserve pretraining's optimizer state or update distribution.

The user questioned starting at zero rather than Prelude's final LR. Zero is
not necessary: a verified small positive terminal LR is a valid warmup starting
candidate. The public model config linked from the HF card declares min_lr0,
peak3.5e-4 and238476 cooldown iterations, so its nominal endpoint is alreadyzero.
The HF card describes1-sqrt decay whereas the linked model config sayslinear;
therefore do not claim the exact exported checkpoint's last applied LR is proven
without resolved stage2 config or training logs. Sources:
[model card](https://huggingface.co/openeurollm/prelude-base),
[model training config](https://github.com/OpenEuroLLM/oellm-autoexp/blob/prod/baby_9b_dense/config/backend/megatron/baby/models/qwen3_dense_9b.yaml).

For context, the published Propella SFT recipe used8e-5,3% warmup and linear decay,
with a different base checkpoint,32K packing and data mix. This is useful precedent,
not evidence that its LR transfers directly to DFM15.
[Propella recipe](https://huggingface.co/openeurollm/Prelude-SFT-Propella-Excellent-v0.2).

## Remaining preparation

Build/audit the isolated tokenizer conversion and loss masks; count the epoch;
implement the HF training adapter and token-clock schedule; qualify memory,
fused/chunked target-only logits, checkpoint/restart and100–300-update throughput.
Use held-out capability checks to assess LR/forgetting; a throughput pilot alone
cannot establish quality. Prepare scheduler-managed checkpoint/eval/final-epoch
jobs before any production launch. See [feasibility estimates](benchmark-charts.md).


## Implementation and corrected decisions (2026-11-30)

**Supersedes** the earlier missing-download claim and token-clock LR proposal.
The pinned snapshot has all weights and tokenizer files locally. The user now
requires initial LR0, linear warmup to1e-4 over5000 optimizer updates, immediately
followed by cosine decay to1e-5 at the final update of exactly one epoch. Final
updates remain unknown until conversion and packing are complete.

**Supersedes** the proposed Propella/Qwen-format adaptation. The user explicitly
requested the existing sampled Gemma4 template with Prelude special-token IDs
reused. `scripts/prepare_prelude_tokenizer.py` writes an isolated fast-tokenizer
bundle at `data/models/prelude-gemma4-tokenizer`. Prelude IDs3/4 become
`<|turn>`/`<turn|>`, IDs11/12 become `<|tool_call>`/`<tool_call|>`, and reserved
slots13–20 provide tool definitions/results, quoting and reasoning markers.
BOS1, EOS2, PAD262144, ordinary vocabulary, BPE merges and all embedding rows
remain unchanged; vocabulary size stays262145. New meanings in reserved slots
must be learned during SFT. The original snapshot is untouched. The bundle's
`adaptation.json` records exact mappings and hashes; the template is copied
byte-for-byte from the sampled DFM15 epoch. Do not copy the old SentencePiece
file into this renamed fast-tokenizer bundle.

`models/prelude.py` implements unlooped Qwen3 blocks with GQA, Q/K RMSNorm,
learned residual RMSNorm, SwiGLU, the downloaded RoPE parameters and untied
head/embeddings. Strict HF parameter mapping and chunked supervised-position
projection are implemented. CPU small-model HF logits/loss/gradient parity,
packing isolation and AdamW restart tests passed. These are not full-size or
GPU qualification. The trainer now accepts explicit `optimizer=adamw`, with
FP32 master parameters, epsilon1e-8, and no EMA/invocation LR scaling.

`scripts/retokenize_prelude_epoch.py` prepares resumable checksummed CPU shards.
It parses source special IDs separately from ordinary text, preserving the
native Gemma4 structure, source occurrences/order/categories and original
instruction/response split. No truncation or length filtering is allowed;
each response retains its existing turn/tool termination and receives explicit
supervised EOS2 if absent. The immutable manifest pins code, tokenizer/template,
source metadata, and source-array file identities. Source token slices consumed
by each shard have separate SHA256 receipts; this is not a full-store source
hash. Production admission still requires all rows, assembled data, an exact
packing census, and length qualification.

The earlier semantic-rewrite audit encountered malformed source tool schemas;
its receipt under `logs/repairs/prelude-dfm15-sft-20261130/conversion-audit.json`
is historical evidence for the superseded conversion approach. Reusing the
Gemma4 protocol preserves that source text without silently repairing or
filtering it.

At inspection all eight local GPUs were occupied (~179–182GiB each). No GPU
pilot, offload smoke, new training, or scheduler mutation was performed.
Full-size parity, throughput, restart/suspend qualification and launch readiness
remain outstanding. Keep the proposal non-launchable until these gates pass.

### Objective comparison under consideration

Target-only masking does not remove prompt computation or gradient flow through
prompt representations. A small nonzero prompt-loss weight is a possible later
ablation, especially for short responses; it is not enabled in this run.
[EMNLP2024 prompt-loss study](https://aclanthology.org/2024.emnlp-main.1267/) and
[TACL2025 generalization study](https://aclanthology.org/2025.tacl-1.62/) provide
supporting experiments, not a Prelude/DFM15-specific optimum.

The requested baseline remains causal. The user asked to consider PrefixLM;
this is an attention change independent of target-only masking and requires
matching training/serving masks and a separate quality comparison. The
[Bitune study](https://arxiv.org/abs/2405.14862) reports benefits from a specialized
causal/bidirectional prompt mixture; it does not establish that a direct mask
swap is better for this checkpoint.


### Safe 256-worker conversion and CPU verification

The user confirmed causal attention and target-only loss, and explicitly
requested the safe tokenizer with256 workers and large-input sharding. The
first24-worker conversion was stopped before replacement. The established
`scripts/tokenize_hrm_hf.py` now has a sampled-epoch mode, with bounded256-row
token buffers and streaming raw-to-NPY writes; the historical bulk Rust driver
is not used for this conversion. Its256-worker run is detached under PID3626093:

```bash
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false \
setsid nice -n 10 /home/ucloud/miniforge3/envs/hrm/bin/python scripts/tokenize_hrm_hf.py \
  incoming/mimir-xl-20261015/data/sampled_dfm15 --sampled-epoch \
  --source-tokenizer /work/dfm/brainsurgery/models/gemma4_31b/tokenizer.json \
  --tokenizer-path data/models/prelude-gemma4-tokenizer/tokenizer.json \
  -o data/experiments/prelude-dfm15-epoch0-safe256 --chunk-rows 50000 --workers 256
```

The single large sampled token store is processed in bounded50000-row ranges,
with every sample occurrence preserved. This avoids reconstituting source
Parquets and accidentally changing sampling weights/multiplicities. Logs:
`logs/repairs/prelude-dfm15-sft-20261130/retokenization-safe256.log`.
A2,000-row safe-driver smoke passed, retaining2 examples above4096 input tokens.
An early live check found256 workers,154.6GiB total worker RSS, and4.95M completed
rows. These are progress observations, not a completion receipt or an ETA.

`scripts/finish_prelude_preparation.py` waits for this exact process, requires
full conversion coverage, assembles `data/sampled_dfm15_prelude`, then replays
exact packing for GAS1/2/4 at262144 global capacity with8 ranks. It never starts
training. Its log is `logs/repairs/prelude-dfm15-sft-20261130/finish-preparation.log`.
Assembled metadata remains `training_ready=false` until length qualification;
the dataset loader rejects that unqualified full-epoch output.

Full downloaded-checkpoint CPU forward parity now passes:9,093,567,488 parameters,
399 named tensors, maximum absolute HF logit error1.621246337890625e-5 and mean
1.889111558739387e-6 over the four-token fixture. Receipt:
`logs/repairs/prelude-dfm15-sft-20261130/snapshot-parity.json`. Small-model gradient
parity and HF export round-trip also pass. Full-size GPU gradients/performance
remain unqualified.

The trainer's opt-in `data.preserve_epoch_tail=true` preserves the final partial
rank batch and accumulation group. Empty tail ranks participate with all-ignored
labels. Existing runs retain their previous default behavior. An exact-vocabulary
metadata flag prevents rounding Prelude's262145 logits up to262400. Native
Prelude checkpoints record an optimizer/schedule/data contract and reject
changed continuation semantics. Standard Qwen3 export is available through the
existing converter, preserving scheduler-owned artifact source receipts; its
turn/tool/EOS generation stops are IDs4/15/2.

`config/experiments/prelude_dfm15_qualification.json` records the fixed recipe,
200-update disposable pilot, batch/checkpointing candidates and evaluation/
recovery requirements. It is explicitly a preparation specification, not an
inserted or launchable scheduler plan. Actual plan boundaries require the final
packing census and GPU qualification.


### Context capacity planning (not GPU qualification)

At58.75M converted rows the maximum stored sequence was43045 tokens, so uniform
8-rank packing at262144 global input tokens cannot hold every observed example
(max32768 input tokens/rank at GAS1). Retain those rows. Candidate census now
includes8/4/2/1 ranks, with64K on4 ranks the first long-context qualification
candidate and128K on2 ranks a possible follow-up. This supersedes treating8
ranks as a fixed batch choice; the global token budget remains262144.

Each local B200 reports183359MiB (~179GiB). For9,093,567,488 parameters,
FP32 weights+gradients+two Adam states total135.50GiB before sharding:33.88GiB
per rank with4 ranks,67.75GiB with2. Storing one BF164096-wide layer input for
each of36 checkpointed layers adds18GiB at64K tokens/rank or36GiB at128K.
These are partial memory estimates, excluding gathered weights, temporary
activations, communication and optimizer workspace.64K looks plausible but is
not measured;128K needs qualification.256K on one rank exceeds179GiB from
those two terms alone (~207.5GiB), so it does not fit this implementation with
ordinary per-layer checkpointing and no offload/sequence parallelism. The HF
configuration's262144-position limit is not a measured training capacity.

Validation update:54 relevant trainer/LR/export regression tests pass, followed
by12 Prelude tests including exact CPU DCP optimizer restart. The sidecar writer
now tolerates absent `total_steps` on lightweight test states when cycle sampling
is off; actual Prelude states still require and record the exact update count.
Repository-wide OKF validation reports two unrelated pre-existing oversized
concepts (`request-shared-eval-scheduler.md`, `xxl-wide-fast.md`) and14 existing
link warnings; no new Prelude conformance error was reported.

Latest preparation observation: 115,350,000 of408,412,700 rows converted in2307 verified shards; longest stored sequence43,045 tokens. This remains in progress. The end-to-end synthetic fixture additionally verifies duplicate preservation, shard resume, checksum corruption rejection, full assembly and exact partial-tail packing.


### User-selected 32K candidate and overlength policy (2026-11-30)

**Supersedes** the earlier requirement to retain every overlength example in
training, the64K/fewer-rank recommendation, and the briefly discussed16K default.
The user explicitly permits dropping overlength responses/examples and then
requested testing32K. Candidate:32768 packed input tokens per rank,8 GPUs,
GAS1, global budget262144. Attention remains causal and loss target-only.
GPU fit has not been measured: all eight GPUs remained occupied at this check.
Qualify both dense32K packs and individual near32K examples, comparing no
activation checkpointing with checkpointing as required.

The immutable full conversion remains intact. The CPU handoff now assembles
that full epoch and then uses `scripts/select_prelude_length.py` to create
`data/sampled_dfm15_prelude_32k`, an ordered index view sharing the original
token store. It drops whole rows with `inst_len + resp_len - 1 > 32768`
(including explicit EOS in the shifted-length accounting), never truncates
responses, retains duplicate occurrences, and records original epoch row IDs.
`length-selection.json` reports retained/dropped rows and supervised tokens,
including source-category breakdowns. Exact packing is then replayed for8 ranks
and GAS1 on the retained rows; the LR endpoint must use that new census.
Selected metadata remains unqualified until the GPU pilot passes.

Boundary/duplicate/provenance/counting checks pass in
`tests/test_prelude_length_selection.py`. The existing256-worker safe conversion
continues unchanged; only its waiting CPU assembly/selection handoff was restarted.

### Authorized GPU qualification window (2026-11-30, in progress)

The user authorized suspending Micro, qualifying Prelude, and resuming Micro.
`scripts/run_prelude_gpu_window.py` owns a distinct control-root hold and requests
Micro step491750, retaining the existing scheduler training row and GPU lease.
It uses the existing supervisor and cooperative CUDA offload, then runs disposable
8-rank Prelude jobs with automatic restore in `finally`. Receipts and logs live
in `logs/repairs/prelude-dfm15-sft-20261130/gpu-window`. This is a qualification
window, not permission to launch the production Prelude epoch. No Prelude CUDA
fault/offload smoke is allowed alongside the offloaded Micro process.

`scripts/qualify_prelude_gpu.py` imports the actual downloaded weights, checks a
completed conversion shard's checksums, and exercises32K real packs, one32K
sequence, and densely supervised packs. It first tries no activation
checkpointing, then full checkpointing if needed; the intended pilot has100
updates with a fresh-process disk-checkpoint restart at50. Fit and stability
remain unproven until the receipts say passed. Its10000-step schedule endpoint
is a disposable test setting; production must use the exact final epoch census.

A native optimizer correctness fix converts Prelude FSDP SUM gradients to the
supervised-token mean before clipping and AdamW. Existing architectures retain
their previous scaling. This makes AdamW epsilon exact as well as its clipping
threshold; scale invariance alone is insufficient for the requested recipe.

First GPU attempt: the uncheckpointed32K real pack exhausted178.39GiB devices
before its first update. Full composable checkpointing then failed with a
recomputed-tensor metadata mismatch, so it provides no fit result. Micro was
restored from memory, with the same rank identities, and advanced beyond491750.
Receipts are in the first `gpu-window` directory. Prelude blocks now select the
existing explicit non-reentrant checkpoint wrapper (used by HRM v2) instead of
the composable wrapper. A packed CPU forward/gradient equivalence test passes.
The retry has separate receipts under `gpu-window-explicit`; it skips the known
uncheckpointed failure. CPU DCP tests must use `CUDA_VISIBLE_DEVICES=''`:
otherwise PyTorch's CPU writer can initialize CUDA on an occupied production GPU.
With CUDA hidden, all7 original Prelude tests pass, plus the new checkpoint test.

### Selective checkpoint fit and window limit (2026-11-30)

The user permitted keeping a GPU window open for up to15minutes to avoid
repeated suspension cycles, and rejected full-block checkpointing as overly
conservative given180GB GPUs. The explicit-checkpoint retry passed all three
fit cases on8 GPUs: full checkpointing peaked39.56GiB allocated and78.33GiB
reserved. Its real-pack pilot sustained approximately3.4s/update before it was
intentionally stopped to test a less aggressive configuration.

`activation_checkpointing: alternating` checkpoints blocks0,2,...,34 (18 of36),
using the same explicit wrapper and preserving parameter names. CPU packed
forward/gradient equivalence passes for both full and alternating modes.
Alternating passed real-pack, individual32K and dense-target fit: worst-rank
peak120.97GiB allocated,150.33GiB reserved, minimum26.04GiB CUDA free. The32K
sequence update took3.74s versus5.72s with full checkpointing; dense targets took
3.57s versus4.17s. These are short fit measurements, not convergence claims.
The100-update pilot is running on alternating checkpointing. Its disk restart
compares the next loss/LR/gradient norm with an uninterrupted reference update;
FA4 backward is not bitwise deterministic, so gradient norm allows2% tolerance.

`scripts/continue_prelude_selective_window.py` transferred ownership of the
existing hold and stopped only the disposable full-checkpoint pilot/orchestrator.
Micro remains offloaded at491950 in the same window. The owner enforces an
absolute cutoff13minutes after offload, reserving two minutes for cleanup and
production restore; its `finally` requests the existing supervisor's restore.
No extra production suspend/resume cycle was used for selective testing.

All408,412,700 sampled rows now have completed conversion receipts across8169
shards. The converter is performing its final checksum sweep; assembly,
32K selection and the final exact packing census remain pending that sweep.

### Qualification completed; Micro resumed (2026-11-30)

**Supersedes pending pilot/restore claims above.** Alternating checkpointing
completed100 optimizer updates at32K/rank,8 ranks, GAS1, global budget262144.
A sharded102GiB model/AdamW checkpoint at50 was loaded in a fresh process;
update51 matched the uninterrupted loss/LR/gradient-norm reference and training
continued through100. Median steady real-pack update was2.773s across the slowest
rank (approximately94,526 input-token budget/s); worst peak120.97GiB allocated,
150.33GiB reserved, minimum25.37GiB CUDA free, including the restart.

An additional two-layer Qwen3 test compared the actual8-rank BF16/FA4/FSDP path
with HF FP32 on identical examples and unequal supervised-token counts. Logit
maximum absolute error was0.00823, global mean-loss difference0.000143, and
relative gradient L2 error1.049%; FP32 masters, reductions and AdamW states were
verified. This complements the prior full-snapshot CPU logits/import test; it
is not a full9B-model GPU gradient comparison. The pilot repeated fixed real
packs and synthetic32K/dense-target stress during early warmup. It does not
establish convergence or stability at the peak1e-4 learning rate.

Micro resumed **from memory with the same eight rank PIDs** after the window,
advanced from491950 beyond492000, and all GPUs showed active training. No disk
fallback occurred. Offload-to-verified-resume duration was about13.1minutes,
within the authorized15-minute window (including offload remains under15minutes).
The final machine-readable receipt is
`logs/repairs/prelude-dfm15-sft-20261130/gpu-window-explicit/report.json`.
The qualification recipe now selects `activation_checkpointing: alternating`.

Ten focused CPU tests pass. OKF validation has only the previously recorded two
unrelated oversized pages and14 existing link warnings. Conversion is now fully
checksum-verified:408,412,700 rows,139,691,134,051 shifted input tokens and
50,291,221,274 supervised tokens before length selection. CPU assembly is active;
32K whole-example selection, exact packing census, isolated Prelude CUDA recovery
qualification, HF/vLLM serving verification and final scheduler preflight remain
before production admission. Selected metadata remains unqualified meanwhile.

### Remaining memory-tuning lever (2026-11-30)

The user asked whether six or fewer checkpointed blocks could fit. The measured
runs already use native FSDP2 `fully_shard`, BF16 computation, FP32 masters and
reductions, FA4, compilation and target-only256-token head chunks recomputed in
backward. This head uses compiled linear projection/cross-entropy; it is not a
specialized fused linear-cross-entropy kernel that avoids chunk logits entirely.

A relevant confound in the earlier linear memory estimate: the default
`fsdp_reshard_after_forward` equals whether a block is checkpointed. Thus
uncheckpointed blocks retain gathered parameters through backward. Explicit
`fsdp_reshard_after_forward: true` can release those copies independently of
activation checkpointing, at the cost of additional all-gathers. Six and four
checkpointed blocks with full forward resharding are unmeasured candidates;
the earlier175GiB estimate for six does not establish that six cannot fit.
Any comparison must report throughput as well as peak memory. No new GPU
window was launched for this inspection.

### Requested 6/3/0 resharding comparison (2026-11-30, running)

The user explicitly requested testing6,3,0 checkpointed blocks with resharding.
`every_sixth` selects layers0,6,12,18,24,30; `every_twelfth` selects0,12,24.
All candidates explicitly set `fsdp_reshard_after_forward: true`, including the
root unit. The disposable comparison repeats real/individual32K/dense-target
cases three times each (nine updates), with the first cycle treated as warmup.
Eleven Prelude CPU tests pass, including exact sparse checkpoint selection.
`scripts/run_prelude_reshard_comparison.py` owns a distinct hold and the existing
supervisor's cooperative offload/restore, with a13-minute work cutoff after
suspension readiness and cleanup/restore time reserved within15minutes.
Receipts live under `logs/repairs/prelude-dfm15-sft-20261130/gpu-window-reshard630`.
Results are not yet known; the18-block candidate remains the100-update-qualified
configuration until this comparison and any necessary follow-up finish.

### 6/3/0 comparison completed (2026-11-30)

**Supersedes the pending comparison and earlier memory estimates.** All three
candidates used37 FSDP2 units with explicit forward resharding,32K/rank,8 ranks,
GAS1 and the same real/individual32K/dense-target cases. Six checkpointed blocks
passed all9 updates on every rank. Worst peak allocated164.742GiB, peak reserved
174.525GiB. Median slowest-rank timings after the first cycle: real2.375s,
individual32K3.295s, dense-target3.215s. This is about14% less time per real-pack
update than the prior18-block configuration's2.773s, with less memory headroom.

Three checkpointed blocks completed the real pack (169.371GiB peak allocated)
but OOMed on the next individual32K sequence:174.98GiB allocated, only about
1GiB free when requesting another2GiB. Zero OOMed before its first real-pack
update completed (171.52GiB allocated,4.21GiB cached-but-unused,768MiB request).
These failures apply to the tested allocator/configuration; they do not prove
that further implementation or allocation changes could never make them fit.

Micro resumed from memory with its original ranks, advanced beyond493150, and
the owned hold was removed. The window lasted about4.25minutes including
suspension/offload/restore, under the15-minute allowance. Detailed receipts:
`logs/repairs/prelude-dfm15-sft-20261130/gpu-window-reshard630/report.json`.
Six with full resharding is recorded as the next extended-pilot candidate;
its nine-update comparison does not replace the prior18-block100-update/restart
qualification. The production recipe has not yet been switched to six.

Real-pack length audit: reconstructing the exact qualification selection from
checksum-verified shard length arrays gives per-rank maximum shifted input
lengths3047,2546,1216,4322,2205,2419,3047,3022 tokens. Each32K pack contains73–139
real samples plus1–31 padding tokens. Thus the overall longest real sample was
4322 tokens; zero-checkpoint OOM was already observed with short packed samples,
not a16K/32K individual sample. Evidence:
`logs/repairs/prelude-dfm15-sft-20261130/gpu-window-reshard630/real-pack-lengths.json`.

### Completed census and epoch-time estimates (2026-11-30)

CPU assembly,32K whole-example selection and exact packing census have finished.
The32K-selected epoch contains408,412,482 rows,139,683,288,259 input tokens and
50,283,565,883 supervised tokens;218 whole examples were excluded. Exact8-rank,
GAS1 packing at262144 tokens/update yields534425 optimizer updates. At the
six-checkpoint measured real-pack2.37493s/update, this extrapolates to14.69days
of training compute, excluding evaluation, checkpointing and downtime. It is
an extrapolation from fixed packs, not an end-to-end epoch benchmark.

The user's subsequent “6K” is ambiguous between a6144-token sample cap and six
checkpointed blocks; clarification was requested before changing configuration.
A read-only6144-cap audit found408,192,969 retained rows,137,899,694,677 input
tokens,49,513,133,463 supervised tokens, and219,731 dropped rows. The ideal
packing lower bound is526046 updates (14.46days at that measured speed);
actual packing census for this cap has not been run and no6K dataset was selected.
Evidence: `packing-candidates.json`, `length-selection-32k.json` and
`6k-length-counts.json` under `logs/repairs/prelude-dfm15-sft-20261130`.

### User clarification:16K sample cap (2026-11-30)

The user corrected “6K” to **16384 tokens per individual sample**. This
supersedes the32K sample-admission limit, not the32768 packed input tokens per
GPU or262144 global input-token budget. The selected16K view has been materialized
at `data/sampled_dfm15_prelude_16k`, preserving original order/multiplicities and
sharing the immutable token store. It retains408,409,857 rows,
139,629,172,096 input tokens and50,248,205,282 supervised tokens, and drops2843
whole overlength examples without truncation. The qualification/proposal data
paths and sample-length policies now point to this view. Exact packing census
is running; admission remains blocked on the outstanding GPU/scheduler checks.
The earlier6144 audit was exploratory and is not the selected policy.

### User reverted to32K (2026-11-30; current policy)

**Supersedes the preceding16K selection decision.** The user explicitly said
“let's keep it at32K then.” Both sample admission and per-GPU packed capacity
remain32768 tokens;8 GPUs and GAS1 retain262144 global capacity. Configurations
again select `data/sampled_dfm15_prelude_32k`; the exact completed census of534425
updates now fills `training_total_steps`/the LR endpoint. The selected epoch has
139,683,288,259 input tokens and50,283,565,883 supervised tokens. At the measured
six-block2.37493s/update, estimated compute is14.69days on8 B200 GPUs, excluding
evaluation/checkpoint downtime and dataset-dependent throughput variation.
The obsolete16K packing scan was stopped by its verified process identity;
the isolated16K index view and its counts remain exploratory artifacts only.
The six-block extended pilot and other production-admission checks remain pending.

50K-update planning calculation:50000/534425 is9.356% of the selected epoch,
with13.1072B input-token capacity and roughly4.70B supervised tokens if the
prefix follows the epoch-average mix. At measured six-block speed this is
32.99 compute hours, excluding overhead. After5000 warmup updates the cosine
schedule remains near peak at50K (9.8405e-5). These calculations do not establish
quality gains: the disposable pilot repeated fixed packs and is not a held-out
convergence test. Early held-out comparisons against step0, especially at5K,
10K,25K and50K, would distinguish instruction-format adoption from downstream
reasoning/language gains; these boundaries are a recommendation, not newly
published scheduler jobs.

### First50K scheduler preparation (2026-11-30)

The user authorized the first50K after Micro's current500K segment. See the
[concrete handoff and launch gates](prelude-mimir-sft-50k-schedule.md). This
supersedes the preceding recommendation-only status of the evaluation boundaries.
The six-block extended native pilot is scheduled before production admission;
its result remains pending. The full-epoch LR endpoint remains534425.

The first50K extension is now published and verified:11027 pending rows,
Micro's active claim unchanged, and the administrative fence released. See
the linked handoff runbook for receipts and the still-pending qualification gate.

### 550K retry (2026-11-30)

The user moved the handoff to Micro550K after the serving-finalizer failure.
CUDA13.2 nvcc is now exposed to Prelude serving and passed a CPU-only B200
compile/link check. The201-update native pilot has verified finite metrics and
suspend/resume/restart receipts; only serving/admission must rerun. The new
550K handoff is published with Micro600K as the post-Prelude continuation; see
[the retry receipts](prelude-mimir-sft-50k-schedule.md).

### Sixteen-GPU16K fit test (2026-11-30)

The requested Mimir2 test passed30 updates on all16 GPUs with zero transformer
blocks checkpointed and all37 FSDP units retaining weights after forward.
Worst memory112.677GiB allocated/131.629GiB reserved; real-pack median1.472s
per update at262144 global tokens. XXL-wide remains explicitly paused; the
DFM production schedule is unchanged. See [the full qualification record](prelude-mimir2-16k-qualification.md).


## Public final-checkpoint descendants audited 2026-12-01

User clarified that comparison candidates must descend from the final Prelude
checkpoint, including further pretraining and preference/RL stages, rather than
merely carry the Prelude name.

Hugging Face model API LFS metadata confirms that `prelude-base` revisions
`bc971693b7c3a0928d88aaac758aa56f9ff20b72` (our snapshot),
`4eafcf909c431ef4fff6c84e849a58bd4cb99dc1` (published SFT parent), and current
`main` have identical `model.safetensors` SHA256:
`b96c999fd1ec4b314f6c383331fdb76751b90d6ca3702cb4dc609aaec6aeb1b1`.
This verifies weight-file identity from repository metadata, not a local download
of all three files. The base card identifies final as stage2-step_1192093.

- [SFT ablations](https://huggingface.co/openeurollm/prelude-sft-ablation-all-data):
  four variants (all-data, minus-dolci-think, minus-dolci-instruct,
  minus-euromultisynth), explicitly pin the matching final base revision.
  All-data main is step 47,942, two epochs; intermediate branches are available.
- [DPO ablations](https://huggingface.co/openeurollm/prelude-dpo-ablation-all-data):
  four descendants (all-data, minus-dolci-think, minus-dolci-instruct,
  minus-dolci-instruct-antidegen). All-data finishes at DPO step 1,962.
- [BSC function-calling model](https://huggingface.co/langtech-innovation/Prelude-9B-fc-evo-2611):
  explicitly starts from final stage2-step_1192093; SFT, GSPO, rejection-sampling
  fine-tuning, then GSPO. Card says access is gated.

Do not treat Propella v0.2 or EU-Synthetic-SFT as verified final-base descendants:
they name prelude-anneal300b-256k-rope20m-cont, whose short card does not identify
the final pretraining step. Marianna midtrain-v1 likewise lacks an exact base
revision in its card. The separate stage5 midtraining release explicitly has d1
and d2 cooldown branches, with d1 referencing iter0989075; Ting uses d2. Generic
base_model metadata is insufficient to resolve these cooldown lineages.
Raw cards retained under logs/analysis/prelude-public-descendants-20261201/.


## Low-LR 5K comparison — 2026-12-01

Completed low-LR quick eval beats high-LR 5K on all 16 benchmark rows.
Scores extracted from Mimir2 low-run step_5000 merged_metrics.json files;
raw receipt and comparison retained in logs/analysis/prelude-0k-5k-10k-20261201/
(low-lr-5000-merged.json and low-vs-high-5000.json).
Both runs start at the same base; schedules differ in peak LR AND warmup
(low 2e-5/1000 updates versus high 1e-4/5000), so this is evidence for the
lower-LR recipe, not an isolated peak-LR causal experiment. Baseline standard
MCQ zeros reflect invalid format, not zero knowledge. TriviaQA F1 remains
format-sensitive; this comparison does not independently audit semantics.

| Task | Base | High 5K | Low 5K |
|---|---:|---:|---:|
| log_root/standard_shards/MMLU | 0.00 | 60.62 | 70.18 |
| log_root/standard_shards/GSM8k | 19.18 | 69.60 | 84.61 |
| log_root/standard_shards/HellaSwag | 0.00 | 69.56 | 80.28 |
| log_root/standard_shards/ARC | 0.00 | 77.47 | 86.26 |
| log_root/standard_shards/Winogrande | 0.00 | 63.77 | 71.03 |
| log_root/standard_shards/BoolQ | 0.00 | 84.68 | 88.99 |
| dfm_log_root/triviaqa | 35.63 | 37.63 | 57.89 |
| dfm_log_root/arc_easy | 48.32 | 82.95 | 95.08 |
| dfm_log_root/arc_challenge | 52.99 | 68.94 | 87.37 |
| dfm_log_root/openbookqa | 46.00 | 70.60 | 83.20 |
| dfm_log_root/commonsense_qa | 43.24 | 67.32 | 77.15 |
| dfm_log_root/socialiqa | 32.45 | 66.63 | 77.58 |
| dfm_log_root/piqa_en | 65.61 | 71.00 | 80.14 |
| dfm_log_root/boolq | 5.35 | 85.38 | 88.72 |
| dfm_log_root/winogrande | 42.42 | 63.89 | 65.82 |
| EuroEval/trivia-et | 23.67 | 24.17 | 31.50 |


## Low-LR 10K quick results — 2026-12-01

All 77 scheduler rows completed. Extracted merged task metrics into
`logs/analysis/prelude-0k-5k-10k-20261201/low-5k-10k.json`; raw
receipt is `low-lr-10000-merged.json` in the same directory.

| Task | Low 5K | Low 10K |
|---|---:|---:|
| log_root/standard_shards/MMLU | 70.18 | 69.73 |
| log_root/standard_shards/GSM8k | 84.61 | 82.56 |
| log_root/standard_shards/HellaSwag | 80.28 | 80.08 |
| log_root/standard_shards/ARC | 86.26 | 87.20 |
| log_root/standard_shards/Winogrande | 71.03 | 70.80 |
| log_root/standard_shards/BoolQ | 88.99 | 88.87 |
| dfm_log_root/triviaqa | 57.89 | 48.95 |
| dfm_log_root/arc_easy | 95.08 | 95.41 |
| dfm_log_root/arc_challenge | 87.37 | 88.05 |
| dfm_log_root/openbookqa | 83.20 | 84.60 |
| dfm_log_root/commonsense_qa | 77.15 | 77.89 |
| dfm_log_root/socialiqa | 77.58 | 77.89 |
| dfm_log_root/piqa_en | 80.14 | 81.66 |
| dfm_log_root/boolq | 88.72 | 88.56 |
| dfm_log_root/winogrande | 65.82 | 67.01 |
| EuroEval/trivia-et | 31.50 | 26.00 |


## Low-LR TriviaQA answer audit — 2026-12-01

Full 17,944-question paired audit of low-LR 5K and 10K verifies identical IDs,
questions, aliases and per-shard eval settings, all 16 shards successful, and
exact reproduction of stored rounded Inspect word-set F1. Official F1 drops
57.89→48.95, while accepted-alias presence is 60.81→60.79 and optimistic
alias-adjusted F1 is 63.86→63.91. Responses >8 words rise 11.38%→28.29%.
The 9,598 alias-retained pairs account for -7.35 of the -8.94 F1 points.
Alias losses 1,314 nearly balance gains 1,310. Ninety stratified examples
reviewed: verbosity, genuine factual changes in both directions, and lexical
variants all occur. This audit supports a primarily format-driven aggregate
drop, not demonstrated net factual collapse; alias presence is not semantic
accuracy. Official scoring was not modified. Reproducible scripts, raw paired
answers, receipts, sample reviews and report are under
`logs/analysis/prelude-low-triviaqa-20261201/`.


## Low-LR GSM8K / Estonian Trivia audit — 2026-12-01

Saved answer audit matches all 1,319 GSM8K prompts/golds. Correct counts
1116→1089, invalid51→94, valid wrong152→136. Net correct change decomposes
as -35 against invalid outputs and +8 against valid wrong outputs. Inspection
confirms correct prose/unparseable escaped currency and percentage answers, plus
real errors. Conservative boxed currency/percent stripping rescues10→20 correct
answers diagnostically. Saved-output token lengths at/above512:12 at each step;
no evidence of increased cap hits. Official scoring unchanged.
Estonian Trivia is four-choice accuracy, not open-answer F1:31.5→26.0.
Ten60-draw iterations reuse prompts.375 unique outgoing request payloads match
exactly across checkpoints excluding model IDs; both temperature0/max_tokens10.
No failed instances reported, but response text was not recovered from retained
EuroEval/proxy artifacts; option correctness versus extraction remains unresolved.
Full report and receipts: logs/analysis/prelude-low-gsm-et-20261201/.


## Low-LR base through 25K quick evaluations — 2026-12-02

Extracted all 16 task metrics at base/5K/10K/15K/20K/25K into
`logs/analysis/prelude-0k-5k-10k-20261201/low-base-through25k.json`;
raw 15K–25K merged receipts retained as `low-lr-15k-25k-merged.json`.
Base standard MCQ zeros are invalid-answer-format failures. TriviaQA raw F1
is format-sensitive (see preceding paired audit); changes are not direct
measurements of factual retention.

| Task | Base | 5K | 10K | 15K | 20K | 25K |
|---|---:|---:|---:|---:|---:|---:|
| log_root/standard_shards/MMLU | 0.00 | 70.18 | 69.73 | 70.23 | 70.08 | 70.38 |
| log_root/standard_shards/GSM8k | 19.18 | 84.61 | 82.56 | 84.69 | 84.61 | 86.96 |
| log_root/standard_shards/HellaSwag | 0.00 | 80.28 | 80.08 | 82.54 | 84.13 | 85.31 |
| log_root/standard_shards/ARC | 0.00 | 86.26 | 87.20 | 86.52 | 86.95 | 86.60 |
| log_root/standard_shards/Winogrande | 0.00 | 71.03 | 70.80 | 74.98 | 74.19 | 74.59 |
| log_root/standard_shards/BoolQ | 0.00 | 88.99 | 88.87 | 87.86 | 89.30 | 89.14 |
| dfm_log_root/triviaqa | 35.63 | 57.89 | 48.95 | 55.45 | 54.79 | 54.90 |
| dfm_log_root/arc_easy | 48.32 | 95.08 | 95.41 | 95.16 | 95.58 | 95.58 |
| dfm_log_root/arc_challenge | 52.99 | 87.37 | 88.05 | 88.14 | 88.23 | 87.12 |
| dfm_log_root/openbookqa | 46.00 | 83.20 | 84.60 | 84.40 | 86.20 | 86.40 |
| dfm_log_root/commonsense_qa | 43.24 | 77.15 | 77.89 | 79.20 | 78.79 | 79.61 |
| dfm_log_root/socialiqa | 32.45 | 77.58 | 77.89 | 77.12 | 76.41 | 76.15 |
| dfm_log_root/piqa_en | 65.61 | 80.14 | 81.66 | 83.79 | 85.42 | 83.62 |
| dfm_log_root/boolq | 5.35 | 88.72 | 88.56 | 88.62 | 89.27 | 88.96 |
| dfm_log_root/winogrande | 42.42 | 65.82 | 67.01 | 67.13 | 69.61 | 68.67 |
| EuroEval/trivia-et | 23.67 | 31.50 | 26.00 | 23.67 | 24.00 | 27.83 |

### Two-pass qualification, 2026-12-05

This separate ablation uses 0–11 once, 12–23 twice with shared parameters,
and 24–35 once. Optional diagonal injection consumes the saved layer-11
output only on the second visit. Qualification alpha is fixed per trial.
The original unlooped training continues independently.

CPU receipts under `logs/qualification/prelude-loop-150k` cover the actual
150K HF export (seven-token BF16 forward), reduced-width 36-block tests,
and two-rank CPU FSDP2 gradient parity. The plain loop matches an independent
48-layer Qwen3 reference including cached decode on the small fixture.
Injected generation still requires a loop-aware runtime.

The disposable GPU harness and config are staged on shared Mimir2 storage
under `/work/mimir/HRM-Text/logs/qualifications/prelude-loop-150k-20261205`.
During an available scheduled window launch from its code directory with the
existing two-node torchrun launcher. Use scripts/qualify_prelude_multinode.py,
--config ../config.json, the original prelude-mimir2-16k-20261130/shard,
and distinct --output directories per variant. Compare --loop off, plain,
and injected, fixed --alpha 1, --steps 30, --max-sample-tokens 16384.
Compare matched real, long and dense packs after compile warmup. The GPU fit
harness uses 150K HF weights with fresh AdamW for timing, not a production
optimizer/cursor continuation. Native distributed restart and production
branch migration require independent qualification before training.

On December 5 the two-node 30-update off/plain/injected GPU qualification
was armed on Mimir2. The DFM watcher polls for the all-three-passed receipt
before starting Qwen3.5-9B then Gemma-4-E4B-it on available GPUs. Each
external comparison has its own 1,045-inference-job full plan. Both pinned
templates passed CPU equivalence against native no-thinking rendering.
Controllers and snapshot identities are in
`logs/repairs/loop-then-baselines-20261205`. Waiting controllers do not
reserve GPUs or interrupt existing training.

Later on December 5 the user approved running the three fit trials on the
available eight DFM GPUs first. GAS2 uses virtual ranks r and r+8, maintaining
16K inputs per pack and 262,144 per update. The local evaluation controller
now waits for all three eight-rank completion receipts before Qwen then Gemma.
The independent Mimir2 sixteen-rank qualification remains queued. Trial logs
and receipts are in `logs/repairs/loop-then-baselines-20261205`.

Four total shared-middle traversals (72 logical blocks) on DFM 8×178.39 GiB,
GAS2 with 16K inputs/rank: checkpointing physical middle blocks 12,13,15,16,
18,19,21,22 passed all 30 updates for both plain and injected loops. Peak
allocated across ranks was 166.3/167.2 GiB and mean slowest-rank time for
updates 4–30 was 5.52/5.54 s. All 12 checkpointed gave 130.7/131.6 GiB and
6.10 s for both. Six alternating middle blocks OOMed for both. The eight-block
configuration has little allocator headroom on some packs. These are fit
trials with fresh AdamW on repeated real, long and dense packs from 150K
weights. They do not measure convergence. Logs are in
`logs/repairs/loop-then-baselines-20261205/8gpu-four-*`.

### Mimir2 qualification after the 250K evaluations (2026-12-06)

The boundary-specific controller supersedes the December 5 idle-GPU watcher.
On Mimir2 its directory is
`/work/mimir/HRM-Text/logs/qualifications/prelude-loop-after-250k`.
It waits for the 250K production boundary, holds the continuation while the
1,045 evaluation jobs reach terminal status, and runs after the 300K training
row claims the window and both nodes release their GPU clients. It supports
both a CUDA-offloaded trainer and the production scheduler's 250K disk fallback.

The disposable trials reuse the evaluated 150K HF weights and fresh AdamW.
The five trials are unlooped, two middle passes plain and injected, and four
middle passes plain and injected. Each uses 16 ranks, 16K inputs per rank,
and 30 updates. The controller records each trial outcome and releases its
own hold once both nodes drain, including after a trial failure. It records
production progress past 250K in `resumed-250k.json`. The `armed.json` receipt
confirms scheduling only. [Controller](../../logs/repairs/prelude-loop-250k/arm.py)

## Mimir2 decontaminated low-LR run (2026-12-06)

The requested successor to the original 250K evaluations and looping qualification is a fresh, unlooped low-LR run from the same Prelude base snapshot. The current two-node config uses 1,000 warmup updates, peak LR 2e-5, final LR 2e-6, one packed epoch, 262,144 global input tokens, and a 16,384-token sample limit. The earlier plan to continue the original low-LR arm immediately after qualification is superseded.

The original Prelude conversion preserved row order and multiplicity. The [epoch projection](../../logs/repairs/prelude-decontaminated/project_epoch.py) checks the original conversion's input file identities, reconstructs the removal mask, and matches each retained instruction span, response span and category against the published decontaminated epoch. It then applies the existing 16K length limit in Prelude token space. The new indices select 405,321,551 examples and 138,953,113,134 input tokens. Mimir2 already has the verified Prelude token backing. The [remote scheduler preparation](../../logs/repairs/prelude-decontaminated/prepare_mimir2.py) assigns separate checkpoint, evaluation, publication, backup, and W&B destinations. The [qualification handoff](../../logs/repairs/prelude-decontaminated/after_qualification.py) requires a complete original 250K checkpoint and the qualification release before starting the new plan.

The 16-rank packing census gives **531,827 optimizer updates**, 2,579 fewer than the original low-LR epoch. Both Mimir2 hosts can read the transferred indices and token backing. The resolved trainer loaded a packed batch in the CPU preflight. The isolated plan contains full evaluations every 50K and at the final update.

At the December 6 250K handoff, all five looping trials passed. The remote evaluation worker started, but its SSH launch kept the handoff script waiting. At 22:38 CET the coordinator and backup process were started against the existing worker. The new trainer advanced to update 31 by 22:41 CET. The handoff script now detaches the SSH client when launching the remote worker.

See [four-pass Prelude controls and the ten Qwen arms](qwen35-dfm16-arms.md) for the December 8–13 continuation.

## HLE text-only comparison (December 9, 2026)

On the same 2,158 text-only HLE questions, decontaminated Prelude 100K scored 137 correct (6.35%) and released Mimir v1.8 scored 111 (5.14%) with the local Gemma 4 E4B-IT judge. Both answered 42 correctly; Prelude alone scored 95 and Mimir alone scored 69. Each had three empty responses counted as incorrect. The earlier judge selection from a reused server log was invalid. Only the corrected runs with the explicitly pinned Gemma snapshot contributed verdicts. [Per-question predictions, verdicts and totals](../../logs/repairs/hle-mimir-prelude100k/corrected/)

Qwen3.5-9B in non-thinking mode scored 108/2,158 (5.00%) and Gemma 4 E4B-IT in non-thinking mode scored 86/2,158 (3.99%) on this same text-only comparison. Both used the same pinned local Gemma judge, including for Gemma’s own responses.


## Private decontaminated 250K export, December 14

[OdenseNLP Prelude 9B SFT 250K](https://huggingface.co/schneiderkamplab/OdenseNLP-Prelude-9B-SFT-250K/tree/d0bbf3de3594d38700cc3755da3d52219ca3afa1) is the private non-EMA evaluation export from prelude-sft-lr2e5-decontaminated-dfm at step 250,000. The [upload receipt](../../logs/repairs/odensenlp-prelude-250k/verified.json) covers the 399-tensor FP32 safetensors file, adapted tokenizer, chat template, configuration, generation settings and card. Remote file sizes and hashes matched. The training state and scheduler receipt remain local.

## Public release, December 14

This supersedes the earlier private visibility. [OdenseNLP Prelude 9B SFT 250K](https://huggingface.co/schneiderkamplab/OdenseNLP-Prelude-9B-SFT-250K) is public and ungated at revision 58b754c3fee0906fbf53cbb5611aa5f4ac8262ce. Anonymous access to the card and [439 scores](https://huggingface.co/schneiderkamplab/OdenseNLP-Prelude-9B-SFT-250K/blob/main/evaluation-250k.csv) was verified. The macro mean is 71.62 excluding BFCL v2 and DFM generative idioms. DaLA and GEC together account for 142 of the 171 DFM metrics.
