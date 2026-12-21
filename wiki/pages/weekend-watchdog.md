---
type: Runbook
title: Weekend scheduler watchdog — automatic recovery operations
description: Two-node automatic recovery, safety ownership, persistent evaluation deadlines, verification evidence and manual repair.
tags: [scheduler, watchdog, recovery, training]
status: stable
last_updated: 2026-11-20
confidence: high
---
# Weekend watchdog

**Policy update, 2026-11-20:** the user authorized 60 minutes per checkpoint and a
longer total pause. The [checkpoint-window runbook](checkpoint-evaluation-windows.md)
supersedes the single-total-hour policy below for mixed-checkpoint windows and
documents the explicit Ouro repair exception. Historical deployment evidence remains.

## Automatic deployment, 2026-11-20

**Supersedes the observation-only deployment and unfinished-work statements below.**
Both nodes now use `mode=recover` with explicit `recovery_protocol=1` admission.
Local watchdog2671380 is supervised by2043696; Mimir watchdog2708275 is supervised
by2641128. Both run detached with exclusive watchdog/supervisor locks and local
`/var/tmp/hrm-weekend-watchdog` journals. These PIDs are historical evidence;
always validate current boot/PID/start-time receipts before signaling anything.

Activation preserved original trainers2548058 locally and1349243 on Mimir, plus
their Redis/ranks and managed supervisor ownership. Per-root recovery policies
were enabled only after checking existing checkpoint/data/configuration contracts.
Future authorized training roots enroll automatically once a complete resumable
checkpoint can establish their contract. They cannot recover from weights alone.
No model configuration, scoring rule or approved queue order changed during
activation. The earlier CUDA smoke incident and200-step rollback remain recorded
in their dated section; activation does not erase that history.

The watchdog polls every60seconds, diagnoses after5minutes without useful progress,
and admits recovery after10minutes, with two attempts per incident and120-second
backoff. Ten minutes of sustained counter progress closes an incident. Evaluation
cleanup starts at45minutes, reserving15minutes for safe drain/restore within the
original60-minute suspension allowance. Process/watchdog restarts never refresh
that clock. Explicit holds, unknown ownership, incomplete checkpoints, unavailable
storage and unkillable workers inhibit recovery rather than license competing work.

Ouro's normal200K suspension was observed with `ready_at=1795130087.702256`,
`cleanup_at=1795132787.702256`, and `deadline=1795133687.702256`. The real CUDA
offload receipt reports zero remaining owned GPU memory. Mimir's automatic service
was subsequently verified at232590 with the original trainer and no open incident.
Local post-activation verification subsequently passed: its checkpoint wait and
HF export completed, the original trainer remained safely offloaded, both locks
were held and the persisted pause clock was unchanged. Subsequent live inference
reported32,527 generated tokens and707 successful generator requests, with numerical
advancement retained in `inference-progress-verified.json`. Native Transformers
judge servers return404 for `/metrics`; their progress uses task/shard completion
evidence rather than invented Prometheus counters. Identity-stale retired servers
are rejected, never counted as live progress. Rich monitoring now wraps its
watchdog record instead of clipping it behind warnings; all28 monitor tests passed
on both nodes, including an80-column visibility check.

The final isolated recovery selection passed105 tests on Mimir; local103 tests
plus the two added admission/service tests passed. Tests include a real detached
watchdog restart followed by test-scheduler death, owned-worker drain and useful
completion. The separate real-process deadline campaign proves crash continuation,
unchanged deadline, partial-result preservation, independent CPU publication,
controller resume acknowledgement and advancing CPU training. Its CUDA backend
is simulated; it is not evidence of injected production GPU failure. No further
CUDA experiments may run alongside any live production trainer.

Fresh preflights checked88,160 local and35,264 remote upcoming jobs with zero input,
publication-gate or artifact-isolation issues. W&B authentication returned HTTP200
on both nodes. The final53-file deployed source/test set has matching hashes and
timestamped remote backups. `automatic-before.json`, `automatic-enabled.json`,
and `automatic-verified.json` retain rollout/live verification evidence per node;
`actions/`, `operations/`, and `deadlines/` retain recovery operations and budgets.

## Historical observation deployment, 2026-11-19 (superseded)

**Not ready for unattended automatic recovery.** Both nodes have detached,
observation-only watchdogs. Automatic recovery is explicitly rejected by the
configuration validator. A diagnosed stall or expired evaluation pause produces
health/incident evidence; it does **not** restart processes, defer production
jobs, or resume training. In particular the requested one-hour evaluation limit
is observed, not enforced. Do not mistake an active observer for weekend readiness.

The source node uses `/work/dfm/HRM-Text` and the authoritative database
`/var/tmp/dfm11-architecture-comparison/jobs.sqlite`. The SSH node (Mimir,
`ssh.cloud.sdu.dk:2645`, configured host key) uses `/work/mimir/HRM-Text` and
`/var/tmp/node2-b-dfm11/jobs.sqlite`. This remote repository path was verified
live; it is not a reason to rewrite local data paths back to `/work/mimir`.

On each node, `/var/tmp/hrm-weekend-watchdog/` contains:

- `config.json`: explicit plan/database/control roots, original runner identity,
  runner argv, and credential-free environment with private runner/client scratch;
- `health.json`, `incident-*.json`: atomic phase/counter/deadline/incident records;
- `owner.json`, `supervisor.json`, and separate lifetime flock files;
- `supervisor.log`, `supervisor-health.json`: bounded restart diagnostics;
- `queue-preflight.json`, `wandb-auth.json`: read-only preflight/authentication evidence;
- `source-hashes.json` locally; Mimir source hashes are also in its plan's
  `watchdog-source-hashes.json`, and timestamped pre-deployment backups under
  `source-backup/`.

The plan's `watchdog.json` links the existing Rich/text monitor to local health.
Detached supervisors use new sessions and survive SSH disconnection. Singleton
locks were checked after launch. Neither scheduler nor trainer was restarted.
The source observer saw Ouro advance from 174410 through 175480; Mimir's observer
saw Transformer48 causal/target-only advance beyond 202385 after its normal
200K evaluation handoff. These are optimizer steps, not W&B history indices.

## Verified training recovery code staged, 2026-11-19

This update supersedes the earlier statement that a training-hang request handler
had not been implemented **in source**. The currently running supervisors still
use their pre-update code; no controller or trainer was restarted. Automatic
recovery remains disabled pending live-controller migration and end-to-end
scheduler recovery orchestration.

`training_suspend/recovery.py` now verifies and pins regular or ephemeral DCP
checkpoints. It checks all model/optimizer/EMA/step entries, optimizer parameter
groups, tensor shapes and every metadata-declared chunk, every payload archive's
ZIP CRC, exact resume cursors, immutable data/header identities and a resolved
configuration fingerprint. A registered state-schema fingerprint rejects missing
or changed model/optimizer state. It preserves rotating ephemeral payloads using
same-filesystem hard links under `.watchdog-recovery/<incident>/<tag>/`, without
changing the live trainer's checkpoint output destination. Recovery cannot roll
back before a checkpoint whose evaluation suspension has already been consumed,
which prevents overwriting an already evaluated artifact identity.

`training_suspend/recovery_requests.py` adds durable requests to the existing
supervisor. It prepares the checkpoint in a bounded subprocess, journals a
persistent two-attempt budget with two-minute backoff, then rechecks process
identities, user holds, optimizer progress, suspension state, pinned files and
data/configuration identity before stopping workers. Controller/request locks
serialize the destructive phase. Spontaneous optimizer progress or a new hold
cancels recovery. Malformed requests cannot crash the supervisor and kill the
trainer. Requests are copied to immutable per-request files before verification.
Worker-drain failure cannot return a new launch command. The original LR, W&B
identity and remaining suspension schedule are retained; optimizer/EMA resets
are forbidden. Each accepted operation records rolled-back steps.

Verification on real production checkpoint files was read-only apart from new
hard-link pins/receipts; no production trainer was stopped:

- Ouro regular 150K: 99 model tensors, 501 state entries, eight payload files;
  CRC verification completed in about16 seconds.
- Ouro ephemeral179500: full verification and pinned resume receipt passed;
  observed179625 implied125 rolled-back steps if recovery had been needed.
- Mimir Transformer ephemeral207500: 976 verified state entries; observed207525
  implied25 rolled-back steps if recovery had been needed.

Each node has `/var/tmp/hrm-weekend-watchdog/verified-training-resume.json` and
its managed control root's `recovery-contract.json`. These are verification
artifacts, **not** submitted recovery requests. No `watchdog-policy.json` was
enabled for either live trainer. Mimir source backups/hashes for this stage are
under `training-recovery-backup/` and `training-recovery-source-hashes.json`.

The local combined recovery/suspension/watchdog/cooperative test selection passed
69 tests, including real CPU DCP save/restore, corrupted payload CRC, missing EMA,
truncation, cursor/data mismatch, holds during verification, spontaneous progress,
unstoppable workers, unchanged settings and persistent retry budgets. The focused
training-recovery/fallback selection has28 tests and also passed on Mimir.

Remaining next actions are to implement/test crash-resumable scheduler recovery,
60-minute block deferral/restoration, progress coverage and a safe live-controller
upgrade. The live legacy supervisor cannot load the new handler merely because
its source file changed. The outer `training_suspend.launcher` waits for the
supervisor and terminates its dedicated Redis in `finally`; the supervisor's own
`finally` stops the trainer tree. Simply restarting either controller therefore
is not a live upgrade. A future handoff must preserve the exact trainer/Redis
identities, single-owner locks and scheduler boundary claim, and must first pass
isolated process tests. No such adoption/migration path is implemented yet. Do not
kill a production trainer as a migration test, start a second supervisor, or claim
readiness before the full fault campaign.

## Scheduler recovery and deadline campaign, 2026-11-19

This stage supersedes the earlier statement that only standalone scheduler
recovery primitives exist. A journaled orchestration path now exists and has
passed isolated process tests on both nodes. It is staged on disk, **not wired
into automatic watchdog actions**, and neither production scheduler nor trainer
has been restarted by this campaign.

`recovery_engine.py` fences dispatch, backs up the database, records claim tokens
and exact process generations, protects managed trainer/controller descendants,
drains interrupted workers, and reconciles claims under the database runner's
lifetime lock. Replacement launch uses a detached, locked wrapper and a durable
permit. Modern coordinators support an owned-fence SIGUSR1 handoff that leaves
trainer processes intact; legacy coordinators require a live ownership snapshot.
The engine resumes its own journal after helper crashes. An inaccessible process
that could belong to this coordinator inhibits replay; processes older than the
coordinator are excluded without reading their protected environments. This last
rule was required by an unrelated non-dumpable SSH service observed during tests.

`deadline.py` selects only GPU jobs tied to the exact checkpoint path/tag and
requires complete checkpoint payloads. It writes a durable repair manifest before
cancellation, preserves running claim tokens, and marks unfinished evaluation
work failed without spending ordinary task retries. CPU publication continues
with its original claim. Successful existing results remain successful; dependent
merges cannot consume failed incomplete inputs. A dead or unresponsive coordinator
uses the same journaled recovery engine with explicit fence delegation. The
operation retains its original pause receipt across restarts.

Scheduler holds now have generation-bound ownership receipts. Unowned canonical
hold text cannot be adopted or released merely because it looks familiar. A
model-switch receipt cannot bypass a separate active user hold. Final-boundary
pause clocks use checkpoint publication time and remain visible in bounded probes
while exact-checkpoint GPU work is unfinished, even after the trainer exits.
Legacy scheduler probes now validate the pinned boot/PID/start-time identity.

The disposable campaign has demonstrated:

- Scheduler death with a surviving worker: drain, exact-token replay and useful
  replacement work, without consuming task retry counts.
- Scheduler death with a surviving simulated managed trainer: the full recovery
  engine and real DatabaseRunner adopt the original training token, preserve the
  trainer process and complete the boundary without a duplicate launch.
- A shortened evaluation deadline through the actual enforcement function:
  cancellation preserves checkpoint payloads and a concurrent CPU publisher,
  releases the next training row, leaves incomplete merges blocked and runs the
  later evaluation block.
- Helper crashes after ownership capture and before replacement launch: the same
  durable operation resumes without duplicate replacement ownership.
- Exact-fence handoff guards, explicit stops, ambiguous process access, hold
  ownership and immutable suspension/final-checkpoint clocks.

The scheduler recovery stage backs up 15 source/test files on Mimir under
`/var/tmp/hrm-weekend-watchdog/scheduler-recovery-backup/`; hashes are stored in
`scheduler-recovery-source-hashes.json` locally and under the remote plan. The
local combined recovery, deadline, cooperative, monitor and training recovery
selection passed139 tests. The remote recovery/deadline/cooperative/watchdog
selection passed42 tests, followed by21 updated watchdog tests. These tests use CPU subprocesses and SQLite only;
they do not certify real CUDA restore or an enabled weekend service.

The 60-minute limit is still not enforced in production. The current deadline
helper starts cleanup at expiration; automatic integration must reserve cleanup
and restoration time within the total budget. Full CUDA restore fault injection,
progress coverage, bounded independent publication retries, live-supervisor
migration, automated admission/attempt accounting and live reconciliation remain
acceptance gates. No production deferred-evaluation manifest was created.

## Controller ownership migration, 2026-11-19

This update supersedes the earlier statement that no live adoption/migration path
exists. `training_suspend.migration` now transfers controller ownership while
preserving the existing trainer, ranks and dedicated Redis. The scheduler must
already be fenced and stopped, and the migration takes its lifetime lock. It
validates the managed control root, exact process identities, parent/child tree,
rank membership and active-training state; any hold or unconsumed suspension
inhibits the transfer. Environment snapshots are private files in mode0700
operation directories and are never printed.

The old outer launcher is frozen before its supervisor so its normal cleanup
cannot tear down Redis. Only those two controller processes are replaced. New
owners acquire launcher/supervisor lifetime locks, validate the immutable adoption
journal and publish their receipts. The new supervisor waits for a durable commit
before managing the surviving trainer. Failure before commit preserves the
trainer and Redis. Existing-process handles refuse PID reuse and report unknown
exit status as failure rather than inventing a successful training exit. The
scheduler then adopts the unchanged running training claim under its original
token. Controller migration is an explicit deployment option, not automatic
training recovery or authorization to ignore a user hold.

Isolated tests exercise the real launcher/supervisor with CPU trainer processes
and dedicated Redis, stubbing only GPU discovery. Tests verify unchanged resource
identities, Redis PONG, continuing step counters, singleton locks, user holds,
PID reuse and interrupted transfers at freeze, parent exit and launch preparation.
The combined test passes through scheduler recovery, controller migration and
DatabaseRunner reattachment of the original claim. The expanded local suite
passed147 tests before live transfer; the latest focused remote selection passed59.

The local live upgrade completed as operation `controllerupgrade20261119local`.
Trainer3975959, Redis3975876 and all eight rank identities remained unchanged;
Ouro advanced from187605 to188130 during verification. New outer launcher2493208
and supervisor2493209 own the existing trainer; scheduler2493215 reattached token
`e4c156fe5dbc4646adaa6deb18baec63`. Launcher, supervisor and boundary locks were
verified held, and the administrative fence was verified released. Evidence is
`/var/tmp/hrm-weekend-watchdog/controller-upgrade-verified.json`.

The first local helper encountered a briefly retained runner lifetime lock after
coordinator exit. It stopped safely before touching the training controllers; the
same journal resumed once the lock became available. Recovery now bounds that
lock wait to ten seconds without clearing it. Initial full-plan validation took
about two minutes while the trainer continued; new coordinator source now emits
startup phase and validated-row counters so this work is distinguishable from a
startup stall. A separate process-discovery fix retries transient exec-time
`/proc/environ` access failures and proves unrelated older ancestor trees before
excluding protected SSH services; unknown orphan ownership still inhibits replay.

Mimir transfer also completed as `controllerupgrade20261119mimir`: training
advanced from216070 to216385, preserving trainer1349243, Redis1349228 and all
eight ranks. New launcher2674993, supervisor2674996 and scheduler2674999 own the
original training claim. Its administrative fence is released; launcher, supervisor,
boundary and both watchdog singleton locks were verified held. The same
`controller-upgrade-verified.json` evidence path exists on Mimir. Source backups are in `controller-migration-backup/`, with
22 staged source/test hashes in `controller-migration-source-hashes.json` locally
and in the remote plan. Watchdog mode remains **observe** on both nodes. Automatic
action admission, the full CUDA restore deadline campaign, progress coverage and
bounded independent publication retries remain unfinished.

## CUDA test incident and recovery, 2026-11-19

**Shared-GPU CUDA checkpoint testing is prohibited.** This supersedes any earlier
assumption that a tiny test and sufficient free memory provide safe isolation.
The attempted two-GPU XXS watchdog campaign used GPUs6/7 alongside Ouro, with
more than80GiB free per GPU. Its first fixture also inherited the scheduler's
CPU-client GPU mask, so the intended stalled GPU worker exited before the test
deadline. The test trainer offloaded and restored through the real CUDA protocol,
then both test ranks and Ouro's production ranks6/7 reported unspecified CUDA
launch failures at the same time. The CUDA job handles differed. The precise
driver/IPC mechanism is unproven, but the temporal/device overlap is enough to
reject this test arrangement. No production trainer was deliberately signalled
as a fault-injection target; the test nevertheless disrupted production.

The test was stopped and all its training processes were verified dead. Recovery
fenced dispatch and backed up the authoritative database. The scheduler had
already failed Ouro's current/future boundaries and prematurely launched T24;
that wrong-order launch was stopped through its own control root. Its owned stop
was removed only after restoring the approved queue order. Historical completed
results were preserved. Twenty-six affected runtime rows (training boundaries
and vacuous terminal barriers) were restored to pending, comparing the complete
pre-incident backup and dependency descendants. No evaluation scores were marked
successful or retried as a substitute for missing checkpoint data.

Ouro's last observed step was191200. Full CRC/model/optimizer/EMA/cursor/data
verification pinned ephemeral191000:99 model tensors and501 state entries. The
recovery resumes with200 rolled-back steps, unchanged model/data/LR/W&B identity,
and remaining boundaries200K/250K/300K/350K. Complete candidate-plan artifact
isolation passed, and the store normalized and validated the full341708-row graph.
Fresh CUDA contexts and simple kernels passed on all eight GPUs; volatile
uncorrected ECC counts were zero. These checks do not establish the root cause.

Evidence and backups are under
`/var/tmp/hrm-weekend-watchdog/cuda-test-incident-20261119/`. The replacement
scheduler2536688 initially validated the repaired plan before launching the
verified resume. **Superseded by successful recovery verification:** new
supervisor2548049 and trainer2548058 loaded step191000, then advanced through
191240 and191385 at about3.2steps/second. All eight GPUs showed91–100% activity;
the correct Ouro200K claim was running, the fence was released, and the other
25 repaired rows remained pending. `progress-verified.json` records the exact
identities, claim token and row states. Mimir remained unaffected and advanced
past223155. Initial data replay/compilation took several minutes; no additional
restart was needed. A read-only py-spy attachment was permission-denied and was
not retried with elevated privileges.

`training_suspend.smoke_safety` now rejects occupied selected GPUs and any live
managed production trainer on the node, including offloaded trainers. The
smoke, boundary-smoke and watchdog-smoke harnesses invoke it. The GPU campaign
failed and is **not** an acceptance pass. Further CUDA fault injection requires
dedicated hardware with no active production trainer, not a free-memory override.
The failure also exposed an unfinished acceptance case: an unexpected trainer
exit can currently fail its boundary and advance the queue. Automatic recovery
must keep the sole supervisor alive for verified recovery and prevent unsafe
queue advancement before enabling weekend mode.

## Automatic-action implementation under test

`watchdog_actions.py` now persists action intent and incident budgets before
launching bounded detached helpers. Incidents retain their identity across phase
changes, helper restarts resume the same operation journal, and unknown surviving
workers inhibit competing launches. Terminal deadline cleanup remains available
after evaluation retry budgets are exhausted, without replaying that checkpoint.
The pause retains its original absolute deadline and reserves the last ten minutes
for cleanup/restoration. A completed deadline action requires a matching CUDA
resume receipt and advancing optimizer steps, or proof no training remains.
Unkillable helpers disable automatic actions rather than accumulate processes.

`training_suspend.enrollment` prepares future queued runs by verifying complete
checkpoint state before pinning a data/configuration/schema contract and enabling
a per-root policy. Missing or incomplete checkpoints do not grant recovery
permission. Existing contracts cannot silently change. The watchdog's production
configuration still rejects `mode=recover`; both installed services remain in
observation mode. CPU process tests verified dispatcher restart continuity,
one-budget scheduler recovery with useful work, two-attempt limits, helper
exhaustion, user holds, immutable deadlines and training-release evidence. These
changes are not a substitute for the failed CUDA acceptance campaign.

The subsequent local source adds opt-in failed-trainer retention: the existing
supervisor keeps its lifetime lock and outer Redis owner alive after a failed
training exit, journals the exact generation, and waits for a fully verified
recovery request. The dead-trainer path rejects live or mismatched generations
and still drains recorded surviving descendants before returning a resume
command. An isolated disposable CPU trainer was killed after controller adoption;
the real supervisor/outer launcher/Redis survived without launching a duplicate.
This does not yet solve supervisor/outer-launcher death or all suspension failure
paths and is **not enabled in production**. A combined72-test selection passed.

Training counter parsing now recognizes a resumed initial progress bar with an
unknown iteration rate, so the prior generation's larger step cannot masquerade
as post-resume progress. Repeated failed filesystem probes retain their diagnostic
clock and produce evidence after five minutes while still prohibiting automatic
mutations without trustworthy ownership/progress evidence.

The34-file action/retention source set was subsequently staged identically on
Mimir with backups under `action-retention-backup/1795127486501244493`; hashes
are in local `action-retention-source-hashes.json` and the same filename in
Mimir's plan directory. The expanded remote CPU fault/recovery suite passed88
tests. Both observation children were then identity-checked and restarted by
their existing detached supervisors (local observer2571709, remote2690225).
Both singleton locks and fresh training-phase health were verified; mode remains
`observe`. Receipts are `action-retention-observer-reload.json` on each node.
Training controllers were not restarted in this update. The standalone local
refresh script needed `PYTHONPATH=.` because it lived outside the repository;
the initial import failure performed no mutation. OKF validation remains the
same pre-existing oversized concept and14 artifact-link warnings.

An additional opt-in boundary guard now retains the running SQLite training
claim if its resource launcher dies before checkpoint completion. It persists
`boundary-recovery-required.json` with the failed owners and target, preserving
the original evidence on repeated polls. It neither launches a trainer nor
clears holds. A real DatabaseRunner/boundary test killed a disposable controller
and verified that a terminal-dependent next training row stayed pending; only
the simulated checkpoint completion released it. Six focused tests passed
locally. This guard is necessary queue-order protection, **not** automatic
supervisor replacement; that recovery path remains unfinished. The source/test
set was expanded to35 files and staged with fresh remote backups/hashes.
The remote boundary/DatabaseRunner suite passed46 tests. Ouro subsequently
advanced to192500 with the same supervisor2548049 and trainer2548058.

A recovery-contract audit corrected the optional routed/homogeneous category
input from `categories.npy` to `category_id.npy`, matching `dataset_new.py`.
The regression test verifies that changing actual category IDs changes the data
identity. This does not alter model configuration or training data; it prevents
a future recovery verifier from checking the wrong filename.

## Surviving-launcher supervisor recovery, 2026-11-19

The earlier statement that supervisor replacement was entirely unimplemented is
superseded **for a surviving resource launcher and trainer**. With recovery
explicitly enabled, the resource launcher now retains its dedicated Redis when
the supervisor fails and publishes `supervisor-exited.json`. It waits for a
durable request from the pinned live watchdog; it does not start another trainer.
The watchdog classifies the missing controller separately from training progress,
so a still-running trainer does not hide the missing recovery owner.

`training_suspend/supervisor_recovery.py` validates the failed generation, live
launcher/trainer/Redis, managed root, every rank's process ancestry and the free
supervisor lifetime lock. A replacement supervisor must be a direct child of
that same launcher. It adopts the original trainer and waits for an explicit
journal commit before acting. User holds, stale requests, unrelated ranks and
an unkillable replacement prohibit further action. Two attempts and a120-second
backoff are persisted per incident. A failed pre-commit replacement cannot kill
the surviving resources; a post-commit receipt failure cannot kill the newly
authorized supervisor. Watchdog completion additionally requires advancing
optimizer steps after adoption.

The real disposable CPU trainer/Redis campaign killed only its test supervisor;
the same trainer and Redis survived, the replacement held the singleton lock,
and useful progress continued. Rejection, budget and receipt-failure tests plus
the existing watchdog/boundary suite passed51 tests on each node. This source set was
staged on Mimir with backups and hashes. Existing production launchers have not
been migrated again to load this new owner loop, and automatic recovery remains
disabled. A dead outer launcher, dead Redis, or simultaneously dead trainer does
not qualify for this adoption path; verified checkpoint recovery/reconciliation
is still required for those cases. No production trainer was fault-tested.

## Export progress evidence, 2026-11-19

HF conversion now emits token-scoped `export-progress.json` receipts in the
scheduler ownership directory after configuration/tokenizer load, checkpoint
load, weight conversion/validation and completed output writing. The bounded
probe reads these explicit milestones and byte counts for only known model,
configuration and tokenizer files. It verifies that the temporary output path
belongs to the selected export identity. Timestamp changes alone are ignored;
no recursive artifact scan or periodic fake-progress heartbeat is used. Exports
have a separate watchdog phase while preserving the original evaluation deadline.
Model configuration, weight mapping and scoring were not changed.

The33-test export/watchdog selection passed on both nodes. Its first run exposed a stale
test fixture that mocked an empty HF configuration despite the existing required
`prefix_lm` field; the fixture now matches that contract and verifies all six
milestones. Before deployment the remote conversion source hash matched the local
pre-change HEAD, so no node-specific model adaptations were overwritten. The
expanded41-file source set has remote backups and updated hashes. Checkpoint
write progress and inference token counters still need equivalent coverage.
After staging, live optimizer progress was verified at Ouro194015 and
Mimir Transformer225995; production watchdogs remained observation-only.

## Checkpoint, inference and publication progress, 2026-11-19

Checkpoint probes now derive only the latest/next regular and ephemeral paths
from the resolved cadence, read known per-rank DCP file sizes, and count completed
metadata only when its step/tag/world size match and all expected rank files and
DCP metadata exist. No directory enumeration is used. The live source probe
recognized the194000 ephemeral checkpoint while Ouro advanced through194335.
These are progress counters, not payload-integrity proofs or resume permission.
An unfinished growing checkpoint has a distinct phase and still uses verified
training recovery if it truly stalls.

Shared-server snapshots now pin generator/judge identities and local metric
endpoints at acquisition. The bounded watchdog probe counts only generated-token
and successful-request counters for the expected served model and active jobs.
Busy gauges, HTTP health, timestamps and unrelated models do not establish work.
PID reuse, nonlocal endpoints, redirects, oversized responses and nonfinite
counters are rejected. Installed vLLM metric definitions were inspected locally.
Existing live schedulers need their later controlled reload to emit these new
endpoint records; this source deployment does not retroactively update their
in-memory server pool.

W&B-writing CPU tasks now persist retry eligibility in SQLite, using30-second
exponential backoff capped at300seconds within their existing retry budgets.
Backoff holds no CPU lease; GPU admission and completed local artifacts remain
independent. Failed/exhausted rows are not silently requeued. The runner stays
alive for future eligible publication work, and read-only monitors support older
databases without creating tables. Tests exposed and fixed all readiness-query
time bindings and terminal-barrier rearming after this schema extension.

Runnable work with no active claim is now diagnosed as a scheduler stall instead
of being hidden indefinitely as intentional waiting. Fresh measured insufficient
GPU headroom and a pending publication backoff remain intentional waits; startup
validation counters distinguish slow plan loading from a stuck scheduler.
The combined progress/store/runner/monitor suite passed152 tests on each node. The47-file
source set was staged with remote backups and hashes; automatic production mode
remains disabled pending deadline acceptance and controlled service upgrades.
Fresh bounded probes on both nodes reported training with no probe error at
Ouro195760 and Mimir227805. Evidence is `progress-coverage-probe.json` in each
node's watchdog state directory. OKF validation still reports only the existing
oversized request-scheduler concept and14 unresolved historical artifact links.

## Deadline restoration and isolated campaign, 2026-11-20

Deadline cleanup now writes a generation-matched `watchdog-deadline.json` before
cancelling evaluation work. Replaying an operation cannot extend either its
original start or absolute deadline. The sole supervisor bounds CUDA restoration
and rank acknowledgement using the remaining time, leaving time for disk fallback.
Restore controllers run in separate sessions; recorded helper descendants must
drain before fallback. An unkillable helper records a durable blocker and prohibits
another restore or training launch. The watchdog exposes those blockers as errors.

**Superseded cleanup reserve:** the earlier ten-minute cleanup reserve is now
fifteen minutes within the same sixty-minute maximum (scaled to one quarter for
shortened tests). This accommodates observed multi-minute disk-resume data replay
plus verification/coordinator recovery. Unfinished evaluations begin terminal
cleanup at45minutes; restarting never grants a fresh allowance. User holds and
occupied GPUs remain safety gates, not permission to exceed ownership checks.

For opted-in managed runs, disk fallback now pins and fully verifies the exact
regular suspension checkpoint through the bounded recovery verifier before
stopping the trainer. It cannot substitute a different checkpoint, reset optimizer
state, or bypass an explicit/unowned hold. Boundary-keyed fallback budgets persist
two attempts with120-second backoff. Invalid proof, failed worker drain or exhausted
budget preserves a blocked owner instead of letting the queue advance falsely.

The isolated CPU campaign uses real SQLite dispatch, worker processes, owned holds,
the controller's restore/release protocol and a live CPU trainer; only CUDA backend
operations are simulated. It injected a crash after committed cancellation, resumed
the same journal with a deliberately refreshed caller clock, drained the stalled
worker, observed matching resume acknowledgement and new steps before the original
deadline, preserved partial results and the running CPU publisher, blocked the
incomplete average, and ran the later evaluation. It passed in1.54seconds. Evidence
is under `/var/tmp/hrm-weekend-deadline-cpu-campaign/` locally. This is not a real
CUDA-driver restoration pass and does not supersede the dedicated-hardware rule.

The expanded restoration/recovery selection passed110 tests locally and110 on
Mimir, including exact regular-checkpoint payload verification and rejection of
substitution by an otherwise valid ephemeral checkpoint. Mimir retained the CPU
campaign artifacts under `/var/tmp/hrm-weekend-restoration-campaign-20261120/`.
The51-file source set was backed up and hashed before controller rollout.

Controller upgrade preflight found that an already-adopted Redis/trainer need
their committed ownership receipt, rather than direct parentage, to prove
ownership. `migration.capture` now validates that receipt against the live
launcher, KVS address, trainer and rank tree; repeated-upgrade tests passed10
cases on both nodes. The local snapshot refresh also briefly encountered normal
ephemeral checkpoint writing; the earlier valid snapshot was retained and the
recovery engine performed fresh identity checks before transfer.

Both v2 controller transfers reached replacement-scheduler startup without
restarting a trainer. Local new launcher2650750/supervisor2650755 retain
trainer2548058; scheduler2650836 preserves claim81f9dbc78605464c85c05c83bc9815f7.
Mimir new launcher2703558/supervisor2703561 retain trainer1349243; scheduler2703568
preserves claim34a618c4c8c24f4984c14a7ee65fc4c4. Original Redis/rank identities
were revalidated and optimizer progress reached198195 locally and230350 remotely.
These initial checks do not yet certify scheduler plan loading/reattachment;
final lock/fence/progress verification remains pending. Automatic mode is still
disabled. Journals use operations `weekendv220261120local` and
`weekendv220261120mimir`; snapshots/configs are `weekend-v2-before.json` and
`weekend-v2-config.json` under each watchdog state directory.

Mimir's final v2 verification subsequently passed at230505: scheduler2703568
reattached the original token, all launcher/supervisor/boundary/watchdog locks were
held, its administrative fence was released, and original trainer/Redis/ranks
remained alive. The operation is `complete`; `weekend-v2-verified.json` records
the evidence. Local scheduler2650836 remains live in initial full-plan loading
at this checkpoint; no restart is authorized merely by an observation timeout.

**Superseded, 2026-11-20:** Local final verification subsequently passed at198690.
Scheduler2650836 reattached the original claim, released its fence, and retained
the original trainer2548058, Redis2548036 and eight ranks. Launcher, supervisor,
boundary and both watchdog locks were held. Both v2 operations are now complete;
each node's `weekend-v2-verified.json` records the evidence.

The final automatic-service campaign also passed using disposable CPU processes:
the detached supervisor replaced a killed observer, then the observer recovered
a killed scheduler, drained its surviving worker, preserved claim accounting and
verified a useful result. The final recovery selection passed105 tests on Mimir;
locally the previous103-test selection plus both added admission/service tests
passed. Automatic admission now requires `mode=recover`, `recovery_protocol=1`,
an absolute executable argv, SQLite/persistent-vLLM flags, an explicit PATH and
isolated `/var/tmp` scratch. Production configuration remains observation-only at
this checkpoint. Missing resource-launcher ownership and unkillable checkpoint
verifiers now inhibit recovery explicitly; surviving trainer progress cannot
override those safety failures.

## Policy and observation implementation

Poll every 60 seconds, diagnose after 300 seconds, request recovery in the health
record after 600 seconds. Retain the original `suspend_ready.json.ready_at` by
control-root/generation identity; a restart cannot create a fresh 3600-second
allowance. Missing or future suspension timestamps inhibit action. Two-attempt
budgets, 120-second backoff, and 600 seconds of consecutive progressing samples
are represented in the pure incident state machine. Observation does not spend
recovery attempts. Holds and failed probes inhibit actions; leaving a hold starts
a new observation window without fabricating useful progress.

Useful progress currently includes numerical optimizer/task counters and completed
job counts. GPU utilization, process existence and log mtime are not progress.
Training has its own phase so concurrent CPU publication cannot hide a training
stall. Filesystem and SQLite probes run in subprocesses with a 30-second bound;
probe termination is also bounded. An unkillable probe writes `disable` and stops
rather than creating repeated stuck children. No artifact-directory recursion is
used in periodic probes. Configured control roots and known log files are read.

Coverage is incomplete: token-level shared-server progress, exact Inspect sample
journals, explicit export/checkpoint heartbeats and publication sync receipts still
need integration. Intentional external GPU occupancy/prerequisite classification
also needs stronger evidence before recovery can be enabled.

## Status, disable, and restart

Run from the node's repository with its Python (`hrm` locally, `hrm-node2` on Mimir):

```bash
python -m eval_scheduler watchdog status --config /var/tmp/hrm-weekend-watchdog/config.json
```

Disable new watchdog actions by creating `/var/tmp/hrm-weekend-watchdog/disable`. The child
exits after its current bounded probe/poll and its supervisor exits too. This does
not stop production training or clear any hold. An already accepted action may
still be completing: inspect `actions/current.json` and its operation journal,
and use an explicit scheduler/training hold to prohibit further recovery. Do not
kill a helper midway through claim transfer or checkpoint verification without
reconciling its journal. The sole training supervisor retains its normal restore
responsibility. Never delete lock files to break
a lock. Before immediate termination, validate `owner.json` or `supervisor.json`
with `training_suspend.protocol.validate_process`; never signal by PID alone.

To restart, inspect the recorded disable/error reason, remove only that watchdog's
`disable` file, and launch detached from the correct repository:

```bash
TMPDIR=/var/tmp/hrm-weekend-watchdog/runner-tmp \
setsid python -m eval_scheduler watchdog supervise \
  --config /var/tmp/hrm-weekend-watchdog/config.json \
  </dev/null >>/var/tmp/hrm-weekend-watchdog/supervisor.log 2>&1 &
```

Both locks and fresh numerical progress must be checked afterward. The supervisor
stops after five short-lived failures, with restart delays capped at 60 seconds.
Container/node replacement and inaccessible local storage require manual recovery.

## Tested recovery building blocks, not an enabled recovery service

`eval_scheduler.watchdog_recovery` provides:

- transactional dispatch-fence ownership that refuses unexplained/user fences;
- exact token reconciliation under the database runner lifetime lock, without
  incrementing ordinary task retry counters;
- explicit adoption of one surviving managed training claim, validating launcher,
  supervisor, active control-root identity and boundary lock; no reset to pending
  and no fresh launch if the launcher disappears;
- process-tree snapshots and bounded identity-checked TERM/KILL, with protected
  identities and refusal to continue when workers survive;
- GPU-evaluation deferral transactions and durable repair manifests. Completed
  results and files are preserved, unfinished work is failed, success-dependent
  aggregates stay blocked, and terminal training gates can advance.

These lower-level functions require complete worker/request-drain evidence.
The subsequently implemented recovery engine supplies that evidence in isolated
tests; automatic production admission remains disabled. No production deferred manifest has been created.
Reattachment receipts (`watchdog-reattach.json`) are only accepted for the exact
running token/database and only when every remaining running claim is that one
managed trainer. They must not be fabricated merely because a scheduler died.

Temporary-process tests demonstrate that killing a scheduler can leave its worker
alive, that the recorded worker can then be drained without touching an unrelated
process, and that an unkillable worker aborts recovery. Database tests verify stale
tokens, locked runner ownership, preserved retry budgets, training reattachment,
and partial-result deferral with training readiness and blocked averages.

## Historical verification and acceptance checklist (superseded above)

The final focused scheduler/monitor/cooperative suite passed 90 tests locally;
all 19 watchdog tests also passed on Mimir. Checks
run against disposable CPU processes/SQLite databases, never a production trainer.

Per-node queue preflights checked 88,160 local pending 24-block/Embla jobs and
35,264 Mimir B24/full-BP continuation jobs. Both reported zero input issues,
zero publication-gate issues and zero artifact-isolation issues across their full
candidate plans. Each node had one live managed supervisor. W&B GraphQL viewer
authentication returned HTTP 200 at `https://api.wandb.ai` on both nodes. GPU model
execution and future checkpoint payload completeness are not certified by these
CPU preflights. Existing plan definitions and approved queue order were preserved.

Before enabling recovery, finish all of the following:

1. Complete automatic request admission and future-run recovery-contract
   initialization for the migrated supervisors. Both current live supervisors
   now support the tested handler; neither has automatic training-hang policy
   enabled yet. Never substitute weights-only resume.
2. Complete crash-resumable orchestration of fences, whole-tree/shared-server
   ownership snapshots, cooperative cancellation, bounded termination, request
   drain, token recovery and scheduler restart. The local active training claim
   predates the ownership ledger; automatic adoption needs explicit reconciliation.
3. Integrate deadline-driven block selection, durable deferral, owned-hold release
   and GPU-clear CUDA restoration. Validate later blocks remain runnable and
   incomplete publication cannot publish a partial score.
4. Complete the progress coverage above and independent bounded W&B retry handling.
5. Run the full isolated fault matrix: training/suspension/inference/publication
   scheduler death, actual runner reattachment without duplicate launch, blocked
   clients, long legitimate work, restart-persistent timeout with CUDA restoration,
   corrupt/missing/complete checkpoints and exhausted budgets. Current unit tests
   and temporary-process tests do not constitute that end-to-end campaign.
6. Reconcile live ownership on both nodes, observe the resulting implementation,
   then explicitly enable the tested automatic-action path and verify progress.

For post-weekend repair, use committed deferral manifests to identify failed jobs
and their original artifact identities. Preserve completed shards; repair inputs
or retry only affected incomplete work, then recompute dependent merges/averages
before publication. Do not mark deferred work successful or bulk-reset historical
failures. No same-weekend automatic retry of deferred checkpoints is authorized.

Repository OKF validation still fails on the pre-existing 51,441-byte
`model-architecture/request-shared-eval-scheduler.md` concept; the new runbook
adds no validator errors. Fourteen existing artifact-link warnings also remain.

Related: [training continuity](training-continuity.md),
[cooperative suspension](cooperative-cuda-suspension.md), and
[node deployment](model-architecture/node2-deployment.md).

### B24 recovery verifier buffer false positive — 2026-11-21

**Superseded later the same day:** the fix was deployed and production payload
verification/enrollment passed. See [weekend readiness](weekend-readiness-20261121.md).
The following records the earlier diagnostic state.

Read-only two-node check during fast-wide development: local T24 reached its
normal100K suspension and evaluation requests advanced; Mimir B24 advanced
318890→319045 with99–100% GPU utilization. Both nodes report zero volatile
uncorrectable ECC and substantial disk headroom. Receipt:
`logs/analysis/xxl-wide-fast-20261121/two-node-health.json`.
Mimir watchdog enrollment is marked `recovery_ready=false`: `verify_payload`
in `training_suspend/recovery.py` treats every `model.*` state entry as a
parameter and demands moments/EMA/step. B24 has persistent buffer `model.zL_init`;
metadata for step300000 has51 model entries and only this buffer lacks first
moments. This is a verifier false positive, not evidence of broken training or
missing parameter state. Automatic disk-checkpoint recovery readiness remains
unqualified until the verifier distinguishes buffers from optimizer parameters.
No remote runtime or scheduler changes were made in this health check.
