---
type: Runbook
title: Additional B200 experiment node deployment
status: draft
confidence: high
last_updated: 2026-11-19
---
# Additional B200 experiment node deployment

Implementation started on2026-11-17. Prepare all architectures; assign remaining
objective ablations first. Whole experiments and evaluations remain node-local.
No duplicate writable scheduler database or multi-node trainer is intended.

Source inventory and tracked recovery patch:
`logs/deployment/node2-20261117/`. The detailed inventory includes9933 entries;
most untracked files belong to incoming repository copies and generated caches.
Do not stage these wholesale. Tokenizer assets in data_io are external artifacts;
the dfm-evals submodule has a source modification requiring separate review.

Deployment branch: `deployment/node2-20261117`, isolated worktree
`/work/dfm/HRM-Text-node2-deployment`. No source commits or remote updates have
yet been qualified. User performs pushes after commit review.

Remote endpoint: `ucloud@ssh.cloud.sdu.dk:2426`, checkout
`/work/mimir/HRM-Text`. User-approved ED25519 fingerprint:
`SHA256:XbZvj6OCPyJRByMzQYuRazuqGYzQQvMGI3WVSPam2tw`.
Pinned host key is in the deployment receipt directory. CPU node has an hrm
Python environment; GPU validation awaits user allocation of8 B200 GPUs.

Remaining: complete source/submodule review and topic commits, artifact closure
and verified transfers, remote environment reproduction, exclusive experiment
ownership partition, GPU qualification and supervised launch. Preserve active
training and existing pause/resume requests throughout preparation.

## Source preparation completed for push — 2026-11-17

Supersedes the initial not-yet-committed status above. Review used an isolated
worktree; all deliverable commits are intended for **main**, including the
separate dfm-evals submodule main commit. Nothing is pushed automatically.

Reviewed topic groups cover shared training/sampled recursion/MixedLM, Sandwich
and Ouro, Embla and kernels, evaluation lifecycle/publication, experiment
operations, DFM16 audit tooling, historical data rebuilds and durable wiki/report
knowledge. The large generated decision-volume JSON stays external; its hash and
size are recorded in `config/deployment/external-artifacts.json`. Imported
repository mirrors, caches, generated predictions and credentials are not source.

Portable recipe snapshots live in `config/deployment/dfm11`; four full configs
were recovered from ignored diagnostics directories. `config/deployment/node2.json`
records the approved SSH identity and initial ablation ownership proposal with
launch disabled. `config/deployment/source-environment-20261117.json` records
package versions and the pinned FA4 source revision; it is an inventory, not a
claim of a qualified remote environment. Render recipes without launching:

```bash
python scripts/render_experiment_node.py --output /new/absolute/preparation-directory
```

The renderer rebases repository/environment paths and refuses an existing output
or an enabled launch profile. Actual resume checkpoint selection, scheduler
ownership migration, artifact closure/transfers and remote GPU qualification
remain post-push work. No current experiment was moved to the other node.

Verification:111 core architecture tests passed (one skip);282 scheduler and
suspension tests passed;23 Danish semantic tests passed in the eval environment;
634 changed-file tests passed (three skips), with15 external-asset failures in
the clean worktree. Re-running those15 against original workspace assets passed
13; the remaining two already fail there because the DFM12 frozen combine module
and Kaenguruen parquet are missing. These are recorded prerequisite limitations,
not silently skipped checks. Two deployment-renderer tests passed. All441 reviewed
Python source files parsed. Initial wiki validation retains the known oversized
scheduler-page error; extra clean-worktree warnings reference excluded artifacts.

Detailed receipts remain in `logs/deployment/node2-20261117/` on the source node.
The user's next action is push; transfers and execution remain disabled until
pushed revisions can be verified from the destination.

### Final main integration

Remote main had diverged with app/release commits; those were merged, preserving
both histories. The prepared history is now on local main, and the dfm-evals
change is on that submodule's main. A source-layout shim additionally supports
`eval_scheduler.model` and `python -m eval_scheduler` from a fresh repository
root without relying on editable installs; its subprocess regression passes.
Push dry-runs reached GitHub authentication but this shell has no credentials.
The user must push dfm-evals main first, then parent main. No force push is
required. Tokenizer assets remain intentionally untracked in data_io.

## Remote preparation after user push — 2026-11-17

Verified origin main598c5d1 and dfm-evals main ef46ff1; the CPU node pulled the
parent revision and updated submodules. Rendered all15 recipe snapshots with
launch disabled. Existing DFM11 tokens.npy is894383372988 bytes and its four
epoch0 indices each1884165816 bytes, matching source sizes. Historical receipt
`logs/dfm11_transfer/complete.json` records the prior rsync and shape validation.
Tokenizer and template SHA256 match source exactly. Metadata differs in local
paths, not training-length/vocabulary settings. Do not retransmit the corpus.

Full SHA256 verification is running independently on both nodes using
`scripts/hash_deployment_files.py`, one low-priority64MiB/s reader per node.
Receipts live under `logs/deployment/node2-20261117/dfm11-*-hashes/`. Completed
files are resumable only with unchanged stat signatures; interrupted files are
rehashable. This is full content verification, not a sampled fingerprint. The
full token file takes several hours. At least the first two index hashes matched
before the connection loss; do not claim full dataset equality yet.

Only26 required B continuation checkpoint/config files (22.52GB) were selected
for transfer: causal/target-only100K and causal/all-token LR-auto150K. A separate
375MB CUDA suspension runtime bundle contains the qualified NCCL shim/library,
CUDA runtime, Redis/SSL libraries and checkpoint executable, with SHA256 manifest.
Transfers use bounded rates and resumable partial files, without deletion mirroring.

Remote hrm has matching major PyTorch2.11/FA4/vLLM/Transformers versions but42
source package entries are missing from its inventory. Created an isolated
hrm-node2 venv inheriting the base packages read-only, plus torchrun wrapper.
Editable scheduler installation first failed on incomplete cached pathspec; a
no-cache/copy-mode retry was started. Package pins and logs are retained locally.
Environment completion and import validation remain pending.

SSH dropped during checkpoint transfer and a new connection to port2426 timed
out. Destination worker state is unknown; recheck hostname/boot identity, existing
hash/transfer processes and receipts before resuming. Do not start duplicate
workers merely because SSH timed out. No training ownership or launch changed.

## Reconnection and CPU memory limit — 2026-11-17

User supplied port2740, presenting the same approved ED25519 key. New allocation
`j-12465631-job-0`, boot ID `d97f42c2-280e-43e9-b167-7bed9a444cde`, has cgroup
memory.max2999996416 bytes (~2.79GiB); host-wide `free` is not the allocation
limit. Prior worker processes are gone. Three completed remote epoch0 index
hashes survive; the source token hash continues independently.

Prepare only one heavy operation at a time. Installed41 missing runtime package
pins into the isolated hrm-node2 overlay, with single download/install/build
concurrency and a2GiB virtual-memory ceiling. The unavailable nvidia-nsys-cli
2026.5.1.161 profiler is excluded explicitly; it is not a training dependency.
No model weights or checkpoint tensors were loaded on this CPU allocation.

A guarded torch/Transformers import timed out after180s in filesystem I/O wait,
with observed RSS~508MiB and no cgroup OOM events. The test process exited;
environment qualification remains pending, not passed. File cache accounts for
most observed cgroup usage and is distinct from process RSS. Do not launch
full-size tests until the GPU allocation has sufficient host memory.

`scripts/continue_node2_transfers.py` resumes only manifest-selected checkpoint
files, then the CUDA runtime bundle, verifies their hashes, and resumes the
remote DFM11 checksum worker. Remote work is serialized and uses small buffers;
transfers are capped32MiB/s. An exclusive source-side lock and remote live-worker
check prevent duplicate transfers/hash workers. Receipts/logs remain under
`logs/deployment/node2-20261117/`; failed stages remain explicit. No training
starts automatically after this transfer pipeline, and source queue ownership
has not changed. The node profile now records port2740 and the CPU memory limit.

### GPU allocation readiness check — 2026-11-17

All26 selected continuation checkpoint files now have matching source/destination
SHA256 receipts (`checkpoint-verified.json`); runtime bundle verification also
passed. Dataset verification remains incomplete: source tokens approximately59%,
destination tokens approximately2% at this check. The destination hash must
restart the current file after allocation replacement; completed-file receipts
survive. Prefer finishing the CPU checksum pass before replacing this allocation
if avoiding repeated I/O and paid GPU idle time matters. GPU allocation can be
used for kernel/distributed/suspension qualification, but production launch still
requires environment checks, evaluation asset closure and exclusive queue
ownership. No training is automatically enabled by changing the allocation.

### Bounded read-ahead probe — 2026-11-17

User requested an experiment reading1GiB ahead of the active checksum pointer.
A separate read-only process used8MiB pread buffers, a32MiB/s cap and a maximum
1.25GiB lead for120seconds, preserving checksum PID602. Baseline60seconds:
22.67MiB/s; intervention120seconds:27.47MiB/s (about21% higher). The helper read
2.39GB and exited; no OOM events occurred. Cgroup file cache remained near its
3GB limit. This short, variable-throughput comparison suggests possible benefit,
not a proven sustained speedup: the helper eventually lost its initial lead.
No permanent prefetch worker was enabled. Receipt:
`logs/deployment/node2-20261117/readahead-probe.log`.

### Transfers and dataset verification complete — checked 2026-11-18

Supersedes the pending checksum status above. Pipeline completed2026-11-17
19:49UTC (20:49CET): all five required DFM11 files match source SHA256,
including the full894GB token array and four epoch0 indices. All26 continuation
checkpoint files also match; runtime bundle verification previously passed.
Receipts: `dfm11-verified.json`, `checkpoint-verified.json` and
`transfer-pipeline.json` in the deployment log directory. Destination reports
zero OOM events. Training remains disabled; environment/GPU qualification,
evaluation dependency closure and exclusive scheduler ownership remain pending.

### GPU allocation verified — 2026-11-18

Endpoint now port2645, same approved ED25519 fingerprint. Allocation
`j-12466933-job-0` exposes eight idle NVIDIA B200 GPUs, each183359MiB,
and cgroup host-memory limit2304000000000bytes (2.304TB). Remote revision
remains598c5d1. Initial ownership proposal remains B causal/target-only from
100K, B causal/all-token LR-auto from150K, then Transformer causal/target-only
and both MixedLM runs. GPU qualification and queue ownership migration are
still required; profile launch remains disabled. Existing node retains
Sandwich, Ouro, Embla and sampled-recursion work.

### Two B continuations prepared — 2026-11-18

User authorized starting both transferred B checkpoints. Node2 plan:
`logs/scheduler/node2_b_dfm11_20261118`, local SQLite
`/var/tmp/node2-b-dfm11/jobs.sqlite`, 24244 rows and11 boundaries. First target-only
100K→150K, then all-token150K→200K, target-only150K→200K, alternating50K through
393732 nominal epoch end. Every boundary retains complete evaluation/export,
merge/average/report/W&B work. Final-epoch handoff does not require an already
finished trainer to have a suspension receipt. Runtime files and checkpoints
remain node-local. Prepared JSON/renderer/install scripts and preflight receipts
are under the deployment log directory; no production runner launched yet.

Node-specific eval configs are rendered into `eval-configs/` there, preserving
tracked originals. Missing DFM14 selected pairs and reference pins were copied:
78 files pass their manifest SHA256 checks. All pending rows pass path preflight.
PyTorch2.11 detects eight GPUs and a CUDA tensor operation succeeds. Compiled
8-rank NCCL-shim suspend/resume qualification is running; cold Python package
reads from the shared filesystem delay imports. W&B credential was absent from
the new allocation; user was asked to log in there without posting the key.

Source ownership transition completed: only the11 pending B train definitions
were changed through SQLiteJobStore under a short administrative lock; active
rows were untouched and the lock was released. Those rows now have
`user_training_pause=true`, `execution_owner=node2`; original rows are preserved
in `source-b-ownership-before.json`. This intentionally prevents duplicate
execution while retaining source history. A one-shot node2 launch gate is armed
for up to two hours: requires the smoke's exact-parity result, successful W&B
viewer authentication and no GPU compute processes, then starts the detached
SQLite/persistent-vLLM runner. It does not imply production training has begun.
Status receipt: `launch-gate-status.json`; cancellation file:
`cancel-launch.request` in the same deployment directory.

W&B backend clarification: the CoreWeave workspace URL is a UI, not the API
endpoint used by these runs. The source node has api.wandb.ai credentials and
no alternate base URL override. Node2 user login to api.wandb.ai was verified
with a successful viewer query. An initial launch-gate check incorrectly used
the UI host; that check was stopped and replaced before any training launch.
The gate now uses https://api.wandb.ai, matching the existing runs. No additional
CoreWeave-host login is required.

### Production continuation started — 2026-11-18 06:58 CET

Supersedes the pending-launch status above. Eight-rank compiled smoke passed
both CUDA checkpoint offload/restore cycles with exact model, optimizer/EMA and
per-step metric parity. Receipt copied to `node2-gpu-smoke-result.json` locally.
The node2 SQLite/persistent-vLLM runner started (PID17293 on this allocation),
claimed `btarget-dfm11-step_150000-train`, and restored sharded step100000.
Confirmed training progressed through100025 with approximately93–96GB GPU
allocation per rank. W&B resumed the existing DFM5 target-only run online as
peter-sk-sdu, using api.wandb.ai. First-step compilation took approximately82s;
do not infer steady throughput from the initial smoothed progress ETA.

All-token step150000→200000 remains queued after target-only150K evaluations,
then the two runs alternate50K boundaries. This is one eight-GPU trainer at a
time, not two competing full-node jobs. The original node's Sandwich trainer
continues independently. Node2 eval environment import via its locked dfm-evals
project passed; both production Hydra configurations resolved successfully.

## 2026-11-18 13:38 CET: first evaluation environment failure

Mimir's target-only B reached150K and handed off to all-token B150K→200K;
the latter was at156500, with fresh telemetry and99–100% utilization across
all eight GPUs. Scheduler snapshot:793done,968failed,1running. The150K
evaluation is therefore incomplete, despite successful training continuity.
Sampled failed EuroEval inference logs consistently show
`RuntimeError: operator torchvision::nms does not exist`: torchvision is loaded
from the base `hrm` environment while torch comes from uv archive environments.
This supersedes the implication above that the successful import preflight
qualified the actual EuroEval subprocess environment. The exact package/ABI
repair remains unverified; no running trainer or environment was modified by
this status inspection. Evidence: node2 plan `runs/*/euroeval.log` and
`/var/tmp/node2-b-dfm11/jobs.sqlite` (SSH port2645).

## 2026-11-18: repaired clients and 150K recovery after all-token 200K

The status-only blocker above is superseded by an applied repair. EuroEval now
uses the isolated `/home/ucloud/miniforge3/envs/hrm-euroeval-node2/bin/python`
with EuroEval18.1.0, without system site-packages. The actual wrapper's `--help`
passed; Torchvision from the training environment is no longer visible. The
resolved package list is frozen in the recovery receipt directory. Training's
Python environment and processes were unchanged.

A second deployment bug assigned every row `plan/runs/<job_id>`, breaking the
intentional shared inference/export directories and the canonical paths read
by merges. Reconstructed the original layout through2895 artifact symlinks;
all699 completed DFM/IFEval archives and contexts existed, and all eight
standard merges parsed from the85 saved inference logs. A real EEE export into
an isolated scratch directory succeeded. The deployment preparation script
`logs/deployment/node2-20261117/prepare_node2_b.py` now reads/remaps the source
SQLite `log_dir` field instead of inventing per-row paths. Future evaluation
rows also use the isolated EuroEval interpreter and restored result layout.

1409 new `recover-btarget150k-*` rows retain provenance to original jobs:
259 EuroEval inference,261 EuroEval merges,699 DFM result exports,8 standard
merges,171 DFM merges,1 IFEval merge,9 averages and1 report. All explicitly
wait for `bauto-dfm11-step_200000-train`. Original968 failed rows remain as
history;443 obsolete pending consumers/teardowns are skipped in favor of the
recovery rows. Completed inference is reused. The ordinary all-token200K
checkpoint wait and the following target-only200K training boundary wait on
actual recovery jobs in terminal mode, not on a vacuous barrier. Order:
current all-token training to200K → missing target-only150K recovery → normal
all-token200K evaluations → target-only training to200K. Failure remains
visible without permanently stranding training.

The full graph passed cycle/artifact checks before import. The transaction
preserved the active training claim/token exactly, retained a SQLite backup,
and released its administrative fence in `finally`. Post-import telemetry was
fresh at159670 with all GPUs assigned to training; no recovery job was ready
early and the dispatch lock was false. GPU inference validation is deferred
to the requested200K boundary; CPU client/import/export checks have passed.
Receipts, package freeze and pre-edit DB:
`logs/deployment/node2-20261117/eval-recovery-20261118/` on Mimir. The repair
script and receipt are also retained under that path on the original node.

Recovery outcome at2026-11-18 18:07CET: all1409 `recover-btarget150k-*`
rows are `done`, including inference, exports, merges, averages and report.
The ordinary all-token200K evaluation then started; snapshot131done,
124running,1948pending, with all eight GPUs at100% and live per-example
EuroEval progress. Historical968 failed rows are unchanged; no new failure
count increase. The next target-only150K→200K train row remains pending.
This verifies the GPU recovery and subsequent scheduler handoff that were
still deferred in the preceding entry.

## 2026-11-18 downstream-guided schedule changes: partially applied

User approved balanced reprioritization. Source queue now chains Sandwich
completion → Ouro → Embla PrefixLM/TO → looped Embla PrefixLM/TO. Embla
causal/AT, MixedLM pair, and future causal-B continuations are held. Transformer
causal/TO and sampled-recursion B are held on source pending transfer and
preflight on Mimir; these two new Mimir assignments are NOT installed yet.
Mimir's eight future causal-B training boundaries after current target-only200K
are held; current training/evaluations were not changed. Source transaction
updated54 pending train definitions, preserving running claims and backing up
the DB under `logs/deployment/node2-20261117/schedule-review-20261118/`.
Remaining implementation: install/preflight Transformer causal/TO then BP16 B
on Mimir, update table ownership/holds, and add future-control ideas. Do not
report the entire approved plan as complete. Administrative fences released.

## 2026-11-18: reprioritization completed

Supersedes the preceding partially-applied schedule note. Installed35264 new
rows on Mimir:17632 each for Transformer48 causal/target-only and B sampled
recursion BP16 PrefixLM/target-only. Each run has eight training boundaries
(50K through350K plus epoch end), complete evaluations and result processing.
The first Transformer boundary waits in terminal mode on the current B
causal/TO200K evaluation work; its disk handoff explicitly references that
B control root at200K. Sampled B begins after the Transformer epoch-end
work. Remaining causal-B training stays held, and both destination-owned
runs remain held on the source node to prevent duplicate execution.

Verified resolved production recipes: Transformer48 causal/TO,48 blocks;
sampled B PrefixLM/TO,`full_budget`,BP16,LR-auto; both fresh one-epoch runs,
seven50K suspension points, no initial resume checkpoint. Core model/trainer
hashes match the source. All35264 jobs passed path preflight and the combined
DAG passed cycle/artifact validation. Four sampled-cycle tests passed on Mimir.
The previously verified eight-rank CUDA offload/restore runtime is reused;
no GPU smoke was run concurrently with live training. Both scheduler locks
are released and the current B training claim remains running.

The original-node order is Sandwich → Ouro → vanilla Embla PrefixLM/TO →
looped Embla PrefixLM/TO, each to epoch end with50K evaluations. Initial
launcher preflights for Ouro and both Embla variants passed. Embla causal/AT,
B MixedLM/TO and Transformer MixedLM/TO remain held until further notice.

`scripts/dfm11_experiment_table.py --refresh` now reads both authoritative
schedulers using the configured Mimir SSH endpoint and reports node ownership,
held status, and active queue proximity. Remote snapshots are timestamped;
refresh failure retains cached evidence with a warning. `--local-only` omits
remote collection. Recovery averages are located by action and metadata,
not job-name substrings. Two new tests verify held/dependency ordering and
recovery-result extraction. Added unscheduled ideas: B PrefixLM/all-token
(the missing B objective cell), and second-seed confirmation of the leading
matched-objective pair. Existing idea-only runs stay unscheduled.

Preparation, installed-job receipt, resolved configs, preflight report and
pre-edit DB are under `logs/deployment/node2-20261117/schedule-review-20261118/`
on Mimir; preparation/install scripts and installation receipt are mirrored
on the original node. New checkpoint directories are empty starts; no existing
checkpoint or DFM11 token data needed retransferring. Global wiki validation
retains its pre-existing oversized shared-scheduler page error and14 warnings.

## 2026-11-19: nested DaLA source recovery on Mimir

The new Transformer causal/TO schedule copied task YAML files but retained
nested manifest paths pointing to `/work/dfm` inputs unavailable on Mimir.
Top-level path preflight passed; actual DaLA loaders failed with FileNotFoundError.
Retries repeatedly invalidated/reloaded vLLM servers instead of producing
samples. This supersedes the earlier claim that the original source files were
gone: all pinned runtime inputs still exist on the source node.

Stopped new dispatch and let active claims drain. Reused 224 hash-identical
files already on Mimir; transferred 102 missing files (2,293,230,682 bytes) into
`data/eval_sources_20261119/`, preserving original bytes. Verified all 326 SHA256
pins and atomically remapped four task manifests. All 70 language/manifest
loaders passed, with unchanged selected pairs, prompts, targets and hashes;
342 distinct queued task/config combinations passed nested availability checks.
Preserved logs and original rows for 98 new missing-data failures, then reset
only those rows to pending/attempt0. Historical earlier failures were untouched.

Added nested-manifest availability checks to `check_job` and the database
runner before GPU-server acquisition. Missing pinned task inputs fail once,
without transport retries or model loading. Parsing is cached by file stat;
source existence is rechecked each call, while full hashes remain enforced
by the task loaders. Forty-four targeted runner/policy/input tests passed.

Old runner17293 drained cleanly. Replacement1919234 uses
`runner-data-recovery-20261119.log` and includes the new nested preflight and
GPU/CPU admission separation. Recovery receipts, before-manifests, source map,
loader validation, queued-input sweep and preserved failure logs are in
`logs/diagnostics/mimir-eval-data-recovery-20261119/` on Mimir.
Live GPU progress and loss accounting are checked separately after restart.

### Verified recovery and lost GPU time (2026-11-19)

Recovery verified before loss estimation: all 98 requeued missing-input jobs
completed successfully; at 04:10:02 UTC the 50K block had 1,291 done, 789
pending and 124 running, with no new failed rows. Earlier live GPU sampling
showed all eight GPUs at 96–100% utilization.

Estimated loss for this Mimir incident: approximately **6–8 GPU-hours**.
The original runner log records 435 vLLM startups after the first affected
DaLA claim; only eight distinct GPU/key pairs. Excluding the first startup
per pair leaves 427 repeated startups totaling **5.918575 GPU-hours**.
Including first startups gives 6.029898 hours. The repeated-startup interval
runs from 03:10:06 UTC to the last server ready at 04:04:12 UTC, an eight-GPU
wall-time envelope of 7.212108 hours. Some useful work overlapped that window,
while later draining/recovery adds time; 6–8 is an operational estimate, not
an exact metered idle sum. No comprehensive utilization time series exists.
Do not add this to unrelated incidents without a separate accounting scope.
Receipts: `reload-loss-estimate.json`, `startup-accounting.json`, and
`live-recovery-verification.json` in the recovery directory on both nodes.

### 2026-11-19: remote publication admission repaired

The data-recovery runner 1919234 lacked the source node's tested per-run
publication admission guard. It admitted124 CPU merge jobs;123 blocked on
the W&B file lock while the writer retried an HTTP error. These jobs consumed
all248 CPU leases and starved ready GPU inference. This supersedes any claim
that the earlier remote runtime deployment included publisher admission.

Soft-stopped the runner, preserved all124 claimed rows and old source,
terminated only123 lock-waiting merge children, then interrupted the remaining
HTTP-retrying CPU writer. No trainer was signalled. All124 publication jobs
were requeued with their retry budget restored after the old runner exited.
Installed the source `_dispatch_batch` implementation (one W&B publisher per
project/run) and restarted as PID1945091, log
`runner-publisher-admission-20261119.log`. Verified all eight GPUs99–100%,
completed jobs7957→8493, no additional failed jobs (968 historical), and only
one active CPU publisher alongside53 inference jobs. Publication HTTP success
remains unverified; GPU recovery does not imply successful W&B sync.

Receipts on Mimir: `logs/diagnostics/publisher-admission-recovery-20261119/`.

Follow-up: all remaining inference dependencies completed and
`ttarget-dfm11-step_100000-train` automatically resumed alongside one CPU
publisher. Seven focused publisher/CPU-overlap tests pass on the source tree.
Recovery receipts were also copied to the source node.

### 2026-11-19: publication endpoint corrected and verified

Publication admission alone did not repair the HTTP retries noted above.
Mimir's `/home/ucloud/.config/wandb/settings` had regressed to
`https://forge.coreweave.com/wandb`, a web UI address. Its `/graphql` returns
HTTP405. The valid existing DFM5 API remains `https://api.wandb.ai`, as verified
in the original deployment. Authenticated viewer/project queries returned200
with the already saved API credential; no new login was needed.

Backed up settings as `settings.before-publication-fix-20261119` and corrected
the default. There were zero pending/running SQLite definitions overriding it
with the web URL. Terminated only the old-endpoint CPU publisher2013556;
training and its supervisor continued. After its claim completed, reset only
`ttarget-dfm11-step_50000-...-dala_nb-merge` through the database reset command.
It completed and W&B reported synced files. Subsequent Norwegian/Swedish
merge rows also completed, confirming forward progress rather than merely
successful authentication. Historical968 failed rows were not bulk-reset.

Added `validate_wandb_endpoint()` to the shared `scripts/wandb_writer_lock.py`
on both nodes. It checks environment and settings before acquiring the writer
lock and rejects the known CoreWeave web UI URL with an actionable error.
Other self-hosted API endpoints are unchanged. Two regression tests passed,
covering settings, explicit API overrides and custom endpoints. Upcoming
publishers inherit the corrected default without restarting the GPU trainer.
The fix does not assert that every outstanding aggregate has already finished.

Follow-up verification on 2026-11-19: all2,204 rows in the Transformer
causal/TO50K block completed after the endpoint repair. The100K block had
2,202 done and2 pending rows; subsequent merges and averages completed. Training
continued toward150K at128,875, approximately3.43 steps/s, with all eight GPUs
95–100% utilized. Historical failed-row count remained968; no new failures.

### 2026-11-19: fixed-depth full-BP PrefixLM B queued

User approved a fresh B H2/L3 PrefixLM/target-only experiment with lr_auto=false,
LR3e-4,5000-step LR warmup then flat, BP8 from step one, no BP warmup and no
cycle sampling. Seed0, DFM11 epoch0,262144-token batch, one393732-step epoch.
Installed17,632 pending rows (eight complete training/evaluation blocks) on
Mimir after Transformer causal/TO epoch-end compute and before sampled BP16
recursion. Original-node Ouro/Embla order is unchanged. Existing training
remained running during installation; admin lock released in finally.

`scripts/schedule_mimir_b_fullbp.py` clones the existing Mimir-compatible
sampled-recursion evaluation graph into isolated fullbp-prefix-target paths,
uses fixed-depth resolved configuration, checks every row, validates the graph,
backs up the database and preserves live runtime claims on import. All17,632
row preflights and Hydra resolution passed. Readback verified lr_auto=false,
LR0.0003, BP8, warmup ratio0 and cycle_variants=off; first train depends on
Transformer final compute, and sampled-recursion first train now depends on
new B final compute. The existing store policy bypasses CPU publication gates.

Remote preparation, resolved YAML, preflight receipt, database backup and
installation receipt: scheduler `b-fullbp-20261119/`. The experiment table now
labels the new queued run. GPU execution/throughput and the first50K handoff
remain future runtime checks; no GPU smoke test interrupted active training.

### 2026-11-19: prioritize 24-block comparisons

User selected all three24-block runs immediately after active epochs. Installed
Transformer24 and Sandwich24 here (35,264 rows), and B24 on Mimir (17,632 rows),
with isolated checkpoints/exports/logs and full50K/final evaluation blocks.
All row preflights, graph/artifact checks and Hydra resolutions passed.
Transformer has24 independent blocks; Sandwich is P3/R6×3/C3; B is H2/L1 with
six-layer modules and BP4 from step one. All use PrefixLM/target-only, LR-auto
off, LR3e-4,5K LR warmup, flat schedule, seed0,262144-token batch and DFM11 epoch0.

Order: here Ouro → Transformer24 → Sandwich24 → Embla → looped Embla;
Mimir Transformer48 causal/TO → B24 → full-BP B48 H2/L3 → sampled BP16.
The12/36 budgets remain deferred and unscheduled. Existing training is untouched.
`scripts/schedule_budget24.py` and per-node scheduler `budget24-20261119/`
contain preparation, resolved configurations, preflight and database backups.
Final readback detected two historical alternating prerequisites in the
Transformer template; these were replaced with its own preceding eval compute
gates, and the preparation script now rebuilds every internal train gate.
GPU shape/throughput and export-serving execution remain launch-time checks;
preflight is not a fresh GPU certification. Report actual runtime and overhead,
not an exact FLOP-match claim. Experiment table includes all three new runs.

### 2026-11-19: evaluation temporary-directory stall recovery

At200K,124 evaluation claims stopped progressing, with81 processes in
`do_rmdir`,39 in`open_last_lookups` and3 in`filename_create`; all GPUs idle.
A standard MATH shard had completed generation/scoring but remained blocked
in cleanup. Remote runtime lacked the source node's per-worker scratch fix.
The shared /tmp metadata path is implicated; this is not proof of a Weka fault.

Locked dispatch, preserved claims/process receipts, killed only the scheduler
and200 verified descendants (no training process), and verified all had exited
or become zombies before token-checked recovery under the runner lifetime lock.
Training stayed CUDA-suspended at200K. Deployed prepare_client_command scratch
isolation and launched with TMPDIR/EVAL_SCHEDULER_TMP_ROOT under
/dev/shm/mimir-eval-runtime. Future default clients use private /var/tmp paths.
First restart exposed missing get_ident import in older remote module; corrected
with a local import, directly smoke-tested remote scratch preparation, recovered
146 affected claims, and restarted again. Nine source scratch/proxy tests pass.
Evidence and logs: /var/tmp/mimir-tmp-recovery-20261119 on Mimir. No unrelated
jobs or checkpoint state were modified. GPU progress verification follows.

Recovery verified: completed200K jobs advanced153→171→193, with zero failed
rows in the block, and all eight GPUs reached99–100% utilization. Transient
Weka metadata waits were still visible during concurrent client startup;
this is a recovered pipeline, not a claim that all filesystem latency vanished.
The trainer remains safely suspended until GPU evaluation completes.
