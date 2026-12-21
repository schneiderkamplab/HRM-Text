---
type: Runbook
title: Prelude–Mimir SFT first 50K scheduler handoff
description: The authorized initial Prelude SFT segment after Micro 500K, with qualification, evaluations and Micro continuation.
status: stable
confidence: high
last_updated: 2026-11-30
tags: [prelude, sft, scheduler, training]
---
# Prelude–Mimir SFT first 50K

The user authorized scheduling the first50K optimizer updates after the current
Micro segment. This supersedes the earlier evaluation-boundary recommendation
in [Prelude preparation](prelude-dfm15-sft.md). It does not authorize subsequent
Prelude updates. The existing SQLite scheduler remains the sole GPU owner.

## Concrete run

Artifacts: `logs/training/prelude-mimir-sft-20261130/`; frozen native training
code under `code/`, resolved production configuration `training.yaml`, checkpoint
root `checkpoints/hrm/prelude-mimir-sft`, and exports
`exports/prelude-mimir-sft/step_N`. W&B run name is `prelude-mimir-sft`, project
`DFM5`, ID `prelude-mimir-sft-20261130`.

Causal attention, target-only loss,32768 packed tokens/rank,8 ranks,GAS1,
262144 global capacity, six checkpointed layers and FSDP2 forward resharding
remain selected. Dataset is `data/sampled_dfm15_prelude_32k`. The full-epoch
schedule remains534425 updates: LR0→1e-4 over5000 updates, then immediate cosine
to1e-5 at534425. The50K segment ends near9.8405e-5; it is not a50K cosine decay.
Estimated training compute is33hours from the short six-block throughput pilot,
excluding qualification, checkpointing and evaluations.

## Sequence and recovery

1. Preserve the running Micro row
   `bxattn-sqrt-dfm15daen-step_500000-train-after-paper450k` and its evaluation
   graph. Wait on its actual GPU/export work in terminal mode.
2. Use the scheduler's existing verified disk handoff at Micro500K: confirm its
   regular checkpoint and CUDA offload, set the owned model-switch hold/stop,
   and retire its launcher. Micro later resumes from its500K disk checkpoint.
3. Run a disposable native Prelude pilot with the longest admitted example on
   every rank, the longest response, then a real epoch prefix:100 updates, cooperative offload/resume
   to200, then fresh-process disk restart to201. Run real vLLM generation from
   the baseline export. Production admission requires matching receipts, all201
   finite metric records and regular checkpoints100/200/201. No CUDA smoke is
   performed alongside a living Micro launcher, even an offloaded one.
4. Evaluate baseline0, then train/evaluate at5K,10K,25K,50K. The same production
   process spans the first three suspend/resume boundaries. Explicit
   `stop_after_step=50000` saves the final checkpoint and exits cleanly; the
   final row uses `final_boundary=true`. This prevents accidental training
   beyond the authorized segment after a restart.
5. Micro's pending550K row waits for Prelude50K and its actual GPU inference/
   export rows in terminal mode, then resumes Micro from500K. No second
   suspended controller is left alive and no50K CUDA handoff is needed after
   the intentional final exit.

The watchdog supports one active suspended control root; simultaneous suspended
Micro and Prelude launchers would be ambiguous. The initial scheduled disk
handoff is therefore necessary. Each Prelude launcher has exactly one recovery
supervisor. The existing watchdog is enrolled for both pilot and production
roots with a three-hour evaluation allowance. Production recovery is enabled
only after admission, so an unqualified launch is not retained as healthy work.
The disposable pilot does not retain failed scheduler claims indefinitely. If
qualification fails, admission rejects production; terminal GPU gates then
allow Micro to resume instead of stranding it behind a failed experiment.

The CPU publication graph is independent of training gates. Evaluations reuse
Micro's full generic DFM/IFEval/EuroEval/standard coverage, excluding its three
paper-only supplemental rows. Each of five checkpoint blocks has2204 rows;
seven training/qualification rows bring the extension to11027 rows. Output
paths, publication input manifests and W&B identity are remapped by checkpoint.
Generator-only allocation is0.95; paired judges retain0.85 plus their reserve.
Prelude serving caps sequences at128 and uses chunked prefill; benchmark prompt
budgets remain those of the existing tasks. Its measured serving throughput is
not yet known.

Regular checkpoints are persistent. A separate CPU worker copies the evaluated
5K/10K/25K/50K checkpoints into `backups/prelude-mimir-sft-20261130`, with SHA256
receipts and `backup-health.json`; copying never gates GPUs. These are logical
backup copies on the same mounted storage, not independent physical redundancy.
Scheduler before/after SQLite snapshots are saved with the run artifacts.

## Verification and publication receipts

`build_schedule.py` constructs the extension, applies
`progress_policy.normalize_jobs`, audits the complete candidate DAG and
artifact identities, validates every new row and nested DaLA inputs, then
imports with runtime preservation under a short administrative fence. The
active Micro definition and completion token must remain unchanged. The fence
is cleared in `finally`; no additional scheduler runner is launched.

CPU evidence:11 native model tests, two admission tests, strict resolved Hydra
configuration, and baseline checkpoint/export identity, causal objective and
RoPE validation. `audit.json` records row/path/graph checks. The scheduled
201-update GPU qualification is still pending; these CPU checks do not claim
it has passed. `published.json` is the authoritative publication receipt. The disposable
qualification index view and first three packs/rank are recorded in
`qualification-packs.json`; production sample order and multiplicities remain
unchanged.

### Published and verified (2026-11-30)

Publication completed in the authoritative
`/var/tmp/dfm11-recovered-20261129/jobs.sqlite`:11027 new rows, including seven
training/qualification rows, all pending. The complete audited candidate had
627398 rows and no availability/artifact/graph issues. Micro's running500K
definition hash and completion token were preserved; its550K continuation
remains pending behind1046 final Prelude GPU/export gates and the50K training
row. The administrative fence is clear. The existing watchdog reloaded its
controls and reports healthy Micro training.

Evidence: `published.json`, `verification.json`, `audit.json`,
`launch-manifest.json`, and consistent before/after SQLite backups in the run
artifact directory. The native201-update qualification and all Prelude
evaluations remain scheduled, not completed.

### Qualification finalizer failed; Micro continued (2026-11-30)

Supersedes the preceding all-pending snapshot. The100 and200 qualification
rows completed; the fresh-process restart reached201 and saved its checkpoint.
The201 row then failed in the serving finalizer: vLLM selected FlashInfer,
whose JIT could not locate `nvcc` or `/usr/local/cuda`. Evidence is in
`/var/tmp/hrm-weekend-watchdog/operations/72d0054cd5324f0fbc824a3dab11af492/runner.log`
(lines4830–4929). This was a serving initialization failure, not evidence of
training OOM. No admission receipt was issued, and all four production training
rows failed their guards/resume prerequisites. No production Prelude updates
ran. The automatic fallback resumed Micro toward550K; live status inspection
found it beyond517500 with a healthy watchdog. Prelude requires correction and
requalification of the serving finalizer and explicit scheduler rearming before
it can run; the first50K is no longer a runnable pending segment.

### Compiler fix and550K retry (2026-11-30)

The user moved the requested crossover to **after Micro550K**. This supersedes
500K as the next handoff boundary, while preserving the original failed rows
as historical evidence. The new job prefix is `prelude-mimir-sft-after550k-`;
Micro600K becomes the continuation after Prelude50K and its GPU evaluations.
The active Micro550K definition and completion token must remain unchanged.

`nvcc` was already installed at
`/home/ucloud/miniforge3/envs/audit/bin/nvcc` (CUDA13.2,V13.2.86), but absent from
the serving environment's PATH. Prelude's `serving-python` now explicitly sets
CUDA_HOME/CUDA_PATH to that toolkit, prepends its compiler bin after the HRM
bin, and exposes the target CUDA include/library paths through CPATH and
LIBRARY_PATH. It does not change the live Micro process or the qualified native
training environment. A CUDA translation unit compiled and linked for `sm_100`,
and its host-only executable passed with GPUs hidden. FlashInfer's own
`get_cuda_path()` and `get_cuda_version()` now resolve this installation.
Receipt: `after550k/nvcc-verification.json` beneath the run artifact directory.

The serving smoke explicitly selects `FLASH_ATTN`, matching the scheduled
evaluations instead of allowing an automatic switch to FlashInfer. CPU engine
argument construction passed; actual generation remains a scheduled GPU check.
The compiler is available to serving even if another code path later needs it.

The native pilot is reusable: all201 steps have finite loss/gradient/LR records,
regular checkpoints100/200/201 are complete, and matching100-update offload and
resume receipts exist. The scheduler's own checkpoint-readiness predicate
accepts201. Its first two updates exercised the longest admitted example on
all eight ranks; median training time over steps10–99 was2.357s. This is pilot
throughput evidence, not a convergence result.

The new qualification row waits for Micro550K and its GPU evaluations, performs
the verified Micro disk handoff, reuses the completed201 checkpoint, and reruns
serving plus admission. It does not repeat the201 training updates. Production
still requires admission;0→50K, the full-epoch LR clock, intermediate
suspend/resume and explicit50K stop remain unchanged. Failed qualification can
still release Micro's600K continuation rather than strand training.

Concrete retry artifacts are under
`logs/training/prelude-mimir-sft-20261130/after550k/`: `schedule.py`,
`extension.tsv`, `audit.json`, compiler/serving/pilot receipts, consistent SQLite
backups, and (after publication) `published.json` plus `verification.json`.
The complete candidate audit contains638423 rows,11025 new rows, and no
artifact-flow, isolation, graph or availability issues. New evaluation outputs
use `evals-after550k/`; checkpoint-specific HF exports and native checkpoints
retain their verified identity. Existing watchdog enrollment and asynchronous
checkpoint backups are reused.

The550K retry is now **published and verified**:11025 new pending rows,
including five training/finalizer rows. Micro550K remains running with its
definition and token unchanged. Micro600K is pending behind Prelude50K plus
1046 final GPU/export gates. The administrative fence is clear.


### Superseded by Mimir2 launch (2026-11-30)

The user moved first50K to both Mimir2 instances with16K microbatches and16K
sample admission, requested multi-node CUDA checkpointing, removed intermediate
evaluations, and queued XXL-wide afterward. All11025 pending after550K duplicate
rows on DFM were retired; Micro remains active. See the [replacement runbook](prelude-mimir2-sft-50k.md).
