---
type: Plan
title: Mimir BenchMax C round 140 review
description: MMLU-Pro generation, independent reviews and publication checks from round 140 onward.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-20
confidence: high
---

# Mimir BenchMax C round 140 review

This continues the [round 133 review](mimir-benchmax-c-round133.md) under the [Set C plan](mimir-benchmax-c.md). Paths below are relative to `logs/analysis/mimir-benchmax-a-v1/set-c`. Assistant-reviewed results remain provisional.

## Round 140 and tenth recovered-slot trial on 20 December

Round 140 published snapshot cab6f843fef8 at 04:59:54 CET. The UID comparison in delta90796.py verified exactly 34 expected additions and zero losses for 456,030 provisional placements. At 05:03 the trailing hour had 95 additions and no losses. Round 141 consumed its staged lexical screen and round 142 registered 10, eight and five rows in publish90785.log.

Wave 90790 reused 46 slots among 60 requests. The 58 usable drafts yielded 32 first passes, ten dual-model passes, seven blind reviews and four retained rows. Three came from Math and one from Physics. Neither elementary mathematics nor conceptual physics reached blind review across ten requests each. A correct answer with incorrect covariance reasoning was held. Joint replay checked 637 retained identities and cleared 631 across history. The dry90795.log check verified all four new rows. Round 143 is queued via next90795.sh and audit90795.sh behind 142.

## Eleventh recovered-slot trial on 20 December

After verifying round 140, reclaim90800.py moved waves through 90723 to historical status while reserving retained and replayed slots and all pending plans. check90806.py confirmed 59 reused openings in 60 targets. Wave 90800 yielded 59 usable drafts, 33 first passes, 12 dual-model passes, nine blind reviews and six retained. The overlap replay checked 643 identities and preserved all previous decisions. At 05:09 CET handoff90805.py superseded the idle 90795 wrappers. Round 143 now expects ten additions via next90805.sh and audit90805.sh.

All three Economics blind reviews were held due to unspecified trade objectives, an unexcluded zero equilibrium and a unique negative choice revealing the answer. The next campaign template template90810.txt uses prompt90806.py to require plausible same-sign distractors and explicit economic constraints. test90806.py compiled the generator without dispatch. The effect on yield remains untested.

## First revised economics and distractor trial on 20 December

Wave 90810 used prompt90806.py on 60 targets including 56 reused openings. Of 58 usable drafts, 33 cleared the initial screen, 22 passed both Gemmas, 17 reached blind review and 16 survived joint replay. One circular arrangement question repeated an earlier idea and was held manually. All eight economics-related finalists survived from 25 attempts (four Economics, two econometrics, two high school microeconomics). The positive steady state item explicitly excluded zero capital. The preceding 60 requests yielded six retained rows. Different subject mixes and small samples preclude causal attribution.

neighbors90816.py verified all 26 round 141 IDs in the semantic report and verify90816.py confirmed 23 unflagged round 142 placements in the staged lexical screen. At 05:16 CET handoff90815.py superseded the idle 90805 wrappers. Round 143 now expects 26 via next90815.sh and audit90815.sh. These three rounds remain outside the stable count of 456,030 at that check.

## Second revised prompt trial and round 141 on 20 December

Round 141 published adbd9b56bc75 at 05:19:54 CET. delta90826.py confirmed all 26 additions and no losses. The stable count reached 456,056 and 88 net additions in the trailing hour. Round 143 registered all 26 expected items behind round 142.

Wave 90820 reused 57 openings. Across 60 requests there were 59 usable drafts, 32 initial passes, 20 dual Gemma passes, 18 blind reviews and 14 retained after joint replay. Statistics contributed five. macro90826.py found three lexical holds, one semantic hold and one triggering both among the five usable high school macroeconomics drafts. The four manual holds covered incompatible shift assumptions, fractional finished units, pendulum arithmetic and a sector area explanation. The two revised trials together retained 30 of 120 requests after 35 blind reviews. Subject mixes varied. At 05:23 CET next90825.sh and audit90825.sh queued 14 verified rows in round 144. The next template template90830.txt uses prompt90826.py for units, capacity and time horizon checks. test90826.py compiled the generator without dispatch.

## Unit and capacity prompt trial on 20 December

After round 141, reclaim90830.py moved waves through 90753 to history. check90836.py verified 58 reused openings among 60 requests. Wave 90830 used prompt90826.py and yielded 58 usable drafts, 30 initial passes, 22 dual Gemma passes, 14 blind reviews and eight retained. The capacity instruction still missed a last-minute molding batch without labeling time. Further holds covered an accounting convention, ambiguous matching, implausible densities, unbounded geometry and insufficient difficulty. These results do not establish a yield gain over the two preceding trials.

neighbors90836.py found all 23 expected round 142 identities in the completed semantic report. At 05:30 CET handoff90835.py superseded the waiting 90825 wrappers. Round 144 expects 22 via next90835.sh and audit90835.sh. The stable manifest remained at 456,056 with 88 net additions in the preceding hour.

## Second unit and capacity prompt trial on 20 December

Wave 90840 used 56 recovered openings among 60 requests. The 58 usable drafts yielded 36 initial passes, 24 dual Gemma passes, 19 blind reviews and 11 retained after joint replay. Math contributed three, Optics, Physics and astronomy two each, and Thermodynamics and high school mathematics one each. Blind review identified ambiguous flux, an impossible trajectory, missing thermodynamic assumptions and answer shortcuts. Across the two unit prompt trials 19 of 33 blind reviews survived from 120 requests. The previous two trials retained 30 of 35 from 120. Subject mix differed.

verify90836.py found all 26 expected round 143 placements unflagged in the staged lexical screen. At 05:37 CET handoff90845.py superseded the idle 90835 wrappers. Round 144 now expects 33 via next90845.sh and audit90845.sh. Snapshot adbd9b56bc75 remained stable with 88 net additions in the preceding hour.

## Round 142 and shorter prompt retest on 20 December

Round 142 published 5a75e1bf8a89 at 05:40:28 CET. delta90856.py verified all 23 additions and zero losses for 456,079 provisional rows. Round 144 registered all 33 expected items behind round 143.

Wave 90850 used prompt90806.py and reused 47 openings. Of 60 requests, 58 yielded usable drafts, 30 cleared the first screen, 12 passed both Gemmas, eight reached blind review and five survived joint replay. Mechanics contributed two, Electrical Machines, quantum mechanics and college computer science one each. The holds concerned implausible energy storage and two elementary problems. A direct recomputation confirmed the alternator line voltage of 369.134668 V for line 6045. The subject mix differs from the earlier trials. At 05:44 CET next90855.sh and audit90855.sh queued five verified additions in round 145. The trailing hour added 83 rows.

## Review retry diagnostic on 20 December

After round 142, reclaim90860.py moved waves through 90783 to history. Wave 90860 used 59 recovered openings among 60 requests. There were 57 usable drafts, 38 initial passes, 17 dual Gemma passes, 14 blind reviews and ten retained after joint replay. Math contributed five, Electromagnetics and Transport Phenomena two each and formal logic one. neighbors90866.py confirmed all 26 round 143 UIDs in the semantic report. At 05:50 CET handoff90865.py superseded the idle 90855 wrappers. Round 145 now expects 15 via next90865.sh and audit90865.sh.

transport90866.py counted six unresolved 26B responses in 38 pairs for wave 90860. Three of the six had a correct blind solution and positive vote from 31B. The transport category includes multiple failure modes. testretry90866.py simulated a change in proclient90866.py to allow 600 tokens on the sole retry of a solver response with explicit length termination. Initial solve budget remains 350, votes unchanged. collecttemplate90870.txt selects this client for the next trial. Include proclient90866.py in installer provenance. No live effect measured yet.

## First live length retry on 20 December

Wave 90870 used proclient90870.py with question IDs on length retry and recovery events. testretry90870.py verified the single retry and unchanged initial budget. retrycount90876.py maps blinded lines back to UIDs per wave. In 33 candidate pairs, 12 solve calls across eight distinct questions reached the 350 token limit. The sole 600 token retry yielded ten parseable solutions, eight matching the key with a positive vote. Two distinct questions passed both reviewers. One reached blind review and was held for ambiguous return timing and implausible propagation speeds. No retained question used a length retry. This trial establishes response recovery only.

Of 60 requests, 52 reused prior openings, 58 were structurally usable, 33 cleared initial screening, 18 passed both Gemmas, 15 reached blind review and eight survived joint replay. verify90866.py checked all 33 staged round 144 rows. At 05:57 CET handoff90875.py superseded the idle 90865 wrappers. Round 145 now expects 23 via next90875.sh and audit90875.sh. The stable manifest remained at 456,079 with 83 net additions over the trailing hour.

## Round 143 and second length retry on 20 December

Round 143 published a22cdc69a43a at 06:00:47 CET. delta90886.py verified all 26 additions and zero losses for 456,105 provisional rows. Round 145 registered all 23 expected items behind round 144. Wave 90880 reused 58 openings among 60 requests. It produced 58 usable drafts, 33 initial passes, 18 dual Gemma passes, 15 blind reviews and seven retained after joint replay. At 06:04 CET next90885.sh and audit90885.sh queued seven additions for round 146. The trailing hour added 75 rows.

retrycount90876.py on 90871–90873 and 90881–90883 tracked 21 length retries across 66 paired reviews. Seventeen returned parseable solutions and 14 matched the key with a positive vote. Four distinct questions passed both reviewers and three reached blind review. None survived. Revert to the original solver budget for subsequent waves unless further evidence supports an extended retry. These observations lack a matched control.

## Original solver budget restored on 20 December

After round 143, reclaim90890.py moved waves through 90813 into history. Wave 90890 reused 60 openings and restored proclient101400.py. There were 56 usable drafts, 28 initial passes, 15 dual Gemma passes, 13 blind reviews and eight retained. Econometrics contributed three, Economics and Math two each and high school microeconomics one. Five solver responses remained unresolved. The other_pass metric in transport90866.py requires both a matching blind answer and an accept vote. Its absence does not imply a reject vote. One 90891 case had an accept vote with H against G.

neighbors90896.py found all 33 expected round 144 identities in the semantic report. At 06:11 CET handoff90895.py superseded the idle 90885 wrappers. Round 146 now expects 15 via next90895.sh and audit90895.sh. The stable manifest remained at 456,105 with 75 net additions over the trailing hour.

## Review group timing and publication rates on 20 December

Wave 90900 split 60 drafts into 25, 25 and ten. elapsed90906.py measured 181 seconds to the final draft group, 275 to the last blind packet and 292 to joint overlap output using file modification times relative to the first generation timestamp. The preceding ten waves had medians of 181.5, 275.5 and 292 seconds. No observed speedup. With 50 reused slots, 21 initial passes, 13 dual passes and 11 blind reviews, seven survived. verify90896.py checked 23 staged round 145 placements. At 06:18 CET handoff90905.py superseded the idle 90895 wrappers. Round 146 now expects 22 via next90905.sh and audit90905.sh.

Run rates90906.py through direct57342.py to compare the latest completed UID set to the last completed snapshot at or before each rolling cutoff. At 06:17:59 CET the one, three and six hour windows had 75, 266 and 505 net additions with zero missing baseline UIDs. Staged placements are excluded.

## Round 144 and nine-subject batch on 20 December

Round 144 published 9b5104db6b2d at 06:21:27 CET. delta90916.py verified exactly 33 additions and zero losses for 456,138 provisional placements. Round 146 registered all 22 expected items behind round 145. Wave 90910 restored three equal groups and reused 46 slots among 60 requests. There were 58 usable drafts, 26 initial passes, 15 dual passes, 11 blind reviews and eight retained. Business, machine learning and Physical Chemistry each contributed two, with one each from Math and Physics. At 06:24 CET next90915.sh and audit90915.sh queued eight verified additions in round 147. Net additions were 82, 276 and 538 over one, three and six hours respectively.

## Recovered openings after round 144 on 20 December

reclaim90920.py moved waves through 90843 to history. All 60 requests reused openings. Of 56 usable drafts, 27 cleared the initial screen, 14 passed both Gemmas, 12 reached blind review and four survived joint replay. reject90926.py counted 19 lexical holds, five semantic holds and five triggering both. Manual holds included fractional customers, unsupported constant prices, low difficulty and weak distractors. Statistics contributed two, Business and Math one each.

neighbors90926.py found all 23 expected round 145 identities in the completed semantic report. At 06:31 CET handoff90925.py superseded the waiting 90915 wrappers. Round 147 now expects 12 via next90925.sh and audit90925.sh. At the same check the stable manifest remained at 456,138 and the one, three and six hour windows showed 82, 276 and 538 net additions.

## Distractors based on intermediate errors on 20 December

Wave 90930 requested two plausible distractors arising from calculation errors and allowed a precise mathematical setting. All 60 requests reused openings. The ledger recorded 56 HTTP successes and four without HTTP response. Median duration rose from 39.5 seconds in the previous 60 calls to 73.4. Of 55 usable drafts, 24 cleared initial screening, 12 passed both Gemmas, 11 reached blind review and ten survived joint replay. The sole manual hold was an implausibly low supernova expansion speed. No manual holds for weak distractors in this small trial with different subjects. reject90936.py counted 19 lexical holds, two semantic holds and nine triggering both.

verify90926.py checked all 22 expected round 146 placements in the staged lexical screen. At 06:38 CET handoff90935.py superseded the idle 90925 wrappers. Round 147 expects 22 via next90935.sh and audit90935.sh. At the same check the stable manifest remained at 456,138 and the one, three and six hour windows showed 82, 276 and 522 net additions.

## Second distractor trial and publication 145 on 20 December

At 06:42 CET delta90946.py verified all 23 additions and zero losses in 4655c6c83568. The 456,161 provisional rows left 44,193 openings across 185 task modes. Rolling net additions were 82, 260 and 545 over one, three and six hours respectively.

Wave 90940 yielded 58 usable drafts from 60 requests with median duration 58.4 seconds. Twelve triggered only lexical checks, nine only semantic checks and ten both. Of 27 cleared drafts ten passed both Gemmas, eight reached manual review and six survived joint replay. Reviewers held an unstable thermodynamic state and an overly simple counting question. Neither trial establishes a causal improvement in distractor quality. At 06:45 CET next90945.sh and audit90945.sh queued six for round 148 behind round 147. reclaim90950.py moved waves through 90873 to history. Wave 90950 tests more varied settings across six courses with the same screening thresholds.

## Overlapping generation with active reviews on 20 December

Wave 90950 produced 56 usable drafts. Of these 25 cleared initial screening, 12 passed paired review, 11 reached manual review and four survived replay. The 31 initial holds matched the count from 90940 despite more varied settings. All six manual elementary mathematics items were held, largely for trivial arithmetic or weak options. Wave 90970 avoids those simple prompts. At 06:50 CET handoff90955.py combined four with the earlier six in round 148 under next90955.sh and audit90955.sh, replacing the waiting 90945 wrappers.

For 90960 and 90970 reserve entire unreconciled predecessor plans in reclaim90960.py and reclaim90970.py in addition to earlier history. This lets requests under the same shared quota start before predecessor verdicts without sharing slots. check90966.py and check90976.py verified both 60-slot selections. Combined replay still waits for all predecessor verdicts. At 06:51 neighbors90956.py verified all 22 expected round 146 identities in the completed semantic report for afb0b1919a76. Publication still pending at this check.

## Admission and request timing on 20 December

Wave 90960 yielded 50 usable drafts, 31 initial clearances, 16 paired passes, 13 manual reviews and seven retained. At 06:53 CET handoff90965.py replaced the waiting 90955 wrappers. Round 148 expects 17. Wave 90970 yielded 48 usable drafts, 22 initial clearances, 14 paired passes, ten manual reviews and nine retained. At 06:56 next90975.sh and audit90975.sh queued those nine for round 149.

At 06:53:49 CET the last 120 completed Odin ledger entries included 100 HTTP successes and 20 without response. The outer 180 second timeout also included time waiting for shared quota. Starting with wave 90990, test quota90990.py with a 240 second timeout around the admitted HTTP call only. Shared ledger, sliding limits, pauses and retry policy are unchanged. This timing trial has no established throughput benefit yet. check90986.py and check90996.py verified both 60-slot selections for 90980 and 90990.

## Timing trial and publication backlog on 20 December

Wave 90980 produced 51 drafts, 19 initial clearances, 11 paired passes, nine manual reviews and six retained. The holds included a merge algorithm contradiction, inconsistent air properties and an incorrect description of a graph. At 06:58 CET handoff90985.py superseded the waiting 90975 wrappers, combining 15 expected round 149 additions. At 06:59 verify90956.py verified all 22 intended round 147 identities in staged 7f9cca17c4b0.

Wave 90990 finished collecting at 07:00:06 with 58 draft responses and two transport failures versus 51, 49 and 51 drafts in the three preceding 60-target waves. After parsing 56 remained, of which 30 cleared initial screening. At least one successful ledger entry took 209 seconds. Longer tails and changing server conditions preclude attributing a throughput increase to the new timeout. Waves 91000 and 91010 repeat the timing trial using the same quota90990.py and verified disjoint reservations.

Wave 90990 had 14 paired passes and ten manual reviews, with five retained after replay. At 07:02 CET handoff90995.py superseded the idle 90985 wrappers. Round 149 now expects 20 additions. The first longer timeout trial improved draft count but retained fewer than the previous six, so there is no evidence yet for higher publication throughput.

## Round 146 and long slots on 20 December

At 07:03 CET before any corresponding installation, added quota90990.py to the pinned inputs in install90995.py, install91005.py and install91015.py. These installers inherited a pin for quota90400.py but the new generators actually use quota90990.py. repin90995.log confirmed the same five placements. Keep both files pinned for these trials.

delta90996.py verified 22 additions with no losses in afb0b1919a76 at 07:03:51 CET. The provisional total reached 456,183 with 44,171 openings. The 07:04:48 check yielded 78, 248 and 536 net additions over one, three and six hours. verify90956.log confirms 22 staged placements for the following round. reclaim91030.py moves waves through 90903 into verified history.

Wave 91020 explores ten-option slots with target lengths 251 through 400, selecting near 270. Subjects include Machine Design, Electric Circuits, Business, Heat Transfer, Electrical Machines and Transport Phenomena. check91026.py verified the 60 reservations. All normal length, solution, review and overlap checks still apply.

Wave 91000 finished collecting at 07:04:19 with 54 drafts and six transport failures. Of 26 initial clearances eight passed both Gemmas, six reached manual review and five survived combined replay. At 07:06 CET next91005.sh and audit91005.sh queued these five for round 150 after round 149. Round 147 consumed its staged screen at 07:05:54 and all 17 round 148 registrations succeeded. Neither round is included in the 456,183 published count.

## Distractor quality follow-up on 20 December

Reviewers noted repeated constraints, answers standing out by numeric form and infeasible distractors in wave 91010. Wave 91030 asks for four plausible alternatives surviving basic feasibility checks and explicitly discourages repeated constraints. check91036.py verified 60 distinct openings, including 59 released positions without prior retained or replayed candidates. Following the round 147 screen change, cross65085.py readers saw a cold lexical cache. The existing exclusive writer rebuilt the 733 MiB counts file by 07:09 CET and waiting readers resumed without intervention.

Wave 91010 finished collecting 60 responses, 59 usable, with 30 initial clearances, 15 paired passes, 13 manual reviews and six retained. At 07:11 CET handoff91015.py superseded the waiting 91005 wrappers. Round 150 expects 11. Across 90990, 91000 and 91010, longer timeouts yielded 172 draft responses but only 16 retained items in 180 targets.

Wave 91020 cleared 40 of 54 usable drafts at the initial screen. Only two of its first nine manual reviews passed. Holds included contradictory constraints, redundant instructions giving away the solution and implausible physical operating parameters. Treat initial clearance as a poor proxy for final yield. Wave 91040 tests long slots with the revised distractor and anti-padding request from wave 91030. check91046.py verified its 60 openings.

## Short and long trials on 20 December

Wave 91020 ended with two retained out of 11 manual reviews. At 07:14 CET handoff91025.py replaced waiting 91015 wrappers. Round 150 now expects 13. neighbors91006.py verified all 22 intended round 147 identities in semantic snapshot 7f9cca17c4b0. At 07:16:48 the manifest still showed 456,183 provisional rows.

Wave 91030 yielded 58 usable drafts, 29 initial clearances, 15 paired passes, 11 manual reviews and seven retained, six in mathematics. At 07:16 CET next91035.sh and audit91035.sh queued seven for round 151. Wave 91050 repeats the four-distractor instruction in the 95–250 length band. Wave 91060 expands the lower bound to 75 to sample more math positions. check91056.py and check91066.py verified 60 distinct reservations apiece with 59 and 28 released slots reused respectively. The second longer wave 91040 had five approvals in the first nine reviews, still awaiting the full replay.

## Isolated deadline trial on 20 December

At 07:17 CET 480 Odin ledger entries included 443 HTTP successes, 37 missing responses and no HTTP 429s. quota90990.py took missing headers from local timeouts as a low quota indication and paused shared admissions for 65 seconds. Wave 91070 uses quota91070.py with the same shared caps and pauses except for an isolated local 240 second deadline with confirmed healthy headers within 30 seconds (at least 72 requests and 180,000 tokens left) and no failure within 60 seconds. Existing pauses are never cleared. testquota91070.py checked isolated, repeated, stale and missing responses, low quota headers, retry timing and concurrency in temporary state. Earlier processes still use the old guard. check91076.py verified the 60 selections. The throughput effect is unknown.

## Historical overlap and throughput on 20 December

At 07:27 CET metrics91088.py read 3,600 one-second samples from Arbiter /metrics/history?limit=3600. The GPU averaged 20.48% utilization. The 31B and 26B models had 1,206 and 1,261 completed requests. Local primary and challenge review files account for approximately 2,229 requests by file time, subject to retries and window boundaries. These utilization observations alone do not measure sustainable throughput under more load.

At 07:28:02 CET delta91056.py verified all 22 new identities and no losses in 7f9cca17c4b0. Total 456,205 provisional rows. Net additions were 67, 237 and 532 over one, three and six hours. verify91006.log confirmed all 17 round 148 identities staged. For wave 91080, quota91080.py trialled a 50 request cap retaining the 310,000 estimated token budget. The 60 targets produced 49 drafts and 11 transport failures. Wave 91090 returned to 40 with quota91070.py. Load and subject differences confound direct comparisons. reclaim91090.py now includes verified history through 90933. check91096.py confirmed 60 reused positions.

drift91086.py reproduced the retrospective score change for 90732 line 559 against an older standardized scores question. TF-IDF lexical similarity moved from 0.199962 to 0.200038 after wave 91050. Defer 91041 line 161 per defer91086.json. The strict replay excludes this deferred item from comparison and fitting, reruns both lexical and semantic comparisons, and reconcile91086.py requires that every new clearance also passed the full original comparison. The deferred identity remains explicitly excluded at registration. No thresholds changed. Use strictinstall scripts and the corresponding strict replay and original reports in subsequent waves. Earlier dry counts of five for wave 91040 are superseded by four. Preserve both original and revised reports.

At 07:28 CET handoff91055.py replaced the waiting 91035 wrappers. Round 151 expects 19 via nextstrict91055.sh and auditstrict91055.sh. At 07:31 next91075.sh and audit91075.sh queued nine for round 152 via strictinstall91065.py and strictinstall91075.py. Both strict replays preserved earlier clearance decisions.

## Empty review packets on 20 December

Wave 91083 completed the challenge command with zero eligible rows but produced no challenge file, so preflight failed on open. After checking that both the blind list and prescreen map were empty, created the empty receipt and replayed preflight and split only. All three empty packets merged and both overlap checks completed. collect91100.py generates a preflight that creates an empty receipt only in that case, after a successful challenge command. testempty91106.py verifies the empty case and confirms missing reviews still fail with either input nonempty.

At 07:39 CET handoff91085.py superseded the 91075 wrappers. Round 152 expects ten rows including the one retained in 91080. Round 153 expects six via next91095.sh and audit91095.sh. check91106.py verified 60 new reservations including 52 released positions.

At 07:46 CET handoff91105.py combined four double-screened candidates with six earlier candidates for round 153. These remain pending publication. Beginning with collect91110.py, the builder and replay require the slot's exact choice count instead of assuming ten. testnumeric91116.py checked numeric distinctness. The 60 reservations for 91110 include eight eight-choice and twenty nine-choice slots. verify91126.py checked 59 ten-choice and one nine-choice reservation for 91120.

## Round 148 and question design follow-up

At 07:50:33 CET on December 20 snapshot `88e73c5a87b5` reached 456,222 provisional rows, 44,132 short of quota. delta91096.py verified exactly 17 additions and zero losses. verify91126stage.py checked the next 20 staged rows for UID, file, line and flags. These 20 are excluded from the published count.

Both overlap replays and strictinstall91115.py retained four of 60 reservations in 91110. handoff91115.py raised round 153 to 14 candidates. The longer 91120 batch had 58 valid drafts, 41 through initial overlap screening and 11 reaching blinded review. Two survived both manual review and final replay. Round 154 is queued via next91125.sh. Reviewers identified supplied formulas, redundant explanations, and ambiguous force or efficiency assumptions. Wave 91140 asks for an interdependent constraint when needed for difficulty, removal of dispensable sentences and no supplied method. Its results are pending. verify91136.py and verify91146.py checked 60 reservations each, including 12 released slots reused in 91130.

## Parallel standard MMLU stream on December 20

Round 148 left 9,252 open standard MMLU positions. inventory90494.py found 7,926 eligible with the existing exclusions before length and subject matching. campaign90494.py targets 96 questions across eight subjects using quota91070.py and the existing preflight90400.py worker. The first 48 drafts yielded 24 candidates and 48 independent Gemma records. Check the subsequent challenge and blinded review before counting any survivors. overlap90494.py replays 90490 and 90491 before adding 90494 and 90495. For this off-decade stream the installer must reference stream90494 explicitly. Rounding the wave number down to 90490 would pin the wrong inputs.

For Pro, strict replay retained one of seven blinded rows in 91130 and four of seven in 91140. These samples cover different subjects and do not establish an effect from the revised instructions. handoff91145.py confirmed seven pending candidates for round 154 at 07:58 CET. After the round 148 identity check, reclaim91150.py moved waves 90941 through 90963 to the prior set. verify91156.py checked all 60 new reservations, 52 of which reused released positions. All 60 attempt records arrived at 07:57:57. The last group still requires review.

## Joint registration queue at 08:04 CET

The two standard MMLU streams each attempted 96 items across eight subjects. College physics was shared, giving 15 distinct subjects. Nine planned source positions recurred. None of those nine had passed the first stream's automated checks. The matching step can change the final position, so check the retained lines independently of plan indices. The two retained sets were disjoint. The first stream kept 17 of 32 manually reviewed items and the second kept 17 of 45. preview90497.py and preview90502.py verified all 34, including the historical decisions across 425, 442 and 459 candidates. Two MMLU-Pro items passed strict replay in 91150. The 36-row expectation in track91157.py was checked before launch. next91157.sh and audit91157.sh are queued for round 155 after 154. These are pending additions.

The short-stem test uses campaign91200.py for 96 positions with 12–35 stem words across eight subjects. pool91200.py includes the earlier standard ranges and 91200–91299. preflight91200.py handles only 91200 and 91201 and exits once both packets exist. The older 90400 worker does not watch this range. Future streams need a corresponding worker and the correct pool and stream provenance.

## Short questions and worker isolation on December 20

The first standard short-stem test produced 27 blinded reviews and 11 manual keeps from 96 attempts. The cumulative replay held line 4455 in 91200 at lexical similarity 0.202299. preview91203.py checked 459 historical decisions and verified ten additions (four and six). These remain pending.

The 91210 generation stream used a preferred length of 22 words inside the same 12–35 range. planstd91210.py ran the campaign in its own module globals and the campaign loop changed the helper number to 91211. The first review wrappers exited before reading data. Superseded by planstd91216.py, which isolates the campaign namespace. Regenerated the missing helpers only, verified the original campaign was identical, and launched the corrected workers with preflight91210b.log and split91210b.log / split91211b.log. The generator stayed live and recorded all 96 attempts. The stray preflight91211.py, overlap91211.py, joint91213.sh and related 91214 helpers are unused. The subsequent 91220 stream used the corrected generator for both generation and review setup.

At 08:08:57 CET preview91213.py verified 12 retained rows out of 28 blinded reviews for the second 96-attempt stream. All 470 prior decisions were unchanged. The combined tracker preflight verified 22 distinct retained lines across the first two streams. The third stream recorded all 96 attempts at 08:08:43.

## Round 149 and standard MMLU follow-up

At 08:13:37 CET on December 20 snapshot `e9d8f917ef2b` reached 456,242 provisional rows with 44,112 unfilled. track90995.py and delta91256.py verified exactly 20 expected additions and no losses. The 08:14:29 rolling net counts were 59, 212 and 486 over one, three and six hours. verify91226stage.py checked the next 13 staged identities, locations and flags. These 13 are outside the published count.

The third short stream kept six of 14 blinded reviews from 96 attempts. preview91223.py verified those six against 482 prior decisions. At 08:11 CET next91226.sh and audit91226.sh queued the combined 28 retained positions from streams 91200, 91210 and 91220 as round 156 after 155. A further 96 attempts in 91230 targeted subjects with recent keeps, including logic and college physics. Twelve of 29 blinded reviews passed and preview91233.py preserved the previous 488 decisions. These small subject samples are descriptive. Stream 91240 tests other short subjects. planstd91256.py selects 22–90 word positions for 91250 with preference for 42 words. Neither changes the release or review thresholds.

## Superseded waiting publication wrappers on December 20

At 08:15:39 CET handoff91258.py replaced the five waiting wrappers previously numbered 152–156. This supersedes next91085, next91115, next91145, next91157 and next91226 and their trackers. The handoff checked process identities, empty logs, absent candidate gates and the still-pending predecessor before terminating only those idle wrappers. Round 150 and round 151 remain in place. The replacement round 152 uses next91258.sh after publish91055.log and preserves all 15 installer calls in their original order. bundle91258.py evaluated each original tracker expectation and checked 95 unique UIDs and distinct task positions across groups of 10, 14, 7, 36 and 28. verifywait91258.sh waits for staging and audit91258.sh tracks the stable manifest. This saves four publication passes if successful. The 95 are pending, not published.

preview91243.py confirmed seven additional candidates from 28 blinded reviews against the 500 prior decisions. planstd91266.py selects 16–72 word slots near 34 words and starts a separate stream at 91260. The longer 91250 stream still had one outstanding request at 08:17:40. Use next91259.sh for the proposed subsequent round 153 only after the remaining replay and joint identity checks pass.

## Deadline recovery and round 153 on December 20

The 240-second client deadline raised the built-in TimeoutError outside the HTTP exception handler in stream91250.py. The worker and collector exited with 95 durable records. retry91250.py used the same lock, completion ledger and quota client for one attempt at the sole missing index 1183. Its options failed validation. resume91250.py collected only the second half. The two 48-record files matched all 96 unique attempt records in order, of which 95 were valid drafts. The failed item remained excluded. A dependent overlap process had exited before queue91251.json existed. After confirming that exit and the absence of an output receipt, repair91262.sh reran the overlap calculation with an explicit wait for 91251 verdicts. The installers pin the recovery scripts. harden91270.py adds bounded TimeoutError handling to new streams and waits for unfinished earlier verdicts in the cumulative replay.

preview91253.py verified all 17 keeps out of 40 blinded reviews against the 507 earlier decisions. At 08:22:17 CET next91259.sh and audit91259.sh queued round 153 after the consolidated round 152. track91256.py verified the expectation of 36 distinct additions (12, 7 and 17) before launch. The round 153 launchers prepared before consolidation are superseded. No pending candidates count toward the stable manifest.

## Round 153 consolidation and matching range

At 08:26:38 CET handoff91287.py superseded the idle next91259.sh and audit91259.sh after verifying both processes, the empty logs and the absence of installed gates. The 15, 11 and 10 new keeps from streams 91260, 91270 and 91280 passed cumulative replays with 524, 539 and 550 earlier decisions preserved. The replacement next91287.sh and audit91287.sh wait on round 152 and include all six installer calls for 72 distinct standard MMLU rows in round 153. verifywait91287.sh checks the staged identities independently. The older 36-row expectation and proposed separate round for 91260–91280 are superseded.

Starting at 91300, pool91300.py reserves earlier standard banks and the expanded 91200–91399 range under the matching lock. eligible91300.py uses the same pool. planstd91306.py retains all previous waves in the cumulative replay. harden91306.py applies the bounded deadline handling and predecessor verdict waits before launching the new stream. The 91290 stream used 20–100 word positions. The 91300 stream uses 14–80 word positions. Neither changes the actual matching or acceptance tests.

## Round 151 staging verification and round 154 intake

On December 20 verify91246stage.py failed because it copied track91055.py, which lacks the deferral for wave 91041 line 161. The active auditstrict91055.sh already invokes trackstrict91055.py with defer91086.json. verify91408stage.py used that same deferral, checked the staged file against its checksum and queried both expected and held IDs. It verified all 19 expected rows without flags and no deferred row. No decision or threshold changed.

For SocialIQA, social91400.py and social91401.py checked earlier retry indices, source votes, source scores and assigned rows. Of 418 remaining train-split candidates, 372 passed the additional context and document checks in seeds91402.py. The 48 selected seed contexts went to Odin without options or keys. rewrite91402.py routes only generation to the rate-limited Odin client and sends solving and editing to both remote Gemmas. This follows the current remote review policy and supersedes the older local Qwen and GLM routing for this pilot only. Of 48 attempts, four failed format or question checks, eight failed solving, 33 failed editing and three passed. process91404.sh checked overlap and assigned all three. audit91407.py checked context similarity and option triple counts. Independent blinded review retained two, holding the third for a polarity giveaway. theme91408.py found no additional matching SocialIQA themes under its query. dry91409.log confirms replay of all 1,954 slots with 1,169 projected assignments and 785 vacancies. These are projected, not published.

Standard streams 91290, 91300 and 91310 yielded 17, 14 and 10 replayed additions. At 08:35:58 CET next91410.sh and audit91410.sh queued round 154 after 153. The expectation is 43 distinct UIDs including two SocialIQA additions. The earlier standard-only next91316.sh is unused.

Round 150 reached 456,255 provisional rows with 44,099 slots remaining. delta91416.py confirmed 13 additions and no losses. Round 152 stopped after 67 registrations because the combined installer omitted wave IDs. resume91421.sh restored only the remaining 28. check91424.py verified all 29 gates and 95 registrations. next91422.sh and next91423.sh supersede the interrupted downstream wrappers for rounds 153 and 154. Registration does not count as publication.

The second SocialIQA pilot used 96 fresh contexts. Three passed both Gemmas and one survived blinded review. dry91419.log projects 1,170 assignments. The revised prompt has not shown a yield improvement over the first pilot.

At 08:49 CET on December 20 round 155 queued 35 distinct additions after round 154. The three standard streams 91320, 91330 and 91340 contributed 15, 8 and 11. The SocialIQA pilot contributed one. next91425.sh uses explicit wave IDs for each installation. The [C answer bank audit](mimir-benchmax-c-hybrid.md#c-answer-bank-audit-december-20) is a separate consumer of pinned snapshots. It does not modify the publication registry.

Round 151 reached 456,274 provisional entries on December 20. delta91446.py confirmed the exact 19 expected MMLU-Pro additions with no losses. The staged 95 entries for 152 passed verify91421stage.log. Round 153 reported combined registration. Round 156 queued the 10 and 16 reviewed MMLU entries from 91350 and 91360 using next91450.sh and audit91450.sh. These pending entries are excluded from the published count.

Round 152 reached 456,369 provisional items on December 20 with all 95 expected additions and no losses. track91421.log and nextbank91483.log verified the delta and the 95 keys. Round 153 staged 72 rows. Round 154 initially failed at the SocialIQA lock redirection because shell noclobber rejected an existing lock file. check91492.py confirmed all six standard gates and 41 exact UIDs. resume91492.sh used append mode for the lock descriptor, retained exclusive flock and installed only two missing SocialIQA rows. next91493.sh and next91494.sh supersede the interrupted wrappers for 155 and 156. Use append mode for shared lock files and exclusive creation for fresh output artifacts.

Round 153 reached 456,441 provisional rows on December 20. track91422.log verified exactly 72 additions and no losses on snapshot 12398faab45edb0a37f60cea28d903405fa1929d008eef48450bff00325695b7. The remaining gap is 43,913. The [answer audit](mimir-benchmax-c-hybrid.md) is versioned separately. Resume scripts for staged rounds 154–156 open the existing manual lock in append mode before flock because shell noclobber rejected truncating redirection. check91492.py checked the 41 previously registered items before the two remaining entries were installed.

**December 20 source audit at 09:57 CET.** existing91528.py recovered ten matching WebInstruct train items. source91529.py checked their original keys and rejected all six field mutations. early91530.log and lex91540.log left one below 0.70 semantic and 0.20 lexical similarity. Hold line 5522 for flattened table formatting and weak distractors. stock91542.py identified 64 additional items by keyword search. Eight fit profiles. Only 5777 and 3401 cleared both thresholds, but a special education case and a Swift quotation exercise were incorrectly mapped to history. Neither should be installed.

social91547.py verified the pinned SocialIQA train records and keys and excluded prior retries and validation contexts. Of 1,678 potential examples, the first 96 yielded 59 dual key approvals, 52 dual blind solves and a single dual editorial pass. Its semantic similarity to another C item was 0.845. For the other 1,582 records, context91556.py and lex91555.py retained 36 at the pilot's conservative 0.32 limits on both context and full stem, also excluding repeated option triples. early91558.log left 28 below 0.80 on both semantic banks. editor91559.data had 25 dual rejections and three split votes. No originals from either batch qualify. This pilot does not establish that the standard context threshold and the additional full-stem threshold have the same meaning.

preflight91560.py checked the cumulative distinct expected additions of 43, 78 and 104 for rounds 154–156 against round 153. refresh91546.py waits for each stable publication, rechecks all old selected rows and new choice keys, rebuilds the provisional bank from saved witnesses and transfers only unchanged review inputs. It does not author answers. Only count a refresh after its verified log entry and matching audit receipt.

Round 154 reached 456,484 provisional rows. track91492.log confirmed exactly 43 expected additions without losses. The remaining gap is 43,870. Of 149 earlier English math parents in scan57700.json, slot 1517 has revised truth 41 versus the older symbolic.jsonl key 46. The revision specifies one puzzle in week one and five more in each subsequent week through week nine. Keep the revision and exclude this source from supplements requiring exact legacy key equality. Faroese translations in waves 91561, 91562 and 91565 produced no fully clear rows. The two dual passes had maximum semantic similarity 0.956 and 0.855 against a limit of 0.85. Of ten Danish and Swedish translations in 91567, Swedish 1529 passed both reviewers, manual review, lexical and semantic checks. dry91569 and proof91569 replayed the English linkage. queue91570.sh waits for verified round 156 before installing and publishing round 157. Do not count the Swedish item until the manifest confirms it.

The prior GLM-5.3-Flash NVFP4 run in ../local-glm/server2.log used a single TP2 instance with no expert parallelism. serve2.sh set BF16 compute, FP8 cache, 16,384 context, 128 sequences, 8,192 batched tokens and 0.95 memory utilization. Model loading took 89.42 GiB per rank. Across 1,007 log intervals with at least 32 running requests the median output rate was 1,964.5 tokens per second and the median running count was 127. This is a mixed workload observation. No matched TP8 or EP8 result is available from that run.

**December 20 GLM replication.** At 10:10 CET verified Adaptive E's explicit hold, suspension receipt and free GPUs. ../local-glm/replica91574.sh launched four independent TP2 servers on adjacent pairs starting with GPU 0, on loopback ports 18920, 18922, 18924 and 18926. Each uses 0.95 memory utilization and separate scratch. All served production requests at 123–127 active requests each and 8,377 combined generation tokens per second at 10:12:43. Leave training held until authorized and all four replicas have drained and exited.

The first 7,484 GLM MMLU requests produced 7,342 parseable drafts. intake91576.py screens 20 batches and records immutable slices via origin91588.py. The earlier Odin-only challenge assertion rejected GLM authorship. fix91579.sh uses challenge91576.py with the correct author, preserving both Gemma reviewers. The first three batches retained 23 of 134 manual reviews and 22 after joint overlap, confirmed by preview91589.log. The first nine batches retained 53 of 3,375 attempted rows before final joint overlap. These are pending, and 19 recovered Odin rows in 91370 are tracked separately. install91577.sh and install91592.sh wait for the round 156 lexical handoff. Rate91595.py reads stable publication counts and sampled review progress. At 10:19 CET the net trailing one, three and six hour rates were 210, 100.3 and 86 per hour. None yet measures the four-replica run.

The four MMLU-Pro streams 91584–91587 use the same local servers and submit separate candidates for the same 1,339 positions. rank91590.py chooses one per open slot using length and option balance before review. Their transport category also includes format and length failures. Inspect server termination counters before attributing these to network errors.

**December 20 review yield and latency.** Round 155 added 35 provisional rows to reach 456,519. refresh91546.py checked the prior identities and answer bindings. Across waves 91380–91399 manual reviewers kept 109/557. The sequential overlap replay retained 107. Waves 91600–91603 kept 11/58 MMLU-Pro and 10 cleared replay. install91626.py pins the one earlier hold at wave 91200 line 4455 even though refitting TF-IDF lowered its lexical score below 0.20. No prior clearance became a hold. These registrations await publication.

Pilot 91620–91623 requested short correct derivations without discussing distractors. Parseable output rose from 2,735/5,356 to 399/640 on a different mix of remaining positions. Manual yield was only 2/13 in wave 91604. Blind key agreement alone missed inconsistent premises, difficulty and arithmetic problems. The next standard waves 91630–91633 use different topics per slot from the earlier round and emphasize subjects with higher manual yield. This is prioritization only.

Round 155 took 666.58 seconds in set_c_publish.py --proof. shadow91625.sh schedules a read-only comparison on round 156 with independent snapshot checks dispatched across 20 workers. Results must match the published UID-to-route mapping and pinned manifest before adopting any speedup. Production remains on the original path.

Continue with the [round 155 review](mimir-benchmax-c-round155.md).
