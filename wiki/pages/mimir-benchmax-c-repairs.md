---
type: Plan
title: Mimir BenchMax C repairs
description: Source checks and manual repairs for remaining production tasks after the December 18 verification pass.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-18
confidence: high
---

# Mimir BenchMax C repairs

This continues the [verification record](mimir-benchmax-c-verification.md) under the [Set C plan](mimir-benchmax-c.md). Working files are in `logs/analysis/mimir-benchmax-a-v1/set-c/`. Manual decisions qualify rows for the next screening round. Only count rows from a replayed manifest.

## December 18

All 389 Norwegian NCC source reviews completed in nor203/news207-votes.data. Every raw article received at least one rejection. Existing adaptations have separate receipts. Never promote the originals through the adaptation route.

For standard ARC, science219.py through science221.py finished rows 259–317 of qasc-pending42.txt. Of those 59, 13 passed. Holds include missing physical conditions, equivalent distractors and explanations inconsistent with the key. arc222.tsv rewrites 12 rejected problems. arc222.py verifies original rejection digests and applies the same length, option and held-span checks as arc191.py. Each Gemma model solves independently with opposite answer order. Both must also approve the question and rationale before qasc_gate27.py can place it in an open slot. The next 461 candidates are frozen in qasc-pending221.txt. Use science223.decide for this file, since science42.decide reads the earlier batch.

The 12 rewritten ARC questions produced nine dual approvals. Pressure, orbital period and pulley questions failed blind extraction. Projection replay found all nine in 144 distinct assigned slots. science223.py also retained five of the first 12 pending candidates.

December 18 snapshot d317011e154c verified 441,932 provisional rows, 160 added and 30 removed. verify226.py found all nine earlier Norwegian replacements in that manifest. The later nor213 item and 25 approved Faroese translations were absent from the input screen. science224.py, science226.py and science227.py retained ten of 50 inspected ARC questions. Seven of the ten arc225.tsv rewrites passed both blind solves and both editorial checks. freeze229.py pinned five additional MMLU rows and mmlu229.py retained four after replay.

## ARC placement stability

December 18 arc228check.py found that 26 removals were unflagged ARC rows still eligible but assigned different slots after new reviews arrived. Superseded the order-dependent assignment in qasc_gate27.py. arc228pin.py preserves the 117 original assignments from d317011e154c and assigns 44 more eligible rows to remaining slots. arc228.py checks the pinned digest, slot uniqueness and availability. source_slots.py publishes subsequent assignments under a file lock with atomic replacement. Proof replay still requires all underlying eligibility checks, exact prompt, source, answer, group and slot. verify228.py confirmed that reversing the order yielded the same assignments and recovered all 26 in proof replay. The archived manifest stays unchanged. Count recoveries only after a new manifest passes.

## Symbolic arithmetic on December 18

Round 25 screened 465,580 candidate rows at 06:41 CET. All ten Norwegian QA replacements and all 25 approved school translations from waves 212, 214 and 216 were present without lexical flags. They still require the global manifest checks.

symbol230.py groups unresolved symbolic and math-local rows by source family using the latest verified manifest. Restrict the row join to those files because synthetic-main offsets are not source slots. wage230.py rewrites 12 overtime questions from family 9 in four languages, making the regular and extra hours explicit. coin231.py rewrites 11 unresolved questions from family 59. Earlier edits treated the ambiguous two-hour quantity as a total. The original source solutions explicitly count the same number in hour two and hour three. The new questions specify that quantity per hour and preserve the original answer. Slot 1463 is untouched.

The 48 wage and 44 coin drafts passed pinned replay, arithmetic, lexical and applicable Divvun checks. wage_review230.py and coin_review231.py require both Gemma models to derive matching expressions independently and approve the wording and arithmetic. The publication scripts wait for all receipts, replay the drafts and bind the result to the votes digest. symbolic_fix_gate41.py and symbolic_gate40.py use only approved rows with a qualifying English parent. Do not mix earlier translations carrying a different answer with the new English problem.

## Coverage planning, 2026-12-18

At the hybrid configuration of 64 prompts and eight completions per prompt, 500,354 slots need 7,819 GRPO batches for one shuffled pass, including a final pair. Run A sampled with replacement, so reusing its sampler would not ensure coverage. Count any SFT steps separately. This estimate assumes all modes have usable rewards.

The team232 bank makes game and practice times explicitly disjoint for 12 symbolic parents across four languages. Require both teacher checks, expression replay and an approved English parent before admitting replacements.

Science233 and science234 reviewed entries 63–85 of qasc-pending221.txt. Ten passed manual inspection for subsequent assignment and screening. The other thirteen include an ambiguous wildfire runoff question and unsupported extrapolation of paint drying time. The wage230 bank retained 25 of 48 before global screening, including only one Faroese question. Several blind solutions omitted base pay for overtime. wage235 restates the hourly amount for overtime on the eight remaining Faroese slots with accepted English parents. All eight rewrites passed Divvun and require fresh independent solves and editorial checks.

## Three symbolic families revisited, 2026-12-18

Superseding the provisional d317011e154c counts for these families, math_gate236 removes all originals at slots congruent to 59, 68 and 166 modulo 176 before adding only independently verified replacements. Seven previously counted rows were affected, four English, two Swedish and one Danish. English tree slots 166 and 1750 described 600 m and 100 m trees growing 10% annually. The 800 m example was already outside that manifest. Aquarium slots 68 and 948 relied on a cat toppling a huge tank.

The math236 bank preserves numeric keys across 34 source slots and four languages. It specifies a three-day average for sit-ups, replaces the cat with controlled drainage of a rectangular tank in metric units and measures saplings in millimetres. All 34 Faroese drafts cleared Divvun. verify236.py tests that no superseded proof survives and every replacement points to the right English question. The wage235 revision retained four of eight and coin231 retained 37 of 44 before global checks.

## MMLU-Pro refresh, 2026-12-18

pro_replay237.py reconstructed the option-count and longest-answer checks against the pinned production distribution. pro_review237.py sent 126 questions to both editors, including 106 from the primary stream absent from proof181 and 20 supplementary candidates. Reserve occupied slots 4898 and 5041 and exclude 5078, 994 and 3761 with earlier review history. pro_manual237.py gives existing rows their original file and ordinal, while source_slots only inserts new supplementary rows. audit237 through audit239 accepted nine of the first eighteen dual approvals. verify237.py confirmed five already matched screened rows with no flags. Four require the next screen. These counts precede the global comparison.

## ARC reservation and math audit, 2026-12-18

The first 8cac4fbe verification stopped at arc228.assign. Four later synthetic-main ARC drafts occupied reserved slots 3, 969, 1051 and 1109. The original pin logic alone was insufficient. qasc_gate27 now ignores provisional synthetic claims at reserved slots, source_slots protects those slots when resolving ARC school overlaps, and screen.py already skips synthetic rows at filled slots. verify244.py checked the exact mapping for all 161 historical pins and unique placement of another ten candidates. coverage244.sh resumed at confidence_now on the existing completed semantic comparison, followed by full cycles.

audit243.py independently computed twelve new quantitative MMLU keys, including enumeration of labeled spanning trees and exact sampling probabilities. quant_gate243 requires dual blind answers and editor votes, yields to earlier assignments and checks the matched production profile again. audit240 through audit242 bring the manual MMLU-Pro tally for pro237 to 16 accepted of 39 inspected, before overlap and placement checks.

## Verification recovery, 2026-12-18

Snapshot 8cac4fbed601 yielded 442,212 provisional rows across 445 tasks and 446 cells, with 262 cells full. delta246.py measured 294 additions and 14 removals against d317, including 70 ARC additions and 25 Faroese symbolic additions. The ARC proof comparison recovered all 26 earlier losses. audit245 completed the 85 dual approvals in pro237, retaining 32. verify245 found 24 with matching screened evidence and eight awaiting screening. Twelve of the 32 appear in this manifest.

lost246.py found four MMLU rows displaced by newer synthetic-main drafts. The MMLU ledger reserves those positions but the main screen omits synthetic-main MMLU drafts. mmlu246.py replays frozen vetted cohorts for these conflicts, retaining existing exclusions, supersessions and stem checks. It found 21 recoverable candidates including all four recent losses. The screen gives earlier source assignments priority and the recovered rows must still pass full verification.

## Quantitative MMLU follow-up, 2026-12-18

Of the twelve quant243 items, one cleared both teachers, seven failed editorial review after matching blind answers, three had a blind disagreement and one had a missing answer. Binary votes do not identify specific editorial defects. The quant247 follow-up uses fuller derivations and includes programming, machine learning, statistics and algebra. audit247.py reproduced the assigned questions and computed all eleven keys independently. quant_gate247 retains the same two blind solves, two editor approvals, subject and answer matching and profile checks. check247.py compares screened MMLU positions to 8cac4fbe to identify restored candidates before semantic verification.

Round 26 screened all 21 mmlu246 restorations, the one quant243 approval and all 32 pro237 manual approvals with no lexical flags. check247.log records the comparison. Semantic and manifest checks are still required.

## Math and MMLU follow-up, 2026-12-18

Of eleven quant247 questions, seven cleared both blind solves and both editorial checks, two had conflicting answers, one had an incomplete solve and one failed editorial review. check249.py found seven distinct profile-compatible placements with no conflict against the ten retained mmlu233 candidates. The latter cohort passed pinned replay after eight manual holds among 18 new rows.

math248 supersedes the nine previously counted rows from sunflower family 193 at slots 1054, 1230 and 1582 across English, Danish and Swedish. Their stated heights were 975, 671 and 962 inches. Use young plants measured in millimetres. Replace eight uncorrected bear weight prompts from family 61 with four shipments of vegetables. Four previously edited slots stay separate. All 76 drafts including 19 Faroese versions passed replay and applicable Divvun checks. verify248.py confirmed that the old proofs were removed.

For the four shipments only, equiv249.py checks two exact symbolic forms for the last load. Subtract the first two loads, then either halve the remainder or subtract half of it. Explicit multiplication by one in the first fraction is allowed. Tests reject a bare one-fifth shortcut, a coincidentally correct subtraction and the numeric answer alone. Only pairs with two valid recorded expressions and no previous editorial vote may enter this supplementary review. follow249.sh waits for the main review and requires the complete pinned input before sending these pairs to both editors.

## Danish and Faroese repairs, 2026-12-18

translation250.py covers entries 25–37 in the frozen short189 ordering. Three Danish translations passed manual review unchanged. All ten revisions passed the independent chrF++ floor, language, number and duplicate checks followed by both editors. verify250.py checked their integration and replayed the 69 parent-linked math236 replacements, including 22 English, 17 Danish, 15 Swedish and 15 Faroese questions. Global screening still applies.

school251.py selected missing Faroese translations against English parents from 8cac4fbe. Ten lottery and ten store questions passed Divvun and expression checks and entered dual review. Keep all eleven mango questions on hold. The installed full checker flagged mangotrø and the descriptive wording with mangofruktum. Tests of mango, mangó and compounds with either spelling also returned typo findings. No spelling exemption was added.

## Round 26 and language repairs, 2026-12-18

delta257.py verified 442,415 provisional rows in snapshot 745e46144b19, with 213 additions and ten removals. All four recent MMLU recoveries and all 32 approved pro237 rows appear. There are 445 tasks, 446 task and mode combinations and 261 complete combinations. The nine excluded sunflower rows account for all symbolic removals.

school251 retained one of 20 Faroese translations. school252 rewrote the remaining nineteen, spelling out currency names, making deductions explicit and clarifying craft store departments. Both teachers accepted seventeen. verify256.py confirmed their presence in the translation iterator and all 57 retained English Winogrande prompts from the first 128 manual decisions in pending253.txt.

The exact alternative-expression check admitted 23 shipment drafts to review, twenty received both votes and nineteen had approved parents. Seven old translations from symbolic_fix_extra.py lacked an approved English parent and conflicted with the rewritten shipment slots. symbolic_fix_gate41 removes those orphaned translations before merging and asserts family, source and absence of the old English parent. All 46 resulting math248 prompts matched the pinned screening evidence. flower257 tests nine new Faroese translations of the revised English sunflower parents with both teachers after Divvun checks.

## Winogrande continuation, 2026-12-18

audit253 through audit260 completed manual decisions on 285 dual-approved English prompts. Retain 125, yielding 508 total across the four reviewed English cohorts. verify262.py confirmed the next 513 candidates from wino261.py have distinct replacement targets outside those retained. wino_review261.py requires blind solutions under opposite orders and two editorial approvals before manual review. audit262 and audit263 separately retained 20 of 54 multilingual candidates, including four Swedish, two Spanish and two Dutch. Reject gender giveaways such as Swedish full versus fullt and Spanish el before horno versus parrilla. Two Catalan candidates used the Spanish label Opciones and were held.

check263.py found all 18 school251/252 approvals, 46 math248, 69 math236 and ten edited Danish translations without lexical flags in round 27. All 20 newly reviewed multilingual Winogrande prompts were present. The screen captured 57 of the 125 English replacements before the other 68 were marked. Verify those in the next cycle. No flower257 revision cleared both teachers.

### Language checks on 2026-12-18

The 745e46144b19 provisional manifest contains 442,415 rows across 446 cells, equivalent to 6,913 global updates with a shuffled single pass at 64 prompts per update. It predates the following holds.

Generated Winogrande prompts sometimes interpreted is as Finnish and uk as UK English. Both editors missed this. Future wino.py launches name the languages explicitly. holds269.issue quarantines the affected generated groups and two Serbian source prompts with wording problems. Serbian Latin can trigger Croatian detector labels, so inspect the text before excluding it. verify269.py found six Icelandic and four Ukrainian replacements passing the gates out of 25 and 13 manually authored drafts respectively. They still require the next combined screen.

The completed wino268 review supersedes the interim Ukrainian figure above. Six of 13 cleared both teachers and the source similarity filter. audit270 and audit272 retained seven of 25 original Finnish, Slovak, Slovenian, Hungarian and Lithuanian items. Finnish answers sometimes repeated case suffixes attached to the blank. Hungarian drafts included invented words and articles that disagreed with the correct option. The assistant rewrote six Finnish and three Hungarian prompts. verify272.py confirmed 5/6 Finnish and 3/3 Hungarian passed the model and source gates with matching original labels, groups, offsets and task templates. screen.py and confidence_now.py now include these banks. Combined overlap and manifest verification remain pending. coverage270.sh queues rounds 29–31 behind the current audit using coverage54.lock.

### MMLU-Pro review on 2026-12-18

pro_replay274.py rebuilt the evidence for 786 additional-bank items including previous waves. pro_review274.py pinned the evidence and queued 102 candidates for two independent editor decisions. check274.py found no exact stem matches in the screened inventory, but five slot conflicts at 4803, 4835, 3945, 1775 and 5144. pro_manual274.py prevents their selection. The first 14 double approvals yielded six retained after manual review in audit274 through audit276. One physics question put a moving sound source both through the sensor and 15 m away at closest approach, then ignored propagation delay. Retain the manual check even with two positive editor votes. source_slots.py and pro_gate181.py now replay selected rows and check their provenance before inclusion. The first replay verified 861 existing MMLU-Pro proofs against the live screen alone. This is not a combined manifest count.

Round 27 (5512b6205ac7) verified 442,764 provisional rows, 351 additions and two removals from 745e46144b19. The 57,590 gaps consist of 34,106 missing slots, 807 placeholders, 9,802 flagged rows, 1,182 held-out neighbors, 2,557 internal neighbors and 9,136 pending proofs. These are mutually exclusive first failures.

audit274 through audit285 finished the 102-item MMLU-Pro review. Both editors accepted 55 and manual review retained 25. audit285.py verifies all double approvals have decisions. mmlu273.py separately retained 11 of 16 new MMLU rows after replaying generation, subject, label, blind answer, editor and slot checks. All 11 were absent from the previous screen. Recheck both cohorts against the next snapshot before counting additions.

### Equal shares and weekly increments on 2026-12-18

math286.py replaces ten unfilled English parents in families 62 and 118 and authors their Danish, Swedish and Faroese equivalents. Values and exact arithmetic are replayed against symbolic.jsonl. Envelope allocations explicitly divide the remainder equally. Reading a fixed number of pages each evening replaces juggling up to 102 objects. The first Swedish envelope wording had an incorrect definite plural. joint286.py excludes all five originals even if both teachers approve. math287.py uses kuverten and three of five passed independent expressions and both editorial checks. Only admit translations with a matching approved English parent. verify288.sh waits on the actual publishers and tests proof references, screened identity and altered-prompt rejection. Check verify288.log and a subsequent combined scan before counting rows.

### Danish translation and arithmetic follow-up on 2026-12-18

translation289.py reviewed positions 38–47 of short189.txt. Retain one unchanged and nine edited references. check289.py rechecked the source digits, Danish language, distinct reference and independent chrF++ floor. Both editors accepted all nine revised references. verify289.py confirmed their inclusion in translation_gate91.approved(). The previous short-reference total of 37 is now 47 with 11 unchanged and 36 edited.

Several envelope problems failed editorial review despite matching arithmetic. math290.py provides 20 pencil-and-box alternatives preserving the five sets of quantities. joint286.py gives any approved envelope parent priority across all languages for that slot. verify290.sh checks shared English text and group identity after the publishers exit. Do not mix the two contexts.

check291.py found all 11 mmlu273, 25 pro274 (16 existing and nine new) and 20 Winogrande language repairs in round 28 with no lexical flags. The nine newly revised Danish references missed the round 28 snapshot. Recheck them after round 29. Semantic verification remains separate.

### Science and math verification on 2026-12-18

science292, science294 and science296 reviewed rows 86–129 of qasc-pending221.txt. Retained nine of 44. Reject questions that assume separate oil layers without immiscibility, or an earlier prey peak from unspecified differences in timing. arc293.tsv replaces 12 rejected drafts with new questions. Six passed both blind solves under reversed option order and both editorial checks, four failed editing and two failed solving. verify295.py confirmed 186 unique placements including all six and preservation of existing ARC pins. The combined scan is still required.

verify290.log confirms 25 math replacements with approved English parents and correct group references. Reading accounts for 19, pencils for six and envelopes for zero. Across languages this gives seven English, seven Danish, six Swedish and five Faroese. This supersedes the interim envelope counts for purposes of selection. The three corrected Swedish envelope approvals had no approved English parent.

### English Winogrande continuation on 2026-12-18

audit297–300 reviewed 145 dual-approved wino261 candidates against frozen prompt lists. Retain 65 (37 standard, 28 dfm). verify300.py confirmed all 508 previous targets remained assigned, all 573 selections had distinct source lines and task slots, and none reused the 1,762 multilingual parents observed at verification. These additions still await combined screening.

pool301.py found that all 2,630 source lines pinned for English review remained eligible in the old multilingual generator. wino.py now reserves them on future launches, leaving 10,932 unused multilingual candidates at the first check. The already running worker still has its original queue. Continue checking live parent IDs in wino_gate261.candidates and verify300.py before counting approvals.

### Faroese arithmetic translations on 2026-12-18

fo302.json records the filtered English parent pool. school303 and school304 cover 44 distinct Faroese gaps in 5512b6205ac7. verify305.py checked that the English parent was verified, the corresponding Faroese slot empty and the placement unique. Two textbook questions required alternate expressions to reproduce the original arithmetic structure. school_gate64.py verifies exact value, expression shape, prompt, source parent, Divvun and teacher identities. school306 and school307 revise only previously rejected translations, clarifying who pays each bill and the order of school purchases. verify308.py checks the final dual approvals against the original manifest and the translation ledger. New reviews do not count as manifest inclusions.

verify308.py confirmed 42 unique Faroese approvals from 44 open slots. Of the initial 44, 23 passed. Revised insurance questions recovered nine and revised textbook questions recovered ten. All 42 have matching English parents, placements and proof references. These translations are pending the next combined screen.

The second stable report for 5512b6205ac7 supersedes the first count of 442,764 with 442,768. Round 28 (47879ddf68e1) verifies 442,835 provisional entries, 69 added and two removed relative to that second report. Remaining gap 57,519.

### Additional Faroese families on 2026-12-18

verify312.py replayed 55 translations across school309, school310 and school311 against 47879ddf68e1. Both teachers accepted eight apple problems, eight bead problems, seven crayon problems and two lawn mowing problems. Use litkrit for crayons in these examples. The nine gecko translations passed spelling after revision but did not obtain dual approval. Six muffin translations remained flagged by Divvun and were excluded before review. school313 checks alternative wording for nine ticket discounts and seven mowing questions, limited to previously rejected slots.

verify314.py confirmed eight additional ticket approvals and no further mowing approvals. The resulting 33 translations use distinct open slots with verified parents and have matching proof references. They were prepared after the round 29 screen began.

### AGIEval and MMLU review on 2026-12-18

check315.py found nine Danish revisions, 42 Faroese translations, six ARC items, 25 symbolic rewrites and 65 English Winogrande replacements without lexical flags in round 29. Semantic verification is separate.

agi316, agi318 and agi322 finished the remaining 58 manual decisions for agi120. Retained 12 math items unchanged. Faults included duplicate option labels, missing independence assumptions, and mistranslated LogiQA premises. agi317.tsv rewrites 15 rejected AQuA questions and agi319.tsv rewrites ten rejected LogiQA questions. Retain the source line and parent UID, recompute prompt and group keys, and require the original label, task type, option count, matched token length, two fresh blind solves and two positive editor decisions. verify321.py confirmed 11 math and nine logic revisions passed. All 41 selected swaps including earlier approvals preserve the corresponding source slots and do not replace provisional entries in 47879ddf68e1. They still require the combined scan.

mmlu320.py retained eight of 15 newly frozen MMLU items, with no earlier accepted slot conflicts. Examples held include a fallacy question that repeats the answer in its premise and a tunneling question without the approximation regime.

### Danish and Swedish symbolic recovery on 2026-12-18

sym323.py separates candidates with verified English parents from missing-parent cases. Some quantity mismatches were due to spelling out one in snake lengths or using numerals for multipliers, and arithmetic checks sometimes compared different forms of the same expression. Keep the general mismatch checks. plan325.json pins 126 specific translations. nord326.py writes new Danish and Swedish text using family-specific rules, independently recomputes the target from quantities in each English question and checks both original arithmetic results. verify327.py checked all 65 Swedish and 61 Danish targets against 47879ddf68e1 and the live ledger. Each old translation is unverified and has a verified English parent with matching identity, answer, slot and group. No collisions with other math replacements.

review326.py requires two positive language and reasoning reviews. source_slots.py projects only approved edits against the exact prior UID. symbolic_gate40.py preserves the parent proof requirement. verify328.py checks that new proofs match projected rows and that the previous translations have no overlapping proof. These changes came after round 29 began.

### Round 29 and parent proof order on 2026-12-18

a66f4dc175eb added 158 entries without removals, reaching 442,993 provisional entries and leaving 57,361 unresolved. manifest332.py confirmed all nine Danish edits, six ARC items, 25 symbolic rewrites and 65 English Winogrande replacements but only 32 of 42 Faroese approvals. why334.py found that all ten missing translations had admitted English parents and cleared both semantic thresholds. test335.py demonstrated that checking school_gate64 again after late family proofs recovered those ten. symbolic_gate40.approved now attaches school translations after all English family reviews. Keep both snapshot checks, exact exclusions, similarity gates and admitted-parent requirements.

finish328.log verified 114 of 126 nord326 replacements after dual approval, 53 Danish and 61 Swedish. plan329.json selected a further 107 targets. nord330.py excluded the 30 rows in families 123 and 170 with repeated quantities. verify331.py checked that the remaining 77 Danish and Swedish placements were open, had verified English parents and preserved labels and groups. finish337.sh runs the combined proof replay after the second review completes.

test336.py replayed the full symbolic subset against the round 29 snapshot, exact exclusions, semantic neighbors and live screen. It retained all 4,205 provisional symbolic rows and recovered 68 Faroese translations including the ten specifically investigated. This replay is separate from the published provisional count until a fresh combined manifest includes them.

The a66f4dc175eb provisional manifest covers 442,993 rows across 446 cells, equivalent to 6,922 updates at 64 distinct prompts per batch without replacement. Round 29 predates the combined Nordic replay. finish337.log records another 65 of 77 accepted, bringing verify333.py to 179 unique replacements (86 Danish and 93 Swedish).

instr338.py replayed 3,444 additional instruction candidates outside the earlier proof. It held 310 for language checks and sent 3,134 to review339.py for independent decisions from both Gemma editors. gate339.py requires both approvals, rechecks the exact instruction score and slot identity, and matches the live and frozen screens before inclusion in confidence_now.py. Coverage rounds 32–34 queue behind round 31 on coverage54.lock.

A spot check of seven Danish instruction prompts and response excerpts found an incorrect article and unspecified company policies in Danish slot 348 despite two editor approvals. gate339.py excludes that exact UID. The first 162 completed reviews yielded 151 dual approvals and 150 passing replay after this hold. science343.py recorded three approvals and eight exclusions for entries 130–140 of qasc-pending221.txt, including ambiguous experimental controls and unsupported rationales. These are intermediate decisions pending combined verification.

MMLU-Pro wave 344 replayed the source and option-length checks, then excluded previous review cohorts and reserved moves. pro_review344.py queued 133 new candidates for both editors. check344.py identified eight occupied slots using actual synthetic-main line numbers. pro_manual344.py protects those slots and requires an explicit editorial decision after dual approvals. source_slots.py and pro_gate181.py now replay selected rows. verify348.py confirmed eight initial approvals from 15 manual decisions had matching proofs and no conflicting live slots or stems. Full screening and semantic comparison still apply. science345.py retained two of entries 141–146 and recorded the remaining four exclusions.

Wave 344 finished with 133 reviews and 77 dual approvals. audit349.py and audit351.py through audit354.py completed the manual decisions. audit354.py required full review coverage and replayed verify348.py, confirming 32 retained proofs. Exclusions include a repeated group polarization scenario, duplicate answer choices and ambiguous jurisdiction assumptions. The combined semantic audit is still required.

language350.py pins instr338-holds.json, checks disjointness from the previous language review and replays the a66f4dc175eb snapshot before sending 93 Serbian, 72 Bosnian and 62 Luxembourgish detector holds to both editors. language_gate350.py additionally requires an explicit digest-bound manual approval, live identity and a passing instruction score. audit352.py rejected the first four Serbian dual approvals, including date inflection, agreement and spelling errors.

audit355.py rejected eight more detector holds after inspecting both prompts and witnesses. repair356.py rewrote these eight in their original languages with unchanged checker parameters. verify357.py replayed the full decisions, checker, text and slot checks after all eight returned. Both editors approved Serbian 40, 54 and 64, Luxembourgish 54 and 143 and Bosnian 158. Serbian 38 and Luxembourgish 120 had split decisions and remain excluded. instruction_recovery_gate37.py registers wave 356 for the next screen. These six are pending combined verification.

MMLU wave 6 was live at 08:16 CET. quant358.tsv contributed 14 new matched quantitative items. diagnose359.py found that the two remaining statistics prompts needed longer alternatives to match the option profiles. quant359.tsv presents interpretations and expressions for those two. verify360.py checked all 16 distinct stems, requested slots and keyed choices against the authored files. quant_review358.py and quant_review359.py request two independent solutions and editorial decisions. finish360.sh replays the votes and placement after both exit. screen.py places approved rows after the earlier quantitative banks and restored246. confidence_now.py requires both live and snapshot matches.

Round 30 (70bf7482174e) reached 443,845 of 500,354 provisional rows, 261 complete cells and 56,509 outstanding. report179.py and delta363.py verified 857 additions (518 instruction, 278 math, 61 choice) and five removals. lost364.py traced all five Faroese removals to within-C cosine 0.9125–0.915 against slots 1025 and 1377. The boat capacity and bead distribution questions use different operations and stories. These look like false positives, but all seven remain outside the manifest. The five removed rows were below 0.90 against A+B.

audit361.py retained Bosnian 329 unchanged and rejected ten other dual approvals. repair362.py supplied new prompts and witnesses for all ten with unchanged checkers. verify363.py replayed the ten dual approvals and live source slots. They enter instruction_recovery_gate37.py with wave 362 and require fresh combined screening.

finish360.log confirms nine of 16 quantitative MMLU rows cleared both independent solves, both editors and placement replay (8/14 and 1/2). Six failed editing and one failed blind solving. The semantic_full.py symbolic path strips the template before encoding, so the round 30 boat and bead matches are on problem text. No threshold change was made.

For Faroese, school365.py family 127 passed arithmetic, expression shape and Divvun on ten translations. Both editors rejected all ten. Family 12 was held by Divvun on all eleven parents for mango wording, including mangotrø, mangofrukt, mangó and mango in prepare365 and prepare367 trials. None of those spellings was exempted. Family 182 in fo302.json repeats the same price and operations across nine name variants and was left out.

plan369.json pins English originals and unverified translation slots from the 70bf7482 manifest. nord370.py renders families 3, 15, 44, 77, 108, 113 and 119 with an independent arithmetic calculation. verify371.py reproduced 63 rows (25 Danish and 38 Swedish), checked source identities, labels, groups and verified parents and excluded earlier Nordic slots. review370.py sends both versions to both editors. source_slots.py and symbolic_gate40.py apply only dual approvals from this wave after nord330. finish372.sh waits for all 63 decisions and verifies placement and combined proofs. Round 31 screened 456,392 lexically clear rows before this wave was ready.

translation373.py and translation374.py audited entries 48–65 from short189.txt. Slots 864 and 158 passed unchanged. Slot 749 remains held for the unclear English phrase “stumpily silent”. All 15 Danish revisions passed digit preservation, Danish detection, exact exclusion and chrF++ of at least 55 against the independent translation. Both editors approved 14, with a split decision on slot 227. verify375.py checked the original and revised sets are disjoint and confirmed 16 of 18 retained. translation_gate91.py now includes those 14 edits, subject to fresh combined screening. The full translation pool has 664 original and 82 edited approvals before combined checks.

Wave 370 returned 63 decisions. Both editors approved all 38 Swedish and 23 of 25 Danish math translations. The two split decisions remain excluded.

finish372.log records 240 combined approved Nordic replacements (131 Swedish, 109 Danish) after parent proof replay. audit376.py completed the last 57 Winogrande wave 261 editorial decisions, retaining 28. verify300.py checked 601 distinct approved English source rows and slots including 93 from wave 261. No manual decisions remain in that cohort. verify378.py matched the 573 previously screened rows and identified exactly 28 awaiting screening.

wino377.json pins 366 additional source candidates, 214 standard and 152 DFM. pool301.py verified all 2,996 reserved English lines are disjoint from the 1,828 multilingual parent lines. wino_review377.py runs independent solves with reversed options and editorial checks. wino_gate377.py requires manual approval before wino_gate59.py can project any of these rows.

science379.py recorded three approvals and twelve exclusions for pending science entries 147–161. arc380.tsv replaces the twelve exclusions with original questions. diagnose380.py isolated the humidity question exceeding the token ceiling. Shortening the repeated units resolved it without changing the limit. Nine rewrites passed both blind solves in opposite answer orders and both editor checks. Two failed solving and one failed editing. qasc_gate27.py places the approved rows after the earlier authored banks.

audit381.py and audit382.py reviewed the first 22 dual-approved wave 377 Winogrande candidates and retained eight. verify378.py checked 609 distinct English placements including four new standard and four new DFM slots, preserving previous approvals and excluding multilingual parent lines.

law383.py found all 150 approved MMLU law items in the live screen. Of 46 incomplete solves across the two pinned source banks, law384.py selected 35 with exactly one missing response, the other answer matching the key and no editor votes. It retains the original answer and retries only the missing solve with a 2,048-token limit. Both editors still have to approve. law_gate384.py reconstructs the original auxiliary training row, verifies the prior receipt and matches the slot profile. verify385.py confirmed the first two approvals fit unused slots. finish385.sh checks all receipts after the reviewer exits.

audit386.py retained seven of fourteen more English Winogrande candidates. verify378.py confirmed 616 distinct placements, including nine standard and six DFM from wave 377.

Round 31 (a83a16150f02) verified 444,425 provisional rows across 446 cells, with 55,929 outstanding. delta363.py identified 585 additions (560 instruction, 23 choice, two translation) and five removals. lost388.py traced four removals to within-C cosine over 0.90. pro389.py found a newer unverified management draft displaced a verified break-even calculation in MMLU-Pro slot 3510. The calculation yields 600 units from (10,000 + 2,000) divided by (50 − 30).

pin390.py froze 278 approved pro-extra source identities from the last two manifests. source_slots.py now reserves those positions and stems before newer pro drafts. verify391.py found the sole conflict at slot 3510. verify392.py replayed the projection with all later cohorts, checking 1,778 distinct placements and no loss of previously approved non-synthetic MMLU-Pro items. Fresh overlap and proof checks still apply. audit387.py retained two more English Winogrande candidates from five reviewed.

finish385.log confirmed five of the 35 eligible MMLU law retries passed both blind solves and both editorial checks with available positions. audit393.py retained five more English Winogrande examples. verify378.py confirmed 623 distinct placements, including 22 in wave 377.

audit394.py reviewed 20 Portuguese Winogrande examples against their English sources and retained eight unchanged. Of six rewritten prompts in wino395.tsv, four passed both solves in reversed order and both editor checks. verify396.py checked the production template, row, label, parent group and absence of an approved predecessor. screen.py and confidence_now.py register the new replacements for the next screen.

audit397.py retained ten of 33 Italian Winogrande translations. wino398.tsv revised 16 with attention to determiner agreement, lost details and tense. verify398.py confirmed nine repairs passed both solves and both editors with unchanged groups, labels and source positions. Four failed solving and three failed editorial review. screen.py and confidence_now.py register the retained repairs.

freeze342.py pinned 17 newly approved MMLU rows after the 08:39 precision publication. mmlu342.py replayed six after manual review and held eleven for overbroad assumptions, ambiguity and similar issues. None of the six was present in the round 32 screen, which started before publication. source_slots.py, mmlu246.py and confidence_now.py now include the batch for future screening. Round 32 reached 456,491 lexically clear rows across 445 tasks.

The round 32 screen restored the pinned pro-extra UID 4acde790d96b in MMLU-Pro slot 3510 with no lexical flags. audit400.py retained four Polish and four Romanian items from 31 multilingual Winogrande decisions. wino401.tsv rewrote 14 others. Three Polish, four Romanian and two Albanian repairs passed both solves and both editors. screen.py and confidence_now.py include the new gate. audit402.py retained 20 of the next 48 English candidates. verify378.py confirmed 643 distinct English replacement placements, including 42 from wave 377. These decisions still require combined screening.

On December 18, audit403.py, audit405.py and audit406.py completed the first multilingual Winogrande cohort. Of 325 eligible translations, 107 passed manual review as written. The 404 and 405 repairs retained seven and one respectively after dual checks. The remaining 785 English originals in wino408.json produced 783 below the 0.895 similarity limit against the comparison sets in wino_score408.py. Independently, 720 translations entered dual review after text screening. wino_gate408.py requires both checks and manual acceptance before inclusion in confidence_now.py.

audit409.py retained nine of the first fifteen wave 408 candidates. audit411.py retained 21 of 48 additional English candidates. These are provisional decisions pending combined screening. pro_review410.py queued 97 additional MMLU-Pro candidates after excluding earlier cohorts. While preparing this replay, the dynamically constructed output filename still pointed to wave 344. restore344.py reconstructed the original proof and holds using the first 1,069 accepted primary records and 857 frozen extras. The proof matched its pinned SHA-256 16978863a316ac2846cf7a245faee1308df0be5ef14e1c7855649175af0f266a. pro_replay410.py now uses exclusive creation for both outputs.

Wave 410 completed all 97 MMLU-Pro reviews. Both editors accepted 58. audit412.py through audit418.py retained 28 after manual checks. check410.py and primary414.py located seven occupied extra positions and three primary conflicts. integrate417.py excludes all ten from the retained set and checks distinct positions and full decision coverage. source_slots.py registers seven additional rows and pro_gate181.py includes all 28 proofs (21 primary). Replaying the gate against the existing screen returned 933 rows including 15 from wave 410 before the combined semantic exclusions. The other 13 are not counted as verified.

Round 32 (07e5665f91a2) verified 445,325 provisional rows. delta363.py counted 901 additions (685 instruction, 138 choice, 64 math, 14 translation) and one removal. loss425.py confirmed that MMLU-Pro 2294 and 4093 ask virtually identical lis pendens questions with internal cosine 0.9300. The earlier 2294 also conflates lack of actual notice with lack of any notice. source_slots.py quarantines that UID before placement, preserving the clearer 4093 for fresh screening. Neither is counted in this round.

science420.py and science422.py retained seven of 30 drafts through position 191. arc421.py and arc423.py submitted 16 original replacements for blind solving with opposite option orders and dual editing. verify424.py replayed 13 approvals and confirmed 223 unique placements with prior pins intact before registering both banks in qasc_gate27.py. One transport failure, one solver disagreement and one editorial failure remain excluded.

On December 18, audit426.py retained 17 of 41 additional multilingual Winogrande candidates. The first ten rewrites in wino427.tsv introduced redundant spaces before the production suffix. Wave 427 was never registered. Waves 429 and 431 re-rendered with one space and repeated both blind solves and both editorial checks. verify429.py, verify431.py and integrate430.py confirmed two English and six other replacements with original labels, groups and positions before registration in screen.py and confidence_now.py.

audit428.py held six Serbian and Bosnian instruction rows despite dual acceptance. Errors included spelling, agreement and unsupported details. verify428.py confirmed five rewritten pairs retained the original scoring constraints and live slots and passed both editors. The Serbian robot command exercise remained excluded. instruction_recovery_gate37.py registers wave 428. coverage432.sh queues rounds 35 through 37 behind the existing coverage lock.

The December 18 09:04 MMLU publication contained 371 rows, including 29 previously unseen UIDs pinned by freeze437.py. build437.py held 15 for issues including unstated assumptions, overlapping alternatives and lexical cues. mmlu437.py replayed 14 eligible rows, none present in the round 33 screen. register437.py updated source_slots.py, mmlu246.py and confidence_now.py.

quant433.tsv and quant435.tsv contain 24 new quantitative exercises. Of those, 22 matched open profiles and audit433.py and audit435.py independently recomputed every matched key. compare434.py and prior author banks exposed four close variants (433 rows 5, 7, 8 and 16), excluded even with good votes. Eight passed both blind solves and both editors. Two of those eight were close variants. verify436.py final confirmed six eligible placements across the two banks. screen.py and confidence_now.py register them for subsequent screening. audit438.py and audit439.py retained seven of another 34 wave 408 Winogrande candidates.

December 18 Danish review covered positions 66 through 80 in short189.txt. One original was retained and 14 revised references passed language, digits, chrF++ and dual review. verify442.py confirmed exact replacement of those 14 references against all 943 originals. translation_gate91.py now includes waves 440 and 441.

All 3,134 wave 339 votes arrived, with 2,267 dual acceptances before live checks. instr443.py found another 232 distinct candidate UIDs on the round 32 snapshot, excluding both earlier lists. review444.py and gate444.py handle 205 with confident language identification. language445.py reviewed 27 language holds separately. Both models endorsed 17, including all four Danish examples despite spelling errors or incomplete answers. audit447.py held all four and checked that none was in the provisional manifest. repair446.py pins their parents. verify446.py confirmed three corrected Danish pairs passed both models and live scoring at slots 81, 278 and 464. Slot 513 remains held. The other 13 dual endorsements need manual review before any release.

Round 33 (25bfac3b4445) verified 445,968 provisional rows, adding 644 and losing MBPP slot 205. pair450.py found a 0.91554 internal match to MBPP+ slot 180. Fixed-window diversity and longest bounded-diversity subsequence differ, but both remain subject to the same exclusion threshold.

audit448.py held the remaining 13 language445 approvals after manual inspection. verify449.py confirmed all 13 rewritten prompts and answers passed dual review, preserved scoring constraints and matched live slots. The Bosnian report now covers a school screen-time diary because the original medical claims were unreliable. Wave 444 completed 205 reviews with 115 dual acceptances. hold450.py excluded all 13 dual-approved Danish originals for wording, omitted constraints or answer defects, leaving 102 candidates before combined screening. verify451.py retained 12 Danish repairs. The theatre proposal at 393 failed both editors. Neither set of 13 originals appeared in the round 33 manifest. instruction_recovery_gate37.py registers both repair cohorts.

Rounds 34 and 35 initially stopped at a duplicate position assertion. collision452.py isolated three new primary MMLU-Pro drafts that would displace reviewed rows at 4821, 4537 and 4783. source_slots.py now materializes eight reviewed cohorts once and reserves their positions and stems before admitting primary rows. verify453.py checked the candidate implementation against all three UIDs, the 2294 exclusion and 4093 retention, and 1,844 unique placements. After both prior audit processes exited, coverage453.sh resumed at round 34 with rounds 35 through 37 queued.

Continued in [Set C localization](mimir-benchmax-c-localization.md).
