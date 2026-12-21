---
type: Runbook
title: Training continuity recovery journal, November 2026
description: Verified recovery incidents, checkpoint replays and outstanding evaluation repairs.
tags: [training, recovery, evaluation]
status: draft
last_updated: 2026-12-04
confidence: high
---
# Training continuity recovery journal

See the [training continuity runbook](training-continuity.md) for operating policy.

### DFM700K evaluation failures observed (2026-11-24 10:09UTC)

DFM training resumed and reached703160, but700K has566 failed DFM inference
rows and178 failed EuroEval inference rows. Prior runner operation
`69fa5ace84c24d4b9a9f41e5c5eca0921` logs vLLM TimeoutExpired and unhealthy
server replacement; root cause not yet established. Current operation
`74b27c18737345b4b9e4718deee1c89c1` is processing surviving CPU publications.
Do not call700K complete or compare partial averages. No failed rows reset
during this status inspection. Mimir350K GPU evaluation is active without
failed rows in the observed block.

### DFM700K confirmed snapshot regression and fix (2026-11-24)

The November23 artifact-flow guard inadvertently validated SQLite runtime
snapshots as fresh plans: `export_tsv` creates an empty temporary TSV, so every
historical row looked new. `_export_idle` did not catch the resulting ValueError;
traceback in watchdog operation21cd340f75254dd49f83d1754fe4c27c1 proves the
700K boundary scheduler crash. This supersedes any inference that the first
failure was vLLM model startup. Historical B-full multilingual average roots
were the rejected contracts, unrelated to700K inference.

Fixed by separating private existing-authority serialization from validated
plan writing. Imports/edits/new TSV plans still validate; SQLite snapshots
faithfully serialize existing rows without revalidating legacy contracts.
Regression test covers a historical invalid contract, unchanged DB/TSV data,
and continued rejection on new-plan writes.69 targeted tests pass; full
production snapshot export succeeds (1391427619 bytes,22.77seconds).
Guarded scheduler reload PID3567552 waits for750K boundary; verified state
`waiting_for_boundary`. Current trainer was not restarted. The live runner
has not yet loaded this fix; do not claim activation before reload receipt.

After initial recovery, vLLM replacement also hit the second10-second wait in
`terminate` (after SIGKILL). Failed cleanup leaves leases registered and subsequent
acquisitions encounter the same unhealthy process. Server logs show normal
HTTP200 requests followed by scheduler-triggered shutdown, not an established
model-loading timeout. Why processes did not reap is unresolved; no unsafe
ignore-and-reuse-GPU workaround applied. Watchdog recovered evaluation and
released training.744 failed inference rows (566 DFM,178 EuroEval) are inventoried,
not reset, in `logs/analysis/dfm-700k-incident-20261124/failed-jobs.json`.
Recovery must use a scheduler-owned suspension window; do not dispatch alongside
the trainer or compare incomplete700K aggregates. Investigation receipt and
reload launch record are in the same directory.

### Explicit700K replay at750K preparation (2026-11-24)

User explicitly requested all failed700K evaluations at the next checkpoint.
Candidate under `logs/analysis/dfm-700k-incident-20261124/replay-at-750k/`:
744 failed inference rows, preserved checkpoint/model/output identity, assigned
`evaluation_window` to750K. The750K checkpoint wait heads depend terminally on
those retries, placing700K inference before750K inference. The epoch2 final
training continuation directly gates on both checkpoints' inference attempts;
CPU publication remains outside training gates. Disposable full-database
simulation preserves the active750K training row. Window accounting verifies
744 old-checkpoint plus1046 new-checkpoint inference/export jobs, with two
bounded checkpoint allowances under the existing watchdog policy. Ten window/
repair tests pass.431 historical deadline-deferral entries require archival and
explicit clearing for the user-authorized replay. Installation status is recorded
in `installed.json`; do not treat the candidate as installed without that receipt.

Replay installation completed and read back at10:46UTC:744 jobs pending,
two checkpoint windows registered, final training gate and750K head updated,
431 prior deferrals archived/cleared. Administrative lock released; sole active
job remains the original750K-bound trainer. `installed.json` confirms applied.
Existing completed700K outputs were not reset.

User clarification, 2026-11-25: failed training must release GPUs to the next
qualified working experiment, rather than retain an exited trainer's claim
indefinitely. Preserve failure evidence and checkpoint safety, and keep explicit
user stops/pauses effective. Ensure the fallback gate bypasses stopped branches;
terminal failure semantics alone cannot bypass a deliberately paused run.
This supersedes the newly added cross-attention failure-retention policy.

2026-11-26 cross-attention override: the user explicitly requested keeping
B DFM15-daen H3/L5 BP18 cross-attention running by recovering failed checkpoint
saves from verified disk state. This supersedes November25's advance-to-fallback
policy **for that experiment**. Transformer48 remains user-paused at467400.
The existing sole supervisor retains failed trainer ownership; the scheduler
watchdog requests verified recovery immediately on a confirmed exit, and
run-specific120-second sustained progress resets the incident budget.
See [DFM15-daen continuity](dfm15-daen.md#cross-attention-continuity-policy-2026-11-26)
for diagnostics and receipts. Never restart over an explicit user hold.

## Reset and stale-boundary recovery — 2026-11-29

Mimir was replaced by `j-12484017-job-0`; SSH now uses port **2623**
(previous port2645 is superseded). Persistent `/work/mimir/HRM-Text` survived,
but `/var/tmp/node2-b-dfm11/jobs.sqlite` did not. Restore from the recent
`plan.snapshot.tsv`, not the original November18 `plan.tsv`. The snapshot has
215267 rows. Treat restoration as recovery of existing definitions/runtime;
reimporting every historical row as a newly authored contract falsely applies
current artifact-flow requirements to legacy runtime log directories. Preserve
history, normalize the progress graph, check artifact isolation, and apply new
edits through the store's normal validation. Recovery scripts and receipts are
under `logs/repairs/node-recovery-20261129` on each node.

Micro's latest verified complete native checkpoint was
`ephemeral_step_342000`; payload verification covered287 model/optimizer/EMA
state entries. Last persisted progress was342435:435 updates to replay, about
four minutes at0.55seconds/update. The recovery contract still pinned the old
run name and pre-cosine schedule. Reconstructing exactly those four old fields
reproduced its hash; reconcile only the previously user-authorized Micro name,
third-epoch cosine start/end and floor, preserving an archived old contract.
Mount identity changes require matching file size, mtime and header hash before
reconciling device/inode pins; arbitrary data/config differences remain errors.

DFM reached and saved450000 at01:11:31UTC, then remained suspended while its
reattached scheduler claim still targeted400000. At05:20:39UTC this represented
about4.14hours/33.1B200 GPU-hours of idle capacity, with no optimizer rollback.
`run_boundary` now handles a later suspension while retaining GPU ownership;
validate the actual checkpoint tag as well as step, and record the actual
suspension time/step for deadline enforcement. Seven CPU tests passed, including
400→450 boundary recovery. A mock must check checkpoint tags, not merely accept
any requested step.

Recovery also exposed a missing `scripts.stop_training_at_complete_checkpoint`
helper in DFM's frozen training-code copy. The expired restore budget forced disk
fallback and that import killed the supervisor. Copy the required helper into
frozen launch code and validate fallback imports before launch. The resource
launcher can survive a dead supervisor; process existence alone is not training
health. DFM was scheduled to restart from450000 after verified empty GPUs and
exact-identity cleanup of the dead supervisor's remaining launcher resources.

Prevention: retain scheduler snapshots **and** watchdog configuration on shared
storage; add independently monitored node heartbeats and alert on exhausted
recovery attempts. An in-container watchdog cannot survive container deletion.
Keep bounded native checkpoints (Micro500-update cadence limits rollback to
roughly4.6minutes) and verify increasing optimizer steps after every recovery.
Do not equate outage duration with discarded completed training, or mark
unrun/deferred evaluations as successful.

The reset also removed Mimir's W&B authentication. Restore only the required
service credential without logging it; verify authentication before launching.
The first restored342K launch exited at W&B initialization; the existing
supervisor subsequently recovered it after authentication was restored.
Recovery requests must use the **current generation's** parsed resume step342000,
not the old log's342435: the progress guard correctly rejected the stale value.
Mimir's watchdog source lacked the already-tested immediate trainer-exit recovery
logic deployed on DFM; it was synchronized and its worker restarted under its
existing supervisor. On DFM, scheduler SIGTERM left a generated
`{"source":"database_runner"}` stop marker; clear that specific administrative
marker before relaunch, while preserving explicit user stops.

Recovery validation:53 CPU tests passed (7 cooperative-boundary,9 evaluation
budget/deadline,37 watchdog/action tests). DFM's frozen-code fallback helper also
verified the actual450K checkpoint. At approximately05:41UTC DFM completed new
updates beyond450000 at about3.95updates/s, ending roughly4.5hours/36B200
GPU-hours of idle time. Native disk resume retained all450K updates. Additional
restart latency came from validating584394 historical scheduler rows and
replaying450000 sampler batches; cursor-based equivalent resume and archiving
completed queue history are separate performance improvements to qualify.

At05:43UTC both scheduler-managed trainings were confirmed advancing:
DFM450545 (including a new450500 ephemeral save) and Mimir342035. Both watchdogs
reported phase`training`, with no error or waiting condition. Mimir's last
pre-reset log was approximately23:47UTC November28; return to useful updates
around05:43UTC November29 implies about6hours/48B200 GPU-hours of unavailable
capacity, separate from435 discarded updates (~0.53GPU-hours). Combined with
DFM, incident/recovery capacity loss is approximately84B200 GPU-hours; this is
not a billing claim. Both original optimizer schedules and existing W&B run
identities were preserved. External node-loss/failed-recovery alerting is still
a recommended follow-up, not an implemented external monitoring service.

## Mini-Helpful400K/450K replay — 2026-11-29

User explicitly requested preparing both missing blocks, suspending training,
running them, and resuming. Preparation under
`logs/repairs/helpful-400k-450k-replay-20261129/` verified both native checkpoints
(model/optimizer/EMA payloads,257 state entries each), all4406 evaluation rows'
paths and artifact flow, and the complete584394-row candidate graph/isolation.
The450K1046 deadline-deferred GPU rows receive new replay IDs; original failed
records and watchdog deferrals remain historical. Pending publication consumers
are rewired to the replay producers.400K keeps its pending inference rows.

The already-running500K boundary claim is split into an early offload marker
and a500K continuation, using the scheduler recovery engine's protected trainer
receipt, drained coordinator and exact-token transfer. Its historical dependency
list must be cleared for this active boundary: even a completed450K train row
retains structural dependencies on the pending400K evaluations, creating a cycle
if used as the early marker's prerequisite. This does not authorize a fresh
trainer; ownership/reattachment checks remain mandatory. The continuation gates
on the2092 GPU export/inference jobs in terminal mode, never CPU publication.

Suspension was armed at464000 after candidate validation. The two evaluated
checkpoint identities are assigned to that new evaluation window; its admission
cap is3 (400K,450K and the actual464K offload checkpoint), preserving the existing
3h per-checkpoint allowance and original timestamp/deadline semantics. Training
schedule, LR, batch size and accumulation remain unchanged. This entry records
preparation/arming only; consult installed/status/completion receipts for execution.

### Micro W&B epoch-axis verification (2026-11-29)

Remote W&B sampled history, queried against the explicit semantic train-step
axis, contains all seven Micro checkpoint averages from50K through350K. The
350K point is epoch0.921627436 and overall44.172177%; training was around354K,
so no post-epoch1 points are expected yet (epoch1 is approximately380K).
The remote summary still reported the50K semantic metrics despite newer
history points: summary alone is not evidence of missing checkpoint curves.
Use explicit-axis history to diagnose visibility; do not republish or alter
workspace selection merely because the summary is stale.

### DFM scheduler locking failure observed (2026-11-29 11:38 CET)

Mini-Helpful reached500K and suspended for evaluation. The runner runtime
heartbeat stopped around11:18 CET; watchdog and read-only reporting both
raised SQLite `locking protocol`. The live SHM file was only3 bytes and WAL
was empty. GPU memory remained resident with0% utilization at the observation.
No live database files were modified. A separate main-database copy under
`/var/tmp/model-comparison-status-20261129/jobs.sqlite` allowed the table
generator to recover verified checkpoint scores;450K publication and500K
evaluation remained incomplete. Mimir was training normally around366K.
This is an unresolved incident, not a successful handoff or recovery.

Recovery update11:44 CET: the damaged SHM inode also blocked rename in kernel
I/O (`vfs_rename`); the old monitor remained in `folio_wait_bit_common` with
SIGKILL pending. No trainer was killed. Migrated the integrity-checked database
copy to `/var/tmp/dfm11-recovered-20261129/jobs.sqlite`, updating scheduler
`database.json`, watchdog config and the frozen runtime database identity with
before-images in `logs/repairs/dfm-sqlite-lock-20261129/`. Journaled recovery
`helpful500klock20261129` drained old owned evaluation workers and reconciled
117 claims, preserving29 trainer-related process identities. Replacement
PID1889650 resumed500K evaluation dispatch; watchdog returned to evaluation
with no error. A duplicate watchdog startup attempt was stopped and explicitly
reconciled to the completed manual recovery. Keep watchdog admission paused
until replacement runtime is published when doing manual scheduler recovery.
The table generator now follows the scheduler database marker by default
(five existing tests pass), rather than retaining the retired database path.
Training restoration beyond500K remains to be verified.

Recovery completed: all1047 next-training prerequisites finished successfully;
Mini-Helpful restored in place from500K generation2 and advanced beyond500185
at about3.9updates/s. Watchdog confirmed training, no error/action pending.
Temporary400K/450K replay admission cap restored from3 to2. Completion receipt:
`logs/repairs/dfm-sqlite-lock-20261129/completed.json`. Kernel-stuck old monitor
and rename processes remain SIGKILL-pending on the retired database inode;
they are not active scheduler writers. This recovery did not require reboot
or discard any trainer/optimizer state.

### Micro400K MBPP+ retry (2026-11-29)

One MBPP+ shard (1/4) was deadline-deferred after456/475 sample/epoch results,
with no saved sample errors. A completed sample generated in2.5s but spent
approximately82minutes in the scoring span; this localizes the stall to CPU
verification, not model generation. Exact timeout-delay cause remains uncertain.
MBPP+ now bounds verification to two concurrent calls, matching the existing
HumanEval mitigation, preserving code, assertions and30s execution timeout.
Three concurrency tests passed; an on-Mimir CPU probe scored a correct program
in0.033s and stopped an infinite loop in32.034s (including cleanup).
Mimir training headroom was0.25–2.8GiB/GPU versus the eval10GiB minimum; do not
co-locate the vLLM retry. Prepared an isolated replay plus continuation through
the scheduler, with full graph/artifact-isolation validation. Original failed
row and incomplete Inspect archive are retained; Inspect eval-set handles
resume. Receipts/scripts: `logs/repairs/micro400k-mbpp-20261129/` on both nodes.
This entry records preparation; successful shard completion and training resume
must still be verified.

### Micro400K retry and publication completed (2026-11-30)

Supersedes the preparation-only state above: the scheduler safely suspended
Micro at427000, generation3, and ran the isolated MBPP+ replay. It restarted
the whole shard rather than reusing456 saved samples; the original incomplete
archive was backed up. Verified all95 IDs ×5 epochs (475 unique results),
Inspect status success and no sample errors. Ten generated programs timed out
normally, maximum verification execution32.005s including cleanup. Added
per-score queue/execution/timeout metadata for future diagnosis. The bounded
verification mitigation passed the live retry; exact cause of the earlier
82-minute delay remains unproven.

Training restored in place after492.165s and advanced past427500; watchdog
reported healthy training with no error or pending action. All2204 effective
400K block jobs completed, including exports, merges, averages, report and
publication; no pending/running rows remain. The sole failed historical row
is intentionally retained and replaced by the successful replay. Remote W&B
history independently confirms the atomic400K headline and suite metrics.
400K scores (%): overall47.7649, Danish50.5140, English61.6698,
math/code45.6052, Standard59.0065, DFM49.4005, EuroEval53.7662.
Receipts: `logs/repairs/micro400k-mbpp-20261129/completed.json`,
`shard-verified.json`, and `wandb-400k-verified.json` (local W&B verification).
The three-epoch schedule and third-epoch cosine decay are unchanged.

### Micro450K Danish paper subset preparation (2026-11-30)

User requested Daisy and Angry Tweets accuracy at450K and selected a
suspend/evaluate/resume cycle. Both task files are exact copies of the
qualified300K definitions. On Mimir,592 Daisy and1047 Angry Tweets input/target
pairs have identical SHA256 fingerprints to the300K completed archives.
All eight other original-paper Danish metrics exist at the exact450K epoch
suffix1p184949560647035. The450K EMA export receipt is verified.
Full candidate graph, artifact isolation, availability and flow checks pass.
Two isolated inference rows and a training continuation were prepared under
`logs/analysis/micro450k-paper-danish-20261130/`; report completion and training
resume remain to be verified.

Micro450K paper tasks completed successfully; training restored in place
from460000 generation5 and advanced beyond460145. Dataset-qualified scores
are recorded in the benchmark-charts page. Future paper tasks were installed
via protected scheduler reattachment (`micropaperfuture20261130`):43 new rows
(28 inference tasks,14 future paper averages, plus450K average) and14 pending
training-gate updates. Coverage is500K–1.10M every50K plus epoch3 at1139289.
The successor residual run also waits on epoch3's two added GPU tasks in
terminal mode; CPU scoring/publication never gates it. Full candidate graph,
normalization, availability, artifact flow and isolation passed. Nine focused
tests passed, including named-epoch step identity and missing source rejection.
Receipt: `logs/analysis/micro450k-paper-danish-20261130/future/installed.json`.

Post-install verification on 2026-11-30 confirmed scheduler PID677616 in
running phase, Micro advancing to step460815, and watchdog in training phase
with no pending recovery or error. Verification receipt:
`logs/analysis/micro450k-paper-danish-20261130/future/verified.json`.

## Micro migration from GPU-less Mimir to DFM — 2026-11-30

Mimir reset again; SSH is now port2735 and its temporary SQLite authority and
watchdog configuration are absent. Persistent scheduler backup survived.
User explicitly selected a DFM handoff after Mini-Helpful's750K checkpoint
and GPU evaluations. Mini-Helpful was727440 at06:51CET, about3.95updates/s;
750K was about95minutes away. Its epoch3 end is1536268 (about57training hours
remaining before the migration pause; this is not the post-migration wall ETA).

Micro's last logged update was461455. Enumerating checkpoint state documents
by optimizer step selected461000, an ephemeral native8-rank checkpoint.
Copied model/Adam moments/EMA/group state passed DCP coverage, shape and all
ZIP CRC checks; schema hash matches the original recovery contract. Lost work
is455updates, about4.1minutes at1.85updates/s. Resume resolution preserves
epoch2 batch81005, batch/GAS, recurrence, LR scaling, cosine window and W&B ID.
The migrated resolved config differs only in relocated data/checkpoint paths
and dynamic resume/suspension controls. DFM's existing13NPY data files match
five-region fingerprints and sizes; JSON metadata matches after path remapping
and parsing. These are sampled fingerprints, not complete dataset checksums.

Preparation and receipts are in
`logs/repairs/micro-dfm-migration-20261130/`. Frozen training and custom serving
code are isolated there; DFM's existing CUDA/NCCL checkpoint tooling is reused.
The custom Mimir2 Transformers/vLLM modules import on DFM. No GPU smoke was
run beside production training. Source scheduler has a persistent migration
stop marker to prevent duplicate ownership when Mimir hardware returns.
Seventeen CPU suspension/handoff/deadline/paper-scoring tests passed.

The user subsequently requested alternating50K windows, superseding the
initial proposed full-Micro-then-Mini order before publication. Prepared order:
Mini750K evaluations → Micro500K → Mini800K → Micro550K → Mini850K, continuing
through both3epoch schedules. Mini's1024181 epoch2 boundary remains inside its
1000K→1050K window, with its evaluations preserved. Each switch uses the
existing verified-offload disk handoff and resumes the other model's last
checkpoint; neither large offloaded state must coexist with the other's.
All gates remain terminal GPU-only dependencies; publication is independent.

Migration audit also found the original Micro finalizer still targeting the
now-absent `/var/tmp/node2-b-dfm11/jobs.sqlite`. The local finalizer uses DFM's
current authority and additionally binds the paper manifest to the actual
native epoch3 checkpoint step. This supersedes the earlier fixed1139289 paper
manifest assumption: that was an estimated schedule target, whereas the
verified per-epoch counts/LR window project1139963. No training LR/schedule
is changed. A disposable CPU fixture verified native-step rebinding for both
regular metrics and the paper manifest. User confirmed retention of Mimir's
persistent volume; no further source-node compute is needed for migration.

The interleaved plan was installed under protected scheduler reattachment
operation`microdfmmigration20261130`:30898 new rows and17 Mini continuation
edits, with full graph normalization/validation, artifact isolation/flow and
availability checks passing. Readback matched every installed definition;
all new/edited future rows remained pending. Persistent combined backup is
`logs/repairs/micro-dfm-migration-20261130/installed-plan.sqlite`. The active
Mini750K claim/token was preserved; replacement scheduler PID2935494
published telemetry and the node watchdog resumed with no recovery error.
Micro starts only after Mini750K GPU tasks, not immediately. At730085 Mini
continued advancing; runtime was still performing its full startup plan audit.

Final verification: replacement PID2935494 reached`running`, reattached the
same Mini750K token, and processed CPU publication jobs while Mini advanced
beyond730085. Watchdog remained healthy with no pending recovery. Runtime
receipt: `logs/repairs/micro-dfm-migration-20261130/verified.json`.

2026-11-30 first interleave handoff verified: Mini reached750000, all1048
Micro predecessor GPU/train dependencies completed, and Micro resumed from
461000 on DFM and advanced beyond462825. Mini750K CPU publication continued
alongside Micro. A watchdog bug surfaced: Mini's historical400K
`restart_pending.json` caused its now-retired750K launcher to be selected as
an active evaluation pause, hiding Micro's live training claim. The probe now
ignores a dead launcher only when the exact scheduled-model-switch hold/stop
and matching job/generation/step ownership receipt prove a retired handoff.
Explicit user holds and unmatched recovery markers remain protected. All29
watchdog tests passed; live periodic health now selects Micro, phase training,
with no error or pending recovery. Receipt:
`logs/repairs/micro-dfm-migration-20261130/watchdog-handoff-proof.json`.

2026-11-30 Mini750K publication latency audit (10:33CET): inference is done;
remaining work is predominantly serialized merge-and-W&B-publication, not GPU
scoring. The block contains441 merge actions (171DFM,261EuroEval,8standard,
1IFEval). Publication admission allows one writer per W&B run. Each EuroEval
merge creates/resumes a W&B session, uploads metrics and a large existing
summary (~60700 keys), then finishes. Twelve recent EuroEval job logs measured
median9.4seconds from session timestamp to completion and12.7seconds between
job completions. At audit there were75pending DFM merges,76pending EuroEval
merges and1running EuroEval merge, plus5averages. This is steady publication
throughput, not an inference stall. A future optimization should separate
parallel local merging from batched publication through one run writer;
loosening the concurrent-writer guard would risk summary/history consistency.

### Batched checkpoint publication (2026-11-30)

The publication-latency proposal above is superseded by an implemented opt-in
path: merge jobs write local metrics with `log_wandb=false` and
`local_publication=true`; average jobs compute the unchanged recipes offline.
A single `checkpoint-publication` average action depends on every merge and
average artifact and publishes one atomic W&B row. It retains the per-run writer
lock, explicitly registers metric axes, writes epoch-qualified raw summaries,
and verifies the remote checkpoint receipt and raw values before completing.
Missing artifacts, wrong checkpoint axes, nonfinite values and conflicting
metrics fail publication; they never gate GPU work or training. Retries use a
content hash and durable verified receipt to avoid duplicate publication.

The comparison table and Micro paper subset can consume `local_metrics.json`
directly, without waiting for W&B. Historical W&B artifacts remain supported.
Local recomputation of Mini750K's existing aggregate and semantic rows matched
all116 metrics exactly. Focused publication/table/paper tests passed (14), with
49 earlier existing averaging/publication tests passing. The complete candidate
plan passed graph, artifact isolation, availability and artifact-flow checks.
Deployment evidence and manifests live under
`logs/repairs/batched-publication-20261130/`; the candidate covers32 Mini/Micro
checkpoint blocks including epoch3. Scheduler replacement uses protected trainer
reattachment and retires drained CPU claim tokens before editing definitions.

Live rollout verified at11:01CET: all441 Mini750K merges completed; the remaining
91 finished between adjacent5-second monitoring samples after parallel dispatch.
This is a batch observation, not a controlled per-task speedup benchmark.
The publisher assembled450 artifacts into5174 metrics, completed one W&B session,
and independently verified3436 receipt/raw-summary keys remotely. The verified
receipt is `checkpoints/976fd7f66bae9e75/published.json` under the deployment root.
Micro's original training claim/process was reattached unchanged and continued
past473610 at~1.80updates/s; watchdog reported training with no error or pending
recovery. All32 checkpoint publishers are installed and the post-install plan is
backed up persistently as `installed-plan.sqlite`. Final focused tests including
artifact-flow validation passed27/27; OKF validation retains the two pre-existing
oversize-page errors and14 link warnings.

2026-11-30 explicit user suspension: Micro on DFM was cooperatively paused at
480370 (request480365), with native fallback
`checkpoint_state_step_480370.json` and successful generation1 CUDA offload in
`logs/repairs/micro-dfm-migration-20261130/control`'s active attempt. All eight
GPUs verified0% utilization and4MiB allocation. Both root and active `hold`
files mark an explicit user pause; do not automatically resume or substitute
another training. Mini-Helpful remains stopped at750K. No Prelude evaluation
was queued or launched by this suspension. Controller log:
`/var/tmp/pause-micro-20261130.log`.

The user subsequently requested resume on2026-11-30. Both exact explicit-pause
holds were removed under the hold lock; the existing scheduler/supervisor
restored generation1 in place. `resumed.json` confirms480370 and live optimizer
progress reached480400. No disk restart or replacement trainer was needed;
Mini750K remains stopped pending the scheduled Micro500K/evaluation handoff.

User requested another pause at the next multiple of500. At observed481185,
requested481500 and installed explicit root/active holds. The bounded controller
helper `/var/tmp/pause-micro-next500.py` waits for that exact readiness receipt,
then offloads without resuming. Request identity and target are persisted in
`control/user-pause-next500.json`; helper log `/var/tmp/pause-micro-next500.log`.

Verified completion: Micro paused at exactly481500 and offloaded successfully;
all eight GPUs show0% utilization and4MiB allocation. Explicit holds remain.

User subsequently resumed481500. Removed only the matching explicit root/active
holds; scheduler/supervisor restored generation2 in place. Verified matching
`resumed.json`, progress481525 and all eight GPUs97–100% utilized. The displayed
smoothed iteration ETA initially includes pause time and is not steady-state
training throughput. Micro continues toward the existing500K boundary.

### Mini-Helpful returns to Mimir (2026-11-30)

User superseded single-node interleaving by moving Mini-Helpful back to Mimir,
now SSH port2380 (`j-12485239-job-0`, eight idle B200s before launch). The retained
volume is `/work/mimir`. Verified all10 native750K checkpoint files by full SHA256;
all26 dataset file sizes and five-position sample hashes match, reusing Mimir's
984GiB DFM15 token file. Frozen Mini training/serving code was copied; all three
epochs, target-only head, optimizer/EMA and cosine window1024181–1536268 remain.
Copied DFM's checkpoint shim exactly; NCCL binary hashes already matched. Corrected
Mimir's Redis executable path and the epoch3 finalizer's stale database path.

A separate scheduler plan at `logs/scheduler/mini-helpful-migrated-20261130` owns
37487 remaining Mini jobs; DB `/var/tmp/mini-helpful-migrated-20261130/jobs.sqlite`.
Full graph/isolation/artifact-flow, availability and nested-source preflight passed.
Native checkpoint800K is the first evaluation boundary after750K restoration.
All pending Mini source jobs were retired as skipped with migration provenance
before starting the target scheduler. Micro stays on DFM; its future training
rows no longer wait on Mini. The queued Sandwich job remains on DFM behind
Micro's epoch3 GPU evaluations, avoiding an early launch caused by skipped gates.
The existing live Micro trainer is preserved through protected scheduler reattachment.

Receipts, manifests and target persistent plan backup:
`logs/repairs/mini-mimir-migration-20261130/`. Target watchdog configuration:
`/var/tmp/mini-helpful-watchdog/config.json`, with10800-second eval allowance and
two recovery attempts. Comparison script defaults now target port2380/the new
Mini database and discover training logs from scheduler control roots; seven
comparison tests pass. Historical Mini evaluation artifacts remain on DFM.

Migration verified14:06CET: Mimir restored750K in epoch2 with237907 consumed
batches, resumed the original W&B run, and advanced to750035; its scheduler and
watchdog are healthy with no pending recovery. DFM Micro simultaneously advanced
to483655 with healthy watchdog. Proof: `mimir-resume-proof.json` in the migration
root. Initial Mini timing includes sampler reconstruction/compilation and must
not be used as steady-state throughput. Next boundaries: Mini800K on Mimir,
Micro500K on DFM. Mimir is actively needed again.

After migration, user explicitly suspended Micro again. Verified native readiness
and successful generation3 offload at483890 (request483885); all DFM GPUs0%
utilization/4MiB. Root and active holds prohibit automatic resume. Request receipt:
`logs/repairs/micro-dfm-migration-20261130/control/user-pause-immediate.json`.
Mini-Helpful was unaffected and progressed to750565 on Mimir.

User authorized Micro resume once DFM GPUs become free. Released the matching
483890 user holds and verified the existing scheduler issued generation3's
restore.request. The live supervisor attempted restore and correctly deferred
with `New GPU workload is still present; defer restore`: all eight GPUs were
occupied by vLLM. No workloads were killed or preempted. Native controller retries
retain occupancy and memory checks; request receipt is
`control/user-resume-when-free-483890.json`. This supersedes the prior manual hold;
resume is now authorized when the existing workloads release the GPUs.

Deferred483890 resume completed automatically after DFM's vLLM workloads exited.
Generation3 `resumed.json` matches483890; verified optimizer progress484170 at
~1.83updates/s. Watchdog reports training with no error or pending recovery.

### Migrated runs verified at Micro550K (2026-12-01)

DFM Micro reached550000 and emitted native suspension readiness at that exact
boundary. Its scheduler is running550K evaluations:1030 of1045 inference rows
done,15 running, none failed at04:13CET. Idle GPUs in this snapshot belong to the
evaluation tail; training is suspended, not stalled mid-update. Evidence:
`logs/repairs/micro-dfm-migration-20261130/control/training.log` and the live
`dfm11_architecture_comparison_20261110` scheduler database.

Mimir Mini-Helpful independently reached926705 at approximately3.98updates/s,
with all eight GPUs99–100% utilized. Its scheduler owns the950K training boundary.
These are observed progress snapshots, not evaluation-completion receipts.

A later live check confirms all1045 Micro550K inference rows done and automatic
training continuation toward600K. The same trainer log advanced to554050 at
about1.76updates/s; the scheduler heartbeat was current. Mini-Helpful independently
advanced to941155 at about3.92updates/s toward950K. This supersedes the earlier
snapshot of Micro still suspended for550K inference.

At05:55CET Mini-Helpful reached950000 and emitted native
`[suspend] ready step=950000 generation=4`; all eight Mimir GPUs were cleared
(4MiB each) for the scheduled evaluation handoff. This supersedes the941155
training snapshot above. DFM Micro remained in training at558235, about1.78
updates/s, after its completed550K inference block.


### Mini-Helpful replacement Mimir instance — 2026-12-03

Supersedes port2380 for current Mini operations:the replacement is port2322,
host`j-12489952-job-0`,same `/work/mimir` WekaFS,eight B200s. User authorized
resumption only after checking for writers from the old instance, and requested
W&B corroboration. New host initially had no trainer and all GPUs empty.
Shared Mini boundary/supervisor locks were unheld; runtime,training log,SQLite
backup and Prelude shared metrics/runtime were stale for over an hour and
unchanged through preflight. W&B marked Mini crashed,last logged step1,441,255
at2026-12-02 22:27:25 CET,last heartbeat22:27:28. Old training log records a CUDA
unknown error followed by rank termination at22:27. These establish no active
Mini writer was observed; they are not a global WekaFS client-process inventory.

Restored the shared SQLite backup into the same local authority path
`/var/tmp/mini-helpful-migrated-20261130/jobs.sqlite` on the replacement host.
Released its orphaned1.45M claim and changed only that row's disk-resume tag to
`ephemeral_step_1441000`. Verified optimizer and EMA metadata,all shard extents,
epoch3/batch416819 exact cursor,world8 and existing suspension dependencies.
Graph/artifact checks and6,617 future-row preflight passed. Preserved all
completed evals,full schedule1024181–1536268 and checkpoint/evaluation boundaries.
No CUDA fault tests were run. One scheduler PID4932 and one scheduler watchdog
PID4933 launched; trainer launcher/supervisor is the existing managed path.
At00:01 the trainer reported successful checkpoint restoration and resumed the
original W&B run; initial data-worker CPU activity reconstructs sampler state.
Evidence/scripts:`logs/repairs/mini-new-instance-20261202/`. The comparison
script's default Mimir port is now2322. Optimizer-step progress is checked below.

Verified00:06 CET:training advanced to1,441,235,all eight GPUs98–100%
utilization,scheduler heartbeat fresh and watchdog error/incident null. W&B
state is running with fresh23:05:47Z heartbeat and newly logged step1,441,185
(LR3.39776e-5). `progress-proof.json` records this actual post-resume progress.

## DFM instance replacement at Micro850K — December3

User requested restarting training. New local hostj-12490146-job-0, boot
10cfe78b-6a8d-43d4-a89c-22c8fbcf8cf7, has empty GPUs and no old processes;
node-local SQLite/watchdog state was lost. Restored the shared5.21GB scheduler
backup to `/var/tmp/dfm11-recovered-20261129/jobs.sqlite`. Its850K block had
1193done,911pending and100running rows. Reconciled only the100 interrupted
evaluation/publication claims to pending, preserving definitions and completed
results. No train row was running in the snapshot;900K remains pending with
resume_from_tag=step_850000 and its original eval gates.

Full850K DCP coverage/shapes/ZIP CRC verification passed for56 parameter states
including Adam moments and EMA. Epoch3,batch90019,global row cursor54309503,
carry none,world8. Configuration and full saved data-identity pins match the
existing recovery contract exactly; no LR/optimizer/data changes. The old
scheduler-owned hold and retired-host control pointers were archived and
removed after verifying no user hold and no surviving boundary-lock owner.
One detached schedulerPID6868 and one watchdog supervisorPID6869 launched;
initial state is loading_plan. Actual eval/training progress remains to verify.
Evidence: `logs/repairs/micro-restart-20261203/`.

Recovery progress verified: scheduler reached running after loading638423 rows
and validating360251 upcoming rows. Eight GPU servers are processing requests;
completed request/token counters increase and no watchdog error/incident is
active. At the proof,850K GPU work was645/1046 complete (later exact counts in
progress-proof.json). Training remains pending behind unfinished850K GPU work,
not yet resumed; its unchanged900K marker restores the complete850K checkpoint.

## Micro return from DFM to Mimir — December4

User requested suspension after1M evaluation and migration of all remaining
Micro training to Mimir. The1M evaluation had already completed and training
had resumed, so the first requested native checkpoint was1000500. DFM saved
and offloaded generation4; scheduler authority was retired for6624 remaining
rows, and the launcher/ranks stopped. This preserves the extra500 updates.
DFM GPUs were verified empty after the handoff.

Mimir port2271 destination is
`logs/repairs/micro-mimir-return-20261204`, checkpoint root
`checkpoints/hrm/micro-mimir-return-20261204`, database
`/var/tmp/micro-mimir-return-20261204/jobs.sqlite`.
The copied1000500 DCP passed payload CRC and optimizer/EMA coverage checks;
AdamATan2 and EMA are retained. Data-array sampled fingerprints match the DFM
copy; metadata differs only in machine paths/transfer receipts, with the older
306-chunk transfer verification retained. Plan audit includes the three
batched publication rows, their remapped manifests, and all1050K/1100K/epoch3
inference and paper-extra evaluations. All6624 rows passed preflight and
artifact checks; only completed1M dependencies were removed.

SchedulerPID98641 and watchdog supervisorPID98642 launched the same8-GPU
configuration at1000500. Live progress reached1000660, verifying real training
continuation. Legacy fixed-topology batch resume reports skip_batches240519;
the saved global row cursor145110942 remains in the checkpoint sidecar.
