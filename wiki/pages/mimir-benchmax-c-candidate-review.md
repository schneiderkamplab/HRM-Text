---
type: Plan
title: Mimir BenchMax C candidate review
description: Danish citizenship evidence, question reviews and coverage checks from round 55.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-18
confidence: high
---

# Mimir BenchMax C candidate review

This continues the [generation trials](mimir-benchmax-c-generation-trials.md) under the [Set C plan](mimir-benchmax-c.md). Scripts and receipts are in `logs/analysis/mimir-benchmax-a-v1/set-c/`. Only stable manifests with verified hashes count as provisional coverage.

## Danish citizenship review on 18 December

civic1162.py compared all 392 wave 27 stems to one another, screened C and both A+B citizenship tracks. Of these, 356 still needed assistant review. civic1163.py displays the draft, pinned guide sentence and closest other question. Check related facts separately because a low stem cosine can miss a shared answer. Of the first 58 inspected in ascending similarity order, nine passed. civic_mark27.py records the individual decisions. Missing places, periods and referents were common. The Solvognen dating question repeated information in another C prompt. civic1165.py verified 316 projected source placements, nine additions with no prior source UID lost. The comparison excludes 176 synthetic-main placeholders flagged by screen.py. Guide provenance, two blind solves, two reviews, profile quotas and global screening still apply.

## Generation checks

For wave 19, compare1160.log held 4053 and 6765 for overlapping facts. compare1161.log found three Pro rows below the 0.25 lexical cap. Hold 3347 anyway because a rotating platform and stationary ring test the same angular momentum scenario. register1164.py added 5384 and 4379. replay1164.py checked 2,642 unique projected placements before global verification.

After 74 new rulings, civic1165.py verified 318 projected placements, 11 additions and no prior source UID lost. civic1171.py checks whether the key appears in an inventory question and the inventory key in the candidate question after removing OCR spacing and punctuation. It caught the same facts in reverse for 224 (national anthem), 255 (royal power in 1660–61) and 272 (Sydney Opera House). All three are held. This heuristic cannot rule out paraphrases or shorter answers.

Pro compare1166.log held 7578 at 0.270. register1168.py added 5476 and 8143 and replay1168.py checked 2,644 unique placements. compare1170.log held 5868 and 5239 above 0.25. Wave 19 closed with 797 attempts, 1,421 requests, 95 dual approvals, 54 independent passes and 43 retained after comparing neighbors. compare1167.log held 2179 and 12758. compare1169.log held 7706, 4642 and 1423, including a direct repeat about the color of lapis lazuli.

## Round 55 on 18 December

delta1172.log compared verified manifests. Snapshot ceb87422 contains 448,752 provisional rows, leaving 51,602. Gains were 66 MMLU, five Danish idioms and two MMLU Pro. The only loss was the older Pro 4093. conflicts938-1173.log and prune1174.py confirmed that newer Pro 6819 closely repeats its lis pendens scenario (within C cosine 0.96372). Excluding 6819 by UID preserves 4093 in local replay. Check the next global result for remaining neighbors.

The next 110 civic rulings brought the total to 220 of 392. civic1165.py verified 342 projected source placements, up 35 from round 55 without losing a prior source UID. This is a local projection. Hold 477 for the production Øresundsbroen date, 764 because other C questions reveal the association between Sofie Gråbøl and Forbrydelsen, and 195 because the inventory already tests the monarch signing legislation.

compare1173-1173.log held Pro 4540 above threshold and 4279 despite a low score because earlier questions use a similar cash conversion cycle. register1175.py installed 7346, 4122 and 7145. replay1175.py verified 2,656 unique projected placements. Wave 20 started with 790 planned. Wave 21 passed preflight1176.py and waits on the continuation lock.

## Repeat rates and further review on 18 December

rates1180.py compared the first 280 completed attempts per wave. Waves 18, 19 and 20 had 77, 80 and 106 repeat rejections, 70, 74 and 69 profile mismatches, and 32, 43 and 16 dual approvals respectively. Completion order and course mix differ. Wave 22 will compare up to 120 distinct previously covered topics plus an instruction to consider alternatives against the wave 20 baseline of 45 recent topics. contrast1181.py pairs requests within subject and label by length. preflight1181.py checked 311 simulated pairs using wave 20 IDs and confirmed unchanged control payloads. wave1181.sh waits behind wave 21. Count only complete pairs for the comparison.

civic1184.py superseded the initial approval for 226 because an existing C question states when Sweden left the Kalmar Union. The earlier decisions are preserved in civic-before1184.data. At 285 rulings civic1165.py verified 359 projected source slots, up 17 from the refreshed 342 with no displaced UID. Hold question 612 as a repeat of the production detention time question. compare1155.log and compare1185.log yielded 15 published wave 20 local passes. compare1186.log held 6879 and 4284 above the Pro cap. register1187.py installed 7782 and replay1187.py checked 2,663 distinct placements. All are pending global verification.

## Completion of the civic draft review on 18 December

civic1193.py recomputed the digest and source line for every decision. All 392 wave 27 drafts now have individual rulings, 80 accept and 312 reject. Including 16 assistant-authored drafts gives 96 replayable records. Of these, 95 project into available slots under the existing quotas and overlap checks. The full projection held 378 unique source placements with no prior source UID displaced relative to the 342-row reference. The 36 incremental placements split into 31 DFM and five EuroEval. Neither the review count nor the projection certifies global coverage.

audit1199.py replayed the assigned-topic Pro pilot. Among 81 attempts and 247 requests, 37 drafts passed both teachers, 25 passed manual review and 11 passed local comparisons. All 25 had three neighbors examined. compare1190.log excluded 6894 and 3773. compare1192.log held the customer acquisition problem 3331 despite a low lexical score because of another marketing conversion example. register1195.py installed 3284 and replay1195.py verified 2,668 distinct projected placements. The last request 6673 ended with a transport error. trial1196.py started a new pilot of 61 fresh topics including economics and business, avoiding artificial security settings. check1196.py checks that its slots do not overlap trial 1150.

Wave 20 final counts from yield1197.py supersede the interim 38. The last manual pass (6658) cleared compare1198.log. All 39 retained questions reached the ledger from 778 attempts, 1,279 requests, 72 dual approvals and 47 manual passes. This gives 30.49 per thousand requests compared with 30.26 for wave 19. Wave 21 started with 766 planned.

## Source-based civic revisions on 18 December

civic1201.py and civic1206.py used audit_pipeline.runtime with both Gemma teachers, independent blind letters and source-page editorial decisions. Each new draft refers to a rejected source line and its old UID. The original 392 decisions remain unchanged. register1205.py pins draft and receipt hashes and requires all earlier source UIDs and positions to be preserved. civic_assign27.py rechecks the exact evidence span, option order and model votes. civic1204.py and civic1207.py compare the new questions with production citizenship questions and the existing C pool.

Of 12 revisions in 1201, nine passed. Two were near matches and one failed a blind solve. Six of eight in 1206 passed both teachers. Hold 378 for weak military distractors and overlap with the bunker question, 406 because the king refused the formal resignation, and 331 for overlap with farm relocation. The other three bring the projection to 390 distinct source placements. civic1193.py replayed 108 wave and direct receipts, of which 107 fit. The 12 new placements are pending global verification.

Wave 21 compare1178.log held the statehood criteria and rectangle perimeter items. Pro compare1202.log held the cutout problem 8085 at 0.359. register1208.py added queue length problem 7836 and replay1208.py verified 2,679 projected slots.

compare1209.log caught a repeated elevator phobia and exposure hierarchy scenario even though the closest stem scored only 0.164. Hold 12566. The ledger replay confirmed the first 16 wave 21 additions. All three Pro rows in compare1210.log exceeded the lexical cap, including 3281 with an unrelated currency match. Keep the existing cap for this experiment.

## Throughput check on 18 December

At 16:20 CET the stable manifests had gained 2,291 provisional placements since 10:25. Of 51,602 vacancies, 11,905 were MMLU and 7,150 MMLU Pro. Aggregate extrapolation misses per-task bottlenecks. Trial 1150 ran for about 17 minutes and retained 11 local Pro candidates after review. Even sustained around the clock, this rate would take roughly eight days for Pro alone before global losses. This is a pilot scenario, not a delivery commitment.

Wave 21 compare1211.log held 4132 for the repeated opportunity cost question. compare1218.log held 651, 1381, 8115, 12448 and 723 for related questions or repeated concepts. Pro compare1219.log retained only 5483 under the existing cutoff. register1227.py installed that candidate pending global screening.

## Assigned topics and independent authoring on 18 December

yield1222.py verified 28 published MMLU rows from wave 21 after 757 attempts, 1,146 requests, 56 dual approvals and 38 blind passes. compare1221.log held 5432 due to existing officer selection problems. Wave 22 launched a matched comparison of 45 versus 120 prior topics in the prompt. paired1220.py counts only completed pairs and checks the actual prompt arm against the request ID.

audit1234.py verified 19 blind passes and seven local placements from 61 attempts, 180 requests and 29 dual approvals in Pro trial 1196. compare1229.log held 4381 and 6541. The seven amount to 38.9 placements per thousand requests versus 44.5 for trial 1150. Treat both as small pilots. Trial 1232 started 32 new assignments excluding prior pilot slots and slots1215.json.

Of ten assistant-authored numerical items, six passed both teachers and three also passed all three lexical neighbor checks. exact1217.py checked the answers independently. freeze1231.py pinned 2936, 6238 and 7649. replay1233.py verified 2,702 projected Pro slots after incorporating both sources. These placements still require the global checks.

## Round 56 and prompt experiments on 18 December

The 9a5da10a300c snapshot reached 448,930 verified provisional UIDs, up 178. The remaining 51,424 include 8,011 classified proof_pending by gaps58.py. That label covers rejected candidates as well as incomplete reviews. audit1242.py found 1,493 such Pro rows from pro and pro-extra, including 18 with pinned proof 181 and dual review 88 approvals but no manual decision. blind1243.txt and decide1247.py resolved those 18. Eleven were held in editorial review and the seven correct blind answers all exceeded 0.25 in compare1246.log. Keep them out. The original audit counts precede the new manual marks.

compare1183.log caught the repeated radar false alarm example. compare1239.log held 3974, 4868 and 1636. compare1245.log held 4877, 9897, 1924 and 9710. In the first 239 complete pairs from wave 22, expanded topic history yielded 40 repeats and 35 dual approvals versus 96 repeats and 13 approvals for control. Expanded used 462 requests versus 362. Final retention needs complete manual and neighbor review.

profile1235.py found frequent profile mismatches for requested stems above 35 words. Wave 23 queued under the existing continuation lock after preflight1236.py verified prompt differences and preserved safeguards. Both arms use expanded topic history. contrast1236.py adds case structure and parallel choice guidance for long requests. paired1240.py separates pairs where both requests trigger the intervention from unchanged pairs. No change to matching tolerances.

Pro compare1244.log held 6133 and cleared 5052 and 4510. replay1248.py verified 2,710 projected Pro placements. Round 57 started at 16:45:39 before this registration.

## Completed wave 22 on 18 December

pairs1252.py compares all 285 complete pairs of 293 planned. Eight other requests completed without their partners. Each arm uses the same subject and answer label within a pair. The expanded list of 120 topics versus 45 gave 49 versus 116 repeats, 45 versus 18 dual approvals, 27 versus 10 manual passes and 16 versus eight retained. Requests were 569 versus 441, giving 28.12 versus 18.14 retained per thousand. The exact two-sided paired sign test on 14 versus six discordant retention pairs gives p = 0.115. These are exploratory comparisons before global screening. mmlu1182.py verified all 24 in the ledger. compare1251.log started before 1249 finished, so compare1255.log uses only the six new IDs after checking the seven repeated stems and reviewing both neighbor lists.

Wave 23 started at 16:51 with the paired length experiment. Wave 24 is queued with expanded history alone to replicate the retention estimate. publish1257.py waits for the producer with a 300-second timeout, permitting interim publication and immediate final publication. The previous shell loop slept for up to five minutes after the producer exited. Tested successful and failed producers with an abbreviated interval. The production process holds the existing continuation lock.

Pro trial 1232 finished with 14 dual approvals from 32 attempts, eight blind passes and four retained. gate1256.py adds 5827 and 3167. Trial 1254 launched 60 fresh physical sciences and algebra topics. compare1260.log kept 5733 and 3147. replay1265.py verified 2,721 projected placements. Rejected drafts 4717, 6611 and 3107 contained answer or arithmetic errors alongside sign-insensitive option collisions. Keep the original decisions. items1261.py rewrites these and two other rejected drafts with independent checks in exact1264.py, explicit signs in words for opposite formal charges, new blind solves and dual review via review1263.py. No acceptance inferred from arithmetic alone.

## Recovery of training-source MATH problems on 18 December

recover1268.py identified 667 integer-answer candidates with earlier response parsing failures after excluding prior numeric, mixed and direct trials, manual holds, active rows, reused mathematical shapes, rare spans, prompt flags and initial semantic matches. pin1270.py verified the first 96 against the checksums of all three NuminaMath training shards, exact source rows, non-synthetic provenance, validity annotations and final boxed answers. The resulting bank digest is 3af361b39eb4c7616a67dff2cff93e4377e2ed76fdb1e9d77c0ef9217e7bc87d. Source identity alone does not establish a correct unique solution.

The first five completed attempts failed strict parsing. repair1273.py recognizes only a redundant literal integer label preceding an explicit final value and still requires both solutions, classifications and reviews. Both reviewers accepted the first repaired response but the polar curve problem asks for a Cartesian equation and a minimum while its key covers only the minimum. audit1275.py excludes the multipart item. pin1276.py verified 48 more disjoint candidates with digest 1129dda8ddaa17cd8447ac9f8902609f7878ff21a73a15ceb4399f04b4a28cd9. recover1276.py tests a concrete last-line example to avoid label copying. Both trials are staged pending manual derivations, non-overlap checks and slot assignment.

Of the five assistant rewrites, two passed both solves and reviews. Only 4758 passed the additional lexical check. replay1272.py verified 2,729 Pro placements including 4758 and 4455. Hold 6272 despite teacher agreement because the supplied constants give 4.27092082 × 10⁻¹⁹ J, absent at the requested precision. Wave 23 compare1238.log held 1660 and 4992. compare1274.log held 12577, 106 and 5451. In the first 64 completed long pairs length guidance yielded three profile mismatches versus 28 for control and 12 dual approvals versus five. Retention review remains incomplete.

## Length trial and MATH recovery on 18 December

Wave 23 finished with 557 attempts, 1,108 requests, 74 dual approvals, 42 manual passes and 29 retained rows confirmed in the ledger. For 276 complete pairs the length arm versus expanded-history control had 32 versus 95 profile mismatches, 46 versus 27 dual approvals and 18 versus 11 retained. Among 169 pairs with both requests long, 10 versus four survived for 382 versus 271 requests. This is encouraging but still a small sample. Wave 24 started an expanded-history replication and wave 25 is queued with length guidance. compare1277.log caught a close skin lesion case at 0.275 and discount templates at 0.247 and 0.231. compare1280.log held 1461 for a matching flux question. compare1284.log held 10130 and compare1288.log cleared the perihelion question.

repair1278.py handles a missing FINAL marker or a redundant integer or level label only when the explicit result, subject and level are present. It preserves the derivations and checks both parsed results, subject agreement, adjacent difficulty and both editorial votes. The first corrected eligible item had 48 player arrangements, confirmed by direct enumeration and by removing two disjoint sets of six from 60. compare1282.log checked its nearest neighbors. gate1283.py pins it to slot 4205. compare1287.py verified that the dot product equals the requested double-angle cosine. Its neighbors asked about factorials, a different trigonometric expression and a unit vector magnitude. gate1293.py pins it to slot 3962. verify1286.py and verify1293.py tested absence in the earlier snapshot, positive fixtures and flagged fixtures. Both await global screening. Hold the algebra item ending 6499486be2 pending explicit real domain assumptions.

Pro compare1279.log admitted 5603. replay1281.py verified 2,735 distinct placements. All three compare1285.log candidates exceeded the existing Pro lexical cutoff.

## Round 57 on 18 December

Snapshot 95a70a451e18 verified 449,036 provisional UIDs across 445 tasks, up 106. Round 58 started at 17:05:24. coverage1302.sh queued rounds 59 through 61 behind the same coverage54.lock.

bank1296.py checks the two disjoint pinned source banks together. repair1278.py also accepts the literal word level before a valid explicit level, leaving all numbers, subject labels and derivations unchanged. Three newly eligible format repairs received two fresh editorial votes each. compare1297.py independently solved four problems. Hold the complex problem because the intended answer requires excluding zero from purely imaginary values, and the water tank because full submersion is unspecified. gate1298.py admitted the square prism and magazine problems. verify1301.py checked absence, positive, flagged and altered-answer fixtures. gate1306.py admitted the distinct ball assignments after exhaustive enumeration gave 37. The closest lexical neighbor uses indistinguishable balls with no required nonempty fourth box. verify1306.py checked fixtures. All three are pending global verification.

Pro trial 1254 completed all 60 requests for items with 183 model calls, 25 dual passes, 12 transport failures and 25 blind decisions. compare1295.log retained 1765 and compare1303.log held 1568. replay1299.py verified 2,743 projected Pro placements. Trial 1307 started 60 disjoint assignments with a single stated unit, bare numerical choices and distinct absolute magnitudes to avoid sign normalization collisions. Wave 24 compare1305.log held the map scale and first-order rate questions.

## Source recovery and subject classification on 18 December

compare1308.py verified a coupled quadratic by expressing it as two squares plus 16, and simplified the shifted sine and cosine expression to two. The closest two-variable minimum already in C has separate variables with no cross term. The new problem requires treating the dependence between variables. compare1311.py checked the even function at -2017 by reducing 2017 modulo two, and checked the three principal inverse trigonometric values. register1310.py and register1314.py installed four rows after checking the closest three neighbors each. Both verification scripts confirmed absence from the older snapshot and tested clear, flagged and altered-answer fixtures. All four await the global checks.

In a partial sample, 45 of 55 original responses from trial 1268 had formatting failures. The concrete example in trial 1276 had two such failures in 33 responses, but 17 subject or difficulty mismatches. This is an unpaired comparison. pin1312.py verified 64 more unused training rows against the pinned source files, digest 0659b2205325c9aec896ea3143d8927d5a38764919c79875a148e19a05b80c7e. recover1312.py adds topic definitions without telling either solver the predicted topic. Existing agreement and slot requirements remain unchanged.

Wave 24 compare1309.log held 4323, 4376 and 9459. The vitamin B12 question duplicated a cobalamin question despite different wording. compare1313.log held 9741 and 4348. The moral particularism comparison identified a reverse formulation of the same claim at only 0.244.

## Additional verified placements on 18 December

register1322.py installed counting slots 4198 and 4208 and geometry slot 4032. compare1318.py enumerated ordered placements with two prohibited positions, counted distributions with unequal lower bounds, and checked a distance witness. register1323.py installed slots 4952 and 4957 using the first two 1312 receipts. compare1320.py checked five equal products of sequence terms and enumerated the grade sizes. verify1322.py and verify1323.py confirmed that flagged rows are omitted and altered keys fail replay. Hold ec152839d2 because infinitely many integers meet the inequality, and cf74bca71f because y = 0 makes the quotient undefined. Both passed model review. All five placements require global screening.

Wave 24 compare1317.log held 7607 and compare1321.log held 4811. The ATP question in the final batch duplicated an earlier candidate, illustrating the need to check against prior waves even when their rows have yet to enter the global snapshot. cross1319.py preserves full similarity precision. A displayed score of 0.250 for Pro 5399 was 0.2496573 on replay. register1324.py installed 2982, 5782 and 5399. replay1324.py verified 2,756 projected Pro slots.

## Throughput on 18 December at 17:03 CET

Round 57 recorded 449,036 provisional rows and 262 complete cells of 446. The last three hours added 1,492 rows from the 13:57 snapshot, while the last five hours added 1,913 from 12:00. These are net changes including recoveries. MMLU and MMLU-Pro account for 18,859 of 51,318 gaps. A constant aggregate rate may overstate progress once easier cells fill.

Wave 24 published 33 from 689 attempts after 80 dual passes and 46 blind passes. The final manual comparison held 7, 4393, 2318, 2320 and 4795. register1333.py installed two additional math placements at 4001 and 3990. The fixture checks passed. Global screening remains pending for these placements.

## Subject guidance and cross-task comparisons on 18 December

In the first 25 completed decisions for recover1312.py, only one had a classification mismatch, ten lacked compatible slots and fourteen reached manual review. The previous trial had 22 mismatches in 48 decisions. These samples are unpaired and early completions can be biased. pin1346.py verified another 64 disjoint source rows against the pinned shards, excluding malformed operators and escaped subscripts. The new bank digest is 9dd11394409ffc44ef60222db1e512d016a072fb49815fca59053c7848ab1acd. recover1346.py uses the same subject guidance.

register1343.py installed slots 4762, 3968 and 4764 after independent checks of the odd-indexed sum, cosine derivative and periodic odd function. verify1343.py passed all four fixtures. Pro register1339.py and register1344.py added five placements and replay1344.py verified 2,768 projected slots. Wave 25 compare1335.log held 4059 for repeating the J-curve. compare1336.log held 8388 for repeating the categorical imperative and 4886 for the same snapped-string trajectory as a Pro item despite similarity of only 0.416. The first 20 blind passes yielded 17 eligible items before publication and global checks.

register1347.py installed slots 4045 and 3972 after checking the five positive cosine roots plus zero and the unit slope. verify1347.py passed the missing, clear, flagged and altered-answer fixtures. Both await global screening.

## Slot selection on 18 December

In the first 38 recover1312 decisions, 17 items had no compatible slot. All 17 first solvers reported level one algebra or prealgebra. Predicted difficulty varied from two to four for these misses. pin1355.py therefore tests a separate bank of 64 source rows, selected for predicted subject and compatible length among open slots. Its SHA-256 is 81a1d0aa3e263953596371e4c39bdb80ec689bf80cde6a5205f99f945dc57cac. The bank includes 26 number theory, 20 counting and probability, 13 precalculus and five geometry items. recover1355.py retains the two independent subject, difficulty, answer and quality checks. This experiment does not remove other subjects from C.

register1354.py and register1356.py installed five placements after checking second-largest-element counting, rational simplification, exponential substitution, the AM-GM equality case and opposite vector directions. Both fixture suites passed. Pro register1352.py retained 1875 and 1650 after comparison with held-out and prior candidate prompts. replay1352.py verified 2,780 projected rows. Wave 25 compare1349.log held 6941 because the dropout question overlaps a statement in a multi-statement item. All additions await global screening.

probe1350.py replayed the ledger without writing it. The next publication at 17:21 CET included all three pending lines 9976, 13448 and 2250. No slot reassignment was necessary. compare1357.log held 5972 because the passage disclosed the answer to a held-out SQuAD question about the Edict of Nantes. Wave 25 then had 28 published out of 33 blind passes. register1359.py retained only 6457 from compare1358.log. replay1359.py checked 2,790 projected Pro rows.

For recover1355, hold f66ff2ed76 for an unfinished question ending and 7e84bdde56 for topic mismatch. Both teachers chose intermediate algebra for the triangle problem, but the solution requires trigonometric addition formulas. The calculation itself gives tangent B of 13/9 and three times tangent C of 79.

register1362.py added four rows after checking the reciprocal minimum, a contiguous-block exclusion, shared digits across three bases and end placement of successive tallest people. register1363.py added the periodic sine and cosine sum. Both verification fixtures passed, including altered-answer rejection. All five await global screening.

## Reusing raw counts on 18 December

cross1365.py stores the unpruned sparse count matrix, vocabulary and ordered stems in a private per-user directory under /var/tmp. It fingerprints both Parquet inputs, both comparator scripts and the sklearn version. It rebuilds on changes and uses cross1319.py directly if the target UID is already present. New target features are appended before document-frequency pruning, feature selection, IDF fitting and scoring. Do not cache fitted IDF alone because the candidate batch affects feature selection. The implementation uses sklearn private methods and needs parity testing after upgrades.

The five-target fixture1364.json produced identical search results on the original, cold and warm paths (SHA-256 32cc219e8629ae92365263357e3028f588d6d52d2cd49c95377aeb4ee61cccaa). The warm run took 22.499 seconds. compare1366.log matched baseline1366.log byte for byte for nine more targets. The latter baseline took 40.683 seconds. These timings are indicative across batches.

Wave 25 ended with 38 published from 665 attempts, 1,341 requests, 81 dual passes and 47 blind passes. compare1366.log held 5373, 2756, 3395 and 3149 for repeated concepts, disclosed answers or a closely repeated mass-to-moles template. compare1367.log cleared six wave 26 candidates for the next ledger publication. Round 58 independently verified 449,107 provisional UIDs, up 74 and down three, leaving 51,247. Later reviews still need global screening.

## Additional independent checks on 18 December

compare1370.py held 223118 because an existing constant-term binomial has the same powers, expansion order and required choice of term. register1373.py installed three other rows. compare1371.py independently counted 62 valid chessboard placements by row masks but found no open compatible slot for 07ad638855. compare1371b.log retains that hold. The sphere volume item 81454 reverses an existing 12.5 percent volume problem. register1374.py installed the remaining three trigonometry items. Both fixture suites passed. Wave 26 compare1372.log held the specific-performance and XOR items 10898 and 1926.

trial1369.py drew 40 unused Pro slots across five courses. Its first six completed failures included revised drafts and duplicate choices, including opposite signs that the existing normalizer treats as identical. trial1375.py gives only these pre-review format or choice failures one new draft from the other teacher, with ascending nonnegative distractors and the original review requirements. check1375.py checks the failed draft digest and teacher switch. Keep trial1369 and trial1375 receipts separate. Never retry a valid disagreement using this route. Pro 5359 repeated the botanical mean setup of 8184 and was held during blind review.

## Topic selection and matched controls on 18 December

In wave 26 the first 95 completed pairs achieved ten dual passes with evidence guidance and nine with the length control. There is no clear winner in these early data. Wave 27 tests a randomized set of four initial letters and textbook section as brainstorming cues against the length control, with assignment within subject and label pairs. contrast1376.py makes the cue optional for the writer. preflight1376.py replayed 248 pairs from wave 26. install1377.py added proof and projection support. publish1257.py stream1376 27 waits for the current producer lock. Use paired1378.py for completed pairs on actual wave 27 IDs.

Wave 26 compare1380.log held 4833 because both the new question and a prior question doubled the voltage across a resistor and asked about the resulting power. register1382.py installed 6104 and 2322 after checking the omitted-variable bias and long-run multiplier calculations. replay1382.py verified 2,804 projected Pro slots. All require global screening.

The round 59 lexical replacement at 17:31:59 invalidated two comparisons against the prior snapshot. cross1365.py stopped at the fingerprint assertion before printing neighbors, as intended. After confirming the processes exited, repeat the comparisons in fresh logs. compare1383b.log and compare1384b.log use the new 652,980-document corpus. Retain the original logs for diagnosis. The completed retry trial had two dual passes, two transport failures, one format failure and one review rejection in six attempts.

Completed wave 26 had 241 matched pairs, superseding the early 95-pair observation. The additional guidance had 22 dual passes and 82 repeated topics versus 27 passes and 60 repeats under the length control. Manual review was incomplete at this measurement. Wave 27 started at 17:33. The two trial1375 dual passes both exceeded the existing Pro overlap limit of 0.25 (3489 at 0.285 and 7716 at 0.352). Neither was admitted. register1387.py installed four additional math rows after compare1383b.log held 44428 for repeating the sine period template. verify1387.py passed the four replay fixtures. Global screening is pending.

## Throughput and outstanding translations on 18 December

Between the 11:40 and 17:25 CET receipts, the verified provisional count grew by 2,069. MMLU-Pro gained 97 with 7,117 remaining, about 18 days at that rate alone. Of the 184 incomplete task and mode combinations, 168 had no net gain in that interval. AGIEval gained one and multilingual Wiki QA gained zero. This supersedes any aggregate completion estimate as a forecast for the full campaign. The long tail needs dedicated work.

Wave 26 finished with 27 published of 489 attempts. compare1388.log held 5770 and 5787. Wave 27 compare1379.log held 2018, 7668 and 1183. audit1390.py identified 204 unflagged translated rows with provisional English parents and matching groups outside the latest manifest. Of these 32 Faroese rows failed overlap checks. Another 43 Faroese, 51 Danish and 78 Swedish rows lacked translation proofs. plan1392.py selected 16 Danish and Swedish rows in families 75 and 159. nord1392.py checked the arithmetic against the English source and peer derivations. review1392.py received dual approval on 13, with three held. register1393.py tests proof and projection compatibility before adding the reviewed translations.

## Danish Wikipedia replacements on 18 December

register1393.py completed replay of 4,176 translations and installed 13 replacements in source_slots.py and symbolic_gate40.py. Global screening remains pending.

The DFM multi_wiki_qa inventory uses Danish articles. This task is separate from the EuroEval multilingual excerpt banks. All 1,824 old grounded slots had been attempted, but 248 DFM grounded-extra rows failed field exclusion in the round 58 report. plan1395.py and plan1396.py sampled independent unused passages with source text, title, source identifier, offset and training split checked against the first SynQuid Danish Wikipedia shard (SHA-256 db007ff358308efc38df8a221e065be8dfba9bacf1f6426298db96bb103e509c). The second pool excludes headings and lists and skips numeric titles. Both plans record the original 248 slot identities. Reserve offsets 0 through 95 for 1395 and use offsets 96 through 223 for 1396.

wiki1395.py produced 20 dual approvals, 37 blind answer failures, 35 span failures and four editorial failures in 96 attempts. Manual review retained indices 15, 34, 70 and 87. In particular 25 conflated the actor and the character. register1395.py rechecked source passages and installed these four in screen.py and confidence_now.py. verify1395.py uses the screened fields only, because the raw mixed-type replacement tuple cannot be converted to an Arrow array. Clear, flagged and altered-answer fixtures passed. Global screening is pending. wiki1396.py additionally asks the generator to select an unambiguous entity, place or year first. A dual pass still needs manual review for natural Danish, answer granularity and unambiguous reference.

## Danish prose selection and distractor trial on 18 December

wiki1396.py completed 128 attempts with 79 dual approvals, 29 answer mismatches, 15 span failures and five editorial failures. near1396.py compared the final question lines against prior QA and within this batch. Manual review excluded repeated birthplace prompts, unsupported premises, outdated claims, awkward wording and mismatched answer granularity. register1396.py installed 26 pinned replacements after source replay. verify1396.py passed the clear, flagged and altered-answer fixtures. The 26 of 128 local yield exceeds four of 96 previously, but source filtering and question instructions both changed. Global checks are pending.

plan1397.py excluded earlier articles and the 30 committed slot identities. It found 1,623 eligible source passages and shuffled them before selecting 218 for the remaining original field failures. The bank digest is 7de323e076c1f33ab7bf104965a048486cfad7dde35bd6a70f7b85b643065d3d. The plan uses its own compact list of open slots, so gate1397.py indexes it directly. wiki1397.py discourages birth and death questions and requires four-digit year answers when asking for a year.

Wave 27 had 238 completed pairs. Textbook cues reduced repeated topics from 63 to 23, but more precision and profile failures left 25 dual passes against 26 for the control. Wave 28 tests misconception-based distractors against the length control. preflight1398.py verified 243 pairs using wave 27 IDs. Use paired1400.py for actual wave 28 outcomes.

### Danish replacement pools on 2026-12-18

The 1397 pool yielded 125 dual passes from 218. For grounded-hold24 entries with no field flag, plan1401.py selected another 94 disjoint passages excluding earlier replacement banks. The bank1401.json SHA-256 is 9a0f82080d253b80d9560bcd8642ebb35dcbb3c10b29da606f43ea2377c23164. Explicit subjects and event questions yielded 61 dual passes from 94. The pools differ, so this comparison cannot isolate a prompt effect. Both still require manual and overlap checks before counting toward coverage.

Manual review retained 59 of 125 in bank 1397 and 33 of 61 in bank 1401. near1397.py and near1401.py compared question text against 143,430 and 143,489 prior QA prompts respectively, including prior pins. Rejected examples include an unsupported inference that a person lived in the club's home city and a publication after the author's death attributed to the author. register1397.py and register1401.py replayed the source, then installed the pinned replacements in screen.py and confidence_now.py. Both verify scripts passed clean, flagged and altered-answer fixtures. The round 60 screen started before registration, so check the subsequent snapshot before counting any gain.

### MMLU sampling and Danish follow-up on 2026-12-18

compare1402.log retained nine new wave 27 items after checking the three nearest prompts for every blind match. The first wave 28 search (compare1406.log) retained nine of 13. Hold 2108 for the same outward and return trip question and 6946 for near-identical overfitting scenarios despite low word similarity.

Wave 29 compares generation temperatures 1.05 and 0.83. preflight1403.py verified that only generation temperature differed for 232 pairs using wave 28 IDs. The independent solver remains at 0.1. Use paired1405.py for actual pairs and mmlu1404.py for reviewed placements. The producer queues behind wave 28 on mmlu-continue22.lock.

plan1408.py selected 220 fresh articles from 1,311 for the slots left open after the 1397 and 1401 decisions. It excludes all four preceding pools. The bank digest is 65857508dac4d6477c475e332595569e6579744325220696155878362aafbb41. The generation prompt discourages awkward date and place constructions and requires the question premise to be explicit in the text.

### Manual screening on 2026-12-18

Wave 27 ended with 16 reviewed and published placements. compare1409.log contributed six, excluding 4725 for the same diminishing returns concept as an existing item. Wave 28 completed 226 pairs with 25 dual passes in the distractor condition and 26 in control. Nine placements from the first manual batch replayed successfully. Wave 29 started with 452 assigned requests.

Of 220 attempts in wiki1408.data, 109 passed both teachers, 56 failed the blind solve, 48 failed span checks and seven failed editing. near1408.py compared the 109 to 143,526 previous QA prompts and to one another. Keep 61 after review. Exclude 74 because the score's release year does not establish its composition year, 92 because the answer includes a year in a location question and 187 because the villa is only one of several residences. register1408.py confirmed the source for all 61 and verify1408.py passed clean, flagged and altered-answer fixtures. Wait for the next screen containing these replacements before counting coverage.

### Additional review on 2026-12-18

Wave 28 reached 15 reviewed and published placements after compare1411.log. For Pro, compare1412.log retained 3808 (ratio derivative 0.0250) and 6832 (four of eight observations). Hold 4102 above the 0.25 similarity threshold and 4563 for unspecified effusion conditions. replay1413.py verified 2,850 placements.

audit1414.py compares the exact old and new Danish slot identities and checks prompt, truth and group. Round 60 includes 30 clear replacements from 1395 and 1396. It still has the old rows for 1397, 1401 and 1408. Pass subsequent bank numbers as arguments after their pins exist.

Bank 1410 used 159 previously unused articles. Both teachers approved 89. Manual and local comparison retained 55. Hold 33 because performing with Circus Grock does not establish that the group discovered the performer. Hold 52 because choosing to record a song differs from recording the demo. Avoid repeating the organization founding question pattern in 3 and 150.

### Sampling comparison and replay on 2026-12-18

Wave 29 had ten dual approvals at 1.05 and eight at 0.83 among its first 102 completed pairs. This is inconclusive. The first pin1417.py attempt failed before writing because wave1404.py and wave1419.py retained the wave 28 inequality filter. Corrected both to their own wave numbers. check1422.py verifies agreement across the blind, selection and receipt modules for waves 27–30 and rejects a deliberately wrong wave. Run check1422.check(module_number, wave_number) before registering another wave. Six of nine blind matches in compare1416.log replayed and published. Hold 4396, 2303 and 1093 for similar geometry, recipe and resource ordering questions. Wave 30 tests changed conditions or documented comparisons against the length control at 0.83. preflight1418.py checked 226 pairs using wave 29 IDs.

Bank 1415 had 53 dual approvals in 104 attempts. Manual review retained 36, including a distinction between the start of tunnel planning and the start of construction. register1415.py and verify1415.py passed source and tamper checks. plan1421.py selected 68 disjoint articles from 828 remaining for the unfilled slots. Bank digest bfb769c26db0c8f8fbc400dba46977d31c4a62a4a8431a9ad47af413d6edbf43.

### Residual Danish slots and temperature results on 2026-12-18

Of the 68 attempts in 1421, 33 passed both teachers and 20 passed manual review and the local similarity check. Source replay and all three fixtures passed. preflight1424.py verified the remaining 48 old slots and 192 new articles disjoint from all eight prior pools by title, source ID and passage. The bank digest is 1ac1d07c23de271c6ef2d3ac4ca1586eaa90553af34e888cc500ca56b345c26f. Unlike earlier one-to-one plans, gate1424.py assigns the 48 selected article indices in sorted order to the 48 old slots. Partial selections cannot pass the gate.

Wave 29 closed with 447 attempted requests from 452 assigned and 221 complete pairs. At 1.05 there were 19 dual approvals in 414 model calls against 15 in 388 calls at 0.83. Repeats fell from 67 to 51 while first precision failures rose from 101 to 114. This is weak evidence for any change. Wave 30 retains 0.83. compare1423.log added four locally checked items and ten total published at that point.

After compare1425.log all 37 dual-approved wave 29 drafts had blind decisions. Twelve replayed and published. In the 221 complete pairs, six survived at 1.05 and five at 0.83, with one additional unpaired placement. This does not justify changing the default.

### Yield diagnosis on 2026-12-18

yield1426.py traced 1,386 completed MMLU attempts in waves 27–29. Of these, 668 failed precision, 334 repeated a topic and 192 failed profile matching. The 144 dual passes yielded 43 local placements from 2,683 requests, before global screening. Stems over 100 words gave 35 dual passes but just three local placements. For professional accounting 27 of 48 repeated a topic. For electrical engineering 33 of 48 failed precision. For machine learning 11 of 16 missed the profile. Separate these failure modes when choosing interventions.

Of 192 Danish passages in 1424, both teachers passed 103. After manual review and near1424.py, register1424.py verified 48 and verify1424.py passed its fixtures. These complete the planned 342 replacement slots pending global checks. The separate 199-row deficit in the round 60 snapshot is subject to ongoing generate.py appends. initial.csv reserves 446 synthetic slots and the live file already had 248 distinct indices at inspection. Any new source placement must account for the live writer and use screen.py's filled set.

### Assigned-topic pilot on 2026-12-18

Wave 31 is queued via publish1257.py stream1427 31 behind wave 30. The pilot compares 0.83 length control with assigned course objectives plus at most one new draft on a repeated topic, a profile mismatch or a failed first precision review. contrast1427.py specifies eight objectives in each of ten subjects. They are distinct within the pilot. They still require the normal novelty checks against prior work. The corrective prompt uses the rejection category because precision reviews return only a verdict. The receipts preserve the prior digest, reason and request count. Both teachers must pass the new item from scratch. Overlap failures are terminal.

pilot692.place and mmlu_flex.match already search open slots by subject and length and can permute choices before review. Both conditions retain these checks. preflight1427.py verified 76 distinct matched pairs on wave 30 IDs and the wave 31 module references. test1427.py passed eight rejection and reservation-release fixtures. Use paired1429.py on actual wave 31 IDs. Compare retained placements per request as well as per attempted item since rewrites cost extra. This bundled experiment cannot attribute changes to either intervention alone.

Wave 30 had 217 completed pairs. Seven changed-condition drafts passed both teachers versus 22 controls. No changed-condition drafts survived manual and local review, while nine controls did. compare1430.log held the sample-size and catalyst variants for overlap. compare1433.log held a paraphrase of the smallest meaningful language unit and two related cases. Use the existing length control for wave 31. audit1432.py verifies first-rejection receipts, complete fresh solve and review calls, answers, profile and both votes. rates1434.py separates recovered items from initial passes and divides yields by requests on complete pairs only.

### Rewrite reservation correction on 2026-12-18

Wave 31 ran with 75 planned pairs. The first six precision rewrites all failed the repeat check. stream1427.reserve recorded the original topic before precision review, then released the slot but retained the topic after rejection. A rewrite using its own topic therefore failed. Keep the wave 31 results separate from corrected runs. Historical rates cannot measure the benefit of same-topic rewrites.

stream1435.py for wave 32 permits a rewrite to retain only its own previously reserved topic, still requiring a new stem and prompt. Topics of other drafts remain reserved. topics1435.py provides fresh objectives across the same subjects. own1435.py tested the own-topic exception, foreign and initial topic blocks and overlap rejection. test1435.py passed eight rejection and slot-release cases. preflight1435.py verified 75 pairs on prior IDs and wave 32 module references. Use audit1438.py and rates1437.py on live receipts. The correction does not change the review criteria.

Wave 31 ended with 74 completed pairs. Three placements per condition survived local review, costing 230 calls in treatment and 138 in control. None of the 64 paired rewrites passed both models. compare1441.log rejected close matches for structural unemployment and white light through a prism.

Wave 32 started at 18:11 CET. audit1438.py verified three recovered drafts from the first 17 rewrites among 42 completed attempts. Two retained their assigned topic after the original precision rejection. The sensor logic and point-to-line answers independently checked out. Hold the reflection question because zero and 360 degrees are equivalent choices. These are interim results before full overlap checks.

### Round 61 on 2026-12-18

audit1414.py 1410 1415 1421 1424 verified all 342 Danish replacement slots present with correct prompts, truths, groups and no lexical flags. Semantic review remains separate. Bank 1444 uses 568 additional articles for the separate 196 open synthetic slots at planning. preflight1444.py verified disjoint titles, source IDs and texts against the nine prior pools. pinwiki1444.py must recheck the live writer before committing placements. The filled set in screen.py suppresses future duplicate synthetic slots.

Wave 32 completed all 75 pairs. Assigned topics with repair produced 12 dual approvals in 274 calls, including four recoveries for 113 additional calls. Control had six in 131 calls. Wave 33 tests assigned topics alone. Reset groups to empty in any newly copied wave module before installation. install1448.py correctly rejected inherited wave 32 receipts before writing. Run check1422.check and a clean replay before registration.

Final wave 32 manual and local review retained four assigned items (two rewrites) and two controls, 1.46 versus 1.53 per 100 calls. All six replayed from the published ledger. compare1446.py required a new run to compare1451.log after a screen fingerprint change.
