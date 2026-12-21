---
type: Plan
title: DFM16 native-source parallel generation
description: Translation direction, alignment, quality checks and language expansion priorities.
tags: [dfm16, translation, low-resource, data]
status: draft
last_updated: 2026-11-30
confidence: medium
---
# DFM16 native-source parallel generation

See [current inventory](dfm16-current-inventory.md) for prepared counts and queues.
Preparation root: `data/dfm16/generation-preparations-v1-20261130/parallel/`.
There are 201,855 candidate spans, not translated pairs: Faroese Wikipedia 13,337,
Faroese Logir 43,326, Icelandic Wikipedia 101,064 and Maltese Wikipedia 44,128.

## Exact workflow and implementation boundary

1. Select genuine native-source prose and preserve attribution, document identity,
   source offsets and exact text. Audit language, completeness and source quality;
   reconcile inherited/evaluation families. A Wikipedia edition is not proof that
   an article was originally authored in that language. Existing parallel corpora
   should be checked before generating equivalent translations.
2. Translate the original low-resource span into English (or another established
   target where accuracy is stronger). Never manufacture the low-resource side by
   translating from English. Current prepared requests contain a title and up to
   500 characters of neighboring context on each side; they request translation
   only of the specified complete paragraph. This is bounded context, not full
   document translation. Referentially incomplete spans require more context or
   exclusion. Prompts reserve response space under the 4,096-token native limit;
   over-context prose is held, not truncated.
3. Check adequacy against the exact source: omissions/additions, negation, numbers,
   names, modality, tense and reference resolution. Recommended production design:
   a reviewer distinct from the translator, with diagnostic concrete evidence for
   suspect spans where useful. Model agreement or fluent English is not proof of
   fidelity. Back-translation can flag disagreement but cannot certify correctness.
   Separate per-language reviewed examples are needed to establish capability.
4. Align source and target sentence spans after translation. Allow 1:N/N:1 mappings;
   preserve paragraph pairs where sentence mapping is uncertain. No forced splitting
   or rewriting of native text. Sentence alignments have not yet been generated.
5. Retain accepted pairs with source/target offsets, translation/model versions,
   audit receipts and document-family grouping. Keep all variants out of held-out
   evaluation families; audit native-original provenance, not just text duplication.
6. A useful downstream SFT design is both directions: native→English for comprehension,
   synthetic English→original native for production. This is one underlying pair,
   not two independent quality observations. Direction weighting remains a later
   sampling decision; neither direction has been admitted automatically.

Implemented now: source acquisitions, deterministic prose selection, exact-offset
verification, source-audit inputs and paragraph-translation request manifests.
Not implemented/launched as a finished production pipeline: translation executions,
independent translator/reviewer routing, sentence/span alignment, or accepted-pair
materialization. The generic answers adapter currently reviews with the same served
model; it must not be described as an independent bilingual audit.

## Language expansion priorities

**Scope superseded by user decision on 2026-11-30:** all eleven additional
languages below are deferred to [DFM17](dfm17-plan.md), pending high-quality native
text sources. DFM16 parallel generation proceeds only for FO/IS/MT.

These are recommendations for discovery/capability review, not measured global
rankings or claims that available LLMs already translate these languages reliably.
Count native-original aligned data after deduplication separately from mined,
synthetic, religious-only or benchmark data.

- **Greenlandic/Kalaallisut:** highest Nordic discovery priority; assess Danish as
  well as English target. Existing Danish parallel material is real and should be
  reused/deduplicated. The [2024 benchmark paper](https://aclanthology.org/2024.americasnlp-1.7/)
  reports 1.2M Greenlandic words and 2.1M Danish words, not millions of sentence pairs.
- **Sámi languages:** prioritize Northern Sámi for operational feasibility and Inari,
  Skolt, Lule and Southern Sámi for scarcity-focused discovery. Keep varieties
  separate; assess Finnish/Norwegian/Swedish targets as appropriate, not only English.
  [Giellatekno Korp](https://gtweb-02.uit.no/korp/) documents source corpora and a Sámi
  parallel-corpus service. Its monolingual token counts are not parallel-pair counts.
  Extremely small varieties need especially credible native/reference review.
- **Upper and Lower Sorbian:** assess German as a strong target alongside English.
  The [WMT25 shared task](https://www2.statmt.org/wmt25/pdf/2025.wmt-1.27.pdf)
  explicitly targets limited-resource Sorbian MT and provides reference/evaluation
  resources. Preserve its held-out splits.
- **Breton:** assess French and English. [ARBRES Kenstur](https://aclanthology.org/2024.lrec-main.130/)
  contributes about 5,000 Breton–French examples; that is one corpus, not the total
  amount of Breton parallel data worldwide.
- **Manx and Cornish:** discovery candidates with high verification uncertainty.
  Existing [Celtic parallel-text research](https://eprints.lancs.ac.uk/id/eprint/148898/)
  includes limited religious text; do not infer broad contemporary coverage or LLM
  capability from that. Require an inventory of original modern texts and usable
  bilingual checking before committing to bulk synthetic translation.

Icelandic should not be labelled ultra-low-resource in translation-data terms:
[ParIce](https://clarin.is/en/resources/parice/) reports 3,589,052 pairs, with further
synthetic data separately catalogued. Maltese also has substantial mined parallel
resources; the [ParaCrawl paper](https://aclanthology.org/2020.acl-main.417/)
includes Maltese–English. Keep the already prepared IS/MT candidates, but prioritize
novel native-authored domains and quality rather than claiming near-zero coverage.

## Existing DFM15 coverage checked (2026-11-30)

Full multilingual DFM15 already includes **Faroese, Icelandic and Maltese**.
Evidence is the pre-exclusion full-DFM15 source census retained in
`data/dfm15-helpful/full-source-audit-v1/inventory.json`, corroborated by the
DFM12–15 source manifests. This is the original full DFM15 backing at
`incoming/mimir-xl-20261015/data/sampled_dfm15`, not the DA/EN subset; DA/EN
selection decisions were not used. The helpful audit filename does not mean the
reported source census has already applied helpful exclusions.

Faroese/Icelandic have Dyna instruction data, inherited DynaWord-derived tasks,
DaLA acceptability/correction, synthetic examples and OPUS translation sources.
Maltese has DFM14 instruction, document transformations, synthetic tasks, DaLA
and translation data; the translation source cites DGT, EFTA-DGT English pivots,
Tatoeba and generated examples. Dedicated DFM15 Dyna additions also include
Faroese and Icelandic. Thus these three parallel-data tracks expand existing
coverage, rather than introduce new languages.

No dedicated admitted source was identified for Greenlandic, the five proposed
Sámi varieties, Upper/Lower Sorbian, Breton, Manx or Cornish in this inventory
check. This is **not proof of zero examples** in mixed multilingual sources.
An exhaustive row-level language census of those mixtures has not been performed.
Machine-readable source-family evidence and scope:
`data/dfm16/language-coverage-20261130/coverage.json`.


## Full FO/IS/MT campaign authorized and armed (2026-11-30)

The user explicitly requested running generation for Faroese, Icelandic and Maltese.
`data/dfm16/generation-preparations-v1-20261130/parallel-execution-v1/` contains the
runtime-compatible source-audit campaign and all translation inputs. All source
chunk hashes/counts and paired source-audit/generation IDs were checked. One exact
cross-source paragraph duplicate was removed with alternate provenance preserved;
**201,854 unique spans** remain: **56,662 FO**, **101,064 IS**, **44,128 MT**.
Original prepared inputs and their 201,855 pre-deduplication count remain unchanged.

A detached one-shot handoff (PID 3589576 at launch) waits for the full Dolci campaign
to complete and for matching eight Gemma audit/generation endpoints. Actual observed
state at launch is waiting, not translating. GPU ownership stays with evaluation;
the handoff does not provision servers. Shared `audit_pipeline` runs the complete
source-quality audit, then generates English translations only for source accepts.
Stages have independent resumable receipts, frozen selection checks and a 128-request
per-endpoint limit. Existing Dyna and Dolci campaigns retain priority to avoid
aggregate concurrency oversubscription. No small pilot or per-language cap is added.

This execution authorizes candidate generation before the remaining native-original
provenance and inherited/evaluation-overlap reconciliation is complete; those checks
remain explicit admission requirements. Source-quality review cannot certify native
original authorship. Initial answer review uses the same served model, so its
accepts remain provisional: independent bilingual review, alignment and pair
materialization remain follow-up stages, and no automatic training admission occurs.

Four focused tests pass: handoff starts once, unavailable/busy endpoints block
launch, an unfinished predecessor blocks launch, and only source-audit accepts enter
generation with changed selection rejected on resume. Source manifest compatibility
also passed shared-runtime preflight. Pipeline:
`scripts/run_dfm16_parallel_generation.py`; dependency handoff:
`scripts/watch_dfm16_generation_handoff.py`.


## Faroese HF source IDs verified 2026-12-04

Repository IDs below were traced from the full-DFM15 Faroese source census and
checked against the HF dataset API (HTTP 200). Published derivatives overlap
upstream material; do not concatenate them without deduplication. Wikipedia
configuration is `20231101.fo`, also used for the pending DFM16 preparation.

- `danish-foundation-models/faroese-dyna-instruct`
- `danish-foundation-models/faroese-dynaword`
- `Setur/fo-instruct`
- `wikimedia/wikipedia`
- `schneiderkamplab/dfm12-dala-fo-acceptability`
- `schneiderkamplab/dfm12-dala-fo-correction`
- `schneiderkamplab/dfm12-dyna-instruct-fo`
- `schneiderkamplab/dfm12-dynaword-fo`
- `schneiderkamplab/dfm12-multilingual-synthetic-fo`
- `schneiderkamplab/dfm12-opus-ca-fo`
- `schneiderkamplab/dfm12-opus-cs-fo`
- `schneiderkamplab/dfm12-opus-da-fo`
- `schneiderkamplab/dfm12-opus-de-fo-english-anchor`
- `schneiderkamplab/dfm12-opus-el-fo-english-anchor`
- `schneiderkamplab/dfm12-opus-es-fo-english-anchor`
- `schneiderkamplab/dfm12-opus-et-fo`
- `schneiderkamplab/dfm12-opus-fi-fo`
- `schneiderkamplab/dfm12-opus-fo-fr`
- `schneiderkamplab/dfm12-opus-fo-is`
- `schneiderkamplab/dfm12-opus-fo-it-english-anchor`
- `schneiderkamplab/dfm12-opus-fo-nb`
- `schneiderkamplab/dfm12-opus-fo-nl-english-anchor`
- `schneiderkamplab/dfm12-opus-fo-nn`
- `schneiderkamplab/dfm12-opus-fo-pl`
- `schneiderkamplab/dfm12-opus-fo-pt_pt-english-anchor`
- `schneiderkamplab/dfm12-opus-fo-ro-english-anchor`
- `schneiderkamplab/dfm12-opus-fo-sv`
- `schneiderkamplab/dfm12-opus-fo-uk-english-anchor`
- `schneiderkamplab/dfm12-trustllm-fo`
- `schneiderkamplab/dfm14-fo-denoising-r1`
- `schneiderkamplab/dfm14-fo-paragraph-reordering-r1`
- `schneiderkamplab/dfm14-fo-prefix-continuation-r1`
- `schneiderkamplab/dfm14-fo-span-filling-r1`
- `schneiderkamplab/dfm14-fo-translation-r1`

The OPUS IDs are our published processed datasets, not an assertion that the
original OPUS downloads came from an HF mirror. DaLA, synthetic and TrustLLM
Faroese derivatives do have published IDs; earlier uncertainty about their IDs
is superseded by this check. DFM16 candidate FO→EN translations remain separate
from these existing publications.
