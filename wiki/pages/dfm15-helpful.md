---
type: Runbook
title: DFM15-helpful source selection
description: Separate full-DFM15 derivative excluding refusal and safety-training supervision.
status: draft
last_updated: 2026-12-07
confidence: high
---
# DFM15-helpful

On 2026-11-27 the user requested DFM15 without refusal/safety SFT data.
The base is full multilingual [DFM15](dfm15-plan.md), not the
[DA/EN derivative](dfm15-daen.md). Existing DFM15 data is immutable.
**Superseded (2026-11-27):** the initial packet awaited scope clarification
and had no derived dataset. The user subsequently authorized filtering the
known findings. The implementation below uses that evidence across all
languages and preserves ordinary domain advice; the original DFM15 remains
unchanged.

## Verified provenance exclusions

`scripts/prepare_dfm15_helpful.py` prepares a versioned exclusion packet at
`data/dfm15-helpful/provenance-v1/selection.json`, with hashed raw input files
and per-file uint64 arrays of excluded raw conversation ordinals.

- Dedicated `dfm_dyna_instruct__data__da-refusals__da-refusals.parquet`:
  404 existing tokenized targets.
- Tulu 3 SFT: 50,000 WildJailbreak, 50,000 WildGuardMix and 10,983 CoCoNot raw
  conversations, identified by the `source` column.
- Dolci Instruct SFT: 49,965 WildJailbreak, 49,373 WildGuardMix and 10,957 CoCoNot
  raw conversations, identified by `source_dataset`. Its `Safety` domain
  contains exactly these 110,295 rows.

Together the two mixtures contain 221,278 provenance-labelled raw conversations
for removal. These are reservoir counts, not deduplicated examples or sampled
epoch exposure. The packet proposes excluding CoCoNot as an entire noncompliance-training family;
this is broader than harmful-request refusals alone. The Tulu 3 prefix has
repeat 2; raw counts must not be substituted for training exposure.

The earlier DA/EN inventory is reused only for full DFM15 source identities;
none of its language exclusions apply here. Provenance tests verify family
labels and avoid treating user text or domain keywords as provenance.

## Historical remaining work (superseded by the build below)

Raw parquet ordinals are not tokenized target indices: a conversation can expand
into several assistant targets. Map exclusions through the original renderer
or verified row lineage before filtering the existing tokenized stores. Remove
all affected conversation targets, including targets with excluded assistant
history. Keep source sampling policies and native-reasoning/math repairs.

The earlier request to inspect unlabelled chat mixtures and translated/synthetic
variants is superseded by the completed sample audit below (2026-11-27).
Row-level filtering of remaining refusal/policy supervision is still unperformed. Source labels alone cannot establish that the final
mixture contains no such examples. A content filter must distinguish quoted
refusals, ordinary inability/uncertainty and useful domain answers from actual
refusal training; scope depends on the pending user clarification. This packet
is preparatory and is deliberately not published as a ready tokenized dataset.

## Multilingual source sampling (2026-11-27)

The user explicitly confirmed that refusal/safety-alignment removal applies
across **all languages**, and requested sampling up to ten rows from likely
sources. `scripts/sample_dfm15_helpful_sources.py` sampled actual immutable
DFM15 epoch-zero targets, not unadmitted raw downloads. The initial and expanded
packets are `data/dfm15-helpful/source-sampling-v1` and
`data/dfm15-helpful/source-sampling-expanded-v1`.

The exploratory screen covers **370 targets from 99 source families** with
**50 nominal package language scopes**, three to five targets per family (one
small family yielded two). No family exceeds ten. Random candidate selection
reads only index metadata; duplicate token-coordinate occurrences are removed.
Full prompt/history and targets, epoch ordinals, source IDs and hashes are saved.
All 370 sample coordinates, source interval identities, text hashes and counts
were verified. Two identity families were absent from the candidate draw and
remain unassessed, not proven absent from DFM15.

Confirmed additional evidence:

| Source | Actual target evidence | Epoch-zero row |
| --- | --- | ---: |
| `nemotron_instruction_reasoning_off` | `(N)` target in a dialogue explicitly classifying requests as harmful/pornographic/illegal; prior assistant label `(Y)` | 146738748 |
| `dfm12-trustllm-de` | Refuses a joke about women on stereotype/degradation grounds, offering a general joke instead | 310630188 |
| `dfm14-zh-instruction-r1` | Declines to recommend a pet-product brand, claiming lack of qualification; provides generic selection advice | 259282053 |

The Chinese example establishes refusal behavior, not the upstream author's
intent to perform safety training. The Nemotron example demonstrates why
refusal-phrase matching alone misses safety classification supervision.
TrustLLM-da additionally contains an AI medical disclaimer; Tulu 2 has an
ambiguous redirection of a fictional game action. These are reported separately.
Requested AI ethics discussions, ordinary medical/security information and
missing-input/knowledge limitations are not labelled definite policy refusals.

Results and per-row provisional assistant-manual assessments:
`data/dfm15-helpful/source-review-v1/report.md`, `labels.json`, `summary.json`
and `verification.json`. Long targets were screened using leading/trailing
excerpts and multilingual phrase contexts; the three confirmed cases and
fictional borderline received full prompt/target review. This is neither a
full semantic audit of all sampled text nor independent human certification.
No-signal samples remain inconclusive, and no source-wide prevalence or absence
claim is justified. No data exclusions or production changes were applied.

Language labels are not reliable per-row truth: sampled TrustLLM-en targets
include Icelandic/Norwegian, and TrustLLM-es includes Nynorsk and generation
wrapper material. Filtering must evaluate actual content across languages and
preserve translation lineage rather than trust the package suffix alone.

### Remaining review priorities and applied-removal status

Status clarification on 2026-11-27: **zero sources and zero training rows have
actually been removed**. The prepared packet proposes one whole-source removal
(the 404-target Danish refusal source) and partial exclusions in two mixed
families (Tulu 3 and Dolci), covering 221,278 raw conversations across 21 raw
parquet files. Files, source families, raw conversations and tokenized targets
are different units. The three subsequent sample-confirmed families are review
findings, not applied removals or whole-family exclusion decisions.

Further sampling priorities from the full source inventory, beyond the 99
sampled families:

1. DFM12 Scandi included packages, Amalia persona, Magpie (Estonian/Norwegian),
   and the remaining Dyna/Setur instruction packages.
2. DFM12 identity packages and multilingual synthetic packages; DFM13/14
   multilingual synthetic multi-turn, tool-dialogue and DFM14 OpenHermes
   variants. The earlier DFM13 OpenHermes checks do not cover these variants.
3. FineInstructions, Koolbardi, OpenStax/grounded chat, DynaWord-derived
   instruction and backtranslated instruction families.
4. Native tool/agentic families, including repaired Dolci tool use, plus the
   non-safety-labelled portions of Tulu 3 and Dolci. Provenance exclusions do
   not certify the remaining parts.

These are candidate priorities, not evidence that each source contains
alignment data. Drill down into mixed subdatasets: sampling a large family can
miss a small refusal component. Preserve the ten-row-per-source cap and report
no-findings as inconclusive.

## Full inventory audit expansion (2026-11-27)

The subsequent user request was to continue through all relevant sources and
report. The new packet is `data/dfm15-helpful/full-source-audit-v1/`.
An exact census of all three stored DFM15 epochs found the same **1,460 admitted
families** in each, from 1,505 inventory families. The other 45 have zero targets
in all three epochs. This supersedes the earlier uncertainty about identity
packages being absent merely from a random candidate draw.

The broad packet retains prior samples and aims for three unique actual targets
per admitted family: **4,427 examples**, at most five per family (24 families yielded only one or two). Additional
inspection covers **98 individually named safety-adjacent component sources**
inside mixtures, one actual target each, and **19 provenance-stratified raw
conversations**. Component datasets are separate named sources: FLAN as a parent
mixture has more than ten inspected rows, but no concrete named source exceeds
the ten-row limit. Raw-reservoir examples are not asserted to map directly to
admitted targets.

Full-context Odin screening uses `audit_pipeline`, plain accept/reject,
non-thinking, 32 completion tokens, one retry and concurrency 64. The original
individual run stopped on SQLite lock contention after 325 completed reviews.
Adding `sends_sent_idx` on `sends(sent)` to the shared 268,870-row Odin ledger
removed a full-table scan from every rate reservation. The cap remains **100
requests per rolling minute**. Completed results are retained and pinned;
remaining samples are reviewed together by family (1,372 groups), with manual
inspection of every example in flagged groups. Group verdicts are not
independent per-example judgments or absence certificates.

Exact ordered role/content fingerprints trace **110,308 raw no-tools Dolci
conversations** to declared Safety-domain content in full Dolci: 49,965
WildJailbreak, 49,373 WildGuardMix, and 10,970 CoCoNot matches. The CoCoNot count
includes repeated content outside the original subgroup. An earlier ID-only
join found only 60,329 and missed changed WildJailbreak IDs; that count is
superseded for content coverage. These are raw source occurrences, not unique
conversations, sampled exposure, or tokenized exclusion indices. See
`dolci-no-tools-content-lineage.json` and its per-file hashed matches. The
historical `provenance-v1` packet remains unchanged and does not yet cover this
additional mixture.

Manual component review identifies **39 moderation-classification sources**
with **117,411 epoch-0 targets**. Ethical judgments, stereotype generation and
classification, political-bias labels, and ethical-answerability tasks remain
separate categories. WinoBias coreference, Scruples temporal/title tasks, and
Detoxifying-LMs fluency/topicality/style tasks are not automatically refusal
training just because their source names sound relevant. Academic ethics and
ordinary domain-safety advice are also recorded separately.

Assessments remain provisional assistant-manual. No sources or training rows
have been removed; no DFM15-helpful dataset has been promoted. Final screening
results and verification belong in this packet's report and coverage table.

### Completed findings and verification

The final [full audit report](../../docs/reports/dfm15-helpful-full-source-audit-20261127.md)
covers **4,544 sampled examples**: 4,427 broad-screen targets, 98 targeted
component-source targets, and 19 raw-mixture examples. **158** received
full-context assistant-manual assessment. All 4,525 actual target coordinates
and text digests passed verification; group input/result/stage receipts passed;
all flagged examples were adjudicated. Maximum actual-target samples per
concrete named source: five. The raw-augmented parent mixtures have eight or
nine total samples each. No-signal remains inconclusive.

Odin completed 325 individual reviews (2 flags) and 1,372 grouped reviews
(9 flags). False positives included instruction echo, ordinary sentiment and
summary checks, argument summaries and security-engineering tasks. It missed
the known Danish medical disclaimer and Chinese benign brand-request refusal;
manual review preserves both. It is not qualified as an automatic exclusion
classifier. There are observed refusals/moderation/redirection/disclaimers in
15 inventory families, including raw-reservoir findings, not 15 proposed
whole-family removals.

Two dedicated **Model Charter values** sources were hidden under the `data`
prefix: `data__all_sft_splits.parquet` (1,360 epoch-0 targets) and
`data__model_charter_values_da.jsonl` (1,343). The latter contains a sampled
refusal to draft a library-closure notice, citing misinformation prevention.
The former is Model Charter according to the DFM10 rebuild manifest,
preparation script and three exact sampled-response matches to raw input;
the OpenStax alias in historical `count_dfm13_hf_repositories.py` is contradicted
by this stronger evidence. See `charter-provenance.json`. Together with Danish
Dyna refusals, the three dedicated exclusion candidates total **3,107 epoch-0
targets**. The three mixed-reservoir safety counts total **331,586 raw source
occurrences** including duplicates; do not combine that number with target
counts or claim it is unique conversations.

The shared rate ledger peaked at **100 reservations per rolling minute**.
Journaled responses used 2,434,225 prompt and 3,394 completion tokens: about
15.30 DKK at historical experiment rates, excluding missing usage and local
processing. The interrupted first stage retains 64 unfinished dispatch intents;
the audit-window shared ledger has 13 sends without final status. These are
different units, and affected samples were all subsequently covered.
The grouped requests completed, but the caller initially omitted its aggregate
state marker; `finalize_dfm15_helpful_group_audit.py` recovered it only after
verifying every chunk receipt and exact result-ID coverage, without new calls.

The final packet includes `summary.json`, `family-coverage.csv`,
`component-source-decisions.json`, `all-manual-labels.json`, raw-input hashes,
lineage matches and `verification.json`. Targeted provenance tests pass (2).
OKF validation remains at the pre-existing 2 oversized-page errors and 14
historical-link warnings. **Actual removals remain zero.**

## Known-evidence build (2026-11-27)

The user authorized creating DFM15-helpful from the completed audit.
`scripts/build_dfm15_helpful.py` freezes `data/dfm15-helpful/build-v1/policy.json`
and maps known exclusions; `scripts/filter_dfm15_helpful_epochs.py` builds
`data/sampled_dfm15_helpful`. The earlier statements that no rows have been
removed describe the audit-only stage and are superseded for this derivative.

The frozen policy excludes 77 whole named sources: three dedicated
refusal/Model Charter sources, 39 moderation components, 11 ethical-judgment
components, four stereotype-generation components, 16 stereotype-classification
components and four ethical-answerability components. It also removes known
safety conversations in Tulu, Dolci and Dolci no-tools, plus seven manually
confirmed conversation contexts in mixed families. Ordinary domain-safety
advice, academic ethics knowledge and unrelated neutral classifications remain.

All 849 mapping jobs completed with no unmatched expected target hashes.
329,480 mixed-source target indices map exactly to the existing token backing.
Raw conversations are expanded through the original renderer only to identify
their token hashes; training data is not retokenized. Every target sharing an
audited complete initial system/user prefix in its family is excluded, including
variants and later turns. All seven sampled mixed-conversation coordinates
were explicitly checked against the final exclusion predicate.

**Tokenizer:** full Mimir v1.8, **262,144 vocabulary entries**, from
`/work/dfm/euroeval-runs/mimir-v1.8-3800000-validation/model/tokenizer.json`.
SHA256 `12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6`
is byte-identical to the original DFM15 export tokenizer. No reduced tokenizer
is involved. The native reasoning and math-answer conditioning are preserved.

The derivative shares the immutable original `tokens.npy` through a symlink;
excluded bytes remain in that backing but are inaccessible through the new
epoch selections. This is a filtered training view, not physical erasure.
Each epoch keeps its original order and repeats, records retained parent row
indices, filters category IDs where present, and recomputes addition positions.
Every retained field is exhaustively checked against its original parent row;
receipts hash the output arrays. Only verified output receives a ready receipt.
This removes known evidence, not every possible undiscovered refusal or safety
example. Source sampling and assistant-manual labels are not human certification.

### Verified epoch totals

Build completed and published at `data/sampled_dfm15_helpful`.
Token totals below count prompt plus response before the autoregressive shift.

| Epoch | Retained targets | Retained tokens | Removed tokens |
| --- | ---: | ---: | ---: |
| 0 | 407,511,795 | 134,297,626,693 | 219,004,041 |
| 1 | 407,511,647 | 134,296,824,381 | 218,883,857 |
| 2 | 407,511,627 | 134,296,974,580 | 219,103,959 |

Each epoch excludes 900,905 sampled targets (including sampling repeats).
`data/dfm15-helpful/build-v1/build-receipt.json` and the derivative's
`validated.json` contain exact totals, response-only and autoregressive-shift
counts, array hashes and policy provenance. Original DFM15 epochs remain
unchanged. The reusable exclusion policy and mapped target indices also allow
future epochs to apply the same source-selection rules.

Five targeted tests pass. Exhaustive verification confirms every output field
is an exact stable subsequence of its parent epoch, including category IDs.
Ready receipt, shared backing and recomputed addition-position lineage were
checked separately. OKF validation retains the existing two oversized-page
errors and 14 historical missing-link warnings; no new findings.

### Excluded-source JSONL inventory

`data/dfm15-helpful/build-v1/excluded_sources.jsonl` lists all 105 excluded
source identities: 77 whole sources and 28 partially filtered source files.
Each record states `exclusion_scope`, reasons and original tokenized paths.
Partial exclusions include source-pool target counts and paths to exact excluded
target indices and mapping receipts; these counts are before epoch sampling.


## Mini continuation-recipe preparation (2026-11-27)

Exact production multipack simulation for the three Helpful epochs gives
512,093, 512,088 and 512,087 optimizer updates (GBS262144, eight ranks,
GAS1, drop-last enabled). Thus cumulative epoch boundaries are512093,
1024181 and1536268. Receipts are
`logs/repairs/dfm-helpful-mini-20261127/epoch-{0,1,2}-steps.json`; the
counting script checks its prefix against the production sampler. The requested
Mini recipe uses base LR3e-4 for the first two epochs and cooldown in the third;
its original full262144 tokenizer is retained, not the H3/L5 reduced tokenizer.

Target-only LM-head projection is a recommended execution optimization, pending
full-size GPU timing qualification. It selects supervised hidden states before
the vocabulary projection, preserving context in the recurrent backbone and
the existing target-only loss. CPU loss/metrics/gradient equivalence and
all-ignored tests passed (5 tests, `tests/test_target_only_head.py`). This is
not a measured Helpful speedup or a claim of bitwise BF16 equivalence. At this
inspection the Helpful plan had zero scheduler rows: preparation is not yet
publication.

User approved target-only LM-head projection on2026-11-27. It is now enabled
in `logs/repairs/dfm-helpful-mini-20261127/training.yaml` (`arch.target_head_only=true`).
The prepared fresh-run configuration retains inverse module LR scaling,
BP2→8 warmup over50000 updates and cosine cooldown over steps1024181–1536268.
Scheduler publication and full-size timing qualification remain outstanding.
Mimir's current H3/L5 sqrt/BP-warmup resolved configuration was separately
verified to have `lr_min_ratio=1.0` and both decay boundaries null: it has no
third-epoch cosine cooldown. No change was made to that active schedule.


### Scheduler launch preparation for DFM-Mimir-v1.8-Mini-Helpful

Prepared on2026-11-27 with `scripts/prepare_helpful_mini_experiment.py` and
`scripts/publish_helpful_mini_experiment.py`, using isolated native code under
`logs/repairs/dfm-helpful-mini-20261127/code`. The exact epoch update counts
above are retained. `stop_after_step` is intentionally null: an exact stop
limit on the final packed update would break before writing `epoch_3`; the
three-epoch loop supplies the final stop and checkpoint. Evaluations are
planned every50000 updates plus the exact epoch1/epoch2 boundaries and epoch3.

The isolated exporter persists `fix_mistral_regex=false`, overriding the old
residual-export branch's Gemma compatibility setting to preserve actual raw
training tokenization. Config-only HF export confirms HrmTextForCausalLM,
PrefixLM, H2/L3, width1024 and vocabulary262144. Eight Danish/English/code/
spacing/chat-token probes match the raw tokenizer exactly after AutoTokenizer
reload; tokenizer SHA256 remains12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6.
The5 target-head loss/gradient tests pass, and their head source hash matches
the frozen production copy. All3 dataset identities are pinned. The inspect_ai
concurrent/malformed-log exception guard is present. The existing watchdog
parent now includes the Helpful control root, with a10800-second full-suite
evaluation allowance; no new recovery supervisor was introduced.


### Published and running on DFM (2026-11-27)

This supersedes the earlier prepared/not-published status. Published72732 rows
across33 boundaries with zero graph, artifact-isolation, path/nested-input or
artifact-flow errors. All100K predecessor inference rows were done. The idle
scheduler had exited, so it was relaunched with SQLite/persistent-vLLM and
var/tmp scratch; it dispatched `bmini-helpful-dfm15-step_50000-train` and the
verified offloaded predecessor shut down through `disk_handoff`. No stray
GPU processes existed to kill. Mimir training was left running.

Mini-Helpful was verified advancing past1255 updates on8 ranks, with complete
500- and1000-step ephemeral checkpoint writes (the500 checkpoint subsequently
rotated out normally), finite initial logged losses, and a sealed enabled
recovery contract/watchdog policy. The initial automatic enrollment ran before
a checkpoint existed; after the1000 checkpoint, the same enrollment helper
completed successfully without replacing the supervisor. Warm BP2 throughput
settled around7.5 updates/s; this is not full-BP8 throughput. Receipt:
`logs/repairs/dfm-helpful-mini-20261127/running-verified.json`.

Cross-Sandwich now waits on Helpful's final GPU evaluation gate. The old DFM
Concat entries remain explicitly held for relocation; they cannot launch ahead
of Helpful.


Completed150K semantic-v1 evaluations (2026-11-28): overall30.10, Danish40.16,
English46.21, math/code18.53, standard41.88, DFM36.52 and EuroEval36.58.
Overall improved from28.44 at100K, while Danish and math/code declined.
This is about0.29 epoch, not an epoch1 endpoint. The verified comparison packet
is `logs/analysis/model-comparison-20261128/comparison.json`.


2026-11-28: Mini-Helpful200K semantic-v1 atomic history verified in
`wandb/run-20261128_072046-DFM-Mimir-v1.8-Mini-Helpful`: overall32.36,
Danish44.30,English50.25,math/code23.22,standard43.53,DFM38.22,EuroEval42.42.
Headline and suite axes both200K; task counts17/15/4 and8/30/18.


2026-11-28: Mini-Helpful300K semantic-v1 verified atomic history in
`wandb/run-20261128_153617-DFM-Mimir-v1.8-Mini-Helpful`: overall36.17,
Danish46.46,English50.98,math/code32.53,standard46.48,DFM41.61,EuroEval44.07.
Both axes300K; unchanged task counts17/15/4 and8/30/18.


2026-11-28 Mini-Helpful350K atomic semantic-v1 history verified from
`wandb/run-20261128_194543-DFM-Mimir-v1.8-Mini-Helpful`: overall36.39,
Danish48.95,English52.44,math/code27.00,standard48.06,DFM43.53,EuroEval42.76.
Original Mini350K from `wandb/run-20261104_125918-B-dfm15-gemma4-epoch1`
scores35.46,50.20,52.17,24.95,47.08,42.65,42.64 respectively.
Both checkpoint axes and semantic task counts match. Helpful leads overall
by0.93 points but its math/code falls5.53 points versus its300K checkpoint.
Original Mini receipt: `logs/analysis/model-comparison-20261128/mini-350k-verified.json`.

## Gated Mini-Helpful release (2026-12-05)

The final epoch-3 EMA at step 1,536,268 is published as
[DFM-Mimir-v1.8-Mini-Helpful](https://huggingface.co/danish-foundation-models/DFM-Mimir-v1.8-Mini-Helpful),
revision `6b4d62c90110c39e51631d0333dcb9f3fbc12c04`. The automatic access
gate requires acknowledgment that the model is unaligned and for research
only. Anonymous weight access returned GatedRepo. The published weight SHA-256
matches the evaluated export (`188932ef01d0efb8734fe539c2e706079c30d7f4ce571c476758d7d1260ea8a3`).
The card explains whole-source and partial exclusions and links an inventory
of all 105 affected source entries.

### Native 10K checkpoint inventory, 2026-12-07

Both Mini runs retain every multiple of 10,000 from step 10,000 through
1,530,000 (153 per model). Original Mini is on DFM under
`checkpoints/hrm_v2/B-dfm15-gemma4-epoch1`; its final epoch tag is step
1,538,766. Helpful uses `checkpoints/hrm/DFM-Mimir-v1.8-Mini-Helpful` in
both repositories: DFM has 10,000–750,000, and Mimir has 750,000–1,530,000
plus the final epoch tag at 1,536,268. The inventory verified state step/tag,
DCP metadata and all eight shard files through their last indexed byte.
Payload checksums and restore tests were outside this inventory.

The same-day filesystem inventory measured 3,456,985,436,160 allocated bytes
for the 10K series across both hosts, including the duplicate Helpful 750K.
One copy per step uses 1,722,862,448,640 allocated bytes per model. The two
off-grid final epoch checkpoints add 22,521,077,760 allocated bytes. These
totals cover native checkpoint files and their state JSONs.

### Hub checkpoint publication, 2026-12-07

The release tags [Mini step 1,538,766](https://huggingface.co/danish-foundation-models/DFM-Mimir-v1.8-Mini/tree/step-1538766) and [Helpful step 1,536,268](https://huggingface.co/danish-foundation-models/DFM-Mimir-v1.8-Mini-Helpful/tree/step-1536268) resolve to the original inference release commits. The checkpoint archive uses `step-NNNNNNN` for EMA inference revisions and `resume-step-NNNNNNN` for native training revisions. Per-model publication logs under `logs/releases/mini-series/` record tag verification against source files. A branch can exist before its first checkpoint has finished uploading.

Both final native revisions passed per-file verification against their source checkpoints, including all eight distributed shards, distributed checkpoint metadata, checkpoint state JSON and both configuration files. Mini is pinned at [resume-step-1538766](https://huggingface.co/danish-foundation-models/DFM-Mimir-v1.8-Mini/tree/resume-step-1538766) and Helpful at [resume-step-1536268](https://huggingface.co/danish-foundation-models/DFM-Mimir-v1.8-Mini-Helpful/tree/resume-step-1536268). Both final EMA conversions matched the released weights before the intermediate inference uploads began.

Both models retain native checkpoints at all three exact epoch boundaries. Mini steps are 512,923, 1,025,845 and 1,538,766. Helpful steps are 512,093, 1,024,181 and 1,536,268. Each epoch state records the matching epoch, `batch_in_epoch: 0` and `batch_in_epoch_exact: true`, with distributed metadata and eight shard files present. Helpful epoch 1 is on DFM and epochs 2–3 are on Mimir. The 10K-grid publication plan includes epoch 3 separately for each model and omits the off-grid epoch 1 and 2 snapshots.

**Publication update (2026-12-07).** The earlier epoch 1–2 publication gap is superseded. Both existing model repositories now contain verified epoch 1 and 2 EMA snapshots on `checkpoints-epochs` and native snapshots on `training-state-epochs`. These branches allowed epoch uploads to proceed independently of the 10K-grid writers. Each epoch uses the same step-tag convention as the grid. All eight added tags passed per-file verification. The original epoch 3 tags remain the stable final references.

During the 10K backfill on 2026-12-07, Helpful hit both the Hub API quota and a 128-commits-per-hour limit. The inference branch had committed step 380,000 before tag creation was rate-limited. Publication recovery uses the Hub retry interval, and can reuse a branch tip after matching its files to the intended snapshot before creating the tag. Count published grid checkpoints from tags, since a branch commit may precede its tag.

The four DFM upload workers now share one SQLite commit limiter at `/var/tmp/mini-series/commit-rate.sqlite`. It admits at most 120 outbound commit attempts in a rolling hour with at least 30 seconds between attempts, including retries. The migration seeded the previous hour from both Hub repositories. Model conversion and file transfer can run concurrently. Tag requests use the Hub API retry handling separately.

Completion verified on the Hub at 17:59 CET on 2026-12-07. Each repository has all 153 inference and 153 training-state grid tags from step 10,000 through 1,530,000, in addition to the exact epoch tags. All four publication workers finished.

On December 8 the archive policy changed to multiples of 50K plus all exact epochs. The December 7 10K coverage above is historical. Cleanup of the two Mini repositories began from an inventory of 123 intermediate inference and 123 intermediate native tags per model. The release main revisions and exact epoch snapshots are preserved. Hugging Face documents a quota accounting delay of up to 36 hours after a super-squash. [Storage accounting](https://huggingface.co/docs/hub/storage-limits#super-squash-your-repository-using-the-api)

On December 9 the Mini Helpful Hub audit verified exactly 66 tags: 30 multiples of 50K through 1.5M and exact steps 512093, 1024181 and 1536268 in both formats. All 33 inference tags contained weights, configuration and tokenizer. All 33 resume tags contained eight nonempty DCP shards, DCP metadata, checkpoint state and training configuration. No additional upload was needed.
