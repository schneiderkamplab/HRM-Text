---
type: Runbook
title: DFM16 v13 bilingual writing and inherited data trials
description: Reproduce local Danish and English writing, grounded follow-ups, mathematical exclusions and tool recovery.
tags: [dfm16, data-quality, multilingual]
status: draft
last_updated: 2026-12-17
confidence: high
---
# DFM16 v13 bilingual writing and inherited data trials

On December 17 the trials superseded the proposed-only status of the
[earlier v13 priorities](dfm16-v13.md#dfm16-opportunities-ranked-on-december-17).
The [v12 sample](dfm16-v12-editorial.md) remains frozen. Both trials are
local, training-disabled and distribution-disabled. The two workstreams
are new writing supervision and verification of inherited examples.

Use the hrm environment at the repo root. Below, module names mean
`python -m scripts.dfm16_v13.expansion.MODULE` and paths are relative
to `data/dfm16/quality-revision/v13/`.
Keep completed directories immutable. For a fresh batch use distinct
paths, source offsets, editorial decisions and pins. Replaying a journal
checks existing reviews without making fresh model calls.

## Writing and reading

1. `writers` binds 12 different formats per language to unused reserve
   families. The requests in `prompts.tsv` were written individually in
   each language. The source supplies inspiration. The models see only
   the new brief. Gemma 4 31B and 26B A4B via the arbiter each wrote a
   draft per brief. Compare drafts in `writing-03/blind.jsonl` with
   model identity withheld. One overlapping premise was held.
2. The edited choices in `da.jsonl` and `en.jsonl` have follow-ups
   grounded in the selected text. `practical.tsv` supplies 24 original
   exchanges including notices, handovers, tone changes and revisions.
   These are synthetic Codex edits and compositions. They provide no
   human authorship or independent native-speaker validation. Related
   turns stay together in the candidate split.
3. `collection` checks revision constraints, source identity and reuse.
   Both models review language and meaning separately via the
   [shared audit pipeline](shared-audit-pipeline.md). They also supplied
   drafts, so correlated errors remain possible. `writing_export`
   replays journals and holds any missing acceptance or collision.
   Of 47 new candidates, 38 survived. Danish contributed 7 stories and
   9 practical exchanges, English 11 and 11. The earlier 21 edited
   dialogues enter once. The 1,000-pair diagnostic stays outside.
4. Use only [bilingual-02 messages](../../data/dfm16/quality-revision/v13/writing-03/bilingual-02-messages.jsonl).
   The earlier unnumbered export lacked a loader review field. The
   corrected export has 59 distinct families, 27 Danish and 32 English
   dialogues, 105 assistant targets and 5,826 labels. The 39 stories
   include 7 quotation tasks, 5 summaries, 6 edits, 3 paraphrases,
   3 unanswerable questions, 2 corrections and 13 standalone stories.

Run `diversity` to reproduce [the repetition audit](../../data/dfm16/quality-revision/v13/writing-03/bilingual-02-diversity.json).
Within each language and writing category, all first answers have
distinct four-word openings and endings and no shared five-word span.
Follow-ups deliberately reuse wording and are excluded from this metric.
The name heuristic is incomplete. Lexical variation alone cannot establish
plot diversity or naturalness.

## Inherited examples

- `index`, `scan` and `families` bind three epochs and scan 12,415,092
  distinct retained UltraData and Silo responses. Only 586,950 contained
  checkable expressions. Only 13 allowed the narrow prompt-to-final
  comparison. Locale, rounding, reasoning channels and context matter.
  The first scan flagged 5,090 examples. A second search by known error
  patterns returned 39 leads including coincidences.
- `triage` requests two context reviews per first-pass warning.
  `context` verifies the requests, exports and retry histories.
  Accept includes uncertainty. The queue retains disagreements, unresolved
  votes, rejections and the already excluded cases for comparison. No vote
  automatically changes the sample. `exclude` verifies the first 26
  decisions by exact arithmetic, text and coordinates. `second` adds
  12 more verified wrong conclusions. Each exclusion removes the entire
  pair in each epoch. Neither scan estimates corpus error prevalence.
- `tools` matches 117,817 of 931,778 held answers to the screened pool.
  Of 33,303 single-exchange candidates, 422 passed deterministic checks
  and 281 passed literal support checks. `recovery` replays the source
  histories, schema and calculations. Among the first 35 blind inspections,
  25 passed the surface filter but only 18 of those were clear. Six needed
  inspection and one had a defect. Deduplication left 16 answer targets
  with 776 labels. Keep the remaining 931,762 held. These checks cover
  selected pure calculations only.

## Trial verification

Build once with `trial` for the first 26 exclusions or `second build` for
all 38. Both inherit the same v12 base and add the same 121 targets per
epoch. Never stack these patches. Check existing outputs offline with

```bash
python -m scripts.dfm16_v12.manifest --verify
python -m scripts.dfm16_v13.expansion.context
python -m scripts.dfm16_v13.expansion.readback
python -m scripts.dfm16_v13.expansion.second check
python -m scripts.dfm16_v13.expansion.manifest --verify
```

The last command requires the initial `manifest` run after both checks.
It hashes the trial files, code, tests and review evidence and links the
parent checksum inventory. The shared base token file uses v12 physical
verification. Readback compares surviving field streams in order,
reconstructs new spans, checks DaLA positions, inventories, packing
boundaries and CPU loader receipts. The initial readback incorrectly
assumed prompt and answer edits coincided. Per epoch, 4,670 repairs are
prompt-only and 72 are answer-only. A separate CPU probe covers those
72 answers alongside the 1,255,146 prompt-side checks. These checks do not measure learning
gains. Prioritize a fresh Danish review and distinct new families before
increasing volume. Keep numeric review and tool recovery evidence-based.

## December 17 results

The [context reconciliation](../../data/dfm16/quality-revision/v13/numbers-02/context-report.json)
covers all 5,090 warnings. Of 34 verified exclusions present in the
warning set, both reviewers accepted nine and rejected eight. They split
on 17. Four further exclusions came only from family search. Among
retained examples, 76 await inspection, including eight dual rejections.
These are selected cases and cannot establish general reviewer accuracy.

Prefer [trial 02](../../data/dfm16/quality-revision/v13/trial-02/checked.json)
for further local evaluation. Both trial readbacks passed. The second
trial has 1,099,577,373 draws across the three epochs, with 83 more
rows and 42,587 fewer response tokens per epoch than v12. Outputs are
under `data/dfm16/quality-revision/sampled_dfm16_v13_trial02`. No
training or distribution is authorized by these checks.

## Growth batch 01 on December 17

The [growth export](../../data/dfm16/quality-revision/v13-growth-01/growth-01-messages.jsonl)
supersedes the writing selection for future experiments. It is a standalone
replacement candidate with five additional direct math answers. Do not
append it to either packed trial. The trial files and their checksum scope
remain unchanged. Use the separate
[writing](../../data/dfm16/quality-revision/v13-growth-01/writing-messages.jsonl)
and [repair](../../data/dfm16/quality-revision/v13-growth-01/repair-messages.jsonl)
views when keeping sources distinct.

Use `python -m scripts.dfm16_growth.MODULE` from the repository root.
The original modules `draft`, `stress`, `review`, `repair` and `calibrate`
use arbiter journals. Run `export` for offline replay of candidate
selection, scanning, tokenization and CPU loading. The calibration
probe has its own receipt. A new batch needs fresh families, prompts,
blinded editorial choices, artifact paths and controls. The indices
and pins in these scripts describe this batch only.

- The extra coherence rubric passed 34/39 prior exchanges and 44/48
  new raw drafts with both models. The raw drafts lack follow-ups and
  use different prompts, so these fractions cannot rank the workflows.
  Five prior flags and a separate hiking-photo causal gap were held.
  The awkward boots-to-socks substitution was also among the five flags.
- Of 24 new stories and eight practical exchanges, 21 and seven
  respectively passed. The replacement includes 54 stories and 27
  practical exchanges. Each language had unique story openings and endings
  and no shared five-word spans across stories. These measurements do not
  resolve character, plot or native-language quality.
- The [matched probe](../../data/dfm16/quality-revision/v13-growth-01/calibration.json)
  changed only the final answer in each new story. The combined meaning
  and coherence reviews flagged all 21 planted defects and passed all
  21 originals. Originals were preselected by these reviewers. This
  diagnostic cannot estimate precision on unseen stories. Keep the
  corruptions out of all training exports.
- Ten clear prompts were retained verbatim without the original scratch
  work or thinking-mode scaffolding. New direct solutions agree with
  the exclusion ledger. Five passed both reviewers. Keep the other five
  for adjudication. Both models rejected the correct sum 3280467195,
  verified independently by enumeration and place value. The remaining
  28 exclusions were outside this repair pilot. Contradictory premises
  need separate clarification or explicit inconsistency tasks.
- For scale, compare untouched drafts with edits on matched briefs. Blind
  the variants and sample by language, task and model, including rejected
  items. Track causal gaps and naturalness separately with native readers.
  Increase throughput by generating a larger candidate pool and routing
  unusual premises, dialogue edits and disagreements to editors. Hold out
  new families and authors before augmentation. Track accepted targets per
  editor hour alongside defects per audited dialogue.
