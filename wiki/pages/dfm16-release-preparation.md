---
type: Operations Journal
title: DFM16 release preparation
description: Source history, audit receipts, package verification and integration of the December DFM16 release.
tags: [dfm16, data, release, operations]
status: draft
last_updated: 2026-12-21
confidence: high
---
# DFM16 release preparation

December 5 release preparation uses the previous DFM local HF layout under `exports_dfm16/`. The Qwen audit finished all 961,858 production examples with 722,987 accepts and 238,871 rejects. The original controller released its eight replicas. The complete-target length check withheld one accepted example during release preparation. The eight previously prepared and overlap-selected reservoirs reconcile to 9,129,353 assistant targets and 9,909,667,902 native tokens in 12 local Parquet packages. The direct and thinking portions retain separate identities and native template modes.

The earlier Dyna history hold is superseded by [the 41 source decisions](../../data/dfm16/open-work-v1-20261130/dyna-raw/history-v4/source-decisions.json). The [release dispositions](../../data/dfm16/release-v1-20261205/dyna-source-dispositions.json) record the effective cap for every component and the corrected DOAB evidence. The [method archive](../../data/dfm16/release-v1-20261205/source-history-methods/manifest.json) pins the eight source-history scripts by SHA-256. Eighteen components have zero allocation. The other 23 have an aggregate ceiling of 85,800 documents before deterministic holds. The October DFM16 grounding seeds establish previous use of all three NVA components and both Swedish government report series. Converted historical texts identify both English Wikimedia subsets. The German DOAB exclusion is at the upstream collection level. The earlier inference that a German book itself had been sampled is superseded: the two books have different titles and match only in their closing material. Distributed 32-word anchors from 1,939 German books produced no matches in the 8,830 historical DOAB document locators. Dutch reconciliation compared the three disputed files with 33,494 prior document hashes. Swedish passage matching identified shared texts in two Wikisource records and one Swedish-PD record, excluded by document ID. German Gutenberg and Europe PMC are language-specific selections screened against the checked historical routes. These findings are scoped to the archived evidence. The Dyna audit owns its Qwen processes only and waits for unrelated GPU activity to finish.

The earlier Dyna-instruction finalizer split JSONL on Unicode line separators inside JSON strings. Reading physical JSONL records restored finalization and reconciled 709,031 accepted conversations to 709,090 unique target turns. Its [completion receipt](../../data/dfm16/dyna-refresh-v2-20261130/completed.json) includes the three legacy source receipts. The capped raw document audit has its own manifest.

Independent local readback of all 12 reservoir packages verified the recorded Parquet SHA-256 digests, Arrow schemas, row counts and native token sums. The [verification inventory](../../data/dfm16/release-v1-20261205/reservoir-verification.json) records each dataset card and attribution attachment receipt. The [draw summary](../../data/dfm16/release-v1-20261205/dyna-draw-summary.json) reconciles all 85,800 sampled documents to 52,856 candidates and 32,944 deterministic holds, broken down by component and reason. Of the held documents, 19,705 lacked a sufficiently complete window and 11,775 lacked the three distinct paragraphs required by their assigned operation. An additional 1,888 Faroese candidates join the same [54,744-row audit](../../data/dfm16/open-work-v1-20261130/dyna-raw/capped-audit-v1/preparation.json).

The [primary review index receipt](../../data/dfm16/release-v1-20261205/primary-accepts.json) pins 22,462 Gemma review receipts and their result journals. For independently approved main-wave targets, the package writer resolves the campaign-qualified audit ID to its primary acceptance and carries both judge records into the exported audit column.

The [inherited-addition inventory](../../data/dfm16/release-v1-20261205/inherited-additions.json) reconciles all 15 original DFM16 additions against the sampled base receipt. Thirteen have CPU conversion receipts, Hetionet uses its existing published dataset, and the executable curriculum has a local DFM16 package allocation. The release preserves the existing per-epoch counts and repeat weights for these additions.

All 722,986 prepared main-wave targets have a matching campaign-qualified primary acceptance. The [row-level verification receipt](../../data/dfm16/release-v1-20261205/main-primary-lineage.json) pins both input inventories.

The final sampler supports a private inherited token copy staged during the audit wait. It checks the sampled base receipt, original and copied file identities, and single-link ownership before moving the copy into the new sample. The original arrays remain untouched. The integration test exercises both the staged-copy and ordinary-copy paths.

The [release overlap scan](../../data/dfm16/release-v1-20261205/overlap/status.json) completed all 40,397 pools for 1,650,287 records. Sampler-rule reconciliation found 28,975 candidate identities matching eligible inherited rows and zero identities with unresolved pool eligibility. These counts precede the final Dyna verdicts. The prior and main campaigns precede Dyna in the fixed duplicate-selection order, allowing their accepted targets to enter CPU preparation while the final audit waits.

For the previously reviewed campaigns, [selection after the parallel-side exclusions](../../data/dfm16/release-v1-20261205/overlap/accepted-prefix/decisions/summary.json) retained 1,470,357 of 1,501,834 targets. The remaining exclusions were 28,975 eligible inherited instructions, 2,501 repeated new instructions and one benchmark match. The existing executable curriculum is packaged separately and preserves its inherited sampling weight.

The [inherited token backing verification](../../data/dfm16/release-v1-20261205/inherited-token-copy/byte-verification.json) compared all 1,101,917,332,668 bytes in 16,420 SHA-256 chunks against the original DFM16 sample. Every chunk matched.

The [prepared package inventory](../../data/dfm16/release-v1-20261205/prefix-verification.json) covers the original 12 packages and 101 additional packages. For the latter, 128-worker full-Mimir tokenization completed all 815 shards. [Array verification](../../data/dfm16/release-v1-20261205/prefix-token-verification.json) reconciled every package to 1,556,292 targets and 888,899,978 tokens, including 85,935 already inherited executable-curriculum targets. The Faroese synthetic package is staged separately pending clarification of redistribution terms.

On December 5 the original eight-device wait outlasted the Prelude GPU jobs because its scheduler was still publishing CPU results. The capped audit now checks pending/running work in the scheduler database and scopes GPU ownership to the selected device indices. A new GRPO trainer obtained GPUs 0–3. The audit started four Qwen3.6 replicas on GPUs 4–7, confirmed by the [physical device receipt](../../data/dfm16/open-work-v1-20261130/dyna-raw/capped-audit-v1/servers-1796463842182798418/before.json). The audit releases its own devices after review.

The [capped audit and GPU release receipt](../../data/dfm16/open-work-v1-20261130/dyna-raw/capped-audit-v1/released.json) records 43,018 accepts, 11,726 rejects and zero unresolved candidates. All four DFM16-owned GPUs (4–7) reported zero allocated MiB after the server supervisor exited successfully. A separate GRPO job retained GPUs 0–3.

## Completed release

The [release report](../../data/dfm16/release-v1-20261205/release-report.md) and [sample receipt](../../data/sampled_dfm16_release_v1_20261205/ready.json) record all three verified epochs. The sampler adds 10,807,936,221 tokens per epoch to the unrestricted DFM16 base. Of the 43,018 final audit accepts, 43,000 were integrated and 18 repeated an instruction. The [local HF upload plan](../../data/dfm16/release-v1-20261205/upload-plan.json) lists 146 packages for upload and one Faroese synthetic package pending terms clarification. All 147 local packages were verified. No upload was performed.

## Hugging Face publication

On December 5 the user authorized publication. All 146 upload-plan packages were published under schneiderkamplab and verified against their pinned remote revisions. They contain 10,675,565 targets and 10,835,988,335 native tokens. The [publication receipts](../../data/dfm16/release-v1-20261205/hf-publication/published.json) record the file verification counts. Every [revision link](../../data/dfm16/release-v1-20261205/hf-publication/public-revisions.json) passed anonymous access verification. The separately held Faroese synthetic package remains local. This supersedes the earlier preparation-only publication status.

The user subsequently authorized publication of the Faroese synthetic package. This supersedes its earlier local-only status. All 31 package files matched the local hashes, and the [pinned HF revision](https://huggingface.co/datasets/schneiderkamplab/dfm16-fo-en-synthetic-r1/tree/b28bdfe8b82bff6f2e7c19416a5dbcfd4b07c27a) passed anonymous access verification. The dataset card preserves the upstream terms caveat. The [combined publication inventory](../../data/dfm16/release-v1-20261205/hf-publication/published-with-faroese.json) covers all 147 packages.

## December 7 post-release source review

The [LumiOpen input inventory](../../data/dfm16/lumiopen-review-20261207/downloaded.json) covers the pinned Poro2 train JSONL and all 23 Finnish Nemotron math shards. The [inherited Poro2 export](../../data/dfm16/lumiopen-review-20261207/historical-poro2-manifest.json) contains 472,776 accepted Finnish conversations, with 176,384 earlier rejects and 3,431 unresolved. [Normalized matching](../../data/dfm16/lumiopen-review-20261207/poro2-inherited-overlap.json) links 474,098 current Finnish training rows to whole historical conversations and another 6,794 by prompt. The 178,609 unmatched rows have no demonstrated novelty relative to earlier rejects. English Magpie, Tulu, OASST and cross-lingual Europarl require separate lineage checks.

Of 2,202,426 Finnish math rows, 2,101,293 pass the upstream translation flag. In a [230-row cross-shard diagnostic](../../data/dfm16/lumiopen-review-20261207/math-context-profile.json), 57 complete thinking examples fit Mimir v1.8 at 4,096 tokens, 159 exceeded context and 14 failed the source flag. CPU staging preserves reasoning and English references for overlap checks and bilingual mathematical review. These candidates are outside the December 5 published sample.

The [spreadsheet inventory and dispositions](../../data/dfm16/lumiopen-review-20261207/spreadsheet-routes.json) distinguish candidate corpora from benchmark and competition leads for 43 language entries. The DFM17 queue links Sámi and Breton source leads to the existing deferred work.

### LumiOpen addendum, December 7

The [math preparation manifest](../../data/dfm16/lumiopen-review-20261207/math-candidate-manifest.json) contains 535,309 complete Finnish thinking candidates within the native 4,096-token limit. The [Poro2 inventory](../../data/dfm16/lumiopen-addendum-20261207/poro-train-counts.json) identifies 742,688 English Tulu-prompt conversations, 14,222 Magpie, 4,693 OASST2 and 1,000 bilingual Europarl. These are upstream conversation counts. The audit evaluates individual assistant targets in context. Finnish-only Poro2 follows the historical DFM12 admission.

The [addendum controller](../../scripts/dfm16_lumiopen_addendum.py) screens held-out prompts, inherited tokenized instructions and repeated candidate instructions before the Qwen audit. The [finalizer](../../scripts/finalize_dfm16_lumiopen.py) consumes completed review receipts, verifies local packages and extends the December 5 sample at repeat one. The [live phase](../../data/dfm16/lumiopen-addendum-20261207/status.json) tracks progress. Package and epoch totals become available in the addendum's integration receipt after review and readback.

The LumiOpen Qwen audit waits for GPUs 0–7 to be available together and starts eight one-GPU replicas, each with concurrency 128. This supersedes the initial four-replica allocation.

For the coordinated LumiOpen audit the training coordinator owns both the memory suspension and the eventual resume. The audit checks the pinned trainer generation's offload receipt, hold and device availability, and records verified per-replica cleanup in `audit-gpus-released.json` before CPU packaging.

The pinned Qwen 3.6 snapshot was downloaded again on December 7. A coordinator restore overlapped replica startup. The audit stopped its replicas and rearmed for a later coordinated offload or the end of training. The serving loop also checks for coordinator reclamation during startup and serving.

The first LumiOpen audit client failed its CPU readiness check before reviewing any targets. The addendum now uses the shared audit readiness status and runs the client preflight before GPU acquisition. The screened manifest retained its original SHA-256.

The [completed LumiOpen audit](../../data/dfm16/lumiopen-addendum-20261207/audited.json) accepted 507,170 of 520,718 targets and rejected 13,548. All eight replicas released their GPUs. The [verified integration](../../data/dfm16/lumiopen-addendum-20261207/integration.json) adds 1,291,272,462 tokens to each of three epochs and records five local HF packages.

### Icelandic Dolci Muse addendum, December 8

The [pinned source card](../../data/dfm16/dolci-is-muse-20261208/README.md) reports 1,512,436 main-arm rows. The plain arm contains alternate translations of 100,000 of these IDs. Its paired quality study found a major or critical error in 35% of assessed main-arm translations. The [addendum controller](../../scripts/dfm16_dolci_icelandic.py) uses the final main arm, excludes published evaluation IDs and flagged outputs, joins the English Dolci source by ID and supplies it to the Qwen quality audit. Qualified targets extend the December 7 LumiOpen sample. The [runtime status](../../data/dfm16/dolci-is-muse-20261208/status.json) records the current phase.

All 128 final main-arm shards passed the published SHA-256 checks. The screen produced 2,289,105 assistant-turn candidates from 1,512,436 source rows. Tool definitions and function-call arguments are carried through the native rendering and overlap checks. These are pre-audit counts.

The Icelandic audit manifest contains 2,286,299 assistant targets after all 41,216 overlap pools were checked. Its eight-replica judge uses the Prelude training coordinator’s offload receipt and device checks for admission, and writes a per-replica GPU release receipt before CPU packaging.

The [completed Icelandic audit](../../data/dfm16/dolci-is-muse-20261208/audited.json) accepted 2,030,103 targets, rejected 256,193 and left three unresolved. All eight replicas recorded empty survivor lists. The [verified sampled addendum](../../data/dfm16/dolci-is-muse-20261208/integration.json) adds 1,963,077,067 tokens per epoch across three epochs.

### Silo source assessment, December 8

The [Finnish Silo release](https://huggingface.co/datasets/LumiOpen/Silo-SFT-v1-Finnish/tree/b2457e3b71ebee59fcc7413777b25142d0c71692) pairs Finnish prompts and final answers with the parent’s English reasoning. All 4,754,134 Finnish IDs have parent matches according to LumiOpen. The [parent release](https://huggingface.co/datasets/LumiOpen/Silo-SFT-v1/tree/0ae61151b1156102efe6809fdd304f20c56b710b) labels original prompt language and domain. A structural spot check of the first row in each of the first ten shards per repository found source metadata and an explicit reasoning delimiter in all twenty rows. Five Finnish assistant messages alone exceeded 4,096 native tokens with the trace attached. The ten Finnish final answers alone ranged from 580 to 1,375 tokens. Suggested first use is audited Finnish direct answers from instruction-following, science, knowledge and code, with parent-ID fidelity review and cross-language evaluation screening. Admission and corpus-wide yield remain unmeasured.

The December 8 user decision supersedes the direct-answer-first recommendation above. The [Silo controller](../../scripts/dfm16_silo_finnish.py) joins the pinned releases by ID, checks the shared trace, and renders the complete Finnish example with the English trace in Mímir’s native reasoning field. Direct answers are eligible only on length overflow and require a self-contained answer at audit. Ambiguous source IDs are withheld. The parent supplies original-language quality and evaluation evidence. A native-template smoke check across the first row of each of the 28 Finnish shards selected 22 thinking and six direct targets. The [current phase](../../data/dfm16/silo-finnish-20261208/status.json) precedes admission; final mode totals are recorded separately after full profiling and review.

On December 9 the Finnish Silo audit drained eight 32,768-token replicas for a requested 131,072-token scheduler limit. The initial replacement engines failed during FlashInfer BF16 MoE autotuning with a CUDA illegal address. The retry disables FlashInfer autotuning for this launch; completed chunk receipts and partial journals remain available.

The 131,072 retry rejected the unsupported autotune-disable flag before model loading. It did not run any reviews. The subsequent eight-replica Silo launch at the requested 65,536 fallback used normal FlashInfer autotuning and resumed reviewing from the existing journals.

## December 21 SimpleStories and sample recovery

The [public release](https://huggingface.co/datasets/schneiderkamplab/dfm16-simplestories-da-en-r1/tree/9db65048551a880176ba46cc0eccb6235618067e)
contains 5,000 Danish and 5,000 English dialogues once each in acceptance
order. It includes the training Parquet files, selection metadata, native
tokens, target spans and upstream notice. The
[receipt](../../reports/dfm16/story5/published.json) pins all nine files.
Run `python -m scripts.dfm16_story5.download --verify` to repeat the anonymous
download, SHA-256 and rank checks. Without the flag it restores the frozen
publication locally. Keep this selection independent of the growing ledger.
The [standard and European samples](dfm16-final.md#materialized-european-and-standard-samples-2026-12-21)
apply five exposures total. 317 conversations already had one exposure.

For a fast local restore into a new directory run
`python -m scripts.dfm16_story5.cache data/restored_dfm16_story5`.
The [manifest](../../reports/dfm16/story5/manifest.json) covers the finished
indices, inventories, qualification, tokenizer, template, token backing and
all suffix repairs. The standard cache in `data/dfm16/rebuild-story5-v1`
uses a hard link to the compacted base and independent copies of other
files. The restore checks sizes and modification times and links the files
without tokenization, audit, packing or GPU work. Treat all links as
immutable. This also covers the later Finnish, English and Icelandic
additions without publishing those packages separately.

For recovery of the base, `data/dfm16/rebuild-story5-tail-v1` contains
[242 verified chunks](../../reports/dfm16/story5/tail.json) of the
129,669,035,676 bytes after the compacted DFM1–15 prefix. The separate
`scripts.dfm16_story5.delta --rebuild PREFIX DEST` module requires the exact
261,346,106,805 retained prefix tokens and writes the full base to a new
file, verifying original block digests. This is a local recovery copy on
the same storage system. Only the story package was newly uploaded publicly.
