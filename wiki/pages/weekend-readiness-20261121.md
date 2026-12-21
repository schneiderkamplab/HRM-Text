---
type: Operational Report
title: Weekend training readiness — 2026-11-21
description: Two-node continuity audit and Mimir persistent-buffer recovery fix.
tags: [training, operations, recovery, weekend]
status: stable
last_updated: 2026-11-22
confidence: high
---
# Weekend training readiness — 2026-11-21

The user paused the separate XXL-wide implementation and prioritized weekend
training continuity. No further experiment reservation or production promotion
was made. This is a point-in-time readiness check, not a guarantee against future
hardware or infrastructure failure.

## Verified state at 09:13–09:14 UTC

- Mimir B24 advanced from 318890 through 319045 to **321365**; a complete
  ephemeral checkpoint at321000 was observed. Scheduler alive, no administrative
  fence or explicit hold, no active watchdog incident. Recovery enrollment now
  passes. The next boundary remains350000.
- Local T24 reached its normal100000 cooperative suspension. Its original
  trainer is offloaded while the scheduler evaluates that checkpoint; it is
  not currently taking optimizer steps. Evaluation progress is real:249 GPU
  jobs completed and797 remained at the snapshot, with advancing request/token
  counters. No active watchdog incident or scheduler fence.
- Both watchdog and watchdog-supervisor process identities validated, and their
  exclusive locks were held. Neither watchdog is disabled. Both schedulers
  report alive. Existing policy remains recover mode,60-second polls,
  diagnosis after300 seconds without progress, recovery after600 seconds,
 3600-second pause budget and at most two checkpoints per pause. Local100K's
  original pause deadline is10:01:57 UTC; the clock was not reset by this audit.
- Earlier hardware check found zero volatile uncorrectable GPU ECC errors and
  ample disk headroom on both nodes. No CUDA fault/offload smoke was run.
- Read-only queued-work preflight passed **85649 local** and **22041 Mimir**
  pending selected continuation jobs: zero path/preflight issues, zero CPU
  publication dependency gates, zero artifact-isolation issues. One live
  training supervisor was verified per node. Future checkpoint payloads do not
  yet exist; W&B authentication and GPU model smokes were not tested.

Evidence is retained under `logs/analysis/weekend-readiness-20261121/`, with
per-node `readiness-20261121.json` and `queue-preflight.json`. Runtime monitoring
continues through the existing detached watchdogs, not an assistant session.
CPU publication remains independent of training; original supervisors own resume.

## Mimir recovery fix

Supersedes the unresolved readiness finding in the
[watchdog runbook](weekend-watchdog.md#b24-recovery-verifier-buffer-false-positive--2026-11-21).
The checkpoint verifier incorrectly demanded optimizer moments for persistent
buffer `model.zL_init`. `training_suspend/recovery.py` now recognizes that exact
buffer only for explicitly supported architectures, with configuration-derived
shape/dtype validation. Every parameter still requires moments, EMA and step;
optimizer parameter groups must match exactly. Unknown missing optimizer state,
wrong buffer shape/dtype, incomplete storage and corrupt payloads still fail.

Six new DCP cases cover valid buffers and rejection paths. All34 recovery tests
passed locally and on Mimir. The real B24 step300000 payload passed full
verification in6.51 seconds, then enrollment returned `recovery_ready=true`.
A subsequent fresh probe reports `needs_enrollment=false`. Trainer and supervisor
identities remained unchanged; no production restart was needed. Historical
`health.last_action` may still show the earlier failed enrollment; use the fresh
policy/contract and verification receipt to distinguish it from current state.

Deployed recovery module SHA256:
`54373017c5c9fd8423147f7b65d66f2c0dba36baea6c359fa7a242e9a1628266`.
Remote backup: `/var/tmp/hrm-weekend-watchdog/source-backup/buffer-fix-20261121/recovery.py`.
Production proof and test XML are copied into the Mimir evidence directory.

Related: [training continuity](training-continuity.md),
[weekend watchdog](weekend-watchdog.md),
[paused fast implementation](model-architecture/xxl-wide-fast.md).

## Follow-up — November 22, 16:36 UTC

Both nodes are actively training under the scheduler. Local now runs S24,
advancing210535→210785 since the preceding watchdog sample; Mimir now runs
B_fullbp_prefix_target_dfm11, advancing301955→302105. Latest observed complete
checkpoints are210500 and302000 respectively. Both recovery enrollments are
ready, scheduler processes are alive, watchdog/supervisor identities validate,
and both exclusive locks are held. No current incident, pending recovery,
explicit hold or administrative fence was reported. GPU utilization is96–100%,
temperatures48–63°C, and volatile uncorrectable ECC counts are zero on all16
GPUs. Storage headroom remains ample. This supersedes the previous active-model
snapshot, without asserting that every historical evaluation succeeded.
Evidence: `logs/analysis/weekend-health-20261122/`. Implementation remains paused.
