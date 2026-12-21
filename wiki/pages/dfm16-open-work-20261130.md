---
type: Operations Journal
title: DFM16 full-scale preparation and audit handoffs, November 30
description: Executing the remaining source work, exact overlap reconciliation, recovery checks and GPU-dependent campaigns.
tags: [dfm16, data, generation, audit, operations]
status: draft
last_updated: 2026-12-05
confidence: high
---
# DFM16 open-work execution

The user authorized all remaining preparation, generation and audit work on
2026-11-30. Full-scale source processing is running; no small pilot cap was
introduced. This is not a claim that generation, independent review or corpus
sampling has completed. Full Mimir v1.8 remains the tokenizer.

Root: `data/dfm16/open-work-v1-20261130/`. Refer to status files rather than
historical PIDs. Training/evaluation retains GPU ownership.

## Completed preparation and recovery

- Exact native-target overlap scanned **39,865 inherited source pools**, with
  zero unresolved pools. Across eight prepared additions, 6,750 distinct hashes
  matched inherited pools. Within/cross-addition duplicate occurrences are
  recorded separately; hashes and occurrences are different denominators.
- Deduplicated prepared outputs contain **9,129,353 targets / 9,909,667,902
  tokens at repeat 1**. These are source-pool totals, not sampled epoch totals.
  New index arrays share immutable original token backing. Original prepared
  sources and sampled corpora remain unchanged. Receipt:
  `prepared-overlap/novel-summary.json`; per-source output is under
  `prepared-overlap/novel/`. This establishes exact rendered-token overlap only,
  not semantic or benchmark-family clearance. The preparation-followup ledger
  links these results without replacing original totals.
- Cipher's pinned upstream verifier mishandles literal ciphertext formats. A
  separate `scripts/dfm16_cipher_verifier.py` uses literal parsing and never
  evaluates generated code. **1,532** held prompts now pass reference-format
  checks; **2** malformed source references remain held. Numeric-looking
  ciphertext remains text, including leading zeros.
- ARC reconciliation compared full demonstration/test-input grids and reference
  answers against the [official ARC-AGI repository](https://github.com/fchollet/ARC-AGI).
  **524/581** held examples match original **training** tasks exactly and are
  queued with provenance and the existing sandboxed verifier; **57** remain
  unmatched. No evaluation-split match was admitted. Pinned revision, IDs and
  file hashes are in `arc/reconciliation.json`. Positive and negative verifier
  fixtures passed. This is exact matching, not a proof about transformed tasks.
- Runtime-compatible aliases reference unchanged input chunks and verify
  hashes/counts. This repairs descriptive preparation-status labels that the
  shared runtime cannot consume. Only unused preflight configurations may be
  archived and resealed; campaigns with results/receipts cannot use that path.

## Full-scale CPU jobs

- **Dyna raw:** all **818 pinned files**, approximately **897.7 GB**, with 16
  workers. Source train/heldout markers, per-file exact duplicates, complete
  native windows and target lengths are checked. Native denoising, continuation,
  span filling and paragraph reordering remain audit-only. Invalid windows are
  held, never repaired by inventing meaning. `dyna-raw/status.json` reports
  completed-file totals; live partial files are additional work.
- **MultiSynt:** eight workers acquire/convert every selected physical partition
  at pinned revisions. Avoid config aliases and prefer Tower72B where that
  language also has Tower9B. Exact source IDs link translated rows to the matching
  English physical shard; missing or overly long references remain explicit
  fidelity-review work. No translation-fidelity certification follows from a
  native-language quality vote. `multisynt/status.json` and per-file status files
  cover progress; the aggregate is updated when files complete.
- **TrustLLM Atlas:** pinned acquisition and eight-worker conversion are running.
  Existing Dyna and reformulation sources are linked to their existing campaigns.
  Evaluation splits are excluded; unknown training splits are held. Preference
  chosen messages are candidates, never assumed correct. OASST trees retain
  ancestor context; orphan/deleted/rejected paths are excluded. Native tool
  protocols that lack a supported adapter remain held.
- Atlas's pinned `hafsteinn/dolci-instruct-translations` repository returns 404
  with the current authenticated client. Contributor-release discovery has no
  pinned export yet. Two logical queue entries were initially treated as source
  records and reported missing `source_urls`; the acquisition adapter now treats
  these as linked/deferred work, not missing datasets. Initial errors remain in
  receipts/logs. A Norwegian Alpaca JSON/config alias was encountered alongside
  parquet; the converter now prefers parquet and holds non-object rows. A
  receipt-preserving CPU retry is armed after the first preparation finishes.
- MultiSynt's English-index lock now waits for another CPU writer instead of
  failing on contention. A single receipt-preserving retry is armed for any
  first-run file errors. These are CPU retries, not renewed model-attempt budgets.

Commands are in `scripts/prepare_dfm16_raw_documents.py`,
`scripts/prepare_dfm16_multisynt.py`, `scripts/acquire_dfm16_atlas.py`,
`scripts/prepare_dfm16_atlas_sources.py`,
`scripts/reconcile_dfm16_prepared_overlap.py` and
`scripts/materialize_dfm16_novel_prepared.py`.

## GPU handoffs

`server-handoff/status.json` belongs to
`scripts/watch_dfm16_open_work_servers.py`. It waits for training, suspension
supervisors and eval scheduler owners to exit and for all GPUs to remain free
for three checks. It does not stop or suspend training. It then invokes the
existing owned eight-replica Gemma launcher; each audit client retains concurrency
128. Server cleanup uses the existing ownership receipts.

The serialized inference chain is Dyna refresh → Dolci → FO/IS/MT source audits
and translation → TrustLLM reformulation → SynLogic → repaired Cipher → calendar
→ structured recovery → confirmed ARC training tasks → newly prepared source
audits and MultiSynt prompt-answer generation. Inference remains in
`audit_pipeline`; handoffs do not implement another request scheduler.
Independent campaigns use terminal dependencies so predecessor failure does not
silently strand all subsequent work. Results/holds remain distinct.

The post-preparation handoff waits for full CPU preparation and its one-shot
retries. MultiSynt prompt answers follow accepted prompt audits. Parallel-data
alignment, independent bilingual review, provenance/benchmark overlap and final
admission remain required; same-model answer review cannot substitute for those
checks. No new Odin requests were made here; its shared 100-request rolling-minute
limit remains unchanged.

## SimpleStories recovery

The earlier SQLite-lock failure does **not** describe the latest state. It was
superseded by the successful November 2 dual-model handoff. Odin completed all
105 assigned chunks. The immutable 502,000-candidate assignment is preserved.

Read-only reconciliation verified all **859 completed chunk receipts**, result
IDs/counts/hashes and recorded stage-artifact hashes. There are **2 partial** and
**3,061 unstarted** chunks. Among the 3,148 GLM-assigned chunks, 85 have receipts.
No completed stages were regenerated or retry histories reset.

Resume is technically held: `scripts/dfm16_glm_fullscale_adapter.py` no longer
matches the assignment's frozen software hash. The original assignment and pause
marker remain intact; the new user resume authorization is recorded separately
in `simplestories/resume-request.json`. Recover the exact frozen adapter or
perform a separately reviewed, versioned migration before dispatch. Do not
silently reseal the old assignment. When resumed, preserve the requested **4 GPUs
for generation / 4 for auditing**. Odin requires no relaunch.

## Remaining concrete holds

`remaining-holds/inspection.json` contains complete reason counts and up to ten
source locators per SWE failure reason:

- SWE Pivot: 2,848 missing tool results; 2,130 unexpected `activeForm` arguments;
  1,625 unexpected `explanation` arguments; 654 unsupported embedded protocols;
  further state/schema defects bring the total to 8,108. Another 42,553 complete
  targets do not fit the current training context. Do not invent observations or
  silently weaken tool schemas. A long-context recipe is separate work.
- Structured outputs: 8 unresolved/cyclic/scoped schemas; 2,540 historical
  unresolved budgets; 5,611 interrupted cases with unknown attempt budgets.
  The 76 provably unstarted prompts are armed. The historical accepts/rejects
  remain untouched.
- Workplace: 170 complete prompts exceed the existing 3,500-token prompt budget.
  Calendar retains 1,326 over-budget prompts alongside its 2,546 queued prompts.

The DFM17 low-resource-language deferral remains in force; this work does not
start generation for the eleven deferred languages.

## Verification

Twenty-six focused tests passed for literal Cipher parsing, terminal-dependency
handoffs, chosen-answer handling, invalid conversation/tool structures, explicit
Nynorsk requests and OASST ancestor/orphan handling. All newly queued existing
campaigns passed shared-runtime preflight. New Python scripts compile. All 9,129,353 materialized targets passed index-size, backing-bound, length and token-total checks. A mechanical check of 384 Dyna candidates covered all four transformations and exact source reconstruction; it is not semantic certification.
Repository-wide OKF validation had an existing baseline of two oversized-page
errors and fourteen unresolved-link warnings; keep those separate from any new
regression.

See [current inventory](dfm16-current-inventory.md),
[parallel generation](dfm16-parallel-generation.md),
[GLM handoff history](dfm16-glm-handoff.md) and
[shared audit runtime](shared-audit-pipeline.md).

## CPU-work clarification, 2026-11-30

A fresh status check confirmed Dyna, MultiSynt acquisition/conversion and both
Atlas processes are live. Dyna had completed 82/818 files (4,220,263 documents,
2,956,787 candidates). MultiSynt's first eight files were still converting;
their partial statuses counted 1,411,712 rows and 1,404,048 candidates. These are
partial live counts, not completed-file receipts. Atlas reported 20 acquisition
items completed and 17 preparation items completed, with the previously noted
access/logical-entry/alias issues still represented in first-run status.

The SimpleStories guard checks file bytes before submitting any request. Four
of five frozen dependencies match, including the source manifest, generation
policy and staged-story implementation. The GLM full-scale adapter alone differs.
Its current timestamp and first tracked Git version are November 17; Git history
for that path does not supply the originally frozen version. The exact behavior
difference has not yet been established. This is a restart reproducibility block,
not evidence that the verified completed stories are corrupt, and does not itself
require another user approval.

Remaining CPU work includes completing the three source preparations, reconciling
new source overlap/provenance and Atlas access/export issues, repairing or
explicitly retaining the schema/protocol/context holds, and resolving the story
adapter migration. Exact overlap completion for the eight previously prepared
additions does not cover these newly acquired pools. After model work, alignment,
accepted-output materialization/tokenization and the final DFM16 sampling manifest
are also CPU work, but depend on generation/audit results.

## Recovery, capacity and MultiSynt scope correction, 2026-11-30

Eight overlap/provenance work packages are now queued in
`data/dfm16/overlap-provenance-queue-20261130.jsonl` (queued, not executing).
They cover Dyna raw, four MultiSynt families, Atlas, FO/IS/MT parallel sources and
TrustLLM reformulations. Existing prepared-pool overlap does not clear these.

SimpleStories recovery began with a read-only offline replay of every completed
GLM-assigned chunk. All **85 chunks / 10,880 rows / 28,524 stage requests** replayed
identically under the current adapter; no HTTP calls or original-artifact writes
were allowed. Evidence is under `simplestories/recovery-v1/`. This supports a
versioned compatibility migration; the old assignment is still unchanged and
automatic resume remains disabled. Replay compatibility does not establish
semantic quality. The latest v13 combined development audit still accepted
16/136 definite defects (11.76%) and withheld 146/594 clear examples (24.58%);
English remains unqualified and the GLM replacement has no inherited accuracy
qualification. See [staged-story evidence](dfm16-staged-stories.md).

Capacity inspection exposed much larger scope than the ready-campaign counts:
Dyna's pinned files total 1,028,791,894 source documents; MultiSynt includes about
199M prompt-only rows and billions of document rows. The full-scope planning
estimate of 10,000–80,000 B200 GPU-hours is **superseded** by the user's subsequent
instruction to seriously subsample MultiSynt. Its historical assumptions are
preserved in `gpu-capacity-estimate.json`; this was never a measured ETA.

MultiSynt's full-corpus worker process group and its CPU retry watcher were
stopped after verifying process identity. Downloads and partial outputs were
preserved. `subsampling-required.json` prevents the existing post-preparation
workflow from dispatching any full MultiSynt manifests and prevents this pause
from blocking other source audits. The user did not pause Dyna or Atlas.

A new selection policy caps MultiSynt at **500,000 total candidates**:
200,000 complete reasoning examples, 250,000 grounded document tasks and 50,000
prompt-only examples. These are total caps across languages, not per-language
allocations. Prioritize Danish/Icelandic coverage where present and complementary
reasoning/tasks; retain English as fidelity reference, avoid duplicate translator
variants, and select source families before expensive processing. No automatic
replenishment of rejected rows. This policy is prepared, not yet selected or
GPU-dispatched. The queued MultiSynt overlap work now depends on this capped
selection. Dyna's billion-document scope is unchanged and remains a major
capacity consideration.

Three recovery/scope tests passed: paused MultiSynt cannot dispatch full manifests or block unrelated sources, and offline replay cannot create missing intents/artifacts. OKF validation remains at the existing two errors and fourteen warnings.

## User scope decisions and bounded budgets, 2026-11-30

**SimpleStories is now deferred to DFM17**, superseding its DFM16 recovery/resume
work above. Original sources, code pins, responses, assignments and receipts stay
in place. Its current production status and `deferred-dfm17.json` record the move;
the DFM17 grooming queue contains the work. No SimpleStories admission is part of
DFM16. The successful offline replay remains useful DFM17 recovery evidence.

For the proposed **500K MultiSynt** selection, reserve **about 40 B200 GPU-hours**,
with a planning range **20–60 GPU-hours** (2.5–7.5 hours on eight dedicated GPUs).
`gpu-capacity-multisynt-500k.json` gives the calculation: 700K compact audit-pass
equivalents (source/answer checks plus explicit reasoning translation fidelity),
50K generation-plus-review rows, historical discounted rates and 25–50% headroom.
It excludes CPU/download time, waiting for GPUs, training and extra audit rounds
outside that scope. Document transformations are CPU-built, not teacher-generated.
These are planning estimates, not measurements on the new selection.

The user also requested bounded Dyna raw sampling. Its full-corpus process group
was stopped with existing downloads/receipts preserved. The dispatch workflow
skips both paused raw Dyna and full MultiSynt without blocking Atlas. DynaInstruct
refresh is unaffected. The raw overlap queue now depends on a capped selection.

Historical reference: DFM12/14 transformation ceilings per new language were
50,758 denoising, 76,142 prefix continuation, 44,795 span filling and 22,516
reordering: **194,211 accepted rows**, derived from 25% of the Danish accepted
baseline. These are ceilings, not a claim of actual delivered counts. Initial
DFM14 preparation separately capped each component to eight files, 2 GiB and
2,000 hash-sampled eligible rows/file; those were preparation samples, not final
production quotas. See [expansion playbook](new-language-expansion-playbook.md)
and [DFM14 startup](dfm14-non-dala-startup.md).

Proposed DFM16 raw refresh: **50K candidates per language**, across all new or
changed eligible sources, not 50K per dataset. Ten possible language groups
(DA/EN/DE/FO/IS/NB/NN/NL/PL/SV) give a maximum **500K candidates**; unavailable or
insufficient strata remain unfilled. Suggested task split: 13K denoising, 19.5K
continuation, 11.5K span filling, 6K real paragraph reordering. Each source family
has a 10K/language ceiling. Prioritize incremental educational/coherent native
text and language/domain diversity; exclude unchanged inherited pools first.
Preserve verified NB/NN distinctions and do not invent paragraph structure or
repeat scarce data to fill quotas. This is a candidate cap (accepted count may
be lower), roughly one quarter of the old per-language accepted allowance.
The proposal is stored in `dyna-raw/subsample-proposal-v1.json`; selection has not
been started or presented as a completed release.

## Meaning of unused Dyna sources, 2026-11-30

The user clarified that “new” means **not previously sampled from for training or
conversion**, not newly uploaded, changed since October, or newly discovered.
This supersedes the upstream-new/changed restriction in the earlier raw-refresh
proposal. Assess source/subset lineage across pre-DFM16 conversion campaigns,
including aliases and non-Dyna originals. Inspection-only previews and the paused
current DFM16 attempt do not disqualify otherwise-unused sources.

The proposal now uses that definition. Its 50K/language figure remains only a
ceiling, not evidence that unused eligible sources exist in every language.
`scripts/inventory_dfm16_prior_dyna_sampling.py` builds a preliminary evidence
inventory from DFM12's explicit source selection and available DFM13/14 per-file
preparation receipts. Of 818 work items, 25 have prior-conversion evidence; 793
remain unresolved, **not confirmed unused**. Original DFM12 per-file receipts are
not present at `data/dfm12`, and source aliases require further reconciliation.
Inventory: `dyna-raw/prior-source-sampling-inventory.json`.

Concrete correction: Faroese Logir was already sampled in DFM14 enrichment
(5,052 sampled rows in its receipt), as were several Polish educational subsets,
including `edukacja_medialna_pl`, `open_agh_chemistry_pl`, `open_icm_pl`,
`studia_bas` and `wiadomosci_statystyczne_pl`. These cannot justify additional
“previously unused source” quotas merely because they remain in a refresh list.
Historical source-selection evidence also covers Dutch Wikiwijs/Naturalis/PBL,
NB/NN Wikipedia and other documented DFM12 subsets. Prior use evidence excludes
those source lineages from this particular refresh; it does not remove existing
accepted training data.

## Revised source caps and GPU forecast, 2026-11-30

The source-specific proposal in `dyna-raw/subsample-proposal-v2.json` supersedes
the generic 50K/language, 500K total proposal above: **157K candidates** across
English 50K, German 30K, Dutch 15K, Norwegian NB/NN jointly 20K, Swedish 20K,
Polish 20K and Icelandic 2K. Danish and Faroese receive zero for now. These are
conditional ceilings, not sources certified previously unused: prior sampling
and original-source aliases (including Common Pile/direct imports) must clear
first. Caps cover all tasks per subset, one initial candidate per document; no
automatic refill for exclusions. Sentence-only Swedish sources permit denoising
and span filling, not invented paragraph continuity. Full source names, pins,
file paths and individual caps are in the JSON artifact.

The Atlas Aya collection job accidentally scanned all language partitions,
although the frozen queue specifies Icelandic/Norwegian. The CPU preparation
was stopped and its partial output preserved under
`prepared-before-atlas-language-scope-20261130`. The adapter now selects only
`icelandic/` and `norwegian/` for that repository; other Atlas sources retain
their own scope. Preparation resumed from existing source receipts. The scoped
Aya train ceiling is 3,632,002 rows, not the whole 444,758,088-row train corpus.
This is an input ceiling before fit/overlap/audit filtering.

Revised remaining inference forecast (B200 GPU-hours):

| Work | GPU-hours |
| --- | ---: |
| DynaInstruct refresh, 817,960 candidates | 12–30 |
| Conditional Dyna raw, at most 157K | 3–6 |
| MultiSynt, at most 500K | 20–60 |
| Dolci, 159,268 generation prompts | 40–110 |
| FO/IS/MT parallel, 201,854 spans | 55–150 |
| SynLogic and smaller generation queues, 57,217 prompts | 15–40 |
| Atlas, approximately 2.865M–6.497M audit candidates | 40–220 |
| **Total** | **185–616** |

Communicate **roughly 185–620 GPU-hours**, with **400 GPU-hours** as a working
reservation. At eight dedicated GPUs this is roughly **23–78 hours of GPU
occupancy**, not elapsed time from now. Atlas dominates uncertainty. Calculation
and assumptions: `gpu-capacity-revised-20261130.json`. Historical rates are
45K–90K compact audits or 2,250–5,250 generation-plus-initial-review rows per
GPU-hour, with 25–50% overhead; these are not measured on the new selection.
Parallel data additionally budgets source and independent bilingual audits.
CPU/download/tokenization time, waiting for training GPUs, undefined extra audit
rounds and unresolved conversion holds are excluded. SimpleStories contributes
zero to DFM16. The earlier uncapped 10K–80K GPU-hour estimate is superseded.

Verification: four recovery/scope tests passed; direct Atlas partition checks
passed for Icelandic/Norwegian inclusion, unrelated partition exclusion and
other-repository preservation. OKF validation retains the existing two oversized
page errors and fourteen unresolved-link warnings; no new validation findings.

## GPU campaign rearm, 2026-12-04

The user requested all remaining DFM16 generation/audit GPU work running or
queued. Fresh inspection found all eight GPUs idle, no training/evaluation
owners, and the November handoff processes absent. Restart receipts are in
`rearm-20261204.json`; the comprehensive queue is `gpu-work-queue-20261204.json`.
The owned eight-replica Gemma launcher was restarted with 0.95 memory utilization
on dedicated GPUs. Clients retain concurrency 128/server; no training was stopped.
Cold imports from the shared audit environment take several minutes before model
loading; process file descriptors showed advancing PyTorch/Transformers imports,
not HTTP inference progress. Verify live endpoint counters before calling it running.

Rearmed chain: DynaInstruct audit, Dolci, FO/IS/MT source audit and translation,
TrustLLM, SynLogic, Cipher, calendar, structured recovery, ARC training, then Atlas
and capped MultiSynt audits. All nine directly available preflights passed. Dyna's
unused configuration was archived/resealed after proving no result/receipt history;
other campaign configurations passed unchanged. Existing receipts and attempt
budgets remain authoritative. SimpleStories remains DFM17.

### Bounded MultiSynt preparation

`scripts/prepare_dfm16_multisynt_capped.py` creates a separate
`multisynt-capped-v1-20261204/` release with a **500K source-row ceiling**:
200K reasoning (100K DE/100K FR), 250K document tasks and 50K prompts. DA and IS each
receive 50K document slots; Danish receives 20K prompt slots. Remaining slots are
shared across available non-English language/source strata. Four physical shards
per stratum are selected by stable hash; deterministic ordinal sampling happens
before tokenization/conversion. A short shard or rejected record is not refilled.
124 physical files are selected. Counts are before conversion losses, not a
promise of 500K accepted examples. Existing downloads/indexes are reused; earlier
full-corpus outputs and pause markers remain untouched. CPU preparation runs with
eight workers. New bounded manifests are the only new MultiSynt GPU inputs.

All four capped source-audit families are in the prepared-audit dispatcher.
Prompt-only answer generation remains explicitly queued pending source-family
overlap clearance, as required by its frozen policy. Dyna raw's 157K proposal is
also explicitly queued with a prior-source-lineage blocker; unknown historical
use does not become permission to call a source unused. Missing/long English
references and historical schema/tool/context holds remain named queue entries.

### Independent audit wave

`scripts/run_dfm16_independent_audits.py` is armed behind primary campaigns and
owned-server release. It verifies primary input/result hashes and receipt row
counts, builds inputs only from primary accepts, preserves the full original
conversation/source, and records missing chunks as holds. It runs **Qwen3.6-35B-A3B**
(snapshot `995ad96eacd98c81ed38be0c5b274b04031597b0`, all 26 weight shards present)
on eight dedicated owned replicas using the same continuous audit runtime.
This covers Dolci, parallel translations, TrustLLM, SynLogic, Cipher, calendar,
structured/ARC answers and capped MultiSynt fidelity where English references
are present. No Gemma self-verdict alone constitutes independent review. Missing
or long fidelity references remain held. Independent-model review is not a
statistical quality qualification or automatic admission; overlap/alignment and
accepted-output preparation still apply.

Seven focused tests passed for cap totals, deterministic/non-replenishing
selection, English-reference-only scope, receipt-linked independent inputs,
missing-receipt holds and prior recovery/scope behavior. The owned shared server
launcher now accepts explicit model IDs/parsers while preserving Gemma defaults.

Startup diagnosis: parallel read-only preloading of the audit environment's
OpenAI/vLLM/Transformers/Torch/Triton Python files took about 15 seconds and
released the cold-import bottleneck; all eight engines then initialized. vLLM
0.27.1 identifies WEKAFS but does not automatically prefetch safetensors on it.
The two immutable Gemma weight shards were therefore warmed sequentially in
parallel without restarting the servers. This changes I/O behavior only.
Atlas's completed manifest contains **6,396,804 candidates / 49,982 chunks**.
The Dyna handoff competitor check now releases the GPU chain once its audit
pipeline is complete, allowing accepted-output CPU tokenization to overlap Dolci.
Repository-wide OKF validation retains the existing two errors/fourteen warnings.

The bounded follow-ups now have a live dependency watcher,
`scripts/watch_dfm16_gated_gpu_work.py`, under `gated-gpu-work-v1-20261204/`.
It requires an explicit eligible/complete clearance receipt pinned to the exact
input manifest; missing history never releases Dyna. After the independent wave
and actual GPU release, it can provision its own Gemma lifecycle for newly
cleared work. MultiSynt prompt answers then receive a separate Qwen review using
the independent runner's campaign-root override. CPU lineage/reference/schema
blockers are therefore explicit and do not masquerade as runnable GPU jobs.
Eight focused tests now pass, including the clearance receipt test.

FlashInfer first-use compilation is another observed startup cost: 266 CUDA
object targets are rebuilt by a single shared-cache Ninja owner (`-j16`) while
other replicas wait. Compiler processes and `.ninja_log` advance; this is distinct
from an idle request queue or a dead server. CUDA headers were read-only preloaded
in about six seconds. The independent Qwen lifecycle explicitly enables
safetensors prefetch on WEKAFS; existing launcher defaults remain unchanged.

The capped sampler's first document jobs exposed an ordinal-set/text-window
variable collision. The failed CPU status was preserved in
`multisynt-capped-v1-20261204/status-before-ordinal-name-repair.json`; only that
owned CPU process group was restarted. `selected_ordinals` now remains separate
from the text window. A multi-row parquet regression test passes, and live
conversion subsequently exceeded 8,000 candidates. No model attempts were reset.
Nine targeted tests have passed across the new and recovery suites. The initial
FlashInfer warmup completed after about 799 seconds, with all 266 objects rebuilt;
CUDA graph profiling followed. These are startup costs, not inference throughput.

### Verified live inference

All eight owned Gemma endpoints became ready and the DynaInstruct audit started.
The verification snapshot recorded 54,790 finished rows,
225 durable completed-chunk receipts, verdict counts `{'accept': 55166, 'reject': 2434}`, and
0 HTTP errors. GPU utilization was high across all eight devices.
These are live operational counts, not acceptance-quality certification.
Evidence: `live-verification-20261204.json`. All primary handoffs and the independent
Qwen/gated follow-up watchers were checked for live processes. No DFM16 sampling
or production-training admission was performed.

### Provisional overall ETA after live startup

`gpu-eta-20261204.json` budgets **24–72 hours of remaining eight-GPU occupancy**,
with **48 hours** as the working estimate. Short Dyna audits run around 1,160
rows/second across the pool, substantially above the earlier discounted audit
assumption, but that rate cannot be applied to long-form generation or Atlas
contexts. Up to 468,339 candidate generations still dominate the forecast;
Dolci has not yet supplied a measured generation rate. Component allowances:
generation/initial reviews 14–40 hours, remaining primary audits 4–18 hours,
independent reviews 2–8 hours, switches/handoffs 1–2 hours. These are rounded
planning ranges, not measured durations for each stage. The forecast includes
conditional capped workloads as compute allowances. Provenance/preparation
holds and loss of GPU availability can extend calendar completion; no bounded
completion date is established for unresolved input repairs. SimpleStories is
excluded. Historical forecasts remain available rather than overwritten.

### Measured generation ETA update (2026-12-04)

The provisional 24–72-hour estimate above is superseded by
`gpu-eta-measured-20261204.json`: **about 16 hours remaining**, with an
**8–24-hour planning range** on eight continuously available GPUs. Dolci
sustained approximately 92 completed attempts/second over its first four
minutes, including initial review; sampled generated completions averaged
about 647 tokens. This is measured throughput, not a clear-output yield:
102 of 3,144 sampled records were unresolved verifier failures. Dyna's audit
is complete: 817,960 decisions, comprising 709,031 accept and 108,929 reject.

Remaining allowances are generation/initial review 2–6 hours, primary audits
4–12 hours, independent Qwen reviews 1–4 hours, and switches/handoffs 1–2 hours.
Atlas's 6,396,804 candidates and Qwen throughput remain unmeasured and dominate
the uncertainty. These are planning allowances, not statistical bounds.
Conditional capped work is included only as compute allowance; outstanding
provenance clearance, input repairs, and unresolved verifier cases have no
bounded calendar-completion promise. No admission or retry reset occurred.

### Live checkpoint, 2026-12-04 13:22 CET

Dolci finished all 159,268 attempts: 102,584 initial accepts, 50,237 rejects,
and 6,447 unresolved verifier/review cases. These accepts still require the
independent review wave. The parallel-data campaign advanced automatically
through source auditing to generation (16,996 finished attempts observed,
zero HTTP errors). All eight GPUs showed 100% utilization. Capped MultiSynt
CPU preparation reached 10/124 files with no recorded errors. Qwen remains
queued after primary campaigns; MultiSynt prompts and raw Dyna remain held
for explicit provenance clearance. Evidence: `status-check-20261204-1322.json`.

On December 4 the operator requested four GPUs. The cutover drains the active campaign before replacing its eight replicas. Subsequent DFM16 serving uses GPUs 0–3 and ports 8800–8803. The earlier eight-GPU ETA requires fresh throughput measurements after handoff.

December 4 queue revision supersedes the Atlas-first order. Capped MultiSynt source audits and eligible prompt generation precede Atlas. Prompt generation waits for pinned overlap clearance. Independent Qwen reviews follow Atlas and include the generated MultiSynt prompts.

Atlas value assessment, December 4. Aya Collection contributes 3,531,914 candidates and EU-Instruct-Synthetic 1,497,276, together 78.6% of the manifest. A seeded exploratory inspection (Python random seed 44, one chunk and row per nonempty source in preparation-summary order) found visibly corrupted Icelandic characters in the Aya Collection example and a URL-only article summary request in Norwegian Alpaca. These observations identify audit targets. Per-source defect rates, inherited novelty and downstream training gains remain unmeasured.

Atlas priority queue supersedes the full scan. After MultiSynt the primary audit reads atlas/priority-v1/priority (1,168 unique candidates): all 571 Faroese and 467 Nynorsk candidates plus ten per other prepared source. The separate sample manifest includes ten per each of 15 nonempty repositories, including five Icelandic and five Norwegian Aya Collection rows. Eight inventory entries have no prepared candidates. Original inputs remain available. DFM15 overlap and semantic verdicts are pending.

The ten frozen rows per prepared Atlas repository were for direct Astra 6.2 assessment. The live and future GPU inputs now contain just 1,038 Faroese and Nynorsk candidates. In the 150-row screen, Scandi Human Instruct showed the clearest additional Nordic conversational coverage. Swedish Dolci warrants verifier-selected reasoning, and EU-Instruct warrants language- and constraint-specific selection. Aya Collection Icelandic had visible character corruption and the Norwegian half used English prompts throughout. Norwegian Alpaca included a missing-input classification and a false rectangle answer. The Danish Wikipedia and SkoleGPT sources have documented historical DFM lineage, lowering their expected incremental value. These are sample-based judgments; no training gain or corpus-wide acceptance rate was measured.

The operator subsequently requested full Swedish Dolci and EU-Instruct audits. The Atlas dispatch manifest full-dolci-eu-with-fo-nn covers 479,947 Swedish Dolci, 1,497,276 EU-Instruct, 571 Faroese and 467 Nynorsk candidates. The receipt-linked materializer emits only reviewed acceptances, pending inherited-overlap reconciliation before training.

December 4 failure analysis. A read-only check on all 1,192 deterministic Cipher rejects found a final single-line nested literal in every response; 959 matched their pinned references when only that literal was passed to the existing verifier. Original full-response decisions stand. Calendar had 841 schedule-check rejects and 104 semantic rejects after passing that check. Structured output had 48 initial-character JSON parse failures and five schema failures among 53 unresolved rows. Adapter exceptions before review are counted as unresolved, so this bucket alone does not establish a transport failure.

December 4 idle-GPU recovery supersedes the requirement to wait for MultiSynt before starting ready Atlas work. All four Gemma endpoints advanced the 1,978,261-row Atlas queue after Cipher. Atlas uses its pinned chunk task when legacy rows omit that field. Cipher regeneration with a literal-only instruction yielded 109 accepts, 1,078 rejects and 345 unresolved. A separate exact terminal-literal extraction and complete semantic audit yielded 817 accepts and 142 rejects, for 825 unique primary-accepted inputs across both routes. Independent review inputs prefer regenerated answers for shared IDs. MultiSynt native acquisition and English reference indexing now prefetch in parallel with conversion. Completed primary receipts are prepared into per-campaign Qwen inputs ahead of the model handoff. Calendar's system rules mix general chat with obligatory calendar display; only 113 of 1,157 unresolved final turns even mention calendar/event/rescheduling by substring. Structured had 48 JSON decoding and five schema failures among 53 unresolved, with no raw failed output retained. The historical decisions stand.

December 4 recovery dispatch. Atlas retains GPUs 0–3. Both recovery input manifests passed a preflight rendering a real request and passing a historical accepted fixture through the actual candidate parser and verifier. The dispatcher waits for Atlas to release its clients, then runs the 61 previously unsuccessful object-schema extractions and 2,102 Calendar recoveries (975 scheduling, 1,127 conversational). The schedule/conversation routing uses the source event-ID marker and holds ambiguous scheduling questions. Structured recovery requests schema-constrained output and records failed attempt bodies when available. It retains document-grounding review. Original accepts are excluded. Both new campaigns feed the independent Qwen wave alongside 825 unique Cipher inputs. After Qwen publishes results, the sample worker draws up to ten Cipher accepts and ten disagreements for inspection.

December 4 Atlas completion and handoff repair. Atlas finished 1,978,261 rows (1,750,251 primary accepts, 228,010 rejects). Structured recovery then exited on repeated HTTP 500s from schema-constrained requests, leaving its parent status stale and Calendar and Faroese queued behind it. The same failed-row request succeeded in JSON-object mode; local schema validation and document review remain active. The original configuration and three journaled unresolved rows were preserved. The dispatcher now records a failed campaign and proceeds to its independent successor.

December 4 after Faroese completion, the remaining MultiSynt whole-manifest readiness dependency left Gemma idle despite 22 completed file preparations. The ready-shard dispatcher now submits frozen, receipt-backed audit chunks from those files while conversion continues and exposes the same result directories to the later full-family audit. Initial ready wave: 70,149 rows. Qwen still depends on completion of primary campaigns.

MultiSynt CPU preparation initially had eight physical-file workers. Open descriptors showed workers inside Hugging Face native or English-shard acquisition and waiting behind shared English-index locks; CPU use was low. The capped run now prioritizes already downloaded files, uses 96 file workers within a 256-CPU affinity mask, and converts only sampled Arrow rows to Python. It resumed from 22 completed file receipts; the first check after restart reported 25 completed with zero errors. The redundant prefetch pool was stopped to avoid competing for the same shard locks. The 500,000-row cap and stable sampled ordinals are unchanged.

December 4 at 16:04 CET the ready-shard audit had caught up to conversion. With 68/124 files completed, 55 remaining shards showed acquiring and one converting. To avoid waiting on downloads with idle Gemma replicas, an early independent Qwen wave was dispatched for 329,683 already prepared examples on GPUs 0–3. The primary GPU dispatchers drain before model exchange, CPU preparation continues, and completed early Qwen chunk receipts are linked for the final wave. Gemma restoration precedes resuming MultiSynt dispatch.

Operator override: keep GPUs 0–3 assigned to Gemma 4 26B-A4B until user releases the hold. Qwen early-wave startup was cancelled, and its queued work is preserved. The gemma-only.request marker inhibits independent judge startup and keeps the primary replicas resident across idle intervals.

Independent judge selection now precedes full dispatch. Qwen3.6-35B-A3B and Qwen4-35B-A3B see identical blinded inputs from 20 original clean/defective pairs (provisional assistant labels). When both have complete verdicts, Qwen4 wins only with fewer false accepts and at most one extra clean withholding. Ties retain Qwen3.6. The controller checks hashes, saves votes, timing and selection.json and passes the winner to the full audit. This development screen does not certify a population error rate. The Gemma-only hold remains active.

The outstanding MultiSynt acquisitions were restarted with explicitly authenticated Hugging Face requests following a successful identity check. Missing files use forced download; existing files follow pinned-revision cache validation, and completed conversion receipts are reused. The credential is supplied only through the process environment.

MultiSynt prompt overlap investigation. All 49,741 primary-accepted translations are unique under language plus normalized text. They map to 49,700 upstream IDs. Each of the 41 repeated IDs spans languages, so preserve those translations and group by original ID for split assignment. The pinned MultiSynt card identifies glaiveai/reasoning-v1-20m and the train split. SHA-256 of exact upstream English prompt text reproduced the published MultiSynt IDs for all 24 upstream first-row examples tested. A CPU reconciliation scans the prompt column of the 709 pinned original English shards and records exact file/row locators. A separate exact rendered-instruction scan covers 40,397 inherited/prepared paths. The local eval_cache check found zero exact matches across 183,654 text fields. No clearance issued while checks remain partial.

December 4 overlap investigation completed the rendered-instruction scan of all 40,397 inherited and prepared paths without errors. Five distinct accepted prompt IDs match and are excluded from this generation route. Eight benchmark source checks across 44,982 fields yielded zero exact English hashes. The remote English lookup initially failed on missing response size headers; the retry verifies pinned Parquet blobs by upstream SHA-256 and size, preserving prior successful shard receipts. Row-level dispatch now generates only primary accepts with an exact English SHA-256 and file/row locator. Distinct language variants share a family key. The first 1,151 eligible prompts reached Gemma on GPUs 0–3. Final unresolved rows stay held, and the final handoff consumes the pinned filtered selection.

December 5 direct HTTPS test: pinned MT-Nemotron-CC English reference shard 7 (8,383,745,522 bytes, needed by four incomplete jobs) transferred in 28.28 seconds using 12 concurrent HTTP ranges after an initial single-range probe. Average 296.4 MB/s; SHA-256 verified and file installed in the native download tree. This establishes throughput for this shard and method. DFM16 GPU dispatch is explicitly paused for other work until user release after downloads; CPU acquisition continues. See gpu-user-hold.json.

December 5 acquisition completed for the frozen 124-job MultiSynt plan. All 173 distinct native and English input paths are present. For the 21 outstanding MT-Nemotron-CC jobs, 21 shards (180,642,218,638 bytes) were downloaded directly and 11 local shards (93,881,851,401 bytes) were reused after verification. All 32 matched upstream size and LFS SHA-256 at revision `79d8bda9ecae41422531896835f8c4006088b541`. Per-shard evidence is under `multisynt-capped-v1-20261204/direct-https-receipts/`. Repeated resolver requests hit HTTP 429 on the last two files. Reusing one signed redirect per file for outstanding byte ranges completed both. The GPU hold continues until explicit release.

December 5 capped MultiSynt CPU preparation finished with 124/124 job receipts and zero job errors. The 500,000 sampled rows yielded 460,974 candidates. The final status lists source-family overlap and independent fidelity review as pending before training admission.

December 5 CPU overlap run for 460,974 capped MultiSynt candidates and 1,750,251 primary-accepted Atlas conversations uses the pinned input list under `overlap-provenance/atlas-multisynt-v1/`. The worker checks exact rendered instructions against inherited and prepared token pools, normalized content against configured benchmark fields, and repeated conversation text and available source identifiers within the combined selection. Findings are review evidence. Cross-language family membership alone does not establish a duplicate. Consult the run status for coverage before using results.

December 5 operator release supersedes the GPU pause for judges on GPUs 0–3. The four resident Gemma 4 26B-A4B endpoints resumed the capped MT-Nemotron-CC primary audit with 128 concurrent requests allowed per endpoint. Existing receipts left 53,572 rows in unfinished chunks at handoff. Successful request counters advanced on all four endpoints. The combined Atlas/MultiSynt CPU instruction scan also completed all 40,397 pools with zero errors and 1,539,794 candidate instruction matches pending adjudication.

December 5 operator decision applies inherited instruction exclusions across all sampler-eligible epochs. A positive cap preserves eligibility. The CPU reconciliation covered all 2,211,225 Atlas and MultiSynt candidates against multilingual inherited rules, explicit selection and repair masks and sampled backing. It excluded 1,539,788 eligible inherited instruction matches, 2,913 repeated new instructions and one benchmark match. Five prepared-pool matches remain held. The 668,518 remaining IDs are in `overlap-provenance/atlas-multisynt-v1/sampler-eligibility-v1/remaining-candidates.jsonl`, with per-ID reasons in `decisions.jsonl`. The first otherwise eligible candidate in frozen manifest order wins new/new instruction ties. This manifest is an overlap allowlist for downstream intersection with quality decisions.

The five provisional sampler-eligibility holds were resolved against the retained UltraData index. All five MultiSynt instructions match retained UltraData rows (11 row matches, repeat 1). The held-resolution.json supplement excludes all five as duplicates between additions. The 668,518-ID allowlist is unchanged.

On December 5 the frozen independent-judge comparison completed on 20 paired clean and defective controls. Qwen 3.6 accepted 3 of 20 defective controls and withheld 2 of 20 clean controls. Qwen 4 accepted 8 of 20 defective controls and withheld none of the clean controls. Both returned 40 valid verdicts. The predeclared rule selected Qwen 3.6 for the 961,858-row independent audit. These provisional assistant-manual controls support a relative judge choice. Neither observed false-acceptance rate met 5%. The [selection receipt](../../data/dfm16/open-work-v1-20261130/independent-judge-comparison-v1/selection.json) records the input hashes and both scores.

The December 5 production Qwen 3.6 audit resumed from journals after doubling the scheduling budget from 16,384 to 32,768 tokens per step on eight B200 replicas, with 128 concurrent HTTP requests per endpoint. Before the restart, receipts covered 229,760 rows. A 31-second production sample at the new budget yielded 20,088 successful requests, about 650/s across the eight GPUs. Each GPU reported 100% compute utilization at all six samples. KV occupancy at the end ranged from 3.9% to 4.5%. The earlier sample averaged 515/s on a different portion of the audit.

See [DFM16 release preparation](dfm16-release-preparation.md) for the completed main audit, capped Dyna draw and HF package receipts.
