---
type: Runbook
title: Fixed-membership multi-node CUDA suspension
description: Opt-in global rank quiescence, SSH-controlled offload and restore, and qualification-gated scheduler integration.
tags: [training, multinode, cuda, checkpointing, operations]
status: draft
last_updated: 2026-12-22
confidence: high
---
# Fixed-membership multi-node CUDA suspension

Implementation is opt-in and **not enabled for current production**. The
current XXL-wide segment and the sixteen-GPU evaluation deployment use disk
handoffs until hardware/state qualification passes. See the
[continuation runbook](xxl-wide-dfm15-mimir2-continuation.md) and
[eval integration](sqlite-multinode-evaluations.md).

## Protocol

`training_suspend/runtime.py` retains its single-node default. Multi-node
requires `TRAINING_SUSPEND_MULTINODE=1`; CUDA additionally requires the
launch-time NCCL checkpoint shim. Membership must match LOCAL_WORLD_SIZE on
every host. CUDA job handles must match within each host; a separate native
job handle is created on every instance before torchrun initializes CUDA.

Global-rank readiness/resume filenames replace PID-only names for multi-node
jobs, because different containers can have identical PIDs. Receipts include
host, boot ID, start ticks, rank, launch ID, generation and optimizer step.
The single-node controller explicitly rejects a multi-node launch.

`training_suspend/multinode.py` controls nodes over scoped SSH. Every worker
request revalidates the host, process identities and current ready generation.
Offload locks **all** ranks before checkpointing **any** rank. An eval-admission
receipt is written only after every node reports checkpointed state and owned
GPU allocations at most64MiB per allocation. Host RAM is budgeted separately
per node, allowing reclaimable file cache but accounting for cgroup anonymous
and unreclaimable memory.

Restore checks all nodes for foreign GPU occupants and sufficient free memory,
restores all checkpointed ranks, then unlocks all ranks. No CPU resume token
is published until every rank reports running. Partial failure retains the
operation journal and permits state-aware recovery; no blind toggle or
foreign-process termination is performed. Explicit holds defer restoration.
The trainer confirms reconstructed communicators with a global collective.

`multinode_launcher.py` owns a dedicated Redis NCCL rendezvous on the private
allocation address. `multinode_launch.py` bootstraps each node's native CUDA
job handle and shared KVS. The SSH torchrun launcher supports a structured
per-node argv prefix with a node-rank placeholder. This is distinct from
starting independent single-node recovery supervisors, which is prohibited.

## Scheduler adapter and verification gates

`eval_scheduler/multinode_training.py` implements persistent train/offload/eval/
restore boundaries for explicitly configured multi-node sessions. It requires
a full-size state-parity receipt (`scope=XXL-wide-full-state`); a successful tiny
smoke cannot enable it. Session IDs tie discovered launch records to the owned
launcher, and dead launchers do not prove remote workers exited. A failed
continuous session requires ownership reconciliation before disk recovery.
This adapter has not been selected in the production plan. Before selecting it,
validate the complete offloaded-trainer/eval-worker/drain/restore interaction,
including any driver-retained zero-memory PID visibility in NVML.

The focused combined suite passed121 tests, including repeated CPU scheduler
boundaries, global lock/restore ordering, duplicate PID namespaces, partial
failures, holds, stale readiness, DCP model/optimizer/EMA comparisons and
single-node regressions. A real two-instance Gloo test passed two suspension
cycles and exact collective results with CUDA hidden. A private cross-instance
Redis PING also passed. Neither test proves CUDA driver/RDMA restore support.

## Scheduled dedicated-hardware qualification

Run-specific artifacts are under
`/work/mimir/HRM-Text/logs/repairs/xxl-wide-dfm15-mimir2-20261130`.
After the1.20M evaluations, before the next disk training segment, the scheduler
supervisor will run:

1. `multinode_gpu_qualification.py`: six-update recurrent MLP on16 GPUs with
   HSDP(2,8), AdamW/EMA, two offload cycles and exact per-rank state/loss parity.
2. If successful, `multinode_full_qualification.py`: two disposable three-update
   XXL-wide replays from1.20M, with one full-size offload/restore in the second.
   Same model/optimizer/EMA, source cursor and schedule; W&B disabled. Compare
   every native DCP model/optimizer/EMA chunk, losses, counters and final cursor.

Nominal polling budgets are600s and1800s respectively; in-flight CUDA actions
and verified process cleanup may extend those bounds. Dedicated GPU safety
checks precede both tests. Qualification never runs beside a live production
trainer. On failure, disk continuation remains selected once test processes
have drained; an interrupted qualification or live CUDA utility requires
reconciliation rather than restoring production onto uncertain hardware.
No production state is overwritten or automatically promoted by these tests.

### Continuation priority at 1.20M (2026-11-30)

User explicitly authorized completing/fixing the boundary checks while prioritizing
training if qualification cannot be repaired without intervention. The run-specific
`qualification_gate.py` now records ordinary failures as `failed_disk_fallback`.
A stale running receipt no longer permanently blocks continuation: both hosts must
first pass process inspection (including CPU-resident qualification ranks and
CUDA checkpoint utilities) and an empty NVML compute-process check. An unsafe
cleanup instead records `cleanup_required`; it must not be mistaken for a safe
failure. The gate does not kill unknown processes or promote CUDA suspension.
Five mocked success/failure/interruption/cleanup cases and remote probe syntax
passed. Hardware qualification remains pending at the future boundary.

Regression execution note: hide GPUs (`CUDA_VISIBLE_DEVICES=''`) for CPU-only
DCP comparison tests on a busy production host. PyTorch's DCP writer otherwise
tries to initialize a CUDA stream even for CPU tensors; the first rerun failed
with allocation OOM for that reason. No CUDA checkpoint/offload test was run.

## Prelude disk handoff on 2026-12-21

The opening deployment restriction describes the November rollout. For
the two December Prelude jobs, the scheduler uses the multi-node launcher.
The DFM15 280K handoff used a complete disk checkpoint, with all ranks
paused before shutdown. The backup receipt records 19 files totalling
109,140,697,469 bytes. All 13,230 old jobs are pending behind the explicit
stop. The new [DFM16 plan](../dfm16-final.md) has its own scheduler.

The old launcher waited 120 seconds on an already exited child. Calling
`Popen.wait()` inside the signal handler reentered the wait while the outer
call still held its lock. The repository launcher now unwinds the wait
before terminating and reaping the child and dedicated KVS. The CPU test
`tests/test_multinode_launcher_exit.py` covers SIGTERM and SIGINT. This
change has not been installed over the active trainers' launchers.

## NorPrelude 50K on 2026-12-22

All 16 locks succeeded. Rank 0's first CUDA checkpoint action exited 1
at 13:54 CET. The old controller discarded the captured diagnostic in
the SSH traceback, so the underlying driver error remains unknown.
The complete regular 50K checkpoint and backup survived. The bounded
scheduler recovery loop retired the generation, checked both nodes and
released the evaluation block for export. The old cluster launcher again
waited 120 seconds on shutdown.

Superseding the 2026-12-21 deployment note, both DFM16 campaigns now
load the corrected launcher and controller from their individual
`cuda-1222` directories through `suspend_entry.py` for newly started
cluster and controller processes only. Each directory includes
`entry.original`. This preserves the live trainers, frozen source trees
and scheduler authority. The controller now forwards bounded tool
output with action failures. A running cluster parent retains its
original shutdown behavior until the next launch. Qualification of
CUDA offload still requires an observed successful production cycle.

NorPrelude completed all 1,045 inference jobs. On the first cold launch,
54 GPU admission timeouts preceded server readiness. Four more waited
for generator and judge capacity while generator-only leases occupied
the GPUs. Retry only failed admission rows through the scheduler after
compatible capacity opens. All 58 passed on retry. The scheduler resumed
from disk at batch 50,001 with continuous LR on 16 GPUs while CPU
publication continued. Its second publication attempt verified 3,436
remote keys against the existing receipt. Pending teardown rows do not
gate training.

## Prelude DFM16-European 50K on 2026-12-22

The new diagnostics captured rank 0 returning “operation not supported”
from the CUDA checkpoint action after all 16 locks on driver 620.70.10.
This establishes the error for Prelude only. It does not isolate a
specific unsupported resource or establish the cause on NorPrelude.
The complete 16-shard disk checkpoint preceded the offload attempt.

Recovery completed. The scheduler exported the 50K checkpoint, completed
1,045 inference jobs including four judge admission retries, then restored
from disk with batch 50,001 and the expected LR. Both runs verified 3,436
remote W&B keys on the second publication attempt. If initial verification
times out, check the unchanged publication ID and allow the scheduler's
idempotent retry before intervening.
