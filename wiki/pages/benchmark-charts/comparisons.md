---
type: Runbook
title: Checkpoint comparisons and evaluation archives
description: Checkpoint comparisons and evaluation archives for Benchmark Charts.
tags: [evaluation, benchmarks, charts]
status: stable
last_updated: 2026-12-14
confidence: high
---

# Checkpoint comparisons and evaluation archives

[Back to Benchmark Charts](../benchmark-charts.md)

### Fast checkpoint comparison regeneration — 2026-11-29

Run from the repository root:

```bash
/home/ucloud/miniforge3/envs/hrm/bin/python scripts/regenerate_model_comparison.py
```

Outputs: `logs/analysis/model-comparison-latest/comparison.md`, `.csv`, and
`.json`. Defaults to the latest three complete checkpoints per live model,
plus completed epoch boundaries and pinned reference/paper rows. Use
`--recent 0` for every available live checkpoint, `--recent 1` for latest only,
`--local-only` to query only DFM, and `--mimir-port PORT` after an endpoint change.
`--output-dir`, `--database`, `--mimir-database`, `--mimir-root`, and
`--mimir-python` support relocated installations.

The script queries semantic aggregate rows in each node's read-only SQLite
scheduler and follows those rows' publication logs to exact W&B history files.
It does not scan the entire W&B directory, launch evaluations, contact the W&B
API, or touch GPUs. Only an atomic history record with identical headline/suite
checkpoint steps, all seven finite scores, and expected17/15/4 headline and
8/30/18 suite task counts is accepted. Conflicting records are omitted with a
warning. Source-file identity/size/mtime cache entries live under
`logs/analysis/model-comparison-cache/`; scheduler status and new rows are checked
on every run. A first two-node scan took about4seconds in the November29 test.

Reached checkpoints without verified aggregates are explicitly reported,
including their block status counts; future scheduled checkpoints are not
misrepresented as failures. Remote failure is reported with a nonzero exit,
without substituting stale live scores. All per-node timings, provenance,
source errors, and collected live rows are retained in the JSON. Logged optimizer
progress is explicitly distinguished from GPU-health verification.

`config/model_comparison_baselines.json` pins previously verified original-Mini,
epoch1/epoch3, fullv1.8 and historical-paper results. These references do not
silently advance: in particular Micro's paper-task subset remains300K until a
new complete paper subset is evaluated. Fullv1.8's mismatched suite checkpoint
remains omitted. Tests cover mismatched steps/counts, nonfinite scores, discovery,
cache invalidation, pending/missing results, epoch retention, and unreachable
Mimir. The script makes no recovery or scheduling changes.

2026-11-30: Supersedes the frozen Micro300K paper-row policy. The comparison
script now follows the latest verified Micro checkpoint, recomputing the seven
English and three math/code task means from exact epoch-suffixed metrics in
that checkpoint publisher's W&B summary. It never substitutes semantic-v1
means or older checkpoint scores. Danish stays unavailable until a matching
ten-task paper audit exists (including Daisy and Angry Tweets accuracy).
The pinned Micro baseline was removed; other historical small-model references
remain unchanged. Six tests pass, including checkpoint advancement without
stale-metric carryover.

2026-11-30 Micro450K paper subset completed: Daisy28/592=4.7297%,
Angry Tweets accuracy651/1047=62.1777%; equal mean of the ten original-paper
Danish task metrics40.6730%. The dynamic comparison row now reads
Danish40.67 / English58.67 / math-code47.26. Both standalone datasets match
the300K input/target fingerprints exactly. Results live under
`logs/analysis/micro450k-paper-danish-20261130/result.json` on both nodes.
Future Micro50K blocks500K–1.10M and the named epoch3 checkpoint now include
Daisy, Angry Tweets accuracy and a CPU-only `micro-paper-subset` average job.
The latter depends on both raw archives and the regular semantic checkpoint
publisher, and does not gate training. `scripts/compute_micro_paper_subset.py`
checks complete sample counts, export identity, epoch-tagged metric coverage
and epoch checkpoint optimizer step; it writes the audit artifact consumed by
the table generator. These remain task/metric matched comparisons, not exact
reproductions of historical inference prompts/budgets across models.


## LFM2.5-350M qualification — 2026-11-30

The post-trained `LiquidAI/LFM2.5-350M` checkpoint downloaded without a gate,
pinned at `9921cd4d82c0e3986887aa4b376f9446729ef8a3`. DFM's existing
Transformers 5.12.1 loaded all weights and generated on CPU without upgrades
or remote model code. Exact unique parameter count is354483968. Its chat
 template works; loaded architecture is`Lfm2ForCausalLM`, already registered
in installed vLLM0.23.1rc1.dev102+ga46abb7ae. GPU serving remains unqualified;
no production GPU was used or training interrupted. CPU smoke answered7+8
correctly but incorrectly identified Denmark's capital as Oslo; these two
prompts establish execution only, not benchmark quality. Receipt:
`logs/analysis/lfm25-350m-qualification-20261130/smoke.json`.
The pinned config advertises128000 positions whereas the official model card
states32768 context; use the documented32768 ceiling for qualification.
Source: https://huggingface.co/LiquidAI/LFM2.5-350M .
Confidence: high for local execution; GPU evaluation readiness remains unverified.
Mimir SSH on port2623 timed out twice during this check, so remote stack and
training health could not be verified.

2026-11-30 migration correction: Micro epoch3 paper scoring now binds its step
to the actual native epoch checkpoint during finalization, superseding the
earlier fixed1139289 estimate. See [migration journal](../training-continuity-recovery-nov2026.md#micro-migration-from-gpu-less-mimir-to-dfm--2026-11-30).

### OpenEuroLLM Prelude evaluation feasibility — 2026-11-30

HF API/config inspection found public, ungated 9B Qwen3ForCausalLM inference
weights for `openeurollm/prelude-base` (bc971693b7c3a0928d88aaac758aa56f9ff20b72),
`Prelude-SFT-Propella-Excellent-v0.2` (5daebfa0c217444383ddb6403cfd80612e3f4ab8),
`Prelude-Marianna-midtrain-SFT-Propella-Excellent-v0.2`
(60664f28d2980eb34d4c36d139b667f76c0cb3e5), and `prelude-long`
(29ad1028b7166b2bb615c417aa17f806db181afc). The local vLLM registry in
`/work/dfm/vllm/vllm/model_executor/models/registry.py` supports Qwen3ForCausalLM.
Architecture compatibility is verified; GPU inference has not been smoke-tested.
About18.19GB BF16 weights should comfortably fit a dedicated B200 with bounded
context/KV cache. Do not infer room alongside the live eight-GPU Micro trainer.

The [Propella v0.2 card](https://huggingface.co/openeurollm/Prelude-SFT-Propella-Excellent-v0.2)
and Marianna variant describe thinking-conditioned SFT; their chat template is a
separate `chat_template.jinja`, not a tokenizer_config.json field. Compare
non-thinking and thinking explicitly. The
[EU Synthetic SFT repository](https://huggingface.co/openeurollm/Prelude-9B-EU-Synthetic-SFT)
has no weights on main: select a named experiment branch and pin its commit.
The [base card](https://huggingface.co/openeurollm/prelude-base) describes10T-token
pretraining and is not an instruction-tuned comparator. No evaluation jobs were
queued during this availability/feasibility inspection.

2026-11-30 migration update: comparison defaults now use Mimir port2380 and
`/var/tmp/mini-helpful-migrated-20261130/jobs.sqlite` for Mini-Helpful; Micro is
local on DFM. Training progress resolves the scheduler's control root rather
than assuming every run uses `logs/training/<run>/control`. Seven comparison
regression tests pass. Historical checkpoints remain read from their original
DFM artifacts; transferred pending rows do not fabricate completed scores.

### Prelude with one target-only DFM15 epoch — feasibility (2026-11-30)

User explicitly anticipates retokenizing a separate copy of full DFM15 for
Prelude. No corpus conversion or training was launched by this discussion.
Direct int64 sums of immutable epoch0 arrays under
`incoming/mimir-xl-20261015/data/sampled_dfm15/epoch_0` give408412700 sampled rows,
86754166928 prompt tokens and47762463806 response tokens:134516630734 combined,
35.5067% supervised. These are the existing Mimir-tokenizer counts, not a Prelude
retokenization forecast. Runtime input count subtracts one token per row.
Preserve source sampling/multiplicity, masks and native reasoning policy; adapt
structural chat markers, do not treat Mimir token IDs as Prelude IDs. Standard
causal attention with target-only labels is distinct from Mimir PrefixLM.

The provided HF `/openeurollm/prelude` URL redirects to `prelude-base` (9.095B,
Qwen3, BF16, pretrained10T). A full-weight HF/FSDP or ZeRO SFT path should fit
one8xB200 node; qualify batch/activation/logit memory in a disposable pilot.
Use fused/chunked target-only loss for the262K vocabulary; loss masking alone
is not a target-only head optimization. No HRM invocation-based LR scaling.
Training-only arithmetic at134.52B total tokens and hypothetical aggregate
60K/100K/150K tokens/s gives26.0/15.6/10.4days respectively, before retokenization,
evaluation and checkpoint overhead. These are scenarios, not measured Prelude
throughput; measure retokenization throughput and a100–300-update GPU pilot
before committing an ETA. The target tokenizer changes the actual epoch budget.

### GLM-5.4 loop-conversion precedent (2026-11-30)

[Z.ai's technical release](https://z.ai/blog/glm-5.4?lang=en) reports converting
pretrained GLM-5 through continued training, repeating28 middle layers twice.
It uses iteration-specific per-token residual-update gates to control activation
scale, shares first-pass sparse KV with a separate second-pass local window,
and reuses sparse attention indices. Exact gate initialization and a complete
conversion training recipe are not specified in the inspected release. For a
Prelude experiment this motivates adding gated updates to the proposed12-middle-
layers/two-pass baseline; dense Prelude attention does not directly inherit the
sparse-index optimization. This is a proposed ablation, not an implementation or
an established optimum. The earlier plain-residual recommendation should therefore
be treated as a baseline rather than the preferred sole conversion approach.

### Micro500K versus450K (2026-11-30)

Same semantic_v1 checkpoint aggregate: overall47.5239→47.5343,
Danish45.1301→51.6614 (17 tasks), English59.3034→62.8786 (15 tasks),
math/code43.0884→35.4224 (four tasks). Language metrics improved, but the
math/code decline left overall essentially flat. Separately, the ten-task
original-paper Danish subset improved40.6730→42.9014. These are distinct
aggregate definitions; do not substitute the paper subset for semantic_v1.
The450K source is its exact run summary with train_step450000;500K uses the
completed batched publication. Evidence and source paths:
`logs/training/prelude-mimir-sft-20261130/after550k/micro450k-500k-comparison.json`.

Excluding BFCL from the four-task math/code section and retaining equal
weighting of eight sections changes the450K→500K comparison: math/code
37.0111→46.1765 and overall46.7643→48.8786. BFCL itself fell61.32→3.16;
thus the earlier aggregate math/code decline is driven by BFCL, while the
other three tasks improve on average. This is a diagnostic exclusion, not
a change to published metric definitions. Receipt:
`logs/training/prelude-mimir-sft-20261130/after550k/micro450k-500k-without-bfcl.json`.


## Prelude low-LR50K historical subset — 2026-12-02

Archived comparison in `logs/analysis/prelude-low-50k-20261202/`:
`historical.py`, `historical-19.json`, `historical-19-per-task.csv`.
The external-model source is HRM-test's
`model_cards/mimir_v1_5/publish/comparison_per_task.csv`:7 English,3 math/code,
10 Danish tasks. This updated model-card metric set uses Angry Tweets macro-F1
and Nordjylland ROUGE1, not the original-paper accuracy/chrF variants.

Prelude base/50K have no Daisy result in the completed full campaign. The
comparison therefore removes Daisy from every model:7+3+9=19 tasks, with
explicit equal-task mean19 rather than a claimed20-task or semantic-v1
aggregate. Prelude50K:English75.60,math/code67.98,Danish9-task59.46,
mean19=66.75. Qwen3.5-9B:77.05,85.84,58.01,69.42;
Gemma4-E4B-thinking:72.26,82.17,59.74,67.89.

Scores are task/metric-aligned historical comparisons, not protocol-matched
reruns:prompts, sample populations (including EuroEval resampling for Angry
Tweets/HellaSwag-da), and generation limits differ. Prelude checkpoint-specific
merged files and epoch-tagged IFEval prompt_strict_acc were used; no unversioned
baseline leftovers or diagnostic answer normalization substituted. A true
complete20-task comparison still needs Prelude Daisy measurements.

The19-task table now includes Mimir v1.8 and sorts by English descending:
77.94 English,73.01 math/code,69.32 Danish9,73.08 mean19. Sources are
recorded per task in `historical-v18-sources.json`:3.85M epoch-tagged metrics
where available; HellaSwag-da uses the older epoch11.913198350886034 result
73.5546875 because the3.85M tagged value is absent. Do not silently use the
stale unversioned `.last` HellaSwag-da value56.953125 instead.


Micro750K semantic-v1 comparison (2026-12-02), exact checkpoint-local receipts
archived in `logs/analysis/micro750k-20261202/comparison.json`:700K→750K
overall49.77→49.65,standard62.28→62.33,DFM55.16→54.32,
EuroEval52.45→53.92,Danish55.22→54.49,English63.62→63.70,
math/code36.24→41.86. BBH accuracy43.38→22.13 is a notable regression
requiring answer-level audit before attributing it to reasoning loss; headline
flexolmo_extras38.52→31.06. The aggregate picture is mixed, broadly flat overall.


Mini-Helpful1.40M (2026-12-02):checkpoint-local semantic-v1 receipts in
`logs/analysis/mini1400k-20261202/comparison.json` show1.35M→1.40M overall
43.13→44.60,standard56.14→56.33,DFM46.34→48.58,EuroEval51.78→50.43,
Danish53.23→51.64,English59.02→57.73,math/code35.74→37.35.
DFM ARC-E48.82→65.32,ARC-C38.14→52.90,CommonsenseQA48.16→59.62;
these score changes alone do not distinguish answer-format from capability
changes. Overall remains0.84 points below frozen v1.8-Mini45.44.


Matching original v1.8-Mini checkpoints were recovered for1.35M and1.40M:
`wandb/run-20261108_181532-B-dfm15-gemma4-epoch1/files/wandb-summary.json`
and `wandb/run-20261108_231133-B-dfm15-gemma4-epoch1/files/wandb-summary.json`.
Both suite and headline step labels match. Archive:
`logs/analysis/mini1400k-20261202/original-matched.json`.
Original1.40M vs Helpful1.40M:overall45.10 vs44.60,English54.14 vs57.73,
Danish51.10 vs51.64,math/code43.28 vs37.35,EuroEval47.34 vs50.43.
Thus Helpful's matched-step overall gap is0.51 points, not the0.84-point gap
to the original run's final checkpoint. Original50K was separately located in
`wandb/run-20261103_105240-B-dfm15-gemma4-epoch1/files/wandb-summary.json`.

## Micro800K comparison — December3

Checkpoint-specific semantic-v1 averages are complete. The recovered DFM DB
reports2202 done and2 pending rows for800K; do not describe the whole block as
fully published. Source is the semantic-v1 average row's `local_metrics.json`,
with exact step800000. Archived alongside the750K reference in
`logs/analysis/micro800k-20261203/comparison.json`.

| Metric |750K |800K |
|---|---:|---:|
|Standard |62.33 |62.09 |
|DFM |54.32 |55.66 |
|EuroEval |53.92 |55.67 |
|Danish |54.49 |57.47 |
|English |63.70 |63.61 |
|Math/code |41.86 |44.04 |
|Overall |49.65 |50.98 |

Overall improves1.34 percentage points using unrounded values, Danish2.97
and math/code2.18. English is essentially flat. BBH rebounds22.13→44.87,
near700K's43.38; its750K dip remains unaudited, so this is not evidence that
all gains are broad capability growth. GSM8K75.89→76.42, MATH33.54→32.34,
HumanEval34.15→34.76. No significance claim from this checkpoint comparison.

Micro800K versus frozen v1.8-Mini epoch3:overall50.98 versus45.44
(+5.55 points unrounded),Danish57.47 versus50.99,English63.61 versus55.17,
math/code44.04 versus42.09. All seven displayed suite/domain aggregates exceed
Mini. Fullv1.8 remains ahead:overall69.90,Danish71.19,English77.58,math/code75.78.
Reference provenance remains mixed for fullv1.8:headline3.8M, suites3,768,319;
mark those suite values explicitly rather than calling them same-checkpoint
results. Table archive: `logs/analysis/micro800k-20261203/release-comparison.json`.

### Micro800K on the historical19-task comparison

Reused the same19-task mapping as Prelude50K (7 English,3 math/code,9 Danish;
Daisy excluded). Micro800K uses exact800K `raw_metrics`; values and historical
references are archived in `logs/analysis/micro800k-20261203/historical-19.json`.
English60.49,math/code47.84,Danish52.49,equal-task mean54.70. This is a different
aggregation from semantic-v1, not a contradiction of its50.98 overall score.
Micro exceeds Qwen3.5-2B (48.02 mean),SmolLM3-3B(49.02),Apertus8B(53.59),
and narrowly Gemma4E2B(54.45) in mean19; it trails these stronger math/code
models where applicable. English is near EuroLLM9B60.61 and below SmolLM3-3B63.08.
Retain historical protocol caveats and the archived metric choices:Angry Tweets
macro-F1 and Nordjylland ROUGE1 differ from the original-paper accuracy/chrF.
No significance or exact protocol-matched superiority claim follows.

### Micro850K versus800K (2026-12-03)

Exact850K semantic-v1 checkpoint averages are complete. Archived comparison:
`logs/analysis/micro850k-20261203/comparison.json`, preserving the same original
v1.8-Mini and v1.8 references as800K. 800K→850K: overall50.98→51.28,
Danish57.47→55.28, English63.61→63.92, math/code44.04→46.54;
standard62.09→62.73, DFM55.66→55.45, EuroEval55.67→54.76.
Thus a small overall gain with stronger math/code but a Danish regression.
850K exceeds original Mini in all seven aggregate rows but remains belowv1.8.
Reference caveat unchanged: v1.8 suite aggregates are from3768319, while its
headline/domain aggregates are from3800000; do not call them one exact checkpoint.

### Prelude low-LR quick suite through75K (2026-12-03)

Complete16-task table at every5K from0–75K archived in
`logs/analysis/prelude-low-through75k-20261203/{results.json,results.csv,table.txt}`.
Historical0–25K and50K values/reference reuse the prior checked quick table;
new30/35/40/45/55/60/65/70/75K values come from checkpoint-local merged metrics
on Mimir. All144 new task aggregates are present. Metrics are accuracy except
TriviaQA F1, all expressed as percent. Baseline zeros are stored scores, not
missing-value placeholders.75K: MMLU69.75,GSM8K84.91,HellaSwag86.39,
TriviaQA F1 51.48,CommonsenseQA83.62,Trivia-et29.17. Results show a30K dip
in GSM8K74.15 and TriviaQA45.81; cause is not established by this table.

Micro900K semantic-v1 averages completed: standard63.21,DFM54.71,EuroEval54.85,
Danish56.36,English64.03,math/code38.62,overall50.44. Exact checkpoint source
and850K/release comparison saved in `logs/analysis/micro900k-20261203/comparison.json`.
The math/code headline contains GSM8K,MATH,HumanEval andBFCL; its drop must not
be described as broad math/code regression: GSM8K75.59→78.54,MATH34.04→34.08,
HumanEval37.80→37.20. The remaining driver isBFCL; underlying cause unaudited.

Micro950K (December4): exact semantic-v1 aggregates complete, archived in
`logs/analysis/micro950k-20261204/comparison.json`. Overall50.94 versus900K50.44
and850K51.28; Danish57.40,English63.35,Math/Code39.71. BFCL recovers only
partially4.64→9.80 (850K38.72); cause remains unaudited. GSM8K78.54→77.48,
MATH34.08→35.58,HumanEval37.20→35.98. Original Mini/v1.8 references unchanged.

### Apertus v1.5 8B full evaluation (2026-12-05)

The full DFM evaluation plan under `logs/scheduler/external-apertus-v1.5-8b-dfm-full` uses the Swiss AI checkpoint at revision `ef4bbc54d6fe658bc782280ff9f3b53a10a9758f`. The October validation run recorded successful text inference with the upstream Apertus 1.5 Apptainer runtime, native chat template and deliberation disabled. Its model files persist under `/work/dfm/euroeval-runs/nordic-apertus-18.2-validation/models/Apertus-v1.5-8B`. Its original runtime lived in temporary storage. The December campaign rebuilds that runtime in `/var/tmp/apertus-dfm-full` and uses the upstream `apertus` tool parser. The preparation, CPU check and handoff scripts live in `logs/repairs/apertus-after-retention-20261205`. Results require a completed publication for this run.

The rebuilt runtime passed CPU validation on December 5, including architecture registration, presence of all indexed weight shards, and native prompt rendering with deliberation disabled. The relocated Apptainer installation resolves its session mount through `/tmp/euroeval-container-setup/session`. Recreate that directory on a fresh instance before invoking the wrapper.

Apertus v1.5 70B follows the 8B campaign using a separate full plan and revision `94888dd0db53f674b4c5304c1b726a7783d21393`. Its CPU check passed with the same upstream runtime. The 70B generator uses the previously exercised one-GPU replica layout and 4,096 batched tokens per engine iteration. The controller and qualification files are under `logs/repairs/apertus-70b-after-8b-20261205`.

During the December 5 Qwen 3.5 9B run, four replicas reported 100% GPU utilization and thousands of queued requests while their generation-token and request-completion counters stayed flat. The vLLM throughput logs confirmed 25–40 minutes without output. Recycling only those confirmed-stalled engine children left the scheduler and healthy replicas live. The scheduler reclaimed 57 inference rows for retry. Check per-replica token counters alongside scheduler totals before estimating time remaining.

For the released Google Gemma 4 E4B-IT snapshot `ee0ef6023621cff504d758262d4e04895a5af4a2`, the Micro migration serving wrapper's Transformers overlay raised `AmbiguousGlobalPerLayerAttributeError` on vLLM startup. The installed hrm Transformers resolves the sliding and full attention head dimensions as 256 and 512. The serving wrapper now selects the installed hrm pair for that exact snapshot. The generator advanced past model configuration on December 5.

The installed pair then reached its first forward pass and exposed a second incompatibility: the selected FlashAttention implementation accepted head dimensions up to 256, while this model's full-attention layers use 512. The exact-snapshot wrapper selects `TRITON_ATTN`, matching the prior Gemma semantic evaluation recipe. Check successful generation after startup when qualifying this combination.

The combined Gemma/Mimir plan inherited a Mimir epoch-2 teardown that became ready with 340 Mimir inference jobs still eligible. The SQLite runner treats teardown as exclusive and stops replenishing clients until every active client drains, including unrelated Gemma clients. Adding the outstanding Mimir inference jobs as terminal dependencies of that pending teardown released the queue; the scheduler immediately claimed 93 Mimir shards. Inspect ready teardown rows when compute is underfilled despite eligible work.

The separate Gemma teardown also became exclusive with 234 Mimir inference jobs pending. Its dependency repair restored dispatch. Both pending Apertus plans received terminal inference dependencies on their teardown rows, excluding any inference descendants to preserve acyclicity. Their TSV mirrors and SQLite backups were refreshed.

Mimir RL step 600 is an internal RL checkpoint. Its retention publication manifest inherited an invalid external-HF revision field. The local publication was repaired against the serving export's provenance (step 600, eight actor ranks, global_step_600/actor), yielding 5,174 metrics from all 450 artifacts. The full overall scores were 69.09% for Mimir RL step 600 and 69.42% for Gemma 4 E4B-IT with thinking disabled.

For the Apertus 1.5 container on B200, the full-eval scheduler's explicit FLASH_ATTN selection failed during startup because its CuTe implementation could not import TmaTrait. The shared Apertus serving wrapper now selects FLASHINFER, matching the October validation. On December 5 the replacement 8B engine reached FlashInfer autotuning. Staged Hugging Face local directories have download revision receipts under .cache/huggingface/download. The local checkpoint publisher accepts these for indexed snapshots after checking the shard files and revision receipts for all staged files.

The December 5 Apertus v1.5 8B run finished all 1,045 evaluation jobs. Its local publication validates 5,174 metrics from all 450 manifest inputs. The semantic-v1 overall was 63.23%, compared with 69.42% for Gemma 4 E4B-IT and 69.09% for Mimir RL step 600 under the same aggregate. The scheduler admitted the first nine Apertus 70B jobs after 8B inference completed.

On December 6 the DFM full-evaluation queue was extended after Apertus v1.5 70B with Ministral 3 8B Instruct 2512 BF16 (fb3313d27dd71163eb24636a1845883489b542f2), then Mistral Small 3.2 24B Instruct 2506 (95a6d26c4bfb886c58daf9d3f7332c857cb27b43). Each isolated plan contains 1,045 inference jobs and uses the native Mistral tokenizer and tool parser. CPU preflight checked both indexed HF weight sets and tokenizers. The handoff scripts under logs/repairs/mistral-full-20261206 wait for the preceding inference jobs to reach terminal status and for GPU memory to drain.

The December 6 queue above was superseded before either evaluation started. The active handoff order is Apertus 70B → Mistral Small 4 119B (6.5B active, native FP8 revision 7ecb947bde3885a67436a956c76681660eb32456) → Ministral 3 14B Instruct BF16 (e4cc03482199411cf0051723b3303e2c6a93c8b6). Both replacements passed CPU weight-index and tokenizer checks. Each has 1,045 inference jobs. The controllers live under logs/repairs/mistral-replacement-20261206. Small 4 uses automatic attention-backend selection on B200 because the installed FLASH_ATTN_MLA backend supports compute capability major 9 only.

On December 6 the four Prelude low-LR 200K generative Talemåder shards (0, 1, 3 and 7) that had failed GPU admission were replayed on Mimir2. The replay verified 404 samples without errors. All 1,045 inference jobs then completed, and the 450-input publication gives semantic-v1 overall 70.97% and generative Talemåder v2 accuracy 62.07%. The 16-rank trainer saved a regular checkpoint at 216,250 before the replay. CUDA offload failed on node 1 at rank 8. The scheduler resumed from the verified disk checkpoint and passed 216,266. The replay receipts and scheduler recovery scripts are in the Mimir2 run's retry-200k-talemaader directory.

The December 6 section-weighted comparison (superseded later that day for overlap-filtered Overall) was reproducible with `python scripts/compare_overlap_filtered_evals.py` from DFM. It reads the [scored-item overlap audit](../dfm15-plan/contaminated-evaluation-datasets-2026-12-06.md), excludes each listed suite/task in full, and recalculates semantic-v1 from task metrics. Overall retains eight equally weighted sections. After removing MMLU-Pro and AGIEval, BBH alone supplies the FlexOLMo extras section. Mimir v1.8 uses the historical headline checkpoint at 3.8M and suite checkpoint at 3,768,319. Filtered overall scores for Prelude 150K and 200K are 71.37% and 71.35%, respectively.

December 6 follow-up: the installed vLLM resolved the Hugging Face Small 4 wrapper but failed to select the nested text architecture. Its native Mistral configuration adapter reads the pinned params.json and resolves Small 4 to PixtralForConditionalGeneration with MistralLarge3ForCausalLM, and Ministral 14B to the same wrapper with MistralForCausalLM. Both pinned releases now have their native consolidated weights staged and checked. Serving with this route requires both --config-format mistral and --load-format mistral. CPU architecture resolution alone does not establish successful inference.

On the DFM B200 node, Small 4 loaded 112.43 GiB of weights before FlashInfer MLA failed during kernel initialization because it could not locate nvcc. The node-local CUDA 13.0 toolkit at `/var/tmp/apertus-dfm-full/runtime/usr/local/cuda-13.0` compiled a standalone `sm_100` kernel. Set the scheduler job metadata field `cuda_home` to this toolkit path to expose its compiler and libraries to the server.

On December 6 the requested overlap-filtered Overall definition changed to an equal-weight macro-average of all retained suite/task evaluations. The comparison script selects one primary metric per merged benchmark artifact, removes six audited tasks from 441, and requires complete coverage of the remaining 435. Language-specific editions each count once. The historical domain and suite rows retain their existing definitions. The historical Mimir suite reference supplies 51 of the 435 scores, so it has no comparable full Overall in this table. Run `python scripts/compare_overlap_filtered_evals.py --include-small-4` to include Mistral Small 4.

The earlier 51/435 Mimir coverage finding is superseded. On December 6 the 3.8M publisher metadata identified the missing archive on Mimir2 at `logs/scheduler/dfm12_XL_epoch11_noidentity/wave34/step_3800000`, including its DFM and EuroEval outputs. Together with the dfm15_XL base, dfm13_multilingual, dfm14_extension and andersen_xl_backfill outputs at step 3800000, these supply all 435 retained primary scores. Mimir v1.8 scores 73.04% on the filtered macro-average entirely from 3.8M. The script now uses 3.8M for the historical suite rows as well. Add `--include-small-4 --include-apertus` to include Small 4 and both Apertus v1.5 sizes.

The completed December 6 audit supersedes the six-edition exclusion list above. The comparison now resolves every current audited suite/task against the full benchmark catalog. The current table removes 31 entire editions, leaving 410 of 441 for Overall. All eight models in the Apertus comparison have complete coverage, including Mimir at 3.8M.

## Public checkpoint evaluation archives (December 9, 2026)

See the [checkpoint evaluation archive](../mimir-checkpoint-evaluation-archive.md) for per-release coverage, recovered results and model-card comparison protocols.

See the [Prelude paired regression audit](../prelude-dfm15-sft/paired-regression.md) for checkpoint trajectories and replay results.

## Prelude 250K task families, December 13

On the historical 439-score population excluding BFCL and generative-talemaader, decontaminated 250K scored 71.62 versus 71.83 at 200K and 73.50 for contaminated 250K. The 33 EuroEval NER tasks averaged 48.22 at decontaminated 50K, 34.86 at 100K and 36.98 at 250K versus 51.71 for contaminated 250K. This family accounts for about 1.11 points of the total gap at 250K. The 200K to 250K decline instead came mainly from linguistic acceptability and commonsense reasoning. The 260 EuroEval scores, 71 DaLA classification scores, 71 DaLA correction scores, 29 other DFM scores and eight standard scores partition this population. Domain headlines overlap these groups.
