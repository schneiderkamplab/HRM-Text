---
type: Runbook
title: SQLite-coordinated multi-node evaluations
description: Single SQLite coordinator dispatches token-owned eval clients to node-local persistent server pools.
tags: [evaluation, multinode, scheduler, operations]
status: draft
last_updated: 2027-01-02
confidence: high
---
# SQLite-coordinated multi-node evaluations

User priority on 2026-11-30: use both Mimir2 instances for evaluations before
implementing multi-node CUDA suspension. Disk checkpoint handoffs take
precedence over leaving half the evaluation GPUs unused. This supersedes the
single-node evaluation deployment described in the initial
[XXL-wide continuation](xxl-wide-dfm15-mimir2-continuation.md).

The older [cluster implementation](multinode-eval-scheduler-plan.md) predates
the current SQLite and shared-client scheduling model. The new
`distributed_pool.py` adapter preserves one authoritative SQLite coordinator.
Only that coordinator claims and completes jobs. A remote
`distributed_worker.py` runs evaluation clients through its node-local
`SharedServerPool`, retaining model reuse, judge reservations, task batches,
CPU leases, process ownership records and cancellation tokens.

Each remote submission carries the database attempt token. Repeating the
same token and definition returns the existing execution; token reuse with a
different definition is rejected. A worker generation and coordinator owner
fence every command. HTTP bearer authentication binds only to private
allocation addresses; the secret file is mode0600 and never logged.

Training/export requires all coordinator client futures to finish, then a
successful drain on every worker. Remote drain also checks for remaining GPU
compute processes. Transport uncertainty or a worker restart fails closed:
never assume the node is idle or reassign an uncertain execution elsewhere.
This requires reconciliation if a worker crashes; it is not automatic
cross-node orphan recovery. Ordinary failed eval clients return their status,
drain, and release terminal-mode training dependencies. CPU publication keeps
using the existing independent coordinator lane.

CPU tests include authenticated HTTP, duplicate submit, lost submit response,
worker generation fencing, foreign GPU rejection, and a real SQLite
train/eval-on-both-workers/train simulation. Initial focused suite:46 passed.
These are protocol tests, not evidence of sixteen-GPU inference throughput.
Deployment must preserve the current trainer until its boundary; never start
an unrestricted second scheduler or copy a live SQLite database to a worker.

Deployment follow-up: remote worker is installed on `j-12485689-job-1`,
private port29792, with admission closed while production trains. Node1 passed
all eval-path preflight checks. A real node0→node1 HTTP test passed duplicate
submission and failed-job drain checks. Node-qualified GPU names are supported
by the plain/Rich monitors, and remote uncertainty/stale heartbeats are exposed.
The combined regression suite passed121 tests.

The current coordinator has an owned soft-stop marker solely for replacement
after its running1.20M training row completes. The trainer itself continues.
`coordinator-switch.json` records the old runner identity, watcher identity and
exact marker. The watcher cancels if a user replaces/removes that marker; it
never clears an unrelated explicit stop. After verified completion it backs up
SQLite and starts the distributed coordinator. Actual sixteen-GPU evaluation
progress still needs confirmation at that future boundary.

Boundary hardening (2026-11-30): the waiting switch watcher was replaced with an
ownership-checked successor, preserving the existing maintenance stop marker and
live trainer. It now attempts distributed coordinator startup twice, then a local
eval fallback only after no active SQLite claims, no GPU/test processes on either
host, and successful remote worker drain. A live coordinator without a heartbeat
or orphaned claims requires reconciliation; it is never blindly killed/replaced.
This is startup recovery, not a guarantee of automatic repair of arbitrary
mid-evaluation failures. Actual inference progress on both hosts and full CUDA
qualification still need checking at 1.20M. Training remained advancing at
1,152,635 after watcher replacement.


## Prelude deployment transport hardening (2026-12-01)

The first high-concurrency16-GPU Prelude baseline exposed connection resets in
remote control polling, followed by a generic-error cascade for newly claimed
jobs after the adapter marked the worker uncertain. Three lost responses were
reconciled by their exact tokens as successful executions. See the [incident
and repair](../prelude-mimir2-sft-50k.md#remote-transport-incident-and-repair).

The transport now uses an HTTP accept backlog of256, limits each remote adapter
to eight simultaneous control requests, and retries transient transport errors
for same-token/fixed-generation operations. Protocol/owner/generation errors
remain fail-closed. Uncertain admission defers unsubmitted jobs instead of
terminally failing them. On coordinator construction, remote workers must drain
and reopen; otherwise a fresh closed worker is never opened when a restart
begins directly with evaluation rather than an export/train lease. Tests cover
accepted-submit response loss,64 concurrent claims, uncertainty deferral and
this restart path. Production progress still requires live confirmation after
each deployment.


## Completed remote errors must not poison admission — 2026-12-02

Prelude low-LR50K stalled after the node1 managed judge failed to bind port38202
(address already in use). Worker had completed the claim with status72 and an
error string, but ClusterClient treated any JSON `error` field as a protocol
failure. RemoteEvalNode consequently set uncertain=true, preventing further
dispatch despite a reachable idle worker. This is distinct from transport loss.

ClusterClient now accepts authoritative completed claim records with integer
status, job_id and signature on result/submit endpoints even if an execution
error is included. Other error responses and transport/generation fencing remain
fail-closed. Regression verifies completed error, idempotent resubmit, subsequent
success and drain; distributed-pool tests:11 passed. Installed into the active
Prelude eval-code snapshot (shared by both nodes).

Recovery used soft stop and confirmed both pools drained/no active claims before
restarting the worker/coordinator. Retried only the failed generative_talemaader
shard2/8, preserving completed outputs. Evidence and DB backup:
logs/repairs/prelude-mimir2-eval-20261202/ on Mimir2.


## Bounded evaluation stalls — 2026-12-02

User priority: fail stalled evaluations and continue training rather than leave
an evaluation window stuck. This supersedes indefinite admission deferral for
reachable, idle workers in the earlier transport-hardening section.

The Prelude Mimir2 plan opts into `eval-liveness.json`:600 seconds startup
allowance,300 seconds without observed inference progress,7200 seconds maximum
per client. `eval_liveness.py` samples node-local owned vLLM token/request
counters, including judges. New server counters alone do not count as progress.
Missing metrics do not extend the startup allowance indefinitely. Counters are
shared at server level, so another client can mask a stuck request; the absolute
limit bounds this case. Long healthy clients may hit that ceiling too.

Expiry writes an exact-token cancellation file. Existing process ownership
cancels only that client's subprocess tree; persistent servers are drained by
the scheduler. Local cancellation and remote status124 are terminal failures,
even with a retry allowance. Ordinary errors retain their bounded retry policy.
GPU-capacity and remote-uncertainty admission deferrals are limited to300 seconds
per job within a coordinator lifetime, instead of indefinitely recycling pending
rows. No job definitions, training schedule or XXL configuration are changed.

The distributed monitor reconciles a reachable, same-generation, same-owner
worker only when coordinator clients and remote claims are idle: verified drain,
then reopen. It does not reopen during exclusive training/export. Worker
replacement, unreachable hardware and failed GPU drain remain safety blockers;
failed eval dependencies never authorize restoring training onto occupied GPUs.
Explicit stop requests and administrative locks retain their existing semantics.

The guard is enabled in the shared Prelude plan on both Mimir2 nodes. Deployment
receipts and pre-change backups live under
`logs/repairs/prelude-mimir2-liveness-20261202/`. CPU regression tests cover real
owned-subprocess cancellation, finite deferrals, automatic uncertainty recovery,
generation fencing and a timed-out eval followed by successful training only
after both fake pools drain. Focused suite:62 passed. These tests are not a
production CUDA fault injection.

Live verification after final coordinator reload: PID1276647,32 active evals,
no dispatch lock or stop marker, remote uncertainty=false. At14:22 CET the
owned metrics endpoints showed3,963 completed requests on node0 and2,798 on
node1, with no sampling errors.50K rows advanced from1,353 to1,396 done after
reload. The100K training row remains pending with1,047 terminal dependencies,
all training/GPU evaluation/export actions; no CPU publication gates. The
full wiki validator still reports two pre-existing oversized pages and14
unrelated link warnings; this runbook remains within the size limit.

Handoff confirmed at14:43 CET on2026-12-02:all2,205 low-LR50K plan rows are
done, with no failed/pending rows. Both pools drained and the scheduler started
`prelude-mimir2-sft-lr2e5-step_100000-train`. Fresh training metrics reached
step50,419 at1.275 seconds/update (last100); coordinator heartbeat fresh,
no dispatch lock/stop marker and remote uncertainty=false. CPU publication
finished alongside the resumed trainer. This verifies the actual production
handoff; no timeout fault needed to be injected into production.

## Migration regression and restoration — December4

The new `prelude-mimir2-return-20261204` evaluation snapshot was copied from
Mimir's single-node snapshot and lacked the December2 multi-node fixes.
A completed remote `ServerCapacityTimeout` was again classified as protocol
uncertainty, stranding the remaining100K evaluations after751 successful jobs.
Six remote claims failed; completed results were preserved.

The coordinator was soft-stopped, both pools drained, and the worker stopped
only after confirming no active claims/GPU clients. Restored exactly four files
from the previously qualified multi-node snapshot:
`cluster_protocol.py`, `distributed_pool.py`, `database_runner.py`, and
`eval_liveness.py`, plus the original600/300/7200-second liveness policy.
Requeued the six failed claims. Evidence:
`logs/training/prelude-mimir2-return-20261204/liveness-restored.json`,
`before-liveness-restore/`, and `logs/repairs/node-handoff-20261204/` on Mimir2.
Future single→multi-node migrations must compare the distributed scheduler
snapshot against the last qualified multi-node snapshot, including the
liveness configuration; training fit/reload tests do not cover this contract.

Restored snapshot regression suite:22 distributed-pool/liveness tests passed.
Migration preparation now selects the last qualified multi-node `eval-code`,
asserts byte identity of those four files, and copies `eval-liveness.json`.
CoordinatorPID240182 and replacement workerPID163796 resumed294 remaining
jobs with remote uncertainty=false. Final completion is still being monitored.

Completion verified after restoration:all1045/1045 Prelude100K inference rows
are `done`, with zero failed inference rows, including all six retried claims.
The scheduler admitted the150K continuation automatically after GPU work
completed; CPU averages/publication continue independently. This confirms
actual recovery progress, not merely healthy servers or reopened admission.

Production continuation verified on16 ranks:100010→100050, settling near
1.27seconds/update after startup. Final100K average completed; report generation
continues independently. Two teardown markers remain deferred behind exclusive
training, as expected; they are not failed evaluations and must not drain a
live trainer. All1045 inference rows remain successful.

At Prelude 150K on December 5, six generative_talemaader shards reached the
five-minute GPU admission limit before scoring. The coordinator continued
other work. Requeuing just the six failed inference rows through the SQLite
store while the other evaluations completed was sufficient. All eight shards
finished and produced merged_metrics.json under the 150K task directory.
This incident did not require a worker restart or a change to the admission
timeout. The four remaining MMLU-Pro shards continued writing sample records.

On December 5 two standalone external comparison plans were staged on DFM.
The pinned upstream revisions are marianna13/prelude-9b-sft-v2 at
8670e89bb59dd491480a5c980179eed3083af9f3 and
openeurollm/Prelude-Marianna-midtrain-SFT-Propella-Excellent-v0.2 at
60664f28d2980eb34d4c36d139b667f76c0cb3e5. Downloads and verification scripts
are recorded in logs/repairs/prelude-external-dfm-20261205. Each standalone
plan has 1045 inference jobs, separate result directories, a local SQLite
authority, a shared database backup and an explicit stop request. CPU template
checks use each checkpoint's own tokenizer with thinking disabled. No runner
was started.

On 2026-12-05 Marianna MBPP shard 3/4 stopped at 318/320 samples with
`OSError: [Errno 7] Argument list too long`. The DFM installation of
`inspect_evals/mbpp/mbpp.py` now sends the generated program and the original
assertions to the same sandbox through `exec(cmd=["python", "-"], input=code)`.
Reapply the change if rebuilding this environment with the affected scorer.
Later that day the user authorized both runs. The campaign launcher cleared
the staging stops and started Marianna on DFM after the preceding GPU workload
finished, with Propella next in the same launcher.
External HF publication manifests identify the pinned snapshot using
`external_hf_revision` and baseline axes step 0, epoch 0. The publisher checks
the revision directory and config before assembling metrics. Native checkpoint
publications still require their trainer state. Marianna validated 5,174
metric entries from 450 source artifacts.

## DFM17 MBPP recovery on Mimir (2026-12-30)

The Dec 5 stdin workaround above is superseded for MBPP. On Prelude 5K,
shard index 3 hit the OS argument limit at sample 315/320. Switching to
`python -` exposed a second failure at 317/320. On early parser exit,
Inspect could still be writing stdin and raised `anyio.BrokenResourceError`.
The shared Mimir installation in
`dfm-evals/.venv/lib/python3.13/site-packages/inspect_evals/mbpp/mbpp.py`
now reads the entire UTF-8 input before compiling. Preserve the sandbox,
timeout, generated program and assertions when reapplying after upgrades.

```python
result = await sandbox().exec(
    cmd=["python", "-c", "exec(compile(__import__('sys').stdin.buffer.read().decode('utf-8'), '<string>', 'exec'))"],
    input=code,
    timeout=VERIFY_TIMEOUT,
)
```

Tested valid and invalid 500 KB inputs with Inspect's subprocess wrapper.
The NorPrelude scheduler ran the repair during the 15K pause with the
original Prelude 5K HF export. All 320 samples completed. Verify the server
model path, checkpoint receipt, sample IDs, scores, absence of sample errors
and archive checksum before reconciling a failed source row. The receipt is
`logs/training/prelude-dfm17-post/mbpp-repair-proof.json`. Count the extra
`repair-prelude-` row separately from NorPrelude's own 385 inference jobs.

## DFM17 dual loss of contact (2026-12-31)

Both runs had published through 25K. Last W&B heartbeats at 08:52 CET
reported history steps 33,863 for Prelude and 31,401 for NorPrelude.
Both SSH endpoints timed out at the 09:03 and 09:20 checks. W&B reported
both as crashed. These observations cannot establish process death or the
latest complete disk checkpoint. Verify old ownership and holds before
scheduler recovery. Preserve the two DFM17 W&B IDs.

On a replacement pair check the shared scheduler backup against actual
publication receipts. Restore each node's local data cache with the
DFM17 cache verifier before launch. The DFM operator helper
`logs/repairs/dfm17post/check_resume.py CHECKPOINT_DIRECTORY TAG` checks
DCP extents, 399 AdamW counters and the cursor. Its common checks passed
on the local 408K DFM15 ephemeral checkpoint. DFM17-specific checks still
require access to Mimir storage.

## DFM17 local 50K recovery (2027-01-02)

This supersedes the December 31 access blocker. The UCloud job API returned
SUCCESS for both retired Mimir jobs. No source compute instance was needed.
A short-lived [platform token](https://platform.cloud.sdu.dk/overview/platform-api-tokens.html)
in the Mimir workspace allowed listing drives via GET
`/api/files/collections/browse`, enumerating native checkpoint files via GET
`/api/files/browse` with sizes and obtaining individual transfer endpoints
via POST `/api/files/download`. Do not log tokens or transfer URLs.
The DFM operator scripts are under `logs/repairs/dfm17post/local50/`.
The incoming directories contain the original configuration, metadata,
optimizer state and 16 shards per model. The latest complete checkpoints were

| Run | Step | Next row cursor | Shifted tokens consumed |
|---|---:|---:|---:|
| prelude-dfm17-post | 33,500 | 22,743,494 | 8,781,824,000 |
| norprelude-dfm17-post | 31,000 | 21,040,535 | 8,126,464,000 |

Both passed the DCP extent check, all 399 AdamW counters, topology contract
and cursor verification. The local dataset is a checksum-verified copy of
`data/dfm17/post/prelude150k/dataset` in `/dev/shm/dfm17-post-150k`. Remap
only the tokenizer paths in the RAM copy after verification. The original
dataset and checkpoints stay unchanged.

The prior CUDA shim under `/work/dfm/tmp` was absent. The initial scheduler
attempt stopped before trainer entry. Use the local SQLite disk-resume plan
for these terminal segments. It runs eight ranks with two accumulation steps,
16 virtual packs, unchanged 150K cosine schedules and the existing W&B IDs.
Each segment stops at 50K and has 1,045 GPU evaluation jobs. NorPrelude waits
on Prelude's terminal training, wait, export and inference rows. Publication
runs independently. Check the current database via `plan/database.json` and
the trainer logs under each run's `control/disk/`. Do not relaunch the
archived shim attempt.

### DFM17-post local epoch extension (2027-01-02)

The 50K endpoint above is superseded for both models. The same DFM SQLite
runner now alternates Prelude then NorPrelude at 50K, 75K, 100K, 125K and
150K. Each run resumes its own previous regular disk checkpoint after 50K.
The 75K and 125K blocks select 123 benchmarks including seven ScaLA tasks.
The other three blocks use the full suite. CPU publication and checksummed
backups proceed independently of the GPU handoff.

Under `logs/repairs/dfm17post/local50/`, `extend.py` was a one-time import
that preserved the running claim. The combined plan passed preflight for
16,274 rows. Use `plan/plan.snapshot.tsv` for the extended definitions,
`plan/database.json` for live state and `watch_epoch.log` for two-minute
samples. The original TSV covers only 50K. Each run has separate backup
workers for 50K and later checkpoints. Verify receipts under
`backups/<run>/step_<step>.json` and each evaluation's
`publication/published.json` before declaring completion.
