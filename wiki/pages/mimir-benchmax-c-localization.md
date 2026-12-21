---
type: Plan
title: Mimir BenchMax C localization
description: Nordic math translation and remaining quality checks for the production task inventory.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-18
confidence: high
---

# Mimir BenchMax C localization

This continues the [repair record](mimir-benchmax-c-repairs.md) under the [Set C plan](mimir-benchmax-c.md). Working files are in `logs/analysis/mimir-benchmax-a-v1/set-c/`. Only count rows from a replayed provisional manifest. Dual acceptance is an intermediate check.

## Nordic math on December 18

plan454.py selected 145 unverified Danish or Swedish translations in round 33 with verified English parents after excluding earlier replacement banks. nord455.py and nord458.py cover 49 and 20 of these respectively. verify456.py and verify459.py rebuilt all 69 candidate rows from pinned inputs, checked arithmetic against both expressions and the reference, and checked parent, label, slot and group identity. The two banks cover 30 Danish and 39 Swedish slots. No row in the two banks occupies a slot in waves 326, 330 or 370. Families 123 and 170 remain outside the banks because their quantities repeat.

Round 34 reached 456,791 lexically clear rows across 445 tasks after the MMLU-Pro collision fix. Its screen predates these two banks.

Both reviewers accepted 38 of 49 rows in wave 455 and 18 of 20 in wave 458. finish457.log records the intermediate total of 278. verify460.log confirms that the five Nordic replacement banks project 296 unique UIDs (161 Swedish and 135 Danish), up from 240. The replay verifies the projected prompt, parent, group, source, slot and answer against symbolic_gate40 and checks removal of the prior translation from the proof. The 56 new placements still require combined semantic screening.

## Faroese math on December 18

fo461.py froze 474 unused positions with verified English parents from round 33 after excluding live translations, the screened inventory and earlier staged attempts. Keep fo461.json immutable. Recomputing this list after adding translations changes the source pool.

school462.py and school463.py generated 63 original translations. school464.py and school465.py rewrote 40 rejected items in five families. prepare scripts require arithmetic agreement with the source expression, peer expression and numeric reference, matching expression structure, held-span checks and a clean Divvun profile. The existing narrow exception for numeric colon suggestions does not cover added numbers. For school467.py, Divvun suggested a colon after 52 in all six letter-writing questions. Writing the number of weeks in Faroese preserved the assumption and passed without changing the filter.

verify466.py replayed 33 dual approvals across the first four batches in distinct, previously unused Faroese slots, including seven painting problems and five school problems recovered by rewriting. All ten driving-speed problems remained excluded. The round 34 refresh completed with 456,813 lexically clear rows before these Faroese approvals.

verify468.py confirmed 39 unique placements across all five batches. Six from wave 467 passed both editors, five text-message problems and one shopping problem. None of the six letter-writing questions passed both reviewers. These receipts precede combined semantic screening.

## English science and MMLU review on 2026-12-18

science469.py reviewed entries 192–205 of qasc-pending221.txt. Three passed. The holds include two valid ways to measure wheel travel, a repeated snowshoe scenario and unstated electrical or mechanical assumptions. arc470.tsv supplies eight original replacements. verify470.py confirmed six passed both blind solves with reversed option order and both editorial checks. Two failed the solve check. All six mapped into the 232 projected science slots while preserving earlier pinned placements.

freeze471.py captured six more MMLU candidates. build471.py held three for ambiguity or answer cues. mmlu471.py replayed the other three without earlier slot conflicts and register471.py connected the exclusions and proof checks. Both batches still require combined screening before counting any gain over the 445,968 provisional rows in snapshot 25bfac3b.

## Winogrande language audit and MMLU-Pro continuation

The completed 720-item wino408 review left 53 unmarked dual approvals in pending472.txt. audit472.py and audit475.py retained eight of 27 inspected, holding grammatical clues, mixed languages, malformed words and ambiguous answers despite teacher agreement. Five rewrites in wino474.tsv went through language identification and independent solves in opposite answer orders. verify474.py checked their original slots, labels and groups against the live screen. integrate474.py registered two surviving repairs for the next combined audit. The Catalan production template itself uses the Spanish heading “Opciones”, so changing only the sentence cannot fix those cases.

pro_replay473.py checked 2,153 MMLU-Pro candidates and held 211 for excess longest correct options. build473.py excludes earlier reviewed cohorts through wave 410. pro_review473.py queued 130 fresh items for two independent editorial reviews. These still need manual assessment and placement checks.

## Round 34 and review receipts

The stable 80fffec573b7 manifest verified 446,151 of 500,354 slots, adding 187 and losing four relative to 25bfac3b. This leaves 54,203. audit476.py completed the remaining 26 Winogrande decisions, retaining five. The 53-item packet now has 13 original approvals plus two separately reviewed rewrites pending combined screening.

All 130 unique wave 473 MMLU-Pro items received two decisions, with 75 dual approvals. manual477.py through manual479.py inspected 39, retaining 16. register480.py checked the five selected extra rows against 2,736 distinct occupied slots and replayed the proof gate. Primary candidates 5113 and 5136 conflict with earlier placements. Their proof requires an exact identity match and cannot displace those occupants. The remaining 36 dual approvals need individual inspection. build473.py preserves reserved line 4103 when changing the module number.

## Completion of wave 473

manual481.py finished the 36 outstanding MMLU-Pro inspections and checked equality of the ledger and all 75 dual approval identities. It retained 12 more, for 28 total across the 130 teacher-reviewed items. Rejections included an elastic-net alternative also satisfying the sparsity condition, corrupted math markup, and repeated or insufficiently distinguished answers. Of those retained, five use previously empty extra slots and 23 require the exact primary identity. register480.py replayed the primary and extra proof gate against round 34. verify482.py checks the subsequent screen for exact placement, prior occupancy and flags before semantic validation. build483.py limits substitutions to identifier prefixes to preserve reserved slot numbers and excludes the wave 473 inventory from subsequent reviews.

## Danish expressions and MMLU-Pro wave 483

Of the 15 fresh wave 483 candidates, eight obtained both editor votes and three passed manual485.py. check485.py identified existing synthetic-main row 5118 in slot 3378. The new arithmetic alternative remains excluded. register485.py admitted the new computer science slot 3490 and the identity-dependent proof for primary slot 5355.

idiom484.tsv proposes 59 original Danish glosses. The lexical checks against the held inventory and earlier waves retained 21 expressions. Twenty had matches in at least two of six Danish collections and at least four distinct document IDs. After five editorial exclusions, idiom484_score.py checked source hashes, occurrence offsets and semantic proximity to held and candidate data. Twelve survived for blind definitions and dual editorial review. build486.py pins the glosses, attestations and scores. The earlier direct assignments include 555 and eight other slots in 550–609, so the new mapping explicitly selects 12 vacant slots. register486.py checks preservation of all earlier direct rows.

Round 35 screened 456,991 lexically clear rows. verify482.py found 27 of the 28 wave 473 candidates in the new screen with exact matching proofs and no flags. One slot remained occupied, superseding the earlier two-conflict estimate from round 34. No prior provisional MMLU-Pro identity was absent from the screen. Final combined validation is pending.

All 12 Danish reviews finished. manual486.py retained the six dual approvals after inspecting the independent glosses. register486.py verified 103 direct rows including all 97 prior assignments. These six were registered after the round 35 screen.

## Instruction repair batches 487 and 488

The first ten unmarked rows in short487.txt contained language or answer defects, including mixed English and Luxembourgish, an incorrect Serbian grammatical subject, Ekavian in a Bosnian story and a missing budget table. audit487.py and audit488.py record the holds. The replacement pairs preserve the original scoring specifications and use newly written prompts and witnesses. verify487.py and verify488.py checked exact draft identity, quality filters, both editors and active slot alignment. register489.py replayed the combined recovery gate and confirmed all six dual approvals in the 322 live mappings. Four Serbian and two Bosnian repairs remain eligible for the next screen. The Luxembourgish rewrite and three Serbian rewrites lacked dual approval and remain excluded.

## Danish translation review through entry 92

translation490.py and translation491.py replace the Danish references for entries 81–92 of the fixed 122-item audit packet. Corrections include photographic frame translated as billede, coat as frakke and a malformed parade float term. Slot 231 scored 50.60 chrF++ initially. After comparison with the independent translation and a second edit it scored 72.53, so its score reflects revision against that reference. All 12 passed the unchanged 55 threshold, Danish identification, exact exclusion checks, digit preservation and both editorial reviews.

verify492.py initially stopped on an incomplete vote set. After the final response it verified all 12 edits and replayed the projection over 943 rows with no unrelated edits. translation_gate91.py now recognizes 108 edited references. The 12 previous rows had empty lexical flags. New references must match the next combined snapshot before inclusion. Thirty packet items remain.

## Danish packet entries 93–104

Use audit189.pending() with a Python slice for this section. Multiline dialogue in slot 866 means physical lines in short189.txt no longer match row numbers. translation493.py and translation494.py preserve that dialogue, restore the distinction between tuition and a rise in tuition, and distinguish mismatched plates from bent ones. The first drafts for slots 800 and 225 scored 52.24 and 53.20 chrF++ against the independent Danish renderings. Second drafts scored 69.76 and 63.45. Both were revised after seeing the scores. The other ten cleared the threshold on the first attempt.

Both teachers approved all 12 rewrites. verify495.py checked all 943 projected rows, preserved unrelated entries, and confirmed 120 edited references overall. The 12 previous rows had no lexical flags. They require a new combined screen. The manual packet has 18 entries remaining.

## Completion of the 122-item translation audit

make496.py applies targeted edits to the final 18 original Danish texts with unique-substring assertions. Batches 496–498 all passed language, number, exclusion and independent chrF++ checks. Both editors approved 17. verify499.py replayed the full 943-row projection, confirming 137 edited references overall and 105 revisions plus 14 originals in the packet. Three packet slots remained unresolved at that point. Slot 749 has a faulty English source (“stumpily silent”) and should stay excluded. translation500.py independently rewrites slots 227 and 525, preserving the original English and switching the stage-fright passage to consistent second-person address.

verify501.py confirmed dual acceptance for 525 only. The resulting packet contains 106 revisions and 14 unchanged originals, with 227 and 749 held. The 138 total edited references include earlier work outside this packet. All newly integrated rows await combined validation.

## Round 35 and Faroese math

bf07fec712a2 verified 446,288 provisional rows, 139 added and two lost, leaving 54,066. This includes 37 new Faroese, 31 Swedish and 26 Danish symbolic items. The two losses were internal similarity hits in MMLU-Pro and Slovenian instruction following. packet502.py compared exact saved references to the translation decisions. Of the 120 retained translations, 64 edits and 14 originals were already verified, correcting the earlier blanket pending status. The remaining 42 edits require the subsequent screen. Both excluded slots are absent. coverage505.sh queued rounds 38–40 on the same exclusive lock.

school503.py was a trial only. school504.py expressed the skipping differences explicitly as numbers of jumps to avoid confusing subtraction with a multiplier. parent505.py confirmed 15 verified parents and vacant Faroese slots in round 35. All ten skipping problems received dual approval, all five bakery orders received dual rejection and the three buttermilk questions remained excluded by Divvun.

verify505.py replayed the ten accepted skipping problems against the live translation ledger and parent proof. school506.py was a trial only. school508.py corrected the towel spelling, rewrote the room-cleaning sentence, used a Faroese term for juice and specified breakfast cereal. All 24 candidate rewrites across four families passed arithmetic, shape, lexical and Divvun checks. parent508.py confirmed distinct unused Faroese slots with verified parents. The parallel 17-row MMLU freeze in freeze507.py retained nine after manual review. mmlu507.py found zero earlier slot conflicts and register507.py integrated their evidence.

verify509.py checked all 39 decisions and the live placements. Ten of 24 wave 508 candidates passed both editors, four grocery questions and two each on cleaning, discounts and laundry. Combined with wave 504 there are 20 unique new placements awaiting combined screening.

## Quantitative MMLU and MMLU-Pro draft recovery

quant510.tsv proposes 16 new quantitative questions. compare510.py compared stems with the live and held MMLU, MMLU-Pro and MATH inventories. I excluded source lines 3, 6 and 11 before sending the remaining 13 through independent solves and editorial checks. audit510.py verified all 13 shuffled keys numerically. verify510.py checks placement compatibility and requires all receipts in final mode.

salvage511.py found 879 of 1,197 historical pro-flex format failures parseable by the current decoder with no recorded blind solution or vote. This does not establish why they failed originally. bank512.py rechecks unmodified drafts, excludes previous revision attempts, screens against occupied slots, topics, exact duplicates, shared spans, option counts and lengths, and removes self-corrections and uniquely longest keyed answers. The frozen bank contains 274 candidates. review512.py verifies the original attempt, course, option permutation, source models, answer and prompt hash before dispatch. Both models must solve without the reference, with reversed options for the second model, then approve as editors. manual512.py requires both receipts before presenting candidates for inspection. No draft can be counted on parsing alone.

finish510.sh completed numeric replay and final placement checks for all 13 candidates. Six passed both solves and editorial checks. Seven failed editorial checks. screen.py and confidence_now.py include the new gate for future snapshots. audit513.py held the first three dual-approved recovery candidates because of overlapping answers, implausible alternatives or insufficient evidence for the keyed linguistic distinction. The periodic refresh replaced the initial round 36 lexical count of 457,125 with 457,180 before semantic screening began.

## Recovery placement and science review

gate512.py admits only manually approved dual solves with both editorial acceptances, checks group and stem hashes, and yields to existing MMLU-Pro and synthetic slots and stems. install515.py tested placement against 2,846 occupied positions. audit514.py independently checked both pump equations for slot 7629. audit518.py and audit519.py withheld two math items with many infeasible distractors and one jurisprudence item with an unsupported premise. The remaining review stream continues.

science516.py reviewed entries 206–220 in qasc-pending221.txt. Three passed. I rewrote eight held questions in arc517.tsv, including experimental controls, explicit equilibrium conditions and nonoverlapping radio travel time options. verify517.py confirmed seven dual solves with reversed options and dual editorial acceptances, one failed solve, and 242 unique projected placements with the previous pins intact. Combined screening is pending.

## Text-only MATH recovery and MMLU-Pro inspection

visual520.py isolates visual-only source rows outside the previous stock186 selection. stock521.py replaces the diagram with explicit geometric conditions for 15 additional train-split problems. It replays the pinned source files and boxed solutions, computes exact keys with integer and rational arithmetic, checks the scorer with both correct and incorrect answers and rejects masked stem matches. install522.py verified the original live identities, absence from the 3,778 provisional MATH rows in bf07fec712a2, agreement with earlier copy edits and distinctness from the current MATH stem inventory. The new projections still need the combined screen and proof replay.

compare523.py checked recovered MMLU-Pro stems against earlier math and exam inventories. audit523.py retained the ethics and circuit questions, holding the marble and slit questions for similarity or specification concerns and two others for unsupported inference. install515.py now confirms three open placements including the pump question.

## Second text-only MATH recovery

stock524.py reconstructs 22 additional visual-tagged questions from pinned MATH training records, including frequency charts, grid geometry and algebra. Three tags (1256, 1263 and 2231) had no Asymptote block and were restated to remove ambiguous visual references or notation. Keys are computed from the givens and compared with both the original reference and boxed source solution. install525.py initially failed before writing because the expected projection chain omitted stock186. The corrected run included every earlier projection and confirmed no previous provisional slot was replaced. verify526.py independently replayed both new batches over the original visual records and checked 37 distinct masked stems, slots and UIDs, with no manual holds. Combined semantic screening remains pending.

audit526.py independently evaluated both logarithmic conditions for recovered MMLU-Pro slot 7965 and retained the item.

## December 18, 10:10 CET

Snapshot a1ed6c8f494d supersedes bf07fec712a2 with 446,378 provisional rows of 500,354, gaining 92 and losing two. Its 53,976 remaining slots consist of 32,141 missing, 1,001 placeholders, 10,032 flagged, 1,195 near held-out items, 2,631 near other C items and 6,976 awaiting proof. These counts describe the first failing check.

stock528.py and install529.py added 14 MATH reconstructions for subsequent screening. verify530.py replayed the 51 combined repairs across stock521, stock524 and stock528 against pinned originals, including distinct masked stems, original solution keys and scorer behavior. audit527.py retained two dual-approved MMLU-Pro questions and withheld a sequence template and a psychology item with weak distractors. Do not add these repairs to a snapshot count until its manifest includes them.

### Science and MMLU-Pro review, December 18

science532.py retained eight of entries 221–240 and recorded twelve holds. arc533.tsv rewrites eight held questions, including a trail-sampling question whose original choices allowed two valid explanations. Both Gemma models solved each rewrite independently with reversed option order on the second model and accepted each as editors. verify533.py confirmed all eight receipts, unique slot assignments across 258 projected rows and preservation of both existing pin files before adding the cohort to qasc_gate27.py. Global screening is still required. audit534.py retained two of five further MMLU-Pro candidates. One rejected capacitor question had two algebraically identical distractors despite dual approval.

### MATH geometry, December 18

stock535.py reconstructs 18 further visual-tagged MATH training records without diagrams. It enumerates distinct-point paths with strictly increasing squared distances for slot 3653 and checks the exact squared tetrahedron volume for 3912. verify537.py independently checks the radical identities and replays all 69 rewrites from stock521 through stock535, confirming distinct slots and masked stems, original solution keys and scorer behavior. install536.py found all 18 original slots outside the 3,778 provisional MATH rows and registered the transformations and proof checks during round 37. Round 38 is the first full screen scheduled to start after this change.

### MMLU ledger and quantitative review, December 18

freeze531.py captured 21 new UIDs despite only twelve net additional ledger rows. build531.py retained ten after manual review and register531.py included the other eleven in the exclusion set. check540.py compared 458 prior frozen UIDs to the 391-row live ledger. Of 88 absent UIDs, 47 were returned by the existing recovery function in isolation and none of the other 41 passed replay. Recovery eligibility alone does not establish inclusion in the screened snapshot.

audit538.py manually retained three of eleven dual-approved MMLU-Pro recoveries. quant539.tsv adds twelve original quantitative drafts. compare539.py identified similar polynomial and garden problems, so rows 9 and 10 were withheld, and row 6 had no matching slot. audit539.py checked the nine remaining keys before dual review. quant_gate539 requires both independent solves and both editorial approvals. finish539.sh checks the complete receipts and placement after review. Inclusion requires a subsequent global audit.

### Faroese arithmetic, December 18

finish539.log confirms five of nine quantitative MMLU drafts passed both solves, both editorial checks and placement. Three failed editorial review and one had an invalid response.

school541.py and school542.py use the pinned fo461.json parents. All 36 staged translations matched their English expressions and their independent calculations, passed Divvun and had an English parent with a vacant Faroese slot in a1ed6c8f. verify541.py confirmed three dual approvals for fishing problems and zero for shared catering costs. The original party drafts failed spelling checks on borrowed terms and brand names. The seven revised versions describe the container and three types of sweets without brand names, preserving quantities and prices. Keep the two editorial votes mandatory on these revisions.

verify542.py replayed 16 accepted translations across 36 drafts with distinct slots and matching English parents. Six concern ratios, four DVD profits, three fishing and three travel times. Neither party template yielded a dual approval. All seven revised sweets problems remain excluded despite clear spelling checks. The combined semantic audit is pending.

### Danish evidence and English exam review, December 18

idiom543.tsv proposed 59 new Danish expressions with original glosses. idiom543.py excluded earlier drafts including idiom484.tsv and checked held-out overlap. Of 26 distinct proposals, 24 had matches in at least two collections and four distinct document IDs. idiom543_score.py verified source hashes and offsets across all six collections and retained 19 after semantic screening. build544.py allocates unoccupied slots between 610 and 679. Only expressions with independent definitions, two editorial approvals and a subsequent manual review qualify.

audit545.py, audit546.py and audit548.py retained six MMLU-Pro recoveries out of 26 examined. Cases excluded despite prior dual approval include a block that starts at rest but must have nonzero initial kinetic energy, an unspecified antenna aperture efficiency and duplicated pricing alternatives.

Thirteen expressions received both approvals. audit547.py, audit549.py, audit550.py and audit551.py retained twelve. For “få noget fra hånden” both blind definitions emphasized finishing a task instead of getting a good deal done, so that entry remains on hold. register544.py preserved 103 earlier direct assignments and raised the direct total to 115. A clean import verified all twelve assignments. They still require the global screen.

### Instruction review and coverage, December 18, 10:28 CET

Snapshot baa1c3289f3d supersedes a1ed6c8f494d with 446,461 provisional rows of 500,354. It added 48 MATH, 23 ARC, eight MMLU-Pro, six MMLU and one Danish symbolic row. One row each left MATH, ARC and MBPP+. The 53,893 remaining slots include 31,987 missing, 1,022 placeholders, 10,049 flagged, 1,200 near held-out items, 2,643 near other C items and 6,992 awaiting proof.

instr552.py found 308 previously unaudited instruction candidates outside the earlier 338 and 443 cohorts. It held 31 for language concerns and passed 277 to review554.py. gate554.py checks live identity, exact task signature, reviewer decisions, quota and instruction scores. All six Danish originals were held after four dual-approved items showed quality problems including incorrect material, awkward placeholder usage, punctuation and poor phrasing. verify555.py and register555.py confirmed three Danish rewrites at 48, 186 and 286. The fourth rewrite at 446 did not get both approvals.

audit553.py records eight holds on manually inspected candidates from language350. verify553.py and register553.py confirmed six rewritten prompts and answers with both approvals, valid scores and vacant replacement positions for Bosnian 41, 206, 316 and Serbian 245, 268, 372. The nine rewrites await global screening.

### BBH dates and instruction replay, December 18, 10:33 CET

check554.py reconciled 277 unique decisions for review554. Of 145 dual approvals, 141 original examples across 28 languages passed replay against baa1c328 and the live screen after withholding the four Danish approvals. Rewrites are tracked separately.

bbh556.py found that the missing programmatic BBH packs in baa1c328 were 108 date, 250 geometry and 250 arithmetic packs. search557.py stopped at 281 of 432 component questions and failed its completeness assertion. No output from that search was registered. search558.py retained the original base date wording, units, signed offsets, options and answers and varied the event, location and person. It screened all 432 components against 1,000 A+B date occurrences and 568 components of retained C packs, plus previously selected rewrites, at cosine below 0.887.

date_gate558.py pins the chosen seeds at 2f93d81b759d. verify558.py replayed the before and after projections of 3,896 programmatic packs, checked 15,584 distinct component texts, and solved all 1,000 date components. None of the 108 changed packs was previously approved. register558.py adds the projection after route179 and registers its proof. The first combined screen scheduled after registration is round 39. The preliminary date-specific test cannot replace full overlap review.

### Arithmetic subexpressions, December 18, 10:37 CET

arith559.py extends the [earlier arithmetic audit](mimir-benchmax-c-reading.md#bbh-arithmetic-structural-audit-on-december-18). No full expression matched after signed expansion and removing zero products and unit factors. However, 50 of the 1,000 C components shared a nonempty four-operand half with held BBH arithmetic after ordering signed terms and ignoring zero products. Another 181 had such a match within C. These sets overlap. There were 208 distinct affected components in 148 packs.

arith560.py replaced 200, and extra561.py completed eight harder cases with fixed answers and profile constraints. arith_gate561.py pins 9062b0f27b5e. verify561.py independently solved all 1,000 rendered expressions. No canonical half, expanded expression or operand-and-operator multiset matched another C question or any A+B arithmetic occurrence. The minimum ordered token Hamming distance was five on both comparisons. Answers, multiplication counts, zero counts and result signs and digit counts were preserved. replay561.py verified all 3,896 programmatic packs and 15,584 distinct component texts before register561.py updated the projection. No previously approved arithmetic pack was displaced.

The arithmetic rows remain subject to ordinary semantic screening. cross562.sh waits for a completed semantic snapshot containing all 148 changed rows, then cross562.py separately measures every component against non-arithmetic chunks on both sides. The earlier arithmetic-cross135 results do not cover the replacement expressions.

### Exact SVG checks, December 18, 10:40 CET

geo563.py supersedes reliance on the tolerance-based SVG checker for exact geometry. All 1,000 component questions passed the original tolerances, but 111 trapezoids, 105 kites, 96 sectors and 52 ellipses failed exact checks at the displayed precision. geo564.py changed only their path coordinates, using an integer grid in hundredths and Pythagorean triples for sector radii. geo_gate564.py pins 929a772953e8 and checks all rendered paths. No C path shares the same multiset of squared pairwise vertex distances and arc radii with another C path or any of the 253 distinct held signatures. This check is sensitive to scale.

verify564.py initially assumed target option punctuation for demonstrations. The corrected checks require the production parenthesis format in demonstrations and a period for targets. All displayed answer letters, class counts and option counts passed, and replay564.py confirmed 3,896 unique packs and 15,584 distinct questions before registration. The 364 revisions affect 208 packs. verify565.sh waits for a completed semantic snapshot containing these replacements and checks all three recent BBH cohorts. No semantic alerts were waived.

### Exam review, December 18, 10:43 CET

build566.py and register566.py retained two of five new standard MMLU candidates. audit567.py checked 43 MMLU-Pro recoveries after comparing their stems to held and screened questions. Twelve were retained, including eight independently calculated numerical keys and a graph question checked against all 64 forward-edge graphs on four ordered vertices. install515.py verified twelve distinct vacant positions. Holds include a three-key logic question and an accounting question with equivalent alternatives.

pro_replay568.py and build568.py prepared 173 more questions outside the 1,004 prior reviewed UIDs. check568.py flagged 27 potential conflicts against the active screen and pending recoveries. safe568.py checks new manual decisions against current conflicts. audit569.py retained two of the first six dual approvals and register569.py verified both slots and the previous proof chain. Further decisions require manual review and the full global audit.

### MMLU-Pro conflict recovery, December 18, 10:45 CET

compare570.py compared all 173 current stems against existing MMLU, MMLU-Pro and MATH questions. audit570.py and audit572.py retained six more direct questions and excluded close variants including a free-expansion question with identical physical conditions. move571.py found twelve alternative slot assignments among the 27 conflicts at this snapshot. Only the manually reviewed flower-color item was moved. move573.py preserved the original entry at 2943 and assigned the new question to vacant slot 7881 with identical course, subject, option count and key position. The new slot passed the original length and option checks. verify573.py replayed the nine selected records, including the moved question, against the frozen prompts and keys. Global overlap checks remain pending.

### Round 38 and reservation issue, December 18, 10:49 CET

cb66723855cf supersedes baa1c328 with 446,679 provisional rows and 53,675 open slots. The 220 additions comprised 149 instructions, 35 math, 24 choice and twelve Danish idioms. Sixteen Faroese arithmetic translations were among the math additions. The two losses were a Slovak instruction with 0.9157 within-C similarity and an absent computer science question.

lost576.py traced the missing knapsack item to a synthetic-main draft reserving slot 1014 in move_gate173.free even though screen.py skips that source for standard MMLU. recover576.py checks the original prompt against baa1c328, both solve and editorial receipts, and the slot profile. install576.py places it only after existing assignments and skips a filled slot or duplicate stem or UID. The next complete screen must confirm placement.

compare574.py excludes the review cohort itself when checking neighbors. audit574.py and audit575.py retained 15 more items from 55 dual approvals. check575.py confirmed that none of the rejected UIDs was provisionally approved. The current 24 retained items still need a later screen.

### MMLU-Pro review closure, December 18, 10:53 CET

audit577.py completed manual review of all 120 dual approvals from the 173-item replay. The 32 retained questions include ten additional placements and 22 proof records for primary questions. verify573.py checked the ten against their original records, including the reserved move. check575.py found no member of the cohort in the previous provisional manifest.

The separate review512.data bank now has all 274 decisions. Of 129 passing both blind solves and both editorial checks, 35 survived manual review. audit578.py and audit580.py retained six more, with all six slots and stems available in the round 39 lexical screen according to install515.py. Rejects included equivalent percentage options, a caloric output key inconsistent with hours per calorie and a garden question sharing dimensions with an existing prompt. compare578.py excludes the cohort's own UIDs from lexical comparisons. Both cohorts still require full screening before counting any gain.

### Quantitative and science checks, December 18, 10:56 CET

quant581.tsv contains ten original drafts. Four were withheld for similarity and one had no matching profile. audit581.py independently recalculated the five remaining keys, including enumerating orders in the group product. Both blind solvers matched all five keys. Four failed editorial consensus. verify581.py final install added the single surviving file system question after the knapsack recovery in screen.py with a matching proof in confidence_now.py.

science582.py retained one of ARC review items 241–255. arc583.tsv rewrote eight held candidates. verify583.py confirmed the three dual approvals and all existing pins in a projection of 262 rows. Both blind solvers agreed on the same wrong answer even with reversed choices on ripple spacing, unloaded spring length and ridge separation rate. The supplied values give shorter spacing at fixed frequency, 10 cm unloaded length and 40 km per million years respectively. Keep these out along with the pulley item with incomplete responses and the editorial rejection. Agreement alone is insufficient for quantitative science. These changes await a new full screen.

### Instruction reviews and BBH overlap, December 18, 11:00 CET

instr584.py found 114 additional candidates in cb667238 after removing prior cohorts. Ten failed language detection. Of 104 reviewed pairs, 49 passed both editors. gate586.py withholds all three Danish originals for awkward terminology, unsupported proficiency claims and questionable skiing advice. register586.py verified the other 46 against 2b52dfe0 and the live screen. repair587.py replaces the Danish pairs, including a ski diary task with the same postscript check. manual585.py holds five flawed Bosnian and Serbian originals and repair585.py supplies replacements. All eight rewrites passed both editors, exact scoring and live slot replay in verify585.py, verify587.py and their registration checks. Full overlap and manifest confirmation remain pending.

verify565.py confirmed the changed BBH packs in 2b52dfe0. All 108 date packs cleared the two cosine checks. All 148 arithmetic packs matched held material at the threshold. Of the 208 geometry packs, 169 matched held material and the remaining 39 matched other C packs. cross562.py found no arithmetic hits outside the arithmetic comparison family. Keep the ordinary semantic exclusions in force despite the earlier independent structural checks.

freeze588.py pinned fourteen previously unseen MMLU candidates at d56f911571df. build588.py withheld ten and mmlu588.py verified four without slot collisions with prior replay cohorts. register588.py staged them for a later screen. None was yet present in the current screen.

### Round 39 and Faroese math, December 18, 11:04 CET

2b52dfe09767 supersedes cb66723855cf with 446,828 provisionally verified rows and 53,526 remaining. report179.py and delta363.py confirmed 153 additions (108 BBH dates, 43 MMLU-Pro, two MMLU) and four losses. lost388.py found within-C similarities of 0.9217, 0.9381 and 0.9073 for MMLU 9497 and MMLU-Pro 2785 and 7672. Those remain held. A synthetic-main draft flagged pro-domain displaced verified pro512 slot 6088. pin591.py checked its prior identity, replayed the votes, recomputed the Poisson probability and tested placement with the specific draft reservation removed from gate512.py. The regular filled-slot check still applies. Confirm recovery after the next full screen.

school589.py and school590.py staged 34 translations. The renderer handles “thrice” in the ship family and uses a descriptive phrase for magic cards after Divvun flagged the compound. verify590.py checked the approved translations against 2b52dfe0, including English parent identity, unused Faroese slot, arithmetic expression structure and value, both Gemma votes, Divvun and live placement. Nine and seven respectively passed. These sixteen still need the full overlap screen.

### Additional review cohorts, December 18, 11:08 CET

pro_replay592.py and check592.py identified 65 new MMLU-Pro questions disjoint by UID from 1,177 previous reviews. Both editors accepted 40. audit593.py retained six after excluding slot conflicts, near templates and questions with ambiguous keys or weak distractors. register593.py registered two additional placements and four primary proof records after checking the existing slots. coverage592.sh is queued on the shared coverage lock for rounds 41–43.

instr594.py identified 49 additional instructions in 2b52dfe0. Eight were held on language checks and 19 of 41 passed both editors. gate595.py withholds Danish 310 because of unsupported categorical claims about corrosion, chloride exposure and concrete performance. register595.py verified 18 other rows. repair596.py replaces the dialogue with an architectural design discussion retaining the title constraint. Both editors accepted it, and verify596.py and register596.py confirmed the live slot. The initial registration script checked the wrong predecessor suffix and stopped before modifying the gate. The corrected script preserves both 585 and 587. None of these staged counts is a verified manifest gain yet.

### ARC question review, December 18, 11:13 CET

pool597.py located 209 unused science candidates with application-related vocabulary. The sample included malformed questions and direct recall, so the filter alone cannot establish ARC Challenge suitability. science599.py, science600.py and manual602.py reviewed entries 256–290 of qasc-pending221.txt and retained ten. Of four rewritten questions in arc601.tsv, two passed reversed blind solves and both editorial checks. verify601.py and check602.py confirmed 274 projected placements including all twelve additions and preservation of previous pins. This projection precedes full screening.

science598.py launched 320 fresh grade 5–9 applications across 64 topics using audit_pipeline. science_gate598.py reconstructs drafts, keys, independent answers and reviews, then requires a manual decision bound to the exact row. The first ten dual approvals all failed manual review, including a comparison missing the second month and two overlapping eclipse answers. Do not count this stream from model votes alone. Integration into qasc_gate27.py is pending a suitable approved set.

Round 40 yielded its screen lock to the scheduled refresh. After the refresh finished with 457,734 lexically clear candidates, the audit advanced to coqa_live_check.py at 11:12 CET.

### ARC revision experiment, December 18, 11:17 CET

The first 26 manually inspected science598 dual approvals were withheld. Common issues included equivalent choices, insufficient controls, unrealistic distractors and explanations that restate the result. arc603.tsv and arc604.tsv contain ten directly authored replacements after removing close prior templates and a weak item. Four of eight from 603 and neither of two from 604 passed reversed blind solves and both editors. verify603.py integrated only the four successes. science608.py retained two of entries 291–300. check609.py confirmed 280 distinct projections with previous assignments intact. The six additions still await downstream screening.

repair606.py separately tested explicit reviewer objections on ten other rejected drafts. gate606.py binds each revision to its original digest and checks the new votes. Seven passed both models but finish606.py confirmed zero manual approvals. One revision repeated the same equivalent options (twice as much in case two and half as much in case one). Keep these revisions out. Direct authoring yielded more candidates in this small, nonrandom comparison.

### Danish idiom evidence and cross-batch screening, December 18, 11:22 CET

idiom610.tsv proposed 60 expressions. Of 24 distinct after filtering, 22 appeared in at least two collections and four documents, nine cleared the initial semantic comparison and six passed both definition checks and manual review. mine611.py searched the local DanNet inventory for further expressions, including literal collocations requiring manual filtering. idiom612.tsv provided 50 more glosses, 29 distinct and attested. Of 23 passing initial similarity checks, twelve passed both teachers. attest611.py recovered usage contexts from two collections per screened expression. manual613.py excluded two weak definition pairs and a cross-batch match at 0.9248 between “komme ned på jorden igen” and “komme på benene igen”. The two batches had been checked separately against the existing inventory, making the additional comparison important. register611.py and register613.py increased direct placements from 115 to 130. verify613.py confirmed distinct slots and maximum cosine 0.8154 among all fifteen additions. They still need a later full audit.

checks615.py confirmed that the current semantic snapshot contains pro512 slot 6088 and recover576 slot 1014 with their expected UID suffixes and no flags. Both cleared held and internal similarity. Manifest confirmation is pending. Separately, manual614.py held 23 additional science drafts, including three variations on melting ice in a sealed flask.

## Round 40 and symbolic review on 2026-12-18

Manifest 1102c33dea19 contains 446,938 provisional rows across 446 cells, with 261 cells full and 53,416 slots remaining. Both previously pending recoveries above are confirmed by file, row and UID. The net increase of 110 includes 112 additions and two within-C similarity removals. A shuffled pass without replacement at 64 prompts per update would require 6,984 updates including the last 26 prompts. The full target still requires 7,819. See [sampling assumptions](mimir-benchmax-c-audits.md).

proof619.py checks equivalent arithmetic for 17 English parents and nine existing translations. register619.py verified another 20 of 24 revised translations, eleven Swedish and nine Danish, including checks on daily movie duration and prey counts. The mmlu620 cohort retained nine of 25 candidates. These additions await screening and manifest reconciliation.

## Science review on 2026-12-18

science621.py and science622.py reviewed records 301 through 325 of qasc-pending221.txt. Four passed. check622.py confirmed all four in the 284-row projection with distinct slots and all earlier assignments intact. The other 21 included competing valid explanations, uncontrolled comparisons and weak distractors. For example, reduced light transmission alone cannot distinguish reflection from absorption.

arc623.tsv replaces eight rejected science598 drafts. compare623.py identified close templates for three initial drafts about shadows, rail expansion and winches. Rewriting these reduced the highest word unigram and bigram TF-IDF similarity across this batch against the four science task inventories from 0.401 to 0.150. Both teachers must solve each replacement with reversed choice order between teachers and approve its editorial quality. finish623.sh runs verify623.py after the review process ends, requiring eight receipts and preserving all prior placements. Full cross-task screening and manifest inclusion remain separate checks.

verify623.py completed with four approvals, two failed solves and two incomplete response pairs. The projection now has 288 distinct rows, preserving prior assignments. Only the four dual approvals were registered.

## Instruction and MMLU-Pro review on 2026-12-18

instr624.py found 71 fresh instructions against 1102c33dea19. Both language tests flagged five Luxembourgish pairs. Of 66 reviewed pairs, 27 received two approvals. The initial gate625.py count of 27 is superseded by 26 after manual inspection found German slot 407 used NACHTEN instead of NÄCHTE and promised immediate sleep benefits. repair628.py rewrote both sides around overnight train travel with the same uppercase check. Both teachers accepted the replacement. verify628.py and register628.py verified it against live slots and registered it separately. The original UID remains excluded.

pro_replay626.py and pro_review626.py produced 70 new candidates after excluding previous cohorts. Of 49 dual approvals, 25 remained for manual review after slot, stem and similarity checks. manual627.py kept eight. Examples of errors missed by both models include a purportedly normalized density integrating to one half and two numerically identical monetary choices with different units. register627.py registered seven primary proofs and one extra placement. check629.py found six expected identities in the earlier screen and none in the round 40 provisional manifest. All additions still require full screening and reconciliation.

## Faroese math review on 2026-12-18

school630.py and school631.py prepared 15 translations across restaurant bills, yarn, simple interest, file counts and fish counts. Divvun corrected the restaurant plural to skamtar. Baseball translations were dropped because the spelling suggestions did not reliably preserve the sport. numeric632.py recomputes answers from translated quantities and language markers using exact fractions, separately from the English solution and expression checks. All 15 passed. Both Gemmas accepted four restaurant bills, three file counts and two yarn problems. verify632.py verified the nine parent identities, arithmetic proofs and free Faroese slots against 1102c33dea19. All nine still require full screening. fo633.py froze the remaining English parent pool after excluding prior staged slots. Of 248 candidates only two were absent from fo461.json, so reusing the existing parent search alone will yield few new families.

See [candidate rechecks](mimir-benchmax-c-rechecks.md) for subsequent verification.
