---
type: Runbook
title: DFM16 v12 editorial checks
description: Verify reviewed tool histories and their integration with bilingual story supervision.
tags: [dfm16, data-quality, multilingual]
status: draft
last_updated: 2026-12-16
confidence: high
---
# DFM16 v12 editorial checks

Continue from [integration trials](dfm16-v12-integration.md).
Commands use `python -m scripts.dfm16_v12.MODULE`. Keep all trials
training disabled.

## December 16, 450 inspections

The 450 pinned notes include 152 clear, 180 held and 118 uncertain.
Packets 421 and 432 give incompatible publication dates for the same
media ID despite each accurately quoting its own tool response. Keep
both under inspection. The earlier 400-note trial remains frozen.

Screen version 7 found 118 targets where an integer claimed as the
majority appears at most half the time and 11 invalid word ladders.
The checks skip unrecognized output shapes and do not test dictionary
membership. Version 8 adds HSV checks for six-digit RGB codes when
the returned saturation or value exceeds one. It allows one degree
of circular hue error and one percentage point of rounding. It ignores
hue for grey and skips ambiguous normalized results.

Run `tool_editorial_patch --screen-version 8` with the first 450 notes
to reproduce `editorial-450-stubs08`. With a longer TSV the command
creates a fresh snapshot. To verify the saved snapshot independently
use `tool_continuity combined --editorial editorial-450-stubs08`.
The HSV check flagged 54 targets. Against the 400-note snapshot, the
new screens excluded 177 additional targets and the notes another 18.
All 13,100 excluded IDs exactly matched the delivery difference.
Both benchmark scans, loader, parent replay and continuity passed for
118,742 targets with 150,688,182 tokens and 11,345,094 labels. There
were 81,133 user histories and no identical prompt collisions. This
snapshot is separate from the earlier three-epoch trial.

## December 16, 500 inspections

The 500-note snapshot includes 164 clear, 202 hold and 134 inspect.
Use `tool_editorial_patch --screen-version 9` at that cutoff, then
`tool_continuity combined --editorial editorial-500-stubs09`.
Across the delivery patch, 542 targets contain multiple numbered or
lettered entities such as hospitals or players absent from user text.
43 contain truncated PNG or JPEG data. These are precautionary flags.
The additional clock check yielded no new flags. The previous arithmetic
screen already excluded packet 452 before the delivery stage.

Compared with the 450-note snapshot, the checks excluded 352 targets
and inspection another 18. Verified all 13,470 excluded IDs match the
delivery difference. Both benchmark scans, loader and independent
continuity checks passed for 118,372 targets with 150,184,890 tokens,
11,309,233 labels and 80,904 user histories. No identical prompt collisions.

The earlier 400-note rehearsal finished with 1,278,567 edited draws
checked by the CPU loader in each epoch. Consolidation follows separately.

## December 16, 525 inspections

With the first 525 notes, `tool_editorial_patch --screen-version 10`
produced `editorial-525-stubs10`. Recheck with `tool_continuity combined
--editorial editorial-525-stubs10`. The draw contained 172 clear, 213
held and 140 uncertain cases. Across the delivery patch, 227 targets
had chi-square statistic and p-value pairs inconsistent with both
corrected and uncorrected Pearson tests. Degenerate and unrecognized
tables are skipped. Another check flagged 24 targets with SVG tags
containing no child elements. The checks removed 230 previously retained
targets and the inspection removed nine more.

Verified exact exclusion of 13,709 IDs, no reintroductions, zero benchmark
overlap and successful CPU loader and continuity checks on 118,133 targets,
149,854,097 tokens and 11,285,864 labels. There are 80,764 user histories
and no identical prompt collisions. Later notes remain separate.

## December 16, 600 inspections

The 600-note snapshot contains 186 clear, 248 held and 166 uncertain
histories. Run `tool_editorial_patch --screen-version 11` at that prefix
and `tool_continuity combined --editorial editorial-600-stubs11`.
Checks for affine integrals removed 45 previously retained targets.
The profit check found no additional errors in recognized formats.
Inspection removed another 27. Verified exactly 13,781 excluded IDs
and no reintroductions. Both benchmark scans, CPU loading and source
replay passed for 118,061 targets, 149,758,722 tokens and 11,279,169
labels across 80,727 user histories with no identical prompt collisions.

The earlier 400-note trial passed consolidated readback and checks on
1,373,730 changed draws per epoch before adding the 133 story draws.
It remains a development rehearsal. Screen 12 adds an alternate chi-square
key and checks equilibrium indices with either indexing convention.
The standalone screen flags 11,902 targets in total across all rules.

## December 16, 678 inspections

The 678 notes include 287 held, 202 clear and 189 uncertain.
Of indices 600–674, the previous 600-note snapshot retained 47,
of which 15 were held, 19 uncertain and only 13 clear. This diagnostic
subset is not a population estimate. Keep the recovered pool disabled.

Rerunning screen 12 initially failed immutable comparison because
in-memory issue pairs were tuples and serialized pairs were lists.
Normalizing before writing reproduced all 11,902 findings with zero
changes. A regression test runs the same screen twice.
At 678 notes, `tool_editorial_patch --screen-version 12` yielded
`editorial-678-stubs12` with 118,016 targets, 149,702,512 tokens
and 11,273,626 labels. Both benchmark scans and CPU loader passed.
Verified 13,826 exact exclusions, 12 additional removals by screen
and 33 more by review with no reintroductions.
Source replay and continuity passed for 80,706 unique requests via
`tool_continuity combined --editorial editorial-678-stubs12`.

## December 16, complete blind inspection and recovery decision

All 750 notes are frozen in `inspection-750.json` before joining to
the selection key. Run `tool_editorial_patch --screen-version 12`,
`tool_continuity combined --editorial editorial-750-stubs12`, then
`tool_calibration`. The 117,988-target development patch has 149,667,482
tokens, 11,270,589 labels, 80,695 distinct user histories and 13,854
verified exclusions with no reintroductions. CPU loader, source replay
and both benchmark scans passed. This does **not** qualify bulk recovery.

| Subset | Clear | Hold | Uncertain |
| --- | ---: | ---: | ---: |
| Blind sample | 219 | 318 | 213 |
| Argument screen accepted | 173 | 180 | 147 |
| Argument screen held | 46 | 138 | 66 |
| Automatic survivors before individual inspection exclusions | 171 | 106 | 143 |
| Both Gemmas accepted | 165 | 234 | 175 |
| No direct quality votes | 48 | 67 | 35 |

The draw fixes 100 accepted and 50 held per stratum. These counts
overlap and are not estimates of population rates. Notes assess full
visible histories, so a held packet can include an accurate latest
target preceded by false or unnatural context. Several screens were
developed using this draw. The comparison is diagnostic only.
`inspection-calibration-01.json` records the strata, model votes and
dispositions. Pair order is 26B then 31B.

Use `reviewed_tools` to intersect clear target IDs with the entire
screened parent. This excludes every unreviewed recovery, including
earlier turns in clear conversations unless independently selected.
The resulting `reviewed-tools-01` has 171 targets, 163,973 tokens
and 14,774 labels. Both scans and loader passed. It supersedes the
larger candidates for development integration. The 400-note rehearsal
finished all three story-inclusive checks on 1,373,863 edited draws per
epoch and is historical only.

For the new dry run use `tool_continuity`, `rehearse`, `consolidate`,
`trial_readback`, `trial_check`, `story_trial` and `story_trial_check`
in that order. Each takes `combined --editorial reviewed-tools-01`.
For consolidation and the two trial checks immediately following it,
insert `4b39d41fb06e8782 --boxed 52a496111f7b42c3` after `combined`.
Keep training disabled.

The reviewed-only patch passed source replay with 169 unique requests
and two continuations. Its 85 call and 86 answer targets include nine
Dolci and 162 Icelandic examples. The recovery ledger removes exactly
171 of the v11 holds and leaves 931,778 held. It is separate from the
inherited sample exclusions and label repair ledger.

## Local qualification procedure

`qualification.verify_epochs` checks the final trial manifest, loader
receipts, source inventory and every packing endpoint. The actual
V1Dataset constructor must reject the training-disabled metadata.
A dry run on the historical 400-note trial passed with cumulative
update endpoints 578124, 1156237 and 1734345. Do not use these numbers
for the reviewed-only candidate.

After the reviewed-only story trial has a checked receipt, run
`seal` followed by `seal --replay`. These commands are specific
to the reviewed-only selection. They verify the v11 tool partition
and the four suffix segments, including the label overlay and freshly
rendered story messages. The planned local view at
`data/dfm16/quality-revision/sampled_dfm16_v12` links to the frozen
trial files, with separate metadata and a qualification receipt.
Keep backing paths available. No training or distribution is authorized.

## Replay and final inspection on December 16

The release entry point is `seal`. An earlier implementation briefly
reused the name of the assignment command. The restored `finish` is
reserved for the [bounded assignment campaign](dfm16-v11.md). It
locks the saved journal and rebuilds into temporary storage. It
reproduced all eight frozen artifacts byte for byte, including 38,717
staged targets, zero matches against 8,788,332 retained draws, 2,783
history holds and 35,934 provisional candidates. These counts describe
the bounded audit and do not increase the reviewed recovery count.

Run `story_final` to match all 15 retained replacement texts to the
additional editorial notes in `scripts/dfm16_v12/story_final.tsv`.
The inspected revision chains contain seven English and three Danish
two-edit examples, five Danish three-edit examples and one English
four-edit example. An explicit restoration within en-151 is the only
duplicate response. None of the 23 tracked character names recurs
across conversations. Reviewing the 166 capitalized terms flagged
relative to screen 09 found no additional repeated named character.
This does not rule out recurring unnamed roles or similar plots.

The reviewed-only rehearsal checked 1,159,801 suffix draws per epoch.
The consolidated trial before adding stories passed both benchmark
scans over 1,186,618,811 suffix tokens. Its row counts and total
and supervised tokens reconcile against the v11 receipt.

After `seal --replay`, run `final_readback`, `manifest`, then
`manifest --verify`. The first reconstructs all draw fields directly
from the v11 arrays, using the original v6 keys for restored calls
and answers and regenerating story positions and permutations.
It also checks the DaLA positions and payloads. The checksum inventory
includes the final view, evidence, scripts, tests and v11 manifest.
Physical base tokens are covered by the separate block verification.
Use the verifier for existing manifests. Creation refuses to replace
an existing file.

## Local CPU qualification on December 16

The [v12 receipt](../../data/dfm16/quality-revision/sampled_dfm16_v12/validated.json)
supersedes the preliminary trial figures above and v11 as the local
CPU-qualified candidate. Both training and distribution are disabled.
All 28 links resolved. Preserve the trial and v6 backing files. The
metadata length is the rounded epoch mean of 150,875,677,716 tokens.

| Epoch | Draws | Total tokens | Supervised tokens | Cumulative updates |
| --- | ---: | ---: | ---: | ---: |
| 0 | 366,525,801 | 150,876,050,135 | 64,069,384,448 | 577,539 |
| 1 | 366,525,721 | 150,875,338,726 | 64,068,352,381 | 1,155,073 |
| 2 | 366,525,602 | 150,875,644,287 | 64,069,304,448 | 1,732,604 |

The final suffix of 1,186,648,682 tokens passed both overlap scans.
The CPU loader checked 1,255,097 changed draws per epoch with the final
tail retained. The exclusion replay reproduced 4b39d41fb06e8782 after
184 inspections with zero pending. Per epoch the sample drops 73,199
draws, repairs 95,163 labels, recovers 171 tool targets and adds 133
SimpleStories targets. The latter cover 53 Danish and 41 English
conversations. They remain a small editorial selection. No model
quality improvement has been established.

The [independent readback](../../data/dfm16/quality-revision/v12/quality/combined/reviewed-tools-01/final-readback.json)
reconciled all 1,099,577,124 draws including 3,141 DaLA insertion
records per epoch. Replaying the seal reproduced receipt SHA-256
`f19988106bc18bbbc2a4634e4434fbc8277317c9021eeb4ef2bd058d29f11c8d`.
The [checksum inventory](../../data/dfm16/quality-revision/v12/SHA256SUMS)
passed verification for 1,191 entries with SHA-256
`b671596bb90368b1e4812234c81e589ef5b6e7a2b76dd139e9cc110a0343d7fc`.
Run `python -m pytest -q tests/test_dfm16_v{6,7,8,9,10,11}.py tests/test_dfm16_v12*.py`
in Bash. The suite passed 227 tests with two SWIG deprecation warnings.
