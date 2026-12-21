---
type: Reference
title: DFM16 current inventory and Dyna review
description: Receipt-verified sampled additions, baseline decision and outstanding Dyna work.
status: draft
confidence: high
last_updated: 2026-12-16
---
# DFM16 current inventory

Parent: [DFM16 plan](dfm16-plan.md).

The [December 16 v12 inventory](dfm16-v12-editorial.md#local-cpu-qualification-on-december-16)
supersedes earlier local sample counts. Training and distribution remain disabled.

## Baseline decision and Dyna review (2026-11-30)

User explicitly chose to retain the full DFM15 baseline for DFM16. Do not
carry forward DFM15-helpful exclusions; that derivative remains separate.

Rechecked all 95 Dyna audit chunks against input/result hashes and exact ID
coverage: 24,111 reviewed, 17,532 accepted, 6,579 rejected, no unresolved rows.
The controller's terminal state is `complete_without_sampling`.

| Source | Reviewed | Accepted | Rejected | Accepted tokens, repeat 1 |
| --- | ---: | ---: | ---: | ---: |
| Norwegian DynaWord transformations | 8,540 | 6,867 | 1,673 | 10,598,754 |
| Swedish DynaWord transformations | 9,558 | 9,086 | 472 | 13,155,481 |
| Norwegian dynaword-no-bt instructions | 6,013 | 1,579 | 4,434 | 725,399 |
| Total | 24,111 | 17,532 | 6,579 | 24,479,634 |

Evidence: `logs/dfm16/dyna-audit-sample-20261027/accepted-summary.json`,
`status.json`, and `accepted/*/prepared.json`. Tokenized arrays are nested
under `tokenized/direct/<shard>.jsonl/`, not directly under `tokenized/`.
All accepted shard arrays were rechecked: row counts and prompt-plus-response
token sums equal the receipts, lengths fit 4097, and response ends stay within
the token backing. The accepted subset uses the full Mimir v1.8 tokenizer hash. No new sampling
or GPU auditing was launched during this review.

The early grounding-readiness and preparation notes below are historical;
the subsequent audit and accepted-only tokenization supersede their pending
status. Inherited-corpus exact overlap remains explicitly pending in the
preparation records and is not implemented by the queue's finalizer. Danish
Laya has no local parquet payload; its last recorded access attempt failed
with gated HTTP 403. Its ctx1024 train conversion and train/test document-ID
checks remain outstanding. The 26.3% acceptance of dynaword-no-bt warrants
reviewing examples before changing its conversion or salvaging rejections;
binary model verdicts do not supply a measured error taxonomy or certification.
A limited inspection of three rejected instruction excerpts in the final audit
chunk showed historical government-document prose used directly as answers,
including document-relative dates/context. This suggests a conversational-fit
issue worth checking; it is not the judge's recorded rationale or an estimate
of prevalence across rejections.

## Receipt-verified inventory (2026-11-30)

Rechecked the published `data/sampled_dfm16/ready.json` and `additions.json`.
The existing sampled build contains precisely the 15 additions below, totaling
3,566,712,534 added prompt-plus-response tokens per epoch (repeats included).
Its mean total is 138,082,851,704 tokens per epoch. These are sampled exposures,
not full prepared-reservoir sizes. Complete-example length eligibility excludes
long examples rather than truncating them.

| Addition | Sampled tokens per epoch |
| --- | ---: |
| `nvidia/Nemotron-RL-knowledge-mcqa` | 76,224,098 |
| `nvidia/OpenScienceReasoning-2` | 1,977,194,939 |
| `Lexmount/WebJev` | 77,741,136 |
| `osunlp/Mind2Web` | 75,406 |
| `AgentGym/AgentTraj-L` | 323,854,046 |
| `tasksource/nli4ct` | 2,732,094 |
| `copenlu/fever_gold_evidence` | 85,415,985 |
| `LocalLLaMA/typed-decisions` | 3,047,505 |
| `ZefanCai/Open-Jev` | 153,152,203 |
| `ZefanCai/Open-Jev-v1.1` | 31,858,446 |
| `bigcode/commitpackft` | 549,670,862 |
| `emozilla/quality` | 4,242,864 |
| `qiaojin/PubMedQA` | 162,877,858 |
| `local/executable-curriculum` | 99,510,942 |
| `schneiderkamplab/synth-kg-text-hetionet` | 19,114,150 |

The receipt explicitly inherits full DFM15, **not DFM15-helpful**. Therefore
this historical DFM16 build retains the inherited Model Charter/refusal sources
that were subsequently removed from the helpful derivative. No rebase or new
sampling was performed during this inventory check. Its tokenizer hash remains
the full 262,144-entry Mimir v1.8 identity used for DFM15.

Later work is separate from this published build: Dyna refresh preparation and
audit, expansion-source conversions/audits (including UltraData, ToolMind,
SWE-smith, OpenThoughts3 and NVIDIA agentic sources), and SimpleStories
generation. The full-scale English status file still records `admitted: 0`;
its process-phase text is historical and is not evidence of a live worker.
The expansion `accepted` directory is empty at this inspection. Earlier audit
accept counts are not sampled-corpus admissions. Additional generation/verifier
work on structured outputs, SynLogic, calendar and Dolci RL is also outside the
15 sampled additions. Preserve historical audit/quality failures when resuming.


## Grooming queue additions (2026-11-30)

User requested **MultiSynt/MT** as a consideration. Hub discovery resolves this
to the `MultiSynt` organization family `MT-Nemotron-CC`, `MT-HPLT2c`,
`MT-Reasoning-Prompts` and `MT-Reasoning`; this is distinct from
`openeurollm/EuroMultiSynth-Instruct`. Pinned candidate revisions and review
checks are saved in `data/dfm16/grooming-queue-20261130.json`.
These are consideration-only entries, not training admissions or a generation
launch. Review language/direction coverage, inherited overlap, train/test and
translation-family separation, translation quality, reasoning/target availability,
source lineage and measured token contributions.

## All-owner Dyna refresh scan (2026-11-30)

User requested all DynaWord and DynaInstruct datasets across owners and languages,
with no duplicate imports, specifically retaining the direct inherited Koolbardi
route. The [detailed review](../../docs/reports/dyna-source-scan-20261130/report.md)
and JSONL repository/component inventories are under
`docs/reports/dyna-source-scan-20261130/`.

Discovery covers 43 repositories from four name searches plus the old inventory.
A broad `dyna` search returned 1,195 datasets; normalized DynaWord/DynaInstruct
matching recovered the same 43, with no additional repositories. Owners include
SlayerLab, oliverkinch, schneiderkamplab, syvai, V4ldeLund, gustavidun and
dynaword-agent as well as danish-foundation-models. All languages are in scope.
945 source cards were saved. Of 1,001 component Parquet inspections, 993 yielded
9,692 bounded preview rows; five skipped oversized row groups and three failed
gated access (Laya ctx1024/ctx16k and Danish extractions). This is not a random
population or complete manual quality audit; long preview fields are clipped.

New packaging: Danish 31 components / 4,490,250 rows, Faroese nine / 29,103,
Icelandic 23 / 288,407, Norwegian two / 7,277. These are not net-new counts.
Twenty-one Danish components have recognizable inherited lineages; ten novelty
candidates total 545,412 rows before exact overlap/quality/length checks. Do not
re-import inherited Koolbardi, parliamentary correction or existing transformed
DynaWord exports through a differently named composite. Some inherited sources
have repaired routes that must not be replaced by original uncorrected versions.

English (75 components) and German (53) are new raw-source inventories for possible
supervised transformations, not automatic raw continuation. Samples reveal OCR,
front-matter and markup issues. English GSM8K and Aya contain original test-file
URLs: transforming such text does not remove evaluation contamination. Several
new Faroese/Icelandic instruction components explicitly package benchmark/dev/test
material; per-component dispositions are in `new-sft-candidates.jsonl`.

Polish payload changes include withdrawn parliamentary documents, not only added
text. The new Polish pretraining mix is derived from the existing corpus and stage
references repeat documents. Treat it as an alternative selection, not an additive
independent dataset. Danish/Norwegian raw payload changes since October 27 are
metadata-only; unchanged Swedish and other collections retain earlier outstanding
conversion opportunities. No sampled dataset or admission policy was changed.

The supplied HF credential authenticates (HTTP 200), but the Laya payload still
returns 403 because author approval is pending. Only access outcomes, not the
credential, are stored in `data/dfm16/dyna-v1/laya-access-20261130.json`.

### Verified Koolbardi duplicate and exclusion from proposed additions

`koolbardi-overlap-verification.json` in the November 30 review records direct
verification of all 32 inherited shard SHA256s against the manifest pinned by
the new DynaInstruct converter, 535,930 inherited rows, and exact complete-message
matches for ten sampled repackaged conversations. The full new 4GB Parquet was
not exhaustively compared. Its entire `koolbardi-da` component is excluded from
proposed additions; preserve the inherited direct DFM11 route.
`dedup-policy.json` records this explicit decision and the remaining candidate
content/family overlap checks. No new source has been admitted by this scan.

## Dyna CPU preparation and audit handoff (2026-11-30)

The user's “go ahead” started the versioned refresh at
`data/dfm16/dyna-refresh-v2-20261130/`. This retains the full DFM15 baseline,
including sources excluded only from DFM15-helpful. The pinned selection contains
32 eligible SFT components / 845,364 input rows. Another 33 newly packaged
components remain held for inherited lineage, evaluation overlap or identity
content. All selected files were downloaded at pinned revisions and SHA256 checked.

CPU preparation produced 822,177 distinct complete conversations after removing
4,886 repeated conversations. Holds include 17,993 rows without a verified original
train split, 226 over-context examples, 69 unresolved Wikipedia-markup examples and
13 empty/nontext examples. Native rendering uses the original 262,144-token Mimir
v1.8 tokenizer and DFM16 template, with complete targets limited to 4,097 tokens.
No target is silently truncated. Gatitos requests now ask for valid translation
alternatives rather than an unavailable source order; answers remain unchanged.
The first failed Icelandic-header attempt is preserved under `corrections/`.

The exact-target scan covered 39,865 inherited source pools, including DFM16
additions, with no unresolved pools. It found 4,541 matching unique new targets.
This is conservative comparison against full inherited pools (potentially broader
than sampled selections), not semantic or near-duplicate certification. Conditioned
math additions use signed int32 token backing and epoch-level indices; the scanner
restricts those indices to their declared source token intervals across all three
epochs. The first unresolved receipt and summary are preserved before correction.

After inherited/legacy exclusion, 817,960 whole conversations with 818,298 eligible
target occurrences are staged in `novel-audit-inputs/`; 4,217 conversations had no
remaining novel target. Novel later assistant turns retain their full preceding
context. Shared target prefixes are deduplicated only among accepted outputs, so
a rejected conversation cannot consume a target from a later accepted conversation.
These candidates are **not yet semantically accepted or sampled**.

**Supersedes the earlier pending inherited-overlap status for the October batch:**
all 17,532 previously accepted targets survive exact inherited overlap checking,
representing 24,479,634 tokens before sampling/repetition. Prepared source views
under `legacy-accepted/` preserve immutable original token backing. New accepted
outputs will use ordinary sharded tokenization with 128 workers, no tokenization
cache, and the same full tokenizer/template. No epoch dataset has been changed.

The handoff uses `audit_pipeline`, plain accept/reject, non-thinking, 32 review
tokens, one retry and 128 concurrent requests per server. It waits for verified
matching model/context capacity on existing ports 8800–8807; it does not launch or
stop GPU servers. Live state is in `workflow-status.json`; accepted-only
materialization follows completed audit receipts. Invalid or missing reviews are
withheld. Eleven focused tests pass, including split contamination, request repair,
format-sensitive hashes, novel-turn preservation, accepted-only duplicate ownership
and the epoch-backed signed-token regression.

Raw conversion remains outstanding: `raw-source-worklist.jsonl` records 818 file
workitems across 11 repositories with document selection, inherited lineage,
train-partition, coherent-window and native transformation requirements. English
GSM8K/Aya require recovering original SFT/splits rather than converting flattened
test-bearing text. Polish alternative mixtures are not additive independent data.
MultiSynt/MT remains consideration-only in the grooming queue; Laya remains gated.

Handoff process PID 3386740 was launched detached and verified alive on November
30. Its initial state is `waiting_for_matching_shared_audit_servers`: none of the
eight ports currently advertises `google/gemma-4-26B-A4B-it` with sufficient
context. All 3,196 staged chunk hashes/counts and legacy target indices were
verified. The OKF check retains the same two pre-existing oversized-page errors
and 14 unresolved-link warnings; this change adds no diagnostics.

### TrustLLM atlas added to grooming queue (2026-11-30)

User requested [census.trustllm.eu](https://census.trustllm.eu/). Added the
**TrustLLM Post-Training Data Atlas** to
`data/dfm16/grooming-queue-20261130.json` as a consideration-only discovery and
coverage catalog, across all listed languages. The homepage was retrieved
successfully and inspected; underlying exports have not yet been audited.
Review underlying SFT datasets, contributed prompts/preferences/corrections,
source-specific terms and task/domain gaps. Reconcile each source against the
full inherited baseline and Dyna refresh before proposing additions. Catalog
counts and sampled machine labels do not establish net-new rows or independently
certified quality. No dataset admission is implied by the queue entry.

### MultiSynt/MT triage to audit queue (2026-11-30)

Supersedes the earlier consideration-only status: the user authorized routing the
next item to DFM16 preparation or auditing. All four MultiSynt repositories are
now in `data/dfm16/multisynt-audit-queue-20261130.jsonl`, with pinned revisions,
ordered priorities and separate conversion prerequisites. No direct admission.

1. MT-Reasoning first: complete English/German/French prompt, reasoning and response
   fields; card reports 17,354,716 rows per language. Audit correctness and translation
   fidelity by shared ID. French preview shows grammatical problems and escaped
   apostrophes in reasoning. Preserve reasoning/response separation during inspection.
   Card metadata says Apache-2.0 while its body says CC0; reconcile provenance.
2. MT-Reasoning-Prompts: nine translated prompt languages including Danish, without
   answers. Requires prompt audit and verified target construction before SFT use.
3. MT-Nemotron-CC: translated documents in 16 languages, including Danish, plus
   overlapping translator variants. Audit and construct grounded tasks; do not import
   all/parallel/additional views or translator versions as independent data.
4. MT-HPLT2c: English-source translations into German/Finnish/Spanish/Swedish.
   Document audit and conversion route; initial Swedish viewer request returned 503.

Evidence is saved in `data/dfm16/multisynt-review-20261130/`: pinned cards and Hub
manifests, current viewer previews, inherited name matches and hashes. Viewer
previews are not revision-certified random samples or population quality estimates.
Name matches include Glaive tool-use and Nemotron instruction datasets, which are
not proof of overlap with these specific source families. Record-level overlap
remains a queued prerequisite. Upstream token counts are not Mimir token estimates.
Audit execution has not started; TrustLLM atlas is the next consideration item.

### TrustLLM Atlas triage completed (2026-11-30)

Supersedes consideration-only status: routed the Atlas to
`data/dfm16/trustllm-audit-queue-20261130.jsonl`, with 24 source-family tasks and
one contribution-release discovery task. No direct training admission or audit
execution. Saved public pages, source links, 23 pinned cards, access outcomes and
hash receipts in `data/dfm16/trustllm-review-20261130/`.

The inspected Atlas uses the October 17 census snapshot. Its methodology explicitly
marks model labels unvalidated; its transparency page reports no human checks yet.
These labels can prioritize review, not certify admission. The public explorer
contains a sample, not an export of every source record. Discovery covered all
eight labelled languages with the low-quality-source filter disabled; MURI also
covers the five smaller Germanic languages listed in the transparency table.

Priority candidates/routes:

- `AnnikaSimonsen/TrustLLM-reformulation-prompts`: culturally adapted prompts in
  eight languages. Pinned card reports 6,937 records; actual viewer schema has
  prompt and contributor metadata, no answer field, despite a synthetic-response
  statement in the card. Queue prompt review and answer generation/audit; keep
  reformulation families together and contributor metadata out of training input.
- `hafsteinn/dolci-instruct-translations`: resolve access and upstream lineage.
  The Atlas-linked revision returned 401 anonymously and 404 with cached HF
  authentication. Availability is unresolved, not a verified usable source.
- Dutch/Nynorsk preference sources: inspect preference schema and chosen answers
  before constructing SFT examples. Do not treat rejected responses as targets.
- Dyna families link to the existing Dyna workflow. Dolci, Aya, Scandi, Setur,
  SkoleGPT and Dutch UltraChat have inherited name/lineage candidates; reconcile
  exact content before proposing deltas. Name matches alone do not prove overlap.
- Other listed SFT families receive source-overlap and quality audits. MURI is
  reconciled by component with the Dyna route. Atlas exclusions are evidence to
  inspect, not new blanket DFM16 exclusions.
- Contribution releases: the site describes CC BY 4.0 releases credited to
  “TrustLLM contributors”, but no public versioned export link was found on the
  inspected pages. Locate an actual release before planning ingestion.

The catalog's source links can list multiple providers for a shared example
(e.g. AI-Sweden/OpenEuroLLM Dolci and Setur/Dyna); preserve those links as overlap
evidence rather than treating them as independent examples. Both incremental
consideration items, MultiSynt/MT and TrustLLM Atlas, are now routed to queues.

### TrustLLM generation authorized and queued (2026-11-30)

User explicitly authorized generation and audits. Added
`data/dfm16/trustllm-generation-queue-20261130.jsonl` for answers to eligible
TrustLLM reformulation prompts across all eight languages, after acquisition,
overlap checks and prompt review. Linked a dependent complete-conversation audit
in the existing audit queue (now 26 tasks including source/discovery work and the
new generated-answer audit). These are queued work specifications, not running
workers or sampled additions. Complete source prompts and attempt lineage are
preserved; contributor metadata stays out of model input.

Both newly requested grooming items have now been routed. The next recommended
review is the existing expansion backlog, starting with UltraData-SFT-2605:
reconcile conversion and audit receipts before deciding whether to materialize
accepted data or queue unfinished audits. The earlier inventory found no accepted
expansion materialization; historical preparation counts alone are not admission.

### UltraData accepted-only preparation (2026-11-30)

Reconciled the full conversion manifest for `openbmb/UltraData-SFT-2605` revision
`affda6aca75e7cff78e73f93ad08d4c3b01f097c`: 76,158 chunks / 9,708,091 candidates.
The historical audit completion state reports 8,595,404 accept, 1,112,656 reject
and 31 infrastructure/invalid reviews. This supersedes the old pending-audit
snapshot; accepted materialization was missing.

Launched `scripts/prepare_dfm16_ultradata_accepted.py --workers 128` detached as
PID 3473751. It verifies every input/result hash, model/policy, ID set and receipt
count, materializes only accepted conversations in 298 groups, then invokes normal
sharded tokenization with the full Mimir v1.8 tokenizer, without a tokenization
cache. Direct and thinking targets keep their native rendering modes. Original
conversion/audit files remain untouched. Three focused tests passed, including
changed-input and duplicate-result-ID rejection; the first real chunk verified.

Outputs and live status: `data/dfm16/ultradata-accepted-v1-20261130/`. Launch state
is `verifying_and_materializing`; full receipt verification and final token totals
are not yet complete. Inherited content overlap remains a prerequisite before
sampling. No sampler or GPU launcher is invoked.

### Native small-language parallel data queued (2026-11-30)

User requested more parallel data from high-quality **original native texts** in
Faroese, Icelandic, Maltese and other smaller languages, translated into English
or other well-established target languages. Added source selection, translation,
sentence alignment and audit to `data/dfm16/grooming-queue-20261130.json`.
Generation is authorized but has not started. Select language-specific routes
where reviewed examples demonstrate good translation quality.

Keep original source text, document context and offsets; check omissions/additions,
numbers, entities, language and sentence alignment. Allow legitimate sentence
splits/merges through aligned spans rather than forcing incorrect one-to-one pairs.
Keep document families and translations together for overlap and evaluation
separation. This is source-small-language → established-language generation;
reverse-direction synthesis is not a substitute. Accepted pairs require audit and
a measured sampling proposal before admission.

### ToolMind accepted-only preparation and retained UltraData follow-up (2026-11-30)

User authorized ToolMind work in parallel and explicitly requested that UltraData
not be forgotten. `data/dfm16/preparation-followups-20261130.json` tracks both live
status/receipt paths and outstanding final totals, native-contract verification
and inherited/cross-addition overlap before sampling.

ToolMind revision `8020ed1c03c367e4eb720ac3828ab4b0b95d8baf` converted 368,611
inputs into 246,720 audit candidates in 1,928 chunks. Its completed historical
audit reports 205,736 accepted and 40,984 rejected, with no unresolved reviews.
Conversion retained 57,106 held examples (including 27,088 ambiguous tool-result
links), excluded 49,693 nonfitting examples, 15,088 duplicates and four examples
without training targets. Those exclusions remain preserved, not auto-repaired.

`scripts/prepare_dfm16_toolmind_accepted.py --workers 128` was launched detached
as PID 3476663. It reuses the strict audit-receipt verifier, rechecks accepted tool
schemas, arguments and call/result links, and verifies exact native rendering and
complete targets at most 4,096 tokens. Terminal assistant tool calls are legitimate
training targets; preceding calls must have their actual linked results. It writes
normal direct/thinking shards under `data/dfm16/toolmind-accepted-v1-20261130/`.
The first real chunk's 103 accepted rows passed native checks; the receipt and
expansion suites passed 12 tests. The detached workflow waits for UltraData's CPU
preparation to terminate before starting ToolMind's ordinary 128-worker tokenizer.
No inference calls, GPU launches or sampling are part of this preparation.

At ToolMind launch, UltraData had verified all historical receipts and completed
accepted materialization; its native tokenization was running. Use live status
files for completion, not these launch-time descriptions. Prepared sources still
require inherited content overlap reconciliation before sampling.

**Verified completion update, November 30:** UltraData accepted-only preparation
finished successfully: 8,595,404 accepted conversations expand to **8,599,554
assistant targets / 8,947,949,742 tokens**, repeat 1 before overlap reconciliation
or sampling. All 76,158 audit chunks reconcile, 31 invalid/infrastructure reviews
remain withheld, and zero targets exceed 4,096 tokens. Full tokenizer/template
hashes match the DFM16 native identity. This supersedes the launch-time “running”
state above; the follow-up ledger now marks UltraData prepared pending overlap.
ToolMind completed all receipt/native checks and moved to tokenization after
UltraData terminated successfully.

ToolMind's first tokenization exposed three non-supervisable assistant turns:
424,591 actual native targets versus 424,594 assistant-message count. Exhaustive
inspection of the accepted input shards located three conversations: one terminal
reasoning-only assistant without an answer/tool call, and two empty intermediate
assistant turns. These are **post-audit holds**, not silently repaired examples.
All three conversations and the prior receipts, affected shards/arrays and failed
status are preserved under `toolmind-accepted-v1-20261130/corrections/empty-assistant-turns/`.
The corrected adapter rejects empty assistant turns and counts native examples
rather than role occurrences. It rebuilds only three affected shards, retaining
205,733 conversations; historical judge counts remain unchanged. Fourteen focused
tests now pass, including empty and reasoning-only assistant regressions. Corrected
preparation was resumed as PID 3480807; final completion requires matching native
target totals, not merely a tokenizer completion file.

**ToolMind corrected completion verified, November 30:** 205,733 retained
conversations yield **424,583 assistant targets / 502,065,505 tokens**, repeat 1
before overlap/sampling. Zero targets exceed 4,096 tokens. Full tokenizer/template
hashes match UltraData and DFM16. All receipt/native checks and final target-count
reconciliation passed; only the three affected token shards were regenerated.
Both UltraData and ToolMind are now marked `prepared_pending_overlap` in the
follow-up ledger. They are prepared sources, not newly sampled DFM16 additions.

### SWE-smith accepted targets prepared (2026-11-30)

User authorized the next expansion source. Reconciled all 151 audit chunks for
`SWE-bench/SWE-smith-trajectories`, pinned revision
`08e109b4a59eaeebf80e4675cd125d42e7ac99a4`: 19,258 candidate target views,
18,737 accepted and 521 rejected. All input/result hashes, unique IDs, model/policy
and receipt counts verified. Native schemas, arguments, tool-result links and exact
rendering were rechecked for accepted views. Every view explicitly selects its
final assistant turn, retaining all preceding context; terminal tool calls remain
legitimate targets. These views span **8,750 distinct trajectory source IDs** and
must not be reported as independent full trajectories.

Ordinary native tokenization completed under
`data/dfm16/swesmith-accepted-v1-20261130/`: **18,737 assistant targets /
39,501,845 tokens**, repeat 1 before overlap/sampling. Zero targets exceed 4,096;
full Mimir tokenizer/template identity matches UltraData and ToolMind. Sixteen
focused tests passed, including explicit final-target selection. No new post-audit
holds were needed. Original conversion excludes unsuccessful trajectories, unknown
observations, duplicate views and individual nonfitting targets; these remain
preserved without truncating histories or fabricating results.

The accepted-source preparation script now supports explicit `--source` and
`--output` paths; SWE-smith used the shared ToolMind native-validation workflow.
Logs, preparation receipt and trajectory/target verification are in the output
directory. The follow-up ledger retains UltraData and ToolMind and adds SWE-smith
as `prepared_pending_overlap`, including inherited/cross-source and evaluation
family separation checks before sampling. No sampled DFM16 dataset changed.

### OpenThoughts3 accepted targets prepared (2026-11-30)

User authorized the next source. Reconciled all 200 audit chunks for
`open-thoughts/OpenThoughts3-1.2M`, revision
`61bcf9d4eb38b30295efc2021227a63cc5bb34c8`: 25,480 audited candidates,
24,487 accepted and 993 rejected, with no unresolved reviews. Verified input/result
hashes, unique IDs, model/policy, counts, native reasoning rendering and complete
context. Ordinary tokenization completed using the shared accepted-source workflow
with 128 workers and the full Mimir v1.8 tokenizer/template.

Output: `data/dfm16/openthoughts3-accepted-v1-20261130/`, **24,487 targets /
65,359,848 tokens**, repeat 1 before overlap/sampling. No targets exceed 4,096 and
no additional post-audit holds were needed. Receipt, verification, workflow log and
held-example inspection are preserved. The follow-up ledger retains the previous
three sources and adds inherited OpenThoughts2/code overlap and evaluation-family
separation before sampling. No sampled DFM16 dataset changed.

Low coverage is material: historical conversion read 1.2M records, held 749,392
for unconverted control markup, excluded 424,960 nonfitting complete targets and
162 records without training targets, plus six other protocol/syntax holds.
A convenience inspection of the first ten markup-held records found an opening
`<think>` with no closing tag in all ten; inspected response endings include
unfinished reasoning/code. This is not a population estimate. Do not recover these
by stripping tags, inventing answers or truncating context. Existing holds remain
intact; only the already-audited complete examples were prepared.

### NVIDIA agentic reconciliation (2026-11-30)

User authorized the agentic group. Completed historical audits were found for
Conversational Tool Use Pivot (59,732 accept / 20,005 reject), Function Calling
Pivot (1,427 / 679), and Workplace Assistant (86 / 992). Their accepted records
are being prepared through the shared receipt verifier/native-schema renderer,
normal sharding and full-Mimir tokenization. Historical rejects/holds remain
unchanged; no blanket acceptance or sampled-corpus modification.

Separate unfinished work is recorded in
`data/dfm16/nvidia-agentic-followups-20261130.jsonl`:

- SWE Pivot: zero audit candidates from 50,661 inputs; 42,553 nonfitting complete
  targets and 8,108 protocol/schema/result-link holds. Queue conversion recovery
  review; do not invent observations or silently relax schemas.
- Calendar: 2,546 ready generation prompts with the pinned deterministic calendar
  verifier; 1,326 remain over the current prompt budget. Generation and semantic
  review have not been launched by this reconciliation.
- Workplace missing-reference branch: all 170 prompts exceed the current 3,500
  prompt-token budget with complete definitions, leaving zero ready generation
  prompts. Any longer-context route requires separate configuration, not truncation.
- Structured outputs (adjacent NVIDIA generation work): 9,292 prepared prompts.
  The stopped run has 28 completed chunk receipts reporting 565 accept, 486 reject,
  and 2,533 invalid/infrastructure outcomes across 3,584 rows; partial journals may
  contain additional work and must be reconciled before resume. The recorded crash
  is `PointerToNowhere` for `/definitions/Location`, with schemas instead supplied
  under `propertiesDefinition`. Queue unambiguous schema-reference repair and full
  preflight, preserving prior failed inputs, accepted results and retry histories.
  These receipt summaries are not newly verified training admissions.

**NVIDIA completion verified:** the three audited sources finished accepted-only
preparation with no additional post-audit holds:

| Source | Retained conversations | Assistant targets | Tokens before overlap/sampling |
|---|---:|---:|---:|
| Conversational Tool Use Pivot | 59,732 | 159,351 | 491,042,816 |
| Function Calling Pivot | 1,427 | 10,458 | 19,664,483 |
| Workplace Assistant | 86 | 86 | 332,485 |
| Total | 61,245 | 169,895 | 511,039,784 |

Native target totals and unique accepted IDs reconcile; no target exceeds 4,096.
Full tokenizer/template identities match the other prepared sources. Outputs are
under `data/dfm16/nvidia-{conversational,function-calling,workplace}-accepted-v1-20261130/`.
Summary: `data/dfm16/nvidia-agentic-prepared-summary-20261130.json`. All three are
added to the existing preparation follow-up ledger as `prepared_pending_overlap`;
UltraData, ToolMind, SWE-smith and OpenThoughts3 remain tracked there. The separate
NVIDIA follow-up queue retains the generation/conversion blockers above. No new
source has been sampled into DFM16 by this work.

### Structured-output schema blocker repaired (2026-11-30)

Supersedes the missing preflight/blocker status above. `scripts/dfm16_schema.py`
now repairs unambiguous `propertiesDefinition` maps and missing
`definitions`/`$defs` namespace mismatches, while preserving existing definition
semantics and literal examples/defaults/const data. Preflight resolves all supported
local references, including `components/schemas`, and detects direct reference
cycles. Missing definitions, conflicting aliases, external/dynamic references or
unsupported nested resource scopes remain held rather than guessed or fetched.
Corrected prompts explicitly supersede the old schema while preserving the source
document. Declared schema dialects and existing numeric bounds remain respected.

The answer adapter now preflights before making an HTTP request and refuses a
schema that still needs preparation-time repair. The shared runtime pins the schema
implementation as a dependency. The adapter already caught reference exceptions
before this repair; it was the missing pre-request reference check that allowed the
historical failure. Do not reseal or rewrite the old runtime configuration.

New versioned recovery: `data/dfm16/structured-schema-recovery-v2-20261130/`.
All 9,292 prepared rows were preflighted: **9,284 valid, including 12 repaired;
8 schema holds**. Read-only reconciliation covered all historical complete and
partial journals, verifying completed receipts and preserving incomplete trailing
writes without truncating the originals. Outcomes (mutually exclusive):

| Disposition | Rows |
|---|---:|
| Historical accepts, schema revalidated | 569 |
| Historical rejects preserved | 488 |
| Historical unresolved outcomes, budgets preserved | 2,540 |
| Interrupted rows with unknown attempt budget | 5,611 |
| Schema holds | 8 |
| Clearly never attempted, ready for generation | 76 |

These figures supersede the earlier completed-receipt-only counts, which excluded
partial journals. Historical accepts are preserved decisions, not new sampled
admissions. Unknown attempt counts are not silently reset. The new generation
manifest contains only the 76 unattempted rows; resolving the other interrupted or
exhausted rows requires an explicitly accounted recovery budget, not blind resume.
No generation was launched by the schema repair. The original inputs, journals,
results and historical retry records remain untouched.

Final verification: **45 focused tests pass**, covering aliases, namespace
mismatches, literal-data preservation, bounds/dialects, component references,
missing pointers, reference cycles, pre-HTTP rejection and read-only partial-journal
recovery. Final software/chunk hashes were verified and a shared-runtime generation
handoff was saved. Scope is the 9,292 previously prepared rows; the 145 earlier
preparation-time schema holds remain separate and have not been reclassified.

### SynLogic grooming and work-queue overview (2026-11-30)

Versioned output: `data/dfm16/synlogic-generation-v2-20261130/`.
All 373 original chunk hashes/counts and unique IDs were checked against the
47,717 prepared rows. The original 960 context holds remain separate. Verifier
checkouts match the preparation pins; all 35 task families have registry entries.
The final launch manifest contains **45,602 prompts across 33 families**, queued
but not started through the shared answer pipeline. Private references remain
verification-only. No GPU server or generation request was launched.

Separate holds: **581 ARC-AGI prompts** need original split/provenance reconciliation
(not proven contamination); **1,534 Cipher prompts** need verifier repair. The
pinned Cipher verifier compares a nested reference string instead of the parsed
reference sequence. The pre-smoke manifest and all original chunks remain saved;
`verified-chunks/` contains the runnable subset. `readiness.json` and the final
manifest supersede the preliminary 47,136-ready count in `preparation.json` and
`preflight.json`, which record provenance filtering before verifier smoke checks.

Sandboxed smoke checks accepted a task-native positive in all 33 runnable families
and rejected the malformed negative in all 34 non-ARC families. Thirteen initial
reference-serialization failures were investigated: most require metadata solutions
or native formatting. The first star-placement stored solution violates adjacency;
a separately solved legal solution passes. Preserve that finding: source reference
solutions are not automatically trustworthy. `verifier-smoke*.json` preserves each
stage, fixtures and limitations; reproducible smoke scripts and finalization receipt
are saved beside them. These are smoke checks, not verifier soundness certification;
semantic audit and inherited/evaluation overlap checks remain required. Existing
focused schema/recovery/verifier tests: **36 passed** this turn.

Current queued work (counts are different units, not additive):

| Work | Size/status | Next dependency |
|---|---|---|
| SynLogic generation | 45,602 runnable prompts | Compatible endpoints; deterministic verification then semantic audit |
| NVIDIA calendar generation | 2,546 ready prompts | Calendar verifier and semantic audit; 1,326 context holds separate |
| NVIDIA structured recovery | 76 provably unattempted prompts | Generate under repaired schema preflight; preserve historical retry budgets |
| TrustLLM generation/audit | 1 generation job; 26 audit/discovery entries | Reformulation answers and underlying-family discovery/overlap; entries overlap |
| Dyna conversation audit | 817,960 conversations / 818,298 target occurrences | Existing watcher waits for matching eight audit endpoints |
| Dyna raw conversion | 818 file workitems / 11 repositories | Select documents, construct native tasks, deduplicate and audit |
| MultiSynt/MT | 4 source-family audit items | Complete MT-Reasoning first; construct prompt-only/document tasks |
| Small-language parallel data | FO/IS/MT and other small-language source selection queued | High-quality native texts, translation, alignment and audit |
| Seven prepared additions | 10,065,916,724 tokens before overlap/sampling | Inherited, cross-source and evaluation overlap reconciliation |
| SimpleStories | 502,000 frozen source candidates, preserved | **Deferred to DFM17 by user decision on 2026-11-30**; no DFM16 admission or resume |

The seven prepared additions are UltraData, ToolMind, SWE-smith, OpenThoughts3,
NVIDIA conversational, function-calling and workplace. UltraData remains explicitly
tracked in `data/dfm16/preparation-followups-20261130.json`; none was sampled by
this grooming work. Queued jobs are not equivalent to running jobs or admissions.

Remaining grooming, in practical order: **Dolci-Instruct-RL-7B** (166,669 prepared
prompts: 19,866 code, 63,998 math, 37,566 IFEval, 45,239 reference-guided), then
materialize the **two accepted ATOMIC residual relation rows** with provenance;
resolve selected NVIDIA/SynLogic conversion, verifier and long-context holds;
continue source selection for Dyna raw, MultiSynt, Atlas and small-language parallel
data. Check inherited coverage before importing Smoltalk/Smoltalk2, OpenCoder,
UltraChat, IF_multi_constraints_upto5, SYNTH, OpenThoughts2, MegaScience/
TextbookReasoning or xLAM/ToolACE/Nemotron. DanishLaya remains access-blocked.

### Generation preparation, Dolci SFT route and ATOMIC residuals (2026-11-30)

User authorized generation preparation (explicitly including ultra-low-resource
parallel data), Dolci if useful for SFT, and grooming accepted ATOMIC residuals.
Output: `data/dfm16/generation-preparations-v1-20261130/`; see
`preparation-index.json`, `handoffs.json`, and `verification.json`. No generation,
GPU-server launch, sampling or production admission occurred in this preparation.
Shared `audit_pipeline` remains the execution path; no new scheduler was added.

**Ultra-low-resource native-source parallel data is an explicit separate track.**
The initial FO/IS/MT preparation scans complete pinned source files, without a
sample-count cap, and preserves verbatim source spans, offsets, document families,
neighboring context, source URLs, attribution and license declarations. Full
262,144-entry Mimir v1.8 rendering reserves response space without truncating prose.

| Source | Documents scanned | Candidate source spans |
|---|---:|---:|
| Faroese Wikipedia | 14,080 | 13,337 |
| Icelandic Wikipedia | 57,453 | 101,064 |
| Maltese Wikipedia | 5,743 | 44,128 |
| Faroese Logir legal texts | 5,075 | 43,326 |
| Total | 82,351 | 201,855 |

Wikipedia revision: `b04c8d1ceb2f5cd4588862100d08de323dccfbaa`, 20231101 language
subsets. The pinned Dyna Logir file hash matches the existing raw-source worklist;
its card declares original Faroese legal texts and CC0. Wikipedia language editions
alone do **not** prove native original authorship or high quality. These are
mechanically selected prose candidates, not certified native-source examples.
Each has a source-quality audit record and a prepared source-to-English translation
request. Source-quality acceptance, native-original provenance selection and
inherited/evaluation-family overlap precede execution. Source spans are paragraphs;
post-translation sentence/span alignment remains an audited stage, permitting
legitimate split/merge alignments rather than forced sentence pairs. All source
paragraphs stay intact. The 40 over-context spans and non-prose/short/duplicate
counts remain in per-source summaries. Extend to other small languages through
source discovery and language-specific quality review; no claim of completed
translation qualification is made.

**TrustLLM reformulation:** acquired the pinned
`28eaf40e7b0543a220fcef17d942bfbfe5b0b4cb` source and prepared all **6,937** prompts
across eight languages, with no context holds or exact duplicates. Contributor
metadata is not sent to generation. Prompt audits and generation manifests are
separate; answers have not been generated. An initial Norwegian-label alias miss
was corrected; the intermediate preparation is preserved under `corrections/`.

**Dolci-Instruct-RL-7B is useful for SFT through verified answer generation**, not
as an automatic import of RL prompts/rollouts. The inspected pinned card describes
169,964 prompts from math, code, precise instruction-following and general-chat
sources. Current Hub naming redirects to `allenai/Dolci-Instruct-RL`; we retain
original source revision `1a8d79b1012d77e4bb1fd7f699c5c7eb33ef931e` and local payload
hashes. All 166,669 previously prepared rows were reconciled. After **7,400 exact
prompt duplicates** and **one additional non-assert test-block hold**, the new
manifest contains **159,268** prompts:

| Verification route | Prompts |
|---|---:|
| Code tests | 19,865 |
| Math answer equivalence | 57,477 |
| IFEval constraints | 37,566 |
| Reference-guided semantic review | 44,360 |

The earlier 3,295 preparation holds remain separate. IDs, chunk hashes/counts,
verifier pins, code-test syntax and instruction registry coverage were checked.
Ten actual code references and ten math references pass positive checks; deliberately
failing variants reject. These are smoke checks, not a population-quality claim.
All generated complete examples still receive semantic review; reference-guided
cases have no executable truth oracle. Reconcile IFBench/IFEval, Tulu, WildChat,
math/code families and inherited sources before admission. Code tests remain
sandboxed. Initial preflight failures/logs are retained, including a JSONL reader
fix: use file iteration, not `str.splitlines()`, which splits embedded Unicode
line separators inside JSON strings. An initial missing-function negative produced
expected verifier errors; the final explicit-failing-assertion smoke receipt is
separate and preserves the earlier results.

**ATOMIC supersedes the earlier two-accepts-to-materialize status.** Both historical
receipts were verified. One unchanged plausible example is prepared/tokenized:
**1 target, 72 tokens**, original full Mimir v1.8 tokenizer/template, no sampling.
The other has a stray terminal backslash. Removing exactly that character makes
its normalized triple match inherited data, so it is excluded rather than queued
for re-audit. Historical accepts, the proposed correction and overlap hashes are
preserved at `data/dfm16/atomic-accepted-v1-20261130/`. Manual inspection remains a
provisional assistant-manual assessment, not independent human certification.

Preparation also publishes **818 pinned Dyna raw file/schema work packages** and
preserves MultiSynt/NVIDIA follow-ups. Apart from the Logir source preparation,
full Dyna raw document selection/conversion and MultiSynt prompt/document target
construction remain unfinished; these are not counted as runnable generated SFT.
Existing SynLogic, calendar and structured-recovery queues remain tracked.
SimpleStories recovery still requires separate live-state/receipt reconciliation.

Verification: **20 focused sandbox/verification/receipt tests pass**. All 11 new
source-audit/generation manifests were checked for hashes, counts and unique IDs;
all 201,855 translation source spans match their saved document offsets exactly.
There are 576,852 manifest occurrences because source-audit and generation stages
share examples; do not count them as independent examples. Wiki validation retains
only the pre-existing two oversized-page errors and fourteen unresolved-link
warnings. UltraData and all earlier prepared-source follow-ups remain tracked.


### Dolci execution authorized and parallel strategy clarified (2026-11-30)

User authorized proceeding with Dolci. The full **159,268-row** queue is armed in
`data/dfm16/generation-preparations-v1-20261130/dolci/execution-v1/`, with a detached
one-shot endpoint handoff (PID 3581226 at launch). Observed state is **waiting**, not
generating: ports 8800–8807 are unavailable, and the existing Dyna watcher retains
priority. The evaluation scheduler owns the GPUs; no servers were started or stopped.
The handoff waits for eight matching `google/gemma-4-26B-A4B-it` endpoints and existing
campaign completion, then runs shared `audit_pipeline answers` at 128 requests per
endpoint. No sampling follows automatically. It does not provision GPU servers.

Preparation used descriptive manifest status names that the shared runtime refuses.
A separate execution input manifest now uses the existing required
`ready_for_gpu_audit` / `cpu_complete_ready_for_gpu` statuses and absolute references
to unchanged prepared chunks; runtime preflight passed. Original preparation records
remain intact. This fixes Dolci execution only; other descriptive preparation
manifests still need runtime-compatible selection/publication when they advance.

[Parallel-generation strategy](dfm16-parallel-generation.md) records the exact
native→English direction, bounded context, later span alignment, independent-review
recommendation and implementation gaps. New language suggestions are discovery
priorities, not certified translation capabilities. Icelandic/Maltese are not
near-zero-parallel-data languages; prioritize novel native-authored domains there.

Handoff verification: two focused tests pass (launch exactly once when eligible;
never launch with absent endpoints or competing campaigns). The detached watcher
was confirmed alive in its waiting state after these checks.

### Full-scale open-work execution, 2026-11-30

The user authorized all remaining work. See [the execution journal](dfm16-open-work-20261130.md) for live paths, overlap-filtered prepared totals, queued GPU campaigns and concrete holds. Earlier “not started” descriptions of Dyna raw, MultiSynt, Atlas acquisition and the newly armed generation queues are superseded by that record. No sampled-corpus promotion occurred.

### Faroese parallel additions (2026-12-04)

The DFM16 audit queue includes 113,376 English-to-Faroese Sprotin pairs and 68,212 Faroese-to-English GPT-SW3 synthetic BLARK pairs. The pinned source cards, CSVs, hashes, row provenance, audit manifests and dispatcher receipt are under `data/dfm16/faroese-parallel-v1/`. The preparation excludes Sprotin's 12,649 test rows and normalized matches to either test side across both sources. A single direction per original pair preserves attribution and avoids doubling its weight. The Sprotin card declares MIT and requests attribution to Jonhard Mikkelsen (2021). The synthetic card credits Scalvini and Debess (2024) and links a restricted model license. The separate source pools await bilingual audit, inherited overlap and terms reconciliation before training admission.
