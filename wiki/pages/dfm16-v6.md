---
type: Report
title: DFM16 v6 recovery and exclusions
description: Conservative replacements, rotating DaLA pairs, decontamination floor and independent CPU readback.
tags: [dfm16, data, quality, contamination]
status: draft
last_updated: 2026-12-13
confidence: high
---
# DFM16 v6 recovery and exclusions

The [v6 candidate](../../data/dfm16/quality-revision/sampled_dfm16_v6/validated.json)
derives from [qualified v5](dfm16-qualification.md). Historical indices and
backings remain unchanged. The December 13 user instruction supersedes the
v5 decision to retain agreement sources for future candidates. Full DFM15
remains the quality comparison parent. No training was launched.

## Exclusion floor

* Physically remove the union of the pinned [DFM15-decontaminated intervals](dfm15-plan/dfm15-decontaminated.md)
  and all v5 intervals, including additions. The 151,035 merged intervals
  remove 2,915,971,690 tokens. The new base has 293,763,365,724 tokens.
  Every retained block was hashed during copying and verified after flush.
  All 47 Lex.dk and DBC source ranges have zero exposure. This removes
  2,881,775 more sampled rows than v5 per epoch before the extra DaLA rule.
* The first suffix check found 12 Faroese DaLA matches across seven proposed
  exercises. Exclude all seven. Both registry and supplemental sweeps on
  the resulting suffix returned zero matches under the [v5 rules](dfm16-qualification.md).
* Also remove registered DaLA text and token matches regardless of the
  inherited word threshold. Of 43,119 spans, 41,673 remained outside the
  physical cuts. Expanding them to whole source examples gave 19,331
  additional intervals. Enforce these in the indices, close exclusions
  over pairs and whole conversations, then rebalance. Physical storage
  still contains unsampled material. Do not redistribute the backing.
  Shared sentences can be incidental. Short strings, variants and
  paraphrases outside the original matching rules can still occur.

## Recovery

[Lineage](../../data/dfm16/quality-revision/v6/lineage.json) reconciles
875,000 original conversations. Another 594 v5 conversations were held.
789,560 survived and 3,141 replacements or repairs bring the total to
792,701 conversations and 1,435,790 targets across all 19 languages.

* Gemma 4 31B exactly recovered 6 of 20 Faroese spelling references and
  preserved 12 of 20 unmodified references. These noisy controls measure
  exact agreement. Some of 48 free-form arithmetic trials lost grouping
  or mixed languages. None of those generated questions was admitted.
* Recover Faroese with 411 sentence-retrieval exercises based on exact
  DynaWord passages in the original grounded inputs and 379 arithmetic
  replacements. The source must contain a single matching sentence.
  Both Gemmas rejected all 32 wrong-sentence controls and accepted 418
  of 512 proposed exercises together before benchmark exclusions.
  No original Faroese dialogue is restored. The new tasks provide narrow
  coverage and do not establish native fluency.
* Recompute arithmetic from the pinned specifications and verify the
  rendered answer with an independent parser or equation substitution.
  These tasks intentionally discard the original story. Remove duplicate
  prompts. For 38 language and template combinations, require acceptance
  of a correct probe and rejection of its wrong-answer control by both
  models. Both rejected all 38 incorrect controls. Hold 203 proposals for
  template review and 2,170 to cap each language and expression shape at
  32. Admit 2,727. This cap limits repetition and has no training validation.
* Of the previous 1,392 disagreements, 67 received arithmetic replacements
  and three received checked edits in Czech, Estonian and Icelandic.
  Gemma 31B attempted 1,346 line edits. The two Gemmas screened 666
  candidate edits in context. Only three independently specified local
  substitutions after contextual inspection were admitted. Keep the
  other 1,322 conversations held. Model agreement cannot certify factual
  fidelity or naturalness. There was no external native review.

## DaLA sampling

The [balanced draws](../../data/dfm16/quality-revision/v6/balance.json)
retain 13,467,772 per label and 26,935,544 corrections per epoch in
73 groups across 50 languages. Rotate eligible negative pairs without
replacement within a draw, cycling through unseen pairs before repeating.
Keep positive examples fixed and preserve category and family. The
rotation adds 11,844,851 distinct negative pairs over three epochs,
bringing distinct negatives to 25,312,623. A direct token comparison
checked all 38,780,395 distinct pairs for input identity and the required
copy or change behavior. This verifies consistency, not linguistic validity.

## CPU handoff

| Epoch | Rows | Tokens | Response tokens | Updates | Cumulative |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 367,566,884 | 152,472,255,960 | 64,274,650,100 | 583,679 | 583,679 |
| 1 | 367,566,804 | 152,471,545,553 | 64,273,617,493 | 583,670 | 1,167,349 |
| 2 | 367,566,689 | 152,471,856,113 | 64,274,576,083 | 583,678 | 1,751,027 |

The [v5 packing settings](dfm16-qualification.md) apply. The last update
of epoch 1 uses one microbatch. The CPU loader check covers each of the
7,885 rows using the suffix per epoch plus packed batches. All 165 DFM16
additions retain exposure. Recount for any packing change. Model behavior
and effects of the rotation require controlled training. A comparison with
v5 also changes exclusions and cannot isolate a recovery effect.

## Replay

From the repository root check the [manifest](../../data/dfm16/quality-revision/v6/SHA256SUMS)
using `sha256sum --quiet -c data/dfm16/quality-revision/v6/SHA256SUMS`.
The physical base uses the separate token-blocks.json retained byte hashes.
Use a fresh `DFM16_V6_SUFFIX=-replay` environment setting for all commands.
Keep DFM16_QUALIFICATION_SUFFIX unset to select the frozen v5 parent.
Allow about 1.22 TB of free space. Run each module as
`python -m scripts.dfm16_v6.NAME` with CUDA disabled.

1. Run compact. Copy proposals.jsonl, both gemma-*.jsonl files, both
   fo-gemma-*.jsonl files and fo.jsonl from v6 into v6-replay for exact
   replay. For new evidence run generate, review and faroese instead.
   They use the [shared pipeline](shared-audit-pipeline.md). New votes
   or edits may differ and require fresh inspection.
2. Run dala_overlap, strict, rotation, math_tasks, admit, plan, build,
   exact, lineage and verify. Keep the pinned local registry, supplement
   cache and v5 scan artifacts. Insertion records map new positions to
   original target indices. The swaps arrays record parent position,
   prior target and replacement target. Decisions are per attempt.
   A held edit can also receive a valid arithmetic replacement.
3. Run qualify once per epoch with argument 0, 1 or 2, then
   `python -m scripts.dfm16_v6.qualify loader` and
   `python -m scripts.dfm16_v6.finish`. Compare epoch array hashes with
   the frozen manifest. Receipts include paths that vary by replay.

## Gemma tool supervision follow-up, December 13

The earlier general readiness recommendation is superseded for native
tool training. The packing and sampling receipts remain valid. The
[tool-call runbook](dfm16-gemma4-tool-calling.md) identifies an inherited
DFM11 cohort outside the DFM12 dialogue checks. Keep v6 frozen and
resolve native call semantics and loss boundaries before recommending
this mixture for Gemma tool training. Conversion flags alone do not
establish Gemma defects.
