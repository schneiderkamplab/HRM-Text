---
type: Plan
title: Mimir BenchMax C round 228 review
description: Translation coverage, recovery after restart and independent pronoun reviews.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-21
confidence: high
---

# Mimir BenchMax C round 228 review

This continues the [round 218 review](mimir-benchmax-c-round218.md) under the [Set C plan](mimir-benchmax-c.md). Paths are relative to `logs/analysis/mimir-benchmax-a-v1/set-c`.

## Translation coverage and recovery on 21 December

Packet 200962 kept 11 of 26. The four assembled prompts passed review including an independent second check for 3799. Slot 3789 had a pineapple example above the lexical limit at 0.539. replace200965.py used a separately approved pumpkin example from the unused proposal at 3742, excluding its offending component. Independent review passed. The 16 proposed components peaked at 0.426628 lexical and 0.893324 semantic before the round 228 refresh. Require recheck200968 before installation.

coverage200972.py measured 242 published and eight proposed translations with 1,000 distinct questions. layout200971.json flags 64 earlier prompts with different options or demonstration categories. remap200973.json records the 50 target letters that would change under canonical option ordering. No published text was edited. All eight proposals match production layout. bbhmeter97613.py now counts the separate mixed packets covering 74 decisions, 34 keeps and eight eligible prompts.

Round 228 parallel staging took 475 seconds versus 634 seconds for 227. A host restart interrupted downstream checks after the 08:17:30 CET sample. watch200977.py resumed measurements at 08:40:41, leaving an observation gap. mirror200975.sh rebuilds the temporary interpreter, and recover200976.sh waits for equivalence before rerunning downstream checks on the already screened parquet. The previous partial logs are saved with .interrupted suffixes. The -res.sh helpers reconnect the checks and round 229 queue to the new process IDs. Do not count either batch until membership verification.

At 08:42:49 CET Arbiter listed both Gemma IDs, but both inference endpoints returned 503. Check actual chat completions with ready200980.py. The new host did not retain the private Odin token. launch200980.sh waits for it, uses quota90400.Limited and checks both remote reviewers before review. check200980.py confirmed 128 distinct disambiguation requests, half targeting each antecedent. The meter includes this batch. The queue stops at blinded packets pending manual review. Local GPUs remain unallocated to Set C.

The token returned at 08:43 CET. The initial launch failed before generation because the Odin model listing did not advertise the required context. launch200982.sh retried the empty batch using context_length=0 as in generate200950.py while retaining model identity and output limits. All four workers were writing by 08:44:15.

The 228 reader bank cleared all 16 components for round 229 in recheck200968.log with lexical peak 0.430298 and semantic peak 0.893324. No overlap threshold changed. Batch 200980 returned 128 unique Odin sentences, 111 structurally eligible and 60 retained for dual review (26 A and 34 B). launch200992.sh adds 128 ambiguous examples for the scarce C demonstration category. check200990.py found only 12 unique generation instructions due to a periodic theme index. Use a distinct-instruction assertion for future batches. The first 112 returned sentences were distinct, and the within-batch and prior-packet similarity filters remain active. At 08:45:59 CET 31B served requests while 26B still returned HTTP 503.

Both Arbiter Gemmas served real completions by 08:46:59 CET. Batch 200980 had 38 dual approvals from 60 candidates. Ten passed the additional similarity screen for blind manual review. Batch 200990 yielded 116 structured candidates, 21 screened, two dual approvals, one transport failure and zero passing the last similarity screen. audit200993.py masked both referents and pronouns and found 25 pairs above or equal to 0.35 TF-IDF cosine in 200990 versus zero in 200980. The packet builder excludes any second member of these pairs. The ambiguous pilot used repeated themes and had no net yield. Batch 201000 instead prioritizes first antecedents for the two A demonstrations. check201000.py verifies all 128 requests are distinct before launch.

Round 228 verified the exact four additions at 3648, 3660, 3737 and 3763 for 460,130 provisional members. members200959.log reconciles 452,295 scorer passes, 1,752 approved references and 6,083 holds. The proof took 244.2 s. Stage 229 started 08:52:20 CET. Batches 200980, 200990, 201000 and 201010 returned 512 Odin drafts, 433 structured candidates and 212 dual review decisions including one transport failure. Of 126 approved by both Gemmas, 40 reached manual review, 16 received a keep vote and 15 matched the keyed answer. Exclude 201000072 due to reviewer disagreement. pack201014.py assembled four proposals with eight A demonstrations, four unused C demonstrations from stock200906.json and four B targets. These await full prompt and overlap checks.

## Disambiguation handoff on 21 December

The first full review kept 2667. At 2668 two reviews recognized components. The fresh reviewer in third201014.json held the treadmill target because the surface clue alone gave the answer. Full reviews also held 2670 and 2671. repack201015.py tried three previously unused, independently approved targets. A fresh reviewer kept only 2670. select201016.py replayed the source questions, keys, votes, blinded decisions and component scores. It selected 2667 and 2670 with distinct components, including previously unused GLM demonstrations from 98360. No reuse exception applies.

Round 229 published its staged lexical screen at 09:00:53 CET. pre201016.log confirmed two new slots over 5,199 screened BBH rows with 130 pinned files. recheck201017.log passed all eight components against the refreshed bank at 0.211894 lexical and 0.664444 semantic peaks. handoff201016.sh queues round 230 behind 229, with carry201016.sh and members201016.sh for verification. The additional ambiguous pilot 201020 uses the named-person instruction from 98360 with 128 distinct requests verified by check201020.py and the quota-limited Odin client.

## Translation membership and ambiguity pilots on 21 December

members200969.log verified round 229 with all prior bindings and exactly slots 3742, 3789, 3795 and 3799 added. Of 460,134 provisional members there were 452,299 scorer passes, 1,752 approved references and 6,083 holds. coverage201023.py used only published members in snapshot be8646ac8330. All 250 translation slots are filled with 1,000 different components. layout201023.json retains the 64 earlier format differences for review.

The 08:40:41 to 09:10:41 CET window reported eight publications from earlier translation batches. The translation generation counters in throughput91690/43.md include pre-restart activity because the previous BBH baseline precedes the observation gap. The five post-restart pronoun batches generated 640 drafts and screened 261 for review. In 201020 the two models approved seven of 49 and the similarity check kept five. Manual review retained two. Test joint-action wording in 201030 and additional contextual clues in 201040. pack201045.py excludes previous proposals and the two pending slots.

The joint-action change in 201030 improved dual approvals (16/46 versus 7/49) but manual review retained only one of six compared with two of five for 201020. Reviewers found many examples lacked a meaningful inference. Do not select prompts on automatic agreement alone. Batch 201040 cleared 18 questions for manual review from 67 screened and 43 dual approvals. Batch 201050 requests a mix of 96 first and 32 second antecedents. wait201045.sh waits for the 201040 decisions before proposing fresh four-question prompts.

## Round 231 queue on 21 December

Batch 201040 kept three of 18 in blind review. The only composed row in proposal201045.json was rejected for an explicit giveaway in the target. An omitted display import in pack201045.py interrupted component export. The corrected replay verifies both existing files before export. Batch 201050 kept three of eight and supplied a replacement target at slot 2668. The fresh review passed. For slot 2671, proposal201057.json passed full review but its painter demonstration scored 0.281311 against the 0.25 lexical threshold. pack201059.py replaced that demonstration only. The new prompt passed an independent fresh review. Both prompts have distinct components. The chess target is an unused reviewed question from batch 97830. It was included in a private shadow test and has never been published.

select201064.py selected 2668 and 2671. pre201064.log verified a dry run over 5,201 screened BBH rows with 137 pinned files. recheck201065.log verified all eight components against the round 230 bank, peaking at 0.229858 lexical and 0.673235 semantic. handoff201064.sh, carry201064.sh and members201064.sh queue round 231 after the round 230 receipt and passage checks.

The possessive pilot 201060 produced 120 structured candidates, 47 screened, two dual approvals and zero manual packets. Do not scale this wording. Batch 201070 tests joint responsibility for a discovery.

## SocialIQA recovery on 21 December

Round 230 verified 460,136 provisional members including 2667 and 2670. members201016.log reconciled 452,301 score passes, 1,752 approved references and 6,083 holds. The proof took 235.33 s. Round 231 entered staging at 09:30:43 CET.

The shared-discovery pilot 201070 yielded 20 dual approvals, eight manual candidates and one keep. For SocialIQA, seeds201080.py located 647 unused training contexts with prior dual approval. Successive draws exclude previous seeds and bind each source context by digest. Of 128 drafts in 201080, motives gave 13 of 43 dual approvals, next actions 12 of 42 and feelings zero of 43. The 25 automatic passes all matched available slots. Manual review kept six. The nearest-scene audit held 19, 20 and 23 for coworker absence, fundraiser setup and rematch similarities. Batch 201090 used only motives and next actions, with 44 dual passes and slot matches, 43 cleared for manual, ten kept. Hold 18, 33, 34 and 14 for the repeated spill, camping supplies, mailed dorm belongings or yawning cue.

prepare201088.py pins the reviews, source evidence and assignments. pre201098.log replayed 1,206 then 1,212 SocialIQA rows with 742 slots still vacant. handoff201100.sh queues nine proposed additions behind the verified round 231 gate. carry201100.sh and members201100.sh verify downstream disposition and membership. These are dry runs until a publication receipt appears. Batch 201110 tests less repetitive sentence structures and explicitly excludes the nine proposed slots. socialmeter98115.py includes all three waves. check201117.py reconciled 68 decisions and 16 keeps against report 43.

## Combined SocialIQA publication on 21 December

The nine-row handoff above is superseded. Batch 201110 produced 35 dual approvals and 35 assignments, three blind keeps and two retained after holding the similar game-controller scenario. Batch 201120 produced 41 dual approvals, 36 assignments, 35 cleared for manual, five keeps and three retained. Hold the repeated boxes and injury scenario and the coffee versus whiskey question with weak alternatives. pre201128.log replayed 1,217 rows, including all fourteen additions. swap201132.sh checked the inactive helper identities and replaced the waiting handoff before registration. The round 231 pass was left running. handoff201132.sh now waits for 231, registers all four gates and runs one round 232 pass. carry201132.sh and members201132.sh verify the full set, including all 14 expected bindings. Check their receipts before counting these as published.

The final 135 unused contexts from the 647-seed inventory went to 201140. semantic201143.py accounts for all four queued batches. recheck201130.sh separately refreshes the 193 previously eligible MMLU candidates against the new round 231 bank. It makes no changes to published bindings or release thresholds.

## Round 232 expansion and projection checks on 21 December

The 14-row queue is superseded. Batch 201140 returned 41 dual approvals from 135 attempts. Forty cleared for manual, three were kept and two survived final review. Hold 14 because leading a friend to the hallway does not establish staying beside her. Across 647 source contexts the five waves had 186 dual approvals, 178 manual reviews, 27 keeps and 16 distinct shortlisted additions. pre201148.log verified 1,219 SocialIQA records and 735 still open. swap201155.sh replaced only inactive waiting helpers. handoff201155.sh now queues 16 rows together for 232. No increase in published counts should be inferred before receipt201155.log and members201155.log.

compare201152.py compared parallel and sequential results for all 3,896 BBH arithmetic, 876 AGIEval and 1,115 QASC projection records in order. The initial expected count of 1,114 was the downstream count after source_slots.py omits one UID beginning 9d66c01a. check201153.py now checks the full projection size. The QASC worker reported a two-element tuple containing the rows and original assignment call. It used 70.30 s versus 119.84 s for sequential replay. stage201153.py replays arc228.assign with publication enabled at the original call site and checks identity against the read-only assignment. The new handoff uses this version only after dependency and replay verification. Live timing is pending.

The initial MMLU refresh stopped because semantic-full/latest still referenced the preceding completed pass while the new reader bank was available. subset201133.py instead validates the screened parquet digest against the immutable reader bank and the earlier candidate pins. audit201134.json cleared 193 of 193. rehearse201154.py obtained 0.200519 with both incumbents and 0.198988 with the proposed replacement. No supersession has been authorized.

## Throughput checks on 21 December

Receipt, membership and answer carry 201064 agree on 460,138 published through round 231 with 452,303 score passes, 1,752 reviewed references and 6,083 holds. The five SocialIQA dry runs in handoff201155.log replayed 1,219 assigned slots, leaving 735. A dry run is excluded from throughput.

The strict unused-attempt search in stock201160.py found zero. stock201162.py instead excludes live and successful rewrites and the preceding seed banks. It permits previously unsuccessful inspiration and shorter source contexts, with unchanged draft and publication checks. Of 1,314 contexts, 470 cleared overlap and 187 received both editor approvals. generate201170.py sampled 128 for Odin. The proposed unique option word echo filter is unsuitable. echo201179.py would discard seven of the sixteen shortlisted items across 201080 through 201140.

Odin wave 201170 yielded 44 dual approvals, 43 slot assignments and 42 blind reviews. All seven manual keeps matched the key. After checking nearest contexts in theme201177.log, retain six in keep201178.json. Hold item 10 because only the correct option mentions the boss and the alternatives give little competition. The six remain proposals pending publication verification.

## Source expansion and prompt mix on 21 December

The final 59 contexts from the 187 approved in wave 201163 produced 17 automatic approvals and 16 blind reviews. Both manual keeps matched the key. Hold item 5 because it closely repeats an existing scene involving taking over heavy lifting. pre201188.log replays the remaining telescope item for 1,226 SocialIQA assignments with 728 vacant. This is a dry run.

stock201190.py revisits the first 6,000 train sources. Of 4,500 candidate contexts, 2,415 passed overlap, 1,036 received fresh dual approvals and 933 also had dual original approvals recorded in social2259.data. Wave 201200 draws 192 from this intersection. The next 192 in 201210 exclude the preceding sample. Both waves require independent reviews of the new draft regardless of the seed votes.

Across seven batches 201080 through 201180, motive prompts produced 16 shortlisted from 397 drafts and 106 blind reviews. Response prompts produced seven shortlisted from 394 drafts and 130 blind reviews. These counts use short files and include pending publication. Wave 201210 tests two motives for each response and varies the narrative structure. The comparison is observational and changes both mix and wording.

## Stage timing and first source replay on 21 December

The first live stage201153.py pass ran from 09:52:52 to 09:59:52 CET. Internal parallel work took 416.42 seconds, with 420 seconds wall time versus 477–480 previously. This comparison covers staging only. combined201155.log shows adoption of the staged screen at 09:59:57.

Wave 201200 had 24 dual approvals in 192 attempts, all assigned and blind reviewed, with four matching manual keeps. Hold 23 because setting a table for a leisurely breakfast contradicts the departure clue. pre201208.log replayed 1,229 assignments after adding the other three. The new source cohort had fewer dual approvals than 201170. Wave 201230 tests drafting plausible options before adding the distinguishing clue, keeping both solve and editorial checks.

## Concurrent overlap review on 21 December

The immutable reader bank for 2ba1ddf9118e was published after encoding while the main search held its write lock. replay201221.sh used readbank53218.reader with a shared screen lock to compare 21 approved drafts from the second 192 attempts. The replay and normal semantic201213.py output both have SHA256 415b6519d41c3c6f1d9e082f5621afc002f33ad715e379c92127907cef093d2d. verify201226.py confirmed the same lexical audit and byte-identical blind packets before admitting the early reviews. All five manual keeps agreed with the key. Hold 6 for another borrowed hedge trimmer and 14 for another gym membership cancellation due to money pressure. pre201218.log confirms three additions in dry run. wave201240.py uses the validated reader method for the next screening job. It still requires a matching snapshot and retains all downstream publication checks.

## Round 232 and next publication queue on 21 December

combined201155.log reports 460,154 provisional rows and 1,698 proof jobs completed at 10:08:58 CET. The membership difference had exactly 3,713 additions over the frozen baseline. The 16 new SocialIQA rows all survived. The publication proof took 246.81 seconds, including the 228.55-second QASC verification running concurrently with other jobs.

Wave 201230 had 23 dual approvals in 128 drafts and two final proposals, holding 9 for another sleepover scare and 8 for another forty-minute pickup. Wave 201240 yielded 27 dual approvals in 192 drafts and four proposals. Hold 7 because Cameron has already cut expenses and 23 for weak alternatives. combine201220.py combines 19 proposals across six waves through 201240. swap201220.sh replaced only sleeping waiters. Independent dry runs run concurrently, followed by serial installation under the manual lock. Wave 201250 had 28 automatic approvals from the final 229 contexts and two more proposals. Hold 14 for repeated presentation and clock cues. pre201258.log replayed 1,240 SocialIQA assignments with 714 unfilled.

repair201260.py restored line breaks in 66 format failures from the five batches covering all 933 sources. Both models solved and edited the resulting drafts again. Nine passed. The meter separates repairs from new generation. The audit requires unchanged word sequences, exact restored fields and original failed-attempt provenance.

## Throughput window ending 10:10:41 CET on 21 December

The 232 membership check verified 460,138 to 460,154 with exactly 16 expected additions. Final answer carry has 452,319 score passes, 1,752 reviewed references and 6,083 held. throughput91690/45.md measured 18 net additions in 30 minutes from earlier batches, 1,120 new drafts, 998 parsed, 918 solved by both reviewers and 184 dual editor approvals. The overlapping blind review cohorts gave 34 keeps from 219 decisions. All nine additional line-break repairs later failed manual review, so do not prioritize more of that repair pass. Round 233 has 19 additions queued and wave 201250 separately has two dry-run additions.

stock201270.py selected 415 further original dual-approved contexts outside prior source banks. Of 195 passing overlap, 186 also passed fresh reviews. The initial socialgen201280.sh referenced the wrong upstream process and exited before drafting. run201280.sh waited for pipeline201270.sh and started generation with all 186 eligible sources. follow201280.sh waits for generation before the normal screening pass.

## Round 234 handoff and ARC Easy pilot on 21 December

The 186 SocialIQA attempts produced 22 dual approvals, 21 independent manual decisions and six matching keeps. Hold 8 for another late evening helping a new coworker and 18 for an immediately apparent dishes cue similar to the exhausted sister context. pre201288.log verified four additions after the two in pre201258.log. launch201290.sh queued those six after the 19 in handoff201220.sh. These are dry runs until publication and membership checks.

In round 232, 153 open DFM ARC Easy rows had four choices, with 111 in the 30–49 token range. The 201300 short-prompt pilot uses Odin through the shared quota and the original format floor of 39 tokens. Odin lists its model without the vLLM context metadata required by the old local adapter. The initial request stopped at discovery. retry201300.sh uses the same zero context metadata requirement as the existing remote adapter while checking model identity and complete responses. The 128 attempts produced 122 format passes, all 42–54 tokens. Of 29 overlap passes, 25 passed both independent solves and initial reviews. Five survived the adversarial reading of the proposed key. Wave 201310 uses new topics with explicit conditions and a comparison, and reserves the preceding assigned slots.

## Short ARC audit and cached comparison on 21 December

The first 128-question ARC wave yielded three assignments after five successful challenges, with no blind keeps. The second 128-question wave had 125 format passes, 40 overlap passes, 36 initial approvals, 12 challenge passes, five assigned candidates and three blind keeps. Hold 201310097 because the sunrise bearing is season and latitude dependent. preflight201317.log replayed the other two, covering beaver tail signaling and ceramic heat conduction. The original three-item dry run in preflight201316.log is superseded. No published item is removed by these proposals.

cached96982.py rejected the restarted model mirror. diagnose201314.py isolated the difference to an absent checksums text file. arcindex201315.json is derived from the SHA256-pinned old index by removing only that entry. All weights, tokenizer, configuration, encoder, vector and thread checks are retained. check201315.log confirms that the cached comparison reproduced all assignment links and blind packets from the full 201300 pass. The 201310 matching ran uncached. Its final replay used the validated cache.

neighbors201318.log checked both proposed ARC replacements on snapshot 504eb62a2ce0. Neither was the closest internal neighbor of any row at cosine 0.90 or above. swap201318.sh replaced only sleeping round 234 waiters with handoff201318.sh, carry201318.sh and members201318.sh. This supersedes the six-item round 234 queue by retaining all six SocialIQA proposals and adding the two ARC holds cleared by gate201317. The total is still pending final publication. Wave 201320 rotates the science goals and requires explicit conditions. Its matcher reserves both earlier waves' assigned slots.

## Round 233 and ARC rematching on 21 December

The 233 proof and membership checks confirmed 460,173 provisional rows at snapshot 504eb62a2ce0, including exactly the 19 queued additions. The third short ARC trial 201320 produced 119 format passes, 36 initial overlap passes, 33 initial approvals, 12 challenge passes, seven assignments and two blind keeps. Hold 201320103 because the rationale assumes horizontal thrust and drag during soaring. The longer trial 201330 yielded 95 format passes, 55 overlap passes, 53 initial approvals, 22 challenge passes, eight assignments and zero blind keeps. Counts through challenge approval were misleading because several distractors simply contradicted the stated observations.

Supersede preflight201340.log. The first proposed speaker replacement would remove a closest neighbor at 0.90688 cosine for another existing candidate. neighbors201343.py deliberately failed on that dependency. rematch201344.py found three unused alternatives with the same letter, length tolerance and no internal match at 0.90 or higher. preflight201344.log verified the unchanged speaker question at target 3399, row 68639. swap201345.sh replaced only sleeping waiters with round 234 for six SocialIQA and three ARC additions, superseding the eight-item queue. Wave 201350 tests the existing 30–42 token ARC renderer.

The QASC comparison in test201341.sh produced byte-identical verified mappings over 1,114 rows in 79.68 seconds with the reference cache versus 161.41 seconds without. shadow201342.py independently reproduced the mapping in a dedicated spawned worker. round201345.sh uses proof201342.py only after the previous checks and pins201342.py pass. Its dedicated worker makes fresh copies of unchanged reference inputs, verifies their hashes again and never processes unrelated jobs. The original implementation remains the fallback if pins fail. These are component timings, with end-to-end impact pending.

## Throughput trial on 21 December

The short ARC template 201350 produced 61 parsed drafts from 128 attempts. Nine survived the initial screen and none passed the adversarial review. Further runs of this template stopped. The fresh SocialIQA source search 201360 returned 117 contexts, 38 after overlap screening and 20 after source review. Both drafts reaching blind review in 201376 failed on weak distractors.

The parallel SocialIQA trial 201380 and 201390 uses 392 and 203 disjoint contexts respectively. These contexts passed both source reviews but the previous draft had split editor votes. Odin writes a new scene, with no inheritance of earlier draft approvals. The two workers use 24 and 16 concurrent jobs under the existing shared quota. Both Gemmas must solve and approve each new draft before slot assignment, overlap checks and blind review. The later assignment waits for the earlier screen to prevent conflicts. Count these as new attempts on existing sources, never as new source inventory.

Round 234 completed its publication proof at 10:49:03 CET with 460,182 provisional rows, nine more than round 233. The isolated QASC check took 140.82 seconds but total proof time was 252.88 seconds, so the component speedup did not translate into a faster complete proof. The 201380 and 201390 batches together cleared 40 of 595 drafts with both editors. Blind reviewers kept nine, of which eight passed the subsequent theme review. The borrowed-van reciprocity scenario repeated an earlier premise. The 201400 trial contributed one more. The motive-first prompt in 201420 cleared 21 of 87 with both editors, matched 11 and yielded four blind keeps. These trials use different source pools. The 13 candidates passed dry runs and handoff201430.sh queues them for round 235. Later assignment passes reserve prior pending matches to avoid slot collisions. This can temporarily block otherwise eligible candidates until rejected assignments are released.

## Reusing vacant slots and matching lengths

The 201440 cohort initially assigned 14 of 54 semantic survivors. The 201450 rematch kept those assignments and reserved only the actual 13 pending additions from the previous four cohorts. It found 29 more assignments and 28 more blind-review candidates. Three of the latter survived blind review. The portal for replay is join201456.py with review201453.json and the original source receipts. Five items from both packets together passed the additional theme check. The packed-lunch and radio-volume items were held back.

Most remaining SocialIQA slots had 50–59 tokens. Trial 201460 shortened scenes, questions and options. All 29 semantic survivors found slots, 28 passed the automated checks, and four passed blind review. The later 201510 trial required an interpersonal inference. Its 87 drafts yielded 84 dual solves, 80 dual edits and 18 dual approvals. The reviewer order in order201521.py is Gemma 4 31B followed by 26B-A4B on Arbiter. Of the 80 edit pairs, 41 were accepted by the 31B alone and 21 were rejected by both. Retain both independent reviews. Only one of the fourteen items reaching blind review was kept.

The local half-hour report now compares remaining provisional slots with three-, four- and six-week publication targets. socialmeter98115.py counts only incremental assignments and reviews for the rematch. The 234 membership check verified nine exact additions and zero losses. The separate answer carry recorded 452,347 score passes, 1,752 reviewed references and 6,083 holds.

## Continuous refill on 21 December

The first dedicated refill worker feed201552.py started at 11:02 CET. It uses two concurrent generation batches, 19 jobs each for new batches, under the shared quota90400.py limits. It selects previously approved Set C source contexts, excluding indices already successful in the tracked generation runs and reserving the active indices. The worker prioritizes less-used contexts. These are fresh drafts with independently repeated dual solves and edits. The first automatic refills were 202000 and 202010, each with 148 sources. Monitor feed201552.tags, feed201552.log, run logs and done receipts. A seven-batch limit on pending automatic screens bounds the backlog. Do not start a duplicate worker when unfinished tags exist. The stop201552 marker stops replenishment and lets active generator processes finish.

screen201553.py serializes slot assignment after packet201546.json. It checks earlier reservations and releases discarded slots after a keep file is present. It writes three blind shards for independent review and never approves or installs its own output. The stop201553 marker ends screening after the current pass. scaffold201554.py and pre201555.sh prepare the frozen gate after manual review and theme checks. SocialIQA meter inputs now include feed201552.tags. arbiter201551.py records the remote Gemma counters every 15 seconds, linked to the active watch200977 process. The half-hour report shows counter differences across valid sample pairs only and includes other Arbiter clients.

## Grouped registration and review coverage

Receipt 201430 verified round 235 with 460,195 provisional rows, all 13 additions and no removals. The answer carry gave 452,360 score passes, 1,752 reviewed references and 6,083 holds. Report 47 measured 22 net additions in 30 minutes. The 236 handoff began staging its own 13 candidates at 11:14:29 CET.

The first seven refill batches 202000 through 202060 generated 1,036 drafts. Of those, 150 passed both editors and 138 reached blind review. The final theme checks retained 20. The next publication handoff 201560 waits for verified round 236 and queues these 20 plus two from 201530. No additions count as published until the new membership receipt. join201556.py combines independent solved and manual files through 202100, checks key agreement and produces theme logs. Review those logs before issuing keep files. The join worker never grants publication approval.

Registering six earlier batches one by one took about 136 seconds under the write lock. batch201557.py checks the exact register template, each gate and its pinned assets, cumulative membership at every step and one full replay. A four-batch rehearsal took 24.78 seconds after lock acquisition. compare201558.py independently reproduced both file hashes. The 237 handoff is the first planned live use. Full semantic and publication proof checks still follow. The grouped replay assumes the 201518 ledger as the immediate predecessor, so update that anchor and the tag list for subsequent rounds.

## Repeat checks and reserved batches

On 21 December, repeats201570.py tested MiniLM similarity of scenes after replacing personal names. Across 755 prior blind decisions, a 0.72 cutoff would have flagged 49, including two manual keeps. Only 14 flagged examples had review comments matching the repetition keyword heuristic. These comments are an imperfect proxy. neighbors201571.py now highlights close pairs at that score for inspection only. It also compares items within the same packet. The near pair 202100/15 and 202030/9 concerned a patient and a worker staying past the end of a shift. The newer draft was held after inspection.

Through batch 202100, the first eleven completed refill batches had 1,569 generation attempts, 209 dual-editor approvals, 191 manual reviews, 36 manual keeps, and 26 selected after theme checks. These are preflight counts. Twenty were included in the pending round 237 and six await the subsequent handoff. join201572.py extends the independent review join through 202300. For round 238 the prepared combine201575.py and batch201574.py start from the 202068 ledger of 1,292 rows. No publication is implied by a dry run.

## Continuous review timing on 21 December

For batches 202000 through 202140, 2,161 drafts produced 297 dual editor passes and 271 blind reviews. Of 54 blind keeps matching the answer key, 39 survived final review. These are candidates awaiting publication. The median time between the generator completion receipt and the blind packet was 51 seconds across those 15 batches. For 202010 through 202130 the median packet to merged verdict time was 30 seconds, with a further median 14 seconds to the final decision. Three reviewers kept up with the incoming packets in this window. Extend the merge worker alongside reviewer assignments (join201580.py covers 202310 through 202500), and count publication only after the combined proof and membership checks.

## Round 236 and grouped registration

On 21 December, members201490.log verified 460,208 provisional rows, including all 460,195 previous rows and 13 additions. The final passage and chunk checks finished. After the parent hold, 452,373 rows passed scoring, 1,752 had reviewed candidate references and 6,083 remained on hold. Publication alone does not establish verified answer coverage.

Round 237 used batch201557.py to register 22 additions from eight packets. Its grouped verification took 27.76 seconds before installation, followed by the normal full staging and publication checks. This timing covers registration only. Through packet 202200, the six writing prompts produced 6 to 11 final keeps each across 402 to 592 attempts per prompt. Seed choice and batch size varied, so these small counts do not justify removing any prompt yet.

## SocialIQA reserve

reserve201588.py verified 366 further distinct train contexts from 200770 and 200800. Prior drafts failed, but the seeds have two independent source approvals and matching context hashes. No selected seed had a passing draft in the audited history. The answer positions are 131 A, 129 B and 106 C. handover201590.py waits for feed201552.py to have no outstanding batches and fewer than 20 eligible contexts in its selected pool. It then retires that controller and starts feed201589.py with the pinned reserve, the same exclusive lock, shared quota and tag sequence. Logs after the switch go to handover201590.log. The switch is pending. These contexts are inputs for new scenarios, with no credit toward coverage until the normal checks finish.

## Batch sizing for round 239

Parallel staging took 429.2 seconds in round 236 and 428.5 seconds in round 237. Grouping registration reduced the work before staging. To spread the remaining cost over more rows, fill201591.py collects consecutive completed review packets starting at 202180. It calls queue201586.py when the total first reaches at least 75 dry-run additions or when round 238 reports proof gate1692. The queue checks all intermediate ledger counts. Actual installation still requires the preceding proof, membership receipt and final overlap audit. The 75-row trigger is a trial setting.

## Repeat screening trial

On 21 December, options201597.py tested TF-IDF word unigrams and bigrams on questions and sorted options separately, removing generated names. Equal weighting at cosine 0.30 flagged 22 of 396 blind reviews from 202080 through 202320, with no final keeps among the 22. In the same window the earlier scene-only embedding threshold of 0.72 flagged 42 including two final keeps. The lexical threshold was selected on this sample and requires prospective evaluation. rank201598.py records advisory matches against prior packets and earlier candidates within the same batch. The first two batches 202330 and 202340 were already generated when the worker started. Count prospective results from 202350 onward and intersect flags with actual blind packet IDs. No candidate is automatically excluded by this trial.

## Round 237 and Faroese math recovery

On 21 December, members201560.log verified 460,230 provisional placements, 22 additions without losses. After the parent hold, 452,395 rows passed scoring, 1,752 had reviewed candidate references and 6,083 remained on hold. gaps201601-237.csv reconciles 446 task and mode combinations with 185 incomplete and 40,124 positions remaining. EuroEval accounts for 19,296 and the two MMLU inventories for 13,523.

missing201602.py found 223 unused Faroese slots in the historical slots1869 inventory with published English parents. Two discount translations in 201603 had split votes. Both revisions in 201604 passed Divvun, exact arithmetic and both Gemma editors. Independent assistant review kept 1269 and rejected 1548 for stiffness and realism. No teacher answer was generated. register201605.py failed because later Nordic modules require snapshot and clear arguments for verified. The read-only register201606.py checks those modules’ approved projections for slot conflicts and retains verified for older modules. dry201606.log confirmed one addition across 5,124 math-local rows. This is a preflight only. The Faroese item still requires publication and parent retention checks, and is outside the SocialIQA batches.

## Ticket-discount placement

On 21 December, nord201607.py and register201607.py preflighted the translation using the current parent-aware verifier. The initial full prompt comparison included shared instructions. Following the [Nordic symbolic intake procedure](mimir-benchmax-c-round133.md), cross201610.py found a maximum lexical score of 0.37343 on question text. The semantic maxima in overlap201608.log were 0.74732 on held-out data and 0.80557 internally even with the parent included. The thresholds remain 0.40 and 0.85. next201619.py watches for round 240 scheduling and builds round 241 with the ticket question added to the SocialIQA batch. The membership check requires the English parent in both rounds. test201620.py exercised the batch construction in memory. The row is pending until publication and verification.

## Overlapping candidate preparation on 21 December

Round 238 verified 460,259 placements, up 29 with no prior losses (members201575.log). The answer carry recorded 452,424 scoring passes, 1,752 reviewed references and 6,083 holds. During the next index rebuild, batch 202700 took 143 seconds from screening to blind packet. Its embeddings finished at 12:23:39 CET, before the refreshed reader bank became available around 12:25:21. The seven outstanding batches filled the generation queue.

After draining through 202760, feed201630.py superseded the seven-batch limit with twelve and included the pinned reserve from feed201589.py. It retains two concurrent batches, the common Odin quota and feed201552.tags. screen201625.py took over the same exclusive lock from screen201553.py after 202700. It prepares the next batch during the current overlap pass. Screening, slot reservation and packet release remain ordered. test201625.py compared generated scripts for 202620, 202650 and 202670 with the original controller after separating the freeze invocation. All eight outputs per batch matched. Advisory workers rank201598b.py, rank201623b.py and neighbors201571b.py follow the replacement process.

pipeline201627.sh began checking 4,500 additional distinct SocialIQA train contexts beyond the first 6,000. This is a separate audit pool. The existing registration path still restricts seeds to the original 6,000.

## Parallel replay and generation trial on 21 December

The final sentence of the previous section about the 6,000 source limit is superseded. Only the 201530 template uses that upper bound. The 201540 template and gate200808.py already support indices at or above 6,000. Of 4,500 new train contexts, 2,590 passed cross and near screening, 1,279 had dual acceptance in social201628.data, and 1,196 retained dual acceptance in social201629.data as well. These are repeat votes from the same two reviewers. pool201631.py checks source identity and removes prior context groups. reserve201631.json supplies only those contexts. Fresh draft votes and blind checks still apply.

Round 239 added 60 placements to 460,319 with no missing or unexpected identities (members201585.log, receipt201585.log). carry201585.log closed with 452,484 score passes, 1,752 reviewed references and 6,083 holds. The 28 additions in handoff201594.sh are separate pending work.

With a 256 CPU ceiling, parallel201637.py divides historical SocialIQA gate replay among ten isolated processes with one compute thread each. The parent applies each projection in the original order and checks the ledger. bench201637.log matched all 1,409 entries of combined202738.json in 14.8 seconds. Live preflight for 202770, 202790 and 202800 took 12 to 14 seconds per batch. Use pre201641.sh and scaffold201641.py. Direct isolated Python missed the new import, so the wrapper uses direct57342.py. The new scaffold handles an empty batch with no embedding file. next201642.py prepares the post-241 publication using the retained Nordic addition once, tested with test201642.py.

feed201633.py switched generation to three batches of 96 at 13 concurrent jobs each. After it drained, feed201640.py began at 12:34:30 CET with the same concurrency. quota201640.py trials 144 shared requests per rolling minute, retaining the 40 active and 310,000 reserved-token limits. The earlier 120 request cap returns for 30 minutes on failed HTTP status, below 52 remaining requests or below 120,000 remaining tokens. The existing low-headroom pause remains. Creating odin-quota/conservative201640 forces 120. The first 288 completions took about 127 seconds with no HTTP failures. This measures Odin responses only.

Faroese math drafts 201647 through 201649 yielded no additions. Slot 1928 cleared both automated reviews after revision. The independent manual check held the fixed daily bird losses as unrealistic. Split votes on 247 and 942 remain excluded.

Continue with the [round 240 review](mimir-benchmax-c-round240.md).
