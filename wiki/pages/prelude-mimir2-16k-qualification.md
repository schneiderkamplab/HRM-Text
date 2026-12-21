---
type: Runbook
title: Prelude 16-GPU 16K fit qualification on Mimir2
description: Disposable full-model measurement with no transformer activation checkpointing and no forward resharding.
status: stable
confidence: high
last_updated: 2026-11-30
tags: [prelude, multinode, fsdp, qualification]
---
# Prelude16-GPU16K qualification

The user requested testing Prelude on Mimir2 port2822 with16384 tokens/GPU,
no forward resharding and no activation checkpointing. This is a fit and
throughput experiment, not authorization to migrate production SFT or resume
XXL-wide. The production Prelude plan on DFM remains unchanged.

## Hardware ownership and transfer

Both instances were initially occupied by XXL-wide. The user had separately
requested its1170000 pause; see [the continuation runbook](model-architecture/xxl-wide-dfm15-mimir2-continuation.md).
The test waited for `control/pause-1170000.json` to record `phase=paused`, then
independently verified empty GPU process lists on both hosts. It did not clear
XXL's `control/hold` or scheduler `stop.request`. Both markers were checked
unchanged afterward, and both GPU process lists were empty after cleanup.
No CUDA offload/restore experiment was performed.

Run artifacts on both DFM and Mimir2:
`logs/qualifications/prelude-mimir2-16k-20261130/`, under the respective repo.
The remote directory contains isolated `code/`, `shard/`, `snapshot/`, and
`config.json`. The shared volume makes them available to both instances, but
each instance independently verified all300 files (18,330,274,444 bytes).
The full9,093,567,488-parameter checkpoint was transferred, not just code or a
tokenizer. All399 tensor names/shapes match the native adapter.

Pinned snapshot: `bc971693b7c3a0928d88aaac758aa56f9ff20b72`.
`model.safetensors`:18,187,181,536 bytes, SHA256
`b96c999fd1ec4b314f6c383331fdb76751b90d6ca3702cb4dc609aaec6aeb1b1`.
Use a hash of the actual bytes: the fully dereferenced physical cache basename
on DFM is a different storage identifier, not the file's SHA256. An initial
manifest using that identifier was rejected by both nodes; replacing it with
the measured local-byte hash made all checks pass. The transferred bytes
already matched the local checkpoint; no checkpoint repair was necessary.

## Tested configuration

- Two eight-B200 nodes,16 ranks, full-world FSDP2 sharding; no HSDP replica mesh.
- 16384 packed input tokens/rank, GAS1,262144 global tokens/update.
- Causal attention and target-only loss; Prelude's unchanged tokenizer/weights.
- BF16 computation through FSDP mixed precision, FP32 master parameters,
  reductions and AdamW state; compilation and FA4 enabled.
- Zero of36 transformer blocks checkpointed; forward resharding disabled on
  all37 FSDP units, verified from runtime state on every rank.
- Target-only head chunks256 and their existing loss recomputation retained.
  “No activation checkpointing” here refers to transformer blocks.
- No outer CUDA autocast, matching the native production FSDP path.
- Fresh disposable AdamW, the full534425-update clock and5000-update warmup.
  No production optimizer or checkpoint was written.

Implementation: `scripts/qualify_prelude_multinode.py`, frozen into the run
copy. CPU preflight validated all48 case/rank packs. The existing SSH torchrun
launcher launched two instances over ib0; logs confirm both mlx5_0/mlx5_7 IB
rails and cross-node GDRDMA. A sixteen-rank collective sanity check preceded
model allocation.

## Results

All30 optimizer updates passed on all16 ranks (480 rank-update records), with
finite loss and gradient norms. Cases alternate real packs, one fully
supervised16384-token sequence, and16 fully supervised1024-token sequences.
Real packs retain prompt masks and independent causal sample boundaries.
Synthetic full supervision deliberately stresses head memory; it is not the
production dataset's supervision policy.

The first update of each case is excluded from throughput summaries. Each
case below uses nine remaining updates and the slowest rank for each update.

| Case | Median seconds/update | Maximum seconds/update | Global input tokens/s |
| --- | ---: | ---: | ---: |
| Real packs |1.47197 |1.47781 |178091 |
| Single16K, fully supervised |2.01451 |2.01801 |130128 |
| Packed dense targets |1.90578 |1.90788 |137552 |

Across all ranks and all updates: peak allocated112.677GiB; peak
reserved131.629GiB. Whole launcher execution took128.0seconds including model
load, compilation/warmup and cleanup. The earlier eight-GPU32K/six-block real
pack measurement was2.375s/update; this is approximately1.61× that throughput,
with different per-rank packs and twice the GPU count. At the measured real
pack rate,50K updates extrapolate to20.44 compute hours, excluding checkpoints,
evaluations, data loading and distributed recovery overhead.

This completes the requested fit test. It does not qualify a full training run,
16-rank restart, multi-node CUDA suspension, or long-term convergence. Moving
production to this configuration requires the16K sample-admission view and
scheduler/recovery preparation; no such switch was made here.

Evidence: `report.json`, `local-verification.json`, `results/rank*.jsonl`,
per-rank configuration proofs, transfer receipts, `snapshot-mapping.json`,
`production-pause-before.json`, launch manifest and NCCL logs.


## Hybrid sharding comparison (2026-11-30)

A second disposable run changed only `fsdp_shard_degree` from null to8.
Runtime proofs on all16 ranks and37 FSDP units each verified shards0–7 or8–15
within each node and replica pairs `[i, i+8]` across nodes: a2×8 HSDP mesh.
Forward resharding remained disabled and zero transformer blocks were
checkpointed; target-only chunked head recomputation remained enabled.
The original verified snapshot and tokenized shard were reused; both nodes
verified the283-file frozen code/config manifest for this test.

All30 updates (480 rank-update records) passed with finite loss and gradient
norms. Identical first-update per-rank losses matched the full-world run
exactly; gradient norms differed by at most0.0943%, consistent with changed
reduction order rather than a gradient-normalization factor change.

| Case | Full-world FSDP seconds/update | HSDP seconds/update | Throughput gain |
| --- | ---: | ---: | ---: |
| Real packs |1.47197 |1.22557 |20.1% |
| Single16K, fully supervised |2.01451 |1.86326 |8.1% |
| Packed dense targets |1.90578 |1.64600 |15.8% |

As above, these are median slowest-rank timings over nine updates per case,
excluding each case's initial compilation/warmup update. HSDP real throughput
was213896 input tokens/s. Peak allocated memory rose from112.677 to119.029GiB;
peak reserved rose from131.629 to139.918GiB. Whole test execution including
load, warmup and cleanup took106.9seconds. The real-pack rate extrapolates to
17.02 compute hours for50K updates, excluding production overhead; this short
benchmark is not an end-to-end training ETA.

The controller verified no remaining GPU processes on either node and
unchanged XXL-wide hold/stop markers afterward. XXL-wide remains explicitly
paused; no production training configuration was changed. Full-run restart,
suspension and scheduler qualification remain outstanding.

Evidence under `logs/qualifications/prelude-mimir2-16k-20261130/hsdp8/`:
`report.json`, `local-verification.json`, all rank configuration/metric files,
transfer receipts, launch logs and preserved production-pause evidence.


## 4K sample cap with16K microbatches (2026-11-30)

The follow-up kept2×8 HSDP,16K input tokens/rank, GAS1 and all other settings,
and set the benchmark sample-admission cap to4096 input tokens. Real rows
above the cap were skipped whole, never truncated. The long synthetic case
changed from one16K sequence to four isolated4K sequences per rank; the dense
case remained sixteen1K sequences. `--max-sample-tokens` in the qualification
harness controls this benchmark cap; no production dataset was changed.

All30 updates on16 ranks passed, with all480 records finite and maximum
sample lengths at most4096. Real packs contained891 samples across the16
ranks, maximum real sample length3523, and96223 supervised tokens per global
262144-token input update. Real pack statistics changed on ranks3 and10
versus the previous16K admission run; most previously sampled rows were
already short. This is a fixed-pack throughput microbenchmark drawn from the
verified first50K-row shard, not a corpus-wide length-distribution estimate.

| Case | Median seconds/update | Global input tokens/s |
| --- | ---: | ---: |
| Real4K-capped packs |1.21182 |216322 |
| Four4K fully supervised samples/rank |1.69152 |154975 |
| Sixteen1K fully supervised samples/rank |1.64640 |159223 |

Each median uses nine slowest-rank measurements after that case's first
warmup update. Real throughput is1.1% higher than the16K-cap HSDP test, too
small a difference to establish a material improvement from this short run.
The fully supervised4K case is10.2% higher throughput than the single16K
case. Overall peak allocated119.029GiB and reserved139.918GiB were unchanged.
Both nodes were drained afterward, with XXL-wide hold/stop markers preserved.
Evidence: `logs/qualifications/prelude-mimir2-16k-20261130/hsdp8-max4k/`,
including `report.json`, `local-verification.json`, frozen code, transfer
receipts, per-rank pack/metric proofs and launch logs.
