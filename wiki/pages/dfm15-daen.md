---
type: Runbook
title: DFM15 Danish and English derivative
description: Source selection, mixture-aware tokenizer reduction, and isolated CPU retokenization of final DFM15.
status: draft
last_updated: 2026-11-26
confidence: high
---
# DFM15-daen

On 2026-11-24 the user requested all Danish/English content inherited by DFM15,
excluding other-language material. Translation is restricted to DA↔EN, not
English or Danish paired with a third language. This covers the whole mixture,
not just the [DFM11→15 delta](dfm11-to-dfm15-en-da-delta.md).

The earlier request not to tokenize was superseded by explicit authorization
to prepare the selection, fit a 65,536-entry tokenizer to representative prose,
math, code, tools, structured output and reasoning, and tokenize with **64 CPU
workers**. The user clarified that the intended target is **DFM15-daen**, not
the DFM11-daen spelling in the initial numbered request.

## Inputs and preservation

Final input: `incoming/mimir-xl-20261015/data/sampled_dfm15`. It contains three
sampled epochs, native reasoning repairs, registered additions, and both later
math-answer conditioning cohorts. Its backing array contains 264,134,952,845
tokens; stored tokens include unused source reservoirs and must not be confused
with sampled per-epoch token exposure.

`scripts/prepare_daen_sources.py` verifies contiguous source boundaries against
each inherited sampled store and the conditioning receipts. The initial
inventory has 38,895 ranges. The initial composition-only decisions (8,260
DA/EN, 9,925 excluded, 20,710 requiring row checks) were superseded during
preparation by local published package language declarations and explicit
DFM13/14 language-package identities. The resulting decisions are 9,448
DA/EN, 19,222 excluded, and 10,225 requiring row checks. These are **storage
ranges, not example counts**. Intermediate evidence is preserved alongside the
final inventory. In particular, English symbolic math must not be discarded
because equations are unclassifiable by a prose language detector.
The inventory is `data/dfm15-daen/v1/sources.json`.

**Superseded on 2026-11-24 by the source-pool correction below:** the initial
retokenization reads the final sampled prompt/response slices, retaining the
rendered tools, reasoning channels, formatting repairs, history, target mask
boundary, sampling multiplicities and epoch order. It never re-renders old raw
sources or silently truncates longer examples. The result is isolated tokenized
shards; production/training configuration is not changed.

## Language selection limitations

Explicit source-language evidence and translation endpoints take precedence.
Mixed/unclassified sources use `scripts/daen_language.py` with Lingua, checking
natural-language sections of the rendered conversation. Tool-call grammar and
fenced code are not treated as natural-language prose. System scaffolding alone
cannot admit a row. Ambiguous language and unresolved translation endpoints are
withheld with recorded reasons, rather than silently called English.

This is heuristic screening, not human language certification. Short responses,
code and multilingual quotations can remain difficult. Counts of withheld rows
must accompany any claim of coverage; source inclusion alone does not establish
complete recovery of all eligible DA/EN examples.

## Tokenizer and execution

`scripts/build_daen_mixture_tokenizer.py` samples actual final epoch-0 occurrences,
deduplicates repeated targets, stratifies by task category, and holds out source
groups. Category floors prevent the large prose mixture from eliminating smaller
technical categories. Calibration and heldout counts are frozen in the receipt.

Selection preserves all original added tokens, all byte-fallback tokens, all
special markers in both native chat templates, and original lexical pieces for
roles/tool-schema fields. BPE ancestry is retained. Validation checks dense IDs,
atomic special markers and exact decoded-text round trips. The final DFM15 chat
template and repaired-source native template have the same SHA-256:
`dd2ee955c6d6808406a058518ca50c922a184f46ffbe8eaa508bf68d9f012958`.

`scripts/tokenize_dfm15_daen.py` uses 64 workers, immutable run-contract pins,
atomic per-shard completion receipts, and hash-checked restart reuse. It stores
original epoch row numbers, source IDs and selection outcomes. Longer reduced
tokenizations remain intact and are counted separately; any later context-length
policy is a separate operation.

Initial verification: 16 targeted tests passed in
`tests/test_daen_preparation.py`. Full tokenizer metrics and launch/completion
status are recorded below as they become available. Historical datasets remain
unchanged. Existing repository-wide OKF size/link failures are separate from
this derivative.

Three exact token-equality probes per source passed for 320 sources, stratified
across DFM11–15 (`range-probes.json`). These supplement boundary totals; they
are not a full backing-payload hash comparison. OKF validation retained the
two existing oversized-page errors and 14 unresolved-link warnings; it reported
no new page/index error for this addition.

## Initial epoch-based attempt (superseded)

The source policy and tokenizer are prepared. Tokenizer:
`data_io/trained_tokenizers/mimir_mini_dfm15_daen`. All 24 original added tokens
remain atomic; template delimiters, BPE ancestry and byte fallback are retained.
All 24,000 rendered sample examples round-trip exactly. HF tokenizer loading,
direct/thinking template round trips and original EOS meaning passed: the
configured EOS remains `<turn|>`, now ID 16. No model checkpoint was resized.

Heldout overhead relative to the original 262,144-token vocabulary:

| Category | Heldout rows | Previous DA/EN reduction | Mixture reduction |
| --- | ---: | ---: | ---: |
| Code | 29 | 5.009% | 1.332% |
| Math | 63 | 0.027% | 0.090% |
| Prose | 1,352 | 2.801% | 2.345% |
| Reasoning | 491 | 8.476% | 2.225% |
| Structured output | 2,145 | 3.629% | 2.092% |
| Tools | 1,211 | 7.541% | 0.644% |

These source-disjoint measurements are descriptive, particularly the small
code/math holdouts. The fitting rule balances language/task strata; it does
not claim an optimal full-epoch token-weighted vocabulary. See `sample.json`,
`sample-receipt.json`, `tokenizer-comparison.json`, `tokenizer-integration.json`
under `data/dfm15-daen/v1`, and the tokenizer's `pruning-receipt.json`.

A separate real-data smoke run inspected 100 original occurrences: 45 were
excluded by source, 5 withheld by language screening, and 50 retained. All 50
retained prompts/responses matched the original decoded text exactly across
the supervision boundary; restart receipt validation passed. This is a smoke
check, not the final corpus selection rate.

Full three-epoch CPU retokenization launched detached on 2026-11-24 with
64 workers, parent PID `3606387`. Command:

```bash
setsid env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  TOKENIZERS_PARALLELISM=false PYTHONPATH=. \
  /home/ucloud/miniforge3/envs/hrm/bin/python scripts/tokenize_dfm15_daen.py \
  --workers 64 > data/dfm15-daen/v1/tokenization.log 2>&1 < /dev/null &
```

Monitor `progress.json` and `tokenization.log` in that directory. Completion
requires `tokenized-ready.json`; a running PID or partial shards do not imply a
finished dataset. Completed shards are hash-verified on restart. Output retains
longer reduced-tokenizer examples intact and records their counts. Existing
DFM15, tokenizers, GPU jobs and training admission remain unchanged.

Launch verification: all 64 worker processes were present. After approximately
144 seconds, 130 complete shards covered 3,250,000 original occurrences and
retained 1,806,243 occurrences / 788,321,764 new tokens. There were 2,491 retained
occurrences above 4,097 tokens. These are an early progress snapshot, not final
corpus totals. Native tool declarations/calls/responses plus explicit thought
channel rendering also passed the tokenizer integration check.

## Current work: reusable source pool, not sampled epochs

On 2026-11-24 the user clarified that all selected datasets/subsets must be
tokenized in the usual per-source layout, supporting any number of later
training epochs. The initial three-epoch approach was an implementation error:
it repeated tokenization and could miss source rows never sampled in those
epochs. Its prior ETA described that superseded job, not the corrected build.

The old process group was stopped with SIGTERM; completed shards are preserved
as a reuse cache. Incomplete `.building` directories are never reused.
`data/dfm15-daen/v1/superseded-run.json` records the stop and progress snapshot.
The new tokenizer remains valid and unchanged.

Corrected output: `data/dfm15-daen/source-pool-v2/tokenized/<source-task>/`, with
the standard `tokens.npy`, `inst_start.npy`, `inst_len.npy`, `resp_start.npy`,
`resp_len.npy`, and `metadata.json`. `source_rows.npy` maps retained rows back
to original source ordinals. Selection outcomes and repair exclusions are also
recorded. No per-epoch copies or repetitions are created.

`scripts/prepare_daen_source_pool.py` selects 15,513 source tasks/shards with
433,003,298 reservoir rows before row-level filtering. It excludes disabled
sources (repeat zero or cap zero), non-DA/EN sources, superseded uncorrected
reasoning arrays, and the appended math-variant ranges as standalone datasets.
Native repair validity masks and fixed registered subset indices remain
effective. Exact math-conditioning replacements are applied to matching rows;
they are not added as independent duplicate examples. Per-file sampling caps
and repeats are preserved separately in `prefix_config.yaml`, not applied to
the tokenization pool. This builds on DFM15's already prepared source arrays;
it does not claim recovery of raw upstream rows discarded before those arrays
were created.

`scripts/index_daen_token_cache.py` verifies completed-shard hashes and builds
a pointer index. Reuse requires an exact match on all four original prompt/
response boundary fields, so a shortened sampled response cannot masquerade
as a complete source response. Duplicate epoch occurrences do not produce
duplicate source-pool rows. A missing or non-matching cache record is freshly
tokenized.

The user authorized **128 workers provided main memory stays below 2 TB**, and
explicitly preferred fresh tokenization over a slower cache. The new runner,
`scripts/tokenize_daen_source_pool.py`, therefore:

- Starts up to 128 workers with an 8-GB-per-worker dispatch reserve.
- Measures system memory as `MemTotal - MemAvailable`; the limit is
  2,000,000,000,000 bytes. Dispatch pauses at 85%, and workers clear caches and
  pause at 90%. This guard cannot constrain unrelated processes on the host.
- Does not wait for cache indexing: it starts fresh work and can attach the
  verified cache when ready. Indexing runs with idle I/O priority and nice 10.
- Benchmarks materialized cache reads/copies against exact fresh tokenization
  by language-policy/category/length bin. Reuse needs a measured 10% speed
  advantage. Slow bins are freshly tokenized; periodic probes and latency-spike
  checks update the choice. Timings and reuse/bypass counts are journaled.

Twenty-two targeted tests pass, covering full-reservoir retention despite
sampling caps/repeats, exact cache boundaries, replacement maps, repair masks,
restart receipts and slow-cache bypass. The new detached run launched with
parent PID `3878154`; all 128 worker processes were verified. Its initial
system-memory reading was approximately 508 GB, below the 2-TB guard.
Monitor `source-pool-v2/progress.json` and `run.log`; completion requires that
directory's `ready.json`. Future epoch sampling is a separate operation using
the standard sampler and the retained prefix policy.

**Superseded cache policy, 2026-11-24:** the user explicitly instructed dropping
the cache completely and performing normal tokenization. The source-pool run
was resumed with `--workers 128 --no-cache`, PID `3883806`. The first immediate
restart briefly encountered the previous workers' inherited file lock; the
verified restart followed after those workers exited. Completed per-source
outputs remain valid and are retained; the epoch cache is disabled and no longer
participates in tokenization. See `no-cache-decision.json`. The memory guard and
ordinary per-source output layout remain in effect. Cache experiments above are
historical, not the current workflow.

The user subsequently asked whether the whole DFM11 baseline is included with
DA/EN-only additions from DFM12–15. After clarification that DFM11 itself includes
other-language and third-language translation material, the user chose the
original plan: **DA/EN-only across DFM11–15**, not the entire multilingual DFM11
baseline. The existing source-pool manifest remains applicable.

## Sharded completion correction (2026-11-24)

The whole-source worker assignment above left five large sources running after
15,508 sources completed, wasting most of the 128 workers. It is superseded for
this remainder by `scripts/finish_daen_source_pool_sharded.py`: bounded 8,192-row
jobs on 128 workers, followed by ordered merges into the usual per-source arrays.
The original task identities, sampling caps/repeats, DA/EN selection and tokenizer
remain unchanged. No epoch cache is used.

The old process group was stopped before moving its partial outputs into
`source-pool-v2/sharded-work/original-partials`. Recovery verifies contiguous
indices and selection statuses and retains only checkpointed rows whose token
bytes persisted. Any incomplete buffered record is retokenized. Shard receipts
hash every output; merge checks complete nonoverlapping row coverage, token
boundaries and original row order. Prefix rejection reasons are reported as
preserved-prefix categories because the old checkpoint omitted detailed reasons.

The detached replacement launched with PID `13541`; monitor
`source-pool-v2/sharded-finish.log` and `progress.json`. Its plan and software
contract live in `sharded-work/`. The system-memory guard remains below the
2-TB user limit. Completion still requires `source-pool-v2/ready.json`.
All 27 targeted preparation/source-pool/shard tests pass, including buffered-tail
rollback, preservation of completed prefixes, ordered merges and gap rejection.

Launch verification: 624 shards cover 5,096,943 remaining rows after preserving
6,135,808 checkpointed source rows. All 128 workers were active and writing fresh
output; system memory was approximately 432 GB. Wiki validation still reports
the same two unrelated oversized pages and fourteen existing link warnings.

Completion verified on 2026-11-24: `source-pool-v2/ready.json` reports
`complete_reusable_tokenized_source_pool`; all 15,513 source completion receipts
exist. The pool retains 393,154,086 examples and 157,445,367,224 tokens from
433,003,298 source rows. There are 927,426 retained examples longer than 4,097
tokens. All 624 remainder shards and the ordered per-source merges completed.
This is the reusable tokenized reservoir; epoch sampling remains separate.

## H3/L5 cross-attention training preparation (2026-11-24)

The user selected **B cross-attention, H3/L5, BP18**, three sampled epochs,
and the next complete-run slot on either node. Preparation targets DFM after
Sandwich epoch 2, ahead of the pending Transformer PrefixLM epoch-2 run.
BP warmup remains 2→18 over the first 50K updates; `lr_auto=true`, full
three-epoch schedule, BF16 compute, FP32 FSDP parameters/optimizer/EMA,
GAS1, 262,144 global tokens, and packed PrefixLM target-only loss are retained.
The tokenizer is **`mimir_mini_dfm15_daen`**, not the earlier benchmark's
`mimir_mini_en_da`; both have 65,536 entries but are different vocabularies.

Sampling uses the completed `source-pool-v2` and its unchanged prefix policy,
seed0, context4097, three epochs, and 32 concatenation workers. Output is
`data/sampled_dfm15_daen`; preparation and validation receipts live under
`logs/data/dfm15-daen-three-epochs-20261124`.

The default training Python lacks the Mimir2 Transformers adapter. Serving
uses an isolated durable overlay under
`logs/deployment/dfm15-daen-cross-20261124`, copied from the previously qualified
cross-state adapter and backed by existing Mimir compiled dependencies.
Native/HF packed PrefixLM logits and cached decoding pass at H3/L5 and vocab
65,536. Projection packing and recurrent-cache tests pass; H3/L5 with six
layers per stack requires 126 nonoverlapping self/cross-attention cache slots.
This CPU verification is not a new H3/L5 vLLM GPU throughput qualification.
The earlier H3/L5 full-BP100-update training benchmark remains the memory
qualification; its cross-attention arm had only 2.75GiB minimum sampled free
memory, so the production margin is tight.

`conversion/convert_to_hf.py` now restores the original tokenizer special
strings and template for `template_mode=preserved_rendered_text`; BOS/EOS/PAD
are 2/16/0, with regex rewriting disabled. Tokenizer export round trips preserve
IDs. The epoch finalizer now preserves the actual epoch number instead of
hardcoding 1.0 when binding the exhausted checkpoint's actual optimizer step.

`scripts/prepare_dfm15_daen_cross.py` creates the full scheduler plan, deriving
aggregate roots from declared metric producers. The historical B50K template
had 749 artifact-flow issues, all removed by this preparation's root/reader
repair. The template's nested source preflight passes. Publication uses
`scripts/publish_dfm15_daen_cross.py`, an atomic transaction preserving active
claims, with full graph/artifact isolation and changed artifact-flow checks.
Only the pending successor's dependencies are edited; CPU publication never
gates training. The live publication receipt is authoritative for queue status.

**Published and verified (2026-11-24):** DFM now has 50,692 pending rows for
`bxattn-dfm15daen`: 22 regular 50K checkpoint blocks (50K through 1.1M) and
an exhausted `epoch_3` block, each with the full 2,204-row evaluation suite.
The first train marker inherits Sandwich epoch-2's GPU completion dependencies;
Transformer PrefixLM epoch 2 now waits on the new experiment's final GPU block.
One live training claim was preserved and the administrative lock is released.
The original Sandwich trainer continued advancing after publication.
Receipt: `logs/scheduler/dfm11_architecture_comparison_20261110/dfm15-daen-cross-20261124/publication.json`.

Each sampled epoch has 229,280,572 rows. Stored sampled tokens are
99,555,160,813 / 99,552,341,443 / 99,550,593,521, totaling 298,658,095,777.
All index bounds/lengths were scanned; index arrays were hashed; first/middle/
last token probes match all 15,513 source slices. The 157,445,367,224-token
backing reservoir was not fully hashed. The schedule estimate is 1,139,289
updates; training ends by natural three-epoch exhaustion, not that estimate.
Dataset completion receipt: `data/sampled_dfm15_daen/ready.json`.
All prepared rows pass nested-input preflight, artifact isolation and artifact
flow. The inspect_ai malformed-log/EOCD skip patch is present. HF/tokenizer,
projection/cache, epoch-finalizer and artifact-flow tests pass. OKF validation
still reports two pre-existing oversized concepts and fourteen old link warnings.

### Queue verification, 2026-11-25 03:29 CET

The H3/L5 run remains the first **enabled** DFM successor after Sandwich
 epoch 2, followed by Transformer48 PrefixLM epoch 2, Embla PrefixLM and
Embla-loop PrefixLM. Historical pending DFM mirrors of Mimir-owned experiments
and explicitly paused ablations must not be counted as enabled queue entries.
Both active trainers were advancing: DFM Sandwich at 478,360 and Mimir mixed
recurrence at 122,400. Mimir's 50K/100K evaluation blocks have completed all
metric work; only teardown rows remain pending. DFM's Sandwich 450K inference
finished, but `merge_ifeval` failed with `merge_ifeval_da_shards.py: ... required:
eval`, leaving averages/report pending. This reporting failure does not block
training; no queue or pause state was changed during this status inspection.

**Superseded later on 2026-11-25:** the Sandwich 450K reporting failure above
was repaired. All 32 successful IFEval shard logs (541 distinct scored samples)
belonged to the correct checkpoint-specific root, but had inherited nested
`step_100000` directories. Their actual checkpoint identity was checked against
the declared completed producers and HF export receipt. Outputs were moved to
canonical `step_450000` directories; old paths remain compatibility symlinks so
completed job receipts continue to resolve. The failed merge was rearmed through
the store, completed, and its metrics exactly match the independently computed
541-sample aggregate (final accuracy 0.48283329878985015). Downstream averages
resumed automatically. The same canonical-directory/compatibility-link repair
was prepared for all 224 IFEval shards at the seven remaining Sandwich
boundaries, after checking paired inference/export jobs are pending. No job
definitions, active claims, training gates, or pause states were changed.
Evidence: `logs/repairs/sandwich-450k-ifeval-20261125/`.
Final verification: all Sandwich 450K metric/average/report rows are now done;
only two teardown markers remain pending. `completion.json` records the final
scheduler status, with no administrative lock left behind.

### Revised handoff requested 2026-11-25

**Supersedes the complete-Sandwich-epoch-2 prerequisite above:** the user
requested that Sandwich B PrefixLM epoch 2 stop after its **500K evaluations**,
then switch directly to the already queued DFM15-daen B cross-attention
H3/L5/BP18 experiment. Preserve Sandwich's full original training schedule up
to that boundary; do not shorten its LR schedule or stop it before saving and
evaluating 500K. Later Sandwich training markers are explicitly user-paused.
The new run's GPU gate is the 500K block, while CPU averages/reporting continue
independently. The standard `disk_handoff_from` mechanism must verify the
regular 500K checkpoint and matching offload receipt before stopping the old
supervisor/ranks and launching the fresh cross-attention run. Its three epochs,
mixture tokenizer, BP warmup, `lr_auto=true`, and GAS1 configuration are unchanged.
Preparation, backup, and live-application evidence are under
`logs/repairs/sandwich-500k-cross-handoff-20261125/`; `applied.json` is the
publication receipt. Handoff safety tests (reject unoffloaded/resumed trainers,
stop only verified suspended predecessor) passed.
Live application verified: all six later Sandwich train markers are paused;
the new first train row has exactly the 1,047 500K GPU/wait/export dependencies
and a verified-offload disk handoff at step500000. The active 500K training
claim was preserved, and no administrative lock remains.

**Handoff completed, verified 2026-11-25 10:26 CET:** Sandwich 500K inference,
merges, averages and reporting are done (two teardown markers remain pending).
DFM is now training the fresh DFM15-daen H3/L5 cross-attention run, at step
46,085/1,139,289. BP warmup currently gives BP16, reaching BP18 at 50K.
Trailing 500/1,000/2,000-update wall-time windows measured 0.514/0.516/0.5155
seconds/update, including periodic checkpoint overhead; these are BP-warmup
measurements, not yet full-BP18 production timings. All eight GPUs were busy
at 98–100%, and the scheduler administrative lock was clear.

**Superseded by failure, 2026-11-25 11:16 CET:** the run progressed through
49,995 updates but failed around 11:02 CET when BP warmup reached BP18. The
traceback reports a 4GiB BF16 logits allocation `(32768,65536)` on GPU0 with
only 3.92GiB free (169.20GiB PyTorch allocated). Thus the earlier short-run
H3/L5 memory benchmark did not establish adequate production headroom through
this warmup transition. Only `checkpoint_state_ephemeral_step_49500.json` and
`fsdp2_ephemeral_step_49500` were present; no regular 50K checkpoint or 50K
evaluations were produced. All 23 cross-attention train markers became failed,
and terminal gates allowed Transformer48 PrefixLM epoch2 to start on DFM
(observed 395,985 updates). No recovery or queue mutation was performed during
this status inspection. Mimir mixed recurrence was healthy at 196,760; its
150K metric/report rows were complete (only two teardown markers pending).

### Conditional BP18 recovery and Transformer400K stop (2026-11-25)

The user requested a temporary suspension of Transformer48 epoch2 at **399K**,
qualification of the supervised-token head, and a stop after its **400K evals**.
If qualification passes, resume the cross-attention experiment after the 400K
GPU eval block; otherwise discuss alternatives during those evaluations.
All eight later Transformer train markers are now explicitly user-paused.
The retained active400K scheduler lease owns the temporary 399K offload;
these are disposable training replays, not CUDA fault tests. Existing supervisor
restoration is used, with owned holds and bounded worker timeouts; no second
recovery supervisor was started.

Evidence: `logs/analysis/bp18-selected-head-20261125/`. The first replay loaded
model/optimizer/EMA and the exact data cursor from `ephemeral_step_49500`, used
GAS1, BF16, original LR schedule and automatic module scaling, and forced BP18
for **520 updates through50020**. It passed all eight ranks, including finite
loss checks. Max-rank wall time after10 warmup updates averaged0.54957s; five
100-update windows were0.54295/0.55581/0.55378/0.55045/0.54437s. Maximum allocated
memory171.60GiB, reserved175.72GiB, minimum sampled physical free memory0.228GiB;
supervised fractions reached59.07%. This is still a tight memory margin.
A second fresh-process replay tests the actual BP17→BP18 warmup transition from
the same state and cursor. Production activation is conditional on that result.

Both qualification replays passed: the fresh warmup-transition replay used
identical packed-row cursors on all eight ranks, completed520 updates through
50020, and measured0.54187s/update over the20 updates after the BP18 transition.
Its peak allocated/reserved memory was171.28/174.59GiB, minimum sampled physical
free memory0.170GiB. This establishes short-run fit, not a generous memory
margin. Transformer was restored at399K with all eight original rank process
identities verified. Qualification changed no production weights or W&B history.
The approved continuation uses the original49500 checkpoint (not the disposable
qualification's updated state), with only `arch.target_head_only=true` added to
the production configuration. Publication waits for the existing400K training
claim to finish, so no claimed definition is edited. Its historical dependency
on the failed cross-attention chain must then be preserved in the repair receipt
and removed from the live completed-row DAG before rearming that same chain
downstream; otherwise it would create a dependency cycle. Existing400K GPU
evaluations remain the actual start gate; CPU publication remains independent.

**Continuation published and verified:** Transformer reached400K, completed its
regular checkpoint/offload, and GPU inference jobs started. The cross-attention
first train row now waits on the1,047 Transformer400K GPU/wait/export rows,
resumes `ephemeral_step_49500`, and uses the qualified selected-head config.
All23 previously cascade-failed training markers were rearmed. Prematurely
completed control rows were also rearmed; existing active claims were preserved.
All later Transformer train markers remain user-paused. The cross-attention
control root now has the existing retained-failure watchdog policy, preventing
another unexpected exit from silently releasing its training claim into a
successor experiment. Publication receipt:
`logs/analysis/bp18-selected-head-20261125/continuation-published.json`.
The temporary399K qualification holds are removed; no admin lock remains.
The upcoming Transformer400K IFEval paths were also normalized with recorded
compatibility links, avoiding the earlier stale nested checkpoint suffix.
Actual400K evaluation progress was verified before closing the handoff: eight
inference shards completed, further IFEval/EuroEval/standard jobs were running,
and no400K rows were failed. The first generator servers' EngineDeadError
messages occurred during logged `shared_idle_replacement` shutdown after their
completed tasks; they were not evidence of failed inference in this check.
Receipt: `logs/analysis/bp18-selected-head-20261125/eval-progress-verified.json`.

### User correction: advance on failure (2026-11-25)

**Supersedes the failure-retention choice above:** the user explicitly requires
GPUs to continue with a working experiment if a training run fails. Do not hold
an exited cross-attention trainer indefinitely. The enabled fallback is the
previously GPU-qualified GAS2 Embla PrefixLM run, followed by Embla-loop. Its
first training gate was moved from the explicitly stopped Transformer
epoch2 tail to cross-attention's terminal GPU block, so either normal completion
or failure can release the fallback. Existing Sandwich/Transformer stop requests
remain in effect. Evidence and disposable-database failure/healthy-state
simulation: `logs/repairs/advance-on-training-failure-20261125/`.

Verified publication at12:09 CET: the fallback dependency is live, cross-attention
failure retention is disabled, and disposable-database tests passed for both
failure dispatch and healthy-run priority. All121 active claims and explicit
training pauses were preserved. Receipt: `logs/repairs/advance-on-training-failure-20261125/applied.json`.

At12:26 CET the Transformer400K inference block was fully done (1,045/1,045).
Cross-attention had resumed from49.5K, saved its regular50K checkpoint with GAS1,
and entered its50K evaluation block. The monitor showed1,257 dependency-ready
rows:906 from cross-attention50K and351 from Transformer400K publication.
This is a new evaluation wave plus CPU publication backlog, not duplicate training
or a count of simultaneously runnable GPU jobs; resource admission is separate.

### Post-50K checkpoint failure (2026-11-25)

At13:27 CET cross-attention exited at50,500 during ephemeral DCP checkpoint
saving: `dist.gather_object` → NCCL gather raised `NCCL Error 1: unhandled cuda
error`. This differs from the earlier4GiB output-logit OOM; the root CUDA cause
is not established by this traceback. The selected-head run passed50K and its
full50K evaluation/merge/average/report block completed. Qualification through
50,020 did not cover the50,500 checkpoint operation. The authorized fallback
dispatched Embla PrefixLM, verified advancing past2,070 at15:04 CET with all
eight GPUs active. Later cross-attention training markers are cascade-failed;
they do not represent separate attempted failures. Preserve the regular50K
checkpoint and investigate checkpoint collectives before rearming the run.

Resume inspection after the user requested50.5K: `fsdp2_ephemeral_step_50500`
is empty, with no DCP `.metadata`, rank shards, or checkpoint-state sidecar.
It is not resumable; regular50K has `.metadata`, eight rank shards and its
state sidecar. Do not mistake the empty50.5K directory for a saved checkpoint.

### User-directed50K retry and Embla stop (2026-11-25)

User authorized resuming cross-attention from regular50K and immediately
stopping Embla as too slow. Both Embla variants must remain user-paused.
This supersedes the earlier Embla fallback selection: Transformer48 PrefixLM
epoch2 from its regular400K checkpoint is authorized as the fallback; its
next training marker must wait for the cross-attention terminal GPU chain,
not overtake a healthy cross-attention run. Sandwich remains paused.
Managed Embla stop was requested via its supervisor control root, with
scheduler admission temporarily locked for the dependency edit. Repair evidence:
`logs/repairs/resume-cross-50000-20261125/`.

Published and unlocked at15:10 CET; the new managed cross-attention launch
confirmed `sharded:step_50000` with step50,000 and exact batch replay.
All24 Embla training markers are explicitly paused. Transformer450K is blocked
behind cross-attention final GPU dependencies. Full candidate normalization,
graph validation, artifact isolation, affected artifact flow and job preflight
passed. The DFM14-specific continuation preflight is inapplicable here: it
requires the unrelated DFM14 installed-data receipt. User additionally set an
active goal to debug any recurring checkpoint failure and stay until100K.

At15:17 CET the fresh50K launch successfully saved50.5K and advanced beyond
50,525. Verified the completion sidecar and every DCP metadata storage extent
across all eight rank files. This retry did not reproduce the previous NCCL
save failure; no checkpoint-code change was made. Prior failure followed CUDA
offload/restore, whereas this save followed a fresh disk launch; that distinction
is a diagnostic lead, not a proven root cause. Receipt:
`logs/repairs/resume-cross-50000-20261125/checkpoint-50500-verified.json`.

Follow-up16:00 CET: the same fresh50K launch has passed55,050. Ten ephemeral
checkpoints (50.5K through55K) saved successfully, with all eight shard extents
and completion sidecars verified by the read-only segment observer. No further
NCCL/save failure has occurred so far;100K remains incomplete. Receipts are
`logs/repairs/resume-cross-50000-20261125/verified-*.json`; live observation is
`segment-observation.json` in that directory.

At16:46 CET the same launch passed60,030: all20 ephemeral saves from50.5K
through60K completed and passed eight-shard extent/sidecar checks. The segment
is20% complete, not yet100K; no checkpoint failure has recurred. Verification
receipts remain under `logs/repairs/resume-cross-50000-20261125/`.

At17:32 CET the same launch passed65,040: all30 ephemeral saves from50.5K
through65K completed and passed eight-shard extent/sidecar checks. No further
checkpoint failure has occurred. The50K→100K segment remains active (30%
complete); the full schedule and training configuration are unchanged.

At18:19 CET the same launch passed70,055: all40 ephemeral saves from50.5K
through70K completed and passed eight-shard extent/sidecar checks. No further
checkpoint failure has occurred. The50K→100K segment remains active (40%
complete), with the original full schedule and training configuration.

At19:05 CET the same launch reached75K: all50 ephemeral saves from50.5K
through75K have eight-shard extent/sidecar verification receipts. No further
checkpoint failure has occurred. The50K→100K segment is halfway complete;
100K completion and its evaluation handoff remain unverified and pending.

50K evaluation readback (2026-11-25): local W&B publisher snapshot
`wandb/run-20261125_140359-B-dfm15-daen-cross-H3L5-BP18-lrauto-bpwarmup-3epochs/files/wandb-summary.json`
records headline_v3 overall0.230203, Danish0.312558, English0.373256,
MC9 0.303060, Gen5 0.220333, Math2 0.134384, Code4 0.047366.
The talemaader-v2 successor is overall0.228106 and Danish0.295778; do
not mix these definitions when comparing runs. IFEval-da strict prompt
accuracy is0.194085 and strict instruction accuracy0.358124. HellaSwag
choice accuracy0.252539 is approximately chance, so this early checkpoint
does not yet demonstrate strong general reasoning. All values refer to50K
(epoch0.131661), not current training progress.

At19:52 CET the same launch passed80K. All60 ephemeral saves from50.5K
through80K have eight-shard extent/sidecar verification receipts; no further
checkpoint failure has occurred. The50K→100K segment is60% complete, with
100K completion and its evaluation handoff still pending.

### Matched residual-addition run on Mimir (authorized 2026-11-25)

The user requested a matched B H3/L5 BP18 residual-addition experiment after
Mimir's current B cycle PrefixLM epoch1 work. Preparation is under
`logs/repairs/mimir-daen-residual-20261125/` on both nodes. The new identity is
`B-dfm15-daen-residual-H3L5-BP18-lrauto-bpwarmup-3epochs`, scheduler prefix
`bresidual-dfm15daen`. Match the DFM cross run's three sampled epochs, 65,536
vocabulary, seed0, batch262144, GAS1, LR-auto, BP2→18 warmup ending50K,
FP32 training state and selected-token output head. Change only recurrent
cross-attention to residual addition, plus node/run paths. An isolated copy of
DFM's training code avoids modifying Mimir's active trainer.

Publication is pending full data transfer/runtime/plan preflight; do not describe
this as queued until the publication receipt exists. The initial serial transfer
was too slow and was stopped. `parallel_data.py` transfers compressed2GiB
chunks with24 workers into `.staging` files, verifies each SHA256 against the
sender and only renames arrays after all chunks succeed. This preserves the
exact sampled batches; no resampling is authorized. Training must follow the
current cycle run's final GPU evaluation chain in terminal dependency mode,
while CPU publication remains independent.

Preparation audit found Mimir's converter lacked the reduced-tokenizer
`preserved_rendered_text` export branch. The residual experiment therefore uses
an isolated copy of DFM's converter and inference loader via `export-python`;
existing production exports are unchanged. Mimir's inspect_ai log header
reader also lacked the concurrent-writer safeguard. Restored the verified
skip-unparsable-header implementation with an atomic replacement, syntax check,
and backup/receipt under the preparation directory (`eocd-patch.json`). The
five existing selected-token-head correctness tests pass. Candidate plan audit
covers50,692 rows/23 boundaries with zero path, isolation or flow errors;
publication still requires the data and runtime verification receipts.

Residual-export regression found during this preparation: the generic
`hrm_text` HF config builder did not copy BOS/EOS/PAD IDs for
`template_mode=preserved_rendered_text`; the cross-attention branch already
did. Fixed `conversion/convert_to_hf.py` to take those IDs from the preserved
tokenizer. The tokenizer export test now covers both residual and cross-state
configs; both pass, including BOS2/EOS16/PAD0 and native/HF token-ID equality.
The isolated Mimir exporter includes this fix. Do not infer a missing Mimir2
package is a residual serving failure: residual checkpoints use the existing
`hrm_text`/`HrmTextForCausalLM` backend, while cross-state checkpoints use Mimir2.

Publication completed on Mimir at21:46 CET (2026-11-25), superseding the
preparation-pending status above. All306 chunks/13 arrays transferred;
all12 index hashes,256 token probes and tokenizer hash passed. Runtime,
resolved config, source hashes and tokenizer round-trip passed. Inserted
50,692 pending rows/23 boundaries without changing the active B-cycle claim.
The first residual training row waits on1,047 B-cycle epoch1 final GPU rows in
terminal mode. Scheduler20177 remains running; administration lock is clear.
Receipts: `publication.json`, `data-verified.json`, `runtime-verified.json`
under `logs/repairs/mimir-daen-residual-20261125/`. Residual run identity is
`B-dfm15-daen-residual-H3L5-BP18-lrauto-bpwarmup-3epochs`.

At22:57 CET on2026-11-25 the50K→100K segment completed. The regular100K
checkpoint has exact batch cursor100000, all eight DCP shards/storage extents,
model state,56 FP32 EMA tensors and112 FP32 optimizer moment tensors.
All99 ephemeral saves plus regular100K succeeded since the fresh50K launch;
no checkpoint-code change was needed and the old failure's root cause remains
unconfirmed. The scheduler marked100K training done, offloaded the same eight
live ranks, and completed the HF export at22:58 CET. Full three-epoch schedule
and LR-auto remain intact.100K evaluation results are not yet complete.
Completion evidence: `logs/repairs/resume-cross-50000-20261125/completion-audit.json`.

2026-11-26 14:46 CET status inspection: cross-attention completed150K and its
evaluation block, then failed at150500 at08:32 CET during DCP NCCL gather
with `NCCL Error 1: unhandled cuda error`. This supersedes the earlier
no-recurrence observation beyond100K: the same save-error signature recurred
after a later evaluation/restore cycle. Root CUDA cause remains unproven.
Verified regular150K sidecar and all eight DCP storage extents. Scheduler
fallback is working: Transformer48 epoch2 passed450K/evaluations and is
training toward500K (466475 observed). Mimir completed B-cycle epoch1 and
launched the matched residual run, which reached50K and is evaluating.

### Dedicated suspend/restore/checkpoint replay (2026-11-26)

User requested immediate Transformer48 epoch2 suspension and a minimum-step,
W&B-disabled H3/L5 cross-attention replay. Transformer cooperatively saved
step467400; all eight DCP shard extents verified. Its explicit holds remain.
The production scheduler is soft-stopped. After checkpoint verification the
managed supervisor was stopped so no live/offloaded production trainer shares
the CUDA checkpoint test (required by the November19 isolation rule).
Transformer is paused on disk, not retained in CUDA-offloaded memory.
Evidence: `logs/analysis/cross-suspend-save-20261126/transformer-suspended.json`.

The diagnostic uses the scheduler's `run_boundary` integration on all eight
GPUs, fresh control/checkpoint directories, the verified cross150K checkpoint,
original full schedule/data position, BP18/GAS1 and launcher stack. It runs
150001→offload/restore→150002 ephemeral save→150003 regular save/exit.
W&B is disabled and automatic disk restarts are disabled to expose failures.
Script/config/receipts: `logs/analysis/cross-suspend-save-20261126/`.
Result pending; a short pass would not rule out the prior delayed150500 failure.

Replay completed successfully in231 seconds (2026-11-26), superseding the
pending result above. All eight ranks offloaded/restored in place with no disk
fallback; both ephemeral150002 and regular150003 checkpoints passed eight-shard
DCP extent checks. All test workers exited and GPUs were released. No W&B
logging. This reproduces the immediate suspend→restore→save sequence only;
it does not reproduce the prior failure after500 updates or a long eval pause.
Transformer remains explicitly paused at467400; do not automatically restore.
Final receipts: `result.json`, `final-audit.json`, `verified-step_150003.json`,
and `verified-ephemeral_step_150002.json` in the diagnostic directory.


### Cross-attention continuity policy (2026-11-26)

User explicitly requested resuming H3/L5 cross-attention and recovering checkpoint
failures from the latest verified disk state. For this run this supersedes the
November25 fallback-to-next-experiment policy. Transformer48 remains explicitly
paused at467400. Do not promote the three-step diagnostic checkpoints into the
production lineage: restart production from its own complete150K state.

Implementation reuses the sole managed supervisor and existing scheduler
watchdog. Confirmed trainer exits trigger immediate incident/recovery selection,
while user holds and recovery verification remain mandatory. Recovery checks
DCP tensor coverage/ZIP CRCs, model/optimizer/EMA schema, exact batch cursor and
configuration/data identity; rotating ephemeral checkpoints are pinned before
restart. Failed or incomplete candidates are skipped, with no filename/mtime
substitute for verified optimizer step. Two attempts per incident remain bounded;
a run-specific120-second sustained-progress window closes recovered incidents.

Opt-in `HRM_CHECKPOINT_DIAGNOSTICS` records per-PID/rank payload, barrier and
metadata save phases, times, allocated/reserved memory and full exceptions.
NCCL prepare/restore phases are logged. Synchronous save failures explicitly dump
PyTorch's8192-entry NCCL flight recorder; timeout dumping is also enabled.
NCCL INFO INIT/ENV/NET/COLL logs use distinct PID filenames. The supervisor
preserves failed-generation log tails, launch/queue/restore identities and
`nvidia-smi -q` before recovery. No per-update synchronization was added.
Evidence/config/tests live in `logs/repairs/cross-continuity-20261126/`; deployment
and actual progress require its applied/launch receipts, not this preparation note.

Deployment verified on2026-11-26: production resumed from150K and reached150050;
sole supervisor and scheduler are live, watchdog enrollment is complete with no
hold/error, and all eight worker environments/NCCL log files confirm diagnostics.
All three sampled epoch data identities are pinned for later-epoch recovery.
65 CPU tests pass. No live GPU failure was injected. See `applied.json`,
`launch-verified.json`, `progress-verified.json` and `watchdog-probe.json` under
`logs/repairs/cross-continuity-20261126/`. The next production save is150500;
its outcome is not yet established by this launch verification.
