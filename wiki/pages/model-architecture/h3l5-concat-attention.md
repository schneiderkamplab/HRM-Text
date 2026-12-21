---
type: Experiment
title: H3L5 concatenated-state attention with square-root LR scaling
description: DFM15-daen experiment replacing once-per-stack cross-attention with self-attention over concatenated recurrent states.
tags: [training, recurrence, attention, evaluation]
status: draft
confidence: high
last_updated: 2026-11-27
---
# H3L5 concatenated-state attention

User authorized stopping DFM's sqrt/full-BP18 cross-attention arm after its100K
evaluations and queuing this fresh arm next, matching Mimir's sqrt/BP-warmup
cross-attention recipe. Related: [matched baseline](h3l5-sqrt-lr-ablation.md).

## Architecture and matched configuration

Run: `B-dfm15-daen-concat-H3L5-BP18-lrauto-sqrt-bpwarmup-3epochs`.
Opt-in native flag `arch.recurrent_concat_attention=true` requires
`recurrent_cross_attention=true` (the latter enables the recurrent-attention
path and Mimir2 export). At each H/L invocation, concatenate receiver and source
features, RMS-normalize the2048-wide vector, and derive gate/Q/K/V from that same
vector. Keep128-dimensional heads and double injection head count8→16. Project
the attended2048-wide result back to1024 and add it to the receiver before the
six-block stack. No sequence-length doubling, extra stack blocks, or detached
state. Packed PrefixLM visibility and per-invocation caches are preserved.

Unique trainable parameters:338,690,048. Native CPU meta count agrees with the
previous sizing estimate. Extra injection weights are RNG-isolated, preserving
shared baseline stack/embedding/head initialization for the same seed.

Configuration comparison against Mimir's saved `training.yaml` differs only in
the concat flag and run/checkpoint/control paths after node-path remapping:
H3/L5, BP2→18 over50000 updates, `lr_auto=true`, `lr_auto_scaling=sqrt`, base
LR3e-4, LR warmup5000, batch262144, GAS1, target-head-only BF16, FP32
parameters/optimizer/EMA, AdamATan2, seed0, and three DFM15-daen epochs.
All three epoch input identities are pinned; tokenizer metadata confirms65536.

## Implementation and qualification

Native: `models/cross_state_injection.py` and
`models/baselines/hrm_nocarry_bp_warmup.py`. Export rejects an adapter that lacks
the concat flag. Isolated Transformers/vLLM adapters are under
`logs/repairs/dfm-concat-sqrt-20261127/serving`; `patch_serving.py` records the
changes, including HF modular/generated sources, config conversion, doubled
injection cache heads, and projected output width. Existing serving deployments
are untouched. Native training code is snapshotted in the same directory's
`code/` subtree, including the checkpoint cache-release fix.

CPU tests passed:12 tests covering unchanged cross behavior, initialization,
packed-mask isolation through recurrence/backward, both injection gradients,
HF conversion/logits/cached decode, and tokenizer export. After adding the
explicit unsupported-adapter guard,8 relevant tests passed again (a subset,
not20 distinct tests).

**GPU qualification remains pending, not a pass.** The first scheduled launch
runs `scripts/launch_qualified_concat.py` on empty scheduler-owned GPUs after
verified disk handoff from the old trainer. It performs tiny native compiled
FA4/FSDP training plus exact optimizer/DCP restart, actual vLLM cached-decode
parity against native reference, and two full-size/full-batch BP18 updates
with a verified DCP checkpoint. W&B is disabled for qualification. No CUDA
suspend/fault smoke is performed. Production starts only after the hash-bound
`qualification/passed.json` receipt. Full-size qualification overrides BP to18
only for its disposable replay; production retains the matched BP warmup.

If qualification fails, `concat_qualification_fallback.py` pauses the remaining
concat training rows and releases Cross-Sandwich after the failed first launch
in terminal mode. It does not resume the explicitly stopped full-BP arm.

## Published queue and operational evidence

DFM plan:`logs/scheduler/dfm11_architecture_comparison_20261110`, local SQLite
`/var/tmp/dfm11-architecture-comparison/jobs.sqlite`.

1. Current sqrt/full-BP cross run finishes100K and its GPU eval block.
2. Concat sqrt/BP-warmup qualification, then the fresh three-epoch run.
3. Cross-Sandwich delayed injection, DFM11/262K tokenizer, one epoch.
4. Previously queued inverse-cross H3L5 continuation follows Sandwich.

The old full-BP150K continuation has an explicit user pause. New first train
row `bconcat-sqrt-dfm15daen-step_50000-train` depends on1047 real100K wait/export/
GPU-inference rows in terminal mode, and uses `disk_handoff_from` with the old
control root and exact100000 boundary. That verifies offload/checkpoint before
stopping the old trainer. CPU exports/merges/averages/report/sync continue
independently and never gate training. Cross-Sandwich now depends on the new
concat epoch3 GPU block, superseding its former full-BP epoch3 gate.

Published50692 new rows across23 boundaries, normalized and validated for graph,
paths/nested sources, artifact isolation and result flow. Publication preserved
all active claim tokens, verified readback, and left no administrative lock.
Watchdog control root is enrolled in its configuration with a10800-second
checkpoint allowance; the existing watchdog worker was reloaded. Recovery
contract enrollment occurs after the first complete production checkpoint.

Evidence root:`logs/repairs/dfm-concat-sqrt-20261127`, especially
`preflight.json`, `matched-config.json`, `data-preflight.json`, `published.json`,
`cpu-tests.log`, `export-tests.log`, and later `qualification/` receipts.
Preparation/publication scripts:`scripts/prepare_concat_experiment.py` and
`scripts/publish_concat_experiment.py`. The two are operator scripts, not
idempotent reimports of an already-published plan.


## Explicit user pause before100K (2026-11-27)

User subsequently requested suspension of the current DFM trainer at99900.
An explicit root hold was installed and99900 submitted to its live cooperative
queue while the log showed99720. The100K/concat handoff is now intentionally
blocked until user resume; do not remove this hold to advance the experiment
queue. A scoped controller waits for exact99900 readiness and a complete disk
checkpoint, then offloads while retaining the hold. Receipts:
`logs/repairs/dfm-user-pause-99900-20261127/status.json` and `pause.log`.
Arming alone is not evidence of completed suspension/offload.

Follow-up: exact99900 regular checkpoint completeness and matching CUDA
offloaded receipt are verified. Status is `offloaded_user_hold`; the explicit
hold remains in place and the queued100K evaluation/concat handoff is blocked.


The user subsequently authorized resume as soon as GPUs are free. This
supersedes the wait-for-user-resume requirement above. A detached scoped watcher
(`logs/repairs/dfm-user-pause-99900-20261127/resume_when_free.py`) is verified live:
it retains the99900 hold while other GPU processes exist, then checks all eight
GPUs twice for zero utilization, <=128MiB used and no compute processes. It
removes only that exact owned hold and asks the existing supervisor to restore;
the supervisor independently rechecks occupancy. No five-minute idle delay.
`resume-status.json` distinguishes waiting, restore requested and actual resume.
At arming, all GPUs held approximately86GiB of another workload; training had
not yet resumed. The100K eval/concat handoff continues after this resume.

Follow-up verification: the99900 watcher recorded a matching memory-resume
acknowledgement; DFM progressed to100000, saved its regular checkpoint and
offloaded for the scheduled100K eval block. The explicit99900 user hold is
released. Scheduler health reports evaluation without errors; concat remains
queued after that block.
