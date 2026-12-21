---
type: Plan
title: Mimir BenchMax C round 90 review
description: Verification of multilingual instruction repairs and subsequent Set C coverage.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-19
confidence: high
---

# Mimir BenchMax C round 90 review

This continues [source recovery](mimir-benchmax-c-recovery.md) under the [Set C plan](mimir-benchmax-c.md). Paths below are relative to `logs/analysis/mimir-benchmax-a-v1/set-c/`.

## Multilingual follow-up on 2026-12-19

Check3570 found the twelve registered ARC UIDs without flags in intermediate screen 4c2681ec8560. The other eighteen tracked UIDs were absent. This screen began before those registrations. Check the subsequent snapshot before drawing conclusions.

Repair3568 covers pool3547 indices 6, 7 and 11 through 15. Five passed both reviewers and preflight3571. Chain3571 compares all lexical neighbors against the inspected preview before registering. Repair3572 covers indices 7, 15 and 16 through 22. Of five dual passes, exclude 15 because the Czech prompt d7aaa0f69848 also asks a neighbor about borrowing a ladder for apple picking and requires the same quotation format. The cosine was only 0.761. Subset3574 preserves the original review lines for the remaining eight attempts. Four passed preflight3575. Chain3575 checks the live neighbors and uses only that subset. Indices 7, 15, 17, 18 and 19 still need new proposals. Keep the corresponding original drafts out of automatic registration.

Check chain3558, chain3566, chain3571 and chain3575 logs before counting the 18 pending repairs. A running screen holds an exclusive lock during which the comparison workers wait. Use the subsequent stable manifest for verified coverage.

Audit3576 verified one receipt for each of the 197 distinct pool entries. Of the 90 that passed both editors and initial filters, 81 are beyond index 22. The first 23 positions have 18 distinct preflighted repairs across 11 languages. Repair3577 tests new texts at the remaining five positions. The Greek and Slovenian drafts did not obtain both votes. Do not count unregistered repairs as provisional coverage.

### Estonian review and coverage on 2026-12-19

Two malformed Estonian instruction-active prompts at rows 170 and 481 triggered hold3579 in confidence_now.py. Only 481 was counted in stable snapshot 6feadf4c7655. Repair3580 preserves both sets of constraints including the repeated sentence check. Verify replacements with monitor3582. Audit3585 rechecks the 211 provisional Estonian instruction-active entries from pool3584 with both editors. Dual acceptance alone does not establish language quality.

From 00:19 to 06:13 CET, stable manifests 46c056c1d111 and 6feadf4c7655 gained 1,983 UIDs and lost 2,006. SocialIQA fell from 1,954 to 1,105 while all other tasks combined gained 826 net.

Audit3585 completed all 211. Both editors rejected 120, one rejected 45 and both accepted 46. Examples included Bengali script inside an Estonian hiking question and Sinhala inside an ethics question. Install3589 checked each receipt against pool3584 and held the 165 without consensus by original UID for future confidence runs. Repair3590 tests eight new prompts under the same checks. Three passed both editors.

Screen e07d2ba985b8 contains 27 of the 30 ARC, Pro and Web additions without flags. The three missing are the later Web3551 and Web3565 entries. Batch3577 registered three replacements. For 3560 the live comparison changed two neighbors, both DaLA grammar items unrelated to the lost darkroom key and greenhouse pots. Manual inspection cleared the retry under the registration lock.

Further manual inspection supersedes the idea that the 46 dual approvals are safe. They include the previously held row 481 and severe errors such as “konverentsipropozytsioon” and “kolleegidelemmele”. Install3594 holds the remaining 45 by original UID pending review. Together the three holds cover all 211 audited originals. Rewrite3593 and rewrite3595 cover 162 and 45 disjoint originals respectively, reserving 481 and three assistant drafts from repair3590. They use Estonian editing instructions and construct the explicit repeat requirement and repeated prefix separately before checking and voting. Audit3596 replays successful drafts into a manual review queue only.

Registration order matters when an earlier batch includes rejected attempts for a slot already repaired later. Chain3575 failed the duplicate check after 3577 registered. Subset3597 verified that only rejected receipts collide and all 21 successful original UIDs are distinct. Retry3600 queues the missing batches under the manual lock using hash-pinned successful receipts only, retaining the original drafts and checks.

### Estonian repeat requests on 2026-12-19

Direct inspection of dual approvals from the two rewrite queues found “keskklinn”, “readl” and invented vocabulary at pool positions 13–15 and 21. Keep the generated queue out of registration pending individual review. Audit3604 checked all 25 single repeat constraints. Each assistant replacement repeats the new substantive first paragraph verbatim and binds the checker to that paragraph. Of these, 21 passed both editors and four new attempts in 3606 received two approvals each.

Subset3607 combines three earlier 3590 approvals with 18 from 3602 and 3603, holding 58, 170 and 209 to avoid related questionnaire, concert and pottery scenarios. The cinema timing request matched its own retired original and a GSM8K cinema concessions cost question with a different calculation. Chain3607 requires agreement with the inspected lexical previews, registration and a subsequent stable snapshot. Chain3558 installed three. Chain3571 hit the same rejected receipt collision as 3575 and is covered by retry3600.

### Quantitative follow-up and registration on 2026-12-19

At snapshot 6feadf4c7655 the two largest gaps were 11,248 standard MMLU and 7,093 MMLU-Pro. Plan3608 selects 140 ten-option Pro slots across 14 courses absent from the current screen and plans 3003, 3071 and 3391. Chain3608 uses the four-line generator with two independent solution checks, two editorial votes, receipt replay and lexical and semantic comparisons. No automatic registration. Inspect units, plausibility, reasoning, distractors and thematic overlap before promoting any items.

Chain3581 installed both Estonian repairs. Retry3607 follows manual review of changes in lexical neighbors. Only one changed neighbor affected a retained item, an unrelated grammar example about a sea view for the lost keys request. Chain3610 found all twelve live matches unchanged for 3606. The prior meeting request in German asks to rearrange an appointment directly, while this request asks for a message with an inferred time. The old atlas story concerns a fictional island and authorship of the map, distinct from finding a passage near a woodpile. Repair3609 revises the remaining three scenarios with pool occupancy, piano tuning and bird tracks. All three passed both reviews and still require overlap checks.

### Additional WebInstruct training records on 2026-12-19

Source3612 extends course matching and recognizes inline A–D lists. It skips earlier normalized stems from 3155, 3392 and 3488 and checks against the source test split. Of 612 candidates, Web3613 matched 380 slots. Source3614 replayed the pinned files and rejected all six provenance mutations. Audit3619 checked source IDs and stems again under both marker rules, with 320 vertical and 60 inline examples. Hold3619 excludes 13 UIDs for marker inconsistencies, context, rendering or possible answer leakage. Blind3620 applies those exclusions and requires all three lexical scores below 0.25 before emitting only the subject and prompt for independent inspection. Model receipts alone cannot promote these rows.

Audit3596 accounted for all 207 Estonian rewrite attempts. Only 41 received both votes and cleared preliminary checks. They remain outside registration. Batch3560 installed six replacements after the live neighbor inspection.

Blind3620 yielded 119 prompts after 125 lexical survivors and six additional holds. Chain3618 changed one neighbor, a passenger buying a ticket unrelated to the piano tuning dialogue. Retry3618 queues the three reviewed drafts.

### Independent WebInstruct decisions on 2026-12-19

Answers3622 and answers3628 cover all 119 blinded prompts, with 22 independent answers and 97 holds including guard exclusions. Decisions3629 checks the partition. Exclude 5468 because the independent one-sided test result conflicts with the source key, and 1737 because the held ARC Mercury_7029785 question also asks about heat transfer from a hot drink to a cooler object. Within3623 found 20 related pairs using stems without numbers. Guard3626 also applies marker, context and possible leakage holds. Near3624 covers both reference banks and theme3624 provides six number-normalized matches per row. Watch3630 checks all 125 model receipts, writes review3630.json only on completion and grants no automatic admission. Keep these line numbers scoped to web3613, since older banks reuse unfilled slots.

Retry3600 installed the nine outstanding 3597 and 3598 replacements. Retry3607 installed 21. Check watch3607 and the next complete manifest for surviving coverage.

### WebInstruct registration checks on 2026-12-19

Audit3631 scanned 380 normalized stems against one another, the source test split, 498,740 inventory prompts and 477,116 screened candidates. The only hit was row 4736 within the wave, already excluded by the pair check. Audit3632 found no hits in nonoriginal train or panel variants or the special registry. Build3633 applies the hits by row and uses the independent answers, review receipts, checks against both semantic banks, source replay and comparison with all earlier quantitative receipts. Batch3634 covers 10407 and 10442. Its 134-item internal comparison had maxima 0.632 semantic and 0.183 lexical. Batch3635 adds 10583 and includes the two prior receipts.

Chain3610 and retry3618 registered four and three Estonian replacements respectively. Check3636 validates 51 distinct new instruction UIDs against the 51 prior slots across nine batches. The screen at 06:44 CET predates all nine. Verify the new screen and subsequent stable manifest before counting them.

Both 3634 and 3635 installed after internal comparison. Batch3637 checks 5518, which converts power to the operating characteristic at one fixed mean. The closest thematic candidate asks instead for the effect of a larger true effect size on power and type II error. Include both earlier receipt files in the comparison.

### Round 90 result and Pro inspection on 2026-12-19

Track3586 compared stable e07d2ba985b8 with 6feadf4c7655. The 451,334 provisional rows leave 49,020 gaps. All 27 additions were tracked UIDs, comprising 13 MMLU, 12 ARC and two MMLU-Pro. All 211 withdrawals were Estonian instruction originals, 113 multi-ifeval-et and 98 ifeval-et. None of the held UIDs survived. This snapshot predates the 51 instruction registrations. Track3643 compares the next stable snapshot.

Batches 3637 and 3639 installed and passed source mutation and proof exclusion tests. Lease3638 checked the nearby equipment lease questions. Row 10454 asks for lessor interest revenue after a payment at inception, whereas the retained Pro neighbor asks for initial lessee liability with payments in arrears. Batch3642 tests 10421 on discount rate versus bond price, distinct from amortization of a premium and call risk.

Audit3644 replayed the first 23 dual approvals in wave 3608. Fifteen independent solutions agree, eight are held. In particular both models selected positive work for friction opposing motion on 4814. There is no negative choice. Exclude that record from any promotion even though the receipt says accepted. Chain3644 compares the 15 remaining candidates before further review. The complete wave still needs its own review and replay.

Within3642 supersedes the earlier candidate assessment for 10421. Despite different accounting concepts it scored 0.745898 against 10409, exceeding the internal 0.70 comparison limit. Installation correctly failed before writing a gate. Exclude receipt3642 from future registered receipt lists. Holds3645 records this and separates high similarity Pro candidates for review.

### Follow-up on 2026-12-19

Batch3646 registered WebInstruct 5429 and 10592. The 139-row comparison passed with maximum semantic similarity 0.632 and lexical similarity 0.184, and the gate rejected the source mutations and proof exclusions. Batch3649 checks 10621. Receipt3642 is excluded from the registered list.

Extra3647 holds Pro 2264 against the ship draft question in held MMLU-Pro 11300, 5866 against an existing horizontal launch problem and 6879 and 6248 for lexical similarity. Original 4524 rounded the second travel time incorrectly despite the correct final answer. Manual3648 replaces the rationale with the exact sum and creates seven new questions for failed slots in the same courses. Chain3648 reruns both independent solutions and both editorial checks. Preserve assistant attribution for the seven new items and the editor on the revised item. No automatic registration. Round 91 began at 06:47:16 CET, before 3646 and 3649.

### Replayed WebInstruct batch and quantitative pilot on 2026-12-19

Audit3654 replayed all six new WebInstruct gates after 3649 installed 10621 and passed mutation and proof tests. Of 125 reviews, 40 passed both models, 11 survived combined initial review, and eight registered. Holds3645 excludes 10421 from the internal overlap check, 10429 for the same receivable collection journal entry as C MMLU d59de7f8, and 4346 for a poor subject match. The assignment to high school mathematics assumes an unstated business forecasting recurrence. The semantic logs from both runs matched byte for byte.

Calc3650 recomputed all eight manual keys and rejected eight mutations. Seven passed both models. Hold 3719 for an editor rejection and 3985 for a lexical score over 0.25. Theme3652 also identified similar collection period and Euler exercises, so 3403 and 4702 remain out. The two high lexical matches to 4524 in within3651 were unregistered drafts 3806 and 812 in bank3391. Within3652 repeated the comparison against the registered subset of that wave and found no flagged pair involving the proposed rows. Chain3653 checks the 12 lexical neighbors for 4524, 3031, 2906 and 4485 against the live screen before registration. Pre3653 was an isolated preview with the frozen screen and cannot establish registration.

### Round 91 and symbolic family 22 on 2026-12-19

Check3636 found all 51 multilingual replacements in the new screen with exact metadata and no flags. Five web3634 through web3639 rows also landed without flags. This precedes confidence scoring. The live nearest neighbor change for Pro 3031 was an unrelated three-outcome coin toss. Retry3653 registered all four reviewed items and rejected all eight altered fields. Wave3657 excluded 3,289 earlier review IDs, obtained 78 dual approvals from 120 new items and left 17 for blind review after lexical and slot checks. Neighbors3665 checks those 17.

Sym3661 supersedes sym3655 for symbolic slot accounting. The synthetic-main row number is a file position. Match its UID to the source line before grouping. This maps all 7,104 screened examples uniquely and reconciles the 2,829 missing provisional rows across four languages. Families 17, 22, 29 and 33 each lack 48 provisional rows.

Family 22 invents surname lengths inconsistent with the supplied names. Math3656 replaces those with twelve distinct counting contexts retaining the verified operation and source answer. The first Divvun pass caught two word forms. After correction all 48 went to independent expression and editorial review. Thirty passed with a qualifying English parent. Preserve the existing replacements at 724 and 1604, which are already different from the original English UIDs and have local translations. Only 23 drafts remain for overlap and proof review. Cross3660 uses the substantive questions without the repeated production instructions. Do not count these drafts before admission.

### Round 91 follow-up, 2026-12-19

Of 17 candidates from pro-review3657, independent review in answers3666 agreed with ten keys and withheld seven for editorial defects. Theme3667 and neighbors3665 identified overlapping questions on moral error theory, arousal non-concordance and the Dawes Act. Line 2496 was absent from snapshot 1c48353ec0b5. Register3659 installed six proofs after matching the snapshot and live screen. The finished quantitative pro3608 run had 40 automatic passes out of 140. Extra3671 found an open trajectory presented as closed and a productivity result of 33.66 missing from the options. The other five final candidates failed lexical or semantic distance checks despite correct keys.

Check3663 replayed all 48 math3656 drafts and votes and found no pre-existing approval on the selected slots. Install3670 wired 23 reviewed rows across nine slots into symbolic_fix_gate41 after checking unchanged original English parents and empty translation slots. The two previously rewritten slots 724 and 1604 remain untouched. Near3662 and cross3660 show some common objects but different questions and calculations. The regular semantic checks still apply. Coverage3668 queues rounds 92 and 93 behind round 91 under the same lock. Count these additions only after stable manifests confirm them.

Verify3670 replayed symbolic_gate40.approved and confirmed all 23 proof tuples including English links. Family 29 uses an unchanged subgroup when the denominator grows. Math3672 starts with four independent scenarios and checks the original total against both percentages before review.

### Additional source coverage and symbolic checks on 2026-12-19

Source3675 expanded subject matching over unused WebInstruct training records. Of 1,345 unique parsed candidates, 592 matched available slots. Source3677 replayed those and rejected six altered inputs. Audit3683 flags 18 UIDs for inconsistent choice markers or context/rendering problems. Always exclude hold3683.json and manually verify subject fit before registration. Web3679 queued 230 candidates after lexical filtering. Early3686 precomputes nearest neighbors while blind solving and editor checks run.

Math3672 yielded zero out of 16. Fifteen second-model expression fields were empty. The review script maps incomplete generations and request failures to the same empty field, so the exact cause remains unknown. Keep these out.

Family 33 replaces incompatible recipe measurements with counts in the same unit. Math3681 generated 47 after withholding a Faroese spelling issue. The expression matcher distinguishes multiplication by a unit numerator from direct division. Prepare3684 limited the corrected batch to the 36 unit-fraction drafts with no prior editor votes. Math_verified3685 checks identical prompts, exact rational equivalence, both vote sets and English parent links. Six original and eleven corrected candidates passed. Withhold the two farm rows for thematic similarity and two furniture translations for differing object terms. Install3685 registered 13 rows on five slots with no previous provisional UIDs. Keep the standard full screen and confidence checks.

Verify3685 confirmed all 13 parent-linked proofs. For WebInstruct use triage3688 with duplicate-pair, option-reference, answer leakage and source holds before manual review. Answers3689 withholds 10492 despite matching keys because a model used 380.98 rather than 381.98 and rounded the resulting ratio incorrectly. Select3690 saved the initial statistics candidate 5437 for further checks only.

### Stable round 91 and subject coverage on 2026-12-19

Track3643 verified snapshot 1c48353ec0b5 with 451,399 provisional rows, 48,955 remaining and no withdrawals. The 65 additions comprise 51 multilingual instruction rows (35 Estonian), eight MMLU and six MMLU-Pro. All six gate3659 UIDs are in this delta. Round 92 is queued behind the running refresh screen. Track3696 watches the next stable manifest.

Build3691 prepares separate proof batches from the WebInstruct training split using triage3688, receipt replay, independent solutions and fresh semantic checks. Batches 3690, 3695 and 3700 installed six rows total. Their cumulative comparison reached 146 rows with maximum cosine 0.632 and lexical similarity 0.184. Mutation and exclusion tests passed for each batch. These await screening. Plan3693 starts 140 quantitative MMLU-Pro candidates on 14 courses excluding earlier pilot slots. Proholds3699 records initial exclusions including a factor of one thousand error in the angular resolution choices.

Stream3701 inherited a historical slot exclusion that reduced the intended 20 subjects to eight. Audit3704 replayed 87 attempts with three model-approved drafts. The precision_first field on attempts3701 reflects the older order869 condition, but stream3701 actually performs the smaller model precision check first. Stream3703 supersedes this scheduling logic for new drafts. It keeps prior prompts and topics in deduplication but uses open slots from slots3698, excluding the live screen, pending registrations, manual exclusions, the WebInstruct batch and pilot requests and accepted slots. The 466 new requests cover all 20 intended subjects. Both streams are isolated from released and provisional data. Run receipt, overlap, manual and live slot checks before admission.

### Unused SocialIQA retries and independent reviews on 2026-12-19

Unused3705 found 449 first drafts from 2279 and 2283 with failed checks and no subsequent rewrite among the 12 earlier retry waves. It excludes the first 6,000 original-source reviews. Rewrite3705 takes only the source situation from stock2258 and generates a new inference item. The original source UIDs and first failure digests are retained. The two solvers see different option orders and both editors must accept. Audit3706 recomputes the index set, verifies each prompt, answer and decision, then checks against all earlier accepted revisions. Cycle3707 waits on the writer lock before lexical, context, semantic and slot checks. Further scenario review is required.

All three stream3701 model passes were held. The light-source question lacks a clear referent, the cosecant question has lexical similarity 0.353, and the remaining question reaches semantic similarity 0.759. Answers3713 retains five of the first 14 stream3703 drafts for initial comparisons only. Check3711 follows both symbolic families and the first three WebInstruct batches after registration, requiring identical source, group, task, prompt, key and slot.

Refresh at 07:18:28 CET completed 477,338 candidate rows. Check3711 verified the 23 family 22 and 13 family 33 records against their exact expected content and found no flags. The six WebInstruct rows were absent in this refresh, which started before they were registered. Do not count the 36 until confidence scoring. Web3716 passed the cumulative 147-row comparison and source mutation checks. Early3714 withholds question 13975 for similarity 0.760 and 7124 for lexical similarity 0.257 plus a close umbrella pricing analogue. The nearest held question to 5628 asks about a regression slope confidence interval rather than residual curvature. Independent review continues before registration.

### Round 92 and follow-up batches on 2026-12-19

Screen at 07:25:42 CET has 477,360 candidates. Check3711 verified 40 of 42 tracked rows without flags, all 36 math plus 3690 and 3695. Batch3700 registered after this screen started and is still pending. Web3724 and Web3728 installed four additional questions and passed mutation and exclusion tests.

Audit3704 initially stopped because stream3703 checked slot occupancy lazily while workers rematched requests. Finish3726 submitted just the missing 2333 and 2177 requests, preserving completed attempts. The replay now verifies 466 distinct attempts and 29 automatic passes. Three survived independent review and both neighbor thresholds. Crosscheck3738 obtained two fresh blind solutions with reviewed reasoning per item. Within3739 compared 155 cumulative rows. Registration 3739 installed all three after correcting the replay module import. Source and exclusion tests passed. Future cumulative comparisons must include web3738.data from bank3738.json along with the WebInstruct receipts. The stream3725 follow-up freezes the job list, uses individual cues for 228 medium-length profiles and excludes earlier request and accepted slots.

Unused-source retry 3705 finished 449 requests. Freeze3707 found 54 clean dual passes. Semantic3708 assigned 53, and the lexical and context filters retained 29. Manual3730 independently retained 32 of 54. Intersecting with the filters and unique answer triples left 18. Theme3740 withheld four for close social scenarios. Gate3734 installed 14. Combined3735 replayed 1,119 distinct SocialIQA slots with 835 remaining, versus 1,105 provisional in round 91. Await the subsequent stable manifest.

Final attempt receipts supersede the interim console counts. Repeat rejections were 180/466 in stream3703 and 3/228 in stream3725. Automatic passes were 29/466 (6.2%) and 22/228 (9.6%). The runs differ in subject and length distribution. Of the 228 requests, 155 failed the first editor. These rates precede independent review and overlap checks.

## Independent checks and fresh topics on 2026-12-19

WebInstruct 3679 finished with 92 of 230 model passes. Triage3688 retained 71 for independent review. Gate3743 registered rows 4513 and 10551, bringing registrations from this batch to 14. Legal questions 12084 and 12099 remained ambiguous. Within3743 checked 157 cumulative records.

Pro3693 produced 45 dual passes from 140 requests. Proholds3699 and numeric3749 independently verified 19 numerical keys. Item 3540 lacked its correct result of 97.25 among the options. Six cleared neighbor checks, with 1623 withheld for a self-correction in the rationale. Gate3755 installed five and rejected eight field mutations. Watch3755b supersedes watch3755, which incorrectly expected four records.

Stream3745 retried the 206 failed cues from 3725 without exposing the old drafts. Each author had six automatic passes from 103 requests. The two waves yielded six and four candidates respectively after independent review and neighbor filtering. All ten obtained matching fresh blind solutions with reviewed reasoning. Excluded 4058 for implicit GDP accounting assumptions and 2438 for missing initial balance. Within3759 compared 165 records with maximum semantic similarity 0.6702 and lexical similarity 0.1792. Gate3759 installed eight and passed mutation and exclusion tests. Future cumulative checks must include receipt3757.data from bank3748.json and receipt3758.data from bank3754.json. These registrations await stable coverage.

Stream3760 uses 132 fresh cues across eleven subjects. It asks for two relevant facts, stated assumptions and a specific reason to rule out the nearest distractor. Compare independent retention as well as model passes. Coverage3756 queues rounds 94 through 96 behind rounds 92 and 93 under the same lock.

## Precision rejection comparison on 2026-12-19

Stream3760 completed 132 requests. The first precision reviewer rejected 101 and the second rejected three more. Ten passed automatic review. Answers3763 retained four for neighbor checks and withheld six, including an incomplete law student stem and another weak-ties employment example. A rejected rectangle draft kept the old perimeter of 16 after doubling width from 3 to 6 at length 5. The correct 22 was offered as a distractor. Keep both reviewers.

Stream3762 uses exactly those 104 precision rejections. Requests are shuffled within subjects and split between a fresh attempt and a rewrite with the earlier synthetic draft. The two authors alternate in pairs within subject. Rates3764 checks attempt identity, unchanged cues and the exclusion of unchanged accepted stems. Compare final counts by author because group sizes may differ. As before, independent review and overlap checks follow automatic acceptance.

Pro3761 targets 127 new numeric questions across twelve courses with both Gemma models. Plan3761 excludes the prior five plan inventories as well as screened slots. The prompt asks authors to use exact arithmetic and explicitly check their proposed key against all distractors.

Stream3760 yielded two candidates after neighbor screening. Both 2402 and 3497 passed fresh blind crosschecks. Within3765 compared 167 records with maximum semantic similarity 0.67493 and lexical similarity 0.17923 rounded upward. Gate3766 installed them and passed mutation and exclusion tests. Include receipt3765.data from bank3763.json in future comparisons. The stable manifest remains authoritative.

Rates3764 recorded 3/54 automatic passes for rewriting and 4/50 for fresh generation. Independent review in answers3767 retained one rewrite and three fresh items before neighbor checks. This small pilot provides no clear evidence for switching to rewriting. In particular the rewritten street lighting question inferred a causal claim from a mere statement of temporal sequence. Keep checking the actual assertion in fallacy items.

## Round 92 and Faroese repair on 2026-12-19

Track3696 measured 451,445 provisional rows at stable snapshot 7e34875a3b8d, leaving 48,909. Versus 1c48353ec0b5, 47 entered and one MMLU-Pro contract item left. The gains were 14 English, 12 Swedish, nine Danish and one Faroese symbolic problem plus seven MMLU and four MMLU-Pro rows. No stream3762 rows cleared both independent review and neighbor screening.

Gaps3768 found 236 empty Faroese slots in the historical slots1869 inventory with matching provisional English parents before the next refresh. Nord3771 rewrote six family 124 yarn problems in Faroese, retaining the numerical quantities and calculating the second length as twice the third divided by its multiplier. All six cleared Divvun and both Gemma reviewers. Register3774 verified six additions among 4,646 local translations and installed the projection and parent checks. Await a subsequent stable snapshot.

Divvun flagged the mango compounds in 3769 and 3772 and the descriptive attempts 3770, 3773 and 3775. It flagged propangass and propan in 3776 and 3778. No overrides or registrations were made for those two families. Numeric3779 independently verified 14 keys among the first 26 dual passes in the ongoing Pro3761 pilot. Twelve were held, including ambiguous accounting periods and a prompt conflating a friction coefficient with a force. These checks precede overlap review.

## Supplemental SocialIQA and Faroese work on 2026-12-19

This expands the earlier SocialIQA rewrite inventory described in [multilingual recovery](mimir-benchmax-c-multilingual.md). Unused3781 found 1,295 previously unrewritten stock2258 training sources among the first 6,000. Each split the initial social2259 reviewers and had both social2260 neighbor scores below 0.83. These were ineligible for direct inclusion. The new wave uses the scenario only as inspiration. Audit3782 replays the source and rewrite receipts, both permuted solves and both editorial decisions. Freeze3783 and semantic3784 include the earlier 3707 batch and gate3734 in cumulative exclusions. Require independent checks before registration.

The four Faroese haircut slots retain the weekend surcharge and a weekday comparison. Nord3780 received one dual acceptance and nord3786 none. Nord3787 earned one more acceptance. Both retained items have Tuesday appointments and unchanged Monday prices. Register3788 installed 1378 and 1906 and left both Thursday slots unfilled. Round 93 began before this registration. Check3792 tracks both new translations and the six previously registered yarn problems.

Numeric3779 checks 25 keys among the first 44 Pro3761 dual passes. The 19 withheld items include an impossible sphere volume and a price floor without a supply curve. Theme3790 and theme3791 search existing material for related scenarios. The bakery oven question 507 has a closely related bakery marginal product example in C. Early3793 is a preliminary comparison only while the final request remains outstanding.

## Parallel review and format trial on 2026-12-19

Rate3795 monitors net changes against 7e34875a3b8d (451,445 rows). Independent Winogrande, Danish civics and SocialIQA review began around 07:52 CET. Round 93 began earlier so its delta cannot establish a speedup. The gateway health check reported both Gemmas healthy but /metrics returned 404, leaving queue utilization unknown.

Install42007 verified and installed 11 guide-backed questions after 17 of 30 received dual blind and editorial approvals. Held 675 and 1176 for redundant facts, 683, 464 and 1186 for answer leakage and 751 for proximity and weak distractors. Civic placements increased from 429 to 440, adding eight DFM and three EuroEval slots. Check3792 saw all six yarn translations with exact content and no flags in the 07:52 screen. The two haircut translations were registered after its start.

Pilot3796 pairs 83 JSON requests with 83 plain line requests balanced by course and author, using different slots and identical downstream checks. Raw format counts are biased because the pilot rejects Markdown wrappers that the main JSON parser handles. Chain3799 waits on pro3796.lock and replays previously failed fenced drafts with full independent solves and editorial checks. Audit3799 combines receipts by original index and checks unchanged draft content. Only exact outer fences are removed. Tests confirmed that trailing prose, missing closing fences and preambles are left untouched.

Pro3761 completed 127 attempts with 44 dual passes and 25 independent numerical checks. The preliminary screen retained 163, 788, 5580 and 8064. Withhold 8064 for another unpolarized beam and successive polarizers example in C. Queue3798 waits for the full semantic and cumulative checks before registration.

## Gateway recovery and parallel placements on 2026-12-19

Superseding the 07:52 metrics observation, all four endpoints on 130.225.164.228 port 8000 responded after the 08:00 CET gateway interruption. Use /metrics/json for current gauges, /metrics/history for samples, /metrics for Prometheus and /metrics/raw?model=gemma-4-31b or the 26B model name for raw counters. Metrics3814 computes deltas and observation-weighted interval latency. At 08:01:57–08:02:56 CET all 60 samples showed zero Gemma waiting requests, with means of 24.18 and 7.32 running. The single reported GPU averaged 100 percent utilization. Resume3811 restarted the two exited streams at 1169/1295 SocialIQA and 105/166 format attempts. Both wrote new receipts after recovery.

Register41012 installed 176 original-order Winogrande XL replacements, 109 standard and 67 DFM. Cross41013 compared against 932,517 distinct reference vectors and within the batch. Mutation tests passed and the prior 774 assignments were preserved. Install42015 added 20 DFM and two EuroEval Danish civics placements after verifying 238 guide pages. Prior 440 placements are intact.

Pro3761 finished with 44 dual passes and 25 independent checks. Final neighbors removed 5580 and the similar polarizer question 8064 was withheld. Gate3798 installed 163 and 788 and rejected eight mutations. Wave3800 ran an editorial cascade on 88 candidates, with 27 rejected by the first reviewer, three rejected by the second and 58 dual passes. Nine survived slot and lexical checks, five passed independent review and register3802 installed 3290 and 4519 after theme review. Watch3813 and watch41015 track later manifest inclusion.

## Throughput comparison on 2026-12-19

SocialIQA wave 3781 completed 1,295 attempts. The source replay verified 149 dual passes, 141 matched free slots, 68 of the 149 had defensible independent answers and the intersection with all checks left 24. Retry43017 confirmed 1,143 cumulative registrations in simulation and rejected 20 altered fields. Install42027 and install42033 added 40 Danish civic placements, reaching 502 with no displacement.

Wave3815 draws 800 distinct, previously unused scenario seeds with source similarity below 0.80. Both original reviewers rejected the original items, so only a situation is used to inspire new questions. The source answers are never used as evidence of correctness. Four randomized blocks of 200 requests use 4, 10, 10 and 4 workers. Report3821 measures attempts per minute and samples shared server activity during each block. Concurrent workloads and differing generations can confound the comparison. Use final independently verified rows per unit time for acceptance throughput.

### 2026-12-19 — Format trial and review throughput

Verified installations under the shared lock include SocialIQA 43005 (+24), Winogrande 41021 (+100, 950 to 1,050) and Danish civics 42040 (+11, 502 to 513). These are local registrations pending merged coverage. The 515 civics dry run preceded two further holds.

The paired MMLU-Pro format trial 3796 with 3799 replay recovered 10 additional dual passes from 43 fenced drafts by removing the wrapper and repeating the checks. Corrected dual passes were 26/83 for JSON and 15/83 for lines. Independent review in answers3824 kept 17 of the combined 41 for overlap screening. The equivalent3823 regression flags duplicate exponential choices such as item 5717. These counts do not measure final placements. Reviewer supply varies by task, so use per-task depth after automated checks alongside server metrics.

Screen 8ec5daa62076 reached 451,495 provisional placements, 48,859 unfilled. Compared with 7e34875a3b8d, 50 additions and zero losses comprised 23 standard MMLU, 14 SocialIQA, seven MMLU-Pro and six Faroese symbolic math rows. This snapshot predates the parallel registrations.

All 17 independently retained format-trial rows failed overlap screening in check3825. Sixteen reached lexical similarity of at least 0.25, and the remaining row 7106 reached semantic similarity 0.778. No registrations. Pilot 3826 uses 180 previously unused slots with specific applied settings, JSON wrapper handling, ten concurrent workers and unchanged lexical and semantic cutoffs.

### 2026-12-19 — Local Gemma capacity

The SocialIQA 3815 trial completed four 200-item blocks. Four workers took 194 and 196 seconds with 20 and 24 dual passes. Ten workers took 85 and 86 seconds with 17 and 21 dual passes. Including startup, throughput rose from 6.77 to 13.33 dual passes per minute. Shared background traffic varied. This measures automated passes only.

Winogrande 41042 and 41058 reached 1,077 registered replacements. The last 11 are original assistant drafts with dual Gemma checks, separately pinned in report41060.md. Danish civics 42046 and 42054 reached 541. Verify actual placements against a later complete screen.

Local deployment files are in the sibling directory logs/analysis/mimir-benchmax-a-v1/local-gemma. The user specified NVIDIA NVFP4 for both models, superseding the initial Google FP8/BF16 startup attempt, which was stopped before inference. Pinned NVIDIA revisions are Gemma-4-31B-IT-NVFP4 at 4135a98a9b728a548947683219633b25682223ac and Gemma-4-26B-A4B-NVFP4 at a19cfe00be84568a6867111c9a68c9c44fdcffe6. Both declare ModelOpt NVFP4, BF16 model dtype, excluded self-attention and FP8 KV. Use audit vLLM 0.27.1 without the unsupported --disable-log-requests flag. The local-only pool on 18899 routes by served model and least active requests to 18900–18904 for 31B and 18905–18907 for 26B. The split reflects higher 31B concurrency on the remote gateway. The remote service is unchanged.

Local setup notes, same date. The 31B NVFP4 trial at utilization 0.31 reached 57,888–58,168 MiB including CUDA overhead, above 60 decimal GB. Superseded by 0.29 for both models. The 26B FlashInfer fp4_quantization_100 build failed on missing cuda_bf16.h, cuda_runtime_api.h and cublasLt.h. Sourcing headers.sh exposes the audit environment's targets/x86_64-linux/include and include/cccl via CPATH, plus lib via LIBRARY_PATH. The cached Ninja build then completed all seven remaining steps. Checkpoint inspection found packed 31B MLP and 26B expert weights with BF16 self-attention. vLLM reports default FP8 scales and differing 26B fused expert scales. Compare using the actual blind prompt in compare3830.py. The earlier compare3829.py 32-token probe truncated explanations, so its counts cannot measure accuracy.

Danish civics 42066 and 42072 reached 568 local registrations. SocialIQA 3815 at four versus ten workers produced 10 versus 11 preliminary shortlists, pending the final overlap pass. The independent semantic3828 preview does not authorize registration.

The 26B first launch also builds fused_moe_trtllm_sm100 once. Compilation and assembly took about eleven minutes on this node. During the build, all three engines stayed on the model-loaded log line while one process built the shared kernel. Verify compiler children and cache progress before diagnosing a stall. The 31B pool scored 17/17 on the same small accuracy probe as the remote 31B with the full blind-solve prompt.

SocialIQA replacement gate 43205 supersedes the unused 43105. Fresh comparison cleared changed neighbors 8, 43 and 56 and held 27 and 31. The installed replay verified 1,163 total, including 20 new placements. Each worker setting produced ten final shortlisted items per 400 attempts, for 92.3 versus 210.5 per generation-hour excluding screen time. Danish civics reached 621 registrations through 42119. These figures require merged verification. The 3826 pilot produced 65 dual approvals from 180 requests, 39 passed the lexical filter, 35 also passed the semantic filter. Manual review remains necessary.

All eight local engines passed direct generation via probe.py. Runtime validation in validate.py checked modelopt_fp4, BF16 and FP8 KV for each engine. Both local models matched the remote endpoints on 17/17 independent answers each via compare3830.py. This small, previously solved set is a smoke test only, insufficient to establish equal quality. The 31B rows were dispatched first through first3830.py. Real Set C wave 3827 is isolated from remote receipts, with 185 planned slots and 16 concurrent requests through http://127.0.0.1:18899/v1. GET /status at the same host and port shows per-device calls and active requests. Under load every server received work and resident process memory was 56.79–57.22 decimal GB. The active Adaptive C scheduler has only a train row. Recheck resident allocations before any future colocated work. GPU compute is shared, so record the cost in training seconds/step with speed.py.

Danish citizenship 42141 completed the local 635 slots (621 plus 12 DFM and two EuroEval). Merged validation remains pending. With the local batch active, training steps 38264–38279 had median 2.63 s compared with 1.47 s for steps 37240–37339 before startup. These short nonrandom windows indicate substantial compute contention even with safe memory headroom.

### 2026-12-19 — Throughput and independent review

Wave 3826 took about 868 seconds including the last receipt for 65 automated passes. From 35 overlap survivors, answers3838 and check3839 retained 12 independent solves. A thematic search in theme3840 found similar capillary and thermal stress problems in C, withholding 6482 and 1556. Gate 3841 installed ten after dry replay and eight mutation checks. The combined screen has not yet credited them.

The initial local and remote rates came from separate runs. Do not report their sum as measured combined throughput. Pair3842 schedules concurrent local 3843 and remote 3844 after the current 3827 generation lock releases. The plans contain 147 disjoint pairs, matched on course and author, with target length difference at most 22 tokens and randomized pool assignment. Each uses 16 workers. Use rate3845.py for elapsed generation and dual-pass rates. Compare subsequent overlap and manual retention separately.

Local wave 3827 completed 185 attempts and replayed 79 dual passes in 378 seconds (753 per generation-hour). This supersedes early extrapolations for this batch. The remote 3826 comparison had 65 from 180 in 868 seconds, with a different slot mix and worker count. Matched waves 3843 and 3844 both started at 08:41:36 CET. The script paired3849.py verifies disjointness and matching, and computes combined throughput from the common wall interval. The pre3851.py workers prepare previews for comparison against 90 previously registered questions. A separate cross-wave comparison is still required before registration.

### 2026-12-19 — Round 94 and local review

Snapshot 274cde8de488 has 451,961 provisional placements and 48,393 missing from the target. delta3860.py verified 469 additions (303 Winogrande, 138 Danish civics, 24 SocialIQA, two MMLU-Pro and two Faroese symbolic) and three losses (one each in MMLU-Pro, TriviaQA and Finnish TyDiQA) versus 8ec5daa62076. Subsequent registrations require a new combined screen.

Local wave 3827 yielded 38 of 79 dual passes under both overlap thresholds. Independent review kept eight. The additional theme3859 scan identified a hydraulic press problem closely matching held-out 9953. Gate 3862 withheld it and installed seven after dry replay and eight mutation checks. The two pools yielded 38 versus 35 candidates for manual review and seven versus ten registrations for these separate pilots. Generation-only rates exclude the time for screening and review. For the simultaneous comparison, joint3863.sh also checks both new pools against each other and these seven registrations. Danish idiom gates 42207 and 42213 brought direct registrations from 149 to 178.

Local matched wave 3843 completed 147 attempts with 75 dual passes in 269 seconds. Its overlap stage waits on the shared screen lock. Local 3869 separately uses 148 fresh quantitative slots and 12 workers with changed scenarios and explicit rounding guidance. Do not mix its results into the matched comparison. Independent MMLU wave 43316 installed nine after dry replay. Danish idiom wave 42222 finished scanning the remaining 322 of 808 drafts and installed 13 more, bringing direct registrations to 191. These additions are pending merged coverage.

Matched comparison 3843/3844 completed with 75/147 local in 269.1 s and 68/147 remote in 421.4 s. The combined 143 automated passes took 421.4 s from the common start, equivalent to 1,222/h for the paired generation interval. Concurrent background demand varied. Quality and throughput after screening are separate outcomes. Preview3876 uses a separate cache and prior snapshot 274cde8de488 while the canonical comparisons wait for screen.lock. Its results are for review prioritization only. Both cohorts passed raw replay before preview. Economics 43410 installed nine after slot collision and mutation checks. Danish idioms 42229 installed six, reaching 197 direct registrations.

Preview3876 found 40 local and 27 remote manual-review candidates after corpus overlap filters. That is 535 and 231 per generation hour respectively, or 572 combined per hour over the common 421.4-second interval with the local pool finishing early. This measures a matched MMLU-Pro batch and excludes screening latency, cross-candidate exclusions and final review. Danish idioms 42230 and 42236 installed two and three respectively, reaching 202 direct before global screening.

Wave 41117 installed 15 MMLU rows after 105 slot matches, 41 screening passes and 17 dual approvals. Seven are high school statistics, seven high school mathematics and one elementary mathematics. Watch41119 checks placement. For matched 3843/3844, 19 of 67 preliminary survivors passed independent solving. Within3887 and theme3886 flagged a repeated constrained thermal stress problem and an inverse draft problem close to held-out 11300. Two more were too simple. Chain3888 checks the remaining 15 against the canonical screen and tests both model transcripts before installation. Quantitative wave 3869 produced 70 dual passes in 148 attempts, 32 lexical survivors and eight provisional manual selections. Reject implicit changes to force direction, wrong rounding, redundant answers and repeated numerical setups even when both teachers agree. Wave 3889 covers 141 fresh theoretical physical chemistry slots.
