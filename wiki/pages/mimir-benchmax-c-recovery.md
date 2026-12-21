---
type: Plan
title: Mimir BenchMax C source recovery
description: Verification of source exercises and multilingual instruction recovery for Set C after round 85.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-19
confidence: high
---

# Mimir BenchMax C source recovery

This continues the [placement review](mimir-benchmax-c-placement.md) under the [Set C plan](mimir-benchmax-c.md). Paths below are relative to `logs/analysis/mimir-benchmax-a-v1/set-c/`.

## OpenStax continuation on 2026-12-19

In `extract3075.py` fifteen further local checkouts produced 24 directly usable keyed exercises, all from Statistics. The XML shape audit in `shapes3080.py` distinguishes external exercise references, unkeyed questions and keyed exercises. External references alone supply no verified answers.

Wave 3076 matched 102 microbiology and four statistics items. All 106 passed source replay, 13 passed the lexical limit and 12 reached manual review. Hold 5488 because earlier school district sampling questions closely match the reasoning despite a low similarity score. Gate 3088 installed only 780 and 853. The 36-item within-source check found maximum cosine 0.5441 and maximum lexical score 0.0873. Source mutations and five exclusion tests passed.

For unkeyed items, `unkeyed3081.py` retains only source questions with no solution element. `blind3082.py` enumerates compatible profile and label combinations and omits the answer field from the stored candidate. All 668 matched items passed `source3086.py` against their pinned sources. Of these, 155 passed the lexical screen. Wave 3084 obtains independent blind answers before asking each reviewer to check the other rationale. Require independent manual keys, subject fit, live slot matching, topic review and final validation before placement. Credit the source for the question and options only. Use `clean3090.py` to hold malformed punctuation and missing visual context. Also check for references to external simulations during manual review.

## Independent physics answer keys on 2026-12-19

Gates 3097 and 3100 registered 12 and seven unkeyed OpenStax Physics questions respectively. The keys and independent reasoning are in `answers3095.py` and `answers3098.py`. Pinned receipts 3096 and 3099 are complete-line subsets of the live 3084 review file. `source3086.py` verifies that the XML provides the question and options without a keyed solution. The placement modules check assistant answers against the two independent blind solutions, both editorial votes, live subject and answer-profile fit, source digests, and prior overlap checks. Attribution identifies the supplied answer and rationale separately from the source.

Among all 55 placements the highest within-source cosine was 0.5784 rounded up and lexical similarity was below 0.136. Both gates passed source mutation, altered answer, flag, slot and missing-record tests. Monitor the next stable snapshots using `watch3097.log` and `watch3100.log`. Hold 338 from this wave because another single-slit diffraction exercise in A+B tests the same calculation with different parameters. Screen simulator references explicitly alongside missing images.

## Unkeyed source replay on 2026-12-19

Gates 3106 and 3109 placed six additional high school physics and eight high school government and politics candidates. The independent keys are in `answers3104.py` and `answers3107.py`. Both gates passed the source mutation and exclusion tests. `audit3110.py 3097 3100 3106 3109` replayed 33 distinct UIDs into 33 distinct slots, including 25 physics and eight government questions. All receipts occurred exactly once in the live audit stream and retained attribution identifying the independently supplied answers. The 69 keyed and unkeyed placements together had maximum within-source cosine 0.5784 rounded up and lexical similarity below 0.139. These are intake counts pending a stable coverage manifest.

Do not use source row 531 from `blind3082.json` without resolving the double option labels. Row 572 has a grammatical error. Hold 620 due to a similar systematic sampling exercise in the held-out inventory. `summary3111.py` reports interim counts by subject for the initial four placement batches. Its clean count is a first filter and still includes items requiring editorial and topic review.

## Option order recovery on 2026-12-19

Wave 3084 finished all 155 blind comparisons. Of 94 dual approvals, 83 cleared the initial semantic and text filter and 33 were placed in the first four batches. The 28 records marked no fit included 15 pairs of INVALID replies and only 13 pairs agreeing on a letter without a compatible slot. Exclude the invalid replies. The remaining outcomes were 14 editorial failures, ten disagreements, eight reason failures and one invalid record.

For unused keyed exercises, wave 3112 tries switching the correct option with a different position while retaining the entire option set and exact answer text. It excludes previously tried stems. `source3116.py` replays the original XML and checks the published answer by value after the exchange. `test3124.py` verified 60 permutations and detected 300 altered records. For the unkeyed pilot, wave 3118 targets nine position mismatches and five typography repairs. `test3122.py` verified all 32 candidate transformations before the second blind solve and editorial review. The previous answer agreement is only a way to select compatible slots. It does not substitute for the fresh review.

## Italian instruction recovery on 2026-12-19

The 38 active failures in `pool3125.json` received 18 of 20 and 15 of 18 dual approvals in 3126 and 3128. Hold the accepted pencil-color question at index 31 because an earlier French question already tests the same single-color draw. Subset 3133 retains the other 17 byte-identical receipts from 3128. Wave 3131 replaced the five disagreements or rejections and the held question with six dual approvals. `audit3135.py` verified 38 distinct accepted pairs and prior UIDs before overlap screening.

## Round 86 intake and repair results on 2026-12-19

At 04:26 CET the screen reported 476,501 populated rows and 463,479 lexically clear rows. `intake3139.py` found all 45 assignments from registration 3040 and all 46 French recoveries present, matching and unflagged. Zero Italian recoveries were present as they were prepared later. This does not establish semantic clearance.

All 259 candidates in 3112 replayed against the source commits and remapped published answers. The lexical screen retained 39. In 3118, prior index 10 lacked a compatible slot, 13 transformations passed source replay and 11 passed lexical review. For 3084 hold 652 and 666 as variants of 646. Only 646 was selected, after verifying the Type I error independently. Gate 3138 installed it at 5557. The 70 retained OpenStax placements passed the within-source check with maxima below 0.579 semantic and 0.139 lexical. Its source mutation and exclusion tests passed.

Gate 3103 placed the two algebra problems at 4740 and 4780. The independent linear combination of purchases gives 88 dollars. The disk and CD problem attains a lower bound of 22 yuan. The nearest lexical matches concerned unrelated purchases. `apply3103.log` confirms replay tests for missing, clear, flagged and altered records.

Registration 3135 installed all 38 Italian pairs, bringing the live recovery map to 1,469. The largest lexical scores in `checks3134.py` reflected the required fixed Italian reply choices. Their underlying questions differed. Watch `watch3135.log` for the first stable manifest containing these UIDs. Of 11 transformations reaching fresh blind review in 3120, nine passed both reviewers, one had a disagreement and one was invalid. Semantic and independent checks remain outstanding.

## Manual review and algebra checks on 2026-12-19

Of 39 keyed exercises in 3114, both solvers and both editors approved 29. Topic review found the double-fertilization question at 893 already present in A+B. Do not rely on the top semantic match alone. `within3143.log` caught a separate overlap between unkeyed Compton question 7 and previous physics placement 4855 at cosine 0.790 and lexical similarity 0.306. Question 7 also competed with deformation question 4 for the only available slot 4802. Hold 7. After removing it the 86-item comparison in 3144 had maxima 0.591 and 0.141 rounded up. `audit3150.py` verified that the seven remaining repaired answer texts match the initial independent solves, including the corrected duplicate labels at source index 531.

The nine independent math checks in `compare3148.py` matched the supplied results. Hold 189557 and 243077 as near variations of held-out digit-count and rhombus perimeter questions. Hold 105504 and 48808 for incomplete wording or inconsistent notation. Gate 3149 installed the other five at 4742, 4782, 4217, 4183 and 4031. The proof tests for missing, clear, flagged and altered records passed.

## Combined source replay on 2026-12-19

Of the 29 keyed dual approvals, 25 passed initial semantic review. Exclude 5021 because the question defining an attitude overlaps held-out MMLU-Pro 2053. The final keyed selection is `keep3151.txt`, which supersedes the nine-item draft in `candidate3141.txt`. Gate 3146 installed eight keyed and seven re-reviewed unkeyed questions. `chain3146.log` confirms four mutation checks per source and all five exclusion tests. `audit3152.py` replayed 85 distinct OpenStax UIDs into 85 different slots across nine subjects with source titles, matching blind answers and both editorial approvals. The final 85-item comparison in `within3151.log` yielded maxima of 0.57833 semantic and 0.14001 lexical rounded up. These placement checks precede the full semantic and confidence passes.

## WebInstruct training split pilot on 2026-12-19

Use the local TIGER-Lab WebInstruct-verified train split in `data/downloads/datasets/webinstruct_verified`. The pinned dataset card declares Apache-2.0. Exclude test and train_legacy as sources. `source3155.py` found 2,288 unique four-option candidates after parsing, subject routing and first-pass exclusions. Subject routing uses keywords and needs manual review. `web3156.py` matched 856 open MMLU slots without changing the order of options. `source3160.py` replayed the training file, IDs, subject routing, normalized prompts, labels and attribution for all 856 and rejected six altered records.

The normalized whole-stem search in `audit3163.py` and `audit3165.py` found no matches among other candidates, 1,000 WebInstruct test rows, 498,740 inventory prompts, 476,501 current C prompts, 18,038 train variants, 713 panel variants, 973 GovReport and 808 judged idiom rows. The lexical comparison retained 289, including 128 accounting and 79 psychology candidates. Require both blind solves, both editorial votes, topic and semantic checks and independent answers before placement. Do not rely on the dataset name for key correctness. Both models disagreed with the supplied key on two of the first four returns.

NuminaMath wave 2920 completed 257 attempts with 75 eligible for manual review before further filtering. Gate 3164 registered the three-plane region count at 4191 after checking the eight possible sign patterns and coordinate-plane construction. Replay tests passed. Hold the exterior-angle question because closely related polygon diagonal calculations already occupy several slots.

## WebInstruct first placements on 2026-12-19

Use `preview3166.py` for answer-blind inspection and `prep3168.py` with the new gate number and all prior WebInstruct gate numbers for subsequent batches. It reads the corresponding independent answer file, copies only complete matching review records and pins a separate receipt so the live review stream may continue. Include all previous batch receipts in each within-source comparison.

Gate 3168 placed slots 4687, 10412 and 10540. Independent calculations in `answers3167.py` give a marginal payroll increase of 13.05, a 38,500 consolidation reduction and a 1.60 saving per component. The combined comparison with 85 prior OpenStax placements passed and the proof tests rejected four mutations per question and five missing or invalid record cases. Hold 4583 because MMLU-Pro 6885 already tests the same simultaneous supply increase and demand decrease with the same equilibrium inference. Hold 10467 for the unspecified payroll-entry convention and 5239 for the unmotivated inference about emotions.

`track3169.py` compares the verified round 86 manifest with round 85 and records any withdrawn UIDs by file and slot along with the French and multilingual recovery counts.

### Round 86 and Dutch review, 2026-12-19

Stable manifest `f725832cd3bd` reached 451,074 provisional rows with 49,280 remaining. `track3169.log` confirms 100 additions and zero withdrawals, including all 45 tracked multilingual and 46 French rows. `watch3093.log` confirms Pro slot 1136 returned and the conflicting replacement is absent. Rounds 89–91 are queued through `coverage3178.sh` behind the existing coverage lock.

For Dutch multi-IFEval, exclude draft 14 of wave 3171 despite two approvals. The ferry timing question resembles an existing train deadline problem. `subset3183.py` preserves the other decisions byte for byte. Wave 3181 tests a different inference about signed woodcuts.

Also hold wave 3173 draft 23 because a nearby story already opens with discovery of an old map. The remaining records are in subset 3185. Both teachers accepted both replacements in 3181. Wave 3186 uses a letter about a bicycle shop for slot 23.

Both teachers rejected 3186. Registration 3176 targets only 24 Dutch rows from batches 3183, 3185 and 3181. Pool index 23 (line 329) remains open. The closest matches for the woodcut question share the required answer menu but ask unrelated questions.

### Dutch and English placements, 2026-12-19

Registration 3176 installed 24 Dutch examples, bringing the instruction recovery gate to 1,493. Both the bicycle shop and later bakery draft 3191 failed dual acceptance for line 329. The next Portuguese pool 3194 contains 19 open slots.

WebInstruct gate 3190 installed six MMLU rows after manual topic checks, dual votes, and the independent answers in `answers3189.py`. The joint comparison of 94 exercises had maximum semantic similarity 0.5784 rounded up and lexical similarity below 0.142. Replay passed mutation and exclusion tests. Future comparisons must include both receipts 3168 and 3190.

For MMLU-Pro wave 3071, 34 of 100 passed teacher review and eight survived lexical and semantic cutoffs. Gate 3193 installed three after further review. The computations give 1,196 unemployed workers, 19.05% absolute forecast error and 0.1688 good units per dollar. Exclude 3357 because only the correct option carries units. Eight mutation tests passed. Watchers 3176, 3190 and 3193 track inclusion separately from installation.

### Portuguese review and accounting additions, 2026-12-19

Portuguese multi-IFEval pool 3194 has 19 dual approvals across waves 3195 (14), 3198 (3) and 3203 (2). The three lexical comparisons await the round 87 screen lock. Inspect `review3205.log` and the nearest prompts before registration. `track3197.py` compares the next stable manifest with round 86.

WebInstruct gate 3202 installed five accounting rows after independent solutions in `answers3201.py`, dual review and topic searches. All 99 rows in the joint comparison were below 0.579 semantic and 0.149 lexical similarity. Replay passed four mutations per source and five exclusions. Include receipts 3168, 3190 and 3202 in the next comparison. Monitor inclusion with `watch3202.log`.

### SocialIQA retry 3207, 2026-12-19

The pool of unused solver failures from 2283 was exhausted by wave 2908. Of the 461 dual passes in 2740, 152 were trait questions and 103 were feelings, compared with 15 preceding interactions. These are counts before placement, with no causal interpretation. Wave 3207 uses a deterministic sample of 1,024 of 1,635 failed solver or editor items from 2740 in modes 0, 1, 3 and 4. It changes the requested inference, favors traits and feelings and asks for comparable distractors. Preserve the 2740 receipts pinned in `retry3207.json`.

`audit3208.py` replayed two initial dual passes from source. `next3209.sh` queues full replay, lexical, contextual and semantic checks after all 1,024 receipts arrive. Include gate 2971 in prior assignments. Manually inspect the remaining candidates before registration. The first 50 attempts produced only three dual passes, so defer expansion until assignment yield is known.

### Review outcomes, 2026-12-19

WebInstruct gate 3215 installed five additional rows after manual solutions and a 104-item comparison (maximum semantic 0.604 rounded up, lexical below 0.146). Replay passed mutation and exclusion tests. Future comparisons must include receipts 3168, 3190, 3202 and 3215. Use 10436 only, since 10512 repeats the same equity question with different numbers. Exclude 10569 for inconsistent entity names.

All 19 Portuguese items cleared the three lexical comparisons. The strongest matches in `checked3206.log` share prescribed answer options but ask unrelated questions. Registration 3206 validated all 19.

Family 136 trial 3216 failed numeric preservation because it spelled out the digit 1. Trial 3217 preserved the digits and passed Divvun for all four. Dual acceptance for 126, 302 and 654 agrees with independent totals of 176, 90 and 224 wax sticks in gate 3218. Hold 1886 for reviewer disagreement. Registration 3218 waits behind 3206 on the manual lock.

### Additional manual checks, 2026-12-19

Registration 3206 installed 19 Portuguese items for 1,512 total instruction recoveries. Faroese family 166 slot 152 would require 50 hours of films in one day and was excluded. Of the two feasible translations, 1384 passed both editors and gate 3225 independently confirms four films on Wednesday plus eight on Thursday. Family 97 failed Divvun in 3219 on “krimiskaldsøgur”. The correction “krimskaldsøgur” cleared spelling but the editors split on all three items in both 3220 and 3222. Keep those drafts out.

Refreshed the topic index after screening. Hold WebInstruct 10510 because the 12-month service advance already in C tests the same unearned revenue treatment. Batch 3224 independently checked 5023 and 10529 and passed the 106-item joint comparison. Check installation before using receipt 3224 in later rounds.

### Multilingual trial 3226, 2026-12-19

Registrations 3218 and 3224 installed three Faroese math rows and two English MMLU rows. The latter passed mutation and exclusion tests. Future WebInstruct comparisons need receipts 3168, 3190, 3202, 3215 and 3224. The completed web3158 audit returned 94 dual approvals among 289 attempts. These still need topic and manual review.

Plan 3226 samples 177 distinct live slots from 21 languages excluding prior 1590 and 1601 attempts. Each assignment pairs a distinct setting and theme with one original constraint. The generator receives no original wording. Use `preview3229.py` for full requests and answers. `holds3229.json` records four exclusions already found among double approvals, including corrupted Belarusian and Romanian. Require explicit manual approval before projection. `next3228.sh` queues prompt comparisons after all receipts arrive. Verify mutations with `verify3227.py` before installing the new gate.

### Manual instruction repairs, 2026-12-19

Faroese registration 3225 confirmed the additional movie problem at 1384. For trial 3226, `manual3238.json` records preliminary decisions on the first 16 double approvals. Four remain eligible for overlap review. Exclusions include the Czech “v sextě” for a party of six, the Slovak “groupovej”, corrupt Hungarian words and unnatural phrasing. Do not register original drafts for slots recovered separately. Pool 3230 tracks eight rejected originals. Seven new assistant drafts passed both editors in 3231. Serbian 302 failed one vote in Cyrillic, then passed both in a different Latin-script scenario in 3236. This is not a controlled comparison of scripts.

### Second replacement review, 2026-12-19

Registration 3235 installed eight distinct multilingual replacements, bringing the instruction gate to 1,520. `manual3249.json` holds decisions through the first 29 dual passes from 3226. Only six remain eligible for overlap review.

For pool 3240, exclude 3241 index 3 because a fishing trip packing list was close. Subset 3250 preserves all other receipts. The replacement asks for five interview questions about a grandfather's childhood. `checks3254.py` confirms nine distinct dual approvals across 3241, 3246 and 3251 after this exclusion. Register 3256 uses the subset. For pool 3243 exclude 3244 index 5 despite positive votes. It closely resembles an Albanian exhibition opening announcement at 0.765 lexical similarity. Register 3255 uses subset 3257 for the five other rows. Trial 3258 replaces the announcement with a story about a music box.

### SocialIQA and instruction recovery, 2026-12-19

Wave 3207 completed 1,024 attempts with 148 passes, 448 editorial failures, 423 solver disagreements and five format or actor failures. All passes replayed. The semantic and assignment stage paired 133. Removing lexical scores at or above 0.5 and all flagged context matches left 93 in `eligible3261.txt`. After inspecting the choices and checking for reused option triples, `keep3263.txt` selects 32. Registration 3263 and cumulative replay 3264 are queued. Wave 3265 covers the remaining 611 disjoint prior failures, discouraging office report scenarios and repeated distractors. Its downstream semantic comparison in 3268 uses gate 3263 for batch 3209. Verify that installation before the new comparison.

Registers 3255 and 3256 installed five and nine replacements respectively. Trial 3226 produced 63 dual passes in 177 attempts. `cross3228.log` has three matches for each. The first 29 manual decisions accepted six with no substantive match in the nearest prompts. `verify3227.log` confirms all six project and reject mutations to the original prompt, witness or constraints. Verify the remaining 34 independently before adding any further decisions.

### Round 87 and displacement review, 2026-12-19

Manifest `e06ad1d86e2d` verified 451,171 of 500,354 slots, leaving 49,183. `track3197.log` confirms 99 additions (52 MMLU, 37 Italian instruction, eight MATH and two other instruction) and two withdrawals. SocialIQA gate 3263 installed 32 after this cutoff. Combined replay 3264 confirmed 1,066 assigned and 888 unfilled. Gate 3227 installed six reviewed instructions. Registration 3260 installed the Albanian music box item.

`delta3291.py` found a 0.911 cross-language similarity between Dutch 256 and Italian 36. Neither train question counted. Repair 3292 replaces the newer Italian train question with a mosaic inference. Both editors accepted it. Check `cross3293.log` before using `install3292.py`. Pro slot 4181 lost its reviewed pro512 item to a new unverified pro candidate. Protection 3295 is queued to exclude only that replacement by UID and slot. Check both recoveries against a later manifest.

Registrations 3290 and 3294 target ten and nine manual replacements, respectively. Pool 3273 excludes the cinema request from 3274 index 7 because of a similar Luxembourgish request (0.794). Subset 3285 retains the other decisions. Pool 3276 replaces a fabricated Hungarian price quote and malformed Slovenian and Albanian prompts among others. Retain the original 3226 holds for both pools.

### Trial 3226 manual closeout, 2026-12-19

Of 177 generation attempts, 63 passed both Gemma editors. `finish3300.log` confirms six original approvals and 57 holds. Examples include accidental script mixing, a fabricated price, misspelled quotation instructions and changing a statement that orders had shipped into a promise of future delivery. `audit3303.py` verified a one-to-one mapping between the 57 holds and 57 separate dual-approved replacements in 18 languages. Registration 3294 installed nine, bringing this trial's registered replacements to 42 and all instruction recovery registrations to 1,554. The last 15 are in 3297 pending cross-comparison 3298. Do not equate registrations with fully screened coverage. Protection 3295 is installed. Its watcher still sees the displaced slot in round 87.

### Snapshot review while screening, 2026-12-19

When the shared screen lock is busy, `preview3304.py` uses the pinned round 87 snapshot for early review. Its SHA-256 matched the live screen when launched. It refuses to fall back to mutable data. Treat previews as provisional. `compare3307.py` requires all three live neighbor IDs and excerpts to match before registration. The Italian mosaic prompt matched other questions only on the required answer menu. Subset 3314 removes Catalan postcard 11 from 3297 due to a similar Ebro delta postcard. The new choir notice in 3312 passed both votes. Check its live comparison separately.

SocialIQA 3265 completed all 611 attempts. Of 79 dual passes, 77 fit open slots. Early lexical and context checks left 63. Manual review and an additional option triple comparison with the screen and wave 3207 selected 26. `confirm3317.py` requires unchanged nearest IDs and reruns the lexical, context and option filters before gate 3310. Inspect `chain3317.log` if live results differ. No screening threshold changed.

### Live review and replay on 2026-12-19

The live comparison stopped 3317 on three changed SocialIQA matches (42, 63 and 70). Review of all nine neighbors found distinct scenarios with maximum similarity 0.237. After pinning the new matches, 3340 passed all 26 and gate 3310 installed them. Combined replay 3311 covers 1,092 slots with 862 unfilled. Round 87 still contains 1,034 of these. Keep replay totals separate from screened totals.

For multilingual instructions the live comparison of 3293 matched the preview. In 3298, changed neighbors at indices 1, 6, 12, 13 and 14 were unrelated on inspection, including a shared Romanian separator. Audit 3343 verifies 57 distinct live replacement slots from the original 63 dual passes in 3226, using subset 3314 and choir replacement 3312. The other six retained their original prompts. Pool 3318 partitions the remaining 114 for separate review. Check both teacher decisions, witness validity, prior slot identity and live neighbors before registering each batch.

For the 19 Estonian and Latvian slots and 18 Greek and Lithuanian slots, the first reviews accepted 17 and 15 respectively. Rewrites 3345, 3347 and 3352 supplied the other five dual passes. Their pinned previews showed unrelated scenarios. Handoff 3362 for 3350 and 3355 requires exact live agreement with these previews and a complete set of accepted indices before serialized registration. A mismatch stops the affected batch for inspection. Check chain logs before retrying and watch logs for actual placement.

### Review of the remaining 114 instruction slots on 2026-12-19

Both reviewers accepted one candidate for each of the 114 distinct prior slots across 20 languages. Audit 3389 checks the original failed set, unique replacements and current slot eligibility. Registration and stable manifest inclusion are separate. The 3348 Greek query swapped the order of two neighbors. After 3362 stopped, 3377 checked equality of all nine query-index, ID and excerpt tuples including multiplicities, then the 18-slot check passed. The two other previews matched exactly.

Inspect all three lexical neighbors. Catalan clockmaker 5 in batch 3325 duplicated the tower clock scenario despite ranking second at only 0.416. Subset 3374 excludes it and 3375 supplies a tailoring request. Subset 3383 similarly excludes Slovak 7 and 10 from 3328 because of near-template school reporting and wooden object reuse. Wave 3384 replaces these with a fable and a radio scene. Preserve the original reviews. Check register and watch logs for 3350, 3355, 3370, 3371, 3372, 3378 and 3388 to distinguish validation, installation and eventual screening.

### Quantitative English pilots on 2026-12-19

Run 3391 targets 120 open MMLU-Pro slots from 12 courses, excluding earlier plans 3003 and 3071. The prompt requests units in the question and consistent plain numeric choices to avoid a correct answer distinguished by its unit. Check this manually because the renderer only enforces numeric content. The chain runs dual blind solutions, dual editing, receipt replay and lexical and semantic comparisons. Before installation also verify the calculation, distractors, uniqueness, live slot availability and pairwise overlap within the batch.

The expanded WebInstruct-verified training source 3392 routes mathematics, physics and basic chemistry into candidate subjects. Routing is heuristic and requires manual confirmation. Of 828 initial candidates, 300 fit open slots in 3393. Source replay 3394 verified all 300 and rejected six mutation tests. The 300 have no source IDs or prompt UIDs in common with the 856 in 3156. Continue with 3395 lexical checks, 3396 blind and editorial decisions and 3397 semantic checks. No screening exemption follows from provenance.

Early 3391 review in 3398 independently reproduces 4.17 and 5.56. Hold slot 618 for imprecise percentage-point wording and 7402 for unspecified cash sales and receivables adjustments even though both teachers accepted them. Slot 5975 still needs overlap review.

### Source validation and SocialIQA follow-up on 2026-12-19

Of 300 WebInstruct candidates, 86 passed the lexical cutoff. Audits 3399 and 3400 found zero normalized stem matches in the source test split, inventory, current screen, variant or special prompts, or another candidate. Exclude 1677 for a dangling reference to a circled answer, 2435 for a finance exercise routed as elementary math, 5467 for broken wording, 1576 for an imprecise compression endpoint and 5464 for missing hypothesis notation. Replay 3404 verified slots 4828 and 5643. Independent answers in 3403 give disk speed 4.04 m/s and standard deviation approximately 173,200. The 108-item joint comparison had maximum semantic similarity 0.604 rounded up and lexical similarity below 0.147. Verify installation and mutation tests in the chain log before counting the two.

For Pro 3391, review 3412 also holds 328 for contradictory migration assumptions, 959 for an unclear salary period and weak distractor and 3155 for a noninteger choice despite the rounding instruction. Numeric checks alone do not authorize placement.

SocialIQA 3406 draws 750 untried retries of solver and editor failures in wave 2740, residues 2 and 5 modulo six. The inputs are disjoint by source index from 2872, 2908, 2940, 3207 and 3265. New audit 3407 replays the pinned earlier failures and verifies both solutions and votes. The automatic cycle 3408 waits for all 750 receipts and includes 3310 in assignment replay. Review fresh scenarios, context overlap and option triples before installing any of these.

### Multilingual registration and numerical checks on 2026-12-19

All seven registration logs from 3350 through 3388 now confirm installation of the 114 distinct slots audited by 3389, bringing the instruction recovery register to 1,683. Check stable inclusion separately.

WebInstruct gates 3404 and 3423 installed four items in total and passed the mutation and exclusion tests. The additional two answers are a string angle of approximately 60 degrees from horizontal and a flour fortification mean of 55.5 mg. Wave 3426 compares three more items against the 110 previously checked. Do not select 5577 despite agreement on A. The confidence levels and sample dispersions are unspecified, so sample sizes alone do not order the margins of error. Pro review 3427 holds 775 for unspecified heat transfer, 3806 for an arithmetic error in the explanation despite correct rounding, and 970 for an ambiguous team capacity.

The six Faroese aquarium questions in 3413 failed Divvun. Versions 3414 and 3415 passed spelling but the editors split on every question. Keep these out. The nine equal-time driving questions in 3418 had no dual approvals. Divvun rejected “sandbil” in 3419. In 3421, a description of a vehicle built for sand, explicit English miles and equal times passed Divvun and both editors for all nine. Check 3424 independently recomputes the three speeds and their mean from the English numbers. The old gate generator tried to recreate prepared scripts, so 3424 verifies the existing batch hash and scripts instead. Confirm registration with the install log and require all nine and their parents in the manifest.

### Additional placement and review on 2026-12-19

Faroese gate 3424 confirmed nine projections and installed. WebInstruct gates 3426, 3430 and 3438 installed three, two and one additional questions respectively. Each passed source mutations and proof exclusions. The joint comparison of 116 items had maximum semantic similarity below 0.632 and lexical similarity below 0.143. Include receipts 3404, 3423, 3426, 3430 and 3438 in future comparisons. All 86 candidates now have decisions. Of 49 dual approvals, 46 cleared the semantic review threshold and ten were registered after manual review. Exclude 5555 because 16.4 percent cannot result from rounding an integer count out of 600 to one decimal place.

Of 750 SocialIQA attempts in 3406, 42 passed. All 42 fit slots and 32 passed lexical and context filters. Triple audit 3443 found repeated response sets at 3 and 8. Scenario review excluded 13 for a near-repeat of stepping between a younger brother and a shouting threat, and 23 for the prior partner-kissing scenario. Gate 3444 installed 13 questions. Combined replay 3445 confirmed 1,105 unique assignments and 849 vacancies.

Pro wave 3433 excluded 3,014 previous review IDs. Among 275 fresh items, 202 passed both editors and 42 survived the slot and lexical checks. Three were overlength for the semantic check. Thematic search 3446 excluded 313 because held-out MMLU already asks for Hume’s two classes of perception. Also exclude 5414 and 3980 for similar scenarios in C. For 834, 2505, 4466 and 4906 the independently selected keys agree and both nearest scores are below 0.75. In 3448 read group and source from the original fresh rows by UID because the review receipt omits group. Check finish3448b.log for installation.

### Round 88 and ARC review on 2026-12-19

Manifest 6cd9b56ec9c1 contains 451,321 provisional rows of 500,354, leaving 49,033. UID comparison in track3351.log records 151 additions and one withdrawal. A new unreviewed Pro question at 5494 repeats the negative reinforcement item at 5701 with a different option order and internal cosine 0.99768. Protect3450 excludes the specific draft UID at 5494. Check watch3450.log and track3451.log for actual recovery. Installation of four Pro proofs from 3435 is confirmed by finish3448b.log. Neither registration nor a recovery request guarantees inclusion.

Stock 3449 identified 244 rejected curriculum indices without previous numbered ARC rewrite attempts. Of 12 rewrites in 3452, ten passed both reversed-order solves and both editors. Exclude the repeated spoon, coast, parachute, rock intrusion, river bend and paper airplane scenarios. The vine item was also held. The pressure, water heating and wind sorting questions at indices 1, 3 and 6 have separate scenarios. Check3458 requires the live lexical and semantic neighbor IDs to agree with the preview, with lexical scores below 0.25 and semantic scores below 0.75. If any change occurs, review before installation. Pro review 3456 excludes 5231 for treating undissolved salt as dissolved and 4259 for unspecified multiple reflections.

### Paired ARC test and six-hour coverage on 2026-12-19

On the same 16 questions with unchanged option ordering, short worked solutions in 3464 raised dual-solver agreement with the key from 10 to 15. Both editors approved 13, including all ten previous passes (paired3465.log). This small pilot motivated testing the same procedure on 80 new drafts in 3467–3468. Editorial passes still require overlap screening.

Comparing stable manifests 07f068bf12 at 23:52 CET on December 18 and 6cd9b56ec9 at 05:46 CET on December 19 by UID gives 1,919 additions and 2,009 withdrawals, down 90 net. Withdrawals included 1,944 SocialIQA, 53 MMLU-Pro and 12 MMLU.

### Manual checks on 2026-12-19

Of the first eight dual-approved items in ARC 3468, hold seven originals by topic index in hold3478.json. Reasons include missing lever arms, nonexclusive answers and cues. Six independently rewritten items in repair3475.tsv entered fresh dual solving and editing via arc3475.py. Keep originals excluded even when the replacements fail. Compare3471 separately screens the three additional worked-solution passes from the earlier paired trial.

Review3479 independently checks numeric keys and option precision for Pro 3391. Exclude 7182 because the stem specifies amounts while the solution uses percentages. Numeric verification alone does not clear a question for placement.

### ARC follow-up on 2026-12-19

Of six rewrites in 3475 only indices 2 and 4 passed both solvers and editors. Keep the six additional originals in hold3485.json excluded. Five rewrites in repair3481.tsv went through a separate fresh review queue. Theme3486 scans earlier choice questions by scenario. Pair3480 checks similarity within and between batches 3453, 3460, 3471, 3469, 3476 and Pro 3391 once all six banks exist. Check 3482 separately against those banks before placement. No review count is a placement count.

Filter3487 excludes 14 original topic indices from 3468, including 31. The lightning timing scenario matches an existing C hiking calculation and resembles a held ARC Easy camp question. Further review is required for every remaining candidate.

### Five-option WebInstruct source on 2026-12-19

Source3488 uses the same pinned training split and skips normalized stems from 3155 and 3392. For five options A–E, remove the option at SHA-256(source ID) modulo five, indexed from zero. Skip the entire item when this removes the key. Retain the original order of the four remaining options, remap the label and disclose changes in attribution. Of 708 candidates, web3489 matched 435 to open MMLU slots. Source3490 replayed 435 and rejected six mutation tests. Audit3497 independently verified the keyed text and absence of common source rows, IDs or UIDs with 3156 and 3393. Audits 3494 and 3495 found zero normalized stem matches in the source test split, held inventory, live screen, other candidates, variants and special registry. This does not rule out paraphrases or invalid choices referring to a removed answer. Require lexical, semantic, subject, editorial and independent answer checks before placement. Chain3488 runs the lexical comparison in web3491.log, dual review in web3492 and semantic check in web3493.

For ARC 3468, filter3496 supersedes filter3487 and excludes 21 originals. In particular the hydrometer explanation erroneously implies different buoyant forces at floating equilibrium.

### Independent review on 2026-12-19

Of 435 remapped WebInstruct questions, 151 passed lexical screening. Blind3498 displays them without source keys. Answers3499 records 21 initial decisions, with three independent solutions pending other checks. Hold 4122 because source C becomes B and incorrectly calls the move from 1.30 to 1.00 euros per dollar appreciation. The preserved option text check cannot detect an incorrect original key. Hold dual-approved 1744 for ambiguity between instantaneous horizontal speed and subsequent speed in free fall. Web3502 is an early semantic comparison for all 151 and does not replace the scheduled final comparison.

Check3503 replayed 71 ARC decisions from 3468, with 36 dual approvals, 22 editor rejections, 12 solver disagreements and one transport failure. Filter3501 excludes 29 of the approvals, leaving only 6, 15, 23, 34, 40, 50 and 77 for overlap and difficulty review. Review3504 holds Pro 3354 for an invalid intermediate work equation and 3566 for ambiguous cycle direction.

### ARC and Pro placements on 2026-12-19

Semantic snapshot 6feadf4c7655 predates these placements. The automatic 3458 comparison stopped because the third lexical neighbor of item 6 changed. Manual inspection showed a spoon question replacing an unrelated geographic fact. The two higher lexical neighbors remained unchanged and the two semantic scores were 0.558 and 0.618. Retry3458 installed three, then retry3466 installed four. Check3512 and gate 3512 registered five more, bringing projected ARC placements from 374 to 386. Within3506 compared all 108 ARC and Pro candidates across seven banks. Keep the 3468 originals of all selected repairs excluded.

Of 120 Pro attempts in 3391, 43 passed model review. Of 24 independently verified eligible answers, five passed lexical screening. Exclude 1426 and 1820 at the semantic cutoff and 1032 for the motor lifting calculation found by theme3508. Gate 3509 registered 3084 and 7484 and rejected eight altered fields. Watch3513 checks these two and the twelve ARC UIDs against the next stable manifest after 6feadf4c7655.

Answers3510 covers the first 40 blinded WebInstruct candidates. In addition to manual holds, exclude 10509 for length, 4766 and 4024 for similarity, and 4867 because C already asks about doubling spring compression. The early web3502 comparison leaves 7083, 10527 and 10397 for further checks.

### WebInstruct placements and option references on 2026-12-19

Gates 3515 and 3521 registered 7083, 10397, 10527, 5532 and 5562 after independent calculations and fresh semantic checks against 6feadf4c7655. The subset comparisons exactly matched web3502. Source verification rejected four mutations per question and the proof rejected five exclusions. Within3521 compared 121 placements, with maximum semantic similarity 0.632 rounded up and lexical similarity below 0.155. Include both receipt3515.data and receipt3521.data from web3489.json in future comparisons. Watch3515 and watch3521 await a later stable snapshot.

Refs3518 supersedes the first regex which matched substrings of ordinary words. Out of 435 original option sets, guard3519 excludes 2415, 10625, 4786, 900 and 4528 due to option dependencies. Item 4702 uses the phrase about other characteristics in ordinary prose. Use triage3519 for subsequent reviews. Independent review now covers the first 64 by blind3498 order.

In 10593 and 1629 both second-model derivations gave the correct numeric result but selected D instead of C. Web3524 tests an explicit option-text line before the final letter on these two items. It validates the text against the predicted letter before scoring. The original disagreements remain separate. No automatic correction of letters is allowed.

Verify3525 found zero recoveries. Both first-model responses passed the explicit text and letter check, while neither second-model response passed validation. The raw failing responses were not preserved, so the exact formatting or answer mismatch cannot be diagnosed from these receipts. Keep both excluded.

### Scenario checks on 2026-12-19

Gate 3530 registered physics items 1586 and 4779 and passed source mutation and proof exclusion tests. Independent answers3526 and answers3531 extend manual review to 86 candidates in blind3498 order. Source 10477 explicitly states the correct letter in the preface. Leak3528 conservatively flags 25 prompts including requests for worked steps. Some matches are ordinary language and require inspection.

Theme3532 found that cash payment question 10609 repeats the Star Co. budget calculation in held MMLU professional accounting 2602 and MMLU-Pro 5982 despite changed values. Theme3533 ignores numbers and normalizes terms including cash disbursements, payments, payables, inventory and cost of goods sold before ranking three neighbors per side across seven math, science and knowledge tasks. The duplicate ranks second and third on the held side. This supplementary check cannot establish disjointness by itself. Guard3536 and triage3536 hold 31 items in total across these checks and option references. Verify against the original text before lifting any wording hold.

Gate 3535 registered 5642 and 10413 and passed four source mutations per question and five exclusions. Within3535 compared 125 placements, with maxima 0.632 semantic and 0.183 lexical rounded up. Include receipts 3530 and 3535 from web3489.json alongside the earlier receipts. Both registrations await a subsequent stable snapshot.

### Round 89 and WebInstruct review on 2026-12-19

Stable snapshot 6feadf4c7655 has 451,518 provisional rows, 48,836 remaining. Track3451 records 198 additions and one withdrawal, net 197. The Bulgarian instruction-active UID at row 46 was replaced by the instruction-recovered37 UID starting affc1952, confirmed in the new manifest. No slot was lost there. Watch3295 and watch3450 confirm that Pro 4181 and 5701 returned and the conflicting replacements are absent.

Within3539 compared all 435 candidate stems after removing numbers using word unigrams and bigrams. Guard3541 holds both sides of 26 pairs at cosine 0.48 or higher pending review, plus prior exclusions and key mismatches, for 70 distinct holds. Decisions3544 checks complete manual coverage of the 151 lexical survivors and independently verified 34 keys, with 117 manual holds. Model and similarity filters still apply. Its initial registered list ends at 3535.

Gate 3546 registered physics items 4747 and 4864, statistics 5523 and accounting 10614 after the snapshot cutoff. It passed four source mutations per item and five exclusions. Within3546 checked 129 exercises with maxima 0.632 semantic and 0.184 lexical rounded up. Include receipt3546.data from web3489.json in future comparisons. Watch3546 tracks these four in future stable snapshots.

### Instruction continuation on 2026-12-19

WebInstruct gate 3551 registered accounting items 10596 and 10599, passed four source mutations per question and five exclusions and is monitored by watch3551. Include receipt3551.data from web3489.json in future comparisons. Within3551 checked 131 placements, with maxima 0.632 semantic and 0.182 lexical rounded up.

Pool3547 contains 197 instruction-active slots in 14 languages outside the stable provisional manifest, excluding attempts 1590, 1601 and 3226. Chain3547 runs the shared review pipeline and then the lexical comparison. Treat dual passes as candidates only. Reserve pool indices 1, 2 and 4 for repair3553 rather than registering the originals. The original Estonian and Latvian entries had malformed words and the Serbian instruction had a numeral agreement error. All three edited pairs passed both reviewers, scoring, profile checks and prior-slot verification. Preview3556 and near3557 compared against 6feadf4c7655. Chain3558 requires the live lexical neighbors to match the reviewed preview before registering. Verify its install log and subsequent manifest separately.

### Completed WebInstruct conversion audit on 2026-12-19

Audit3567 checked all 151 WebInstruct decisions against the 151 distinct lexical survivors. Both models accepted 59. Eighteen also cleared the independent answer, wording and overlap filters. Hold 10373 for similarity to the collection schedule of C MMLU-Pro 37fafefa and 10383 for the multistage dividend scenario of held MMLU-Pro 137. The final web3493 comparison exactly matches web3502. Gate 3565 installed 2115 and rejected four source mutations and five proof exclusions. This brings the conversion to 16 registered items across seven receipts. Include receipt3565.data from web3489.json in future joint comparisons. Within3565 checked 132 items. Stable inclusion remains separate.

Repair3560 covers pool3547 indices 0, 3 and 5 through 10. Six passed both editors and preflight3566. Hold 6 and 7 for new text. Chain3566 checks live lexical neighbors against preview3562 before registration. Reserve all eight originals from later registration. Near3563 found high multilingual cosine for the Luxembourgish scanner note, but the nearest topics were a refund and a French municipality.

Continue with the [round 90 review](mimir-benchmax-c-round90.md).
