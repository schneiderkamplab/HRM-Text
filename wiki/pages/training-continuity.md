---
type: Policy
title: Training Continuity Across Evaluations
description: Evaluation and administrative failures must not strand the next training segment.
status: stable
confidence: high
last_updated: 2026-12-30
tags: [training, scheduler, operations, recovery]
---
# Training Continuity Across Evaluations

## Evaluation Memory and Stall Prevention (2026-11-10)

The DFM11 B run lost roughly 3½ hours at its first 50K evaluation because a
blanket utilization increase reserved 95% of GPU memory for the generator
while judged tasks additionally required 16,384 MiB. On a 183,359 MiB GPU,
that combination cannot fit. Repeated transient-capacity deferrals hid the
configuration error, left GPUs idle, and held training at its checkpoint.
The earlier ETA assumed a normal evaluation pause and was invalidated.
See the [incident and verified recovery](current-state/2026-11-10-dfm11-architecture-comparison.md#50k-evaluation-stall-incompatible-target-plus-judge-budget).

Mandatory operating rules:

- Budget all co-resident models before dispatch. Check
  `ceil(total_MiB * generator_utilization) + judge_reserve_MiB` against total
  capacity, then check available memory including other resident allocations
  and safety headroom. Recalculate when hardware or judge models change.
- On this B200 setup, use 0.95 for generator-only evaluation and 0.85 for the
  generator when a local judge reserves 16 GiB. Preserve calibrated task
  batches. Temporary co-tenancy overrides must not become plan defaults.
- Reject impossible total budgets as configuration errors. Reserve transient
  retries for genuinely temporary occupancy; repeated deferrals with idle GPUs
  require investigation, not another indefinite wait. Keep failure evidence
  and use bounded failure/recovery paths so evaluation errors do not strand
  training. Never classify missing evaluation results as successful.
- After a handoff or resource change, verify actual inference requests or
  completed-example progress and live GPU activity. A healthy HTTP endpoint,
  running job status, or launched PID alone does not establish useful progress.
- Five minutes without useful progress while runnable work exists is an
  operational investigation threshold. Check startup logs, memory accounting,
  repeated deferrals, administrative locks and dependency failures immediately.
  An explicit user pause is not a stall. A documented long compilation still
  requires inspection and a truthful status update.
- Update the ETA when a pause exceeds its allowance; do not carry forward an
  estimate based on normal evaluation duration after observing a stall.
- Drain affected requests before replacing persistent servers, edit only
  unclaimed definitions, release administrative fences, and verify work starts
  again. Resume training only after GPU/checkpoint safety checks and in
  accordance with the user's requested schedule.

Implementation status: `shared_pool.py` now raises a configuration error when
the required combined allocation exceeds total capacity; the regression test
and ten existing shared-pool tests pass. The running scheduler received repaired
job metadata; the new code guard loads on its next launch. The five-minute
threshold is an agent operating rule, not a claim that an automated watchdog
has been installed.

## DFM14 Final Evaluation and Archive Check (2026-10-17)

The final DFM14 checkpoint is step 3,768,319 (`epoch_1`). Direct SSH checks
found neither its DCP directory/state nor its HF export in the destination
`/work/dfm/HRM-Text/incoming/mimir-xl-20261015` archive. The archive watcher
remains active in its earlier log-copy phase; final catch-up waits for DFM15
step 3,800,000. Do not claim the final checkpoint has already transferred.

Final inference has completed, but the Talemaader successor average failed
with `Talemaader v2 sidecar checkpoint mismatch`; eight downstream jobs are
pending. Training proceeded independently. A read-only computation
of the complete final 50-language population gives 0.7831327538598646.

Final HumanEval's logged 16/164 (9.76%) is not a reliable capability comparison:
the saved Inspect logs contain 138 verification timeouts, nine assertion
failures and one other failure. At 3750K the same logs show 129/164 correct,
33 assertion failures and two other failures, with no verification timeouts.
Reverification of the saved final responses is needed before interpreting its
code and aggregate scores. No evaluation or W&B results were changed by this
read-only comparison.

### HumanEval Recovery (2026-10-17)

The timeout-dominated result above is superseded by CPU-only reverification:
**126/164 = 76.829268%**, zero timeouts, versus 129/164 at 3750K. All 164
saved model outputs were preserved exactly; extraction, tests and the 30-second
verification timeout were unchanged. Corrected Inspect archives and EEE exports
were published, and the existing merge/sync command updated the original XL run.
Original archives, source SHA256s and per-shard receipts are retained under
`logs/repairs/humaneval-dfm14-final-20261017`.

`dfm-evals/dfm_evals/tasks/code.py::verify_sanitized` now limits simultaneous
verifications to two per scorer instance, separately from model request
concurrency. Waiting for a slot occurs before the execution timeout. The replay
utility is `scripts/reverify_humaneval_saved.py`, run with `dfm-evals/.venv/bin/python`
and that environment's `bin` prepended to PATH. It intentionally uses the same
previously approved local execution backend, not a security-isolated sandbox.
No model server or inference requests are involved. Original local verification
can still be affected by filesystem stalls or genuinely looping generated code;
the concurrency guard is a mitigation, not proof all timeout causes are removed.

Transfer inspection found the archive rsync in `logs/dfm_evals`, about 9.15GB
sent after 5.5 hours, intermittently in uninterruptible filesystem-read wait.
The eight parallel checkpoint streams had already finished their initial pass;
the current log-copy phase is one rsync process. This is not an active bandwidth
cap. Remote checkpoint state markers were present through step 3,750,000.

## XL Archive Before Machine Pause (2026-10-15)

### Recovery Update (2026-10-17)

The final-average blockage described above is superseded: all nine final DFM14
average jobs completed after the Talemaader merge was regenerated with explicit
step 3,768,319. The merge writer previously omitted `step`, making a local
`epoch_1` tag impossible to bind to fractional epoch 11.812711203938841.
The writer now retains `--step`; the checkpoint-validation guard remains intact.
Corrected HumanEval feeds Math & Code 0.747481091527765 and the legacy DFM suite
0.7321229144548059. Remote history was checked and stale average-only summary
values submitted for repair; training keys were not intentionally changed. A
fresh API read still returned older summary values after successful updates,
consistent with concurrent writers restoring stale summary state. Treat history,
not the run-summary sidebar, as authoritative while training remains active.
Do not claim the summary repair persisted. The attempted repair receipt is
`logs/repairs/humaneval-dfm14-final-20261017/average-summary-repair.json`.

Deferred rebuild is scheduled with `scripts/rebuild_xl_summary_after_training.py`.
It waits for the complete 3.8M checkpoint, absence of same-run command-line
writers, and two minutes of unchanged remote history. It reconstructs evaluation
summary values from recent history plus the correction receipt, writes no history,
and verifies the remote summary after another minute. Log and verified receipt:
`logs/repairs/humaneval-dfm14-final-20261017/deferred-summary-rebuild.{log,json}`.
This is a detached watcher and must be relaunched after a machine reboot.

The 3.8M EMA campaign is appended to the same SQLite plan by
`scripts/schedule_dfm15_xl_evaluation.py`: 2,203 rows, including all 50 languages,
standard/DFM/EuroEval, Andersen, exports, merges, and nine average jobs. Existing
batch sizes, judge settings, and no-Mistral-fix tokenizer policy are retained.
Every inference job explicitly depends on the new EMA export; the complete
checkpoint wait depends on the existing 3.8M training job. The export wrapper
finalizes downstream fractional epochs as the final DFM14 epoch plus the actual
DFM15 checkpoint row cursor divided by epoch-0 source row count. No new W&B run.
The deferred summary watcher now also waits for this campaign to become terminal.

Early DFM15 training check (through 3,770,075): at base LR 1e-5 the first
roughly 1,750 steps are stable but not evidence of an evaluation improvement.
DFM14 3.760M-to-end mean loss/accuracy/exact accuracy: 0.7290/82.72%/48.46%.
DFM15 3.769M-3.770M: 0.7341/82.70%/48.23%. These use different data mixtures;
use the scheduled 3.8M evaluation to judge the extension's capability benefit.

Archive priority now puts current XL checkpoints and resume data ahead of bulk
logs and evaluation exports. With `--watch-final`, both the initial and final
resume-only passes precede the full archive pass. Data rsync uses
`--link-dest=/work/dfm/HRM-Text` to reuse identical destination files without
duplicating their storage. Never combine this with `--inplace`. The remote
DFM14 token store matches local size and mtime (1,023,554,655,344 bytes).
Remote DFM15 under `data/dfm15/native-reasoning-v2/sampled_dfm15` is an older,
smaller mixture (134,359,356,757 tokens/epoch); it is NOT interchangeable with
the current 134,516,139,170-token DFM15 sample and must not be silently reused.

`scripts/archive_xl_to_sdu.py --watch-final` runs detached and archives to
`ucloud@ssh.cloud.sdu.dk:6781:/work/dfm/HRM-Text/incoming/mimir-xl-20261015/`.
Port 6768 was superseded by 6781 on October 17 after reconnection. The new
endpoint's ED25519 key matches the previously trusted key; the transfer uses
`HostKeyAlias=[ssh.cloud.sdu.dk]:6768` to retain strict verification.
It never deletes destination files or modifies either host's training plan.
The receiver owns continuation planning and absolute-path remapping.

The initial pass transfers code/submodule working files, a Git bundle and diff,
a consistent SQLite scheduler backup, local standard/DFM/EuroEval results,
training/scheduler logs, HF exports, the DFM14 sample including its token store,
tokenizer, manifests and published regular/epoch checkpoint payloads. Rotating
ephemerals, live SQLite files, sockets and locks are excluded. Sharded checkpoint
selection requires the state marker and DCP `.metadata`. Archive files are not
ready to use until the corresponding phase receipt is present; rsync verifies
transferred bytes but no independent full-archive hash is claimed.

Superseded on October 16: the original single stream was capped at 200 MiB/s.
The owner requested faster XL checkpoint transfer. The archive now uses eight
disjoint checkpoint-file streams capped at 1 GiB/s each, prioritizing current
DFM14 XL, then other XL checkpoints, then evaluation/data artifacts before
historical non-XL checkpoints. Actual throughput remains storage/network-bound;
the old measured single-stream rate was only 8.5 MiB/s. No checkpoint payload is
assigned to two streams. Failed transfers retry after five minutes.
Later on October 16, at the owner's request, removed the bandwidth cap
entirely for both initial and final passes. Restarted with eight concurrent
checkpoint streams, distributing outstanding bytes across 32 disjoint work
units so finished streams pick up later units. Remote size/mtime checks guide
balancing only; rsync still performs its own checks and transfer validation.
Existing completed files and partial-transfer data are retained.
The initial October 15 copy reached about 25 GB of evaluation files but spent
hours reading historical vLLM compiler caches. The revised transfer prioritizes
checkpoint payloads before logs and excludes vLLM/Triton/Inductor caches.
Historical log symlinks are preserved rather than dereferenced; dangling links
do not represent locally available results and may need receiver-side remapping.
After the initial pass, the watcher waits for the final DFM14 epoch checkpoint
at step 3768319 and terminal final-checkpoint evaluation/postprocessing rows,
then repeats the transfer. Failed or pending final evaluation rows deliberately
prevent a final-complete receipt. The DFM14 epoch starts at step 3250000.

Progress: `logs/transfers/xl-20261015/transfer.log`; PID in the neighboring
`pid` file. A host reboot requires relaunching the command. To explicitly run
another catch-up pass after all work completes, use
`python scripts/archive_xl_to_sdu.py --final` (exclusive transfer lock prevents
two writers). This is an archive, not an automatically runnable remote plan;
in particular sampled metadata references a tokenizer outside the source repo,
also copied to `transfer-state/tokenizer.json` for remapping.

## Contract Checks, Not Whole-Code Locks (2026-10-15)

### Rearm Terminal Gates After Recovery

On October 15, terminal barriers for future XL evaluations were already `done`
because an earlier failed training ancestor had made those evaluations
unreachable. Resetting the ancestor made evaluations runnable again without
invalidating cached barrier completion. `SQLiteJobStore.update_jobs()` now
rearms completed terminal barriers whose dependencies are no longer terminal
or unreachable, including downstream barriers, in the same transaction.
This affects administrative edits, not every request or scheduler poll.

`scripts/repair_xl_continuation_gates.py` repaired the live 3750K and final-epoch
continuations under a short administrative lock, with a database backup.
Each gate now directly covers all 1046 preceding-checkpoint inference jobs,
not CPU merges/publication. Eleven stale barriers (including judge-ordering
barriers) were rearmed. Current training was not restarted.

A disposable database simulation confirmed: pending inference blocks the next
training segment; terminal failed inference permits the gate and continuation;
unfinished publication is not required. The launch preflight passed for all
three remaining training rows. Focused store/cooperative/safeguard tests passed
(56), as did runner/continuation/suspension tests (66). The active scheduler
reads repaired dependencies directly from SQLite; the new administrative reset
code is picked up by newly invoked maintenance processes, without restarting
the current coordinator. GPU release, completed resume checkpoints, original
W&B identity and explicit pause requests remain mandatory.

**Supersedes mandatory Python/shell hash matching in the DFM12/13/14 XL
continuation wrappers.** Two routine code updates caused unattended training
outages. `utils/training_safety.py` now treats `.py`/`.sh` hashes as provenance:
print the changed paths and append old/new hashes to `code-provenance.jsonl`,
without rewriting the approved hashes or blocking training. Audit-log write
failure is also warning-only. Non-code pins (configuration/data), prepared
budget contracts, checkpoint completeness, resume selection and GPU safety
remain hard checks. This policy does not weaken dataset/audit release gates.

The DFM14 launch checks the generated command's dataset, architecture selection,
batch/GAS, epoch budget, checkpoint destination, W&B identity and approved LR
schedule. Equivalent numeric LR spellings are accepted. This validates the
launch contract, not arbitrary code's numerical equivalence; tests remain
necessary when changing training mathematics.

After changing future training rows or launch code, run this CPU-only preflight:

```bash
python scripts/schedule_dfm14_xl_handoff.py preflight \
  --plan-dir logs/scheduler/dfm12_XL_epoch11_noidentity
```

It validates active/pending commands, including the frozen cooperative-launch
commands, without requiring not-yet-created checkpoints or starting workers.
It passed for 3700K, 3750K and epoch end on 2026-10-15. The 97 targeted tests
covered benign code changes, real contract failures and suspension recovery.
Running training was not restarted. Do not auto-reset arbitrary failed jobs or
silently alter LR/data/GAS to get past a genuine contract error. The existing
suspension supervisor's bounded, verified disk fallback remains in place.

## Optimizer Step Versus W&B History Cursor (2026-10-14)

For the XL DFM14 continuation toward 3650K, the live log and monitor agree.
A simultaneous W&B API check reported `train/step=3632735` but
`_step=3635238`: the history cursor is 2503 ahead of the optimizer.
`utils/training_wandb.py` intentionally preserves append-only history with an
offset on resume; this offset never enters training state. Use `train/step`,
not W&B's generic Step axis, for optimizer-step comparisons. Do not change
checkpoint boundaries or advance training to reconcile these two counters.

Superseded later on 2026-10-14: the DFM5 workspace `3fvncok3gjh` used `train/step` for its five explicit
history-step panels and its history-step defaults. Explicit epoch axes and run
selections were preserved. Reapply idempotently with
`python scripts/patch_workspace_optimizer_axes.py`; it backs up the live view,
checks for concurrent edits and verifies the saved specification.

The axis-only migration was reverted after the user reported a historical gap.
API samples confirmed `train/step` exists at 1.2M, is null at 2M and 3M, and
exists again at 3.2M. Training metrics themselves remain present. The previous
`_step` axes were restored without changing other workspace settings. Do not
reapply the axis script until historical optimizer-step coverage is repaired;
the current history-counter offset remains a display limitation, not a change
to the optimizer or checkpoint schedule.

### XL Historical Axis Repair Prepared (2026-10-14)

`scripts/repair_xl_training_axis.py` prepares missing-axis observations without
sampling. `logs/wandb_axis_repair/xl-20261014/prepared.json` records 227559 rows:
201309 each for loss, accuracy, exact accuracy and LR, and 207429 BP observations.
Existing explicit axes are left alone. The old logger used
`wandb.log(..., step=train_state.step)`; missing historical coordinates recover
from `_step`, not a constant offset. Unexpected missing coordinates at or beyond
3.2M abort preparation.

Publication is scheduled after the active 3650K segment exits via a scheduler
soft stop; it must not compete with the live training writer. The watcher
preserves subsequent user stop requests and restarts the same SQLite scheduler
after publication, even if verification fails (axes stay unchanged on failure).
It appends corrected observations to the same run, restores the latest training
values, verifies per-metric coverage, and only then switches axes. Original rows
and evaluation metrics are not deleted. This is queued work, not completed
publication. Watcher log: `logs/wandb_axis_repair/xl-20261014/watcher.log`.

## Mandatory Rule

### XL 3700K Recovery (2026-10-15)

The 3650K evaluations completed, but the 3700K training row failed the handoff
pin check: extracting the suspension finalizer changed the script without
refreshing its approved hash. The prepared suspension metadata had also not
been applied. After inspecting the sole changed pin, backed up the receipt,
refreshed that script's hash, reset only the failed training row, and applied
`scripts/prepare_checkpointable_xl.py --after-step 3650000`. Three future rows
now use the managed launcher with suspensions at 3700000 and 3750000, retaining
the original LR schedule, checkpoint directory and W&B run. Local two-GPU
normal and injected-failure smoke tests passed exact model/optimizer/EMA parity
in `/work/mimir/tmp/suspend-xl-local-validation-20261014/result.json`.
The new log is `logs/training/dfm14_XL/cooperative-after3650k/training.log`.

Separately, the axis repair uploaded but its coverage check returned exactly
30000 rows per metric instead of the expected totals. It did not switch axes;
the watcher correctly resumed evaluation anyway. Investigate pagination before
retrying publication: do not blindly upload duplicate historical observations.

2026-10-12 resume: after the isolated full-size suspension experiment,
restarted the existing SQLite scheduler plan
`logs/scheduler/dfm10_XL_epoch9_20260831` (database
`/tmp/dfm14-xxl-wide-production/jobs.sqlite`). Row
`xxlw-dfm14-train-1000000` resumes `ephemeral_step_991000` from
`checkpoints/dfm14/XXL-wide-from-dfm13-step870000`, stopping at 1M.
The original production environment, BP8, LR settings and W&B
`DFM5/dfm10-xxl-wide` are retained; experimental NCCL preload/library overrides
are absent. New log, preserving the previous attempt:
`logs/training/dfm14_XXL_wide/to_1000000_from_991000/train_until_step_1000000.log`.
Checkpoint loading and progress beyond 991000 were verified. The experimental
suspend path is not enabled in production.

User instruction, 2026-10-11: training must remain able to resume regardless
of evaluation failures or unfinished merges, averages, reports and W&B syncs.
Those CPU/publication operations must not be success dependencies of training.
Retain their work for later completion; never fabricate successful results.

Explicit user pauses still take precedence. Resume only from a valid completed
checkpoint, with the required GPUs safely available. Do not overlap training
with incompatible inference processes or terminate unrelated GPU workloads.

## Handoff Requirements

Operational pause 2026-10-12: user stopped DFM14 XXL-wide at 991K. The complete
`ephemeral_step_991000` in
`checkpoints/dfm14/XXL-wide-from-dfm13-step870000` was verified and hard-link
preserved under `/work/dfm/tmp/dfm14-xxl-wide-stop-991000-20261012` before the
training process group was interrupted. A few steps beyond 991K had already
run; those unsaved steps are not part of the resume checkpoint. Scheduler
`logs/scheduler/dfm10_XL_epoch9_20260831` has `stop.request`; no automatic
resume is authorized. On the next requested resume, update the interrupted
1000K segment's source from step_950000 to ephemeral_step_991000 before reset.

- Gate training on safe completion/termination of GPU evaluation activity and
  release of owned servers, not successful benchmark scores or publication.
- Failed, cancelled or retry-exhausted inference must have a recovery path
  that releases resources and permits training; blocked descendants must not
  make the training dependency graph permanently unsatisfiable.
- Merges, averages, synchronization and reports may finish later on CPU.
- Administrative locks are short-lived editing tools, not unattended pauses.
  Release them in failure cleanup as well as on success. Never end a turn or
  leave monitoring with a lock held unless the user explicitly requested it.
- After editing a live plan, verify lock/stop state, the next training row's
  dependencies, teardown, and actual training progress. A pending row or a
  live scheduler process is not proof that the handoff works.
- Future scheduler safeguards should include owned, expiring edit leases and
  an independent stale-handoff alarm/recovery path. These are requirements,
  not claims that the current implementation already provides them. Never
  blindly override an explicit user pause or an active edit transaction.

## Incident and Supersession

On 2026-10-10 the final scheduled 950K inference finished at 22:31:40 CEST.
An administrative lock left enabled during cross-machine reconciliation
prevented pending publication, teardown and the next training segment from
being claimed. At 05:41 CEST on 2026-10-11, eight GPUs had been idle for about
7 hours 10 minutes, approximately 57 GPU-hours. This was an operational error,
not a requirement to wait for more evaluation results.

This policy supersedes any interpretation of earlier campaign-wide barriers
that requires merges, averages or syncs to complete before training can resume.
Documentation alone does not repair existing dependencies or implement leases;
live plans and scheduler behavior must be verified separately.

Related: [evaluation baseline](dfm14-evaluation-baseline.md) and
[SQLite scheduler runbook](model-architecture/request-shared-eval-scheduler.md).

## GPU State Offload Candidate (2026-10-11)

Update 2026-10-12: an isolated [cooperative suspension prototype](cooperative-cuda-suspension.md)
now exists. Short-context XXS tests passed on one GPU and on two/eight GPUs
with test-only NCCL compatibility flags, including compiled eight-rank exact
parity. Default two-rank NCCL offload stalled. This does not establish safety
for the production workload or authorize migration. Further 2026-10-12 tests
narrowed the workaround to disabling device cuMem and NVLS only; compiled
eight-rank XXS passed two 15-minute offloaded pauses with exact parity and
zero owned GPU memory throughout. Default NCCL, full-size and multi-hour
production suspension are not validated by this result.

Local B200 driver verified as 610.57.04. NVIDIA's
[cuda-checkpoint documentation](https://github.com/NVIDIA/cuda-checkpoint)
describes device-memory offload to driver-managed host RAM, release of CUDA
GPU resources, and restoration into the same running process. Driver 610
adds cuIpcGetMemHandle IPC support with job-aware launch setup; this does not
prove our eight-rank NCCL/FSDP workload can be suspended safely.
Neither cuda-checkpoint nor criu was found on the inspected shell PATH.
At the original 2026-10-11 inspection no suspend/restore experiment had been
performed; the isolated 2026-10-12 results above supersede that observation.
Production was not altered.
Before adopting it, test collective quiescence, rank coordination, watchdog
timeouts, memory capacity, numerical continuity and recovery on a disposable
multi-GPU workload. CPU threads are not suspended by cuda-checkpoint itself.

### Isolated test installation (2026-10-12)

The earlier PATH observation is superseded for the newly created test env:
`/home/ucloud/miniforge3/envs/cuda-checkpoint-test`.
Activate with `conda activate cuda-checkpoint-test`.

- NVIDIA cuda-checkpoint 610.57.04, official x86_64 binary pinned to upstream
  commit `00d5cce84c628088d6caa203fc4af40c1538b6f7`.
- CRIU 4.2.1, source tag v4.2.1, commit
  `9539417f3e3cfa4eb84c319cd71f4d52f1f08645`, built with eight CPU jobs.
- CRIU CUDA plugin installed at `$CONDA_PREFIX/lib/criu/cuda_plugin.so`.
- Neither CRIU nor libnet was available from conda-forge. Conda supplies
  Python 3.12, make, pkg-config, c-compiler, protobuf-c, libnl and libcap.
  libnet 1.3 was built from its official release into the same prefix.
- CRIU build source: `/work/dfm/tmp/criu-checkpoint-test-src`; libnet source:
  `/work/dfm/tmp/libnet-1.3`. The CRIU protobuf descriptor generation rule
  was patched to use `pkg-config protobuf --variable=includedir` instead of
  `/usr/include`. A prefix-local `include/google/protobuf-c -> ../protobuf-c`
  compatibility symlink supplies the old header path CRIU expects.
- Build/install targets: `make -j8 criu cuda_plugin`, then
  `make install-criu install-cuda_plugin`, both with
  `PREFIX=/home/ucloud/miniforge3/envs/cuda-checkpoint-test` and
  `SBINDIR=/home/ucloud/miniforge3/envs/cuda-checkpoint-test/bin` inside the env.
- Optional setproctitle, AMD plugin, GnuTLS and nftables support were not built.
  No system package, driver, training environment or scheduler change was made.

Verified `cuda-checkpoint --help`, `criu --version`, and dynamic dependencies
for CRIU and its CUDA plugin (no missing libraries). This verifies installation,
not kernel/container permissions or actual process restore. No CRIU kernel
probe, process dump, GPU suspension or NCCL round-trip was attempted.

## Plan-Store Backup Policy (2026-11-04)

- **Cadence**: the database runner backups the authoritative SQLite store every
  ≤60 s (`DatabaseRunner._backup`, rate-limited; forced at clean drain) to
  `plan_dir/state.backup.sqlite`. The plan directory lives on `/work`
  (persistent wekafs), so even though the live store sits under `/tmp`
  (ephemeral overlay, see `database.json`), a container death loses at most
  ~60 s of state.
- **TSV mirror**: since 2026-11-04 `_backup` also atomically exports
  `plan.snapshot.tsv` on the same cadence (`store.export_tsv`; failure is
  logged as `TSV_EXPORT_FAILED`, never fatal). Before this, the TSV was only
  refreshed on idle runner cycles and drifted during training legs. Applies
  from the next runner start; refresh manually with
  `python -m eval_scheduler database export --database <db> --output <path>`.
- **Manual backups belong on /work**: pre-surgery backups (e.g. the epoch-2
  flip's `jobs_flip_*`) and historical snapshots live under
  `logs/scheduler/<PLAN>/backups/`. `/tmp` copies are scratch only.
- `plan.tsv` is the frozen import source, not a backup; never regenerate it.

### GPU-only training gates (2026-11-10)

Supersedes the older requirement to wait on terminal publication aggregates:
training depends only on completion/terminal failure of the preceding block's
GPU inference and HF-export work (plus its checkpoint wait). CPU result
exports, merges, averages, report generation and W&B sync must proceed
concurrently with the next training interval. They keep their own correctness
dependencies; removing them from the training gate does not mark them done or
waive publication verification. The runner drains persistent GPU servers before
claiming training, and can dispatch CPU publication while the training lease is
active. Never use teardown/barrier rows as gate anchors.

The DFM11 comparison originally gated training on almost the entire prior
block. After all 1,045 B50K inference jobs completed, that unnecessarily held
GPUs idle during publication. Repaired all 12 pending continuation gates in
the live database and both plan builders; preserved the active CPU claims and
publication dependencies. A durable SQLite backup precedes the edit.

A second dispatch issue surfaced during that repair: the first ready exclusive
row was a redundant teardown, so the runner waited for CPU publication rather
than selecting ready training. Ready training now takes priority over teardown;
its existing `shared_pool.close_all()` drains/releases persistent GPU servers
before the training claim. The live plan's pending train positions were moved
ahead of teardown rows without changing active claims. Verified `VLLM_STOP`
events followed by the B100K training start. The cooperative regression test now
includes an earlier ready teardown while publication waits for training;
all four tests pass. GPU-idle utilization alone does not mean memory is free:
verify server exit and memory release at handoff.

### Teardown must wait for all block inference

At B100K, an inherited campaign teardown became ready after only one subset of
the block: 868/1,045 inference jobs were done while 177 remained pending. As an
exclusive action it prevented more inference dispatch while waiting for CPU
publication, leaving loaded GPU servers idle. Repaired all 24 pending teardown
rows in the combined DB to depend on every inference row in their own block,
in terminal mode, and made both builders enforce that invariant. Teardown
must never preempt still-runnable inference from another suite in the block.
Ready training continues to take priority once all GPU work is terminal.

## Temporary-directory and publication admission recovery (2026-11-18)

Sandwich200K inference stalled when container-wide `/tmp` metadata operations
blocked. Even a tiny mkdir/write/unlink probe hung there; `/var/tmp` and
`/dev/shm` completed immediately. Proxy readiness failures were masked by a
second timeout while terminating blocked processes. Replacing only the eval
process tree released the stall; all old processes exited and `/tmp` responded
again. The trainer's29 launcher/supervisor/rank/data-worker processes were
preserved in CUDA-offloaded state. Completed eval receipts were retained.

Set runner `TMPDIR` to an existing directory under `/var/tmp`. Set
`EVAL_SCHEDULER_TMP_ROOT` to a client scratch root; runtime allocates separate
PID/thread directories beneath it. Without explicit settings, clients default
to `/var/tmp/hrm-eval-<uid>/<pid>/<thread>`. Explicit TMPDIR remains respected
unless the dedicated client root is supplied. This avoids global `/tmp`
metadata contention. Preserve the original readiness exception if cleanup
also times out. An initial patch mishandled `env=None` in CPU merge callers;
this was corrected and those failed merges requeued, not marked successful.

A second bottleneck was119 CPU publishers waiting for one W&B run lock,
leaving only five inference clients able to acquire CPU leases. Database
admission now serializes CPU jobs declaring `log_wandb` by project/run before
claiming or allocating cores; the existing cross-process writer lock remains.
GPU clients and different runs can continue concurrently. Targeted proxy,
CPU-budget, tokenizer-path and database-runner suites:70 passed, including
missing-env propagation and a publisher-starvation regression.

Recovery receipts/backups: `logs/scheduler/dfm11_architecture_comparison_20261110/tmp-recovery-20261118/`.
Current runner output: `runner-publication-recovery-20261118.log`. Source
Sandwich remains held for its200K evaluations, with250K next. Both source B
continuations assigned to mimir remain held on this node to prevent duplicates.

User-requested `/tmp` cleanup removed2088 stale generated entries (mostly empty
W&B directories;75 files,95058bytes). Live process FD/cwd/maps/environment paths,
locks, sockets, named working files, caches and other users' entries were
preserved. W&B generated entries required age>24h and absent recorded PIDs;
generic temporary/torchelastic entries required age>7days and no newer contents.
Cleanup was sequential and its full manifest is `tmp-cleanup.json` in the
recovery receipt directory. Do not indiscriminately remove `/tmp` or live locks.

### Sandwich350K publication watcher (2026-11-18)

At user request, `scripts/watch_sandwich_350k_publication.py` reads the source
SQLite scheduler every600seconds. It records per-action counts, completed-job
deltas, running/failed IDs, and intervals with no completions. It does not
modify jobs or training. An exclusive lock prevents duplicate watchers; it
exits when all matching exports, merges, averages and report jobs are done.
Status/history are in the architecture plan's
`sandwich-350k-publication-watch/{status.json,history.jsonl,watcher.log}`.
This is a local persistent watcher, not an automatic chat-notification service.

### 2026-11-19: publication admission also blocks nonwriters

Read-only diagnosis of Sandwich final-evaluation idling found a scope error
in `DatabaseRunner._dispatch_batch`: `publication_key` classifies every CPU
row carrying `log_wandb` and `wandb_run_id` as a publisher. Inherited metadata
therefore serializes EEE exports (which do not write W&B) and terminal barriers
behind actual merges. Epoch-end judged inference already finished, and its
judge-first barrier is ready, but cannot dispatch while350K publication owns
the same run key. Most final inference depends on that barrier. Persistent
servers consequently retain GPU memory while doing no inference. Corrective
work should restrict admission serialization to actual W&B-writing actions;
keep protection for real writers. No scheduler change made in this diagnosis.

### 2026-11-19 correction: serialize actual writers only

The preceding admission bug is fixed: same-run publication admission applies
only to merges, averages and relogging actions. EEE exports, terminal barriers
and reports remain independent even if their inherited metadata says
`log_wandb=true`. Real writer defaults match runtime (`log_wandb` defaults true).
All55 database-runner/postprocessing tests pass, including three new regression cases proving
exports/barriers/reports release dependent GPU inference while a same-run writer is active, plus retained
same-run writer serialization and GPU-client availability coverage.

Source runner1776891 stopped gracefully, finishing its claim and draining all
servers; no claims were reset and no trainer was killed. Replacement runner
3716977 uses `runner-writer-scope-recovery-20261119.log` and the isolated
`/var/tmp/hrm-eval-recovery-20261118` temporary roots. Mimir's inspected runner
source did not contain the faulty publisher admission patch, so this incident
and reload concern the original node only.

Per-GPU server logs show13.6217 GPU-hours of no-request/zero-throughput idle
reservation before shutdown: seven GPUs from~02:12CET and GPU5 from02:15CET,
until03:54:44–46CET. This is an incident-specific estimate; it excludes reload
cost and does not claim to quantify all earlier delays. Raw timing receipt:
`logs/diagnostics/sandwich-publication-recovery-20261119/idle-gpu-hours.json`.

### GPU completion versus CPU publication (2026-11-19)

Supersedes earlier claims that training must wait for terminal aggregates.
GPU sequencing must not depend on result merging, averages, reports or W&B
publication. `eval_scheduler.progress_policy` expands those ordering edges to
underlying inference dependencies, preserving checkpoint waits, HF exports,
actual judge-input exports, pure inference barriers, statuses and user pauses.
Plan creation, TSV writes and store imports/edits normalize pending rows;
graph validation rejects unnormalized publication gates from custom builders.

Live repair changed 10 pending training rows on the source node and 23 on
Mimir. Only pending definitions/dependency edges changed, in one SQLite write
transaction per node; no claimed job, token, status or pause was changed.
Reversible receipts: `logs/diagnostics/gpu-progress-policy-20261119/` on each
node. Source Ouro 50K training launched immediately while Sandwich final
publication continued. This was a plan-construction regression: the runner
already permits CPU publication alongside training, but could not dispatch a
training row whose dependency graph still demanded publication completion.

The runner's exclusive-action admission is also broadened so HF export and
other exclusive GPU work need not drain unrelated CPU jobs. CPU dispatch may
continue while such GPU work is active. This runtime change takes effect on
runner reload; live dependency repairs take effect immediately without a
trainer restart. Targeted store/runner/postprocessing/policy suites: 98 passed.

Verification: both post-repair dry runs report zero remaining gate edits.
Mimir passed all three policy tests; source targeted suites now pass 99 tests,
including export admission while a CPU publisher is already active. Automatic
runner reloads are armed at source Ouro 50K and Mimir Transformer causal/TO
100K. `scripts/reload_scheduler_after_boundary.py` waits for the boundary row
to terminalize, requests graceful stop, lets active claims finish, and starts
the same runner command/environment with the new code. It never signals a
trainer. A changed/existing stop request cancels automatic relaunch, preserving
user intent. Per-node state: `<plan>/gpu-progress-runtime-reload/status.json`.
The current database gate repairs are already active and do not wait for reload.

### 2026-11-19: both-node temporary cleanup

User requested cleanup after the Mimir recurrence of the November18 scratch
stall. Sequential cleanup removed5655 generated temporary entries here
(892618 bytes counted) and2462 on Mimir (empty directories/socket entries,
zero file-content bytes counted). Selected user-owned generated tmp/pip/W&B
names older than24h, excluded live FD/cwd/TMPDIR references, excluded W&B PIDs
still present, and skipped any directory with newer descendants. Did not follow
symlinks or remove named outputs, caches, locks, scheduler databases or training
controls. This pass used24h rather than the earlier7-day generic-temp threshold.
Receipts and exact script: `logs/diagnostics/tmp-cleanup-20261119/`.
Ouro continued training; Mimir GPUs sampled100% during cleanup. The improvement
is reduced metadata clutter, not substantial disk reclamation.

### B PrefixLM epoch2 visibility and IFEval repair (2026-11-23)

Epoch2 continues in the original W&B run
B-dfm11-prefixlm-lrauto-bpwarmup-targetonly-epoch1; there is no separate epoch2
run. API readback verified running state and train/step473090 while local
training was473105. The retained epoch1 display name obscures this continuation.
At400K/450K, all other merge families completed but Danish IFEval merges failed
because their32 inference directories retained a nested step_50000 suffix,
while merge expected the actual checkpoint tag. Audited288 shard mappings over
all scheduled epoch2 checkpoints, verified completed archives, added canonical
checkpoint-tag directory aliases, and reset only the2 failed merge_ifeval rows.
Receipt:logs/analysis/epoch2-ifeval-repair-20261123/receipt.json. No training or
inference restart; averages/reports can now proceed. Before repair, API summary
still showed evaluation step393997; do not mistake it for missing epoch2 training.


### Artifact directory contract enforcement (2026-11-23)

Repeated directory repairs were symptoms of independently constructed producer,
export, merge and average paths. The epoch2 cloning script also replaced
`/step_N/` but missed trailing `step_N` in `log_dir`; its directory rewrite now
uses the same complete tag replacement as cloned metadata.

`eval_scheduler.artifact_flow` now checks new/changed checkpoint-identified
contracts and affected publication descendants before SQLite import, transactional
job edits, and TSV writes. It checks producer/export agreement, shard completeness,
checkpoint identity, metric-output collisions, and average contributor roots.
Existing files at a wrong destination do not make a contract valid. Future output
files need not exist. Invalid edits roll back; status-only updates avoid the full
plan scan. Unchanged legacy defects remain audit findings rather than preventing
training continuity. These checks supplement artifact isolation and preflight.

Installed targeted guards on DFM and Mimir without restarting either trainer.
DFM targeted tests:89 passed; Mimir:68 passed. Remote originals and deployment
receipt are under `/var/tmp/artifact-flow-prevention-20261123/`.
Read-only full audits are available at
`logs/analysis/artifact-flow-prevention-20261123/dfm-audit.json` on DFM and
`/var/tmp/artifact-flow-prevention-20261123/full-audit.json` on Mimir.
They include historical rows AND queued defects: stale nested DFM checkpoint
suffixes and incomplete inherited average roots remain in existing plans.
These reports count messages, not failed jobs; do not mass-reset historical rows
or edit claimed jobs. The guards prevent new inconsistent contracts; they do not
retroactively repair all existing plans. Existing runner processes are not
hot-reloaded; fresh management processes use the installed validation.

Read-only audit command (from repository root):
`PYTHONPATH=eval_scheduler python -m eval_scheduler.artifact_flow --database DB --root REPO --output audit.json`.

### Follow-up progress verification (2026-11-23)

SQLite readback confirms all epoch2 B PrefixLM400K/450K rows now done,
including nine averages and the report at each boundary. At500K, GPU inference
and exports are done; CPU merges and eight averages remain queued/running while
DFM training has advanced past502K. Mimir cross-attention has passed154K; all
150K GPU inference and exports are done, with CPU aggregation still in progress.
Both nodes sampled99–100% utilization on all eight GPUs. These are point-in-time
observations, not a guarantee that every legacy artifact contract is repaired.

### Epoch2 headline coverage correction (2026-11-23)

Supersedes interpreting completed average jobs as proof of complete headline
coverage:400K/450K/500K atomic averages used the expected checkpoint-tag
EuroEval subdirectory, but producers retain step_50000/step_100000/step_150000
respectively beneath the correct outer checkpoint directory. Recomputed scores
using the actual angry-tweets merge job's parent directory, restoring18 EuroEval
metrics and17 Danish/15 English/4 math-code contributions, matching epoch1.
Evidence:`logs/analysis/bprefix-epoch2-progress-20261123/corrected-scores.json`.
Overall:epoch1 40.06,400K39.91,450K40.39,500K41.22. At500K standard51.18,
DFM47.68,EuroEval47.60; GSM8K57.01,MATH19.98,MMLU42.04.
These are read-only recomputations; stored published averages and plan roots
have not yet been repaired by this inspection. Do not quote the incomplete
500K42.19 overall or63.15 Danish as comparable to epoch1.

### DFM700K evaluation failures observed (2026-11-24 10:09UTC)

[Read the recovery journal](training-continuity-recovery-nov2026.md).

### DFM700K confirmed snapshot regression and fix (2026-11-24)

[Read the recovery journal](training-continuity-recovery-nov2026.md).

### Explicit700K replay at750K preparation (2026-11-24)

[Read the recovery journal](training-continuity-recovery-nov2026.md).

## Reset and stale-boundary recovery — 2026-11-29

[Read the recovery journal](training-continuity-recovery-nov2026.md).

## Mini-Helpful400K/450K replay — 2026-11-29

[Read the recovery journal](training-continuity-recovery-nov2026.md).

### Micro W&B epoch-axis verification (2026-11-29)

[Read the recovery journal](training-continuity-recovery-nov2026.md).

### DFM scheduler locking failure observed (2026-11-29 11:38 CET)

[Read the recovery journal](training-continuity-recovery-nov2026.md).

### Micro400K MBPP+ retry (2026-11-29)

[Read the recovery journal](training-continuity-recovery-nov2026.md).

## Offline evaluation clients (2026-12-20)

The campaign-specific November EuroEval worker workaround is superseded for new evaluation clients. Stage datasets and model files before dispatch. The [scheduler runtime](../../eval_scheduler/eval_scheduler/runtime.py) sets HF_HUB_OFFLINE, HF_DATASETS_OFFLINE and HF_HUB_DISABLE_TELEMETRY to 1 before loading client libraries. This leaves inference endpoints usable. Staging, explicit online access probes and publication are separate. Existing runner processes retain their imported environment helper until replaced. Direct standard, DFM, batched IFEval and guarded EuroEval commands also enable offline mode.

A new EuroEval working cache can be empty even when Hub snapshots are staged. The [guard](../../scripts/euroeval_api_no_flash_attn_guard.py) uses a [local snapshot fallback](../../scripts/euroeval_offline.py) on offline lookup failure. Keep the dataset card and split mapping. Missing snapshots or configs require staging. On this host all 20 test tables from the June 17 dfm5 L 550K production run matched the fresh-cache offline loads in order and content with no socket attempts. See [the Qwen incident](qwen35-adaptive-50k.md#offline-client-incident-2026-12-20).

## Standard prompt preparation during startup (2026-12-20)

New shared-pool runners launch the CPU-only [standard client](../../eval_scheduler/eval_scheduler/runtime.py) under the existing job CPU allocation before waiting for replica admission. The [OpenAI engine](../../evaluation/engines.py) prepares the shard, prompts and token budgets first. A per-process stdin pipe supplies the assigned endpoint and served model only after admission. Failed admission closes the pipe and cleans up the child. No preparation cache crosses jobs. Standalone, DFM and EuroEval clients keep their existing launch order.

A local HTTP comparison on a two-example BoolQ shard confirmed zero requests before admission and identical request payloads on both paths. Actual startup savings depend on CPU contention. The running A3–D3 schedulers predate this change. In those runs, separate mid-generation pauses of approximately 40 seconds on GPUs 5–7 coincided with Triton convolution and packed decode JIT warnings despite hundreds of active requests. All three recovered without intervention. Startup overlap does not address these pauses.

## DFM16-European recovery at 450K (2026-12-29)

Both Prelude jobs reached 450K. A shared Mimir W&B login had valid
credentials but lacked access to the project. HTTP 403 at rank-zero
initialization exhausted scheduler retries and prematurely completed
future administrative rows. Verify read access to each actual run before
relying on a login. Check both train rows (500000 and 513739), their
terminal GPU dependencies, and any early barriers or teardowns when
repairing these plans. Preserve explicit holds and claimed jobs.

The restored trainers use offline W&B from the complete 450K disk tags.
Under each remote run directory, `relay.py` and `remote_publish.py`
forward training rows after 450000 from `metrics.jsonl` through the
per-run writer lock and TrainingWandbLogger until step 513739.
Check `relay.json`, `training-receipt.json`, and the remote train/step.
Avoid an additional online trainer writer or a duplicate offline sync.
Evaluation publication stays with the scheduler. After access returned,
both 450K publications verified 3,436 remote keys each.

## DFM17-post handoffs from DFM16-European (2026-12-30)

On Mimir each `logs/training/{prelude,norprelude}-dfm17-post/handoff.log`
tracks the wait for DFM16 final GPU evals, loader checks, free GPUs and
released holds. Dec 30 supersedes the SFT export plan. Each run uses its
original pretrained base, fresh AdamW and a W&B ID matching its directory.
Warm up 1,000 steps to 1e-5 then cosine decay to 1e-6 at 150K.

Use DFM `data/dfm17/post/150k/` with weighted order and every target.
`logs/repairs/dfm17post/` converts, checks label lengths, replays all
2.4M lanes and stages `/dev/shm/dfm17-post-150k`. Each plan has 11,942
rows. At 5K, 10K, 15K, 20K, 25K, 75K and 125K, 385 jobs cover 123
English and North Germanic benchmarks including seven ScaLA tracks.
50K, 100K and 150K use all 441 benchmarks (1,045 jobs).
