---
type: Report
title: Independent linguistic validation of DFM16 review v4
description: Blind third-model screening, dictionary checks, contextual readings and residual language risks.
tags: [dfm16, data, quality]
status: draft
last_updated: 2026-12-13
confidence: high
---
# Independent linguistic validation of DFM16 review v4

On December 13 we checked the [v4 candidate](dfm16-pairs.md) against its
original SHA256SUMS. No training data or policy changed. This was an independent
automated and contextual review. No external native speakers participated.
Judgment quality varies by language. The counts measure this review cohort.

## Decisions supported by evidence

* Keep the existing Faroese synthetic hold. Across the six exports, 11,950
  conversations match Danish wording such as `Eg vil gerne`. In the sampled
  material Mimir accepted all 136 matching conversations that it saw.
  Compare [Faroese usage of Eg vil fegin](https://kringvarp.fo/ljod/sending/credo?sid=207754).
  The matches are search leads. The pattern alone cannot judge a quotation
  or certify the remaining conversations.
* Keep both Nynorsk rewrite proposals out. Gemma 26B and Mimir accepted both.
  [Bestilling](https://ordbokene.no/nn/bestilling) and [skål](https://ordbokene.no/nn/sk%C3%A5l)
  are feminine. The prompts still use `ein stor bestilling` and `ein skål`.
  The latter also contains `til rådighet`. Compare
  [til rådvelde](https://ordbokene.no/nno/search?dict=bm%2Cnn&q=r%C3%A5dighet%7Cr%C3%A5derett&scope=eif)
  and the conditional [dersom](https://ordbokene.no/bm%2Cnn/dersom).
* Of 152 Nynorsk conversation matches, nine are quotations or explicit
  language examples, one needs source checking and two are already held.
  The remaining 140 retained candidates span OpenHermes (68), multiturn (57),
  math and code (8), grounded instruction (5) and summary rewriting (2).
  Review them before promotion. The scan omits fenced code and text after a
  standalone triple dash, so it can miss other occurrences.
* [The retained risk list](../../data/dfm16/quality-revision/validation/retained-risks.jsonl)
  also identifies four retained OpenHermes examples in Catalan, Estonian,
  Finnish and Icelandic and Danish DaLA target 278963. The Danish correction
  fixes noun gender while preserving a double stop. All 145 entries were
  checked against zero exclusion bits in v4. Do not equate risk with error.
* Some joint rejections look costly. DaLA 480741 correctly changes the object
  pronoun to a subject in “Han blev afhørt”. In contrast, English 42476755
  copies an ill-formed question labeled acceptable. Preserve the latter hold.
  The [contextual notes](../../scripts/dfm16_validation/notes.tsv) cover
  51 selected DaLA examples across 50 languages and 19 OpenHermes examples
  across 19 languages. These are provisional AI readings of selected passages,
  without native certification or a population accuracy estimate.

## Reviewer calibration

DFM-Mimir v1.8 received no original labels, votes or policy flags. It is a
separate endpoint from the Gemma judges. Training lineage independence remains
unverified. The [summary](../../data/dfm16/quality-revision/validation/summary.json)
records 7,500 isolated sentences, 3,748 correction pairs, 6,751 conversations,
two proposed edits and 429 earlier disputed targets. Exhausted retries count
as abstentions. In the 1,355 conversations with a Gemma rejection or Faroese
provenance, Mimir accepted 1,343 and abstained on 12.

| Reviewer | Detected standard violations out of 30 | Accepted clean variants out of 30 |
| --- | ---: | ---: |
| Gemma 4 31B | 29 | 26 |
| Gemma 4 26B-A4B | 17 | 24 |
| DFM-Mimir v1.8 | 0 | 27 |

These contrasts reuse three constructions in ten contexts each. They diagnose
specific failure modes. Mimir also missed 12 of 22 separate agreement errors
and accepted 3,746 of 3,748 proposed corrections. Do not use majority voting
to release examples. Hunspell dictionaries from 42 language packages supply
lexical evidence. Of 2,204 single substitutions, 1,259 moved from unrecognized
to recognized and 875 had both forms recognized. Dictionary absence alone
cannot identify invented vocabulary, especially with inflection and names.

## Reproduction

Run modules with `python -m scripts.dfm16_validation.NAME` from the repository
root. Use [the shared review contract](shared-audit-pipeline.md). Keep original
journals and package pins. The local validation directory is
`data/dfm16/quality-revision/validation`.

1. Run `blind`, `extra` and `nordic` for inference. For exact replay use
   existing decisions and skip fresh inference.
2. Run `resources`, `lexical` and `phrases`. Dictionary manifests retain the
   package versions, hashes and license metadata. Hunspell is extracted locally.
3. Run `report`, `queue` and `check`. The report joins payload hashes, v4
   policy, contextual judgments and independent results. The checks reconcile
   the disputed IDs against the original Gemma decisions.
4. The local `blind/` files contain 4,155 packets for later native review,
   covering 2,217 DaLA cases, 1,507 conversations, 429 earlier targets and
   both rewrites. Keep `lookup.json` and `review.jsonl` separate during reading.
   Store annotations in a separate copy. Regenerating the queue rewrites the
   blank forms. No material was sent to human reviewers.
