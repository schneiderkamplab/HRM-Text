---
type: Runbook
title: Per-checkpoint evaluation windows and boundary repair
description: Bounded checkpoint clocks, explicit deferred-job repair, and persistent Rich monitoring on the two training nodes.
tags: [scheduler, watchdog, evaluation, recovery]
status: stable
last_updated: 2026-11-20
confidence: high
---
# Per-checkpoint evaluation windows

## Policy supersession, 2026-11-20

The user explicitly authorized **60 minutes per checkpoint and a longer total
pause**. This supersedes the original single 60-minute total-pause policy in the
[weekend runbook](weekend-watchdog.md) for windows containing multiple checkpoints.
Both nodes have `checkpoint_limits=true`, `max_checkpoints_per_pause=2` and
`pause_seconds=3600` in `/var/tmp/hrm-weekend-watchdog/config.json`.

A single checkpoint still has 60 minutes from the original training suspension.
A two-checkpoint window has an immutable 120-minute total ceiling. Each checkpoint
gets at most 60 minutes from its first dispatch, capped by that ceiling. Cleanup
begins 15 minutes before the corresponding deadline to leave time for draining
workers and restoring training. These are total allowances, not 60 minutes of
uninterrupted generation. Restarts do not refresh clocks. Missing legacy dispatch
evidence anchors the clock conservatively to the original suspension. Membership
is frozen when the window starts; adding checkpoints later cannot extend it.

Keep the existing 60-second polling, five-minute diagnostic threshold, ten-minute
stall threshold, two recovery attempts, two-minute backoff and ten-minute sustained
progress requirement. There is no evidence supporting larger stall/retry budgets.
The observed 250K timeout was a crowded evaluation window with late-starting tasks,
not a training limit; see the [deadline investigation](current-state/2026-11-20-weekend-deadline-verification.md).

## Explicit repair at a later boundary

`evaluation_window` metadata identifies the suspension checkpoint/control root
owning GPU work. The original `ckpt_path`/`ckpt_tag` identify the model being scored.
Deadline selection uses both identities, so backfill cannot escape cancellation.
Per-checkpoint cleanup preserves independent work for another checkpoint; total
window cleanup covers all unfinished GPU work. Completed results and independent
CPU publication remain intact. Unknown ownership or unsafe drain still blocks
recovery rather than permitting competing GPU work.

The authorized Ouro repair consists of the 15 failed 250K MultiIFEval jobs at the
300K boundary. The one job that completed during cancellation is excluded. Repair
clones run first, followed by native 300K evaluation. The next training marker has
terminal GPU dependencies on both groups; CPU merges and publication do not gate
training. The real 300K checkpoint wait still validates checkpoint availability.

Original failed rows and `watchdog_deferred` receipts stay unchanged. Each clone
preserves its 250K export, result directory and scoring configuration; pending
original merges consume the corresponding repair row. Immutable cache snapshots
and export-receipt hashes permit reuse under a changed served-model name, without
discarding additional cached answers from a subsequent repair attempt. This is a
single explicitly authorized repair, not automatic endless weekend replay.

Preparation/import tool: `python -m scripts.schedule_checkpoint_repairs`.
Use `--config`, `--manifest`, `--output`, `--boundary-job` and
`--next-training-job` to produce the reviewable candidate. `--apply --fence-owner`
requires the exact owned administrative fence and a stopped scheduler. Never stop
the trainer: use the scheduler's owned cooperative exit and journaled
`recover_scheduler` reattachment. Imports preserve live claim tokens; recovery
validates the surviving trainer's control root and boundary lock.

Local evidence is under
`/var/tmp/hrm-weekend-watchdog/repairs/ouro250k-at300k/`: candidate definitions,
immutable task/cache receipts, original-attempt archives, database backup,
`applied.json` and handoff receipts when committed. The operation ID is
`checkpointlimits20261120local`. Resume that same durable operation if interrupted;
do not clear an unexplained fence or launch another trainer.

## Deployment and verification

Identical 58-file source hashes were checked on both nodes before observer reload.
Mimir backup: `/var/tmp/hrm-weekend-watchdog/action-retention-backup/1795153685988685538`.
The focused scheduler/watchdog/repair/monitor suite passed **135 tests on each
node**, including real CPU worker cancellation, independent checkpoint survival,
restart-persistent clocks, training release and cache provenance. No production
trainer was killed for testing. Both detached observer supervisors and singleton
locks survived activation; receipts are `checkpoint-windows-before.json` and
`checkpoint-windows-enabled.json` in each node's watchdog state directory.

For status and manual disable, follow the [watchdog runbook](weekend-watchdog.md).
Rich health includes each checkpoint tag and deadline. Configuration changes need
an identity-validated observer reload; never signal a PID copied from this page.

## Live acceptance evidence, 2026-11-20 06:56 CET

The import committed 15 repair clones and 32 changed/new definitions after full
artifact/input/graph preflight. It preserved 7,170 cached answers. The owned
scheduler handoff completed; replacement scheduler3956326 reattached original
trainer2548058, which advanced to256420 and then256425 without a trainer restart.
The fence is released and no recovery incident/error is active. The actual database
selects exactly15 pending 250K repairs plus1046 native 300K GPU/export rows for the
future window; its computed total ceiling is7200seconds. `verified.json` records
these assertions. Native 300K evaluation follows repairs, then training continues.

Mimir independently advanced from302255 to302885 with its scheduler and both
watchdog processes alive, no hold, error or recovery incident. Both observers hold
their singleton locks. At06:56, the local Rich monitor rendered the active trainer
at256440 with a roughly3h46m estimate to300K (approximately10:42CET, subject to
training/checkpoint overhead). This is a boundary-triggered queue, not a wall-clock
appointment. The monitor restart test and handoff did not stop production training.

## Persistent local Rich monitor

`hrm-142:9` runs `scripts/watch_eval_monitor.sh`, displaying the local SQLite plan
with `--rich --interval 5`. The wrapper restarts a crashed/exited monitor after five
seconds. This was verified by terminating only the monitor child and observing a
replacement render the active training run. Ctrl-C intentionally stops the wrapper.
To relaunch in an empty tmux window:

```bash
bash /work/dfm/HRM-Text/scripts/watch_eval_monitor.sh
```

The wrapper uses the HRM environment and `/var/tmp` scratch. Closing the tmux
window, losing the container or killing the wrapper itself is outside its child
restart behavior. It does not launch training or own recovery.
