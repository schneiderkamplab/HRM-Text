---
type: Experiment
title: Bidirectional recurrent cross-state injection ablation
description: B-scale H-to-L and L-to-H cross-attention replacing direct state addition, independently of the MFU execution rewrite.
status: draft
confidence: high
last_updated: 2026-11-23
tags: [architecture, recurrence, cross-attention, experiments]
---
# Cross-state injection ablation

User authorization on2026-11-22: schedule after the next **complete regular
training run**, not the next suspension/evaluation cycle. Use B, `lr_auto=true`,
full backward budget with its existing BP warmup, changing H/L injection only.
Also enable analysis of which source-state positions each receiving stack uses.
This is not CRM2/CRM3 latent compression and not a checkpoint-equivalent MFU
optimization. Existing production runs must continue normally.

The matching control is `bprefix-dfm11`, with LR0.0003, automatic H/L module
scaling, BP2→8 and warmup ratio0.12698993223817215 (50K updates of393732).
It is **not** Mimir's currently running `bprefixfull-dfm11`, whose checkpoint
uses `lr_auto=false`, BP8 from initialization and no BP warmup. Mimir's next
full-run completion is the intended insertion point, before pending
`bcycles-dfm11-step_50000-train`; live revalidation is required before publication.

Implementation is opt-in `arch.recurrent_cross_attention=true`, default false
in the original architecture. The receiving state provides attention queries
and sigmoid gates; the other recurrent state provides keys/values. Both use
RMSNorm and token-aligned RoPE. The receiver keeps its own residual and receives
the projected cross-attention output instead of the directly added source.
H and L have separate cross-attention parameters, shared across their respective
recurrent invocations, with existing H/L automatic LR categories.

Packed PrefixLM visibility must hold in both directions: prefix queries see
only their own example's prefix; continuation queries see the prefix and their
own causal history. This property composes across H/L recurrence. Extra matrices
initialize under a forked RNG so the existing backbone initialization remains
identical to the control. The generation cache includes separate per-invocation
cross-attention K/V state alongside the existing Transformer cache.

Files: `models/cross_state_injection.py`, `models/cross_state_probe.py`, opt-in
field in `models/baselines/hrm_nocarry_bp_warmup.py`, and
`tests/test_cross_state_injection.py`. CPU checks cover initialization, future/
cross-example isolation through the full recurrent graph, gradients in both
injection directions, and cached generation versus packed PrefixLM. Disposable
probes record invocation, direction, query position, per-head top source
positions/probabilities, entropy, prefix mass and attention-gate magnitude.
They do not run during ordinary training and attention weights alone are not
causal attribution.

Status: implementation/qualification and scheduler preparation in progress;
**not yet published to either live plan**. Native FA4/backward and native serving
qualification remain required. Standard HRM HF conversion now rejects this
opt-in architecture rather than silently dropping cross-attention weights.
Use the native model server for evaluation until a faithful HF/vLLM adapter is
qualified; preserve full checkpoint/eval/offload/resume coverage when publishing.

## Qualification and evaluation correction (2026-11-22)

Native FA4 masking and cached decode passed (four decode positions exact),
as did compiled native training through BP warmup and exact DCP restart of
model/optimizer/EMA. Structured HTTP message routing has a passing CPU test.
Copied historical HF tokenizer differed from canonical training tokenization;
prepared tokenizer-only artifacts were rebuilt from canonical training JSON
and checked on six Unicode/control samples. These native-server checks do not
qualify HF/vLLM export.

A complete17632-row native-serving plan was briefly published after nested
input and artifact-isolation checks, with current complete-run predecessor and
B-cycles successor. **Superseded by explicit user direction:** evaluation must
use HF export via adapted Mimir2 Transformers and adapted Mimir2 vLLM in
`/work/dfm/Mimir`. All17632 still-pending native rows were transactionally
withdrawn and the original successor dependencies restored. No training or
evaluation of this ablation started. No administrative lock was left behind.
Receipts: Mimir `cross-state-preparation-20261122/publication.json` and
`native-publication-withdrawn.json`. The full-run insertion intent remains;
republish only after the Mimir2 export/serving path is implemented and qualified.
The existing native converter's rejection remains a deliberate correctness
boundary until that work is complete.

## HF/vLLM implementation qualification (2026-11-22)

Superseding the converter-rejection status above: the opt-in converter now
selects Mimir2 and writes split weights consumed by both Transformers and the
vLLM loader. Canonical tokenization is retained without the historical regex
rewrite. Strict native packed PrefixLM/HF logits and cached decode pass; the
scheduler export adapter selects/validates Mimir2 for either legacy layout
option. Two integration CPU tests pass.

The independent Mimir repository patches implement separate receiver gate/Q and
source K/V projections and one cache per recurrent invocation. Focused HF tests:
17 passes plus16 subtests; vLLM CPU contracts:12 passes. Full CPU suite:
370 passes,28 subtests,4 skips; four environment failures (Git provenance and
missing Inspect AI), with the Git case subsequently passing. Actual local B200
vLLM BF16 eager TP1 serving passed three prompts/twelve decode tokens with
maximum full-vocabulary log-probability error0.003933 versus Transformers.
The queued serving mode must match this qualified eager FlashAttention path;
compiled serving has not been qualified for this change.

Prepared replacement17632-row HF/vLLM plan has no preflight errors or artifact
collisions. Publication now requires explicit HF/vLLM/deployed-adapter evidence;
old native-serving receipts alone cannot publish it. Mimir deployment and GPU
verification are in progress at this writing; do not infer publication from
preparation.

### HF/vLLM plan published (2026-11-22,21:35 UTC)

Mimir's independent B200 check passed the same three prompts/twelve generated
tokens with0.003933 maximum log-probability error. All original eight trainer
PID/start identities survived; no qualification GPU processes remain. The
17632-row HF/vLLM plan is now published and all rows are pending. Eight
checkpoint boundaries retain the complete training schedule. First training
waits in terminal mode on the current B-fullBP final GPU block; B-cycles waits
on the new cross-state final GPU block. No administrative lock remains.
Current B-fullBP was357870/393732 (~3.44updates/s), still progressing.

Isolated serving adapter: Mimir `/var/tmp/mimir2-cross-state-20261122-v2`, pinned
source manifest plus system-compatible vLLM binary links; production Python
installs were not changed. New rows select its `python-bin` wrapper for HF
export and vLLM only. Qualified mode is eager FLASH_ATTN, no async scheduling,
chunked prefill or prefix caching. Canonical tokenizer checks passed six samples
for all eight artifacts. Publication rechecked nested inputs and complete-plan
artifact isolation. Receipts copied locally to
`logs/analysis/cross-state-hf-20261122/{publication,hf-serving-qualification}.json`.

## Mimir publication-directory repair (2026-11-23)

Node naming correction from the user: the local node is **DFM**, the remote
node is **Mimir**. Earlier references to the local node as Ouro are superseded.

At the cross-state50K boundary, all1045 inference jobs and HF export completed,
but699 DFM result exports and261 EuroEval merges failed. The generated plan
assigned separate directories to each inference/publication pair, whereas CPU
publication reads artifacts from its own log_dir. The actual files were intact
in the corresponding `-inference` directory. This was an artifact-location
failure, not an inference or model failure.

Audited7680 pairs across all eight scheduled checkpoints: exact1:1 dependency,
matching HF export identity, expected sibling directories, no claimed CPU rows,
and all completed-inference inputs present. Created publication-directory
symlinks to their own inference directories, preserving downstream path
references and checkpoint isolation. Only empty/missing destinations were
accepted. Reset exactly960 failed CPU rows through SQLiteJobStore.update_jobs;
no inference, training or active definitions were reset. Future checkpoint
pairs have the same repair. Remote backup/receipt:
`/var/tmp/cross-state-publication-repair-20261123/{before.sqlite,receipt.json}`.
Local repair source: `logs/analysis/cross-state-publication-repair-20261123/repair.py`.

First verification:227 DFM exports and1 EuroEval merge completed successfully,
124 CPU jobs running, no remaining failed rows, administration lock0. Training
continues independently; aggregate scores remain pending publication completion.

Repair completion verified2026-11-23 07:19UTC: all699 DFM exports,261 EuroEval
merges,171 DFM merges,1 IFEval merge,8 standard merges,9 averages and the report
are done for cross-state50K. No failed jobs remain in that checkpoint block;
only2 teardown rows remain pending. Mimir training advanced to77205/393732
at~3.22updates/s. DFM independently resumed B-prefix epoch2, observed417885/
787464 at~3.42updates/s. The publication repair is therefore verified beyond
merely resetting rows or starting retries.

### Aggregate provenance correction (2026-11-23)

Supersedes the implication that completed averages establish valid cross-state
scores: the earlier publication-directory repair fixed immediate1:1 exports,
but downstream merge/average metadata still points to B_fullbp_prefix_target
roots. Direct inspection of cross-state100K mbpp merge output shows inputs dated
2026-11-21 from the old baseline. These aggregates must not be used for model
comparison. Cross-state inference remains in isolated per-job directories;
EuroEval1:1 merged outputs there are distinct. Remaining work is to remap every
downstream root to isolated cross-state artifacts, recompute publication and
correct contaminated W&B aggregates. No claim of quality improvement is justified.

### Downstream provenance repair (2026-11-23, in progress)

Remapped1520 CPU merge/average/report definitions across8 checkpoints from
B_fullbp_prefix_target roots to isolated B_cross_state_prefix_target roots.
Audited8360 source mappings and complete-plan artifact isolation (zero issues).
Rebuilt380 affected50K/100K CPU rows; all441 per-task summaries per checkpoint
are now present. DFM merged input paths explicitly resolve to corresponding
cross-state inference job directories. Standard shard logs likewise come from
isolated cross-state inference, not the old baseline roots. Training continued.

Important: population registry rejects metric symlinks escaping its declared
root. Therefore EuroEval metric artifacts are regular hash-verified copies for
completed checkpoints (1048files);3132 pending inference/publication rows now
write directly into canonical cross-state EuroEval directories. Do not weaken
this provenance guard or rely on recursive glob following directory symlinks.
The original isolated inference files are retained. Final18 averages and2
report rows are being rerun after this correction. Historical contaminated
W&B rows require an explicitly versioned verified namespace; job done alone
is not provenance evidence. Consolidated publication and complete all-task
CSV/JSON report are pending final verification.

Repair scripts and local receipts:logs/analysis/cross-state-publication-repair-20261123.
Remote receipt/backup:/var/tmp/cross-state-root-repair-20261123.

Final local reporting verification: all441 task summaries per checkpoint and
all18 averages completed; each checkpoint has319 coverage fields, all equal1.0.
The broad DFM14 population covers396/396 metrics across50 languages. Complete
roots must include base, multilingual, wave34, extension and Andersen inputs;
otherwise broader populations silently become partial. All64 future non-core
average definitions now use this full per-checkpoint root union. There are no
failed cross-state jobs and administration lock0; training observed111705 at
~3.22updates/s without interruption.

Verified report artifacts in logs/analysis/cross-state-publication-repair-20261123:
report.html (searchable3435 metric comparisons), comparison-all-metrics.csv,
averages-and-coverage.csv, all-evals.csv and all-evals.json (source references).
Headline overall50K→100K:25.3209→31.9195; Danish33.8365→43.5051;
English39.9931→47.2679; math/code21.3457→30.7921. DFM14 all-language normalized
score21.7127→23.5259. All scales here are0–100. Standard GSM8K23.276→42.08,
MATH7.50→13.12, MMLU32.66→35.91; standard Winogrande51.30→50.20.

The stored additive B all_config.yaml records BP8 without warmup, whereas the
cross-state config records BP2→8 over50000 updates. This and serving-version
differences mean the historical additive comparison is not a clean controlled
architecture ablation. Within-run learning is clear; architecture superiority
is not established. Earlier aggregate history is superseded, not erased.
Consolidated W&B correction uses explicit verified_cross_state/* metrics with
verified_cross_state/train_step as axis; publication receipt must be checked
before claiming upload completion.

Consolidated publication finished successfully. published.json source SHA256
matches the local complete all-evals.json. W&B API scan_history readback verifies
both verified_cross_state/train_step rows50000/100000 and exact overall scores
0.2532088595650718/0.3191950367713702. Receipt:wandb-readback.json in the local
repair directory. All18 averages have now completed with complete coverage,
including396/396 metrics in the50-language population; all380 affected CPU rows
are done. Published clean namespace is verified_cross_state/*; old contaminated
history was not deleted and must not be used. Current original summary values
were also corrected. Full score tables are in report.html,
comparison-all-metrics.csv and averages-and-coverage.csv. Reporting repair and
rerun are complete for50K/100K; future checkpoints use corrected isolated paths
and full per-checkpoint population roots.

Historical additive comparison, verified from saved additive-baseline.json and
corrected all-evals.json: at100K, additive→cross-state overall26.98→31.92,
Danish36.49→43.51, English42.05→47.27, math/code14.36→30.79;
standard38.77→38.89, DFM33.35→38.22, EuroEval32.87→41.87. At50K overall
21.47→25.32. Core task counts match. These are historical checkpoint comparisons,
not causal attribution: stored additive configuration has BP8/warmup0, while
cross-state has BP2→8 warmup50000, and serving versions differ. Do not describe
this as a pure residual-versus-cross-attention ablation or a convergence result.

### BP-warmup comparison correction (2026-11-23)

Supersedes the earlier claim that the additive B comparison did not use BP
warmup. The original resolved-config.yaml and preparation.json under
logs/training/B_dfm11_prefixlm_lrauto_bpwarmup_20261111 explicitly prove
BPmin2,max8,ratio50000/393732 and bp_warmup_steps50000, with lr_auto=true,
PrefixLM,target_only=true,globalbatch262144,GAS1,seed0,LR3e-4 and LRwarmup5000.
The scheduler50K launch command independently confirms these settings.
Later checkpoint-directory all_config.yaml reflected different settings and
must not be used to infer historical warmup. The previously compared scores
already belong to this warmup run; the numbers stand, but the warmup caveat
was wrong. At100K cross-state vs warmup additive:31.92vs26.98 overall;
43.51vs36.49 Danish;47.27vs42.05 English;30.79vs14.36 math/code.
This is the closest available residual-addition comparator. Historical serving
versions and single-run variability remain limitations; BP warmup is not a
confound for this comparison. Report HTML disclaimer corrected accordingly.

### 150K results (2026-11-23)

Rebuilt scores from441 completed task summaries; verified DFM/standard input
paths belong to the150K cross-state checkpoint. All nine averages are done;
50-language population coverage is396/396 metrics. Evidence:
`logs/analysis/cross-state-150k-20261123/all-evals.json` and `additive.json`.
Cross-attention headline overall31.94 versus31.92 at100K and matched additive
PrefixLM/BP-warmup31.06 at150K. Gains over100K: Danish43.51→47.56,
English47.27→51.68, standard38.89→45.07, EuroEval41.87→44.46,
50-language23.53→25.55. DFM aggregate regresses38.22→35.85 and MC9
44.67→32.94; overall is therefore essentially flat. Do not characterize this
as uniform improvement or attribute regressions to model quality without
checking response/scoring behavior. GSM8K49.58, MATH16.36, MMLU38.08 at150K.
Single-run historical baseline comparison retains serving-version caveats.

### 150K response/scorer audit (2026-11-23)

Inspected all1838 PIQA and1221 CommonsenseQA samples at100K and150K.
IDs, questions, choices, targets and complete prompts match across checkpoints;
all responses terminate normally (no token-limit truncation). The prompt uses
`ANSWER: $LETTER` (PIQA inserts a newline). At150K, literal dollar-wrapped
letters are rejected by the official choice scorer:1512/1838 PIQA responses
and880/1221 CommonsenseQA responses have no parsed answer. At100K these
counts are9 and0 respectively.

A separate conservative diagnostic accepts only an entire response matching
an optional `ANSWER:` prefix followed by exactly one dollar-wrapped valid
letter. Official artifacts and W&B scores were not changed. Diagnostic PIQA
is50.92% at100K versus50.38% at150K (official50.82→9.30); CommonsenseQA
is38.17→35.22% (official38.17→13.10). One malformed dollar response per
150K task remains invalid. Formatting explains most of the apparent collapse,
but not all behavior: PIQA goes from1744/1838 A answers to1818/1838 B answers;
CommonsenseQA chooses B716/1221 times at150K. Thus PIQA is chance-like at both
checkpoints; CommonsenseQA retains a2.95-point diagnostic decline. This is not
proof of a general capability collapse or an inference-kernel defect.
Evidence and diagnostic output:
`logs/analysis/cross-state-150k-20261123/response-audit/`.
Any parser/prompt revision must be versioned and applied to all comparison arms;
do not replace only the150K official scores with diagnostic rescoring.

### 200K results (2026-11-23)

Read-only report reconstruction verified441 task summaries and zero pending
aggregation jobs. Official overall37.25 (150K31.94), MC9 49.22 (32.94),
PIQA55.44 (9.30), CommonsenseQA42.83 (13.10). Scores recover, though raw
200K response-format/bias frequencies have not yet been audited. Danish49.69,
English53.71,standard48.28,DFM43.15,EuroEval46.34. Remote evidence:
`/var/tmp/cross-state-200k-20261123/all-evals.json`. Training observed207670
while DFM epoch2 was561575; all GPUs99–100% utilization.

### 250K status (2026-11-24)

441 task summaries and all nine averages complete. Reconstructed overall39.71,
Danish52.49,English54.53,math/code34.50,standard50.02,DFM45.96,EuroEval47.91.
Remote evidence:`/var/tmp/cross-state-250k-20261124/all-evals.json`. At03:25UTC
training was282025; DFM epoch2 was639790, both nodes99–100% GPU utilization.
DFM600K reconstructed with actual EuroEval producer root:overall40.37 versus
500K41.22; standard51.93 and DFM49.41 improve, but EuroEval43.20 and
math/code26.59 regress. Cause not audited. Local evidence:
`logs/analysis/bprefix-epoch2-progress-20261123/600k-scores.json`.

### 300K status (2026-11-24)

At06:17UTC, Mimir training309650; all441 task summaries and nine300K averages
complete. Reconstructed overall41.23 (250K39.71), Danish52.31,English56.66,
math/code31.19,standard51.68,DFM48.02,EuroEval47.76. Evidence:
`/var/tmp/cross-state-300k-20261124/all-evals.json`. DFM epoch2 training666380;
650K inference complete, CPU aggregation still active. Both nodes98–100% GPU
utilization. No claim of complete650K aggregates at this observation.
