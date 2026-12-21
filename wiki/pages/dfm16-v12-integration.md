---
type: Runbook
title: DFM16 v12 integration trials
description: Reconcile prompt leakage, label repairs and residual supervision checks.
tags: [dfm16, data-quality, multilingual]
status: draft
last_updated: 2026-12-16
confidence: high
---
# DFM16 v12 integration trials

Continue from [v12 quality consolidation](dfm16-v12.md). Run each module
with `python -m scripts.dfm16_v12.MODULE`. Keep training disabled.
All counts below describe development snapshots using the initial screened
29,443 tools. The full tool review is still running.

## Finnish response contracts

The first label trial used `consolidate initial 5ac525142f9dc6c5 --boxed 52a496111f7b42c3`.
Repeat the arguments with `trial_readback` and `trial_check`. It includes
1,003 exclusions and 98,165 label repairs. The loader checked 1,287,238
suffix draws per epoch. This trial predates the following wider scan.

The December 16 `silo_contracts` scan 02 supersedes the narrower A–D
check. Include A–J and both English and Finnish final-answer instructions.
In each epoch 53,725 prompts already supply an answer on a separate line.
50,366 match, 3,338 conflict and 21 lack a comparable label. Hold all for
leakage plus 14 ambiguous cases. With 79 of 184 retained inspections
recorded (31 defects), `exclusions` produced version e8353fa55a4ee4c6,
54,745 distinct positions per epoch covering 103,620,277 tokens and
85,156,853 supervised tokens.

Run `label_contracts`, then `boxed_patch` and `boxed_readback` each
with `52a496111f7b42c3 --contracts`. All 19,380 additional repairs
passed readback and both benchmark scans over 36,932,255 tokens.
Run `boxed_union 52a496111f7b42c3 e8353fa55a4ee4c6`. Across three
disjoint patches 117,546 labels are repairable before exclusions and
95,163 after. The surviving replacements reduce supervision by 328,528
tokens per epoch. Repeat the three trial modules with the new exclusion
version. Never apply a repair over an exclusion.

## Residual diagnostic

After `residual_reconcile` and both corrected reviews, run `audit_results`.
With votes ordered 31B then 26B, the 10,800 fresh examples have 8,210
double accepts, 1,312 reject/accept, 382 accept/reject and 896 double
rejects. The 1,322 held originals have 88 double accepts, 640 reject/accept,
10 accept/reject, 583 double rejects and one unresolved/reject. Preserve
their absence at the original coordinates.

Run `residual_packets` for blind inspection of four double rejects and
four double accepts per highest-rejection group. Icelandic math-code had
70 double rejects in 100 and only four double accepts. Estonian tool
dialogue had 57 double rejects and Icelandic OpenHermes 54 per 100.
Use the corrected dialogues for all 118 formatting substitutions.
This balanced diagnostic cannot estimate overall defect rates.

The earlier trial 5ac525142f9dc6c5 with label overlay passed independent
readback and trial checks for 366,627,136 / 366,627,056 / 366,626,937 rows.
The replacement suffix passed both benchmark scans over 1,222,892,607 tokens.

Run `residual_notes` to reconcile the 24 blind editorial notes by packet
hash. Of 12 double rejects, 10 had defects and two were uncertain. Of
12 double accepts, seven had defects, four were uncertain and one was clear.
These are editorial judgments, including prompt quality, without native
speaker confirmation. Avoid broad acceptance based on agreement.

Run `math_output` to match original response offsets and lengths, allowing
prompt replacements and requiring stable coordinates across all three epochs.
62,328 of 75,000 mapped math-code targets matched. The remaining targets
are outside this diagnostic. Among matches 15,810 contained a repeated
solve definition only, 362 also matched English drafting patterns and
183 matched drafting patterns alone. All 16,355 flags are diagnostic.
Direct readback confirmed visible planning text in Icelandic sample
indices 5, 13 and 17. The last Python blocks in the flagged set reduce
to just ten templates when signed integers are replaced by a placeholder.
Do not collapse them to code-only answers without checking each request.

## SimpleStories character audit

Run `story_names bilingual-screen-09` after the loader. The December 16
check supplements the original nine-name screen. All 26 reviewed names
occur in one conversation each across all visible turns and both languages.
The first pass flagged two common nouns. Version 02 exempts only the exact
reviewed messages containing “på en prik” and “en stribe små, bare fodspor”.
Prik and Stribe remain character names in the fish dialogue. Check new
capitalized words manually in subsequent editions. This screen cannot
detect every unnamed character or repeated plot.

Run `en_authored`, then `story_names bilingual-screen-10` and
`story_loader bilingual-screen-10`. Five unused creative families from
fresh-03 became an apology, a sunflower story, a two-voice scene, a
six-line poem and a family recollection. The requests and answers are
editorial. Both Gemmas accepted all five original sources and all five
dialogues independently through the arbiter. The 34 capitalization
candidates are ordinary words and Saturday. No reviewed name recurred.
The development edition contains 54 Danish and 34 English conversations.
Both benchmark scans cleared 28,482 tokens and the loader checked
121 targets with 11,168 labels. No automated production yield follows.

## Narrow residual holds

Run `residual_holds` after the diagnostic notes and math scan. Require
consistent draws across epochs and preserve all reviewed message hashes.
Hold the 26 targets from the 17 defective conversations together, plus
7,224 responses with the exact same raw function immediately before
the fenced version and 380 further English drafting openings. Two
overlaps leave 7,628 distinct proposed holds. The scan does not execute
model code. Rebuild with `exclusions --residual` to include these holds
and rescan history before running `boxed_union` with that version.

Trial e8353fa55a4ee4c6 passed full index readback and packing checks on
366,573,394 / 366,573,314 / 366,573,195 rows with loader verification of
all 1,284,236 suffix draws per epoch. This predates the residual holds.
With 79 retained inspections and the residual holds, version
0c3dc9d4c309aa8e covered 62,373 draws per epoch, 106,598,597 tokens
and 87,069,257 supervised tokens. No additional history hits occurred.

After eight further inspections, run `retained_inspection` and
`retained_holds` before rebuilding. Version 7a5e543cd7435f78 supersedes
0c3dc9d4c309aa8e with 87 inspections, 36 defects and 97 pending.
The union covers 62,378 positions per epoch with no additional history
hits, 106,604,868 tokens and 87,073,929 labels. The 95,163 eligible
label replacements are unchanged. The new isolated trial runs
`consolidate`, `trial_readback` and `trial_check` with
`initial 7a5e543cd7435f78 --boxed 52a496111f7b42c3`.
Check quality/initial/screened/residual-trial-87.log and require the
corresponding checked.json before citing a successful trial.

## Inventory correction on December 16

The first 7a5e543cd7435f78 run failed in inventory accounting. This
supersedes the log pointer above. Preserve both failed directories with
the .failed-inventory suffix and see residual-trial-87-retry.log.
The Silo and UltraData ranges alone do not include DFM12 synthetic rows.
Project the 114 original synthetic source intervals from the DFM15
category manifest through v11 removal coordinates. Check gaps, overlaps
and the stage of every proposed exclusion before writing any trial.
The retry passed both scans across 1,212,347,360 suffix tokens.
Independent `residual_inventory.verify` derives expected changes from
language, task and the original review IDs. The inventories of all
three epochs matched the 7,628 deletions across 20 sources with the
remaining 94 synthetic sources unchanged. The check is now part of
`trial_check` for every trial with residual holds.

## Additional fixed vocabulary checks

Run `silo_literals` before `exclusions --residual --literals`.
Version 02 supersedes 01 by recognizing all 67 inspected Totta answers
as translations of True. In each epoch 5,465 single-user prompts
requiring literal True or False returned Epätosi (4,351), Tosi (1,047)
or Totta (67). Another three returned a translated option, 11 omitted
the specified final sentence and 18 used actions outside the Portuguese
vocabulary. These are marker-limited findings. Inspect 19 ambiguous
option prompts and 24 action records separately. No semantic correction
is implied. Preserve the earlier label trial separately.

With 95 retained inspections, 39 defects and 89 pending, proposal
a58fe0a89557d9cf supersedes 7a5e543cd7435f78 for the next build.
Each epoch has 67,873 proposed exclusions, 114,838,965 tokens and
91,749,151 supervised tokens. No additional history hits occurred.
`boxed_union 52a496111f7b42c3 a58fe0a89557d9cf` confirmed 95,163
remaining label replacements. This proposal is outside the retry.

## Expanded format scan and second residual trial

Version 03 supersedes literal scan 02. Read the final Option1/Option2
or Vaihtoehto1/Vaihtoehto2 pair after demonstrations, including translated
output markers. End the Portuguese list at the following negative
instruction, which has several Finnish variants. The new totals per
epoch are 5,465 translated Boolean labels, 20 nonliteral options,
39 invalid actions and 11 omitted final sentences. One bilingual action
vocabulary is ambiguous and remains outside this rule. Four action
outputs and two options met the vocabulary check.

Run `boxed_endings` to inspect visible final lines when the single prompt
mentions a box. The marker within the last 128 tokens and a 300-token
tail prefilter limit coverage. Recheck full text before recording any hit.
Found 19 empty Silo boxes and one empty UltraData box, plus 3,728
UltraData responses repeating an identical boxed final line. No matching
request for a repeated answer was found by a narrow English phrase check.
This does not rule out legitimate repeats in every language. Treat
these as proposed holds, with no automatic mathematical repair.

Run `retained_inspection`, `retained_holds`, then
`exclusions --residual --literals --endings`. With 99 inspections
(41 defects, 85 pending), 5bc4e1c398ca6e35 supersedes a58fe0a89557d9cf.
The union covers 71,659 positions, 126,230,807 tokens and 102,710,401
supervised tokens per epoch, with no additional history hits.
`boxed_union 52a496111f7b42c3 5bc4e1c398ca6e35` retained 95,163 label
replacements. The isolated trial uses the same module sequence as before,
with this exclusion version and log residual-trial-99.log.

## DaLA pair readback

Run `dala_positions` after both sample sets are available. Decode each
source and correction from projected v11 tokens, check reciprocal peers,
and independently join the two full target coordinates to each epoch.
Every sampled position matched the intended participation pattern across
25,507 pairs. The counts for epochs zero through two were respectively
29,200, 31,184 and 31,646 individual targets. Of the 14,600 initial pairs,
9,464 occurred all three times. Among rotation-only pairs 4,900 occurred
only in epoch one, 4,900 only in epoch two and 1,107 in both later epochs.

After the model journals finalize, run `dala_diagnostic rotated` and
`dala_diagnostic dala` independently. Keep unique pair outcomes separate
from counts weighted by actual epoch appearances. Inspect blind packets
before reading the keys. Each selected double reject has a double accept
from the same family, edit type and first epoch. These controls prioritize
strata with more rejections and do not estimate population rates.

## Trial check and length diagnostic

The 7a5e543cd7435f78 retry finished with checked.json. It verified
366,565,761 / 366,565,681 / 366,565,562 rows, 1,284,236 suffix draws
in each epoch and 577,722 / 577,718 / 577,721 updates. Its source delta
check covers all 20 changed synthetic sources. Training stays disabled.

The fourth literal scan adds prompts explicitly requesting an original
option string and articles starting “Kirjoita N sanan artikkeli” for
N at least 500. In the 359 matching articles, 122 visible answers had
fewer than 70 percent of the requested words using whitespace splitting.
This is a proposed conservative floor, not a user-specified requirement.
Only 12 flagged examples had at least 4,000 prompt and response tokens.
Three further answers violated the option-string contract. Use
`exclusions --residual --expanded --endings` for version 04. Preserve
`--literals` for version 03 and do not combine both flags.
The fourth scan and the latest 114 editorial decisions (46 defects,
68 pending) are outside the 99-inspection trial.

## Rotation review on December 16

`dala_diagnostic rotated` checked all 10,907 unique rotation-only pairs.
In 31B/26B order the counts were 9,973 double accepts, 431 accept/reject,
324 reject/accept, 155 double rejects, 20 unresolved/accept and four
unresolved/reject. Preserve unresolved votes. The two later epochs
contain 80 and 84 double-reject appearances, including repeats.

Run `dala_notes rotated` to bind the 24 blind editorial decisions.
Among double accepts nine looked clear, two were uncertain and one
Galician correction appeared defective. Among double rejects five
were defective, four uncertain and three looked clear. This editorial
pass lacks native-speaker confirmation. Do not remove individual rows
from reciprocal pairs or infer a population error rate.

The 114-inspection proposal 1781c64a2dbd1d5a has 71,787 distinct
positions per epoch covering 126,594,435 tokens and 103,058,301 labels.
There were no additional history hits. The union still has 95,163 label
replacements. The 121-inspection receipt now records 48 defects and
63 pending, outside that proposal.

## December 16 follow-up

Trial 5bc4e1c398ca6e35 with boxed base 52a496111f7b42c3 passed
loader verification for 1,284,236 suffix draws per epoch with 71,659
exclusions and 95,163 label repairs. Project 114 synthetic DFM12
ranges before validating language and task deltas for 20 changed
sources. The earlier failed inventory attempt is retained separately.

Literal scan 06 supersedes 05. The tokenizer can merge the closing
quote with punctuation. Ending the candidate marker before that quote
kept all 5,904 prior matches and caught another 996 translated Boolean
answers, for 6,461 such defects. The sentiment check found 146 answers
of “täytetty” to Finnish satisfaction questions, 216 literal labels
and 108 other responses. Only the first group enters this hold.
The missing figure check proposes holding 242 single-user prompts
with multiple placeholders and a bullet consisting only of a placeholder
and optional punctuation. Some bullets may be illustrations of examples.
The other 40,193 references need inspection and do not trigger this hold.

All 184 retained inspections are now bound to sampled draws. Of these
78 have defects, 52 look clear and 54 are uncertain. Run
`exclusions --residual --literal-version 6 --endings --sentiment --figures`
after rebuilding retained inspections and holds. Proposal 4b39d41fb06e8782
covers 73,199 positions per epoch with 128,737,602 tokens and 104,187,024
labels. The boxed union still has 95,163 replacements. Validate separately
from the older loader receipts.

Run `en_letters`, then `story_names bilingual-screen-11` and
`story_loader bilingual-screen-11`. Five additional authored English
responses passed both models on source and dialogue. These include
a ghost's notice and a story told through library loans. No new
character name appeared in the 53 flagged capitalized words relative
to edition 09. None of the 26 tracked names recurred. The development
set has 54 Danish and 39 English conversations with 126 targets,
29,046 tokens and 11,575 labels. Both benchmark scans were clean
and the loader checked every target in two batches. This small authored
batch does not establish a model generation yield.

## Tool sample reconciliation on December 16

After `screened_patch initial`, run `tool_readback initial`. It replays
the 150 blind packets against their original spans, checks source and
bundle identity, reconciles selection and exposure order, and compares
the retained sample with screened prompt and answer tokens. Preserve
the original key. Use manual-screened-key.jsonl for final dispositions
and manual-readback.json for pins. Of 100 originally accepted, 81 remain,
16 have flagged arguments only in history, two only in the target and
one in both. All 50 original holds remain held. These are screening
flags, not an editorial accuracy estimate.

For the combined campaign, wait for the full rehearsal arrays receipt,
then run `screened_patch combined`, `tool_readback combined` and
`rehearse combined --screened` in order. The combined manual draw
already stratifies on the screened subset. The readback distinguishes
history holds and duplicates from supported targets. A detached watcher
logs this chain to quality/combined-screened-01.log. Keep training disabled.

## Deterministic tool results

A supported argument and a faithful answer can still repeat a wrong
synthetic tool result. After manual readback, run `tool_math_patch initial`
to rebuild the diagnostic and a separate math-screened-01 patch. Across
6,077 comparable result occurrences in the screened histories, 209 flags
affected 202 targets. For example, the maximum contiguous sum for
[1, -2, 3, 4, -1, 2, 1, -5, 4] is 9 although records report 8 or 10.
The check accepts both index bases for equilibrium. The initial proposed
holds cover 195 targets under eight reviewed descriptions. Seven need
inspection because the Fibonacci convention or missing-index sentinel
could vary. The trial excludes all 202, retaining 29,241 targets,
25,731,072 tokens and 2,391,150 supervised labels. Both benchmark scans
and loader readback passed. Counts include repeated histories. Unchecked
functions, unsupported result shapes and final calls without results
carry no correctness guarantee. This patch is separate from the 29,443
target integration trials. After combined readback a watcher runs
`tool_math_patch combined` with output in quality/combined-math-01.log.

## Trial variants and revision reuse on December 16

The original 4b39d41fb06e8782 trial with boxed base 52a496111f7b42c3
passed independent readback and packing checks. The loader verified
1,284,236 suffix draws per epoch with the original 29,443 tools.
Epoch row counts were 366,554,940, 366,554,860 and 366,554,741.
Updates were 577,639, 577,631 and 577,633.

For a separate trial of the 29,241 targets run
`rehearse initial --math-screened`, then use
`initial 4b39d41fb06e8782 --boxed 52a496111f7b42c3 --math-screened`
with consolidate, trial_readback and trial_check in that order. The
math-screened-01 directory and initial_math01 dataset prefix isolate
the variant. Each phase verifies the input receipts and compares every
retained coordinate and token with the prior screened patch. The
rehearsal passed both suffix benchmark scans and packing is in progress.

Run `en_revisions` and use `bilingual-screen-12` with story_names,
story_loader and story_reuse. Four new multi-turn editorial examples
passed both models' source and dialogue checks. All 139 targets in
97 conversations (54 Danish, 43 English) passed loader readback, with
31,919 tokens and 12,543 labels. Benchmark overlap was zero. The 14 new
capitalized terms included a family title and a weekday, with no new
proper character name. No tracked name recurred across conversations.
The normalized requests were unique and no five-word answer passage
was shared across conversations. In en-151 the user explicitly asks
for a previous opening back and the answer restores an earlier version.

The 42 follow-ups kept 2,206 of 2,558 answer words aligned to the
previous draft using case-folded word matching. This is a measurement
of revision carryover, independent of the cross-conversation check.
Include broader changes of perspective and form in future development.
No edition is approved for production.

## Changes of viewpoint and form

Run `en_viewpoints` and use `bilingual-screen-13` with story_names,
story_loader and story_reuse. The cast check first flagged “bell”
in a school setting because Bell is also a tracked name. The draft
uses a buzzer instead. Three fresh English revision conversations
passed source and dialogue review by both Gemmas. Six follow-ups
retained 46 of 290 words under the same alignment measure. Examples
include turning a captain’s log into a beach scene and then dialogue,
and turning a classroom story into correspondence.

The development set now contains 100 conversations (54 Danish, 46
English) and 148 targets. The loader verified all 33,549 tokens and
13,090 labels in three batches. Benchmark overlap, cross-story shared
five-word passages and tracked name recurrences were zero. The 19
additional capitalized terms included a title and no new named
character. Run `story_editorial_proof` to reconstruct the 17 English
additions since edition 09, verify all 16 model and task journals
against their request hashes and exported decisions, and replay the
four selection steps. This covers the editorial additions only.

## DaLA label balance after review

The 14,600 epoch-zero pairs yielded 12,896 double accepts, 376 double
rejects, 1,301 splits and 27 unresolved. Run `dala_diagnostic dala`,
then `dala_notes dala` for the matched 24 examples. All were copies.
Among double accepts ten looked clear and two uncertain. Among double
rejects six appeared defective, four uncertain and two clear. This
blind editorial check lacks native confirmation.

Run `dala_balance` for all 25,507 reviewed pairs joined to actual
epoch positions. Copy and edit counts in the reviewed subset were
7,300 each at epoch zero. The same 7,300 copies recur in epochs one
and two, with 8,292 and 8,523 reviewed edits due to rotation sampling.
Compare against each epoch's own starting counts. These sample counts
do not establish imbalance in the complete corpus.

Double rejects at epoch zero included 270 copies and 106 edits.
Dropping double rejects would change the difference between copy
and edit counts in 64, 61 and 64 of 73 sampled groups respectively.
Keeping only double accepts would change it in 67, 70 and 71 groups.
Keep reciprocal pairs intact and avoid vote-only deletion.

## Tool continuity and schema review on December 16

The math-screened rehearsal matched all 1,188,871 suffix draws in
each epoch and passed both benchmark scans. The subsequent combined
exclusion trial is separate and still running. Run `tool_continuity initial`
after the math patch. Among 29,241 targets there are 25,033 distinct
ordered user histories. Of 4,236 same-request pairs, 4,183 were calls
and later answers with matching assistant histories, 16 belonged to
the same conversation and 37 had different contexts. No identical
rendered prompt within these groups had conflicting targets.

Replay `schema_repair` with the original inputs, then call
`duplicates.audit("candidates.jsonl", "duplicates.json")` with
duplicates.Q set to schema_repair.DEST. The 295 proposals were distinct
and matched none of 8,788,332 retained native tool draws. Run
`schema_screen` after the two model reviews. It reconciles the original
request journals, checks v11 holds and screens against pilot and initial
selections. Of 249 joint accepts, 104 had numeric argument flags and 35
additional targets included a rejected prefix. The remaining 110 targets
span 69 source records. These need independent inspection and a comparison
against the full campaign. They remain outside the patch.

Run `quality_verify gemma-4-26b-a4b` against the completed stream.
It replayed 246,990 original request hashes with 234,594 accepts,
12,394 rejects and two transport errors in numeric_review. Leave
those two unresolved. The verifier hashes only that model's complete
journal lines so the other model can keep appending. The full combined
build still requires both streams and its own complete journal validation.

## Matched Danish writer reversal

Run `da_reverse`, inspect first attempts in da_reverse.tsv, then run
`da_comparison`. On the same 20 authored Danish requests the 31B writer
had four clear, nine borderline and seven defective responses. The earlier
26B run had two clear, thirteen borderline and five defective. None were
clear in both runs. The 26B reviewer accepted all 19 submitted responses,
including six defective ones. One 31B draft exceeded 100 words. The new
errors include “Min menneske” and a story about different wishes where
all residents were meant to share one wish. These editorial assessments
are model-assisted. Reversing model roles alone does not qualify scaling.

Run `da_reverse_edition`, then story_names, story_loader and story_reuse
with `bilingual-screen-14`. Of the four clear drafts, two had unused
families. The new Danish examples are the campfire tall tale and the
apology about a shadow. The North Star is personified in the former.
None of the 26 previously tracked names recurred. The development set
has 56 Danish and 46 English conversations, 150 targets, 33,925 tokens
and 13,379 supervised labels. Both benchmark scans and all three loader
batches passed. No five-word answer passage crossed conversations.

The math-screened trial 4b39d41fb06e8782 with boxed base 52a496111f7b42c3
passed readback, packing and loader checks after the earlier in-progress
entry. The loader verified 1,284,034 suffix draws in every epoch. Compared
with the prior 29,443-tool trial each epoch lost exactly 202 rows, 161,450
tokens and 12,610 labels, with identical synthetic removals and update counts.
The story development set and schema proposals are outside this trial.

## Whole-edition inspection and revisions on December 16

Run `da_copydesk` for the focused Danish comparison. The writer and
reviewer were different Gemmas. Each reviewer saw prose alone, then
the request and answer for narrative consistency. Among structurally
eligible drafts, 26B still accepted three of six known defective 31B
answers and 31B accepted two of five defective 26B answers. The
reviewers also rejected three and two of nine editorial examples
respectively. Editorial authorship is no guarantee of quality. One
complaint had changed which character the superhero rescued.

Run `story_recheck` to blind edition 14 and obtain separate task and
prose assessments from both Gemmas. Edition-wide inspection notes
in scripts/dfm16_v12/edition_review.tsv are model-assisted. They
cover all 102 conversations and distinguish 84 clear, 13 requiring
closer inspection and five defects. The original automated checks
missed all five, including a parade report that called a dog the only
banana before describing seven more. Never extend the sample on
automated approvals alone.

Run `story_revisions15`, `story_select15`, then use
`bilingual-screen-15` with story_names, story_loader and story_reuse.
Run `story_proof15` to replay the journal identities, exported votes,
selection and final export. The 20 replacements include all 18
editorial concerns and two additional model flags. Require four
acceptances for the current text. No fallback to a superseded draft.
Eight disagreements are held, with 79 unchanged and 15 edited
conversations retained. The resulting development set includes
53 Danish and 41 English conversations with 133 targets, 29,871
tokens and 11,851 labels. Both benchmark scans and all target
readbacks passed. No tracked name or five-word answer passage
recurs across conversations. The prior 102-conversation edition
remains for comparison. No production admission is implied.

## Physical backing verification on December 16

Run `lineage` against the pinned v11 SHA256SUMS. The new
lineage-01.json records successful verification of the v6 through
v11 manifests, v11 qualification hash, compaction policy and all
17,684 retained block hashes covering 293,763,365,724 base tokens.
This does not validate any new suffix or authorize training.

## SimpleStories mixed trial on December 16

Run `story_trial initial` on a fresh output path after the stricter
29,241-tool trial has a checked receipt. Follow with
`story_trial_check initial`. These commands use the initial review
snapshot. The combined variant requires its own checked parent.
The parent trial and the production sample remain unchanged.

Edition 15 contributes 74 Danish and 59 English assistant targets,
including 45 creative, 55 revision, 15 QA, eight rewrite and ten summary
targets. Treat them as language category 2 with repeat one for this
experiment. The 11,851 supervised tokens represent about 0.0000185%
of one epoch. This trial can establish loader compatibility but cannot
establish an improvement in generated prose.

The builder replays review evidence and tokenization, appends 29,871
tokens to a fresh suffix, scans the full suffix and shifts the DaLA
and edited-row positions. Both scans completed over 1,212,215,781
tokens. The new metadata uses the mean of the three rebuilt epoch
token counts. Earlier trial metadata inherited a stale length.
The checker removes each inserted position and compares every
remaining array with its parent, reconciles the source inventory
and checks packing and loader receipts. Keep training disabled.

Both initial commands passed. The loader verified 1,284,167 suffix
draws per epoch. Independent readback recovered the parent index
arrays and DaLA placements across all three epochs after removing
the 133 edition targets. The receipt is under
`quality/initial/math-screened-01/trial-4b39d41fb06e8782_boxed_52a496111f7b42c3_stories15/checked.json`.

## Cross-language reading diagnostic on December 16

Run `story_crossreading` with no arguments, then with `--sentence`
and `--fresh`, followed by `story_crosspack`. The latter replays
the two source screens, 26B writer journal, task and prose votes by
both Gemmas, editorial notes and cast checks. Preserve the initial
strict JSON parse holds. The unwrapped variant permits exactly one
outer JSON code fence and reuses the same generated strings.

The Danish question and answer accompany a visible English story.
On 16 matched sources, the first prompt produced five editorially
clear answers and four survivors. Asking for an evidence sentence
first and an open question produced ten clear answers and five
survivors. The prompt changed multiple factors. One clear answer
received a model objection and four repeated existing character
names. On 16 fresh sources with known names excluded in advance,
eight passed. Both judges still accepted two editorial defects
in this fresh group. A quotation can be exact and insufficient.

Keep only sentence-first survivors in `crossreading-01-screen`
as a separate development diagnostic. Both benchmark scans passed
and the CPU loader checked 13 targets, 1,656 tokens and 154 labels.
This is no evidence for scaling native Danish creative writing.

## Bilingual writing and revision experiment on December 16

Run `story_workbench`, then `story_workbench_check --blind-only`
for the inspection draw. Use `story_workbench_check` for offline
request and journal replay and `story_workbench_report` for the
comparison with workbench.tsv. This is diagnostic only. Both Gemmas
screened 200 new reserve families. The 26B model wrote 198 requests
after two holds. The Gemmas each answered 99 without seeing the
original story. The 26B model proposed edits for 97 drafts.

There were 112 structurally usable conversations. Of 61 edit-count
mismatches, 50 returned three edits for two requested and 11 returned
four for three. Seven returned malformed JSON. Preserve first attempts
and the additional offline check for replacement text quoted inside
a longer request. Never silently truncate extra edits. Across distinct
requests, 137 Danish and 238 English six-word phrases occurred more
than once. Two unrelated briefs shared the same knitting needle sound
and the same heartbeat premise.

Draw up to five per language, writer and task using the hash of
the visible dialogue. Of 35 blinded cases, two were clear, 13 needed
further inspection and 20 had defects. Four model votes missed 14
defects. The additional diversity and leakage checks caught eight
of those, leaving six defective examples among 16 automated passes.
Keep the whole experiment out of the edition. More retries for valid
JSON cannot resolve these language and content problems.

## Combined review and extended arithmetic on December 16

The earlier pending review status is superseded. Both
`quality_verify gemma-4-31b` and `quality_verify gemma-4-26b-a4b`
verified 246,990 original requests each against identical binding bytes.
The 31B stream has 239,296 accepts and 7,694 rejects. The 26B stream
still has two unresolved transport errors. The combined patch replaces
the initial proposal. It contains 167,192 provisional targets,
219,707,217 tokens and 16,010,727 labels. Both benchmark scans and
the temporary loader passed. There were no duplicate matches against
8,788,332 retained draws. Run `schema_combined` to compare all 295
held schema proposals with the full selection by ID, coordinates
and prompt tokens. No matches were found. Keep the 110 previously
screened proposals separate and held.

The combined argument check flagged 24,451 histories, 2,661 targets
and 3,284 with both. Of the 136,796 remaining targets,
`tool_arithmetic` compared 49,371 result occurrences across 21
exact function descriptions, flagging 3,686 targets. It allows both
clock angles, both standard deviation conventions and an absolute
tolerance just above half a cent or a relative tolerance of one
part per million. It skips unsupported shapes and contracts.
Treat flags as reasons to inspect. The original `tool_math` check
flagged 1,217 targets with 214 also in the arithmetic results.
For combined only, `tool_math_holds combined` unites both sets,
deduplicates positions, and excludes all 4,689 from the next
diagnostic patch. This should leave 132,107 targets. Trial readers
require exact coverage of both evidence sets. The initial math
variant keeps its original semantics.

The blind draw contains 750 distinct target IDs across 749 source
records. Indices 9 and 10 are different turns of one conversation.
Append observations to tool_inspection.tsv in order and run
`tool_inspection` to pin the current prefix without reading the key.
The first 12 yielded four clear, four held and four uncertain.
A reported angle of 165 degrees at 3:30 and a wrong compounded
balance prompted the extended checks. This is diagnostic sampling,
not a representative quality estimate.

## Combined trial readback on December 16

The projected 132,107 count above is now verified. The combined
math-screened-01 patch contains 169,222,541 tokens and 12,681,595
labels. Of 89,659 distinct ordered user histories, repeated histories
generated 42,342 continuation pairs, 118 same-conversation pairs,
758 different-context pairs and one same-target pair under different
prompts. No conflicting identical prompts were found in this check.

The combined rehearsal, consolidation, independent readback,
trial checks, story insertion and story readback all passed.
Under quality/combined/math-screened-01 see
`trial-4b39d41fb06e8782_boxed_52a496111f7b42c3_stories15/checked.json`.
Both scans cleared the final 1,355,707,250-token suffix.
The CPU loader checked 1,387,033 changed draws per epoch.
Epochs contain 366,657,737, 366,657,657 and 366,657,538 draws
after 73,199 exclusions and 95,163 label repairs per epoch.

The combined trial remains unqualified. Run `tool_placeholders`
to replay incomplete deliverable checks against exactly those
132,107 targets. It flags 266 including inspected target 83910956.
There are 86 boundary placeholder flags, 86 truncated data URI
flags, 74 URLs containing ellipses and 38 tile URLs absent from
the corresponding prose reply. These counts overlap. A flag
requires inspection, especially when an answer explicitly explains
that a tool returned incomplete data. No disposition is inferred
for ordinary quoted prose with ellipses. These flags were discovered
after the combined build and are still present in that trial.

## Delivery review on December 16

The 266 flags above have now been reviewed for a separate patch.
The prior three-epoch trial still contains them. Run `tool_deliverables`
for both arbiter Gemmas, then `tool_delivery_patch` and
`tool_delivery_check`. The process reconstructs each affected turn
from selected.jsonl, matches the value hash and links the first prose
answer before the next user message to every dependent target. A pending
call cannot borrow a later turn's answer.

Of 129 distinct replies, 100 received two rejections, 20 split and nine
received two accepts. Of those nine, only two were editorially clear.
One was already downstream of a disputed answer. The surviving example
asks for headlines, all of which are returned without using truncated
links. Across the 266 targets the priority-ordered counts are 210 double
rejections, 37 disagreements, ten incomplete chains, five uncertain,
three editorial holds and one clear. Treat exclusions as precautionary,
not all as proven errors.

The new quality/combined/delivery-screened-01 patch excludes 265 and
retains 131,842 targets, 168,838,718 tokens and 12,656,764 labels.
Both benchmark scans, the loader and separate saved-array comparison
against the math-screened parent passed. See checked.json. This patch
has no training approval. The larger blind review is still in progress.

## Structured results and inspection prefix on December 16

Run `tool_collections` on delivery-screened-01, followed by
`tool_collection_review` and `tool_editorial_patch`. Inspection 22
included a pair using zero when zero was absent from the source list.
The new checks cover 14,003 result occurrences across ten exact
descriptions, including integer matrix multiplication and list
membership. For meeting schedules allow both endpoint conventions.
The checks flagged 434 targets across 159 distinct result prefixes.
Two cases distinguish numeric and textual keys in JSON, and target
74381504 combines two word frequency maps by addition. After those
exceptions, 431 targets remain on hold.

The first 32 editorial judgments include ten clear, twelve held and
ten needing inspection. The patch excludes held and uncertain turns
and subsequent targets from the same source record. Earlier turns
are preserved. This excluded 13 additional targets in editorial-032,
which passed both scans, CPU loader checks and on-disk comparison with
the parent. It has 131,398 targets, 168,289,393 tokens and 12,623,156
labels. The remaining 718 sampled targets require review. Keep these
inspection snapshots separate from the earlier combined trial and
training disabled.

## Literal tool values and second inspection prefix on December 16

The 32-target patch remains historical. Run `tool_literal_checks --extended`
and `tool_literal_review` before `tool_editorial_patch` for the
64-target prefix and later builds. The extended ledger supersedes
literal-01 for these builds. It checks population projections under
both percentage and fractional growth conventions, named namespace
UUIDv3, stub article titles, placeholder links and potentially
sensitive parameters. Store only field names, reasons and positions
in the ledger. Schema review exempts 179 targets where the token
is an asset identifier or pagination value. A field flag alone
does not establish that the credential is real.

The remaining 1,387 precautionary holds comprise 456 projection
flags, 378 credential field flags, 270 news placeholders, 218 UUID
mismatches and 65 other sensitive parameter flags. The first 64
blind judgments are 26 clear, 23 held and 15 uncertain. Seven of the
20 affected retained draws also have literal flags. Index 62 had
correct numeric probabilities but no argument for the requested
number of matching cards. See inspection-064.json.

The editorial-064 patch retains 130,011 targets, 166,222,736 tokens
and 12,485,693 labels. Both scans, loader and readback passed.
The 686 remaining blind targets and final integration are outstanding.

### December 16 blind review through index 99

The inspection-100.json receipt supersedes the earlier inspection coverage
count. The first 64 decisions are unchanged. Of 100 reviewed targets, 39
are clear, 37 held and 24 uncertain. These are mixed sample judgments,
not estimates of retained quality. Index 75 silently duplicates one game
to satisfy a count of five. Index 99 treats placeholder text as PNG data.
The remaining 650 require review. The editorial-064 artifact predates
these additional decisions and remains development only.

### December 16 editorial-125

Supersedes the 100-target progress count. The 125 decisions include 49
clear, 49 held and 27 uncertain, with 625 outstanding. The MalaysiaKini
schema explicitly defines my as Malay, so generic language code checks
would have incorrectly rejected index 110. Index 123 checks translated
English text and claims it checked the original Icelandic.

Run `python -m scripts.dfm16_v12.tool_inspection` to verify every saved
prefix against the current TSV bytes and recomputed packet decisions.
All eight prefixes through inspection-125.json matched.
`python -m scripts.dfm16_v12.tool_editorial_patch` produced 129,992
targets, 166,197,881 tokens and 12,483,957 labels. The loader, both
benchmark scans and subset readback passed. Inspection excluded 32
draws beyond the collection and literal checks, including 19 additional
exclusions since editorial-064. This remains a development patch.

### December 16 editorial-150-stubs01

Supersedes the 125-target progress count. Of 150 blind decisions 58
are clear, 62 held and 30 uncertain. 600 remain. All 129,992 prior
editorial-125 histories had normalized tool calls and tool results.
Index 138 translated file digest as minced meat. Index 148 supplied
web-link placeholders. Use
`python -m scripts.dfm16_v12.tool_editorial_patch --stubs` to include
the new screen. The default retains the historical recipe.

Across 131,842 delivery targets, 5,862 triggered precautionary holds.
Overlapping counts were 5,323 example domains absent from earlier user
messages, 302 numbered link placeholders, 242 short YouTube IDs, 29
PNG signature issues and 13 Icelandic digest mistranslations. The
domain check can hold genuine examples and exempts a domain once the
user mentions it. These are screening counts, not confirmed error rates.
The resulting 124,196 targets have 157,901,768 tokens and 11,854,775
labels. Loader, subset readback and both benchmark scans passed. The
saved exclusion IDs exactly cover the delivery difference and include
every stub flag. Production remains disabled.

### December 16 editorial-200-stubs02

Supersedes the 150-target progress count. The blind inspection now has
76 clear, 82 held and 42 uncertain decisions, leaving 550. Index 169
had a histogram ending below the largest input. Index 186 had dubious
inflation-adjusted balances. The sample includes previously excluded
targets, so these observations do not imply either survived.

Run `python -m scripts.dfm16_v12.tool_editorial_patch --numeric` to
include stubs plus numerical checks. The histogram screen checks explicit
numeric count lists against equal-width bins and allows either interior
endpoint convention. It skips plot filenames. The investment screen
allows beginning through end-of-year contributions and final adjustment
by cumulative inflation. Neither check validates arbitrary output formats.
The 131,842 delivery histories yielded 41 histogram count mismatches,
11 bin-count or total mismatches and no new investment flags.

All prior exclusions were preserved. The saved 124,130 targets contain
157,819,249 tokens and 11,848,424 labels. Both scans, loader and readback
passed. The delivery difference matches the 7,712 stored exclusions.
This candidate remains development only.

### December 16 editorial-240-stubs03

Supersedes the 200-target progress count. Of 240 decisions, 89 are
clear, 95 held and 56 uncertain. 510 remain. Index 214 inflated light
travel times by three orders of magnitude. Index 239 presented text
placeholders as JPEG data.

Run `python -m scripts.dfm16_v12.tool_editorial_patch --units` for the
cumulative checks. The new screen flags grossly inconsistent implied
resistivity for copper or aluminum, explicitly labeled seconds for
light travel at default speed differing by more than 1% and one second,
and angle-bracket base64 placeholders. The delivery sample yielded
141 resistance, five light travel and 47 placeholder flags. These
precautionary flags overlap. Unitless light times remain unchecked.

The patch retains 123,922 targets, 157,523,844 tokens and 11,829,031
labels. Loader, subset readback and both scans passed. The 7,920
exclusions exactly cover the delivery difference and preserve all
previous holds. The patch remains development only.

### December 16 editorial-300-stubs04

Supersedes the 240-target progress count. The first 300 inspections
include 109 clear, 122 held and 69 uncertain decisions. 450 remain.
Index 263 repeated square-foot figures as square metres. Index 253
passed numbered base64string placeholders as images.

Use `python -m scripts.dfm16_v12.tool_editorial_patch --screen-version 4`.
This retains previous screens and adds flags for 11 unchanged areas,
37 numbered images, 2,427 paired generic team labels and 1,403 paired
media labels in the delivery histories. These overlapping precautionary
flags can include deliberate mock data. Team and media labels appearing
in prior user text are exempt. Area matching is limited to the same turn.
The new rules exclude 3,731 previously retained draws and the extended
blind inspection excludes another 20.

Loader, both scans and subset readback passed for 120,171 targets with
152,671,471 tokens and 11,482,326 labels. The 11,671 exclusions exactly
cover the delivery difference and preserve prior holds. The build remains
development only.

### December 16 editorial-350-stubs05

Supersedes the 300-target progress count. Blind inspection reached
350 targets with 123 clear, 143 held and 84 uncertain. 400 remain.
Index 316 reported a t statistic of -0.7953 versus -0.624 recomputed.
Index 334 reported a circle area of 206.07 versus 206.12.

Run `python -m scripts.dfm16_v12.tool_editorial_patch --screen-version 5`.
Cumulative checks now include simple linear regression with intercept,
two-sided independent t-tests allowing pooled or Welch estimates, and
circle area. Results without recognized numerical fields remain unchecked.
Across the delivery patch, 149 targets had regression discrepancies and
137 had t-test discrepancies. No new circle flags appeared. The new
screen excluded 264 previously retained targets and inspection excluded
another 22. These are precautionary holds.

Both scans, loader and readback passed for 119,885 targets, 152,276,565
tokens and 11,456,509 labels. All prior exclusions remain and the 11,957
excluded IDs match the delivery difference. Development only.

## December 16, first 400 tool inspections

The 400 pinned decisions include 137 clear, 162 hold and 101 inspect.
Run `python -m scripts.dfm16_v12.tool_editorial_patch --screen-version 6`.
The additional checks compare exact reserved hosts against prior user
input, flag numbered image_url filenames and compare electric field
magnitudes in SI units within 1% for recognized results. They flagged
6,222, 13 and 44 targets respectively, including overlaps with prior
screens. A newly returned subdomain may be intentional, so treat these
as precautionary holds. Of the prior 119,885 targets, 929 were held by
the new checks and 19 more by inspection. Verified no reintroductions
and exact agreement with 12,905 excluded delivery IDs. Both benchmark
scans, readback and loader passed for 118,937 targets, 150,906,720
tokens and 11,360,065 labels. Development only.

Both Gemma models returned HTTP 200 and the requested short completion
via the configured arbiter after restart. Its model listing still omits
context lengths. The 131,072 setting for 31B is operator reported.

## December 16, editorial trial replay

Use `combined --editorial editorial-400-stubs06` with `rehearse`,
`tool_continuity`, `consolidate`, `trial_readback`, `trial_check`,
`story_trial` and `story_trial_check`. For consolidate and both trial
checks before story insertion add `4b39d41fb06e8782 --boxed 52a496111f7b42c3`.
The variant is pinned by checked.json in editorial_inputs.py. It replays
the parent delivery verification, reconciles the first 400 notes against
blind packets, reconstructs all exclusion reasons including inherited
history and compares every retained span. Subsequent inspection notes
do not modify this snapshot. Use a fresh identity for further revisions.

Continuity verified 118,937 prompt and answer spans across 81,249 user
histories. Of the pairs, 37,586 were continuations, 677 had different
contexts, 100 were from the same conversation and one shared a target
across contexts. No identical prompt collisions. This is a CPU trial
only with 350 inspections outstanding at the pinned cutoff.

See [subsequent editorial checks](dfm16-v12-editorial.md) for additional
findings after the 400-conversation trial cutoff.
