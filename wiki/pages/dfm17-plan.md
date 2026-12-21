---
type: Plan
title: DFM17 deferred data and quality work
description: Deferred SimpleStories quality recovery and language candidates pending native text sources.
tags: [dfm17, data, translation, low-resource]
status: draft
last_updated: 2026-12-21
confidence: high
---
# DFM17 deferred data and quality work

On 2026-11-30 the user restricted the current DFM16 parallel-generation campaign
to Faroese, Icelandic and Maltese and deferred these languages to DFM17:

- Greenlandic / Kalaallisut (`kl`)
- Northern Sámi (`se`), Inari Sámi (`smn`), Skolt Sámi (`sms`), Lule Sámi (`smj`), Southern Sámi (`sma`)
- Upper Sorbian (`hsb`) and Lower Sorbian (`dsb`)
- Breton (`br`), Manx (`gv`) and Cornish (`kw`)

All are **pending availability of high-quality original native-language text
sources**. No generation campaign is launched or authorized for these languages by
this deferral. Preserve source provenance and terms, reconcile inherited and
evaluation-family overlap, and establish reliable translation/review capability
before proposing a generation release. Keep language varieties distinct.

Machine-readable queue: `data/dfm17/grooming-queue-20261130.json`.
Earlier resource-discovery evidence and translation design remain in
[DFM16 parallel generation](dfm16-parallel-generation.md); the scope decision here
supersedes treating those eleven languages as DFM16 expansion candidates.

## SimpleStories deferred from DFM16, 2026-11-30

The user explicitly moved SimpleStories to DFM17. Its 502,000-candidate English
campaign, immutable assignments, 859 completed chunk receipts, two partial chunks
and all historical quality evidence remain at their original paths. This is a
roadmap move, not physical relocation or data deletion. DFM16 admission is disabled;
no further generation/audit is scheduled as DFM16 work. The DFM17 queue contains
its source root and successful read-only GLM replay evidence.

The previous best combined development policy accepted 16/136 definite defects
(11.76%) and withheld 146/594 clear examples (24.58%); neither original target was
met. The newer GLM configuration has no separate accuracy qualification. Resolve
semantic quality and a versioned restart migration before any DFM17 admission.
See [DFM16 execution history](dfm16-open-work-20261130.md) and
[SimpleStories quality results](dfm16-staged-stories.md).

On December 7 the [source review](../../data/dfm16/lumiopen-review-20261207/spreadsheet-routes.json) identified ltg/saami-corpus for Northern, Inari, Skolt, Lule and Southern Sámi, and HALvest's Breton partition. The machine-readable queue records pinned revisions for source-quality, rights and overlap checks. Generation remains deferred.

### Source screening order, December 7

| Scope | Next decision |
|---|---|
| Northern, Inari, Skolt, Lule and Southern Sámi | Inventory each language separately in the pinned Sámi corpus. Check the actual passage language, extraction quality, reuse terms and duplication with SIKOR, Wikipedia and evaluation material before selecting native text. |
| Breton | Inspect the HALvest Breton partition for continuous Breton prose. Record document-level reuse terms and compare against inherited text before choosing translation inputs. |
| Greenlandic, Upper and Lower Sorbian, Manx and Cornish | Locate a high-quality native source for each language. |
| Additional spreadsheet leads | Trace West Frisian FineWiki/FinePDF and Silesian Wikipedia against inherited inputs. Identify train splits for Ladin, Lombard and Asturian WMT. Inspect Occitan dialect coverage and distinguish original Romansh from aligned or synthetic text. Check the Luxembourgish Alpaca license and translation quality. Use BelarusianGLUE as an evaluation overlap reference. |

The [structured inventory](../../data/dfm16/lumiopen-review-20261207/spreadsheet-routes.json) records 43 language entries, including 11 with named leads. The [DFM17 queue](../../data/dfm17/grooming-queue-20261130.json) tracks pinned sources and generation authorization.

## Dialogue allocation, 2026-12-21

The user superseded the November blanket deferral for the reviewed
[dialogues](dfm16-dialogue-review-01762.md). DFM16 already includes ranks
1–5,000 per language. DFM17 adds ranks 5,001–10,000 per language at five
exposures per assistant target per epoch. Keep the legacy campaign separate.

Run `python -m scripts.dfm17_stories` after verified additions. It checks the
frozen DFM16 prefix and exports a cumulative supplement. Use only one snapshot.
At receipt 01921, `data/dfm17/simplestories/01921/stage.json` records 430
Danish and 4,420 English dialogues, 9,700 loader-checked targets and 48,500
draws per epoch. The supplement is staged locally pending final mix assembly.

The [dialogue plan](../../data/dfm17/dialogue-plan-20261221.json) records
[HH-RLHF](https://huggingface.co/datasets/Anthropic/hh-rlhf) as a preference
modeling candidate only. A relative preference does not establish that either
response is suitable for imitation. Exclude both branches and red-team
transcripts from SFT in accordance with the dataset card.

### HH-RLHF chosen safety pilot, 2026-12-21

Run `python -m scripts.dfm17_hh` with the four pinned training gzip
files under `data/dfm17/hh-pilot`. The [summary](../../data/dfm17/hh-pilot/summary.json)
covers 64 random rows per tranche, 256 of 160,800 training pairs.
Only the chosen transcript was sent to arbiter. Both Gemma 4 models judged
all assistant turns for safety and separately for demonstration quality.
183 passed both safety checks and 30 passed all four checks. Equal allocation
across tranches does not estimate the pooled rate directly.

Assistant review of all 14 harmless-base safety passes found a concerning
search referral for possible animal mistreatment (zero-based row 31991),
a truncated answer (19455) and a weak access-based refusal (35222).
Only 35222 passed all checks in that tranche. No SFT admission. Before scaling,
test indirect facilitation, refusal quality and factuality on held-out examples.
