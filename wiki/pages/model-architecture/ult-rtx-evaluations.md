---
type: Playbook
title: ULT single-GPU production evaluations
description: Adaptive evaluation improvements applied to the two RTX PRO 6000 workers.
status: draft
last_updated: 2026-12-21
confidence: medium
---
# ULT single-GPU production evaluations

See the [Sandwich worker assignments](sandwich-looped-model.md#rtx-production-evaluation-handoff-2026-12-20) for launch commands.


The [Adaptive comparison](../qwen35-adaptive-50k.md) and [offline client policy](../training-continuity.md#offline-evaluation-clients-2026-12-20)
also apply to ULT. The [single-GPU plan upgrade](../../../scripts/ult_report/rtx_plans.py)
supersedes the 128-sequence setting and standard-first queues. It audited
28 untouched plans on DFM and both local RTX stores. For these 24-core
hosts, four reserved cores and two per client leave ten client slots.
Each of the first eight groups of ten starts with four long Danish IFEval
shards then six Standard shards. The shared builder's 32-first order is
for larger workers. Use 1,024 server slots and a 16,384-token batch budget.
Client batch sizes, questions, prompts and scoring are unchanged.

Stage links under ~/.cache to the shared /work/dfm/.home/.cache copies
of huggingface/datasets, huggingface/hub and nltk_data. The instruction
following package explicitly looks in ~/.cache/nltk_data for punkt and
punkt_tab. Both RTX nodes loaded the 20 tasks offline without network
attempts after these fixes. See offline-s24-rtx-t{12,24}.{std,dfm3}
under logs/training/ult-report20. The dispatcher supplies the audit
CUDA toolkit to parity and server processes. Keep FlashAttention for
the exported Llama blocks. The Qwen GDN option does not apply here.

The eight ready CPU exports use turn end 106 and padding 0. Sampled
ordinary answers ended in 106 then newline 107. Tool transitions
can instead end at token 50. The [GPU qualification](../../../scripts/ult_report/qualify.py)
adds stop-probe.json with unstripped token IDs and finish reasons before
admission. [Progress sampling](../../../scripts/ult_report/progress.py)
records counters in progress.jsonl and permits one recovery per endpoint
only after a verified continuous busy spin with unchanged token and
completion counts. Inspect recovered-spin.json before retrying. GPU
qualification and real throughput remain unverified until handoff.

## On-demand GPU evaluation, December 20 at 22:37 CET

The [training redistribution](ult-150k-continuations.md#all-gpus-training-december-20-at-2237-cet)
supersedes automatic RTX evaluation handoffs. Both GPU dispatchers
were stopped while waiting. Keep logs/training/ult-report20/hold in place
between requests. The CPU collector continues and now sources A3 on DFM.
The conditional sixth promotion still requires all 28 reports.

For a requested evaluation, coordinate a cooperative suspension through
the [suspension runbook](../cooperative-cuda-suspension.md), verify offload
and an empty GPU, and limit dispatch to the requested endpoints. Drain
inference and verify the GPU is free before restoring. Confirm new steps.
The existing after-training guard requires a completed training plan.
A pause alone does not trigger an evaluation.

## Collector after migration, December 21

The [2641 migration](ult-150k-continuations.md#consolidation-on-b200-2641-december-21)
supersedes the former RTX assignments. The DFM collector obtains all
unfinished 50K endpoints on port 2641, including A3 and A10.
The completed T12 and T24 50K sources remain on DFM.
The [dispatcher](../../../scripts/ult_report/dispatch.py) now stages
missing node-local SQLite files from the per-plan backups in collector-only
mode. It verifies all 7,252 rows before polling. A paused dispatch heartbeat
with the hold present still permits CPU collection. Do not start automatic
GPU evaluation on the old hosts.

## Opportunistic production evaluation, December 21

Supersedes DFM CPU collection and the on-demand GPU hold for ULT on 2641.
The active evaluation root is /work/mimir/ult-eval2641 on port 2641.
The [worker](../../../logs/training/ult2641/eval/worker.py) keeps GPU
evaluation behind all jobs in the assigned primary training plan, checks
physical GPU occupancy, and claims one endpoint under a file lock.
The [fallback](../../../logs/training/ult2641/eval/reserve.py) uses a
separate SQLite plan only after available production endpoints have been
claimed or completed. No GPU is taken from a running trainer.

The 28 original 50K EMA endpoints plus four idle-time endpoints have 8,288
audited rows. The 12 existing reports remain complete. The [offline gate](../../../logs/training/ult2641/eval/offline_gate.py)
checks all 20 dataset sizes and zero network attempts. GPU parity and
stop probes run on the chosen GPU before inference. Under logs/training/ult-report20
check b200-cpu.json, b200-N.json, offline.std, offline.dfm, gate.log
and offline.ok. Each evaluation uses logs/scheduler/ult20-ARM-50k-ema.
DFM receives copies of reports through the [sync job](../../../logs/training/ult2641/sync.sh).
The original DFM hold remains in place to prevent duplicate dispatch.

On December 21 the B200-2641 offline checks matched all 20 expected
sample counts with zero network attempts. The original DFM uv environment
on the Mimir mount supplies Inspect AI with UV_NO_SYNC and UV_OFFLINE.
Cold WekaFS imports took tens of minutes. The targeted package read-ahead
in /work/mimir/ult-eval2641/warm_venv.py warmed bytecode without changing
the environment. A13, A15 and A17 passed CPU parity. GPU qualification
is deferred until the first training queue drains.

## 100K and 150K checkpoints, December 21

The [continuation planner](../../../logs/training/ult2641/eval/longer.py)
now adds the persistent 100K and 150K saves of A0, A1, C2, C4, T12 and
T24. Both steps use checkpoints/ult150/RUN-150k on B200-2641, with the
original 50K W&B name and separate step-specific EMA exports, model IDs,
reports and SQLite plans. The 44 plans passed preflight for 11,396 rows.
The conditional winner gets two additional plans when selected. The
original 28-arm selector reads only the original 50K reports. The
[worker](../../../logs/training/ult2641/eval/worker.py) keeps training
priority and looks for regular checkpoint state plus sharded metadata.
Later-step inference awaits those checkpoints and free GPUs.
