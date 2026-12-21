---
type: Runbook
title: ULT 50K to 150K continuations
description: B200 handoffs, checkpoint provenance, training cache extension and conditional selection for the longer ULT runs.
tags: [sandwich, looping, training]
status: draft
last_updated: 2026-12-21
confidence: high
---
# ULT 50K to 150K continuations

The existing [50K campaign](sandwich-looped-model.md) retains its order.
On December 20 five independent SQLite plans were staged, with one
conditional slot. These are continuations to a cumulative 150,000 steps
each, adding 100,000 updates at constant 0.0003. The checkpoint restores
AdamATan2, EMA and step. Keep causal target-only training, 262,144 tokens
per update, 8 virtual packs, validation every 10K, persistent saves at
100K and 150K and ephemeral saves every 500 steps. The original run ID
is retained, with a separate output directory under checkpoints/ult150.

## Consolidation on B200-2641, December 21

This supersedes all previous port assignments and the individual-node
handoff commands below. The eight B200s on j-12501116-job-0 each run
one single-rank SQLite plan. Each update still has eight virtual packs.
The migration used the last complete ephemeral checkpoint per run.

| GPU | Restored at migration | Subsequent queue in order |
|---|---|---|
| 0 | C6 11,500 | |
| 1 | C5 10,500 | |
| 2 | A11 40,000 | A3, T12 64,000 to 150K, C2 to 150K |
| 3 | A16 38,500 | A10 47,000 to 50K, C1, A1 to 150K |
| 4 | A12 35,000 | C4 to 150K |
| 5 | A14 22,500 | A4, T24 to 150K |
| 6 | C3 21,000 | A0 to 150K |
| 7 | A19 11,500 | A5, then conditional promotion after all 28 reports |

On port 2641 use /work/mimir/s24-a0 and the hrm environment.
Run `python logs/training/ult2641/status.py` for current steps, job
states, recent mean step time and GPU utilization. Each plan directory
logs/scheduler/ult2641-gpuN has runner.log, database.json, plan.tsv and
state.backup.sqlite. Live state is in /var/tmp/ult2641-gpuN/jobs.sqlite.
Control roots are logs/training/ult2641/ARM/control, using padded arm IDs.
Use an individual plan's scheduler stop for future launches and its
cooperative control for in-flight suspension. The old ult150/hold
applies to the conditional handoff only. Never relaunch the historical
per-port runners. Inspect current state and checkpoint tags before recovery.

The [plan builder](../../../logs/training/ult2641/plan.py) checks checkpoint
metadata, optimizer and EMA keys, and candidate artifact isolation. The
[RTX transfer](../../../logs/training/ult2641/transfer.py) hashes 64 MiB
chunks and checks full files before admitting the two RTX jobs.
[Pack replay](../../../logs/training/ult2641/parity.py) matched all eight
input, target and position streams immediately after rows 37,337,572
for A10 and 50,842,103 for T12. Original metrics beyond recovery points
are archived separately. Use the new training YAML to locate live metrics.
All 18 fixed jobs passed the combined audit. The first 25 replayed updates
per active arm matched prior batch positions and learning rates. Mean
absolute loss differences were below 0.00008 for each of the eight arms.
The conditional handoff is logs/training/ult150/conditional2641.py on
the target with heartbeat 2641.json. It checks GPU 7 independently.

The [selector](../../../logs/training/ult2641/eval/select2641.py) on 2641 reads
the 28 [ULT20](ult-rtx-evaluations.md) reports. It verifies all 20 scores
and their arithmetic mean, excludes the six fixed arms including C2 and selects the
highest Overall, breaking exact ties by arm key. Selection status lives
in logs/training/ult150/selection-status.json. Missing reports hold only
the seventh slot. These benchmarks are used for selection, so report the
winner's results as exploratory. No additional architectures or seeds
are scheduled here.

## Data and checkpoint checks

Do not extend the earlier bounded cache in place. The
[builder](../../../logs/training/ult150/cache.py) retains the first
39,834,449 rows unchanged and takes the remaining rows through parent
index 120,999,999 in order, excluding 20,158 occurrences of held-out
response offsets. This preserves the 300K validation split under the
original offset criterion. The 120,979,842 retained rows cover 150K.
The [sampler replay](../../../logs/training/ult150/parity.py) reached
row cursors 39,721,108, 79,443,959 and 119,166,832 at 50K, 100K and
150K. It hashes inputs, labels and positions for eight packs at each
cursor and the cache seam. The [assembler](../../../logs/training/ult150/assemble.py)
checks both length arrays, 40 prefix hashes and 82 additional chunks.
Only [successful parity](../../../logs/training/ult150/check-cache.sh)
creates parity.ok. The initial transfer and assembly are asynchronous.
DFM files live in /var/tmp/ult150 and the Mimir cache is under
/work/mimir/s24-a0/logs/training/ult150/train.

The [checkpoint transfer](../../../logs/training/ult150/sendck.sh)
verified the full T12 and T24 directories by SHA-256. A10 uses the same
procedure once complete. The [generator](../../../logs/training/ult150/continuation.py)
checks DCP model and optimizer metadata including EMA, the exact 400,000
microbatch position and LR at resume and later steps. Actual GPU restore
occurs when the scheduler launches each continuation.

## Historical operations before the December 21 migration

On Mimir, from /work/mimir/s24-a0, run
`python logs/training/ult150/status.py`. Check logs/training/ult150
for per-port heartbeat JSON and logs, assemble.log, check-cache.log and
winner.json. On DFM check cache.log, send.log and selector.log in the
corresponding directory. The [handoff](../../../logs/training/ult150/handoff.py)
waits for the local prior queue to finish, verified cache, source state,
no hold, no scheduler stop or admin lock, and a free GPU. It executes
the SQLite evaluation scheduler under logs/scheduler/ult150-ARM using
lowercase padded keys. After the starting event, use runner.log and
the local /var/tmp/ult150-ARM/jobs.sqlite rather than the heartbeat.

A shared logs/training/ult150/hold prevents new launches. Do not clear
explicit holds. If a node is replaced, reconcile the local databases,
checkpoint state, worker identity and live owners first. Only rearm a
still-pending plan on its assigned host using
`bash logs/training/ult150/start.sh PORT`. Never rerun an already
started 150K plan from its original 50K input without checking recovery.

## Seventh B200 on December 20

Minimir1'''''' (job 12523524) is port 2734 via Minimir1'' on 2020.
Use `ssh -J ucloud@ssh.cloud.sdu.dk:2020 -p 2734 ucloud@ssh.cloud.sdu.dk`.
The scheduler plan s24-minimir1-six in /work/mimir/s24-a0 owns A16 then
A5. The [assignment audit](../../../logs/training/ult-20261220-2734/audit.py)
records all 28 arms immediately before launch. This supersedes the
prior placement of A16 on 2020 and A5 on 2576. The C4 handoff on 2576
now follows A3. The A0 handoff on 2020 still follows C1. Neither copies
the old job list. They observe their live local queues. There is no
additional 150K slot on 2734. The extended training cache has passed
all 82 new chunk checks and pack parity.

## GPU and port names, 2026-12-20

Use the GPU model followed by a hyphen and the external SSH port in
reports. B200-2882 (job 12523536) is accessible via B200-2020.
The two RTX workers are RTX PRO 6000-6387 and RTX PRO 6000-6029.
Historical nicknames and scheduler paths remain valid as provenance.

B200-2882 runs A11 then C1 in s24-b200-2882. This supersedes those
assignments on B200-2678 and B200-2020. Their existing handoffs now
follow C3 and A19 respectively. The [queue audit](../../../logs/training/ult-20261220-2882/audit.py)
records the assignments before A11 launch. No new 150K slot was added.

## All GPUs training, December 20 at 22:37 CET

Supersedes T12 after C5 on B200-2501 and A3 after A12 on B200-2576.
The old T12 watcher was retired and its unattempted job archived and removed.
C4 follows A12 directly. A3 follows A10 on RTX PRO 6000-6387, with
checkpoint replication to Mimir for possible promotion. The
[combined audit](../../../logs/training/ult-20261220-alltrain/audit.py)
checks all 28 identities and the separate T12 continuation.

RTX PRO 6000-6029 uses the [T12 scheduler plan](../../../logs/scheduler/ult150-rtx-t12/plan.tsv)
and the original RTX T12 trainer. Use the DFM 50K source and the
[RTX data view](../../../logs/training/ult150/rtx_data.py) with original
token offsets. Eight packs per probe matched the compact cache at the
50K cursor, cache seam, 100K and 150K probes. Batch resume replays
400,000 sampler batches on CPU before GPU work. Both new RTX jobs
use offline W&B to avoid sending metrics to the wrong workspace.

## Interim evidence, December 21 at 06:45 CET

The [five-page report](../../../reports/ult-2026-12-21/ULT-interim.pdf)
and [LaTeX source with frozen scores](../../../reports/ult-2026-12-21/ULT-source.zip)
cover 15 completed 50K runs and 12 ULT20 endpoints. A1 and A2 differ by
less than 0.0001 loss. A6 trails A1 by 0.0399. At fixed six-block core
and suffix, the 50K loss improvements from three to four and four to
seven passes were 0.0099 and 0.0085 respectively. Three points do not
establish a scaling law. C2 leads C4 by 1.69 ULT20 points, with BoolQ
and DaLA contributing 2.13 points. Keep the 20-task definition unchanged.
Equal steps may use different held-out packs after a trainer restart.

## Training priority and nested loops, December 21

Supersedes the original migration order. A3 moved from GPU 6 to GPU 2
ahead of T12. C2 follows T12. The two claimed entries retained their
tokens and all 19 fixed jobs passed the combined checks. A separate
promotion after all 28 original reports excludes C2 as well as T12,
T24, A0, A1 and C4.

The [idle-time plans](../../../logs/training/ult2641/fallback.py)
are H36, H48, A1 seed 1 and A2 seed 1. Each uses 50K updates with
the original objective, schedule and data. The [nested model](../../../models/baselines/nested_sandwich.py)
runs the first six layers R times and the last six once, then repeats
that whole sequence with shared weights. No additional recurrent state,
injection or gates. There is one final normalization. This is a simplified
HRM-inspired comparison. It does not reproduce the HRM update rule.

| Model | Nested execution | Matched control | Applications |
|---|---|---|---|
| H36 | (A A B) twice | C3, A five times then B | 36 |
| H48 | (A A A B) twice | C4, A seven times then B | 48 |

A and B are six-block stacks. At fixed total depth, nesting replaces
one use of A with a second use of B. A difference can therefore reflect
both block allocation and order. To isolate ordering, compare with A
four or six times then B twice. The latter controls are proposals only.
The [unit tests](../../../tests/test_sandwich.py) compare both nested
orders and every parameter gradient against explicit unrolling on CPU.
The B200 trainer uses pretrain_nested2641.py for the nested class to
enable the same eight virtual packs. The original trainer is untouched.

## DFM expansion staging, December 21

The local DFM workspace logs/training/ult-dfm21 contains isolated
SQLite plans for T12 from 64K, T24 from 50K, H36, H48 and two seed
replicates A1s1 and A2s1. The staging script checked optimizer and EMA
metadata and exact batch cursors using the 120,979,842-row rtx-data
view. The seven local 50K evaluation candidates A10, A15, A12, A13,
A17, A16 and A11 passed the combined 1,813-row preflight.
Staging does not transfer ownership. Before dispatch, verify adaptive
work has released the node, exclude the corresponding queued work on
2641 and arrange report delivery to the 28-report selector there.

### Ownership update at 16:30 CET

This supersedes the staging-only status above. On 2641 GPU 2 now runs
A3 then C2 and GPU 5 runs A14 then A4. All eight live claims survived
the transfer. Four fallback training plans and 15 evaluation endpoints
on 2641 have stop.request markers reserving them for DFM. Leave those
in place during DFM execution. The DFM release watcher is
logs/training/ult-dfm21/launch.py. It waits for the adaptive controller
compare50/ulte.json to finish, its processes to exit, the E trainer
to be done and all GPUs to be free for 60 seconds. The training progress
file compare50/state.json alone cannot authorize release. A hold in
ult-dfm21 prevents launch. After release, GPUs 0–5 take T12, T24,
H36, H48, A1s1 and A2s1 in order. GPUs 6 and 7 evaluate, with other
GPUs joining after training. The legacy on-demand dispatcher stays held.
DFM returns report20.json to the 2641 selector through the evaluation
workspace. Offline checks loaded eight Standard and twelve DFM tasks
without network access. The 15 assigned evaluation plans passed a
combined 3,885-job audit before arming.

### Grouped controls on DFM, December 21

The proposal above is now staged. When the initial ready evaluations
are finished or claimed by another worker, fill.py reserves G48 then
G36 under an exclusive lock. Each uses one GPU, the same seed and the
same 50K training schedule as its nested pair. Both controls have
distinct training and ULT20 plans. They are outside the 28-report
promotion rule. This expands the local audit to 17 evaluation plans
and 4,403 jobs. The control reports stay on DFM.

| Pair | Nested order | Grouped order | Uses of each A layer | Uses of each B layer |
|---|---|---|---:|---:|
| H36 / G36 | A A B A A B | A A A A B B | 4 | 2 |
| H48 / G48 | A A A B A A A B | A A A A A A B B | 6 | 2 |

The [implementation](../../../models/baselines/nested_sandwich.py)
and [tests](../../../tests/test_sandwich.py) check identical initial
weights and per-layer counts across each pair. The forward and gradient
tests compare each order with its own explicit unrolling. Different
orders need not give equal outputs.

### Expansion to twelve fixed continuations, December 21 at 16:37

This supersedes the six-arm exclusion list and GPU 5 queue above.
The 28 original 50K reports still determine one additional promotion.
Both selector and conditional launcher now exclude all twelve committed
arms. This keeps the final slot available even if A18 or C3 wins among
the six newly added arms. No seed repeats or nested/grouped controls
enter that selection.

| Node | Committed 150K runs | Dispatch |
|---|---|---|
| B200-2641 | A0, A1, C2, C4, C3 | C3 follows A4 on GPU 5 once its 50K source completes on GPU 6 and passes resume verification |
| DFM | T12, T24, A2, A9, A18, A6, A7 | T12/T24 start at release. The other five follow G48/G36 in the shared queue, one per available GPU |

A2 nearly matches A1 on validation loss. A9 has strong exact accuracy.
A18 led the uncommitted arms among the first twelve production reports.
A6 and A7 test the no-suffix and fully looped cases over a longer horizon.
C3 fills the depth gap between C2 and C4. All five additional DFM
sources passed SHA-256, 50K cursor, optimizer and EMA checks.
Online W&B access to peter-sk-sdu/DFM5 was verified after re-login.
The 100K and 150K ULT20 plans are staged for every fixed arm.
There are 27 assigned DFM endpoints (6,993 jobs) and 46 plans on
2641 (11,914 jobs including plans fenced for DFM). Do not sum these
counts as distinct endpoints. See logs/training/ult-dfm21/remote for
copies of the 2641 scripts. Check c03-promotion.json on 2641 for the
pending checkpoint handoff.

## DFM-only consolidation, December 21 at 16:58 CET

This supersedes all dual-node assignments and the expansion launcher above.
DFM is the sole destination. The old launch.py, sync.sh, 2641 evaluation
workers, selector, conditional waiter and pending C3 helper were retired
intentionally. Do not restart them. The 12 completed production reports
passed checksum comparison. The remaining 46 endpoints are pending on DFM,
including all twelve fixed continuations at 100K and 150K. The 58 local
plans passed a combined 15,022-job audit. The 17 transferred completed
50K sources passed hashes and the two Transformer sources were already
local. Data, code, plans and selection no longer need remote files once
the live transfer finishes.

Use logs/training/ult-dfm21/move under /work/dfm/HRM-Text. The watcher
handoff.py waits for adaptive E and its evaluations to release the node,
then requires 60 seconds of actual GPU availability. Inspect handoff.pid,
waiting.json, handoff.log and the live processes. Until then the eight
2641 trainers continue. On release the remote source.py uses hold and
cooperative checkpoint submission. Each rank saves a regular disk
checkpoint. The local process verifies SHA-256, DCP ranges, optimizer,
EMA, batch cursor and scheduler readiness before the remote offload and
disk handoff. Source rows that terminate before their original training
target are historical. Never dispatch their successors on 2641.
Verify each .retired receipt and DFM steps before releasing that node.

| DFM GPU | Resuming |
|---|---|
| 0 | C6 |
| 1 | C5 |
| 2 | A3 |
| 3 | C1 |
| 4 | C4 to 150K |
| 5 | A14 |
| 6 | C3 to 50K (c03first) |
| 7 | A19 |

After started.json, worker.py and queue21.py assign one ready production
endpoint per turnover followed by the first eligible queued trainer.
The shared order is A4, A5, T12, A1, A0, C2, T24, C3 to 150K, H48,
G48, H36, G36, A2, A9, A18, A6, A7 and the two seed repeats. The C3
continuation waits for its local 50K receipt. The CPU worker validates
the 28 original ULT20 reports, excludes the twelve fixed arms, and
prepares the top remaining continuation and its evaluations locally.
Use the SQLite databases named by logs/scheduler/ult-dfm21-*/database.json.
An assigned.json includes the GPU and scheduler PID. Respect the shared
hold at logs/training/ult-dfm21/hold and individual plan stops.

### Handoff execution on December 21

The adaptive trainer reached 50K and finished its sweep. The E2/E3
parity commands hit timeout 124 during Triton initialization, leaving
their production evaluations outstanding. Once both processes and GPU
engines had exited, the queue lock was free and the training row was
done, the guard accepted that specific terminal timeout. All eight GPUs
stayed free for 60 seconds before the checkpoint requests at 17:55 CET.

| GPU | Arm | Regular checkpoint |
|---|---|---:|
| 0 | C6 | 15,720 |
| 1 | C5 | 15,900 |
| 2 | A3 | 14,120 |
| 3 | C1 | 11,140 |
| 4 | C4 | 55,840 |
| 5 | A14 | 46,610 |
| 6 | C3 | 39,580 |
| 7 | A19 | 35,810 |

C1 wrote its last logged step and then encountered an NCCL invalid
argument during suspension. The separate failed_source.py check
confirmed a terminal failed source row, no live trainer or launcher,
no GPU processes and a complete regular checkpoint for that exact step.
c01_resume.py performed the same local hash, DCP, optimizer, EMA and
cursor checks. The original manifest waiter was retired after all
eight handoffs and workers were started separately. The source had
eight retirement receipts and no GPU use at 17:59 CET. No dependency
on port 2641 remains. The one-time handoff process should be absent.
Do not restart launch.py or handoff.py after started.json appears.

Use the hrm environment and run the following from the DFM repository.

```bash
H=logs/training/ult-dfm21
PYTHONPATH="$PWD/$H:$PWD" python "$H/move/status.py"
```

Check live steps against the restored step, as the imported metrics
stream contains all prior history. The data loader replays the batch
indices on CPU before first computation for same-topology restores.

By 18:01:49 CET all eight DFM trainers had advanced beyond their
source steps. The first updates showed substantial page-read waits on
the 974 GiB token file. The local move/prefetch.py supervisor launches
one read-only move/prewarm.py helper per active arm, adapted from the
RTX index prefetcher. It starts at the saved row cursor, tracks the
live optimizer step, and reads only the referenced token spans up to
64 updates ahead with 12 threads per arm. See move/ARM-warm.log and
move/prefetch.pid. This is separate from the trainer's eight loader
threads. It changes neither the sampler nor training state.
