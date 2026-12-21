---
type: Plan
title: Mimir BenchMax C round 180 review
description: Combined science publication, English logic trials and answer verification for Set C.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-20
confidence: high
---

# Mimir BenchMax C round 180 review

This continues the [round 155 review](mimir-benchmax-c-round155.md) under the [Set C plan](mimir-benchmax-c.md). Paths are relative to `logs/analysis/mimir-benchmax-a-v1/set-c`. Assistant-approved rows remain provisional. Follow the [answer bank runbook](mimir-benchmax-c-hybrid.md) for separate content decisions.

## Combined science publication and LogiQA on 20 December

Round 180 published 31 science additions at 18:00 CET, reaching 458,220 provisional rows. refresh94058.log verified all 1,779 cumulative additions against the baseline. Round 181 installed the next 25. Its scientific projection contains 588 records, with 587 reaching live slots because of the known slot 741 exclusion.

A reviewer reported a possible answer transcription shift on packet 94851_0. Original disagreements remain held. A different reviewer solved all seven retained items blind in packet 94863 and confirmed their keys. Four failed the second quality check. arcfill94864.py verifies both review records and removes those four UIDs, recorded in extra94864.json. The two earlier thematic holds still remove nine. The 325 cumulative ARC reservations through 94852 thus allow 312 rows, including 56 in rounds 180 and 181.

**Superseding rounds 183–188 as six separate pending runs.** Round 182 remains scheduled for Danish citizenship. After it, queue94860.sh and refresh94860.py run a single combined round numbered 188. The read-only rehearsals in rehearse94860.log and rehearse94865.log verified the earlier projection and then exactly 256 new additions, from 588 to 844 projected. live94866.py checked all 256 live vacancies and answer keys, leaving 295 diversity slots. audit94860.py confirmed that the combined receipt includes precisely the approved rows. switch94861.py verified the six original queue and refresh pairs were still idle, started the replacement behind a latch, retired only those waiters and released the replacement. Do not start the older individual queues. The queued 256 remain provisional pending the stable receipt. Round 189 waits on the replacement and requires 844 projected and 843 live records before its additions.

The round 179 snapshot had 1,019 AGIEval gaps, including 540 rejected LogiQA source rows. Of 2,839 unused training candidates screened by agipool95061.py only eight passed the initial formatting rules. agiprep95062.py restored missing spaces after punctuation without changing the source wording, keys or normalized identity. It confirmed the raw data hash and checked exclusions against the original inventory. Of 1,195 viable rows, 597 passed initial screening. Two Gemmas accepted 11, while 51 failed to return usable votes. All 11 were rejected in independent manual review for poor English, ambiguous premises or weak options. These rows are excluded. The original English pilot in logic95070.log uses only local topic and reasoning prompts, two independent solves, editorial and challenge checks, and separate manual review.

## Round 181 and English logic trials

At 18:13 CET on 20 December, round 181 published all 25 expected ARC rows. refresh94107.log verified 458,245 provisional rows at fd8707a0f6ae with 1,804 exact additions over baseline, 450,414 scorer passes and the same 7,831 open-ended records under separate review. Round 182 installed 12 Danish citizenship additions. Round 189 queued another 38 science rows from the 94900, 94950 and 95000 groups. It uses queue95055.sh and refresh95055.py after the combined round 188. The cumulative replay through round 189 holds 363 reservations with 13 manual exclusions.

The first original LogiQA-style pilot produced 492 format passes from 512 attempts, 380 initial overlap passes, 223 dual solve and editorial passes, 141 dual challenge passes and 106 slot matches. The three blind reviewers matched every intrinsic key but kept only ten items. Replaying all source-field exclusions and the prior questions left nine in selected95073.json. trial95074.log verified their placements against the 345 prior AGI replacements. Queue95255 incorporates them in round 190, subject to all publication checks. The second trial, 95080, changes both topics and explanation instructions. It asks for justification without enumerating distractors, since many earlier rationales referred to options in the wrong order. The logicmeter95072.py branch reports both original-question trials and the separate source-only audit beginning in report 15.

## Second English logic pilot and combined publication

The second English logic pilot on 20 December produced 486 format passes, 404 initial novelty passes, 251 double solve and editorial passes, 147 double challenge passes and 105 matched candidates from 512 attempts. Blind reviewers kept 22. The final gate in agigate95083.log verified 22 and trial95084.log replayed 345 prior placements and 31 distinct new placements across both pilots. This supersedes the nine-only installation plan. Round 190 uses agiinstall95084.py once, with refresh95255.py checking both selected95073.json and selected95083.json. Later rounds must retain that cumulative receipt check without installing either pilot again.

The 18:19 CET report in throughput91690/15.md counted 56 provisional publications from earlier waves. Science had 128 final overlap passes and four independent review holds. The English logic numbers in that report predate completion of the second blind review. Round 188's installer proved the science projection grew from 588 to 844 and registered 256 rows. Registration precedes final publication and answer verification.

## Round 190 handoff and third logic trial

On 20 December the three science proofs in dry95103.log, dry95153.log and dry95203.log verified 15, 10 and 18 additions. combined95256.log verified 274 disjoint additions since the 132-row checkpoint and launched the round 190 publication and refresh workers. The combined round targets 43 science and 31 English logic additions. Round 191 starts from 406 science selections before the previous 13 exclusions, or 925 projected records including the original 532. Never reinstall the first 31 English logic rows in round 191.

The third logic trial in run95410.sh uses 32 fresh settings. logicmatch95411.py reserves both earlier pilots in addition to the 345 previously admitted placements. The cumulative trial in agiinstall95414.py is for rehearsal before round 190 only. agiinstall95415.py checks all 376 earlier records and installs only the incremental third pilot after round 190 if its independent checks pass.

## Round 182 and logic length targeting

Round 182 published all 12 Danish additions. refresh94149.log verified 458,257 records at 3616abc95daf, the expected 1,816 additions, 450,426 scorer passes, 6,071 holds, 1,749 candidates and 11 retries. The third logic trial cleared 122 for blind review, retained 20 and verified 16 after source and conflict checks. These are separate from the 31 reserved for round 190.

Before the third pilot reservations, 245 of the 508 remaining rejected-source slots in agi-plan.json had reference length at least 200 tokens. Only 34 of 493 format-valid drafts in bank95410.json reached that length. Pilot 95420 requested 78–96 words of premises and 14–20 per option, producing 277 such drafts among 413 format passes. Pilot 95430 tests intermediate lengths. The longer prompt improves length coverage, with final yield still subject to all review and placement checks.

## Shorter stems for longer logic questions

The 95420 length experiment yielded nine verified placements from 512 attempts, down from 16 for 95410. The encoder guard in near58369.py held 260 of 413 format passes at the 126-token stem limit, compared with 64 of 493 in 95410. Only 150 passed the initial overlap screen, 94 passed both first reviews, 47 passed the challenges and 44 reached blind review. Pilot 95440 preserves the limit and requests 52–66 premise words and 17–22 words per choice.

trial95424.log verified 56 distinct new placements over 345 preexisting placements. This supersedes the third-only plan for round 191. After round 190 installs the first 31, queue95405.sh uses agiinstall95425.py for the next 25, checking all 376 earlier records and live slots. refresh95405.py checks the complete 56. The 25 remain pending publication.

## Shorter stem results and round 192

Pilot 95430 produced 12 final eligible questions from 77 blind reviews. Pilot 95440 produced 483 format passes, 90 encoder holds, 375 initial overlap passes, 250 dual first passes, 142 challenge passes, 106 blind reviews and 18 final eligible questions. Four misaligned blind answers were preserved and held. Eight of its 18 placements target slots of at least 200 tokens, compared with three of nine for 95420. The six pilots together have 86 unique IDs and 86 unique destination lines. queue95605.sh requires a cumulative 86-placement rehearsal in trial95444.log before agiinstall95445.py may add the latest 30 against 401 earlier placements. These counts precede publication.

The three proofs for round 191 added 11, 21 and 10 science rows. combined95406.log verified 316 disjoint science additions after the earlier 132, before previously documented exclusions. Round 191 targets 42 science and 25 logic additions.

At 18:37 CET trial95444.log confirmed the 86 placements against 345 earlier records. Round 188 published all 256 science additions in fc4251adf9d2. refresh94860.log checked 2,072 additions over baseline without missing or unexpected IDs. The provisional total reached 458,513 before answer-bank reconciliation.

## Round 188 reconciliation and remaining science lengths

refresh94860.log verified 458,513 provisional records with all 2,072 additions accounted for and 450,682 score passes. Holds, candidates and retries stayed at 6,071, 1,749 and 11. Logic pilot 95610 yielded 11 additional verified reservations. After those seven pilots, 442 of the original 539 targeted English logic positions remain.

After selected95452.json, 120 of 147 remaining positions in the ARC repair pool had reference lengths of at least 140 tokens. Only 16 of 780 candidates queued in 95450 through 95480 reached that length. Pilot 95650 requested 48–57 premise words and 8–13 words per choice. Only 83 of 512 attempts passed formatting. arc_author28.render caps the joint stem at 66 words and the complete prompt at 145 tokens. Before launch, the 95700 and 95750 groups were adjusted to 39–44 premise words, 10–13 question words and 7–9 words per option. The live 95650 group and all screening thresholds were left intact.

## Round 193 and the eighth logic pilot

On 20 December, round 190 installed its 31 logic placements. Installation precedes the final manifest. The three science proofs for round 192 retained 12, 15 and 10 rows. combined95606.log checked 353 additions after the earlier 132 before historic exclusions.

Pilot 95620 yielded 493 format passes, 188 challenge passes and 139 blind reviews. Reviewers kept 22, of which 20 passed the final gate. trial95624.log rechecked 117 unique IDs and destinations across the first eight pilots. Round 193 uses agiinstall95625.py to add 31 after checking the preceding 431 installed placements, with refresh95805.py requiring all 117 in the cumulative receipt.

The long-stem science group 95650–95680 yielded 83, 66, 93 and 75 format passes respectively, with 35 blind reviews and three final selections. The first revised wave 95700 had 307 format passes, including 150 prompts of at least 120 tokens. The next 95850 group waits for the 95780 generation receipt.

## Round 189 and tenth logic replay

At 18:50 CET on 20 December, round 189 published 38 additional science records at a6eab4622dae. refresh95055.log verified 458,551 provisional records, all 2,110 additions over baseline, 450,720 scorer passes and 7,831 unresolved answers. Round 190 installed 31 logic and 43 science records before staging. The science proofs dry95653.log and dry95703.log confirmed three and twelve additions respectively after adjusting lengths.

Pilots 95630 and 95640 yielded seven and 22 eligible logic questions. The latter had 104 blind reviews and 23 keeps. trial95644.log replayed all 146 placements with disjoint IDs and slots. combine96005.py prepares round 194 to add only the 29 incremental questions using agiinstall95645.py after the preceding 462 live placements. Its refresh must verify all 146 cumulatively. mklogic95629.py generates subsequent trial scripts using the supplied ordered prior gates beyond 95613. Each matcher must wait for verification of its immediate predecessor.

## Round 194 combined logic installation

Review of 95810444 identified leaked author instructions and explicit explanations of incorrect options. The reviewer held that question. logicbank95840.py and mklogic95849.py now screen the observed phrases before sending drafts to reviewers. Testing found the known defect and no matches in the 165 earlier retained prompts. This narrow filter still requires independent solve and editorial checks.

Pilots 95810 and 95820 verified 19 and 21 additional placements. trial95824.log replayed 186 distinct IDs and destination lines. This supersedes the earlier 29-only installation plan for round 194. The generated queue96005.sh uses agiinstall95826.py to check 462 existing placements and add 69 records from 95633, 95643, 95813 and 95823 in one installation. refresh96005.py requires all 186 IDs. Do not separately install 95825. combined95806.log also verified 377 science additions after the earlier 132 and launched the round 193 workers.

## Prompt consistency and outstanding slots

On 20 December, the 95850 science group cleared 67 candidates for blind review, retained six and verified five after final checks. The science generator previously supplied a rotating specific topic and a separate fixed topic that could conflict. For example, 95850 combined thermal expansion topics with a prediction about filtering mixtures. prep96160.py and waves 96050 through 96180 retain the rotating topic and use a topic-independent reasoning goal. run96050.sh waits for generation of 95980 before starting.

Pilot gates 95833 and 95843 verified eight and 18 English logic rows respectively. A direct distinctness check across the first 14 selections found 212 different IDs and 212 destination lines. That leaves 327 reservations open within the 539 targeted slots before later pilots. The next cumulative replay in trial96024.sh also requires 96013 and 96023. The 96030 length trial requests 21–26 words per choice to improve coverage of longer positions without increasing the stem cap.

## Round 191 staging and length pilot

At 19:00 CET on 20 December, publish95405.log recorded installation of 25 logic and 42 science questions and the start of staging. These remain outside the verified publication total until the manifest and answer receipts succeed. dry95853.log proved five additional ARC placements after the preceding 509 selections. The 96030 longer-option trial produced 480 format-valid items including 129 at least 220 tokens long and 53 at least 250. The corresponding counts were 490, 80 and 19 for 96010 and 493, 93 and 16 for 96020. Compare downstream yield before generalizing the length change.

## Round 190 receipt and 16-pilot replay

Round 190 published all 74 additions at 19:04 CET. refresh95255.log verified 458,625 provisional records at 793513b781a5 with all 2,184 expected additions, 450,794 score passes, 6,071 holds, 1,749 candidates and 11 retries. Both science and English logic additions passed scoring.

Pilot gates 96013 and 96023 verified 17 and 25 more questions. trial96024.log replayed 254 distinct placements through the first 16 logic pilots. combine96205.py prepares round 195 for 68 of these after 186 in earlier rounds. It requires the replay receipt and agiinstall96025.py checks 531 existing placements including the original 345 before installation. The refreshed receipt must check all 254.

The science replay in dry95903.log verified 16 additions after 514 earlier selections. The revised 96050 prompt produced 331 format passes and 96060 produced 344. These initial counts do not measure publication yield.

## Round 194 handoff and 96030 results

The proofs for 95852, 95902 and 95952 retained 5, 16 and 13 science rows. combined96006.log verified 411 disjoint additions after the earlier 132. Round 194 targets these latest 34 science and 69 logic additions. queue96205.sh and refresh96205.py were generated for the following round with the 254-placement cumulative check.

The 96030 length pilot yielded 11 final selections from 84 blind reviews, versus 17 from 115 for 96010 and 25 from 112 for 96020. After 96030 there were 274 unreserved English logic positions, of which 143 had reference lengths of at least 225 tokens. The subsequent 96040 pilot verified 16. The first corrected science trial, 96050–96080, sent 52 items to review across 64 then-open positions and retained 12 after the final overlap check. This is one batch and does not establish a causal improvement.

## Round 196 and targeted answer positions

trial96224.log replayed 314 unique logic placements through pilot 96220. The 60 additional rows are 11, 16, 18 and 15 from pilots 96030, 96040, 96210 and 96220. combine96405.py requires that receipt for round 196 and uses agiinstall96225.py after checking 599 prior placements. The cumulative refresh checks all 314 new IDs. At that point 225 targeted positions were open, with 40 A, 52 B, 64 C and 69 D. Of those, 135 had target lengths of at least 225 tokens. The 96420 pilot seeds its option shuffle with the record index and draws the position of the original key proportionally to those counts before blind solving. The answer text and all review thresholds are unchanged. The pilot requests 22–27 words per option. Its yield remains unverified.

## Round 191 publication and weighted shuffle

At 19:17:58 CET round 191 published 67 rows, bringing the provisional count to 458,692 at e3cfeed8cf91. The 96420 weighted shuffle produced 478 format passes with 80 A, 105 B, 149 C and 144 D. Of 406 initial overlap passes, 102 passed both challenges and 77 reached blind review. The previous 96410 trial verified ten placements. Further weighted trials retain independent solution and overlap checks.

## Round 191 verification and expanded round 196

refresh95405.log verified 458,692 provisional records, all 2,251 additions and 450,861 scorer passes. The 19:19 report in throughput91690/17.md counted 179 publications from previous batches and 335 newly eligible records. These stages can cross report boundaries.

trial96424.log replayed 376 distinct placements, including 18 from the weighted 96420 pilot. This supersedes the earlier 314-only round 196 plan. queue96405.sh requires this receipt and agiinstall96426.py checks 599 earlier placements before adding the next 122 together. refresh96405.py requires all 376 IDs. Do not separately install 96425.

## Slot targeting after pilot 96610

On 20 December, agigate96433, agigate96443 and agigate96613 verified 14, 22 and 14 placements respectively. This brings reservations to 426 of 539 previously rejected LogiQA positions. They still require the cumulative replay and publication receipts. Comparing the selected lines in logicmatch96621.py with the original 026f22c3b96d snapshot and agi-plan.json leaves 113 targets. The key counts are 17 A, 27 B, 34 C and 35 D. Of these, 76 have target lengths of at least 225 tokens. Pilot 96630 uses those position weights before blind solving and requests 23–27 words per option. Pilot 96620 separately tests measured outcomes with 19–25 words per option. These are exploratory changes to the draft distribution. Neither changes the reference key or review thresholds.

The 96250 science batch retained six of 30 after independent review and dry96253.log confirmed six against 571 prior placements. The 96300 science batch also retained six of 27. The next three science batches start at 96450 and use the existing cumulative proof chain. Verify trial96624.log before adding the next four logic pilots to the round 197 publication queue.

## Round 192 and the round 197 queue

At 19:32:26 CET on 20 December, round 192 published 458,759 provisional records at d53c8047a830. The manifest comparison retained every previous UID and task and added 37 standard/ARC and 30 dfm/agieval records. refresh95605.log matched all 2,318 cumulative additions without missing or unexpected IDs.

The measured-outcomes pilot 96620 yielded 116 dual challenge passes, 64 blind reviews, 20 manual keeps and 19 eligible records. The additional final exclusion was 96620026. The separate 96630 and short 96640 trials verified 13 and three placements. The total through 96640 is 461 of 539 targeted positions, with 30 of the remaining 78 at length 275 or greater. The 96810 trial targets that long group. These are reservations until publication.

The three science proofs dry96253, dry96303 and dry96353 verified six, six and seven rows and brought cumulative science placements to 590. Round 196 has been queued. trial96624.log replayed 445 distinct logic placements through 96620. link96626.py linked that receipt to queue96605.sh before its launch and refresh96605.py checks the same 445. Round 197 therefore includes 69 additional logic rows if all publication checks pass. The 96630 and subsequent pilots need their own future replay.

## Round 197 expansion and DFM ARC Challenge pilot

refresh95605.log verified round 192 with 450,928 scorer passes, 6,071 holds, 1,749 candidates and 11 retries. trial96824.log replayed 482 disjoint logic replacements after nine placements from 96810 and 12 from 96820. This supersedes the earlier 445-only plan for round 197. Before launch, queue96605.sh was changed to require this receipt and agiinstall96825.py checks 721 previous placements before adding the next 106. refresh96605.py checks the full 482. Do not separately install 96625 or rerun link96626.py.

dfm96831.py identified 4,656 science drafts in earlier batches with dual challenges passed, no matching manual packet and no publication UID in the d53c8047a830 snapshot. The length and key estimates for the two DFM tasks are independent and cannot be summed. dfmbank96900.py replayed batches 94700–94730 excluding earlier blind packets and existing science prompts. It retained 201 drafts with unchanged questions, choices and keys. After fresh lexical and semantic screening, 128 received new Gemma reviews under DFM UIDs and 103 passed both challenges. dfmmatch96901.py screened against three science tasks and unpublished ARC reservations, matching 22 to available four-option questions within 20 percent of length with the same key. All 22 blind choices matched, but manual review held all 22 for difficulty, distractor or scientific issues. Do not register these or route them through another review as new items. Do not scale this approach for Challenge. The temporary match index is local to the filtered snapshot. Use replaced UID and source file and row for any future pilot.

## Round 193 and the independent ARC Easy pilot

Round 193 published at 19:46:23 CET on 20 December. Snapshot b8056853f640 retained the previous manifest and added 31 dfm/agieval and 24 standard/ARC records. refresh95805.log verified all 2,373 cumulative additions, 458,814 provisional rows and 450,983 scorer passes. The three science proofs in round 197 added three, one and two reservations to reach 596 of 607. combined96606.log confirms the handoff. Logic trials 96840, 96850 and 96860 separately verified eight, three and eleven placements, bringing the targeted count to 504 of 539 before 96870.

The new DFM ARC Easy pilot used separate waves 94750–94780 and excluded all 22 earlier DFM Challenge prompts. dfmstats96914.py measures these two reuse pilots separately from generation counters. Of 147 previously unreviewed Easy drafts, 83 cleared overlap, 82 passed both initial reviewers, 68 passed the additional challenges, seven matched and two survived blind review and dfmfinal96912.py. dfmverify96914.py confirmed both replacement slots remained vacant on b8056853f640 with the same keys, file and row. The original 110 and 135 token slots matched 109 and 137 token drafts respectively. Neither is registered. A future installer needs to cover both synthetic-main and english origins, pin all receipts, and recheck the current snapshot before registration.

## Round 198 and short science screening

trial96874.log independently replayed 511 distinct logic placements through 96870. combined96806.log queued round 198 with 29 additions beyond the 482 required by round 197. Pilot 96880 verified three more. The mixed-length 96890 trial held all five manual items and agigate96893.py stopped on its nonempty assertion. There is no 96893 receipt to install. Trial 97010 continues from 96883, with the empty trial still visible to the throughput meter.

The ARC Easy inventory has 2,375 unique candidate rows against a target of 2,376. Rehearsal 96941 initially confused the two counts. The corrected test in rehearse96942.log checks equality to the full UID set in b8056853f640, then replays 239 pinned files and substitutes the two 96910 pilot questions in memory. It confirmed the exact expected UID change. This does not fill the missing inventory slot. gate96940.py is a draft and has not been installed.

On the first direct ARC Easy wave, 430 format passes yielded 96 initial overlap passes. The standard ARC selector choose94606.py targets longer questions and filtered out all but five using a 68-token floor. None matched after the model checks. science96930.py separately replayed the 401 shorter drafts with explicit disjointness from the previous review queue. choose96930.py targets 52 tokens while retaining the same lexical, semantic and within-batch cutoffs. Of 83 screened, 29 passed both challenges, 12 matched and four passed blind review pending final checks. The independent 96950 batch uses a 64-token target and waits for those final reservations before matching.

## Short ARC Easy replacements and logic tail

dfmfinal96932.log confirmed all four manual accepts passed the final novelty checks. rehearse96943.log validated the 96910 and 96930 pilots together with 270 pinned inputs. The six replacements preserve the current 2,375 unique candidate rows and change only the six named UIDs. They are still unregistered. The 96950 pilot passed 53 additional questions through both model challenges before matching. The 96960 pilot waits for the 96950 reservations.

Pilot 97010 verified four eligible logic replacements. The set through 97010 has 518 reservations, leaving 21 positions including three shorter than 95 tokens and nine at least 275 tokens. remaining96854.py 97011 97013 reconstructs these counts. Pilot 97020 targets the longest positions with 31–35 words per option and key weights A through D of 3, 2, 4 and 0, following the unfilled positions. All length tolerances and overlap cutoffs are unchanged.

## Round 194 publication and round 199 queue

Round 194 published 103 questions at 20:02:03 CET on 20 December, including 69 AGIEval and 34 standard ARC rows. refresh96005.log verified the 5ded4c74b4d0 snapshot at 458,917 provisional rows, 2,476 cumulative additions, 451,086 scorer passes, 6,071 holds, 1,749 candidates and 11 retries.

trial97024.log supersedes the earlier 518 count with 520 replayed logic placements including two from pilot 97020. dfmfinal96952.log and dfmfinal96962.log confirmed five and nine additional ARC Easy replacements. dry96964.log pinned 326 inputs for 20 replacements across four batches. combined97006.log confirms the second dry run and round 199 queue launch. When the preceding publication reaches its handoff, queue97005.sh requires the disjoint replay and exact prior placement counts, then register96940.py checks the most recent stable manifest, the live candidates and the pinned inputs before applying the ARC Easy projection and confidence checks. refresh97005.py expects nine additional logic rows and 20 ARC Easy additions over round 198. No registration or publication is implied by the dry run.

From report 19 onward dfmmeter96944.py tracks DFM ARC separately. Its baseline is the two previously completed reuse pilots. The 96930 shorter subset is counted once for generation and format under 96920 and separately only for the disjoint downstream selections. metercheck96944.py validates the deltas in a temporary directory.

## Science embedding reuse

arccache96980.py stored the original encoder output for 4,800 distinct prior science stems. cached96982.py pins the index by SHA-256. It verifies the model files, encoder source, Torch version, thread count, vector digest and a sample of exact recomputations. New text still uses the original encoder and similarity matrices are recomputed. arccheck96981.log confirmed byte-identical links and all three blind packets for wave 96960, with 1.74 seconds spent on matching after setup. dfmfinal96972.log screened five more manual accepts using the cache. These await a later publication beyond round 199. The independent 97030 logic trial verified two additional positions beyond the 520 replayed in trial97024.log.

## Round 195 and targeted logic sampling on 20 December

refresh96205.log verified 459,013 provisional records and all 2,572 cumulative additions with no missing or extra IDs. The 96 new records comprise 68 logic and 28 science placements. The verified snapshot 0affe226eab0 has 451,182 score passes, 6,071 holds, 1,749 candidates and 11 retries.

After the 97040 logic pilot retained zero, remaining96854.py on 97041 showed 17 open LogiQA slots. Pilot 97050 uses their length and letter combinations to select a compatible position for the original answer before blind review. It rejects drafts without a compatible position. The final fit and overlap checks still apply. The 522 replayed logic placements include queued rounds and are separate from published counts.

## Round 201 queue and short science trial

trial97054.log verified 524 distinct logic placements after two of ten manual decisions survived in 97050. The first rehearse97241.py wrapper called the older extension and only checked 52. Its result is superseded by rehearse97242.py, which invoked extend97241.py and confirmed 56 science placements with 606 pinned files. combine97205.py and handoff97205.sh queued the two new logic and 19 science additions after round 200. This is a queued count, pending live installation and publication verification.

dist97174.py counted 143 of 261 remaining four-choice slots below 50 tokens. Of 396 formatted drafts in 97190, only 18 were below 50 tokens. A 16–18 word stem and single-word options in 97210 raised that fraction to 388 of 419. Only 71 passed initial overlap, 65 survived within-batch screening, 43 passed consensus, 12 passed challenge and three reached blind review. Two survived final screening. The longer 97200 trial also retained two after final screening despite three manual keeps. diag97224.py reads the per-wave stage counts. The 97230 pilot varies settings to test novelty under unchanged thresholds.

## Context relevance in short science questions

With 512 attempts each, 97220 sent 85 to model review and five to manual review, retaining two. Adding 32 rotating settings in 97230 sent 209 to model review and 24 to manual review, retaining three. Several settings sounded forced or introduced unsupported assumptions. The increase in review load exceeded the gain in final rows. Pilot 97270 asks for a natural application of the same principle instead of prescribing a setting.

The generated arithmetic expression for the setting index was malformed in drafts 97250 and 97260. Both jobs exited before writing any rows. After correcting that index and compiling the draft modules, retry97250.sh and retry97260.sh each completed 512 generation jobs. Their bank counts are 457 and 421. Check the retry logs for the two screening runs and compile the generator itself in future launches.

## Round 196 and follow-up batches on 20 December

refresh96405.log verified snapshot 18dd79581818 with 459,154 provisional rows and all 2,713 expected additions. No IDs were missing or extra. The 141 additions were 122 logic and 19 science. There are 451,323 score passes, 6,071 holds, 1,749 candidates and 11 retries.

trial97064.log verified 526 distinct logic placements. rehearse97284.log verified 71 science placements with 802 pinned files. combine97305.py and handoff97305.sh queued round 202 after round 201 with 15 more science and two more logic placements. These queued totals remain separate from verified publication.

Pilot 97280 kept the short prompt from 97270 because a substitution missed its target. The long version ran in 97290 after checking the exact requested phrase in the generator. The short pilot retained three after six manual reviews and the long pilot retained two after ten. Both await a later publication. Validate each new prompt against its intended text before generation.

## Earlier duplicate screening and new science topics

The zero-eligible logic pilot 97070 stopped at its nonempty assertion. diag97334.py reproduced the only manual keep being rejected by the normalized question key, with no group conflict. Starting with logicmatch97081.py, check groups and all five existing text keys before assigning reviewers, while retaining the final admission check. Of seven reviewed in 97080, two passed both manual and final checks. trial97084.log verified 528 disjoint logic replacements.

Science waves 97310 and 97320 kept zero of eleven and one of seven respectively. A new list of 128 topics in ../science95990/arc_topics28.txt gave eight final placements from 19 manual reviews in 97330 and 13 from 35 in 97340. In the latter wave the reviewers explicitly considered repeats of the earlier short trial. The second list in ../science95991/arc_topics28.txt is under test in 97350 and 97360. These small trials also vary prompt length and content.

rehearse97364.log confirmed 98 cumulative science placements with 970 pinned files. combine97405.py and handoff97405.sh queued round 203 with 27 additional science and two additional logic placements after round 202. The installer requires the prior verified receipt before proceeding.

## Short-slot coverage

dist97384.py found 211 open DFM ARC Easy four-choice slots after the 98 replayed replacements, including 84 below 40 tokens. The second topic set retained 13 across 38 manual decisions in 97350 and 97360. The third set in ../science95992/arc_topics28.txt retained ten across 38 in 97370 and 97380. With explicit eight-word context and eight-word question targets in 97390, 273 of 404 formatted items were at most 46 tokens. None of the ten manual packets was assigned to a slot below 40, since the current matcher picks the closest eligible length. Counts of drafts below a length cutoff do not measure filled slots.

trial97094.log verified 531 distinct targeted English logic replacements after three new keeps. The remaining eight include three short slots with lengths 64, 72 and 82. The standard 95-token minimum cannot reach the first two within the 20 percent slot tolerance.

## Round 197 and short slot routing

refresh96605.log verified snapshot 4dc23678a7e7 with 459,266 provisional records. The 112 new placements bring the cumulative additions to 2,825 with no missing or unexpected IDs. There are 451,435 score passes, 6,071 holds, 1,749 candidates and 11 retries.

The longer English logic pilot 97410 retained zero, so the short pilot 97440 uses the successful gate history through 97093 and the measurement history through 97410. It follows the shorter 96890 format and targets lengths 64, 72 and 82. The original slot, answer and overlap limits remain in force. Starting with dfmmatch97451.py, rank eligible science placements below 40 tokens first if the candidate is within 10 percent of the slot length. Ties and all other eligible placements use absolute token distance as before.

rehearse97454.log verified 129 cumulative science placements with 1,166 pinned files. combine97505.py and handoff97505.sh queued round 204 with 31 science and three logic additions after round 203. The three short logic candidates in links97441.json matched the desired lengths but all three were held after blind review for a nonunique answer, an unstated uniqueness assumption or weak distractors.

## Short ARC Easy format pilot

The 97450 priority matcher assigned one of nine manual candidates to a slot under 40 tokens. Waves 97450 and 97460 retained three and seven respectively. The old general science renderer required 16–66 words in the stem and 39–145 tokens overall, making targets under 33 tokens unreachable. The dedicated 97480 and 97490 renderers select stems of 10–15 words and 30–42 tokens overall for the short ARC Easy slots. The prompt format, option checks, rationale requirement, answer key, 20 percent slot tolerance, lexical and semantic checks, independent reviews and publication checks are unchanged. Trial 97480 produced 91 formatted rows, including 17 below 39 tokens, and sent 24 to the automated reviewers.

Both 97470 short logic candidates were held. The generated request still included a variable reasoning goal. The two questions reaching blind review concerned sampling despite the separate ordering instruction. Pilot 97520 replaces the variable goal with relative ordering and requires a before or after relation in the context before model checks. This word filter alone cannot verify the inference. The 97490 compact science prompt specified five context words and six question words. Of 429 formatted drafts, 198 were below 39 tokens, compared with 17 of 91 for 97480. These are counts before overlap and quality screening.

## Short-prompt evidence and reviewer formatting

The compact science trials 97480, 97490, 97510 and 97530 retained one of 12 manual candidates. Its target was 37 tokens. The standard-format 97450 and 97460 trials retained ten of 34, including one target of 39 tokens. Pilot 97550 returns to the longer format with the topic list from ../science95994/arc_topics28.txt. The short slots remain open.

All three blind candidates from logic 97520 had valid keyed orders but failed exam quality because the answer repeated a premise or followed trivially. Exhaustive enumeration gave five possible orders for the first item and one each for the other two. consensus97520.data had 75 accepted, 61 rejected and 58 transport failures. Of the 58 final attempt errors, 55 were solve format failures and three were response envelope failures. The 97540 trial requests an interior rank and changes only the independent solver response instructions in review97540.py. It keeps both reviewers, answer permutations, response parser, retry limit and challenge checks. The new review file is pinned in agigate97543.py.

rehearse97554.log verified 140 cumulative science placements with 1,334 pinned files. The 11 beyond round 204 have not yet been published. The 97540 solver prompt did not improve response reliability in this sample. Of 34 initial reviews, three passed, 19 were rejected and 12 failed response checks, including 11 final format failures and one envelope failure. The generation goal and number of formatted candidates also differed, so this is not a controlled comparison.

## Round 198 and BBH pilot on 20 December

refresh96805.log verified 459,295 provisional rows and all 2,854 cumulative additions with no missing or extra IDs. The 29 additions were logic questions. The 451,464 score passes are separate from 6,071 holds, 1,749 candidates and 11 retries. rehearse97555.log verified 146 cumulative science placements with 1,362 pinned files. combine97605.py and handoff97605.sh queued the 17 new science additions after round 204.

The BBH inventory check diag97558.py counted 4,564 published and 5,148 screened against the 5,571 target. The screened but unpublished subset includes 157 movie recommendation, 135 translation error, 111 ruin names, 100 disambiguation, 79 snarks and two adjective order rows. The remaining 423 lack screened candidates. dist97615.py counted 250 disambiguation targets with aggregate answer counts A 78, B 97 and C 75. All have demonstration key sequence A A C. Retain the three independently checked demonstrations and one target structure without using held-out examples in generation.

The GLM pronoun resolution trial 97610 generated 1,024 jobs, 973 drafts and 827 formatted questions. Initial screening sent 702 to the two Gemma reviewers. Of 293 approved by both, packet97611.py selected 155 after additional similarity checks. Manual reviewers retained 29 with 14 A, 13 B and two ambiguous C answers. This limits complete prompts. The follow-up 97620 targets ambiguous references, and 97630 targets causal clues. bbhmeter97613.py counts individual questions separately from complete prompts starting in report 21. None of these trials is yet registered for publication.

## BBH packing and recovery verification on 20 December

The follow-up independent checks retained 5 of 17 manually reviewed ambiguity items from 97620 and 15 of 105 causal items from 97630. Across the first three trials, pack97640.py screened 49 manual keeps together and retained 21 A, 20 B and seven C items. Seven complete prompts use 28 distinct questions, with three A and four B target keys. The gate97640.py replay checks the original held slot, target answer, length and underlying review records. The dry run passed. Round 206 is queued after 205, so none of these seven count as published yet. Trials 97650 and 97660 target natural ambiguity and physical reasoning.

The user's confirmation applies only to the [previously adjudicated pair](mimir-benchmax-c-round155.md#approved-internal-pair-exception-on-20-december). verify97654.py checked that all 75 recovered IDs remained present in the stable 28e8a2447be1 manifest of 459,295 rows. The confirmation does not authorize freezing lexical weights or exempting any other pair.

## Round 199 reconciliation on 20 December

Snapshot 6bc421130214 added 31 rows. In addition to nine logic and 20 new science rows, two existing English ARC-Easy source rows at 67615 and 69120 entered the provisional manifest. The initial expected-set comparison stopped the queue. repair97005.py pins the two additional UIDs and requires the complete unflagged source records to match snapshot 28e8a2447be1 exactly. The replay verified all 2,885 cumulative additions against 456,441 baseline rows, with 451,495 score passes, 6,071 holds, 1,749 candidates and 11 retries. There was no new overlap exception.

recover97656.sh sequences rounds 200 through 206 after the former waiting processes exited. Follow resume97105.log through resume97705.log and repair97105.log through repair97705.log. mirror97656.sh forwards actual round-start lines into the former logs for the existing receipt readers. The BBH trials 97650 and 97660 yielded one and eleven manual keeps respectively. pack97670.py excluded every previously allocated question and slot and found just one further complete prompt. The offline replay passed. This eighth prompt is separate from the seven queued for round 206.

## BBH ambiguity and sarcasm trials on 20 December

Trial 97680 used possessive pronouns with paired participants. Of 1,024 jobs, 935 met the format checks, 901 reached review and 232 passed both model checks. Of 102 blind decisions, only eight survived. Distributive pronouns and repeated ownership examples often gave an illusion of ambiguity. Keep both independent reading and rationale checks.

dist97813.py found 178 production snarks prompts with the demonstration sequence A B A, and 82 A and 96 B targets. diag97813.py found 79 held bbh-language slots, 48 A and 31 B. Trial 97810 formatted 402 of 512, sent 226 to review, received 173 dual approvals and sent 90 to blind review. None survived. The key was shuffled correctly but explanations using option positions could become false. Stock cues also made the task too easy. Do not repair these by changing the answer or explanation. Trial 97850 requires explanations grounded in details without positional language, excludes frequent cues and requires lexical overlap between the alternatives. Count the questions separately from full prompts in the throughput meter.

## Round 207 queue and SocialIQA source audit on 20 December

Trial 97830 retained 14 of 101 blind reviews after 364 dual approvals. Of 512 jobs in 97850 only 94 passed the stricter format filters, 13 reached review, nine received dual approval and two survived the combined screen. Neither survived manual review. pack97814.py found five more complete disambiguation prompts and zero snarks prompts. dry97814.py replayed those five and the outstanding eighth prompt over the prior seven placements. These 13 prompts use 52 distinct questions and 13 slots. launch97814.sh queued six for round 207 after the stable round 206 receipt. They still require the global publication gates.

audit97861.py mapped all 1,121 published SocialIQA rewrites to their source receipts. The other 62 published rows comprised 52 original replacements and ten retained originals. The audit excluded all linked seeds and successful rewrites, then identified 12,321 original training questions beyond the first 6,000 with no surface defect. These are candidates only. Of the first 1,024, 527 survived lexical and semantic screening for original97861.py. Both independent solves passed for 334, both editors for 219 and both copy reviewers for five. All five independent blind choices matched, but none met the quality bar. Keep all five out. Report 22 includes this separate pilot. Avoid scaling the same approach without evidence of higher yield.

## Round 208 science queue on 20 December

length97869.py found 163 four-choice ARC-Easy targets after subtracting the first 146 placements from the pinned 309. Of those, 117 were shorter than 50 tokens. Exclude indices 2375 and 3880 from further matching because the two original source records now appear in the round 199 manifest. This leaves 161 potential placements before the new trials.

In 97870, 493 drafts produced 89 formatted compact questions, 15 overlap passes, 12 dual approvals and two challenge passes. Both failed blind review. The longer 97880 trial produced 510 drafts, 384 formatted questions, 202 overlap passes, 169 dual approvals, 61 challenge passes and 24 blind decisions. Three survived and passed the final comparison. rehearse97885.py replayed 149 cumulative placements with 1,418 pinned files. handoff97905.sh queued the three new ones for round 208 behind round 207. These remain unconfirmed until the stable publication and answer-bank receipts pass.

## Round 200 and consolidated round 201 on 20 December

Round 200 published 459,350 provisional rows at snapshot 1b672d8d7a71. The original 19 expected additions were joined by four original ARC-Easy and one ARC-Challenge training questions. released97923.py and why97924.py established that their five closest Set C neighbors were replaced. releases97924.py requires unchanged unflagged source rows, a previously failing within-C neighbor that was actually replaced, an unchanged held-out score and both new scores below 0.9. verify200v2.log verified all 2,909 additions, 451,519 scorer passes, 6,071 holds, 1,749 candidates and 11 retries.

This supersedes the earlier queue through round 208. The prior wrappers stopped when the five unexpected additions failed the exact-set assertion. Two now occupy slots reserved for later replacements. gate97927.py protects these slots. dry97925.log replayed 110 new science and 13 complete BBH prompts. handoff97928.sh combines them with nine logic additions in one round 201, with the cumulative comparison in verify97928.py. Check combined97928.log and receipt97928.log after registration and staging. Do not start the superseded wrappers. Trial 97920 produced one manually reviewed item that failed quality checks and is excluded.

The MMLU rehearsal pool97910.py, audit97911.py and rehearse97912.py verified generation origins, votes and 195 distinct vacant slots after holding the new committee question at index 4064. Removing either of the historical Buddhism items in a hypothetical fit gives a 0.198993153625145 maximum in two independent calculations. This is a diagnostic only. Both rows remain present. A replacement needs new verification, explicit approval to supersede the published record and a fresh fit. No further exception was applied.

Registration for consolidated round 201 installed nine logic, 13 BBH and 110 science placements and began staging at 21:48:02 CET. The new placements have not yet passed the publication checks. World religions pilot 97934 used only open slots, excluding pending placements. Four GLM replicas processed 72 requests. Local server PID files are named after the first GPU of each pair (0, 2, 4 and 6). Two workers initially looked for the wrong files and exited before opening their output files. They were rerun with the corrected paths. Of 63 valid drafts, 38 matched open slots, 14 cleared initial screening, seven passed dual reviews and two passed the additional challenge and prescreen. This pilot does not modify either published Buddhism question.

Continue with the [round 201 review](mimir-benchmax-c-round201.md).
