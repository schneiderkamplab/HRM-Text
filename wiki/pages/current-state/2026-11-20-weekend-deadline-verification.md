---
type: Incident Report
title: Ouro 250K evaluation deadline and verified training continuation
description: Real unattended deadline cleanup preserved partial evaluation work and resumed the original trainer within 49 minutes.
tags: [watchdog, evaluation, training, recovery]
status: stable
last_updated: 2026-11-20
confidence: high
---
# Ouro 250K deadline verification

This supersedes the transient status that local training resume remained unverified.
The limit was the evaluation pause allowance, not a training-step or training-time
limit. All times below are Europe/Berlin, 2026-11-20.

| Event | Time |
| --- | --- |
| Ouro suspended at 250000 | 05:33:09.606 |
| First requests in the 16 remaining multilingual IFEval jobs | 06:03:54–06:07:52 |
| Watchdog began terminal cleanup | 06:18:24.887 |
| Deadline operation released its fence | 06:19:10.207 |
| Matching CUDA resume and new optimizer step 250025 verified | 06:22:03.869 |
| Subsequent live optimizer observations | 250195, then 250810 |

Total suspension to verified new training progress was 2934.26 seconds
(48 minutes 54 seconds), inside the original 60-minute allowance. Cleanup starts
at 45 minutes to reserve 15 minutes for worker drain and restoration. The original
trainer PID2548058 and its supervisor remained alive; generation2 has a matching
`resumed.json`. This was an in-place CUDA resume, not a disk rollback.

## Why the evaluation ran out of time

The full checkpoint block contains1046 GPU/export rows. At final inspection,
1031 were done and15 were failed by deadline disposition. Sixteen EuroEval
MultiIFEval language jobs were running when cleanup started; one completed during
cancellation and retained its successful status. The remaining15 were deferred.

Those16 jobs started their first API requests31–35 minutes after suspension,
leaving roughly10–14 minutes before cleanup. Their logs show successive generation
batches and long tails: individual one-request progress bars took approximately
40–57 seconds. Requests used a2048-token generation allowance. They continued
issuing requests near the cleanup point, so the evidence supports unfinished slow
work, not an idle GPU/training hang.

Request traces contain7868 total calls and preserved caches contain7170 outputs
across these16 jobs. Catalan alone has486 requests for479 distinct prompts, with
477 cached outputs; Greek has526 requests for521 distinct prompts. This does not
support a blanket repeated-request failure as the explanation. Successive smaller
uncached batches are consistent with EuroEval's iteration/cache flow; the precise
installed package revision and per-request token completion lengths were not
established, so token-limit hits or a specific retry bug are not claimed.

Cooperative cancellation did not finish within the watchdog's30-second wait.
Its journal therefore used the owned scheduler-recovery path, drained workers,
restarted the scheduler and released training through the existing restore protocol.
The helper completed successfully, with no recovery error or pending action.
Incomplete averages remain dependent on successful inputs; the deferred jobs are
not marked successful and are not automatically retried this weekend.

## Other node and evidence

Mimir reached300000 and entered its scheduled evaluation handoff. A subsequent
live probe showed completed shards,2634030 generated tokens and17080 successful
requests, with no watchdog incident/error. Both detached watchdogs and supervisors
were alive in automatic mode.

Local durable evidence lives under `/var/tmp/hrm-weekend-watchdog/`:

- `ouro-250k-deadline-investigation.json`: timing, outcome counts and per-task request/cache summaries.
- `deadlines/deadlineb9002c6f2a44867decf5779a/`: operation journal and durable repair manifest.
- `actions/deadlineb9002c6f2a44867decf5779a/result.json`: verified training release at250025.

The investigation was read-only for production state. A recursive UV-cache search
and offline UV environment resolution were slow and were stopped; bounded checks
of known environment/package paths worked. No benchmark scoring, queue order,
model configuration or deadline was changed.

Related: [weekend watchdog operations](../weekend-watchdog.md).

## Next-boundary repair assessment

**Superseded policy/design assessment:** the user subsequently authorized separate
60-minute checkpoint allowances and a longer total pause. The implemented
[checkpoint-window policy](../checkpoint-evaluation-windows.md) replaces the
single-hour recommendation below; the following preserves the original assessment.

The next local boundary is300000. At251405 and3.20steps/sec, the unadjusted
estimate is roughly4h13m (about10:42CET on November20); checkpoint overhead can
push this later. This is an estimate, not a scheduled wall-clock launch.

No repair has been queued by this assessment. Existing policy deliberately leaves
deferred jobs failed for post-weekend repair. Resetting status alone is ineffective:
`DatabaseRunner._execute` rejects GPU jobs still present in `watchdog_deferred`.
An explicit bounded repair attempt must preserve the original250K checkpoint/HF
export, cache provenance, completed results and historical deferral receipt, and
connect successful repair to the original dependent publication jobs.

Code review found a safety requirement for mixed-checkpoint boundary repair:
`deadline.select_block` currently selects only jobs whose checkpoint path/tag match
the suspended trainer's checkpoint. Thus250K backfill admitted during the300K
pause would not automatically be included in that pause's cancellation set. Before
such repair is enabled, assign durable evaluation-window ownership separately from
model/artifact identity and include the repair jobs in that window's deadline/drain
and terminal training gates. Keep the same60-minute total pause and bounded repair
budget; do not give backfill an independent fresh hour or endless automatic retries.

EuroEval's cache is nested under its served model name, which can change when GPU
placement/pool identity changes. Cache reuse must verify/map that identity; preserved
files alone do not guarantee resumed generation. These are implementation findings
and a proposed repair design, not a change to the active queue or retry policy.

## Repair queued and verified, 2026-11-20 06:56 CET

The [implemented checkpoint-window repair](../checkpoint-evaluation-windows.md)
is now committed:15 failed 250K jobs run first at the300K boundary, followed by
native300K evaluation. Original failures remain historical;7,170 cached answers
are pinned for reuse. Scheduler reattachment preserved original trainer2548058
and verified new optimizer steps256420–256425. Both nodes are training without
watchdog errors. This supersedes the earlier “not queued” assessment above.
