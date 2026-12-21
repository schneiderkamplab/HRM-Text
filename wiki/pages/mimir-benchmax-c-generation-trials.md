---
type: Plan
title: Mimir BenchMax C generation trials
description: Candidate filtering, matched generation experiments and verification from round 48.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-18
confidence: high
---

# Mimir BenchMax C generation trials

This continues the [rechecks record](mimir-benchmax-c-rechecks.md) under the [Set C plan](mimir-benchmax-c.md). Scripts and receipts are in `logs/analysis/mimir-benchmax-a-v1/set-c/`. Only stable manifests with verified hashes count as provisional coverage.

## Early screening on 18 December

early815.py indexes 650,784 prompts using the cross746.py task scope. test816.py checked the frozen index against wave 10 and the initial MMLU-Pro drafts. At a cosine cutoff of 0.25 it would flag 33 of the 39 retained MMLU items, including unrelated questions. Even at 0.65, division by zero matched a remainder question. Keep the existing manual comparison route for MMLU. In the separate Pro trial, defer drafts scoring at least 0.45 before solver calls, retaining their text and neighbor for review. A frozen index cannot replace full screening.

equivalent817.py compares simple numerical alternatives using exact fractions. It detected the equivalent 1/8 and 2/16 distractors in pro-flex row 2361, absent from the live projection and round 47 manifest. The same check catches 0.5R and R/2 in trial row 3633. It does not cover arbitrary algebraic expressions.

trial818.py tests 26 matched pairs with numbered alternatives in both arms. One prompt additionally asks for a realistic case with two observations. check820.py confirms assignments are separate from trials 797 and 803 and replays votes, numbered tags, early checks and blind decisions. compare813.py held all three earlier blind matches at the existing Pro similarity cutoff.

## Numbered alternatives and registration

All 30 trial803 pairs completed. Repeated ALT tags had 16 format or count failures, six dual approvals and 53 requests. Numbered tags had four such failures, 11 dual approvals and 82 requests. This improves initial approvals per 100 requests from 11.32 to 13.41 in a small sample. It does not measure final retained yield.

compare821.py found two of the next 11 blind matches below the existing Pro cutoff. Direct row lookup initially appeared to show both slots free. register822.py caught that synthetic-main file offsets differ from task slots. Slot 5918 was occupied. rematch823.py found 5340 matching subject, course, option count and answer position within one token of target length. gate822.py replays both items without changing their prompts or answers. replay824.py verified the source projection across 2,331 unique UIDs and slots including 4422 and 5340. Both still require global screening.

## Additional registration and course coverage

The final 69 trial797 pairs yielded 13 initial approvals from 119 requests for controls and 19 from 147 for guided prompts. Each arm had 33 format or choice-count failures. compare825.py checked the first 14 blind matches from MMLU wave 11. wave827.py holds 4467, 576, 2493 and 9687 because of similar inradius tasks, a matching valve passage, a natural deduction exercise and a lexical giveaway respectively. mmlu827.py validated the ten remaining review records and rejected altered votes. They await the publication cycle.

compare826.py checked four further Pro matches. gate829.py retains 4661 and 6944 from trial818. Slot 6944 was already occupied. rematch829.py and register829.py replayed the same prompt and choices at matching slot 1277. replay830.py verified 2,337 distinct projection slots, including the two earlier trial rows and these two additions.

trial831.py uses 160 new authored topics in ten courses with numbered alternatives, the early overlap check and a request for two sentences of explanation. The choice of case prompts is exploratory while trial818 is incomplete. This run explicitly excludes occupied synthetic-main task lines, earlier trial plans and remapped slots. check833.py checks the plan and votes. The assignment set is separate from all three earlier Pro trials.

## Serbian and Bosnian instruction review

Manual inspection of the first eleven pending rows in short834.txt found errors despite dual approvals. Examples include an omitted letter-count constraint, conflicting arrival times between two responses, malformed spellings and grammatical case errors. The repairs retain the original instruction signatures and slots. Ferry exercises give hypothetical rules explicitly to avoid presenting invented schedules or passenger rights as facts.

verify834.py confirmed three of four replacements. verify835.py confirmed four more. verify837.py confirmed three new ones plus a rewritten two-speaker dialogue for sr161 after the first revision failed. register837.py checked all four against current slots, bringing the instruction recovery ledger to 357 accepted and 356 live. All eleven revised rows are registered pending global comparison. The outstanding 51 entries in the original review packet are still unassessed.

The final trial818 counts from paired828.py were eight initial approvals on 61 requests for controls and three on 66 for case prompts over 26 pairs. The case requirement did not improve initial yield here. The separate 160-item trial had already started. Do not extrapolate its results to other courses without checking retained counts.

confirm840.py verified all eleven replacements together against the current slot map, exact revised prompts and witnesses, unique prior UIDs and manual holds. compare836.py excluded 3904 and 2426 for close prior questions and held 124 for passage similarity. compare838.py checked a further eight. wave827.py now covers 26 retained wave 11 drafts after blind review and comparison. mmlu827.py verified the original two approvals and rejected a changed vote for all 26. The publication count was still zero at 13:51 CET.

compare839.py retained the free-rider and attentional capture items 4056 and 4457 and held two further physics examples. register841.py and replay842.py verified the six new Pro trial placements across 2,353 distinct projected slots. result842.log confirms all 1,101 qa757 replacements in snapshot 972f4d7c cleared the lexical flags and both semantic comparisons. The full manifest is still pending.

## BBH geometry diagnostics

geometry843.py located all 1,000 component questions from the current 250 SVG packs in the semantic token cache. Thirteen questions extended into a second chunk. In 355 of 1,013 chunks the nearest other pack contained a nearest chunk with a different shape label. In every pack at least one chunk scored at least 0.90 against another pack with a different shape label. This limits the meaning of language similarity for SVG but does not establish that any individual match is safe to release.

geometry844.py tested eight ways to describe the path classification task. styles845.py defines 36 contexts for reading the SVG, including plotting, tactile drawings and captions. plan845.py tested complete packs, keeping the four questions in each pack consistent and requiring each component to fit a single embedding window. Of 36 trials, 35 cleared a local 0.895 limit against the full cache and other selected packs. This is a feasibility sample biased toward shorter paths. Paths, choices, answers and the global screening threshold are unchanged.

verify846.py checked all 3,896 BBH packs and 15,584 distinct component questions after the 35 changes. It separately verified exact and normalized signatures, both shape solvers, displayed options and labels, and absence of displaced provisional UIDs. local847.py replayed the 35 edits independently. install846.py registered geo_gate845.py for subsequent screenings. Round 48 predates the changes.

At 13:56 CET the wave 11 publication cycle superseded the earlier zero count. mmlu827.py replayed 25 of the 26 reviewed items in the published ledger. The remaining cuttlefish question conflicted with a synthetic-main item at 2918. rematch848.py preserves its UID, options, blind response and reviewed answer and validates both the original profile and same-course, same-label slot 2694. install848.py checked rejection of duplicate UIDs, occupied slots and blocked items. Future stream launches reserve this slot. The current generator already in memory can still claim it, in which case the alternate placement yields to the primary ledger. Verify actual placement after refresh.

## Round 48 and longer SVG paths

delta849.log verifies 447,544 provisional UIDs in snapshot 972f4d7c, with 519 gains and zero losses. These are 413 TriviaQA, 75 NQ, 11 Faroese symbolic math, ten MMLU, seven ARC, two MMLU-Pro and one MBPP+ row. The count predates the SVG changes.

plan849.py evaluated the 40 longest packs using the same 126-token windows and 108-token stride as semantic_full.py. Of 194 chunks across those packs, all chunks of 36 packs passed both local comparisons. verify849.py rechecked 71 changed packs including the first 35. plan852.py then tested the remaining 179 packs using a bank of drawing tasks and contexts. Of these, 89 passed the local cache and cross-pack thresholds. verify852.py replayed the complete set of 3,896 BBH packs, including 160 revised geometry packs. install852.py registered them for future screening. The other 90 remain unresolved and no semantic exceptions were added.

compare850.py held MMLU row 4337 as a near repeat of an angle bisector question and 3006 as underspecified. mmlu827.py verified 37 wave 11 drafts, of which 31 were then in the primary ledger. compare851.py retained the ceramic chronology question 5984. replay854.py verified all seven Pro trial placements across 2,371 unique projected rows.

## Completion of the geometry replay and arithmetic trial

The unresolved count above is superseded for local replay. plan855.py, plan856.py and plan858.py found distinct natural SVG requests for another 30, 58 and two packs respectively. verify858.py checked all 250 packs with both geometry solvers, including normalized signatures against the held-out inventory. install858.py registered them. Round 49 loaded only the first 35. The remaining 215 require a later global screen.

replay863.py verified 2,381 unique projected Pro rows including placement 7164. mmlu827.py verified 44 wave 11 drafts with 31 in the primary ledger at replay time. At 902 ordinary and 79 topic attempts in wave 11, dual approvals per 100 requests were 4.55 and 3.98 respectively. Topic cues cut repeated drafts to 4/79 from 240/902 but have no established advantage in yield per request.

plan864.py extended the 20-pack arithmetic pilot to all 250 packs. It screened questions against the vector cache and every earlier selected pack at 0.895. Only 108 passed. arith_gate864.py removes the exact request and checks the full previous prompt byte for byte, re-evaluates the expression with two parsers and preserves the answer. verify864.py checks for shared halves, algebraic equivalents and token distances against A+B and within C. These local screens do not establish global acceptance.

Of the first 16 numbered-format failures in trial831.data, seven had a complete fresh TOPIC block after an earlier solution. trial865.py takes only a whole final block with strict field order, binds it to the original record digest and repeats parsing, independent solving and both reviews. Partial corrections cannot supply fields. check865.py also requires blind review before a candidate can move to overlap review.

verify864.log confirmed all 108 revised packs in a replay of 3,896 unique BBH packs and 15,584 distinct component questions. install864.py registered them after round 49 loaded. The first seven complete revisions cost 15 additional requests, four passed both teachers, and blind review held one for inconsistent physical units. compare867.py checked the remaining three against 651,094 prompts. The unchanged 0.25 Pro cutoff held 5374 and 3897. register867.py registered the chord-length item 4848 for global screening. Count this as one incremental candidate from seven recoveries, excluding original generation costs. This small recovery sample is insufficient to predict overall acceptance.

## Precision check order and arithmetic follow-up

cohort866.py found all 35 geo845 packs in snapshot 88d8a51d clear of the screen flags and both 0.90 cosine checks. Provisional admission still requires a stable manifest.

Across waves 10 and 11, 324 MMLU attempts ended at the 26B precision check after generation, independent solution and editorial review. Precision686.prepare uses only the subject and prompt. order869.py assigns half of ordinary wave 12 attempts by seeded coin flip to run that check immediately after placement. The paired topic experiment retains its original order. test869.py exercised eight mock paths including each editor rejection in both orders. Rejection by the 26B precision editor uses two calls instead of four on the early path. Accepted drafts still need all five calls. Early review can cost more on blind failures. rates870.py reports measured requests per draft and accepted drafts per hundred requests. No efficiency gain is assumed. The order trial is specific to wave 12.

Wave 11 replay now covers 45 checked MMLU candidates including 6127. compare873.py held Pro 8137 above 0.25 and register877.py admitted 3316 for screening. The arithmetic follow-up uses the full earlier selected vector set before testing each new pack. plan871.py selected 77 additional packs that passed verification and were registered by install871.py.

plan875.py and plan878.py selected the final 61 and four arithmetic packs. Both full replays passed and install875.py and install878.py registered them for later snapshots. joint880.py independently extracted the 1,000 expressions from all 250 revised prompts, verified the demonstration and target answers, and compared the unadorned expressions to held-out and internal neighbors using the arithmetic checks. No global acceptance is implied. replay879.py verified 2,394 distinct Pro placements.

## Round 49 and language repairs

audit884.log verified 447,618 provisional rows in snapshot 88d8a51d. The 77 gains were 35 geometry, 25 MMLU, seven Serbian and four Bosnian instructions and six Pro questions. All three losses arose from within-C similarity above 0.90. conflicts891.py inspected the pairs. hold892.py withholds MMLU 4380 (simpler root sum near math-stock 2076), Pro 3496 (dream attribution duplicates Pro 2222) and MBPP+ 179 (sliding window averages near MBPP 185). These deliberately vacated slots still need fresh examples. Recheck admission of the three older rows in the next stable manifest.

repair886.py through repair889.py rewrote seven further instructions and witnesses. Bosnian 305 failed one teacher on the first attempt and passed with the revised school magazine prompt. All seven passed the native instruction scorer, both Gemma reviews and live slot replay. register889.log reports 364 recovery records and 363 live placements across the full recovery series. The new rows are pending global screening.

Wave 12 started at 14:16 CET. The order trial is live. wave895.py and mmlu895.py keep candidates out of the verified set until blind review and pinned overlap comparisons are complete.

verify893.py replayed the source inventory and confirmed that exactly the three earlier members of the six conflicting UIDs are projected. compare894.py held optics 4249 and admitted continuous voltage 3942. replay896.py verified 2,406 Pro placements. The first two manually checked wave 12 questions passed the comparison against 651,094 prompts, pending ledger publication. For Serbian 309 the replacement asks for an in-person passport check at reception instead of a copy by email. Both teachers accepted the rewritten prompt and witness.

## Quantitative MMLU-Pro and code checks

trial899.py started a 160-item comparison on disjoint slots in ten quantitative courses. courses899.py pairs by course and nearby target length, balances the two teachers and randomizes the additional instruction to design backwards from an exact numeric solution. check899.py verifies pair assignment and votes. rates900.py separates all completed requests from paired results. Compare yield only after blind and overlap review. compare901.py held MMLU 4943 near another circadian question. Six wave 12 questions have now cleared the pinned comparison stage.

For MBPP+ 179 and 359, design902.py introduced two exercises with independently derived expected results. One teacher rejected both initial packets and both reformulated prompts. diagnostic906.py ran the revised prompts' two independent solutions and reference implementations against 83 lap record cases and 78 spool eviction cases including mutation and strict return type checks. Two defective implementations per task failed. review907.py added explicit worked examples and labelled fields. accept908.py preserved prior verdicts and required two approvals on the expanded packet. Only lap_credits passed. install905.py registered it at 179 and verify909.py replayed 287 unique projected MBPP+ slots. Leave 359 vacant. This change came after round 50 began.

## Round 50 intake and Faroese repairs

All 250 geometric and 250 arithmetic packs were present without lexical flags at round 50 intake. This is a replacement of prior versions and does not increase the number of BBH slots. The semantic search and manifest verification are separate gates.

failed910.py selected failed translations with an unchanged provisional English parent and no approved Faroese translation. The first 50 new translations passed the full Divvun checks, exact arithmetic, operation shape and parent checks. audit920.py replayed 20 dual approvals, 12/12 for family 8 and 8/9 for family 41. Families 175, 161 and 97 had no passes in 29 attempts. school919.py revises those three families while school918.py targets six others. Divvun rejected the original compound for cream cheese. Describing the spread as smyrjiostur úr róma cleared the check for ten more questions. launch918.log confirms 41 distinct candidates with matching provisional parents before review.

compare912.py held the final trace item from trial831. Of 160 drafts in that experiment, the 26B generator had 9 blind passes in 216 calls and the 31B had 5 in 221 calls, before overlap review. compare913.py and register916.py retained 3529 from trial899. replay916.py verified 2,422 projected Pro rows. compare914.py held the land bridge item 10073 and mmlu895.py verified 14 checked wave 12 rows, pending ledger publication. yield917.py joins the per-request trial assignments, teacher approvals, digest-bound blind results and pinned comparisons.

compare921.py held 3666 and 7045 above the Pro cutoff. Also withhold 5097 despite its 0.203 score because C already contains a reorder point question with the same core calculation (UID prefix 034369668a85). Do not register build923.py's automatic selection. compare922.py cleared two further MMLU questions and brought wave895 to 16. At 243 ordinary and 218 early attempts, each arm had seven overlap-reviewed keepers on 580 and 381 calls respectively. These preliminary counts exclude the paired topic study. school918.py handles comma grouping in the truck capacity values. launch919.log verifies 29 rewrites of rejected rows from school911, all with valid English parents and no occupied provisional Faroese slots.

cohort924.py confirmed that all 250 geometry and 250 arithmetic packs cleared both global semantic comparisons in round 50 snapshot 20fc6c52. The snapshot contains 470,752 prompts with 4,661 internal flags and 1,530 held flags across the full inventory. The provisional manifest must still verify source proofs.

## BBH translation error pilot and wave 12 results

bbh925.py identified 933 unscreenable original language packs in snapshot 20fc6c52. The 250 original translation-error packs contain only 259 unique question strings across 1,000 positions because they share nine demonstrations. Do not retain repeated examples. pairs926.tsv contains 24 new German sentences, faithful English references and explicit single-span changes covering the six production categories. Only the German and erroneous English are displayed. match927.py measured maximum cosine 0.7971 to the cache and 0.8154 internally. Both teachers must independently solve the item in opposite choice orders. Five failed that test. Seven passed the initial dual editorial review. review928.py retained both earlier verdicts and supplied structured evidence of the intended edit for the 12 editor disagreements. Nine passed both reviews with this evidence. trans_gate929.py pinned the evidence and install930.py replayed 1,045 language placements, replacing four previously unqualified packs with the 16 unique components while preserving target letters. The four await global screening.

generate931.py is a follow-up trial with 120 topics. run932.sh waits for all 120 receipts, then performs local semantic checks, reversed blind solves and structured reviews. Manual bilingual review and slot placement still follow these gates.

Wave 12 ended with 423 ordinary requests for drafts and 401 early-check attempts outside the paired topic study. Ordinary consumed 954 calls for 32 teacher passes, 11 blind passes and nine retained comparisons. Early used 680 calls for 25 teacher passes, 13 blind passes and 11 retained comparisons. For the 72 paired controls and 72 topic drafts the respective retained counts were two and three. These numbers are pre-publication. compare933.py held 8136 and 8021. The small final counts justify further testing. wave935.sh queues wave 13 behind the existing continuation lock and applies early screening to its entire wave. The original wave 12 assignment remains replayable.

## Round 50 manifest and translation follow-up

cohort937.py and lost388.py verified 448,113 provisional UIDs in 20fc6c52, up 499 and down four. All 500 revised arithmetic and geometry packs are present, including 465 additions. Two wave 10 MMLU rows disappeared after synthetic slots entered the rebuilt ledger. recover940.py replayed the independent receipts and recover941.log confirmed 13122 and 3233 on the existing recovery path. rematch940.py placed 6127, 1211 and 3540 in available slots matching subject, label and length requirements. Those slots are reserved in stream693. hold942.py withholds Pro 4085 and MBPP+ 109 because they duplicated the reasoning of Pro 1560 and MBPP 147 respectively. Global readmission remains unverified.

Trial 931 generated 120 drafts, with 96 reaching the local similarity test and 93 passing it. Of 58 approved by both teachers after reversed blind solving, manual943.json retained 28 after reading the bilingual sentences and edits. Frequent issues were unnatural literal translations, additional omissions, implausible scenarios and adjective substitutions that also qualified as antonyms. trans_gate944.py binds the generator receipts, review bank and manual decisions to the seven new packs. install945.py verified 1,045 language placements including all 11 revised packs. Trial 934 added two Pro placements after comparison. replay936.py verified 2,441 Pro rows and mmlu895.py verified 25 checked MMLU rows including 23 published.

Trial 947 tests 240 shorter translation drafts with category-specific editing guidance from build947.py and themes946.py. Use rates952.py to compare with trial 931 through manual review. Parsing alone overstates usable throughput. For the independent pronoun bank refer953.tsv, match954.py compares against the cached corpus and other drafts before packing. Neither trial counts toward coverage until the full manifest check passes.

Trial 947 parsed 209/240 drafts (87.1%, versus 96/120 in 931) and retained 191/240 through local similarity (79.6%, versus 93/120). The smaller gain after screening matters for throughput. manual951.py records bilingual review by bank index and UID. Of 24 deliberately ambiguous pronouns in 955, both solvers agreed on 19 but only one passed both editors. Fresh mixed trial 958 clarified that two equally natural readings justify the ambiguity label. Thirteen of 24 passed including seven ambiguous keys. Composition changed, so this does not isolate a rubric effect. refer_gate961.py pins three banks of receipts and cross-bank similarity scores, consumes 32 distinct examples in eight packs and excludes the distributive “each” example. install962.py checked slot availability. gate957.py retained two of seven Pro candidates after holding an inverse motor-efficiency problem and an elementary attendance problem in addition to the three similarity failures. replay957.py verified 2,457 distinct projected Pro placements. These additions await global screening.

Trial 947 finished with 133 dual approvals among 191 screened drafts. manual951.json documents all 133 assistant reviews and retains 82/240 (34.2% versus 28/120 or 23.3% in 931). Different topics prevent a causal interpretation. Common failures included additional missing details, unnatural timing and literal English. Berlin and green recurred as substitutions. build963.py excludes them as target replacements, uses 80 examples once across 20 packs with four error categories each and reserves two. install964.py replayed 1,045 distinct projected language placements and checked disjoint replacement keys. Trial 966 tests 120 fresh topics with explicit alternate cities and colors, matching against both previous trial banks in match967.py. These checks precede the global manifest audit.

compare969.py screened eight more blind matches. gate971.py retained 5584 and 7890 and replay971.py verified 2,466 projected Pro placements. Trial 899 format failures often contained a complete revision. trial970.py extracts only an independently complete final block when exactly two TOPIC headers occur and the first starts the draft. It never joins partial solutions. Some signed choices also collide under punctuation-insensitive keys. trial972.py spells out positive and negative for a restricted numeric grammar, conservatively rejecting equal Decimal values. Both recovery trials derive from previously failed drafts only, preserve trial899.data and repeat blind solving, two editorial votes and assistant review before cross-corpus comparison. check970.py and check972.py reconstruct the candidate from its original draft. Keep recovery separate from the matched generation comparison.

Completed rates900.py comparison before overlap checks. Both arms had 18/80 dual approvals. Assistant blind matches were 16/80 for standard prompting versus 12/80 for backward design at 188 versus 187 requests. Transport failures differed (2 versus 8). This does not support switching defaults.

Trial 966 screened 96/120, obtained 82 dual approvals and kept 47 following bilingual review (39.2%). The earlier 947 batch retained 34.2% with different topics. build976.py selects 11 four-example packs with one or two targets per error type. install977.py verified 1,045 projected language placements and checked prior replacements for collisions. Three examples remain unused. Trial 979 starts another 120 topics with extra guidance on preserving time expressions, a recurring second error.

Revision recovery 970 produced 22 dual approvals from 27 complete second drafts. After assistant checks and compare973.py and compare975.py, eight recovered placements passed the 0.25 lexical cap and manual neighbor inspection. gate974.py adds a separate original accounting question. replay982.py verified 2,481 projected Pro rows. No projection counts toward verified coverage until the next complete global screen and manifest replay.

Round 51 snapshot 1c6fe5ee verified 448,167 provisional UIDs, with 59 gains and five losses. conflicts938.py traced all five displaced Faroese butcher problems to a new shopping question, slot 1240. The problems have distinct contexts despite their similarity scores. school986.py rewrites the shopping question with the same amounts, arithmetic and parent. prepare986.py, parent986.py, both reviewers and verify989.py passed. install989.py supersedes just the prior UID in school_gate64.py. Global rescoring is still required.

MMLU wave 13 started under wave935.sh. wave984.py and mmlu984.py require blind decisions, pinned comparisons and dual precision votes. The first 17 answer matches yielded 12 candidates after removing close cases including identical heat engine parameters and polygon tiling. Publication remains separate.

Trial 983 redundantly reviewed all 12 prior revisions from 865. replay990.py caught the duplicate stem at 4848 despite a different destination slot. Both trial 990 registrations were removed. replay992.log verified 2,493 projected Pro rows with the existing gates. Use prior993.unseen on proposed revision text before scheduling any further recovery. Its regression check reproduces all 12 overlapping drafts from the two independent extraction paths. Slot availability alone cannot establish novelty.

Wave 13 early attempts included nine topic repeats in twelve conceptual physics attempts and eight in nine high school statistics attempts. Wave 14 is queued behind the same mmlu-continue22.lock via wave995.sh. course995.py supplies 12 fresh cues in each of 12 subjects. Adjacent length profiles within a subject are randomly assigned cue or control using a fixed seed, both with the same author and precision-first review. paired999.py counts only finished pairs and checks treatment receipts. Its --dry simulation used 118 pairs on wave 13 slots and is not an observed result. wave984.py has 22 checked wave 13 candidates of which 17 were published at this check. Manual comparisons held a clinical duplicate despite 0.239 lexical similarity and a collagen question after a related neighbor surfaced for another item.

Translation trial 979 yielded 108 parsed drafts, 90 locally clear, 69 dual approvals and 38 manual passes out of 120. That 31.7% rate is below trial 966 and does not establish a gain from the extra time-expression guidance. trans_gate997.py uses 36 in nine packs. install998.py confirmed 1,045 projected placements before global screening.

## BBH adjective replacements and MMLU handoff on 2026-12-18

Round 51 retained all 172 prior order655, order688 and order726 packs. The 78 remaining bbh-language hyperbaton rows were outside the verified manifest. order1000.py generated 1,792 new candidates with category inversions and excluded copying the stem order as an answer. select1001.py compared question vectors against the global cache, 688 earlier components and one another. It selected 691 at cosine below 0.895. continue1003.py obtained 598 dual approvals after reversing options for the second solver. Of 476 assistant-reviewed candidates, 377 were retained for packing. order_gate1006.py pins the receipts and marks and preserves the 33 A and 45 B target letters. check1008.py checked the 312 selected components against option word sets after article removal and validated every inversion. install1009.py replayed 1,045 language rows. verify1011.py checked all 250 projected adjective packs with 1,000 distinct questions and unordered word sets, mixed demonstration labels and four distinct nouns per pack. Only a later global audit can establish coverage of the new 78.

Wave 13 returned 77 accepted drafts before manual and overlap gates. Logged exclusions included 363 initial precision rejections, 318 repeated topics and 143 profile mismatches. Wave 14 remains isolated through wave1012.py and mmlu1012.py with no automatic admissions.

## BBH sports and round 52 on 2026-12-18

The original 250 sports packs had only 259 unique components. Of these packs, 218 remained in bbh-language and outside the verified set. sports1014.tsv and sports1019.tsv combine two distinct lists of 100 athletes with compatible and incompatible actions across ten disciplines. actions1023.txt supplies another 100 actions. The four selection passes use the full vector cache and preceding selected components at cosine below 0.895. All retained samples need two correct blind yes/no responses and two editor approvals. Of agreed no keys in 1016, 17/268 passed editorial review. The revised editor in 1021 checks athlete and action disciplines separately and retained 171/191 agreed no keys with different athletes. This is not a controlled comparison. Rejected samples remain excluded. Of 1,420 reviewed candidates, the four runs approved 222, 288, 274 and 197 respectively. sport_gate1033.py pins all votes and similarity files. audit1035.py checked 872 unique athlete-action combinations, 197 names and 196 actions. Both answers occur across every discipline. install1034.py replayed 1,045 language placements including the 218 replacements with original 152 yes and 66 no targets. Global checks are pending. The 32 other sports slots require separate accounting.

Wave 13 completed with 29 reviewed passes. Two were displaced by synthetic-main slots 6131 and 1069. rematch1018.py checks receipts, subject, label and full profile before offering 6125 and 1060. Wave 14 started under wave995.sh. At 37 complete pairs, cues reduced repeats from 23 to two but first-editor failures rose from 11 to 31. Two versus one dual approvals do not establish an acceptance improvement. compare1029.log found an exact MMLU and Pro chemistry duplicate, held at 3040.

Round 52 snapshot c5cdc99d verified 448,238 provisional UIDs with 76 gains and five MMLU losses. The new Faroese 1240 passed, but check1036.py shows a second version at 1944 is now the closest match for all five excluded butcher problems. The earlier substitution did not restore those five.

school1037.py rewrites slot 1944. Divvun, parent1037.py and both editors passed. install1038.py checks identical parent, expression and answer before superseding only the earlier UID. verify1038.py confirmed unique projection. Recheck all six affected slots against the next snapshot.

## Throughput and remaining work on 2026-12-18

From 05:20 to 15:18 CET the verified provisional inventory rose from 440,943 to 448,238. Standard MMLU and DFM MMLU-Pro together rose from 2,308 to 3,052, leaving 19,211 of the 52,116 open slots. Forecast these separately because the overall rate includes large one-time repairs.

recover1039.py and install1040.py replay the five displaced MMLU placements with earlier proofs. The other 32 sports slots included six retained, two similarity losses and 24 empty slots. sport_gate1046.py pins 26 replacement packs from 278 reviewed candidates. install1047.py checked 1,069 unique language placements. These repairs await global verification.

Wave 14 had 114 matched pairs. Topic cues cut repeats from 69 to three and increased dual approvals from five to 12, costing 255 versus 176 requests. First-editor failures rose from 34 to 87. These counts precede independent review and overlap screening. wave1049.sh queues wave 15 under the continuation lock with reshuffled cues and seven extra protected placements.

audit1053.py verified 250 sports packs with 1,000 distinct normalized questions including demonstrations. This only establishes internal uniqueness. Wave 14 ended with 929 recorded attempts and 73 dual approvals. Blind review and nearest-neighbor inspection retained 32, including 31 in the approval ledger. Slot 6656 lacks a free profile match. compare1048.log caught a vitamin K paraphrase of held-out nutrition item 2358 at lexical score 0.868. paired1054.py found five cued versus two control passes in 114 matched pairs after these checks. This small count still precedes global screening. install1051.py extends the same review and proof requirements to wave 15.

## Precision and sarcasm pilots on 2026-12-18

Wave 15 reached 41 dual approvals and 180 first-editor rejections by 15:32 CET. compare1052.log and compare1060.log cover nine independently reviewed passes awaiting ledger publication. wave1055.sh queues wave 16 under the continuation lock. contrast1055.py pairs by subject and label, then nearby stem and option lengths. It compares a shorter prompt requiring a decisive distinction from the runner-up with the prior guided prompt, using the same generator and checks. test1055.py and paired1055.py --dry validated 361 simulated pairs on wave 15 IDs. Actual yield remains unknown.

slots1062.py found 23 provisional, 98 failed and 57 empty snarks slots at c5cdc99d. generate1058.py and review1059.py produced 120 parsed samples and 110 dual solver and editor passes. Even the garden gate item 72a1b1d52fe7 passed both despite lacking clear evidence about the hinges. manual1063.py requires an independent answer bound to the sample digest. Six of the first 16 passed this additional check. No packs from this pilot have been admitted.

Independent review of all 110 dual-approved snarks items retained 33. snark_gate1065.py pins drafts, votes, independent decisions and slots. It uses 32 distinct items across eight packs with both labels represented in every demonstration set. install1066.py verified 1,069 unique language slots after replacement. The packs await global verification. The second pilot in generate1069.py uses 120 new themes and asks for a failed expectation, two conversational reactions to the same fact and fewer stock praise cues. Use manual1072.py after review1070.py.

At snapshot c64e41f2 check1067.py found all 218 sport1033, 78 order1006 and nine trans997 packs below both semantic thresholds. This snapshot predates sport1046 and snark1065. Semantic clearance alone is insufficient for admission.

## Context and paired replies on 2026-12-18

The second sarcasm pilot parsed 119 of 120, had 113 dual passes and retained 29 independently. This falls short of 33 in the first pilot. pack1074.py tested all class counts through 120 items and reserves one A and one B in every demonstration set. freeze1075.py and install1078.py pinned seven packs. In cases1080.txt the assistant wrote pairs of positive remarks, one grounded in a success and one contradicted by a failure. Both teachers solved and approved 19 of 20 under review1081.py. This was a small hand-authored trial, with no independent assistant vote on its own writing. install1084.py projected four packs. Both installs checked all 1,069 language placements. Global screening is pending.

Wave 15 produced 74 dual passes and 27 retained after review. One of the 27 lacked a ledger placement. rematch1086.py and install1087.py validated the 9724 to 9883 fallback with the same subject and label and the original profile checks. Reserve 9883 in future generators. Wave 16 started at 15:38 CET.

Round 53 c64e41f2 verified 448,576 provisional rows, up 346 and down eight. check1067.py matched 218 of 218 sport1033, 77 of 78 order1006 and nine of nine trans997 against the verified manifest. The earlier threshold result for order1006 does not establish full admission. Seven MMLU and one BBH UID left the manifest.

lost1088.py traced the seven MMLU losses to synthetic-main occupying the same slots. Three UIDs were still present in the snapshot but absent from the live approval ledger. recover1089.py replays six original receipts and the previously checked 3540 to 3536 rematch, and checked all seven against c5cdc99d. install1090.py added the proof and fallback. Seven of seven appeared among 131 restoration candidates. The BBH loss at order688 slot 3115 is flagged similar-C. Round 54 began at 15:41 CET.

## Preventing displacement on 2026-12-18

Superseding the blanket synthetic-main slot exclusion for future appends, mmlu_ledger.py pins the 8,307 prior standard MMLU reservations in reserved1091.json. screen.py excludes standard MMLU from synthetic-main outright. New drafts there still contribute prompt and stem duplicate checks, but cannot take a slot from an unrelated approved item. Direct and moral stock retain the ordinary reservation checks. test1091.py replays original1091.py against ledger1091.py without publishing. At cutover both produced 1,686 staged rows. Injecting a new synthetic slot collision preserved the stage, while injecting an identical prompt removed the duplicate. install1092.py applied the same reservation snapshot to rematches 848, 940, 1018 and 1086 with unchanged placement counts and explicit blocked-UID tests.

Two prior rematch1018 rows needed separate recovery. install1099.py checked both against c64e41f2. Slot 6125 was reserved by a held wave 14 row, so rematch1018 now considers only unblocked ledger occupants. Slot 1060 already had a historical synthetic reservation. recover1098.py offers it through the ordinary fallback path with lower priority than filled slots. Recheck both on the next verified manifest.

At 156 complete wave 16 pairs the shorter contrast prompt had 34 dual approvals on 352 requests versus eight on 249 requests for controls. Repeats were 31 versus 52. This intermediate sample is sensitive to completion order. compare1093.log excluded repeated GDP and price ceiling items. Thirteen reviewed passes so far matched the ledger. wave1094.sh is queued for a wave 17 replication with 9883 and the recently recovered placements reserved. paired1094.py --dry checked 352 pairs on wave 16 IDs.

## Wave 16 review results on 2026-12-18

Wave 16 recorded 869 attempts for 886 planned IDs. All 105 dual approvals have independent decisions. compare1057, compare1093, compare1100, compare1102 and compare1104 retained 40 after review and neighbor inspection. mmlu1056.py verified all 40 in the ledger. within1107.py additionally compared the 46 independently matched stems within the wave. Global screening is still pending.

yield1101.py 16 and paired1105.py 16 supersede the intermediate estimate. In 338 complete matched pairs, 66 versus 18 dual approvals became 24 versus eight retained questions after 36 versus ten independent holds and six versus zero neighbor holds. There were 733 versus 532 API requests, yielding 32.7 versus 15.0 retained per thousand requests. The exploratory exact paired test gives p=0.007 before accounting for repeated analyses and missing pairs. The effect applies to the whole prompt change including the shorter guide. Wave 17 started at 15:48 with 863 planned IDs.

The wave 16 generator was live before the reservation of 9883 and placed a reviewed item there. install1109.py checked a second fallback for wave 15 slot 9724 at 9829 or 10017 if free. Reserve both alternatives in future waves. coverage1106.sh queues audits 56 through 58 under the same lock.

Trial 1103 launched 82 MMLU-Pro pairs using vacant snapshot slots, identical course, model and option counts and nearby lengths. Both use a numerical backward design. Only the treatment adds a contrast instruction. check1103.py validates the pair mapping and teacher receipts. The first two dual approvals had many physically implausible distractors and remain held.

## Numerical choices and follow-up on 2026-12-18

numeric1120.py flags mixed units, equivalent values, extreme ranges and selected decay bounds for inspection. It caught issues in 7920, 4496 and 6205 but missed implausible choices in other drafts. It cannot certify a question. Trial 1103 first independent passes 4771 and 5754 both exceeded the 0.25 lexical cap in compare1119.log. Keep them out.

items1111.py and author1112.py built eight new ten-choice Pro items, checked by exact1117.py. compare1112.log held the abstract algebra item above threshold and the chairs item for thematic overlap with an earlier C question despite 0.229 cosine in the lexical comparison. review1113.py independently requested solutions from both teachers before dual editorial review. Only 4797 passed every local check. Three candidates failed editorial review, one lacked the required solution format, and the other three failed to produce valid paired responses. freeze1118.py pins the sources, responses, placement and comparison. register1118.py installed one new item and replay1118.py checked 2,612 unique projected placements. Global verification remains pending.

At 276 matched pairs, wave 17 retained at least 20 contrast versus three control candidates, with six still pending review or search. Wave 18 uses contrast throughout and reserves 9829 and 10017 as well as prior placements. preflight1122.py checked the prompt and generator on all wave 17 IDs. wave1122.sh waits for the continuation lock.

## 2026-12-18 afternoon verification and yield

Round 54 (737fce19) verified 448,680 provisional placements out of 500,354 at 16:01 CET. Net +104 combines 65 MMLU and 45 BBH additions with losses of three Pro, two BBH and one MMLU. check1128.py and audit1134.py confirmed all 250 sports replacements and 19 sarcasm packs. protect1135.py gives reviewed 3805 and 6849 precedence over later unreviewed pro.data writes while preserving exclusions. replay1118.py checked 2,619 unique placements. Pro 1571 and 3958 remain semantic conflicts. compare1132.log excluded 5139 and 4818 above the 0.25 lexical cap.

Wave 17 finished with 853 attempts, 95 dual passes and 38 retained. On 334 matched pairs, contrast versus control yielded 65 versus 19 dual passes and 27 versus seven retained after manual and overlap checks, using 715 versus 517 requests (37.76 versus 13.54 retained per thousand requests). See paired1105.py and yield1101.py. This exploratory result supports the all-contrast wave 18 launched at 15:59.

Handwritten Danish idiom batches 1130 and 1133 started with 59 and 69 glosses. Respectively 14 and 31 were distinct, 11 and 29 were attested in at least two corpora and four documents, ten and 17 cleared scoring, seven and eight cleared dual review. manual1131.py and manual1136.py retained five and six after inspecting definitions and attestations. Holds include an overly literal reading of tage livtag med and malformed Danish in the gloss for miste ansigt. verify1136.py confirms eleven local additions pending global checks.

Wave 18 reached 78 independent decisions by 16:06. pin1142.py recorded compare1137.log and compare1142.log after reviewing three neighbors per question across 651,889 eligible stems. Seven of the 40 new candidates were held, including the epiglottis paraphrase (108), the asset disposal calculation (10386) and prism scaling (2097). mmlu1123.py replayed 29 published of 39 locally cleared including the prior six. Recheck after the ledger refresh before remapping missing items. Pro 4319 scored 0.370 in compare1141.log and remains excluded. Wave 19 passed preflight1138.py, installed wave1139.py checks and queued under the same continuation lock.

## 2026-12-18 wave 18 close

The ledger refresh resolved all ten pending placements without remapping. compare1147.log held 10345 (Çatalhöyük layout), 2266 (cube scaling) and 5539 (correlation interpretation). yield1149.py reports 829 attempts, 1,484 requests, 96 dual approvals, 61 independent passes and 51 retained, all 51 in the ledger. This is 34.37 retained per thousand requests versus 24.90 across the entire mixed wave 17. These waves have different remaining slots and the comparison is descriptive. Wave 19 started with 812 planned. Global verification remains pending.

conflicts1143.log showed Pro 6127 and 6123 repeat the zinc and liveness questions in 1571 and 3958 (within-C cosine 0.92066 and 0.90044). prune1144.py excluded the newer UIDs and replayed the older originals. compare1143.log held 4176 at 0.425 and cleared 4031 at 0.239 after checking all three neighbors and independently solving the pulse count. register1146.py installed 4031 and replay1146.py verified 2,628 unique projected Pro placements. Round 55 took its input before these changes.

idiom1145.tsv supplied 60 original Danish definitions. Fourteen were distinct and 13 attested. All six corpus checks finished. idiom1145_score.py waits on the shared semantic snapshot lock during the global audit.

## 2026-12-18 assigned Pro topics

Trial 1103 closed with 54 repeated topics and 41 format failures among 164 attempts. Across 82 matched pairs, the contrast prompt versus control yielded 15 versus 11 dual passes and six versus three independent passes at 152 requests per arm. Only 4031 survived lexical comparison. compare1151.log and compare1158.log excluded 6481 and 3825 above 0.25.

courses1150.py assigns 81 distinct numerical topics to unused Pro slots. trial1150.py keeps the final complete draft when a response contains two TOPIC sections. preflight1150.py tested incomplete revisions, extra sections, duplicate tags and consistency with prior successful parsing. The final draft still requires an independent solution, both editorial votes, manual review, lexical and global checks. compare1158.log found maxima 0.151 and 0.237 for 3553 and 4462. register1159.py installed both and replay1159.py checked 2,637 unique projected placements. The pilot is still running and neither addition has global verification yet.

Wave 19 has 25 published local passes through compare1140.log and compare1157.log. Wave 20 passed preflight and waits for the continuation lock. All three scored idioms in batch 1145 failed dual review. The corpus citations support the intended meanings but at least one independent gloss per expression was incorrect. Keep all three out.

Continued in [Set C candidate review](mimir-benchmax-c-candidate-review.md).
