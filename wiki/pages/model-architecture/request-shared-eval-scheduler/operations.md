---
type: Runbook
title: Scheduler commands and deployment checks
description: Scheduler commands and deployment checks for SQLite and Request-Shared Evaluation Scheduler.
tags: [evaluation, scheduler, sqlite, vllm, performance]
status: draft
last_updated: 2026-12-14
confidence: high
---

# Scheduler commands and deployment checks

[Back to SQLite and Request-Shared Evaluation Scheduler](../request-shared-eval-scheduler.md)

## Ownership and Capacity

- SQLite on local disk is authoritative. WAL and FULL synchronization protect
  committed state. Indexed dependencies and transactional claims replace whole
  TSV rewrites. A unique persisted attempt token rejects stale completions.
- `plan.tsv` is an explicit import/export artifact. Definition imports preserve
  newer execution state. Missing dependencies, cycles, and edits/removal of
  running definitions are rejected. A `database.json` authority marker prevents
  legacy runners/writers from accidentally operating on a stale TSV.
- CPU clients retain no exclusive GPU lease. Compatible clients share async
  gateway admission; CPU preparation, inter-pass work and scoring do not count
  as active inference requests. Models are started lazily on inference, not on
  client registration or `/models` discovery.
- Default server capacity is 1,024 requests, not 8 or 32. Explicit server
  `--max-num-seqs` is respected. The gateway permits an additional queue of
  twice backend capacity. Request-byte limits are also enforced.
- Forwarding uses pooled asynchronous HTTP, no per-request SQLite writes,
  tokenization, synchronous payload logging or fixed polling sleeps. Responses
  retain capacity until completed; a disconnected client does not license
  unloading a still-busy upstream server.
- Default node CPU budget is 256 logical CPUs, bounded by process affinity,
  with eight reserved from preparation. Two CPUs per client is configurable
  through `--client-cpu-cores` or job `metadata.cpu_cores`. Affinity and native
  thread limits are inherited by children. Servers use CPUs outside the
  preparation allocation, including additional available node CPUs.
  Shared-client child processes have `CUDA_VISIBLE_DEVICES` empty; exclusive
  training/export jobs retain their allocated GPUs.
- Training and GPU export drain inference before acquiring exclusive devices.
  Soft stop preserves pending work and drains owned tasks. Unreconciled running
  attempts require explicit recovery; they are not blindly reset on startup.

CPU limits contain cooperative processes, not hostile subprocesses that reset
their own affinity. Do not daemonize work outside its supervised task lifetime.
SQLite WAL must not be placed on NFS; the TSV/log/artifact directories may remain
on shared storage. Keep a durable local-disk backup policy for the database.

## Commands

Use the documented working conda environment and `uv pip` for dependencies.
The package's `shared` extra provides FastAPI, httpx and uvicorn.

After explicitly stopping/draining the old runner:

```bash
python -m eval_scheduler database import \
  --source /path/to/plan/plan.tsv --plan-dir /path/to/plan \
  --database /local/disk/eval/jobs.sqlite --runners-stopped

python -m eval_scheduler run --plan-dir /path/to/plan \
  --backend sqlite --persistent-vllm --gpus 0,1,2,3,4,5,6,7 \
  --cpu-cores 256 --reserve-cores 8 --max-clients 128 \
  --server-concurrency 1024

python -m eval_scheduler monitor --plan-dir /path/to/plan --rich
python -m eval_scheduler stop --plan-dir /path/to/plan
```

Use `database lock` to pause new claims while permitting completions. Use
`database edit` for transactional definition edits, and `database export` for
a consistent TSV snapshot. Do not manually overwrite the authoritative
database or use legacy `plan reset`/TSV editing commands after migration.
The runner writes a separate `plan.snapshot.tsv` when idle/stopped, without
overwriting a manually edited `plan.tsv`.

## Deployment Boundaries

The shared path requires OpenAI/vLLM eval clients. It must never silently run a
local GPU engine on a placeholder GPU, replace a judge backend, change prompts,
tokenizer/template behavior, checkpoint/EMA mode, or W&B destinations. Unsupported
configurations must fail preflight before claims. Multi-node migration and
real-GPU rollout require separate validation; successful mock tests alone do
not establish production readiness.

Superseded later on 2026-10-09: the initial implementation rejected managed
judges. The production-hardening implementation now owns paired target/judge
servers, using the original transformers judge launcher and configuration.
Both routes share a placement identity but have separate request admission;
draining/replacing a GPU waits for both. Judge startup reserves 16,384 MiB by
default (`judge_memory_reserve_mib`), in addition to the target's configured
allocation. The live plan's judged target allocation remains 0.85. Judge
admission defaults to 32 (`judge_max_concurrency`); target capacity remains
unchanged. No judge engine or scoring prompt is substituted.

**Rollout still gated:** an actual target-plus-judge run with production GPU
headroom, and suite-level score/wall-time comparison, are outstanding. The
current training/legacy scheduler is not migrated merely because unit tests or
the small real-model transport check passed.

## Isolated State Simulation

On 2026-10-09, a synthetic 40,000-job DAG simulation passed without launching
tasks, querying GPUs, writing W&B, or changing the live plan. Its dependencies
include failed ancestors, terminal barriers, and optional VALEU jobs.

```bash
PYTHONPATH=eval_scheduler python -m eval_scheduler.simulation \
  --output /tmp/eval-scheduler-simulation-new --jobs 40000
```

Measured on this node: 128-job claim transaction about 43 ms; completion update
median 0.429 ms, p95 0.489 ms; bounded readiness lookup about 41 ms. The initial
simulation exposed a quadratic dependency-validation operation: its 12.2-second
import and 12.6-second preserving reimport were superseded by a linear lookup
fix, measured at 0.76 and 1.33 seconds. These are administrative operations, not
request or completion-path operations.
Full readiness enumeration matched the legacy in-memory implementation before
and after updates. Export/reload and persisted fencing-token checks passed.
Receipts: `/tmp/eval-scheduler-simulation-20261009/report.json` and
`/tmp/eval-scheduler-simulation-20261009-linear-deps-v1/report.json`.

## Isolated HTTP Simulation

```bash
PYTHONPATH=eval_scheduler python -m eval_scheduler.gateway_simulation --requests 4096
```

The 2026-10-09 run used real loopback HTTP to the gateway and eight mocked
upstreams, never model/GPU servers. It admitted all 4,096 requests concurrently,
512 per backend, with no payload mismatches after the intentional model-alias
rewrite. Sampling/tool arguments were preserved. Cancellation retained upstream
ownership until completion; a short drain timeout left the gateway alive, and
subsequent clean shutdown succeeded with zero pending client tasks.

The first run's post-load cancellation probe timed out while reusing the large
load-client connection pool. The revised probe uses a fresh TCP connection
after closing that pool, records transport timing, and retains partial receipts
on failure. Mock upstreams wait on events rather than thousands of polling
timers. The successful probe reached its upstream in 17 ms. This is a protocol
and ownership check, **not** a model-serving throughput benchmark.

Receipt: `/tmp/gateway-simulation-xg8ccthy/result.json`.

A subsequent run after making intentional disconnects log quietly also passed:
`/tmp/gateway-simulation-tgj6eave/result.json`. All eight mock backends received
512 requests; cancellation/drain checks passed and no client tasks remained.
The final scheduler, CPU-budget, monitor and proxy suite passed 255 tests at
this integration checkpoint. Tests do not claim live GPU numerical parity.

## Simplicity Refactor

On 2026-10-09, the standalone gateway and shared-pool gateway were changed to
use one `serve_gateway` HTTP startup/lifetime helper. Request admission remains
in `Gateway`; GPU placement and residency remain in `SharedServerPool`.
The runner's unused exclusive-execution argument was removed; exclusive
admission and draining are unchanged. Early server exit and cancellation cleanup
have explicit regression tests. The suite passed 257 tests, and the 4,096-request
mock simulation passed again (`/tmp/gateway-simulation-5439186n/result.json`).
No live plan, training process, or deployment settings were changed.

## Production Hardening and Evidence

Later on 2026-10-09:

- All 19,480 pending jobs in the live DFM14 campaign passed definition preflight
  without claims, GPU allocation, plan edits, or W&B writes.
- Target/judge startup failures release owned processes; unconfirmed exit
  prevents successful shutdown. Client monitors detect paired server exit and
  gateway failures. No unrelated processes are signalled.
- Spawned children have process receipts in `owners/jobs/<attempt-token>` and
  `owners/servers`: PID, boot ID, process start ticks, owner and job identity.
  This aids manual recovery, but parent exit alone does not prove descendant
  exit. Recovery remains token-fenced and requires independent process checks.
- SQLite authority rejects network and RAM filesystems. On this machine
  `/work/mimir` is **wekafs**, whereas `/tmp` is overlay-backed local storage.
  Place the authority on local disk, not beneath the repository. The runner
  atomically backs up committed state to `state.backup.sqlite` in the plan
  directory every 60 seconds and on clean exit. Use the SQLite backup API,
  never copy just the live database while WAL transactions exist. Local
  container storage may disappear with the instance; retain the plan backup.
- The DFM14 segment wrapper now finalizes cursor-derived epochs transactionally
  in SQLite. Running checkpoint-wait claims retain their tokens; already-running
  evaluation clients reject epoch rewriting. TSV behavior is unchanged. Only
  that script's hash was refreshed in the installed handoff receipt; every pin
  and the prepared-data hash was reverified. The live plan remains TSV.

The real-model transport check used `exports/dfm14_XL_step_3350000_ema_hf`,
GPU7, utilization 0.05, max sequences 4, compilation/CUDA graphs enabled and
the existing Gemma chat template. There were no W&B writes. An initial
attempt selected a stale superseded row with a nonexistent DFM13 export;
validation now checks local export existence before starting a server.

The concurrent cold-cache run matched all eight answers and token counts but
had log-probability differences on two raw completions. It **did not pass**
strict parity; receipt `/tmp/shared-real-parity-3350k-20261009-v2/result.json`.
The follow-up warmed all prompts, used concurrency 1 for comparison, and added
a direct-versus-direct control. All eight outputs, token counts, finish reasons
and log-probabilities matched exactly, including the control:
`/tmp/shared-real-parity-3350k-20261009-v3/result.json`.
Measured direct/shared times were 1.454/1.688 seconds. These small transport
measurements do not demonstrate overall eval speedup or equivalence at high
concurrency. All validation servers were shut down; training kept progressing.

The 40,000-job simulation passed again at
`/tmp/shared-state-production-20261009/report.json` (import 0.748 seconds,
128-job claim 43 ms). The 4,096-request/eight-backend simulation passed at
`/tmp/gateway-simulation-lbffphn2/result.json`.
The final scheduler/CPU-budget/monitor/proxy/DFM14-handoff suite passed 291
tests; OKF validation and `git diff --check` also passed.

## Remaining Cutover Checks

### 2026-10-10 validation and training pause

The requested 3,367,500 ephemeral was fully written before training was stopped.
The stop arrived after the loop had advanced beyond that checkpoint; those later
unsaved steps are not claimed as preserved. The legacy scheduler is stopped with
`stop.request` retained. Its DFM14 3,400,000 training row is pending with
`resume_from_tag=ephemeral_step_3367500`. No automatic training restart is intended
while validation occupies GPUs.

The paired real-model gate **passed** on idle GPU7 using XL 3,350,000 EMA,
production CUDA-graph settings/max sequences 1,024 and target utilization 0.85,
with the normal `unsloth/gemma-4-E4B-it` Transformers judge. Target direct/control/
shared answers, token counts, finish reasons and log-probabilities matched;
judge YES/NO outputs matched. Both owned processes exited. Receipt:
`/tmp/shared-judge-full-20261010/result.json`. This is transport parity, not yet
suite-score parity or a high-concurrency throughput claim. Use
`validate_shared --production-settings --allow-managed-judge` to preserve the
production server arguments instead of the small-headroom canary overrides.

`python -m eval_scheduler.validate_suites PLAN OUTPUT --job-id ID ... --gpus 0,1,2`
executes identical completed source inference rows under the legacy persistent
runner and SQLite/shared runner. It retains production prompts, tokenizer proxy,
batch sizes, EMA export and scorers, but isolates result paths, removes W&B IDs
and disables logging. It rejects occupied GPUs and training/publication rows.
Artifacts include both plans, task logs, exact score/sample-count comparisons,
and wall times including startup, scoring and shutdown. Empty metrics or failed
jobs cannot pass. This is representative-task validation, not full-suite coverage.
The comparison covers ARC, a Talemaader shard and ScaLA-da; results are below.
`--shared-first` allows a reverse-order repeat to expose cache/order bias;
`--resume` reuses only fully completed modes with identical source definitions.

The initial three-GPU comparison completed in 155 seconds (legacy) versus
277 seconds (shared). Its reverse-order control was 152 versus 279 seconds.
These are **pre-fix**, not deployment-ready timing results: the first judged
request replicated target/judge pairs onto every free GPU, held the placement
lock during loading, then launched unnecessary replacement servers for tiny tails.
The updated implementation starts one judged pair initially, fences GPU choices
while loading different configurations concurrently outside the placement lock,
and expands resident groups only when actual queued requests exceed their current
role-specific capacity. Expansion notification uses a coalesced async event, not
database writes, polling sleeps, or per-request threads.

Both initial comparisons matched ARC accuracy (0.8601, 1,172 samples). ScaLA
matched exactly in the first comparison; the legacy repeat varied by about
0.41 macro-F1 points. Talemaader varied between 32.67 and 33.17% across the
official/legacy/shared generations. Changed verdicts occurred only on changed
generated answers, not unchanged answers. Consequently the **exact suite-score
gate has not passed**; transport parity does not mean identical regenerated
scores under different batching. Receipts: `/tmp/shared-suite-full-20261010/`
and `/tmp/shared-suite-reverse-20261010/`.

A stronger judge-only check replayed all 101 frozen scorer requests from the
legacy Inspect archive, resolving its attachment references. Direct/shared
verdicts and token counts matched exactly (9.341/9.277 seconds). Receipt:
`/tmp/shared-judge-frozen-20261010/result.json`. Reproduce with
`validate_shared --judge-archive PATH.eval --allow-managed-judge --production-settings`.
The runner continues to use the existing judge engine and prompt; no score
tolerance has been loosened.

The final post-fix three-GPU run completed in **158.348 seconds**, compared with
its identical-source legacy reference of **151.768 seconds**. This removes the
large startup regression but is not a demonstrated speedup on this small workload.
ARC accuracy was 86.01% in both; Talemaader accuracy was 32.673% in both, with
different per-item scores/standard errors; ScaLA macro-F1 was 65.214% shared
versus 64.772% legacy (MCC 42.340 versus 40.813%). The strict suite comparison
therefore remains **not passed**. Do not automatically migrate production merely
because transport/frozen-judge tests pass. Retained receipt:
`/tmp/shared-suite-final-20261010/result.json`. The test harness supports
`--reference-legacy PATH/result.json` to reuse a completed identical-source,
same-GPU baseline without rerunning it. It records this reuse explicitly.

Final automated coverage: 299 tests passed (scheduler, CPU budgeting, monitor,
native proxy, DFM14 handoff and validation harnesses). Live training is still
paused and W&B was disabled throughout validation.

### 100-row multilingual comparison (2026-10-10)

`python -m eval_scheduler.benchmark_multilingual PLAN OUTPUT` selects one
completed acceptability shard and one correction shard per language from XL
3,350,000 EMA: 100 real inference rows, 50 languages, 500 samples per row
(50,000 examples per runner). It prefers DaLA v2 where available. It runs the
SQLite/shared backend first and the legacy persistent runner second, with the
same production batch sizes, export, prompts and scoring. It removes W&B IDs,
sets `log_wandb=false` and `WANDB_MODE=disabled`, and isolates all output paths.
This is a two-family saturation test, not all-suite coverage. The legacy runner
adds local CPU export rows, which also count towards end-to-end wall time.

Artifacts retain `sources.tsv`, both isolated plans, scores, per-second GPU and
vLLM telemetry, and `result.json`. Counter totals use the largest observed value
per server PID, so the last unsampled second can be omitted. Separate whole-run
and inference-active utilization summaries avoid conflating cold startup with
inference. A failed/incomplete mode stops the harness rather than producing a
speedup claim. Training is not started by this harness.

The first scale-up attempts exposed two startup port races: a probed public API
port and a vLLM internal TCPStore port were claimed by ephemeral client sockets
before binding. Public listeners now use 20,000-29,600 (modulo-eight lanes,
including scan allowance), and `VLLM_PORT=10000+128*gpu` separates internal
rendezvous starts from this machine's 32,768-60,999 ephemeral range. A separate
failure showed that a five-second broker health-read timeout must not be treated
as confirmed model death under a large request burst. The next health poll still
detects real process exits/backend errors. Failed attempts remain in
`logs/scheduler/multilingual100-comparison-20261010*`; they are not valid timing
comparisons. **Superseded 2026-10-10:** the paired rerun was cancelled at the
user's request. Production resumed from 3,367,500 using the existing TSV runner
and original W&B run; no additional GPU benchmarks may interrupt it.

The final shared attempt (`multilingual100-comparison-20261010-r5`) failed all
100 jobs in 351.4 seconds. This is a failure duration, not evaluation throughput.
The first recorded upstream `ReadError` had `exits=[]`: no confirmed server exit.
The monitor incorrectly treated any cumulative backend HTTP failure as fatal to
every client using that compatibility key. Registering subsequent jobs then
evicted failed-count servers, creating a cascading failure. The underlying
first socket disconnect is not established by the captured logs; do not label
it an OOM or a proven capacity limit.

HTTP failures now remain visible to the requesting client and in counters, but
do not mark unrelated clients dead or trigger eviction while their routes are
registered. Confirmed process exits and failed provisioning still fail clients.
Inspect's existing request retries handle transient API errors; the gateway
does not add another invisible replay layer or accept partial responses as
successful. Its default retry limit may be unbounded unless task configuration
sets one, so request retry budgets should be reviewed before production rollout.
Draining a backend with failed requests still requires confirmed owned-process
termination before reuse, preserving uncertain-upstream-work cleanup safety.
The comparison harness now refuses to launch legacy after an incomplete shared
campaign.

CPU validation: 225 scheduler tests passed, including transport-error isolation,
continued service, confirmed process death, and failed-response drain safety.
An 8,192-request loopback simulation admitted 1,024 requests on each of eight
mock backends, completed with no payload mismatches or leaked client tasks,
and passed cancellation/drain checks in 46.4 seconds. Receipt:
`/tmp/gateway-simulation-oqws8nke/result.json`. This is not GPU performance or
score-equivalence validation; another explicitly authorized GPU trial is needed.

Before stopping/migrating the legacy runner, run definition preflight:

```bash
PYTHONPATH=eval_scheduler python -m eval_scheduler database preflight \
  --plan-dir logs/scheduler/dfm12_XL_epoch11_noidentity
```

The real-model checker supports an explicit paired-judge test on an **idle**
GPU, using a completed `generative_talemaader` job ID from the existing plan:

```bash
PYTHONPATH=eval_scheduler WANDB_MODE=disabled python -m eval_scheduler.validate_shared \
  /path/to/plan.tsv COMPLETED_JUDGED_JOB_ID /new/canary/output \
  --gpu 7 --utilization 0.85 --concurrency 32 --allow-managed-judge
```

It refuses insufficient headroom before launching, preserves the original
judge engine, writes a result receipt, and cleans up only its owned servers.
It is a transport check, not a full benchmark suite. Then compare representative
standard/DFM/EuroEval task outputs and wall time under the two runners in
isolated output directories with W&B disabled. Do not reinterpret a failed
parity receipt as success by silently dropping log-probabilities.

After passing those gates, drain the legacy runner at a checkpoint boundary,
back up its TSV, reconcile running waits, import into a local SQLite authority,
and launch the new runner/monitor in the existing plan directory. Do not replay
completed evaluations. To roll back, first drain the SQLite runner, export its
**current** state to TSV, archive the authority marker, then start one legacy
runner. Never roll back to the original pre-migration TSV after new jobs finish.
