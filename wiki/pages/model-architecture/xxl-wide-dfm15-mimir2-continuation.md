---
type: Runbook
title: XXL-wide DFM15 continuation on Mimir2
description: Two-instance continuation from step 1150000 with existing W&B history and scheduler-managed evaluations.
tags: [training, multinode, checkpoints, operations]
status: draft
last_updated: 2026-11-30
confidence: high
---
# XXL-wide DFM15 continuation on Mimir2

User-authorized continuation: one complete DFM15 epoch from native XXL-wide
step 1,150,000, on Mimir2 allocation 12485689 (SSH port 2822), two instances
with eight B200 GPUs each. Preserve constant base LR 0.0003, automatic inverse
module scaling, FP32 optimizer/EMA and BP8. Global batch remains 262144;
GAS2 across sixteen ranks preserves the original eight-rank GAS4 microbatch.
HSDP uses eight-rank sharding and two replicas.

## Identity and data transition

Continue **peter-sk-sdu/DFM5/dfm10-xxl-wide**, display name `dfm10-XXL-wide`.
The earlier preparation default `XXL-wide-DFM15-1epoch-Mimir2` is superseded
by the user's explicit existing-run instruction on 2026-11-30. Production
configuration uses `wandb_resume: must`; the launcher explicitly sets
`WANDB_ENTITY=peter-sk-sdu`. Qualification uses disabled W&B.

The source native checkpoint contains model, optimizer and optimizer-held
EMA. Eight shards total 65,437,929,161 bytes; all 4297 metadata storage ranges
fit their files. A separate resume view resets only the dataset cursor for
DFM15 while retaining optimizer step 1150000. Source sidecar and payload are
unchanged. The view records the source sidecar hash and both cursor states.

Existing W&B semantic evaluation epoch at 1150000 is 2.818296708587682.
New evaluations advance from that axis, ending at 3.818296708587682 for the
new full epoch. Estimated endpoint is 1663138; actual dataset exhaustion
binds the final evaluation step. The underlying schedule is not shortened to
50K; execution stop limits implement the initial disk handoff.

## Verified qualification and files

Remote repository: `/work/mimir/HRM-Text`.
Run root: `logs/repairs/xxl-wide-dfm15-mimir2-20261130` below that repository.
Source copy: `checkpoints/imported/XXL-wide-dfm14-1150000`.
Production output: `checkpoints/dfm15/XXL-wide-from-1150000-1epoch-Mimir2`.

Sixteen-rank NCCL collective passed with both IB/GDRDMA rails. Full-model
qualification restored the original checkpoint, ran three updates and saved
sixteen shards. A fresh process restored that new checkpoint and data cursor,
ran two further updates and saved again. Warm updates in this small probe
were 1.46–1.50 seconds; this is not a sustained throughput benchmark. EMA HF
export passed (131 tensors mapped, none dropped).

Launcher fixes: `setsid --wait` propagates trainer exit status; master-port
preflight uses SO_REUSEADDR for TIME_WAIT; remote process-group termination
checks saved host, boot ID and process start identity before signaling.
Eleven launcher/final-epoch tests passed, including continuation epoch-axis
binding. These tests do not qualify multi-node CUDA offload.

## Scheduler and recovery

Complete candidate plan has 24255 rows, evaluations every 50K and at final
epoch. All rows passed availability/nested-source, artifact-isolation and
artifact-flow checks. One coordinator runs on node0; its training command
launches both instances. There is no unrestricted second scheduler.

Authoritative SQLite lives at `/var/tmp/xxl-wide-dfm15-mimir2/jobs.sqlite`;
`plan/database.json` points there. Persistent `plan/state.backup.sqlite`
accompanies the plan, and the runner refreshes its backup periodically.
CPU merges/publication do not gate training. Per-segment recovery is bounded
to three attempts and audits full checkpoint storage ranges before restart.

The first 50K boundary is explicitly authorized to use disk restart.
**Multi-node CUDA suspension remains unimplemented/unqualified** and must be
prepared during the first segment; existing single-node controller guards
must remain intact. Later plan rows currently retain disk commands as a
prepared fallback, not evidence of in-place suspension support. Dedicated
hardware is required for CUDA fault/offload tests; never run them beside a
live production trainer. See [suspension runbook](../cooperative-cuda-suspension.md)
and [multi-node scheduler](multinode-eval-scheduler-plan.md).

## Serving qualification follow-up

Initial vLLM startup loaded weights but failed FlashInfer sampling JIT because
`/usr/local/cuda` was absent and `nvcc` was not on PATH. The installed toolkit
is `/home/ucloud/miniforge3/envs/hrm/lib/python3.13/site-packages/nvidia/cu13`.
The run-specific serving wrapper now exports that CUDA_HOME and prepends its
bin directory plus the hrm environment bin directory. Retry reached active
kernel compilation; generation success must still be verified before claiming
serving qualification. Production has not launched at this recorded stage.

The standalone smoke's FlashInfer blocker is **superseded as a production
blocker**: inspection of `eval_scheduler/runtime.py` showed the scheduler
already sets `VLLM_USE_FLASHINFER_SAMPLER=0` and
`FLASHINFER_DISABLE_VERSION_CHECK=1`. The standalone smoke omitted both.
Its second attempt hit incompatible CUDA compiler/headers; the third uses
the scheduler's native-sampler settings. Do not require a FlashInfer sampler
build for this production configuration.

Third serving smoke passed using the scheduler sampler environment: generated
12 tokens beginning “Copenhagen” for “The capital of Denmark is”. Both GPU
instances were then checked empty. Coordinator launched detached as PID31733;
optimizer progress still requires post-launch confirmation. The first launch
helper invocation failed before spawning the scheduler because its script
import path lacked the repo; adding that path resolved it without duplicate
launches.

## Production confirmation

Production is now running under the coordinator. Native resume explicitly
reported step1150000, fresh DFM15 row cursor0; W&B explicitly reported
“Resuming run dfm10-XXL-wide” at the existing run URL. Supervisor observed
step1150015 advancing, and direct checks found all sixteen GPUs at 100%
utilization with 168398–168732 MiB used (approximately 164.5–164.8 GiB).
First boundary is 1200000. W&B API confirmed train/step 1150010, loss
0.88197, accuracy 0.79852 and base LR 0.0003.
This supersedes the earlier pre-launch status above. Multi-node CUDA
suspension remains follow-up work during the first segment.

Early production timing at step1150060: steps1150020–1150050 took45s
(1.50s/update); steps1150010–1150060 took82s (1.64s/update, including a
15s five-update window). All first60 updates took131s including startup.
At global batch262144, warm throughput is about160–175K tokens/s across
sixteen GPUs. This is an early estimate, not a sustained checkpoint-inclusive
benchmark; the first500-step disk save has not yet been measured.

## Follow-up priorities and timing

User explicitly prioritized sixteen-GPU evaluation over multi-node CUDA
checkpointing; the latter is deferred. See
[SQLite multi-node evaluations](sqlite-multinode-evaluations.md).

W&B timestamps for steps1150050–1150250 give200 updates in340.169s:
mean1.70085s/update. The41 timestamps delimit40 five-update intervals, whose
per-update averages have median1.52586s, min1.47673s, max2.98430s,
standard deviation0.46446s and nearest-rank p952.91889s. These are **not
individual-step percentiles**. Slow windows end at+55,+105,+125,+150,+215;
checkpoint writes (first+500) and empty-cache calls (disabled) cannot explain
them. Storage/data waits, logging or rank stragglers remain hypotheses.

## Sampled epoch prefetch

The current training epoch uses `epoch_0` arrays (trainer epoch1 maps to0).
`scripts/prefetch_sampled_epoch.py` plans the union of instruction and response
byte spans, rounded only to4KiB pages, without reading token payload.
408412700 sampled rows reference524279942836 bytes in9026310 disjoint page
ranges:488.3GiB,49.6% of the1056539811508-byte token file. Plan construction
on node0 took24.28s. Both instances now run independent, read-only bulk reads
of that union at256MiB/s each, with550GiB byte ceilings,256GiB memory reserve
and7200s limits. Receipts under run-root `epoch-prefetch/node{0,1}.json`.
Do not claim completion or reduced latency until receipts and timing confirm
it. The dataset, row order, sampler and trainer remain unchanged.

Bulk read completion: both readers finished all524279942836 selected bytes in
1953.095s (32m33s). Independent mincore probes on each instance found4096/4096
uniformly sampled selected pages resident immediately afterward. This is
sampled cache evidence, not a proof every selected page remains resident.
Post-read timing watcher selected steps1151815–1152015, which crosses the
1152000 checkpoint; report the full interval and checkpoint-separated windows.

Post-prefetch200-update measurement completed: steps1151815–1152015 took
320.8537s, mean1.60427s/update including the1152000 checkpoint. Across40
five-update averages: median1.54454s, min1.47369s, max4.10688s,
standard deviation0.40317s, p951.63600s. Excluding the single five-update
interval following the checkpoint leaves195 updates: mean1.54010s,
median1.54446s, max1.64104s, standard deviation0.04481s. The checkpoint-following
interval was20.5344s forfive updates, about12.8s above the ordinary rate.

Compared with the earlier200-update window, the overall mean improved5.7%
despite including a checkpoint; excluding that interval improved9.5%. The
median did not improve. The observed gain is fewer slow windows, consistent
with fewer storage/data waits. Different training steps and elapsed warmup
mean this is not a controlled causal proof. Retained local artifact:
`logs/repairs/xxl-wide-dfm15-mimir2-20261130/post-prefetch-timing.json`.

## Explicit user pause at 1,170,000 (2026-11-30)

User requested suspension at 1,170,000, superseding automatic progress toward
1.20M until explicitly resumed. Current trainer has no qualified multi-node
CUDA suspension hook. Run-specific `pause_1170000.py` waits for the regular
1,170,000 native checkpoint, validates sidecar step and DCP storage completeness,
then sends SIGTERM only to the identity-verified recovery supervisor (which
terminates its owned distributed launcher). It verifies empty GPU process lists
on both instances before recording `control/pause-1170000.json: phase=paused`.
The watcher was installed at step1,169,605; completion must be verified from
that receipt, not inferred from installation. A few in-flight updates may occur
between disk checkpoint completion and process drain; resume from step1,170,000.

`control/hold` and the plan's `stop.request` now express the explicit user pause.
The latter replaces the previous maintenance marker, intentionally cancelling
the 1.20M coordinator-switch watcher. Do not clear either or restart training/
evaluations until the user resumes. On resume, reconcile the interrupted train
row (do not mark 1.20M done), select native step1,170,000, and re-arm the
coordinator switch with fresh ownership after restoring scheduler operation.
