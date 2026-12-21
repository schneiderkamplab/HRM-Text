---
type: Plan
title: Mimir BenchMax C round 155 review
description: Parallel semantic matching, publication proof comparison and new Set C review batches.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-20
confidence: high
---

# Mimir BenchMax C round 155 review

This continues the [round 140 review](mimir-benchmax-c-round140.md) under the [Set C plan](mimir-benchmax-c.md). Paths are relative to `logs/analysis/mimir-benchmax-a-v1/set-c`. Assistant-approved rows remain provisional. Follow the [answer bank runbook](mimir-benchmax-c-hybrid.md) for separate content decisions.

## December 20 parallel semantic matching

On round 156 snapshot `2ff44a0ef87de56efe222f29d0fd8b5bbdb26822bff5098f8f3d55ea8475525b`, shadow91635.py divided the original 1,024-row blocks among eight CPU workers using ten Torch threads each. Every block still scans all reference and candidate chunks in order, preserving same-family exclusions and tie breaking. The shadow search and CSV write took about 98 seconds versus roughly 330 seconds for the concurrent original. The runs competed for resources, so this measures one snapshot under load. The complete 480,719-row neighbors.csv matched byte for byte with SHA-256 `dbd29fbe7dc5b1dff86507e6e25a550f8429fb29ea09262da16eabb90b6fb83b`. This includes the 4,721 internal and 1,422 held-out flags.

Round 157 in round91570.sh uses semantic91635.py after check91635.py verifies the scripts and both CSV hashes, with fallback to semantic101628.py if that preflight fails. The separate publication proof comparison in shadow91625.sh has no write access through the production receipt path and must show identical UID and route assignments before adoption.

## Review and publication

The first standard waves 91630–91632 stopped because a Pro-specific preflight compared numeric row IDs between different tasks. prescreen91636.py keys the slot check by task and line while retaining the cross-task text comparisons. Retry logs record the successful reruns from existing blind solves. All four waves sent 135 questions to manual review. refresh91637.py supersedes the pending refresh91614.py for round 157, including registered gates through Pro 91605 and standard 91633. It still verifies every prior binding against round 153. No generated teacher answers are authorized.

## Selection trials

Waves 91630–91633 retained 22/135 manually, with 20 passing the overlap replay. Pilot 91604 added two more registrations. All 22 were registered for round 157 by add91637.sh. The 91605 pilot yielded 0/8 manual approvals despite full blind key agreement. The fresh errors included contradictory constraints and arithmetic mistakes.

eval91645.py fits a logistic ranker on earlier standard MMLU manual decisions, using lengths, numeric structure, word overlap and absolute wording. On later waves 91395–91399 its highest quarter contained 13/34 manual passes versus 2/33 in the lowest. On 91630–91633, trained only through 91399, the same comparison was 11/34 versus 1/33. These retrospective results do not establish an improvement on new questions. rank91654.py used all 692 preceding decisions to choose one of four GLM drafts per position with a length penalty. origin91655.py checked the selected drafts against 66 source and training files. Each selected draft still requires all quality and overlap gates.

## Production activation and measurement on December 20

Round 156 published 456,545 rows. compare91625.py checked a hash-pinned manifest and every UID and route against the independent parallel selection. The shadow selection took 247.46 seconds, compared with 684.60 seconds for the entire production proof including publication. Round 157 then activated proof91666.py behind pins91666.py and the comparison preflight. It ran 1,418 checks in 260.01 seconds including publication. The semantic search used eight concurrent CPU workers. Round 157 committed 456,739 rows with exactly 194 additions from earlier batches. refresh91676.py supersedes the pending round 157 watcher refresh91637.py, extending the expected identities to 91654, 91664 and 91674. It verified the complete transfer against round 153. Answer status was 448,908 scorer passes, 1,749 candidates, 6,071 holds and 11 retries.

Measurement began at 10:49:15 CET with 456,545 provisional rows and two pending manual reviews. measure91690.py samples the first campaign every 15 seconds. report91690.py writes half-hour summaries to throughput91690/latest.md and numbered archives. It also reads the additional campaign ledgers at reporting time and stores the extra counters separately. Publications count net stable manifests only, with previous UID and task mappings checked. Receipt times differ from generation times. An earlier batch can publish inside a window while newly reviewed drafts wait for the next snapshot. Treat extrapolated completion dates as conditional on the remaining mix. The workspace timer alone cannot deliver chat notifications.

campaign91690.py launches four drafts per slot, ranks candidates and pipelines up to four review batches. Replays use overlap91691.py and original ledgers pinned via origin modules. campaign91694.py starts up to two concurrent generation waves to overlap the last slow responses and limits work when four manual packets are outstanding. It favors less repeated topics per slot and uses recent subject acceptance rates smoothed with 5 successes in 22 trials. The adjustment changes ordering only. No subject quota, reviewer or similarity threshold changed. Task positions for Pro exclude real placements and previously retained answers. As in the [round 133 recovery](mimir-benchmax-c-round133.md), placeholder file indices cannot claim positions. Wave 91684 required the same correction in its builder.

The first 30-minute report, throughput91690/1.md, covers 10:49:15 to 11:19:15 CET on December 20. The window recorded 38,635 completed generation jobs, 37,353 parseable drafts, 8,820 ranked selections, 5,761 slot matches, 2,084 initial screening passes, 1,141 dual Gemma passes, 637 newly cleared manual items, 639 decisions including two opening items, 131 keeps, 129 final overlap passes and 110 registrations. Round 157 accounted for all 194 net publications. None of the newly generated waves had reached publication yet. The 388/h publication figure includes backlog. The new overlap clearance rate was 258/h including one carryover. The three-hour net rate of 165.7/h implied around 11 days for the remaining 43,615 slots if sustained. This does not predict independent answer verification.

## Longer MMLU questions on December 20

Campaign 92001 adds eight subjects using four GLM drafts per slot and the same two independent Gemma checks, accuracy and exam challenges, blind assistant review and final overlap screens. Hypothetical legal cases must contain a complete fictional rule. The first three batches (92004, 92014 and 92024) cleared 31, 18 and 21 rows through final overlap from 280 manual decisions. The preceding 15 batches cleared manual review on 67 of 356. The subject mix changed, so the difference does not isolate a prompt effect. The locked pool reserves actual assigned lines across waves even when initial target lists intersect.

Round 158 published 456,807 provisional rows. Round 159 reached 456,868 with an exact cumulative match of 427 new identifiers against the 456,441-row answer audit baseline. The half-hour reports distinguish final overlap holds, pending checks and cleared rows awaiting registration from confirmed publication. For later waves the stage counts come from boundary snapshots, while the original campaign and GPU counters use 15-second samples.

## Secondary subject campaign and reservations

The second half-hour window ended at 11:49:15 CET. It published 129 previously submitted rows, reaching 456,868. It processed 22,492 drafts with 603 manual decisions, 131 keeps and 116 final overlap passes. Round 160 then published the expected 77 rows, confirmed by refresh92003.log with no missing or unexpected IDs.

Campaign 92148 uses eight additional subject pools. Of the 731 targets meeting its length constraints, batches use 420 distinct targets, with four drafts per target. The first three batches yielded 33 manual keeps from 127 decisions. They still require the ordered joint overlap checks. In-flight banks temporarily reserve slots. At 12:03 CET only 187 were available, causing the initial planner to exit before generating 92184. The incomplete priority file is archived as aborted92184.json. The replacement resume92147.py waits for 420 available targets before writing new batch files and pins both planner scripts in provenance starting at 92184. It resumed at 526 available targets after a verdict released reservations. The joint replay includes all prior waves through 92144 before vetting 92154 onward. next92147.sh schedules subsequent publication and answer refresh jobs with scope pinned before the following registration.

## Prompt revisions and ordered publication

Round 161 verified 457,016 provisional rows and round 162 verified 457,069. In both cases the cumulative identifier comparison against the answer audit baseline was exact. The third measurement window ending at 12:19:15 CET published 148 rows. In this window 171 manual keeps yielded 131 final overlap passes during the same interval. Timing differs between those cohorts because final overlap checks process batches in order.

Campaign 92307 emphasizes explicit precedence and receipt in hypothetical rule application, and discriminating controls in psychology. The first seven reviewed batches retained 90 of 440 compared with 226 of 1,128 in 92001. This is insufficient to claim improved quality or yield. Campaign 92459 pilots separate subjects including US and European history, statistics and astronomy. Its historical questions must avoid invented quotations, invented documents and unsupported attributions. Use next92460.sh for subsequent publication registrations through 92594. The earlier helper next92309.sh could replace the starting number 92144 with the upper bound. The affected waiting job 92456 was cancelled before registration and replaced by 92458 with the corrected range and anchor.

## Cumulative lexical stability on December 20

Round 163 verified 457,132 provisional rows. Round 164 published 457,224 with all 783 additions relative to the audit baseline accounted for. The secondary subject campaign 92148 ultimately retained 96 of 437 manual decisions and 92307 retained 175 of 903. The first history pilot retained two of 36 history questions and the revised two batches retained two of 32. Campaign 92614 prioritizes subjects using both keeps per attempted target and keeps per manual review. History still needs a better source or generation method.

The original preview correctly refused 92374 and 92384. Adding documents to the TF-IDF fit moved earlier lexical scores at 92294 line 9483 and 92054 line 11984 above 0.20. No threshold was changed. The waiting publication job 92606 was replaced before any registration with 92609 ending at the last unchanged batch 92364.

The subsequent stability check uses basis92610.py and check92610.py to reconstruct all 1,450 previous lexical maxima at 92364 with zero differences above 1e-8. stability92610.py checks each raw cumulative report against an independent lexical fit, preserves raw holds for new candidates, and removes new additions until the retained subset preserves previous clearances. The original 92364 comparison corpus remains fixed as the starting set, including its held comparators. verify92611.py checks the resulting retained sequence independently, enforcing lexical below 0.20 and semantic below 0.70 for every cleared row. preview92611.py pins the additional evidence before registration. Through 92474 the extra check accepted 79 and held 24. Use next92612.sh with previews92611.log for this range. The meter now counts only independently replayed stable outcomes from 92374 onward. Do not treat raw overlap reports alone as final clearance.

## Draft ranking validation

test92615.py compares the original 692-decision logistic ranker with an expanding training window on subsequent reviewed batches. On 92304–92444 (903 decisions), the original scored ROC AUC 0.438 and the expanding model 0.545. On 92454–92504 (255 decisions), they scored 0.614 and 0.636. These are selected manual packets, so retrospective performance does not establish improved publication yield. Campaign 92616 is queued after bank92594 and refits the same features on 4,065 earlier manual reviews with 805 keeps through 92444. It pins the underlying review files. The appended overlap and stability workers continue with joint92617.sh, stability92618.py and preview92618.py. Use next92619.sh to include the new range through 92744.

## Correction to the stability reference set, December 20

Round 165 verified 457,326 provisional rows. Using the earlier mixed comparison pool, subset92620.py ruled out every subset of nine held questions at 92554. paired92623.py found that no nonempty subset of the 16 held candidates in 92554 and 92564 cleared the two limiting comparisons, 92054 line 11984 and 92294 line 9483. full92621.py found a maximum of seven retained when pooling 92544 and 92554, equal to the existing selection.

Superseding the mixed-pool fit for the **additional** stability test from 92554, old92624.py and actual92625.py demonstrated that 66 of 2,892 baseline comparisons were absent from the round 165 manifest. The additional test now fits on the 2,826 admitted baseline IDs plus all subsequent selected IDs in order, and checks every pair including those within the original base. The original full-history lexical and semantic admission checks for new rows still apply. The cutoffs remain strictly below 0.20 and 0.70. No released rows were removed or changed. admit92626.py pins the baseline to the verified round 165 manifest and reproduces all raw lexical scores. preview92627.py independently recomputes cosine similarity from count vectors and checks exact selected IDs. Use admission files and previews92627.log from 92554 onward, superseding the earlier empty stability outcomes for 92554–92584. All 29 candidates from those batches survived, with peak 0.199878 across 2,981 compared rows. The next eight also cleared. Job 92758 replaces the unstarted queue 92756. Registration covers 68 additions for round 167, including all 37.

Campaign 92760 is queued after bank92744 with further computer science, physics, economics, prehistory and reasoning topics. joint92761.sh, admit92762.py, preview92762.py and next92763.sh extend the existing evidence chain through 92894.

## Round 167 and the conceptual Pro pilot

Round 166 verified 457,441 provisional rows. Round 167 verified 457,509 with no missing or unexpected IDs in the 1,068 cumulative additions. These include the 37 recovered in 92554–92594. The pre-publication audit of 457,441 showed 42,913 missing across 19,297 EuroEval, 11,284 DFM, 10,103 standard, 2,053 symbolic and 176 DFM IFEval slots. A constant-rate ETA based on current MMLU work cannot establish a completion date for the other tasks.

For Pro wave 92904, launch92900.py planned 200 vacant targets with four drafts each. The 800 jobs yielded 359 parseable drafts, 135 usable matches and 81 initial passes. Both Gemmas cleared 42 and the additional checks cleared 31. The three manual keeps passed check92913.py replay. Repeated equivalent distractors and internal contradictions were frequent. The generator groups wrong response model and non-stop termination under a single response error, which precludes a precise attribution to length. The initial preflight inherited a stale upper bound of 91685. The corrected range ends at 92905 and the preflight completed without regenerating the drafts. Keep this format experimental. Follow the cumulative replay through joint92907.sh, admit92908.py, trial92909.sh and previews92909.log.

On four retrospective standard batches, novel92911.py reduced the number of selected stems at or above 0.20 similarity to the historical comparison pool from 305 to 30. Within-batch counts went from 356 to 49. These are selection diagnostics, not acceptance estimates. Campaign 92912 tests this penalty after bank92894 is assigned. It excludes Pro 92904 from standard target and reservation history. Use next92910.sh for publication through 93054.

Campaign 92912 activated the new ranker on 20 December. For its first two live batches (92914 and 92924), the ranker changed 218 of 840 selections. Stems flagged against history dropped from 168 to 21 and within-batch flags from 176 to 17. These counts can overlap. Both provenance checks passed. Measure manual and published yield separately because these selection statistics precede the unchanged overlap and review gates.

## Round 168 and cached prescreening

Round 168 verified 457,573 provisional rows and 1,132 cumulative additions. The first two live ranker batches retained 17/117 manual reviews, with 14 passing final overlap. A ranking improvement alone does not establish a publication gain.

For the next 15 waves (93064–93204), campaign93074.py waits for bank93054. It includes additional mathematics, logic, economics and theoretical chemistry topics, tracks all four previous topic draws, and pins the historical embedding cache. The existing 1,442-row base plus 2,317 additional historical comparisons gave a 3,759-row reference set. The cache verifies the SHA-256 of the historical records and recomputes later additions. The unchanged exhaustive scores and decisions matched byte for byte for 106 candidates in 92914 and 93 in 92924 at equal history. A first live replay of 92924 differed because 10 new keeps from 92914 had arrived. Replaying the original history with matched93068.py matched the original receipt. At 3,769 references uncached93068.py also matched trial93068.py exactly. The first cached replay took 14.3 seconds including model startup. The independent final overlap and admission checks remain mandatory.

## Round 169 and admission drift

The round 169 receipt 981a9c1b7461 verified 457,615 provisional rows, including 1,174 additions over the comparison baseline. The bank includes 449,784 scorer passes, 1,749 candidates, 6,071 holds and 11 retries. A scorer pass alone does not establish independent verification.

The read-only diagnose93217.py and impact93218.py probes found an important limitation in the admission screen. Across 92754–93004 the screen admitted 127 of 202 manual keeps that passed the initial overlap gate. In a counterfactual fit with all 202, only historical indices 215 and 2586 exceeded 0.20, at 0.201167. The largest other similarity was 0.199848. One question uses Sub for a subsidiary and the other for a subcontractor. The only shared features are sub and paid. Corpus changes alter IDF weights and can move a previously admitted pair past the cutoff. The probe did not change receipts or exempt any pair. All holds remain active pending adjudication.

## Rounds 170–171 on 20 December

The 9cdcfb2114aa receipt verified 457,693 provisional records including the three Pro additions. The a4807a059d17 receipt verified 457,751 with all 1,310 expected additions over baseline. The latter bank contains 449,920 scorer passes. The other dispositions remain unchanged.

On successive groups of 15 standard batches, 92754–92894 had 102 manual keeps from 587 reviews and 64 final overlap passes. With historical novelty ranking, 92914–93054 had 145 keeps from 747 reviews and 87 final passes. Different questions preclude causal attribution. Campaign 93224 used recent subject results from the previous 36 waves, balanced topic selection within each draft stream and allowed five batches in flight. Campaign 93372 extends this configuration through 93504.

The original single-pair observation applies only to the earlier probe. In diagnose93226.py, historical entries 3036 and 3050 also reached the threshold with later additions. These are sterling problems about different conversion ratios. Independent assistant review found distinct answers and methods for this pair and for the earlier subsidiary versus subcontractor pair. That assessment did not override the lexical gate. Other pairs include genuinely similar legal scenarios. Six successive batches from 93174 through 93224 admitted zero before 93234 and 93244 cleared seven and two respectively. Neither a blanket exemption nor an automatic re-release of holds is warranted.

## Approved internal pair exception on 20 December

The user approved one exception after independent review. This supersedes the pending adjudication status only for the historical pair at indices 215 and 2586. The independent reviewer found no shared solving method, scenario or answer leakage between eliminating an intercompany dividend and applying a fictional subcontract payment condition. The shared features came from “Sub” and “paid”. No other exception was approved, including for the sterling pair.

In the Set C workspace, admit93373.py and admit93377.py identify the pair by both full UIDs and both content hashes. Only the two symmetric entries in the internal admitted-corpus lexical similarity matrix are excluded after fitting. All other comparisons, including either record against any third row, remain active. Semantic and A/B checks are unchanged. recheck93373.py failed closed when either record was changed and detected a duplicate under a third UID. The original 75 held additions had maximum other similarity 0.199848 in the historical fit. The dry93380.py replay through 93304 verified all 75 against the updated comparison pool and available slots with a 0.199448 peak. The full recovery uses recovery93374.py through 93354, replay93375.py and install93376.py. The independent answer checks, input pins and final publication receipt are still required.

Round 172 verified 457,803 provisional records. The final replay through 93354 checked the original 75 held IDs against the updated pool, live slots, original generation files and review records. The remaining maximum was 0.19950671226221256. The installer verified and registered all 75 as gate93363 for round 174. This is separate from the 75 unrelated new rows in round 173, as checked by verify93381.py. The 15 waves 93364–93504 admitted 110 additional rows and held one. The first 93377 worker attempted to read the recovery receipt before it existed. The corrected worker waits for the atomic receipt and restores the 75 IDs into every later comparison. Use the corrected admit93377.py and its successors, and include gate93363 in the cumulative receipt check from round 174 onward.

## Round 174 verification and additional diagnostics

verify93381.py checked disjoint UID sets across three published receipts. Round 172 had neither group. Round 173 (e5b7bf34920f) included the 75 unrelated new rows and none of the recovered ones. Round 174 (fa9285222644) had both sets. receipt93683.py verified all 185 round 174 additions had distinct slots and no flags in both lexical and semantic snapshots. refresh93516.log verified all 1,622 expected cumulative additions, no missing or unexpected IDs, 458,063 provisional records and 450,232 scorer passes. This confirms publication of the approved recovery. No other pair was exempted.

The numerical MMLU Pro pilot 93814 used 160 vacant slots with four drafts per slot. Of 125 usable matches only seven reached the Gemmas. Five passed both, three reached manual review and zero survived. Correct keys did not compensate for incorrect arithmetic in the explanations. replay93814.py confirmed zero eligible rows. For standard MMLU, fit93675.py checks candidate compatibility with the actual slot profile before ranking. On four historical batches the exact target fit count moved from 450 to 663. This is a selection statistic only. The live trial began at 93664.

Through 93734, impact93685.py found 54 otherwise clear rows held with zero raw failures. Fitting the full pool including them produced one non-exempt pair above the lexical limit, indices 852 and 1029. The maximum for pairs involving any of the 54 was 0.196935. This is a diagnostic only. Both questions use the wording “monk avoids” and remain subject to the 0.20 limit. No IDF policy change was applied.

## Round 175 and Nordic review on 20 December

Round 175 (3640f4ff3e05) verified 458,160 provisional records with 1,719 additions over baseline and 450,329 scorer passes. Repeating verify93381.py against that receipt found all 75 recovered additions and all 75 distinct round 173 additions. The approval remains confined to the two pinned records at 215 and 2586. The later issue at 852 and 1029 remains unresolved. No historical weighting change is authorized.

The Nordic branch draws from published English Set C parents using free93977.py. It translates questions only and preserves the parent expression and reference. Two independent Gemma solves and editorial checks precede blinded manual arithmetic and language review. Reviewers record their answers before seeing the English source. Hold the shared screen.lock across both overlap checks to avoid mixing reference snapshots. The first Swedish cross check was discarded and both checks repeated under this lock.

Of 24 Danish questions in 93978, three survived and passed manual review. Four of 17 Swedish questions in 93981 did likewise. These seven are queued for round 177. Of 13 Faroese questions in 93984, nine passed Divvun and one reached manual review. The reviewer held it for grammatical errors, leaving no rows to install. Six of 26 additional Swedish questions in 93991 reached manual review. Report these translation stages separately from the automated generation counters.

## SocialIQA and admission diagnostics on 20 December

Round 178 has six additional Swedish items from 93991 queued after all six passed independent review and the rehearsal. Round 179 queues 13 SocialIQA additions behind it. register94030.py replayed 1,183 distinct approved SocialIQA rows in rehearsal, leaving 771 pending if the receipt verifies. Neither rehearsal establishes publication.

The GLM SocialIQA pilot used only hash-pinned Set C training contexts. rewrite94010.py produced 58 single-line replies and 66 format failures from 96 attempts. Repeating the five-line request with the input in rewrite94011.py yielded eight format failures on 95 fresh attempts. Six pilot questions passed the two independent Gemma solves and edits. One passed manual review but a later comparison found the shaking-hands and paperwork scenario too similar to existing material.

The expanded waves 94020–94022 drew 1,196 distinct source indices outside the pilot. Of these, 91 passed dual solves and edits. The combined screen with the one pilot survivor assigned 91 of 92 and cleared 83 for review including that previously reviewed item. Of 22 manual keeps, theme94029.py enabled a closer comparison that held five for similar situations and four for quality. prep94030.py pins the 13 remaining receipts, with independent decisions, seed hashes, slot matching and overlap evidence. Review the nearest context even when similarity passes numerical gates. Report these jobs separately from the MMLU meter.

The read-only impact94032.py fit through 93964 supersedes the earlier count of 54 held additions. Of 196 otherwise eligible rows all passed the raw check. The combined fit exceeded the lexical ceiling on both 852 with 1029 and 3302 with 4064. The latter involves a new row and reaches 0.203418. No new exceptions were applied.

## Cache identity and Faroese pilot

Round 176 staging recorded 1,207 cache misses. The incremental signature in scripts/set_c_incremental.py includes sys.executable. Using check94045.py on the same verified gate92534 cache and inputs gave a hit with the root55074.txt interpreter and a miss with the default hrm executable. queue94031.sh uses the root55074.txt executable for stage55053.py as well as proof91666.py. Preserve the signature and the snapshot checks. Measure actual hits before claiming a throughput gain.

The GLM translation trial 94040 attempted 91 untried Faroese siblings. Of 90 valid numerical formats, two passed Divvun and neither passed dual solving. Some translations reversed the operation, including planting versus cutting trees. In an independent rewrite of ten questions from their English sources in 94042, eight passed Divvun, four failed dual solving and the other four failed editorial review. Neither trial contributed a published row.

## Round 176 and school science on 20 December

Round 176 verified 458,163 provisional records in 65634428ca8e including all 1,722 expected additions over baseline. The bank contains 450,332 scorer passes, 6,071 holds, 1,749 candidates and 11 retries. subset94046.py checked the 196 individual admissions against the unchanged corpus. The old pair at 852 and 1029 measured 0.19999993569309255. Even the best individual addition raised this to 0.20000032613982757. None passed.

ARC generation used four local GLM replicas and an existing set of school science topics. The first 512 jobs in 94050 produced 341 renderable items and 278 initial passes. The embedding loader emits carriage returns which became blank lines for choose57902.py. choose94050.py skips whitespace-only lines while requiring the same three lexical scores and both semantic scores. Two independent Gemma solves with rotated labels and editorial checks passed 133. The additional ARC comparisons and slot fit cleared 100 for independent assistant review. Nine survived including their rationales. A retrospective challenge by the same two Gemmas with two more label rotations passed 29 of those 100, including seven of the nine keeps. Treat that as a precision and recall tradeoff on this sample. The other two are held.

Waves 94060, 94070 and 94080 used shorter contexts and choices. Across 1,536 jobs, 1,164 rendered, 886 reached the Gemmas, 523 passed both initial checks and 149 passed the challenge. The subsequent manual review still requires slot and overlap checks. These pilots are outside the automated MMLU generation counters.

## ARC placement and handoff on 20 December

Of 149 candidates that passed both editorial challenges in 94060–94080, 88 cleared the combined comparison and length plus answer fit. Independent reviewers kept 24. Alongside the seven challenged survivors from 94050, final94056.py passed all 31 against existing ARC records and each other at semantic similarity below 0.68 and lexical similarity below 0.18. Neither historical ARC nor A/B checks were relaxed.

The first installer rehearsal failed because it equated the 531 unflagged source records in the screen with the full source projection. The latter actually contains 532. source_slots.py explicitly skips the UID beginning 9d66c01a0925 at slot 741. dry94059.log matched that single missing UID and verified 532 projected records expanding to 563 with every original record intact. arcinstall94061.py asserts both the exact missing UID and the source exclusion. queue94058.sh waits for round 179 to register the 31 additions for round 180. This remains queued until a stable receipt confirms the UID difference. Use the root55074.txt executable for both registration proof reuse and staged verification.

## Round 177 and further branches on 20 December

Round 177 verified 458,170 provisional records with all 1,729 expected additions over baseline in e0961ad3a3cb. The scorer passed 450,339 records. Six more Swedish questions are in round 178, 13 SocialIQA in round 179 and 31 ARC in round 180. Among the next ARC batches 94100–94130, 30 and 86 items reached manual review in two groups. Reviewers kept six and 19. All 25 cleared the cumulative comparison with the earlier 31. probe94106.py verified 56 distinct new slots. Round 181 waits for the earlier registrations and checks the live slots again.

Expanding the evidence window on 73 older Danish citizenship records with clean overlap status found the literal answer and no competing option for just five. None were automatically admitted. The new Danish branch instead asks GLM for a fresh item and an exact supporting quotation from the pinned official guide. dan94141.py restricts the answer to a substring of that quotation and excludes the competing options from it. Original A/B text stays local. Both Gemmas solve independently with different answer orders and review source support and Danish wording.

Of 952 Danish jobs, 577 parsed with direct evidence, 321 passed initial novelty checks, 244 reached the Gemmas and 125 received dual acceptance. Of 109 matched to unpublished slots, independent reviewers retained 28. The first 13-item draft selection is superseded by prep94147.py. The supplemental subject comparison found another reversed question about the 1990 naval blockade, so the final selection excludes 16 of the 28. The twelve remaining items were verified against extracted PDF pages, identical answer position and option count, separate blind verdicts and current unfilled slots. Round 182 is queued with install94148.py and refresh94149.py. Wait for the publication difference and answer-bank verification before counting these additions.

Starting with interval 13, report91690.py appends ARC and Danish stage deltas via arc_meter94103.py and dan_meter94149.py. Both branches began after the interval 12 cutoff. Net publications remain the difference between stable manifests for all branches. New ARC batches use the 94xxx science directories, with separate manual packet and final selection numbers in the counter. Keep these lists current when adding groups.

## Science review and publication on 20 December

The 16:49–17:19 CET sample recorded ten net provisional publications, all from older work. Use the appended ARC and Danish tables in throughput91690/13.md for the active branches. The first table's generation and review counters cover the MMLU branch only. The stable manifest total covers all branches. Never count queued rows as publications.

Round 178 adopted its staged lexical screen at 17:21 CET. For round 183 the three blinded ARC reviews covered 127 questions from waves 94150 through 94180. The independent reviewers kept 35. The cumulative replay in dry94153.log verified 56 previous and 35 additional rows with disjoint slots and IDs. The handoff94154.sh queue waits for round 182 and checks the live ARC projection before installation. Waves 94200 through 94230 use fresh science prompts and match94201.py excludes all 91 earlier slots. These waves do not change the historical pair exception or any A/B gates.

## Combined publication trial for round 184

Use await94256.sh in the Set C workspace for waves 94200–94230 and 94250–94280. It requires the cumulative dry94203.log and dry94253.log proofs, checks the exact counts against both selected files and tests slot and UID disjointness. It launches handoff94255.sh only on success. Do not separately launch handoff94204.sh. The combined installer arcinstall94255.py builds both additions in memory and checks their full projection, live vacancies and input pins before one atomic gate replacement. The second verification sees all the first batch's additions. refresh94255.py requires both batches in the stable receipt for round 184. This trial shares a single full publication pass. Its speed benefit is unmeasured pending the receipt.

## Round 178 receipt and science batching on 20 December

Round 178 published six Swedish additions at 17:30 CET. The ee7e2bdf5ef7 snapshot verified 458,176 provisional rows, with exactly 1,735 new IDs against the 456,441 baseline. refresh93995.log confirms 450,345 score passes, 1,749 candidates, 6,071 holds and 11 retries. These are answer statuses. Publication does not authorize training on unverified answers.

The two round 184 batches cleared 19 and 22 questions after manual review and final screening. combined94256.log verified 41 disjoint additions and launched the shared queue. For round 185 the three selected files 94302, 94352 and 94402 are cumulative. await94406.sh checks separate proof counts starting at 132, then disjoint IDs and slots before handoff94405.sh. arcinstall94405.py chains the three gate calls so later batches see all earlier ones, verifies the full live projection and writes one atomic update. These counts are pending until the stable publication receipt appears.

## Round 185 thematic holds on 20 December

The three round 185 science batches passed 19, 28 and 9 rows through cumulative screening. The 56 in combined94406.log is the pre-adjudication count. Cross-packet review of wave 94360 found eight closely repeated association-versus-causation items. The decision in theme94407.json retains the wrens and aphids time series at slot 288 and excludes seven exact UIDs before projection. Only 49 are queued for publication. The installer preserves replay of all 56 for conservative comparison, filters seven out of the yielded projection, and refresh94405.py removes the same seven from the expected receipt. The meter reports thematic holds separately.

For round 186, 188 prior ARC rows entered the replay history but only 181 can enter the new projection. The expected prior gate length is 713, including its pre-existing excluded slot. The live comparison is therefore against 712. Future matching should recover the seven unfilled slots against a new live snapshot after these batches publish. Never infer actual coverage from the replay counts.

## Slot length and repeated stems trial on 20 December

length94605.py found 365 of 419 remaining ARC slots at 120 tokens or longer after the round 185 replay reservations. The seven thematic holds remain reserved in this comparison. The earlier 94300–94330 pool had only 117 of 853 drafts reaching 120 tokens after initial screening. Waves 94600–94730 request two short contextual sentences with an essential observation or control and vary the reasoning goal within each topic. The original 145-token format ceiling, semantic component limit, length tolerance, both model checks and independent manual review still apply.

choose94606.py prioritizes proximity to 120 tokens, drops lengths below 68 because even the shortest remaining target is 90, and discards repeated stems at 0.34 TF-IDF similarity after normalizing numbers. choose94050.py only logged these repeated stems. Use replay94606.py for the new waves. rankcheck94609.py re-ran the selection on the seven earlier pools 94150 through 94480. Of 7,253 initial selections, 6,252 would have remained at 0.34 with 135 of 143 final overlap passes retained. At 0.45 the corresponding counts were 6,737 and 139. This retrospective comparison does not account for replacement candidates, downstream thematic holds or publication. Evaluate live yield before expanding the trial.

Round 179 had 1,208 incremental gate cache hits and zero misses in publish94031.log after the interpreter alignment. This does not measure uncached legacy checks.

## Round 179 receipt and round 186 queue

Round 179 published 13 SocialIQA additions at 17:43 CET. refresh94031.log verified snapshot a3139f7c7c5f with 458,189 provisional rows, precisely 1,748 additions over baseline, and 450,358 score passes. Round 186 had 11, 12 and 6 new overlap passes. The 85 in combined94556.log includes the 56 prior passes from round 185. The additional adjudication in theme94610.json holds two positive zero-error subtraction variants, leaving the caliper question and a distinct difference question. Of the 217 cumulative replay reservations only 208 may enter publication through round 186. Round 187 expects an initial projection of 740 and a live count of 739. The meter subtracts all nine thematic holds from registrations as the respective gate imports appear.

The 94600 group yielded 125 matched questions from 1,005 sent for automated review with 15 manual keeps. The preceding 94550 group yielded 69 from 1,173 with seven manual keeps. Topic mix changed as well as length and ranking. The 94750–94880 trial tests a longer three-sentence prompt under the same token cap and screening criteria.

Continue with the [round 180 review](mimir-benchmax-c-round180.md).
