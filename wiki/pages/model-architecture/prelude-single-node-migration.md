---
type: Runbook
title: Prelude low-LR continuation on one eight-GPU Mimir node
description: Qualified CPU state migration, preserved virtual packs, and scheduler-gated GPU qualification after Mini epoch three.
status: draft
confidence: high
last_updated: 2026-12-28
---
# Prelude single-node migration

User authorized preparation, CPU testing and queuing low-LR Prelude after
Mini-Helpful epoch3 evaluations on December3. This supersedes the earlier
unprepared/unqueued migration status in the [ablation inventory](training-ablation-inventory-20261203.md).
GPU qualification is still pending; CPU success is not a GPU fit result.

## State and invariants

Destination: Mimir port2322, `/work/mimir/HRM-Text`. Mimir2 port2822 is offline.
Source: `checkpoints/hrm/prelude-mimir-sft-lr2e5-mimir2`,
`ephemeral_step_71000`, exact global row cursor54246542. The last logged update
was71285; the unsaved285 updates will be replayed. Full source DCP ZIP CRC,
chunk coverage, tensor shapes and optimizer parameter-group coverage passed.
There are399 model parameters and399 AdamW first moments, second moments and
step counters. CPU hashes cover9975 stored tensor chunks. Prelude has no EMA:
its native AdamW configuration explicitly uses `ema: null`.

HSDP already shards each replica over8 GPUs. The migration removes one replica,
keeps8-way sharding and16384 tokens per microbatch, and changes accumulation
from1 to2. Global input capacity stays262144. Causal attention, target-only loss,
FP32 master/AdamW state, BF16 computation and all LR settings remain unchanged:
peak2e-5,1000-step warmup, cosine to2e-6 at534406. No new warmup or optimizer.

`prelude_packing_world_size: 16` preserves the original16-bin packing algorithm.
On8 GPUs, rank r processes virtual ranks r and r+8 sequentially. Every original
sample, pack and optimizer-update boundary is retained, including the partial
epoch tail. Only the last virtual microbatch signals epoch end. Resume uses the
saved row cursor; mixed historical physical-microbatch counts are not treated
as exact batch offsets. This preserves the original534406-update epoch census.

`prelude_allow_topology_migration` permits only the explicitly supported8/16
world sizes with16 virtual packs, fixed global capacity and compensating
accumulation. All other checkpoint optimizer/schedule/data contract fields
remain checked. A world-size change also requires no per-rank carry and a saved
row cursor. Future numerical trajectories may differ through reduction order;
state preservation is not a bitwise-identical-training claim.

## CPU verification

- 54 focused tests pass: Prelude model/optimizer tests, virtual packing and
  recovery, including rejection of changed LR/data/batch/invalid topology.
- CPU/Gloo DCP16→8→16 used meshes(2,8)→(8,)→(2,8), preserving small model,
  moment and step tensors exactly. This is a distributed storage proof, not a
  full-size GPU FSDP test.
- Full71000 checkpoint integrity and all stored tensor fingerprints pass on Mimir.
- Remote model/packing tests:15 passed, one export test skipped because its
  relative tokenizer fixture is absent; the same export test passed locally.
- The native AdamW recovery path now validates moments/counters without requiring
  nonexistent EMA. AdamATan2 still requires EMA. Prelude's explicitly preserved
  virtual-packing row cursor can recover despite `batch_in_epoch_exact=false`.

CPU commands must set `CUDA_VISIBLE_DEVICES=''`: the installed DCP writer can
otherwise try to initialize CUDA even for CPU tensors. An initial local CPU
checkpoint test hit CUDA allocation failure; rerunning with GPUs hidden passed.
No CUDA offload/restore fault test was run alongside either production trainer.

## Installed queue and isolated artifacts

Authoritative DB: `/var/tmp/mini-helpful-migrated-20261130/jobs.sqlite`.
Shared plan: `logs/scheduler/mini-helpful-migrated-20261130`.
Installed22050 rows for boundaries100K,150K,200K,250K,300K,350K,400K,450K,500K,
and534406. All new train markers are pending. The first train marker waits in
terminal mode on1048 Mini epoch3 GPU/checkpoint/training rows; CPU publication
and teardown do not gate the launch. Mini's running definition and claim token
were preserved. Plan normalization, graph, all-row paths, artifact isolation
and artifact-flow checks pass; the administrative fence was released.

Migration root:
`logs/training/prelude-mimir-sft-lr2e5-8gpu-20261203`.
New checkpoint root:
`checkpoints/hrm/prelude-mimir-sft-lr2e5-mimir-8gpu`.
New export root:
`exports/prelude-mimir-sft-lr2e5-mimir-8gpu`.
W&B run remains `prelude-mimir-sft-lr2e5-20261201` inDFM5.
Original16-GPU checkpoints and completed evals are retained. The source
low-LR launch checks `migration-owner.json` and refuses a competing start;
the destination holds its shared lifetime lock. High-LR and XXL definitions
were not changed. The old Mimir2 SQLite snapshot is historical, not a second
active training authority.

## Automatic GPU gate and production

The scheduler starts the existing single-node CUDA-checkpoint launcher, with
one recovery supervisor, only after Mini's final inference/export work releases
all GPUs. Its destination `launch.py` must pass:

1. Tiny HF/native logits/loss/gradient parity with8 ranks andGAS2, including
   unequal supervised counts.
2. Full71000 checkpoint load; every local model/AdamW tensor must match CPU
   source hashes exactly.
3. Six disposable compiled updates spanning real packs,16K fully supervised
   sequences and dense targets, with no block activation checkpointing or
   forward resharding. Record peak memory and finite gradients/loss.
4. Save an isolated8-rank checkpoint, reload it in a fresh8-rank process,
   compare all state hashes exactly, and perform one more finite update.

Bounds:20minutes for first qualification process,15minutes for restart, with
owned-process-group cleanup on failure. Production starts only with all16
per-rank phase receipts and a code/config-bound success receipt. Disposable
updates never enter production checkpoints, data progression or W&B. Production
reloads the preserved71000 state (or the latest complete production checkpoint
on recovery), then uses continuous cooperative suspension at the queued eval
boundaries. CUDA fault injection is not part of this gate.

Regular disk checkpoints remain every5000 updates, ephemeral checkpoints every
500. A nonblocking-lock CPU backup worker copies evaluated checkpoints to
`backups/prelude-mimir-sft-lr2e5-8gpu-20261203`; it never gates GPUs. The existing
scheduler watchdog now includes the new control root; recovery supports the
native AdamW/no-EMA schema and preserved row cursor.

## Returning to sixteen GPUs

Perform an explicit scheduler/ownership handoff at a complete checkpoint, install
this migration-capable code on both nodes, retain packing_world_size16, change
world8→16 and accumulation2→1, and restore the2×8 HSDP mesh. Keep the saved LR
step, data cursor and optimizer state. Do not start the old unmodified launch
or clear the ownership marker while the destination lifetime lock is held.
Full16-GPU reload after actual eight-GPU training remains a hardware check;
the CPU topology round-trip does not replace it.

Evidence: `logs/repairs/prelude-mimir-8gpu-20261203/` on both hosts, including
queue preparation/install/readback scripts, checkpoint integrity/fingerprints,
CPU test logs and before-state SQLite backup. GPU receipts will appear in the
migration root's `qualification/` after Mini's final evals.

## Qualification launch correction (December 3)

Mini completed epoch three and all1046 final GPU jobs. The first Prelude gate
failed before GPU work: the disposable config disabled `suspend_control_dir`
but retained `suspend_after_steps`, which Pydantic correctly rejected. Clear
both fields for qualification only; production retains its suspension schedule.
The corrected full disposable configuration passes CPU validation. The ten
cascade-failed train markers were reset to pending and the scheduler restarted;
GPU qualification and actual production progress still require verification.
The latest source checkpoint remains `ephemeral_step_71000`; step71285 was only
logged, so285 unsaved updates must be replayed. Production launch selects the
latest complete destination checkpoint if present, otherwise the preserved
source71000; isolated qualification checkpoints are never candidates.

The corrected gate subsequently passed on all eight ranks: HF/native parity
(loss5.6201339 versus5.6201735; gradient relative L2 0.01036), exact source
model/AdamW hashes, six finite updates, isolated save and fresh-process reload
with exact post-update hashes. Production `last-launch.json` selects the original
`ephemeral_step_71000`. The production log confirms step71000, row-cursor mode,
cursor54246542, and advancing updates through71012 on all eight GPUs. This
supersedes the pending GPU qualification statements above. The100K train marker
is running; subsequent evaluation boundaries remain queued. Startup compilation
settled toward roughly2.2 seconds/update in this short observation, not a long
throughput measurement. Evidence: migration `qualification/passed.json`, per-rank
receipts, `last-launch.json`, and `runs/train100000/train_until_step_100000.log`.

## Nine-checkpoint quick evaluation at75K (December3)

User requested a75K suspension to evaluate missing5K-spaced low-LR checkpoints:
30K,35K,40K,45K,55K,60K,65K,70K,75K. Completed50K is reused, not repeated.
All eight historical regular checkpoints are complete in the original Mimir2
checkpoint root;75K will be saved in the eight-GPU destination root. Cloned the
completed25K quick suite:16 tasks,38 inference rows/checkpoint, excluding
MMLU-Pro and retaining only Estonian Trivia from EuroEval. Installed685 rows
(684 evaluation/publication rows plus the75K train marker),342 inference rows.
Each checkpoint has isolated HF and result paths. The blocks run sequentially
in ascending checkpoint order, with terminal GPU-only gates;100K continuation
waits on the351 HF-export/inference rows and75K train marker. CPU publication
remains independent. No full-suite averages are manufactured from this subset.

The active100K scheduler claim was reattached as75K using the established
session-preserving handoff: only the verified scheduler PID was stopped; all
trainer, launcher and supervisor identities survived. Definitions were edited
only after the old claim was finished. The native broadcast queue accepted75K,
and the replacement scheduler claimed the75K train marker while100K is pending.
Training advanced through71506 during the handoff. The75K launch command also
includes the additional suspension for disk recovery without changing model,
optimizer, LR or the qualification receipt. Later boundaries remain unchanged.

Watchdog checkpoint admission was raised from2 to9 for the explicitly requested
window; existing finite per-checkpoint deadlines remain. Its worker was reloaded
under the existing supervisor to apply the cap. Graph, normalization, all-row
preflight and full-plan artifact isolation/flow passed. Evidence and rollback
snapshot: `logs/repairs/prelude-75k-quick-20261203/` on Mimir (prepare/install
scripts, source rows, audit, before.sqlite, installation and restart receipts).

Follow-up: user also requested quick evals at each of80K,85K,90K,95K.
Installed308 rows (four train markers plus76 quick-eval/publication rows each),
152 inference rows, using the same16-task suite and isolated checkpoint paths.
80K waits on the existing nine-checkpoint75K GPU block; each later train marker
waits only on the preceding checkpoint's GPU work in terminal mode. Full100K
is retained and now follows95K. The active75K claim/token was preserved, and
native suspension requests were submitted for all four new boundaries.
Additional boundaries are persisted in `additional-suspend-steps.json` and merged
by the launcher on disk restart, including older row commands with explicit
suspension overrides. A changed launcher invalidates the qualification hash,
so a future disk restart will rerun the gate. No live trainer restart occurred.
Evidence: `logs/repairs/prelude-80k-95k-quick-20261203/`, with audit, backup and
installation receipt; normalization, graph, per-row and artifact checks passed.

75K live handoff verification (December3): trainer saved75000 and published
suspend readiness generation1; `generation_000001/offloaded.json` exists and
GPU memory drained. The30K and35K quick blocks each completed38/38 inference
jobs without failed inference rows;40K was dispatched next. This verifies the
first production eight-GPU CUDA offload. Restore/resume remains to be verified
after the nine-checkpoint window finishes.

Production restore verified later December3: all nine quick blocks completed
342/342 inference jobs successfully. `resumed.json` matches the original
job_id a5605d7ce4744d4fb61f57ec9799ee38, generation1, step75000. The same trainer
advanced through75062 at about2.25s/update, with the80K scheduler train marker
running. This completes the first real eight-GPU CUDA offload/evaluate/restore
cycle; no disk restart was needed for this handoff.

## Replacement Mimir instance, December4

User supplied new SSH port2271 (supersedes2322), hostj-12491933-job-0.
No trainer/scheduler processes or GPU allocations existed; both shared lifetime
ownership and boundary locks were free. Last production log step93200, latest
complete saved state `ephemeral_step_93000`, row cursor71057539. Full DCP
payload/AdamW coverage and CRC checks, saved config hash, data pins and resume
cursor validation passed. Restored shared plan backup to the original local
SQLite path; only the interrupted95K train claim was requeued. Archived stale
retired-instance control pointers and evaluation pause; no user hold cleared.
Scheduler and one watchdog supervisor relaunched with existing95K quick/full100K
and subsequent boundaries intact. Launcher qualification reruns because its
additional-boundary handling changed since the previous receipt. Evidence:
`logs/repairs/prelude-restart-20261204/` on the replacement host. Production
progress must be verified before declaring recovery complete.

Recovery completed: qualification fit/reload passed on the replacement host;
production `last-launch.json` selects `ephemeral_step_93000` in the destination
checkpoint root. Live log advanced93001→93008, confirming actual continuation.
The200 unsaved updates are replayed; AdamW, row cursor and LR schedule preserved.
Next boundary95K quick eval, followed by full100K. SchedulerPID3229 and watchdog
supervisorPID3230 launched through the saved plan, not standalone production.

## Return to Mimir2 at100K — December4

Supersedes the single-node ownership above once the handoff receipt is written.
User requested all100K-and-later evaluation/training on Mimir2, now port2166,
with nodes `j-12489950-job-0` and `j-12489950-job-1`. The source Mimir is port2271.
Both mounts share `/work/mimir/HRM-Text`; nevertheless the user explicitly
requested a100K copy. An independent copy with source/destination SHA256
comparison and DCP payload/optimizer validation was completed under
`checkpoints/hrm/prelude-mimir-sft-lr2e5-return16`.

Destination run root: `logs/training/prelude-mimir2-return-20261204`.
Six disposable16-GPU updates from90K (real, long and dense batches), then fresh
checkpoint reload plus one update passed. Production retains16K per GPU,
16K sample limit,262144 global input tokens, virtual packing degree16,
no activation checkpointing, no post-forward resharding, and hybrid sharding
with degree8. Accumulation changes2→1; AdamW and schedule/data cursor remain.
The100K copied checkpoint still has8 saved carry ranks; subsequent checkpoints
have16. Qualification is not production continuation evidence.

The22050-row future plan passed graph, artifact-isolation, artifact-flow and
per-row audits. Source reached100000 and CUDA offloaded generation2; its
scheduler soft-stopped before100K evaluation dispatch. Retirement transfers
lifetime-lock ownership only after the source launcher/ranks stop. Scripts and
receipts live in `logs/repairs/node-handoff-20261204` and the destination root.

100K handoff completed:11 copied files (eight DCP shards, DCP metadata,
configuration and checkpoint sidecar) passed source/destination SHA256 and
payload validation. The destination100K backup also completed; its independent
backup worker waits for150K. Source ownership was released and the new
migration owner is `prelude-mimir2-return-20261204`.

Initial coordinator export retries exited without logged diagnostics. A CPU
export reproduction completed successfully, writing the standard Qwen3 model
and source-identity receipt; the scheduler subsequently validated that export.
The failed export was requeued; no inference rows were discarded. A prematurely
admitted150K trainer was stopped with owned cluster cleanup before continuing
the100K evaluation window. Root cause of the initial silent subprocess exits
is not established; do not describe the successful rerun as a diagnosed fix.
CoordinatorPID192951 and worker on node1 now dispatch the100K evaluation;
actual inference progress is verified below. The plan retains100→150K
and all subsequent50K boundaries through534406 on16 GPUs. Multi-node training
uses its bounded scheduler-owned recovery loop; the separate watchdog is
observe-only, avoiding single-node recovery actions on the distributed trainer.

Inference handoff verified: both node0 and node1 API logs show successful
completion requests, node0 GPUs were90–97% busy and node1 GPUs69–79% busy
while requests completed. Standard evaluation rows reached `done`; the queue
is advancing. Node1 cold startup took approximately216seconds, so health-only
checks during provisioning would have overstated progress. Production training
is queued after100K GPU evaluation rows become terminal; it has not yet been
verified advancing beyond100K. Both source scheduler retirement states were
backed up, preserving ownership changes across replacement instances.

Post-migration recovery completion: the missing December2 distributed error/
liveness fixes were restored as recorded in
[the multi-node evaluation runbook](sqlite-multinode-evaluations.md).
All1045 Prelude100K inference jobs succeeded. Production16-GPU continuation
advanced100010→100050, with approximately1.27seconds/update after startup.
This supersedes the earlier unverified production-continuation status.

## Decontaminated Prelude crossover to DFM, 2026-12-07

MimirCPU (SSH port 2871) retained the Mimir2 decontaminated run through `ephemeral_step_61000`; its last logged step was 61,078. The checkpoint uses no per-rank carry and records global epoch-1 row cursor 46,479,592. All 16 DCP shards, the DCP metadata, and the checkpoint sidecar were copied to DFM and verified against source SHA-256 digests. The imported checkpoint directory retains the original sidecar; a separate resume view translates only the dataset paths after checking the five epoch index digests. The CPU preflight found 399 model tensors and corresponding AdamW moments and step counters, and accepted the 16-to-8-rank configuration at the original cursor.

The user directed DFM to stop XL at its regular 170K checkpoint and continue this Prelude epoch with 8 physical ranks and two microbatches per update. The 16 virtual packs, 262,144-token global budget, 531,827-update endpoint, W&B run identity, and remaining 50K evaluations are preserved. [Checkpoint verification and crossover scripts](../../../logs/repairs/prelude-decontaminated-dfm/) · [DFM scheduler](../../../logs/scheduler/prelude-sft-lr2e5-decontaminated-dfm/)

On December 8 the DFM XL trainer stopped at the verified regular step 170,000 checkpoint and all eight XL ranks exited. Its scheduler is held, with the next XL marker pointing to step 170,000 for any separately requested resume. The DFM Prelude trainer successfully loaded step 61,000 with row-cursor mode. All 399 AdamW counters hash to the value 61,000, and the 9,975 checkpoint tensor chunks and complete token backing were independently read on DFM. Native diagnostics are persisted locally. W&B publication for the original run uses the MimirCPU-side publisher. [Handoff evidence](../../../logs/repairs/prelude-decontaminated-dfm/)

At the DFM 100K suspension, the scheduler first backfills judged Danish idioms for decontaminated 50K (shards 3, 5, 7) and regular low-LR 250K (0, 2, 5, 7). The other nine shards had successful v2 Inspect archives and 101 exported records each. Each checkpoint has a separate staged HF export and eight-shard merge. The 100K export waits for the seven inference rows to reach terminal status. CPU merging and return of the completed metrics to the original evaluation directories run independently. [Backfill and result-return scripts](../../../logs/repairs/prelude-idioms-before-100k/)

## Return from DFM to Mimir at 72,600 on December 8

The single-node continuation on Mimir uses the DFM eight-rank checkpoint at step 72,600 and global row cursor 55,318,222. All eight DCP shards, the DCP metadata and the original sidecar passed SHA-256 verification against DFM. The resume view remaps the two dataset paths. The scheduled checkpoint reader on Mimir confirmed row-cursor restoration and resumed the original W&B run. The GPU node for this handoff is job 12496864, reachable directly on port 2649; the CPU filesystem relay was port 2898. The active plan is `/work/mimir/HRM-Text/logs/scheduler/prelude-sft-lr2e5-decontaminated-mimir8`. It includes the idiom backfills ahead of 100K. DFM's XL handoff checks for consecutive new Prelude updates before retiring the DFM copy and waits for all eight DFM GPUs to be free before restoring XL from step 170,000. [Transfer and handoff records](../../../logs/repairs/prelude-mimir-2898/)

## Return of unlooped Prelude to DFM at 76,500

On December 8 the user requested that DFM stop XL at regular step 180,000 and resume unlooped Prelude from Mimir port 2649 after ephemeral step 76,500. Both trainers received exact-step suspension requests. The handoff waits for both stopped trainers and verifies the eight DCP shards, DCP metadata, checkpoint sidecar and two configuration files before releasing the DFM Prelude scheduler. The original source sidecar is preserved. The DFM resume view changes only its dataset paths. The scheduler retains the 100K evaluation and preceding idiom backfills. The W&B relay and idiom result return use port 2653 to reach the Mimir filesystem. The handoff writes `progress.json` after two consecutive new DFM updates with finite loss. [Handoff evidence](../../../logs/repairs/prelude-return-dfm-76500/)

The user subsequently inserted a full Bielik-11B-v3.1-Instruct evaluation before the DFM Prelude restart. DFM downloaded the pinned SpeakLeash revision `4643bdc3da08d344ff2f1771bb752eeb156bb5c3` and verified its file sizes and LFS SHA-256 digests. The Bielik plan has 441 per-benchmark merges and nine summary publications. It uses the official Bielik template, the default direct-answer mode, and the publisher's tool and reasoning parsers. The DFM Prelude handoff waits for Bielik's GPU evaluation rows to become terminal and for the GPUs to drain. [Evaluation plan](../../../logs/scheduler/external-bielik-11b-v3.1-instruct-dfm-full/) · [Dispatch records](../../../logs/repairs/bielik-full-20261208/)

On December 8 the Bielik scheduler drained its 64-sequence servers and restarted all eight at 512 sequences with a 16,384-token iteration budget. Each replacement served successful benchmark requests. A ten-second sample recorded 2,940 completions across the eight GPUs. The request queue was empty on every server at the end of the sample, so instantaneous utilization varies with client arrivals. [Scheduler logs](../../../logs/scheduler/external-bielik-11b-v3.1-instruct-dfm-full/)

Bielik finished all 1,045 inference jobs on December 8. DFM then resumed unlooped Prelude at step 76,500. The migrated sidecar marks the batch number approximate and records the exact next row, 58,289,277. The initial handoff incorrectly required an exact batch number. The corrected check verifies the row cursor against the preceding start row and sample count. The trainer restored 399 model tensors and corresponding AdamW moments and counters. DFM logged consecutive optimizer updates through step 76,505. [Handoff evidence](../../../logs/repairs/prelude-return-dfm-76500/)

## December 10 W&B publisher recovery

Direct publication from DFM supersedes the December 8 SSH relay for the unlooped decontaminated run. The old relay last acknowledged update 78,406 before Mimir port 2653 became unreachable. After the W&B owner renewed the DFM login, the relay resumed the existing run locally under its writer lock, reading the native metrics from the saved file offset. The relay flushes up to 10,000 rows per batch during catch-up and checks for new rows every two minutes afterward. To check a backfill, compare the optimizer step and exact accuracy in W&B history against the native JSONL. The W&B summary can lag history ingestion. [Publisher and receipts](../../../logs/repairs/prelude-decontaminated-dfm/)

## December 21 return from DFM at 263,500

The DFM source for unlooped low-LR decontaminated Prelude is
`checkpoints/hrm/prelude-sft-lr2e5-decontaminated-dfm`, tag `step_263500`,
next global row 200,813,757. On Mimir job 12496640 (port 2540), node 1
reported CUDA 919 FABRIC_NOT_READY on December 21. The user authorized
node 0 alone while support investigates. All eight node 0 GPUs passed
a tensor allocation and computation check.

The single-node plan under
`/work/mimir/HRM-Text/logs/training/prelude-sft-lr2e5-decontaminated-return263single/plan`
uses eight shards, two accumulation steps and 16 virtual packs of 16,384
tokens. The prepared two-node plan without the `single` suffix is inactive.
Never launch both. For a later cutover, take a fresh checkpoint, regenerate
the plan against that checkpoint and account for any completed evaluations.

[Transfer and preflight scripts](../../../logs/repairs/prelude-return16-263500/)
use the same relative directory on Mimir. The node-local
`/dev/shm/prelude-263500-data` must be rebuilt and verified on a replacement
host before resume. Compare qualified metadata with the DFM copy after
remapping the root. The original index digest for metadata predates packing
qualification. Verify the other indices and the entire token file by SHA-256.

The persisted checkpoint passed all 11 SHA-256 checks and all 399 AdamW
counters were 263,500. The verified node 0 cache includes the full token
file. The scheduler resumed the original W&B run and reached step 263,530
at 10:58 CET. Steps 263,511–263,530 averaged 2.248 s. The next evaluation
and independent backup are at 300,000. Node 1's cache was paused incomplete.
The temporary SSH aliases `prelude263-node0` and `prelude263-node1` refer
only to job 12496640. Retire the matching restricted key and aliases when
that job is retired.

At 16:03 CET on December 21, node 1 had recovered from error 919.
All eight GPUs reported fabric completion and success, CUDA initialization
succeeded and each GPU passed a PyTorch sum test. This supersedes the
earlier fabric failure for this job. Cross-node collectives remain untested
after recovery. Node 0 was still training alone at step 271,502.

## Two-node cutover requested December 21

The user subsequently requested 16 GPUs on job 12496640. Node 1's clean
copy of the 560,398,187,132-byte token array and all indices passed verification.
This supersedes the incomplete-cache state. The eight-GPU trainer accepted
a suspension request for step 272,000. The target uses eight-way sharding
within a node, two replicas, 16 virtual packs and one accumulation step.

Both hosts expose mlx5_0 and mlx5_7 (400 Gb/s each). For simultaneous
host-memory bidirectional RDMA Write, pin the two perftest processes on
each host to CPUs near their respective adapters. On this allocation CPUs
4 and 150 belong to NUMA nodes 0 and 6. With four QPs per rail and 8 MiB
writes, the two rails together measured 789.33 Gb/s from node 0 to node 1
and 791.06 Gb/s in reverse at the same time. Without binding, this measured
588.68 and 307.61 Gb/s. Recheck affinity on new hosts. The November tests
in the [multinode runbook](multinode-eval-scheduler-plan.md) used sequential
directions. See [pinned test](../../../logs/repairs/prelude-return16-263500/pinned.sh)
and [GPU benchmark](../../../logs/repairs/prelude-return16-263500/bench.py).

The December 21 cutover supersedes the earlier single-node plan. The
single-node trainer stopped cleanly on request after writing
`ephemeral_step_272000`. The old runner recorded a failed training row
on explicit supervisor stop. Keep it stopped. The new SQLite plan is
`/work/mimir/HRM-Text/logs/training/prelude-sft-lr2e5-decontaminated-return263/plan`.
The suffix is historical. The actual launch used 272,000 from the sibling
`return263single` checkpoint directory. All 399 AdamW counters matched
272,000. The 16-rank trainer restored row 207,289,718, resumed the same W&B
run and advanced beyond 272,003. The next evaluation is at 300,000.

All 16 ranks passed the NCCL sum and payload checks. Both adapters carried
GPUDirect RDMA traffic. Eight rank pairs simultaneously exchanging 256 MiB
per GPU measured 462.86 Gb/s per direction. The two NIC-local pairs
(GPUs 3 and 5 on each host) measured 376.01 Gb/s per direction together.
A 1 GiB all-reduce took 20.45 ms (52.51 GB/s algorithm bandwidth). The
collective metric is distinct from wire bandwidth. Raw logs are under
`/work/mimir/HRM-Text/logs/repairs/prelude-return16-263500/bench1/20261221_152243_dc655cbc`.

The user requested quarter-hour checks through the end of training and
evaluation. On node 0 the detached [health sampler](../../../logs/repairs/prelude-return16-263500/watch16.py)
writes `logs/repairs/prelude-return16-263500/watch16.jsonl` every 900 seconds.
GPU fields are count, minimum and maximum occupied MiB and mean utilization
percentage per node. The sampler is read-only with respect to the campaign.
Investigate alerts in context before intervening. The scheduler and its
recovery loop own training. The sampler alone does not perform repairs.

## DFM15 continuation on DFM from 280K, December 24

The December 21 two-node DFM15 placement was superseded at step 280,000.
Keep the Mimir return263 plan held. Both remote clusters run DFM16-European.
The DFM host runs DFM15-decontaminated on eight B200s under the
[new SQLite plan](../../../logs/repairs/prelude-dfm15-return280/plan/plan.tsv).
The previous local plan remains stopped at 263,500. Only the new plan owns
the continuation and writes future checkpoints to the existing
`checkpoints/hrm/prelude-sft-lr2e5-decontaminated-dfm` directory.

All 19 files in the Mimir 280K backup receipt and all five epoch indexes
passed SHA-256 verification. The [CPU check](../../../logs/repairs/prelude-dfm15-return280/verify.py)
validated all 399 AdamW counters at 280,000. The eight-rank trainer restored
the exact epoch-1 row cursor 213,387,815 and advanced through 280,003.
The saved batch count 491,000 is approximate. Use row-cursor resume.
Two accumulation passes preserve 16 virtual packs of 16,384 tokens each.
The original schedule ends at 531,827. Suspension boundaries are 300K
through 500K every 50K, followed by final evaluation at epoch end.

The local scheduler database is `/var/tmp/prelude-dfm15-return280/jobs.sqlite`.
The shared plan retains its SQLite backup. The active training log is
`logs/repairs/prelude-dfm15-return280/control/training.log`.
Metrics and W&B relay receipts continue in
`logs/repairs/prelude-decontaminated-dfm`. The gap in that local metrics
file from 263,501 through 280,000 was trained on Mimir.

## Reconstructing the DFM15 50K comparison, December 25

The remote 50K publication directory has a manifest but lacks a consolidated
metrics file. Use the 440 available merge inputs under Mimir
`logs/training/prelude-sft-lr2e5-decontaminated/evals/step_50000` and the
[completed DFM idiom merge](../../../logs/repairs/prelude-idioms-before-100k/prelude-sft-lr2e5-decontaminated/evals/step_50000/dfm_log_root/generative_talemaader/merged_metrics.json)
covering all 808 examples. The remote idiom directory alone has five shards.
Include the English and Danish IFEval `merged_metrics.json` files for the
population reader. The manifest names their equivalent `wandb_metrics.json`
files. Recomputing with the v3 headline and DFM14 multilingual population
scripts reproduced the published 100K aggregates exactly. At 50K, coverage
was 396/396 and the six-language Scandinavian mean was 74.38.

## NorPrelude DFM16-European comparison, December 25

The six-track Scandinavian score fell from 76.27 at 150K to 74.61 at
200K. Using each task's normalized difference divided by the number of
tasks in its language and by six, EuroEval grammatical acceptability
contributed −1.032 points and named-entity recognition −0.775. All other
tasks combined contributed +0.147. Source reports are under
`logs/training/norprelude-dfm16-european/evals/step_{150000,200000}/rows/*2198-average/population_metrics.json`
on Mimir. Each of ScaLA nb, nn, sv and NorNE nb, nn had 1,634 matching
outgoing requests excluding model name and one-token probes. ScaLA nb
and sv each had one additional request at one checkpoint. NorNE Bokmål
micro-F1 fell 47.85 to 38.72 while F1 excluding MISC rose 66.23 to 70.28.
The proxy logs retain requests. These comparisons alone cannot separate
output parsing from prediction errors.

## DFM15 evaluation client imports on 2026-12-26

At 350K the eight local servers stopped receiving requests after 87 jobs.
108 evaluation clients were waiting in `folio_wait_bit_common`. Their
`/proc/<pid>/io` read counts increased and open files moved through
`inspect_evals` metadata and Python bytecode on shared storage. Check
those signals alongside server throughput before considering recovery.
The following read-only cache warmup ran from the repo root during the
delay. Requests resumed and completed jobs rose to 148 without restarting
the servers. The timing alone does not establish how much time it saved.

```bash
(
  cd dfm-evals/.venv/lib/python3.13/site-packages || exit 1
  find inspect_evals -type f -print0 | xargs -0 -P 12 -n 16 cat >/dev/null
  find . -name '*.pyc' -print0 | xargs -0 -P 16 -n 16 cat >/dev/null
)
```

## DFM15 explicit disk stop at 408K (2026-12-28)

The user stopped local DFM15 after the 400K evaluations. This supersedes
automatic continuation on DFM. Leave both `plan/stop.request` and
`control/stop.request` under `logs/repairs/prelude-dfm15-return280/`
in place until authorized to resume. The supervisor exited and all eight
GPUs were released. There is no suspended process to restore.

The committed tag is `ephemeral_step_408000` under
`checkpoints/hrm/prelude-sft-lr2e5-decontaminated-dfm` with eight shards,
epoch 1, batch 747000 and global row cursor 310951497. The scheduler
marked the 450K train row failed because the stop preceded that boundary.
For an authorized continuation, verify the disk tag and cursor and requeue
that train row through the scheduler before dispatch. The two remote
DFM16-European plans remain independent.
