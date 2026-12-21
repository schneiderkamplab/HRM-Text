---
type: Experiment
title: H3L5 square-root invocation LR ablations
description: Fresh cross-attention B comparisons of square-root automatic LR scaling with and without BP warmup.
tags: [training, learning-rate, recurrence, cross-attention]
status: draft
confidence: high
last_updated: 2026-12-08
---
# H3L5 square-root invocation LR ablations

User requested fresh B H3/L5 cross-attention runs with `lr_auto=true` and
`lr_auto_scaling=sqrt` on both nodes. Mimir retains BP2→18 warmup ending at
50K; DFM starts BP18 immediately (`bp_min_steps=bp_max_steps=18`,
`bp_warmup_ratio=0`). Both retain LR warmup5000, base LR3e-4, batch262144,
GAS1, target-head-only BF16, FP32 optimizer/EMA, three DFM15-daen epochs,
and its original 65,536-token tokenizer. These are fresh seeded runs, not
changes to a live optimizer or checkpoint continuation.

`models/module_learning_rates.py` now supports `inverse` (unchanged default)
and `sqrt`. Counts remain differentiable H/L invocations. At full BP18 the
sqrt rates are H=3e-4/sqrt(3)=1.73205e-4 and
L=3e-4/sqrt(15)=7.74597e-5; embeddings/head remain3e-4 before LR warmup.
Explicit per-module overrides still win. The policy participates in the
rate-cache key. Default/inverse serialization is omitted from recovery config
identity so existing default-run recovery contracts remain compatible;
nondefault sqrt remains part of the identity. LR/recovery tests:77 passed.

This supersedes the earlier **not scheduled** proposal in
[module learning rates](module-learning-rates.md). Preparation roots are
`logs/repairs/dfm-cross-sqrt-fullbp-20261126` on DFM and
`logs/repairs/mimir-cross-sqrt-20261126` on Mimir. Each contains isolated
training code, resolved config, serving/export wrappers, and preflight receipts.
Publication completed on both nodes:50,692 rows /23 boundaries per arm,
with zero path, artifact-isolation or artifact-flow errors. Existing DFM cross
was checkpointed at155330 and Mimir residual at57890, with full DCP tensor
CRC and optimizer/EMA verification before managed shutdown. Their continuation
rows are pending behind the new final GPU evaluation blocks. Both scheduler
runners have restarted. Mimir was verified past1600 updates with1500-step
checkpoint complete; DFM was verified past120 updates with BP18 from the first update, about1.83
updates/s after compilation, and175778MiB peak allocated in the initial logs.
Both have8 live ranks. The DFM first500-step checkpoint check remains pending. Native/HF parity and preserved
DA/EN tokenizer roundtrip are checked before any handoff. Candidate eval plans
have isolated artifacts and are checked for reader/writer agreement; an initial
relative/absolute replacement duplicated directory prefixes, caught by artifact
flow validation before publication.

Qualification:77 local LR/recovery tests and5 native/HF parity/tokenizer tests
on each node passed. Mimir uses an isolated, dereferenced copy of the qualified
Mimir2 Transformers/vLLM serving overlay; its base Python packages are unchanged.
The isolated export wrapper selects the snapshot conversion module. Testing
from repository CWD initially selected Mimir’s older converter; explicit snapshot
import precedence passed. Host recovery/enrollment helpers on Mimir were updated
to support multi-epoch contracts. Initial enrollment still pins the current
epoch only; the operator explicitly verifies and extends each new contract
with all three epoch identities after the first complete checkpoint.

Existing cross-Sandwich stays behind the original DFM cross run. Transformer48
remains explicitly paused. These operations do not change either live run’s LR
policy; the new experiments start from scratch. No CUDA fault test was run.

Post-publication readback caught overlapping string replacement at500K:
`step_50000` was reapplied inside its replacement `step_500000`, yielding
`step_5000000` and an empty550K dependency gate. Pending500K rows and the550K
gate were repaired while preserving active claims. Preparation now substitutes
all keys in one pass and asserts >1000 GPU/wait/export predecessors for each
boundary; a regression test covers overlapping names. Repair validation checks
all23 successive train boundaries against their exact preceding GPU blocks.
Mimir recovery tests:36 passed after host helper update.

Operational receipts are `publication.json`, `sequence-repair.json`,
`final-audit.json`, and `progress-verified.json` under each preparation root.
The final repaired plan snapshot is `additions.final.tsv`; the original
`additions.tsv` is historical pre-repair evidence and must not be reimported.
OKF validation still reports the two pre-existing oversized concepts
(request-shared-eval-scheduler and xxl-wide-fast), with no new page errors.

## DFM first-checkpoint failure and qualified fix

The initial positive training-progress report above is superseded for that
launch: it reached500 updates but failed before writing any checkpoint payload.
NCCL diagnostics conclusively identify CUDA out-of-memory during lazy P2P
buffer allocation in DCP's `gather_object`, on ranks0/2. Rank2 had660081152
bytes allocated but189523820544 bytes reserved by PyTorch. This establishes
the cause for **this** failure; earlier generic NCCL failures lacked this proof.
Receipts: `first-checkpoint-failure.json`, per-rank JSONL/NCCL logs and flight
recorder dumps in the DFM preparation root. No resumable500-step checkpoint
existed, so the fresh arm must replay from update0. Existing original-run
checkpoint155330 remains preserved and unchanged.

`save_train_checkpoint` now synchronizes and releases unused CUDA cache before
checkpoint collectives, with a separate diagnostic phase. It does not alter
per-update arithmetic or BP. A dedicated eight-GPU full-size BP18 replay,
W&B disabled, saved at5 and continued through6 updates. All eight metadata
receipts completed; model/optimizer/EMA tensor CRC verification passed.
Reserved memory after release was716MiB per rank. See
`cache-qualification-verified.json` and `cache-qualification.log`. Production
was restarted through the existing scheduler after resetting the failed new-arm
rows and archiving the empty failed DCP directory; no old experiment was reset.
The patched production restart's first checkpoint remains to be observed.

Initial recovery enrollment now pins all configured epochs when creating a new
multi-epoch contract. A test changes a future epoch file and verifies rejection.
Existing contracts are not silently refreshed. Mimir's already verified
three-epoch contract remains intact; its active trainer was not patched or
interrupted by the DFM checkpoint fix.

After the fix,41 recovery/checkpoint tests passed (including automatic
three-epoch contract creation and cache release before collectives). DFM
production relaunch uses the same run ID and seed, so its discarded first500
updates are replayed; W&B may discard duplicate step entries until it passes500.
No completed evaluation or old-run checkpoint was overwritten.

Historical queue timing (superseded by the second-priority change below on
2026-11-26): cross-Sandwich was third on DFM,
after the new sqrt/fullBP three-epoch run and the original inverse-LR cross
continuation from155330. About2.123M updates precede it; at1.85updates/s this
is13.3 days of training alone (around10 December), excluding all GPU evaluation
intervals. This is a lower-bound estimate, not a reserved start date. The user
was informed that prioritizing the new sqrt arm postpones cross-Sandwich.

### Verified production result

The pending post-fix checkpoint observation above is now superseded: DFM
saved500 successfully on all8 ranks and progressed through565 updates.
Recovery enrollment verified the real payload and automatically pinned all3
epochs. No errors occurred in the new launch’s checkpoint diagnostics. See
`production-cache-fix-verified.json` and `recovery-enrollment.json`.
Mimir was healthy at6440 with its6000 checkpoint complete, BP4, about4.07
updates/s; DFM was about1.8–1.9updates/s at full BP18 (with temporary timing
impact around saves). Both have enabled recovery and120-second healthy policy
settings. Old runs remain pending at the documented preserved checkpoints.

## Cross-Sandwich promoted to second priority (2026-11-26)

At the user's explicit request, the verified DFM order is now:
current sqrt/full-BP18 cross run → delayed cross-Sandwich → original cross
continuation from155330. This supersedes the third-position placement and
13-day training-only estimate above. Cross-Sandwich waits in terminal mode
on the current sqrt run's1047 final GPU/wait/export rows; the original cross
continuation now waits on cross-Sandwich's1047 final epoch1 GPU/wait/export
rows. CPU publication does not gate either transition. Only these two pending
entry definitions changed; the current trainer's definition and claim token
were preserved. Full normalized graph/artifact-isolation validation and atomic
readback passed. Receipt: `logs/repairs/sandwich-second-priority-20261126/verified.json`.
The remaining training ahead of cross-Sandwich is roughly7 days at1.85updates/s,
plus evaluation time; its mandatory first-launch GPU qualification remains.

### Sustained progress check (2026-11-26, later status request)

DFM verified at28335 updates,28000 checkpoint complete, eight active ranks,
about1.84updates/s at BP18. The checkpoint cache-release fix has therefore
survived repeated production saves through28K. Mimir verified at47550 updates,
47500 checkpoint complete, about1.79updates/s near the end of BP warmup.
Both scheduler probes report training, no wait, scheduler alive and recovery
enrolled; GPU utilization99–100% on all devices. Cross-Sandwich's second-priority
gate was read back unchanged. These are throughput/progress observations, not
quality results; the sqrt arms' first50K evaluations have not started yet.

### Mimir 50.5K failure and recovery (2026-11-26, 22:11 UTC incident)

The earlier healthy status is superseded by a later Mimir checkpoint failure:
50K was saved, its evaluation window ended, training resumed, and the50.5K
save failed in DCP scatter_object_list. Rank0 NCCL diagnostics explicitly
reported CUDA OOM in ncclCuMemAlloc. The active Mimir code had not received
DFM's checkpoint cache-release fix. Applied that already-qualified fix to
Mimir's isolated pretrain snapshot, updated its source manifest, and submitted
`mimir50500cache20261126` to the existing recovery supervisor. It verified and
pinned regular step50000, rolled back500 updates, and restarted under the same
100K scheduler claim. Eight live ranks and advancing updates50010+ verified;
the first post-recovery checkpoint remains pending. DFM continued normally
through37380 with37000 saved.

All51 failed Mimir50K inference rows match the evaluation-deadline repair
manifest (11 DFM,33 EuroEval,7 standard); these were deadline deferrals, not
51 independently diagnosed inference crashes. The manifest contains54 rows
including other work, and is committed at
`/var/tmp/hrm-weekend-watchdog/deadlines/deadlineee7c5d0d56947a01ec748f6a/repair.json`.
Aggregation is incomplete; no complete50K aggregate score is claimed. Recovery
receipts and the saved pre-patch source are under
`logs/repairs/mimir-50500-cache-recovery-20261126/` on Mimir.

### 2026-11-27 status and evaluation-window repair

DFM progressed through81785 with81500 saved, about1.84updates/s. Mimir saved
100K and entered active100K evaluation; the checkpoint cache fix thus survived
the post-recovery continuation. Both50K aggregate reports remain incomplete:
DFM has230 deadline-deferred inference rows and Mimir51, all matched against
their committed watchdog repair manifests.

Mimir's watchdog probe initially failed because9039 cloned evaluation rows
inherited an obsolete `evaluation_window`, targeting100K under a nonexistent
control root ending `-3epochs_dfm11/control`. This was a preparation defect,
not a fault in GPU inference or a new recovery-control directory. Removed the
inherited assignments after validating the complete normalized candidate graph.
9024 unclaimed definitions were repaired atomically;15 rows claimed during
validation were left untouched until completion. A claim-safe cleanup worker
removes the same field as those claims finish. The probe and supervised health
returned to `evaluation` with no error; completed inference rows increased
from9 to195 while repairs ran. Original pause timestamps/deadlines remain.
Receipts on Mimir: `logs/repairs/mimir-window-metadata-20261127/`.
Fresh sqrt-plan preparation now strips inherited `evaluation_window` metadata;
DFM's existing sqrt plan was checked and has none. Status helper now includes
regular checkpoint sidecars as well as ephemeral ones, so a regular boundary
checkpoint is not incorrectly reported as step0 after ephemeral retention.

The remaining15 claimed-row cleanups subsequently completed with no live-token
edits (`drain-progress.json`:remaining0). All9039 stale assignments are removed;
Mimir watchdog health is restored while inference continues.


## Evaluation deadline extension and missing-job replay (2026-11-27)

The user authorized additional H3/L5 evaluation time and prioritized missing
inference. The previous one-hour allowance is superseded for H3/L5 control
roots by `pause_seconds_by_control_root: 10800`; other runs retain their
existing default. The 15-minute cleanup reserve and original pause timestamps
are retained. Both watchdog workers were restarted through their existing
supervisors; trainers and schedulers remained running. Local policy/window
tests passed (37); Mimir policy/window tests passed (34).

Mimir had already resumed after 100K when replay publication was prepared.
Its 51 missing 50K and 18 missing 100K jobs therefore belong to the next 150K
window. DFM's 230 missing 50K jobs belong to its 100K window. Replays precede
the new checkpoint evaluation head. The following training gate depends only
on GPU inference/export/wait work in terminal mode; CPU publication remains
independent. Mimir permits three checkpoint identities in a pause to include
both repairs and 150K (bounded at three hours per checkpoint).

Reopening old failed rows creates cycles through already-dispatched training
boundaries. Use explicit replay IDs instead, preserve historical deadline
failures, and reconnect unfinished publication dependencies to the replays.
The full candidate graph must pass normalization and artifact isolation before
an atomic, claim-preserving publication. Replays retain the same verified
checkpoint/export identity and result paths to preserve available caches.
Receipts, policy backups, validation logs, and installation scripts live in
`logs/repairs/h3l5-eval-replay-20261127` on each node. Queue admission is not
proof of completed evaluation; verify actual inference progress at handoff.

Publication and readback completed on both nodes: all 230 DFM and 69 Mimir
replays are pending behind their intended live training boundary, with
priority ahead of new-checkpoint evaluation. Full graph/artifact validation
passed; administrative locks are clear. Watchdogs report healthy training,
with all eight ranks live on each node. Verification observed DFM update
86,940 and Mimir 100,830; latest disk checkpoints were 86,500 and 100,500.


### User-directed early handoff at the next 1K boundary (2026-11-27)

The user superseded the next-regular-boundary replay timing: suspend both
trainings at the next multiple of 1K, finish missing evaluations, then resume.
Requests were submitted at DFM87,610 and Mimir101,515, targeting exactly88,000
and102,000. An explicit owned hold protected each early suspension during
scheduler reconciliation. Full normalized candidate graphs passed validation.
The journaled recovery engine drained only scheduler-owned clients, preserved
the trainers, and retained the active training claim token while changing its
boundary under the runner lifetime lock. Fresh continuation rows target the
original100K/150K boundaries and depend on the repair inference in terminal
mode; the full training schedules and future evaluations remain intact.
Replay window identities now name88K/102K, superseding100K/150K above.
Receipts and scripts: `logs/repairs/h3l5-early-eval-20261127` on both nodes.
Do not reuse the earlier replay verification script's old window expectations.

Both requested boundaries were reached exactly and offloaded successfully;
no trainer restart was needed. Live inference progress was verified on both
nodes (DFM24,527 successful requests/46 completed replay jobs; Mimir10,286
requests/11 completed replay jobs at the observation). No replay failures or
watchdog errors were present then. Resume remains scheduler-owned, pending
GPU replay completion; this is not yet evidence of completed evaluations or
resumed training. A detached read-only observer writes `status.json` every30s
and `completion.json` after the matching in-memory resume acknowledgement,
including whether every replay succeeded. It performs no GPU actions.


Follow-up verification on2026-11-27 supersedes the pending-completion status:
all230 DFM and69 Mimir replay jobs finished successfully. Both trainers have
matching in-memory resume acknowledgements and eight live ranks; observed
updates90,955/103,510 and disk checkpoints90,500/103,500 respectively. The
50K publication on both nodes and100K publication on Mimir have completed
all listed exports, merges, nine averages, and the report. Both watchdogs
report training with no error and no administrative lock.


### Verified 50K comparison against epoch-one configurations (2026-11-27)

Read-only extraction of the exact atomic `headline_avg_semantic_v1` history
rows establishes the four completed H3L5 arms at50K (scores×100): sqrt-cross
with BP warmup27.8577; sqrt-cross full BP from step1 24.9621; inverse-cross
with BP warmup23.0203; inverse-residual with BP warmup21.2290. All have
matching section counts: Danish17, English15, math/code4, MC9, Gen5, math2,
code4 and FlexOlmo extras3. The sqrt warmup arm leads inverse-cross by4.84
points and sqrt full-BP by2.90; this is single-run evidence, not significance.

Ranking the12 completed alternative epoch-one configurations by that same
aggregate yields B H2L3 full-BP residual (`lr_auto=false`)42.5258, B H2L3
cross-attention/inverse LR/BP warmup42.3180, and Transformer48 PrefixLM40.4820.
Their endpoint is393997 updates, versus50000/0.131661 DFM15-daen epochs for
the H3L5 arms. The older runs use DFM11 and the larger tokenizer; this is a
quality reference, not a matched-data/training-budget architectural comparison.

**Reporting pitfall:** an average job's W&B summary snapshot may retain values
from other checkpoints and namespaces, including `.last` values. Even a
50-language epoch-one publisher can contain350K or150K headline averages.
Use the originating semantic publisher's atomic history row and assert its
step/epoch, rather than trusting the enclosing job tag or summary snapshot.
This also distinguishes DFM sqrt full-BP semantic24.9621 from strict v3
25.0240. Evidence and all section scores:
`logs/analysis/h3l5-comparison-20261127/{verified-history.json,mimir-verified-history.json,selected.json,comparison.csv}`.


100K atomic semantic-history follow-up (2026-11-27): completed H3L5 arms are
inverse-cross/BP-warmup and sqrt-cross/BP-warmup. In column order overall,
Danish, English, math/code, Standard, DFM, EuroEval (×100), inverse scores
26.67/35.03/42.72/20.94/36.87/31.71/34.43 and sqrt scores
36.53/43.08/52.37/38.38/46.87/38.86/46.10. Section/suite counts match the50K
comparison. Residual and sqrt-full-BP100K averages are still pending; no100K
scores are claimed for those arms. Verified originating W&B history runs:
DFM `run-20261126_000055-B-dfm15-daen-cross-H3L5-BP18-lrauto-bpwarmup-3epochs`
and Mimir `run-20261127_065157-B-dfm15-daen-cross-H3L5-BP18-lrauto-sqrt-bpwarmup-3epochs`.


### Unique parameter counts, da-en65536 vocabulary (2026-11-27)

Native meta-device instantiation of the saved configuration and independent
HF safetensors header inspection agree: cross-attention311,427,072 trainable
parameters; residual addition300,941,312. Embeddings and untied LM head each
67,108,864. H and L each contain six shared transformer blocks totaling
83,361,792 per stack (31,457,280 gated self-attention;51,904,512 MLP).
Cross-injection adds5,242,880 per stack,10,485,760 total. The1024-element
`zL_init` is a persistent buffer, not a trainable parameter. Recurrence/LR
scaling/BP warmup do not multiply unique weights. Evidence:
`logs/analysis/h3l5-comparison-20261127/parameter-counts.json`.


Concatenation sizing estimate (2026-11-27; not implemented): retain65536
vocabulary and1024-wide recurrent states; concatenate features to2048, retain
current gated attention, and project attention output2048→1024. Replacing
only the once-per-stack injection module costs18,874,368 parameters per
injection, giving338,690,048 total. Applying such widened attention in all12
blocks, with original1024/2816 MLPs, gives464,519,168. Widening both complete
six-block stacks to2048/5632, with1024 embeddings/head and a2048→1024 state
projection per stack, gives805,306,368. These are distinct architectures;
feature concatenation does not double sequence length. Counts assume biases
and learned normalization remain absent, as in the current model.


## Mimir release name and third-epoch cooldown (2026-11-27)

The user names Mimir's current sqrt-LR/BP-warmup cross-attention model
**DFM-Mimir-v1.5-Micro**. This supersedes the constant-base-LR-through-three-epochs
policy for this arm only. Its existing W&B run ID, checkpoint directory and
artifact namespaces are retained for continuity; the display/release name changes.
The Concat arm still follows completion of all three epochs: the cancelled
request to stop the current run at150K is not reinstated.

The scheduler now has a one-time verified offload/disk handoff after the150K
GPU evaluation block, on the pending200K training row, resuming the regular
150K checkpoint with model/optimizer/EMA/data position preserved. Twenty pending
training rows carry the new launch overrides; the already-running process is
unchanged until that handoff. Base LR remains3e-4 through the first two epochs,
then cosine-decays to1e-5 in the third, retaining `lr_auto=true` and sqrt module
scaling. Exact production-sampler counting gives379995,379986,379982 updates,
so decay starts at759981 and ends at1139963. The former1139289 displayed total
is the metadata token-division estimate, not the exact exhausted-epoch count;
training remains epoch-driven and the existing epoch-3 finalizer binds evaluations
to the actual final checkpoint.

Receipts and reproducible preparation are under
`logs/repairs/mimir-micro-cosine-20261127` on Mimir (count receipts mirrored onDFM).
Validation covered the complete215267-row normalized scheduler graph/artifact
isolation, changed-row path preflight, frozen trainer configuration resolution,
and cosine endpoints. Existing active claim tokens and dependency gates were
preserved. The cooldown is **scheduled, not yet active** in the current process.

All46264 remaining pending evaluation/publication rows were also relabeled to
DFM-Mimir-v1.5-Micro, preventing future W&B publishers from restoring the old
display name. Readback found zero pending old labels, no administrative lock,
and the original trainer progressing at133030. The resolved next-launch diff
is exactly run_name and the three cosine settings; all other fields match.


Follow-up verification on2026-11-27: the150K scheduler handoff completed.
Mimir's live checkpoint `all_config.yaml` now records run_name
DFM-Mimir-v1.5-Micro, resume tag step_150000, cosine boundaries759981–1139963,
min ratio1/30 and sqrt scaling. This supersedes the scheduled/not-yet-active
configuration status above (the decay itself still begins only in epoch3).
Training was advancing at190755 with checkpoint190500 and enabled recovery.


At200K on2026-11-28, Micro's completed semantic-v1 aggregate is43.40 overall,
51.67 Danish,58.98 English,35.37 math/code,55.01 standard,47.89 DFM and50.26
EuroEval. Overall rose from41.04 at150K, while math/code fell from41.96 to35.37.
It exceeds the previously selected best epoch1 overall42.53 by0.88 points;
this is not a compute/data-matched comparison. Verified history-row sources and
matching task counts are recorded in `logs/analysis/model-comparison-20261128/comparison.json`.


Comparison with released v1.8-Mini epoch3 (2026-11-28): verified the actual
semantic-v1 history row at1538766, not an inherited W&B summary. Mini scores
45.44 overall,50.99 Danish,55.17 English,42.09 math/code,56.75 standard,50.06
DFM and47.06 EuroEval. Micro at200K scores43.40 overall,2.03 points behind;
it leads Danish(+0.68), English(+3.81) and EuroEval(+3.20), while math/code
trails by6.72. Matching semantic task counts; different training exposure and
data. Receipt: `logs/analysis/model-comparison-20261128/micro-vs-mini-epoch3.json`.


Released full v1.8 comparison audit (2026-11-28): the inherited W&B summary
labels semantic-v1 headline results as step3800000 (overall69.90, Danish71.19,
English77.58, math/code75.78), but its suite aggregates are labeled3768319.
Do not present those suite results as3.8M checkpoint results. Actual3.8M
history-row verification remains unavailable locally; headline numbers are
summary-reported only. Evidence: `logs/analysis/model-comparison-20261128/v18-summary-checkpoint-mismatch.json`.


2026-11-28 follow-up: completed Micro250K semantic-v1 history row gives
44.35 overall,52.59 Danish,55.64 English,38.25 math/code,57.21 standard,
48.75 DFM,47.34 EuroEval. Source on Mimir: `wandb/run-20261128_093828-B-dfm15-daen-cross-H3L5-BP18-lrauto-sqrt-bpwarmup-3epochs`.
Overall improves0.95 points versus200K; English and EuroEval decline.


2026-11-28 workspace visibility: added released v1.8-Mini run
`B-dfm15-gemma4-epoch1` to the additive selection in W&B workspace
`mkrhf1q0gcj`, preserving all other settings and verifying exact remote
readback. Despite its historical epoch1 name, the run includes epoch3
(step1538766). Backups: `logs/diagnostics/mini-epoch3-workspace-20261128/`.


2026-11-28 Micro300K semantic-v1 atomic history verified on Mimir in
`wandb/run-20261128_181608-B-dfm15-daen-cross-H3L5-BP18-lrauto-sqrt-bpwarmup-3epochs`:
overall44.71,Danish52.59,English58.31,math/code45.57,standard58.81,
DFM45.30,EuroEval50.74. Both axes300K, unchanged counts17/15/4 and8/30/18.
Versus250K: overall+0.35,math/code+7.32,DFM-3.45; mixed improvement.


2026-11-28 same-step comparison: released Mini training run at300K scores
34.96 overall,49.78 Danish,50.79 English,23.82 math/code,46.15 standard,
42.77 DFM,41.72 EuroEval. Verified atomic semantic-v1 history, both axes300K,
matching counts, in `wandb/run-20261104_081548-B-dfm15-gemma4-epoch1`;
receipt `logs/analysis/model-comparison-20261128/mini-300k-verified.json`.
Micro300K leads overall by9.74 points; same steps do not match compute,
tokenization or dataset exposure (Micro0.790epoch versus Mini0.585epoch).

## Micro checkpoint inventory on 2026-12-08

The original Mimir run, its DFM continuation and its return to Mimir each recorded a regular save interval of 50,000 steps and an ephemeral interval of 500. The trainer removes stale ephemeral saves. Of the 113 positive multiples of 10,000 through the final step 1,139,963, 23 had native checkpoint directories containing DCP metadata and eight rank shards. The inventory checked filenames and shard counts. It did not hash payloads.

| Filesystem | Native root relative to HRM-Text | Located steps on the 10K grid | Exact epoch |
|---|---|---|---|
| Mimir | `checkpoints/hrm/B-dfm15-daen-cross-H3L5-BP18-lrauto-sqrt-bpwarmup-3epochs` | 50K through 450K every 50K, plus 460K | 379,995 |
| DFM | Same relative root | 500K through 1M every 50K | 759,981 |
| Mimir | `checkpoints/hrm/micro-mimir-return-20261204` | 1.05M and 1.10M | 1,139,963 |

Under `exports/B-dfm15-daen-cross-H3L5-BP18-lrauto-sqrt-bpwarmup-3epochs` the two filesystems together held safetensors for all 22 regular 50K steps. The additional 460K training checkpoint had no matching HF weights in these export roots. See the [migration and return history](../training-continuity-recovery-nov2026.md#micro-return-from-dfm-to-mimir--december4).

The public Hub repository is `danish-foundation-models/DFM-Mimir-v1.5-Micro`. Main commit `9f9cb2f3564f805808b37ef893aafa410752ea00` contains the card and inference configuration. On 2026-12-08 the Hub rejected the final weights with HTTP 403 because the organization exceeded its public storage allocation. The release priorities are the final EMA on main and the exact epoch-3 native state on training-state before the historical series. The same quota error stopped both full-size v1 and v1.5 backfills.

The interim public [schneiderkamplab Micro release](https://huggingface.co/schneiderkamplab/DFM-Mimir-v1.5-Micro) went live on 2026-12-08. Main, checkpoints and step-1139963 resolve to commit `1bc7c68ee2470be0070749371ba8b5763b55a58a`. The training-state branch and resume-step-1139963 tag resolve to `0146184e4e330ad8e0e40eaafb4a89a50ba9d274`. Both payloads passed local-to-Hub large-file SHA-256 verification. The lab organization is a separate destination from the original DFM publication.

The lab archive backfill covers 22 regular 50K checkpoints and all three exact epochs in both EMA and native formats. The regular branches are `checkpoints` and `training-state`. Independent epoch branches `checkpoints-epochs` and `training-state-epochs` carry the earlier epoch snapshots. Epochs 1 and 2 were converted on DFM with the run's pinned `logs/repairs/micro-dfm-migration-20261130/export-python`, using a local tokenizer path in a temporary epoch-1 metadata view. Source-native metadata is preserved for publication. The per-tag receipts are under `logs/releases/micro-lab-series/`; `verified.json` is written only after checking all 50 tags and confirming both branch tips match the final snapshots.

At 11:15 CET on December 8 the archive audit verified all 25 inference and 25 native tags, the original main release commit, and exact file-tree equality between each regular branch tip and its final epoch tag. The native branch needed its original final-epoch Git attributes restored for exact equality. Immediately afterward both final Micro uploads to the DFM organization still received HTTP 403 for exceeded public storage.

At 15:13 CET on December 8 the DFM public storage check succeeded for both final artifacts, superseding the earlier 403. The [DFM final inference tag](https://huggingface.co/danish-foundation-models/DFM-Mimir-v1.5-Micro/tree/step-1139963) resolves to `12493f85866fe472ebd79a3f844b8256c1a7f7d1` and the [DFM final native tag](https://huggingface.co/danish-foundation-models/DFM-Mimir-v1.5-Micro/tree/resume-step-1139963) to `fe5a45c66f1b450125cd72fef44a695f88259b44`. The DFM 50K and epoch backfill uses local sources and commit-pinned copies from the verified lab archive for checkpoints formerly accessed through Mimir SSH. Its per-tag receipts and final audit are under `logs/releases/micro-dfm-series/`.

The DFM archive subsequently passed its public Hub audit on December 8. All 50 tags resolved, comprising 22 regular 50K steps and three exact epochs in both formats. The inference and native branch tips matched their respective final-epoch tag trees, and the original DFM final inference commit remained on main. The remote tag-to-commit manifest is `logs/releases/micro-dfm-series/verified.json`.
