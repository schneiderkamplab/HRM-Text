---
type: Plan
title: Mimir BenchMax C round 240 review
description: Danish citizenship, Nordic math and parallel review throughput.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-21
confidence: high
---

# Mimir BenchMax C round 240 review

This continues the [round 228 review](mimir-benchmax-c-round228.md) under the [Set C plan](mimir-benchmax-c.md). Paths are relative to `logs/analysis/mimir-benchmax-a-v1/set-c`.

## Danish citizenship resampling on 21 December

dan201650.sh uses one question request per eligible page from the pinned official guide. dan201651.py routes five workers through the same quota201640.py ledger as SocialIQA. The Odin models endpoint returns the model ID without max_model_len. An initial 8192 check failed before any generation. The adapter now checks the exact model ID and bounds excerpts locally at 3,600 characters. It retains the required literal quotation, answer-in-quote and distractor checks. dan201652.py uses snapshot 5d0235eb237c with 379 published citizenship rows and 161 eligible civic-guide destinations. The two Gemma checks and slot matching precede independent blind review and source verification. No admission follows from generation alone.

Starting with interval 50, dan_meter94149.py also counts the new pilot. socialmeter98115.py records the additional 4,500 sources, repeat reviews separately from original reviews, final scene decisions from 202510 onward and the 201647–201649 Faroese trials. These are stage counts across overlapping batches.

## Reversible scene screening on 21 December

In 56 consecutive SocialIQA batches 202350–202900, rankcheck201599.py flagged 37 of 557 blind questions at 0.30 mean similarity across name-normalized stems and sorted options. Six survived blind review and none passed the final comparison. Restricting to matches from earlier batches would have deferred 35 of 557 (6.3%) with no loss in that sample. This is retrospective evidence. styles201658.py found that prompt styles changed rank across periods, so the rotation continues.

From batch 202940, screen201660.py uses defer201659.py to move those prior-batch matches into deferred-{batch}.json before splitting the review packet. Same-batch flags remain advisory. Missing scores leave the packet intact. Creating disable201659 suspends future deferrals. The first deferral matched a haunted house and cave trip with the same social inference and three equivalent options. Seven other questions reached the blind packet. The publication wrapper is pre201662.sh with scaffold201662.py. The new meter field counts deferred items separately.

For Danish citizenship, audit201663.py independently extracted the PDF text and checked all 68 parseable quotations among the first 94 jobs. All could fit at least one slot by length and number of options before label assignment. subjects201655.py ranks lexical matches and checks possible reversals of subject and answer locally. test201664.log recovered all 12 previously published questions in the comparison. post201665.sh waits for the pilot and verifies coverage of all linked rows before separate blind checks.

### Danish question matching and round 240, 21 December 2026

The pilot produced 166 exact source quotations from 238 page requests and 109 candidates after local filtering. The first lexical pass through cross65085.py included the repeated Danish answer instructions and advanced zero. Keep those logs as a failed diagnostic. The corrected cross201673.py follows cross94142.py and compares the question field. The independent semantic pass, full prompt checks, lexical threshold 0.40 and semantic threshold 0.85 are unchanged. Of 91 eligible questions, 16 failed solving, 25 failed editorial review, one had a transport failure and 49 passed both Gemmas. All 49 matched separate slots. dan201679.sh and post201678.sh verified the three blind packets and PDF coverage. These are review candidates only.

Round 240 verified 460,347 rows with 3,906 additions against the frozen baseline. The additional CPU allowance is 256. Three concurrent Odin batches share a single quota. The last ten minutes at 12:55 CET returned 1,322 HTTP 200 responses with no rate errors. The last hour added 117 published rows. These windows measure different stages and include work from earlier batches.

At 12:58 CET, rehearse201680.py verified equal results for 85 past SocialIQA gates. Serial replay took 28.71 seconds, 16 workers 5.80 and 32 workers 4.92. From 203090 onwards pre201683.sh uses scaffold201683.py with parallel201682.py, keeping the exclusive ledger lock and limiting each subprocess to one compute thread. The first end-to-end dry run passed in approximately ten seconds. These timings apply to replay only. The main publication still includes full overlap checks. Exclude shard 2 of 203070 because its reviewer reported misaligned reasons. Its keys 3, 7, 10 and 13 are absent from the retained set.

Nine of the 49 linked citizenship rows passed blind review. Two possible repeats were held. The seven others passed prep201677.py and register201677.py in dry mode. They require a separate installation and membership check before being counted as published.

### Supplement handoffs and Nordic coverage, 21 December 2026

Round 240 has 40,007 gaps across 185 task and mode combinations, including 19,296 EuroEval slots. The full breakdown is gaps201601-240.csv. The aggregate for Danish idioms is 276 previously approved, 273 published, three held, and 531 original records lacking authenticity clearance. audit201716.py found no unassigned previously approved UID outside the snapshot.

Round 243 uses next201685.py and danpatch201684.py. test201685.py rehearsed the additional seven Danish records after round 242. The meter now reads dan201674.data and the 201675 and 201677 decisions, preserving the original generation counts. Round 244 uses watch201714.py and nordpatch201713.py. test201712.py and test201715.py rehearsed both paths. Each handoff checks cumulative UIDs and exact differences. The detached starters wait on the preceding handoffs. Supplements only count after manifest verification.

For Nordic math, use the symbolic.jsonl group to join families, as in sparse201696.py and zero201698.py. The smaller slots1869 inventory alone undercounts existing families, and row numbers alone exceed the original index range. All 5,366 Nordic snapshot records resolved by group. Of 226 inventory opportunities after setting aside 1269, 22 Faroese slots cover three families absent from the Faroese snapshot. Slot 288 failed both lexical and semantic overlap against other Faroese rows despite dual and manual approval. Preserve this hold. Slot 851 passed both Gemmas, blind arithmetic review and test201705.sh with lexical peak 0.2912 and semantic peaks 0.8345 and 0.8274. The dry run of register201702.py passed for this one row.

At 13:10:41 CET report 51 counted 28 publications in the preceding 30 minutes. Rolling rates were 117, 64.3 and 41.3 per hour over one, three and six hours. The SocialIQA pipeline completed 3,599 attempts, 528 dual editorial passes, 482 semantic and slot passes and 358 manual decisions, with 66 initial keeps and 50 final scene keeps. The source checks additionally cleared seven citizenship questions and one Faroese translation. The stages are separate rolling counters, not a single cohort. window201719.py measured 3,924 successful Odin requests over the exact window. The SocialIQA meter now includes the four Nordic translation batches 201686, 201687, 201697 and 201699. Use the batch receipts to distinguish the two model votes from the independent manual solves.

Round 242 queued 39 SocialIQA additions at 13:11:47 CET through tag 203258. The next controller verified its 1,479-entry ledger and waits for further reviewed rows.

## Round 241 and revised English parents on 21 December

The receipt and membership checks verified 460,379 rows, 32 more than round 240. This includes the Faroese ticket-discount problem and 31 SocialIQA additions. The answer carry audit counts 452,544 score passes, 1,752 candidates and 6,083 holds. A publication count does not establish that all reference answers have passed.

parents201724.py found 207 additional parent and language combinations beyond slots1869. There were 168 Faroese, 14 Danish and 25 Swedish. None matched the old math_ledger.parents UID at that slot. Use the actual published English prompt, answer, group and UID. The group identifies a family and cannot verify parent identity by itself. The parent must still be live when a translation is installed. No new teacher answers were generated.

The first 14 translations gave 13 language passes and dual approvals. Four passed both overlap checks. Manual review retained three. The second ten drafts included an independently reviewed revision to the rejected Danish phrase for adding countable beads. All ten passed dual review, three passed both overlap checks, and all three passed blind review. The six retained questions passed registration dry runs in register201729.py and register201748.py. Each verifies exact arithmetic and the blind answer against the published key. Rounds 245 and 246 must still confirm publication.

The earlier watch201714.py launch is superseded by watch201739.py for round 244. The prior ledger ends at 203258. The next nonempty batch starts at 203278, since 203260 was empty. These two identifiers must be read independently. test201741.py checked that boundary on the live ledger. watch201742.py and watch201756.py follow for 245 and 246. test201738.py and test201757.py checked cumulative membership and one installation per supplement.

### Nordic semantic replay at 13:27 CET

The six dry-run approvals above remain valid. The preliminary count underestimates yield because near58369.py compared each translation against the same question in other languages. rerun201761.sh invokes the [round 133 rule](mimir-benchmax-c-round133.md) in near90486.py. It excludes only other Set C languages with the same slot and group, including the verified English parent. family201762.py confirmed exact equality of all 28 held-out nearest UIDs and similarity scores before and after the replay. Six additional translations passed at unchanged thresholds. There was no exemption for other slots in the same family.

Across forms201725, forms201744 and forms201758, 32 drafts yielded 29 format and language passes, 28 dual editorial passes and 16 distinct blind reviews. Of those, 14 passed manual and arithmetic verification. Eight additional rows passed register201765.py for round 247. watch201773.py follows round 246. test201774.py rehearsed the installation and exact cumulative and incremental membership checks. audit201776.py verified 14 distinct open language slots with 11 published English parents against round 241 and the staged snapshot. There are six Danish, five Swedish and three Faroese rows. socialmeter98115.py tracks these separately and counts publication only on the corresponding successful membership receipt.

### Superseding translation decision, 13:32 CET

The earlier 14-row queue and round 247 rehearsal are superseded. audit201782.py checked the 207 inventory entries against the content review, excluding dan1374 and fao1374. Slot 1435 was later flagged for the survey premise during Swedish review. The Danish translation was withdrawn from the pending batch. The [supplemental content review](mimir-benchmax-c-hybrid.md) holds the English parent for adjudication without changing the existing publication.

Of 13 additional drafts, 12 passed language checks and 11 passed both Gemmas. After overlap checks, a parent hold and reserving a previously seen question for fresh review, seven went to blind review. Six passed. register201790.py combines these with the seven retained from the previous round 247 proposal. test201793.py replayed the cumulative membership checks. watch201792.py replaces watch201773.py. audit201794.py verified 19 distinct slots across the three future publication rounds, with 15 distinct English parents, eight Danish slots, eight Swedish slots and three Faroese slots. They remain pending until membership verification.

### CPU scaling and publication at 13:38 CET

The second replay benchmark (rehearse201799.py) checked identical results for 124 historical gates. Serial replay took 38.04 seconds. Pools of 32, 64 and 96 workers took 5.00, 5.14 and 5.74 seconds respectively. Keep the 32-worker pool for this stage within the 256-CPU allowance. Publication still needs separate end-to-end timing. The three Odin jobs share a rolling quota across 39 generation workers.

The blind review queue now extends through 203900 via join201798.py. Round 248 passed test201808.py and watch201807.py waits for the preceding handoffs. Its rehearsal includes 27 non-SocialIQA additions from prior rounds and checks that the 13-row Nordic supplement is installed only once. Rehearsal counts are excluded from published totals.

Round 242 verified 460,418 published rows with 3,977 additions over baseline. The receipt and membership checks agreed. Window 52 at 13:40:41 CET measured 71 publications from earlier waves and 34 new SocialIQA final scene keeps. All 3,905 Odin calls returned HTTP 200. The preceding window had 3,599 attempts and 50 final scene keeps. Higher generation alone has yet to demonstrate higher sustained yield.

### Faroese review at 13:44 CET

The supplemental content audit for 242 has 452,582 score passes, 1,752 reviewed candidates and 6,084 holds. Forms 201809 and 201816 contain eight distinct source questions and two retries after language flags. Seven attempts passed the language screen, four passed both editors and one cleared both overlap tests. The independently solved oak percentage question at slot 27 passed register201813.py in dry mode. Round 249 is queued via watch201825.py after test201826.py verified a single installation. Its slot still requires a publication receipt. The ferry question remained held at semantic similarity 0.8702 after language repair.

### Source replenishment at 13:47 CET

stock201828.py found only 373 eligible entries across the five existing SocialIQA pools, with at least 13 prior attempts per remaining entry. stock201829.py excluded the previous banks by document group and found 1,012 fresh training contexts. pipeline201829.sh retained 536 under the existing lexical and semantic limits. The two Gemmas accepted 235 in the first round and 221 across both rounds. pool201832.py verified the source, fold, identities and group uniqueness. These are seed contexts only.

switch201834.py drained the old feed through 203800. feed201833.py took over at 203810 with the same quota201640.py ledger. Batches 203810, 203820 and 203830 started with disjoint sets of 96, 96 and 29 seeds covering the entire new reserve. The first 73 requests after the switch returned HTTP 200. The new drain marker is stop201833. Blind review and join201836.py are scheduled through 204100.

### Source replay correction and Swedish review at 13:54 CET

The source inventory audit inventory201837.py found only 73 further unused contexts ending in periods without questions, including very short or unusually long ones. The first 221 attempts on the new bank yielded 25 dual editorial passes. Two survived final scene review. The previous registration template applied the early source range below 6,000 to this new bank. The failed dry run is preserved in failed201859. Use pre201859.sh and scaffold201859.py from 203810 onwards. For stock201829 they enforce the actual train split indices from 6,000 up to the end of stock and verify membership and hashes against reserve201832.json. Both 203818 and 203828 then passed registration dry runs.

The second citizenship batch dan201839.sh covers another topic per page, excludes all prior pilot candidate questions and reserves the seven destinations selected in 201677. Before any reviews started, dan201842.py was configured to repeat the corrected question-only lexical comparison via cross201844.py alongside the full semantic checks. post201850.sh checks PDF coverage and prior subjects including the seven earlier selections.

All five forms201853.py Swedish translations passed both editors. Two were held by overlap screening. Three passed independent blind solves and pre201857.log records three dry-run additions. test201869.py rehearsed round 250 with the correct preceding batch. watch201866.py waits for that handoff.

### Round 243 and Faroese repair at 14:02 CET

The publication proof for round 243 reported 460,447 rows at 1dc7a23e6856, up 29. The separate membership and answer audits run afterwards. Blind review capacity extends through 204300 with join201896.py.

Forms 201871 and 201874 had two overlap passes across eight questions and three retries. Both blind reviews initially rejected their rows. The question at 429 remains excluded for wording and story quality. For 528, plural201879.py used the local Divvun normative generator with the Python 3.12 hfst 3.16.0.1 wheel in temporary scratch. The Python 3.13 environment had no compatible binary wheel. Both spenni and spennir were returned for the bare neuter plural. The generator did not establish the compound. Forms201880 uses hárspenni. A different blind reviewer accepted that revision after the full language, editorial and overlap checks. In the 8,000 held-out symbolic rows there was no matching parent group, no Isabella with 78, and no 78 with the searched hair-clip stems. One held English question shared the number 78 and answer 117. Family resemblance to a standard symbolic exercise remains possible. pre201884.log records one dry-run success. test201894.py checked installation once in round 251 and watch201893.py is queued.

### Round 243 receipt and second Danish pilot

At 14:08 CET the receipt and membership checks confirmed the exact 29 additions from round 243 including seven citizenship rows. The stricter supplemental content inventory lists 452,611 score passes, 1,752 reviewed references and 6,084 holds.

The completed second Danish run had 140 exact source quotations in 238 jobs (the earlier live count of 139 was incomplete), 97 local novelty passes, 72 automated review candidates and 41 matching slots after both Gemmas. All 41 received blind review. Of seven keeps, four were held after final scrutiny. One was a reversal of the definition of progressive tax, one repeated the country of the 1219 campaign, one depended on a current signature threshold and one supplied a job title instead of explaining the teaching role. Three PDF-verified additions passed pre201846.log. test201910.py rehearsed the round 252 membership and installation and watch201906.py waits for that handoff.

### Window 53 and request tail at 14:11 CET

Window 53 ended at 14:10:41 CET. It measured 29 publications from prior work, 34 SocialIQA final scene keeps, three Danish source and theme passes and five Nordic registration passes. Published rates were 100/h over one hour, 84/h over three and 53.5/h over six. All 3,796 completed Odin requests returned HTTP 200.

One open generation request blocked the last record in 204120 and sequential screening reached the 12-batch cap. The three-hour sample of 21,265 completed requests had p99 15.8 s, p99.9 24.14 s and maximum 43.01 s. The open request was excluded from these statistics. timeout201911.py prepared feed201912.py with a 90-second HTTP timeout in place of 420 for new Odin jobs, keeping the shared quota ledger. handover201913.py waits for a verified drain before switching. pre201914.sh includes the revised generator in the source hash pins where applicable.

### Superseding timeout and handoff, 14:16 CET

The 420-second HTTP timeout did not bound elapsed time. The request exceeded eight minutes. recover201915.py verified the other batches had completed and only one record remained in 204120. The worker did not exit after SIGTERM and was stopped with SIGKILL after its PID, age and ledger were rechecked. The old controller and pending handover stopped on their expected assertions. The retry preserved the exact 38-row prefix and completed the last row, which failed editorial review. Three earlier passes remained. The interrupted call has no HTTP receipt and must be excluded from completed-response statistics.

The planned feed201912.py handover above is superseded. quota201916.py retains the shared ledger and adds a 90-second elapsed-time limit around the HTTP call, excluding quota admission. deadline201919.py exercised cancellation and cleanup with an offline shortened deadline. The 12-batch queue cap held all generators while the semantic index changed. switch201921.py waited for the idle controller to exit and activated feed201920.py with a 15-batch cap. Batches 204240, 204250 and 204260 started with the new limits. Use stop201920 for a graceful drain, pre201922.sh for replay and join201896.py through 204300. The first 26 completed calls were HTTP 200.

### Replenishment and third citizenship pass, 14:22 CET

The six pools in feed201920.py had 196 contexts left at 14:17, with 14–24 attempts even on the least tried ones in each pool. reserve201936.py found an older independent pool, clean98102.json. Of 1,145 approved sources, 1,085 had never produced an editorial pass in the audited runs. These are retries of previously attempted train contexts, not unused data. A second dual source audit social201938.py retained 1,021, verified by pool201939.py. switch201943.py drained through 204350. feed201941.py includes the earlier 98103 and 98134 revision history, preserves the 90-second deadline and uses stop201941. Batch 204360 started with 96 distinct verified hashes from reserve201939.json. Use pre201942.sh and scaffold201942.py for replay. Blind reviewers and join201944.py cover 204310 through 204500.

The third citizenship run dan201924.sh rotates the topic again, excludes the two earlier pilots and their ten reserved slots, and directs the author to select a self-contained quote before writing the question. dan201926.py checks for the numbers, capitalized names and a shared substantive word in the quote before further review. post201934.sh checks PDF coverage. These steps do not certify factual entailment or approve any question.

### Round 244 and evidence check, 14:29 CET

receipt201708.log and members201708.log verify 460,475 published rows (+28, including Faroese slot 851). The supplemental audit in audit201797.log counts 452,639 scoring passes, 1,752 reviewed references and 6,084 holds. Round 245 started staging. At 14:29:11 the trailing hour added 96 and three hours added 280. Those rates include delayed publication from earlier generation. Screening packets 204280 through 204350 arrived every 30–31 seconds. Three concurrent Odin batches shared the existing quota, with 1,277 successful requests over ten minutes ending at 14:28:14. Keep slot assignment ordered while the screening queue shrinks.

Of 238 citizenship attempts, 128 yielded drafts, 61 passed the source filter, 47 entered the next review and 21 reached blind review. Four passed blind review. decisions201931.json holds two for repeated facts. The remaining two passed PDF replay and dry201952.py with round 252 projected. test201961.py rehearsed round 253 and watch201959.py watch queues it behind 252. context201947.py recovered two of four missed historical approvals by allowing a longer excerpt or Danish inflection, also admitting 16 other previously filtered items. This diagnostic did not change live gates.

### First replenished reviews and Faroese revision, 14:33 CET

The first reserve201939 replay passed in check204368.log. Through batch 204430, eight SocialIQA rows passed final review and registration rehearsal across these eight batches. The scene check held 204370/2 against 202380/23, both about an elderly neighbor's newspaper. join201966.py covers 204510–204700.

Of seven new Faroese drafts in forms201963.py, slot 55 failed internal overlap and slot 57 failed first manual review on the temporal expression. forms201967.py corrected it to “Fyrstu ferð”. Independent dual review, fresh overlap checks and a different blind reviewer confirmed the revision. prepare201972.log and pre201972.log verify slot 57 and its original key. test201982.py rehearsed round 254 and watch201980.py watch waits for round 253. socialmeter98115.py includes both attempts. These are queued additions pending full publication checks.

### Round 255 and screening, 14:38 CET

The nine Faroese forms201984.py questions yielded seven language passes, five dual approvals, one overlap pass and zero blind approvals. Slot 328 used shipment terminology for a kiln load. The corrected version in forms300004.py received one rejection. bank300005.py stopped on its nonempty approval assertion, so no packet was issued. Of seven different scenarios in forms300001.py, four passed both editors and two passed overlap. Blind review rejected the prize-card question and kept the candle inventory problem. prepare300009.log verified Faroese slot 720 and pre300009.log reports one dry run. test300020.log rehearses the round 255 transition, queued via watch300018.py watch. The two Swedish candidates in forms300023.py are separately counted by socialmeter98115.py. No thresholds changed.

stock300022.py counted 741 contexts without a pass in the refreshed pool at 14:38, including active requests. fill201756.log counted 19 additional SocialIQA rows through 204510 ready for round 246. This excludes the book-club welcome scene in 204470 and the similar lawn and reading questions in 204510. These are preflight counts.

### Round 256 and the next handoff, 14:45 CET

Both Swedish questions failed lexical overlap (packet300025.log). Three original Faroese forms300028.py questions plus the corrected bicycle question from forms300031.py passed both editors and blind review. The reviewer clarified that hvørja is an inflected determiner. prepare300037.log and prepare300039.log independently replay the original keys for 944, 958, 1058 and 1032. pre300040.log verifies the four together. test300050.log rehearsed 256 and watch300048.py watch is queued. A separate eight-question batch in forms300052.py produced three review candidates. Three spelling revisions in forms300055.py produced no additional overlap passes.

Round 245 updated the shared reader index. Screening paused during the change and released the next packet at 14:40:35, 200 seconds after screening started on 204520. The last half-hour report throughput91690/54.md counted 28 publications, 22 SocialIQA final approvals, two Danish source and theme passes and two Nordic dry-run additions. Round 246 queued 27 further SocialIQA approvals through 204580 and three Nordic questions. join300058.py covers reviews from 204710 to 204900.

Round 257 rehearsal test300071.log passed after all three forms300052.py survivors passed independent blind review and pre300061.log verified the keys for slots 1120, 1141 and 1169. watch300069.py watch is queued behind round 256. At 14:45 one reviewer reported a 72-second delay writing a verdict on shared storage. Preserve exclusive verdict files and check for completion before retrying.

### Round 245 publication and new reviews, 14:54 CET

combined201731.log reports 1,865 checks in 358.22 seconds. The 230.66 seconds for gate200242 overlapped other checks. receipt201731.log and members201731.log confirm 460,500 published (+25, 4,059 additions over baseline). Supplemental content review follows the separate passage audit. audit300124.sh extends review201797.py and accepted201797.py over rounds 248–259 after each parenthold99541 receipt. This carries forward the existing hold and verifies stored answers without generating new answers.

Of eight Faroese forms300073.py questions, six passed both editors and three cleared overlap. The music audition item passed blind review and pre300092.log. The sheep and archive questions were held for language. Only the revised archive item from forms300104.py passed both editors, overlap, a different blind reviewer and pre300110.log. Round 258 and 259 watchers are watch300100.py and watch300119.py with argument watch. test300121.py intentionally remains as evidence of a failed fixture that missed intermediate batch 203228. test300123.py used that next consecutive batch and passed with no changes to the controller.

The fourth Danish run dan300077.sh uses the remaining topic rotation per guide page. Its indices were checked against all three previous jobs. It excludes 12 reserved slots, passes earlier questions to Odin to avoid repeated facts and requests self-contained evidence for all names and dates. The original exact-source, overlap, dual review and blind review requirements remain. post300087.sh checks the source evidence before blind review.

### Round 245 answer audit and Nordic rounds 260–261, 15:00 CET

audit201797.log reconciled 452,664 score passes, 1,752 reviewed references and 6,084 holds for round 245. The prior 11 retries are resolved in this supplemental inventory. handoff201751.log confirmed installation for round 246 and staging at 14:54:47. audit300141.sh extends the supplemental verification to rounds 260–270 as their receipts arrive.

Four of eight Faroese questions from forms300125.py passed both editors, overlap, manual review and registration rehearsal (pre300129.log). test300139.py rehearsed round 260. watch300137.py watch queues these slots. The two batches forms300142.py and forms300145.py yielded two verified additions for round 261 via pre300156.log, test300168.py and watch300166.py watch. The first newspaper question in slot 1881 specified reading ten articles instead of checking them for errors. The blind reviewer found two defensible answers. The revision forms300157.py explicitly requires checking the ten for errors. No verdict transfers to the revision.

### Newspaper repair and generation timing, 15:04 CET

The first rewording of the Faroese newspaper question still failed independent review on idiom. forms300182.py uses explicit proofreading throughout. Both automated reviewers and a third blind reviewer accepted that version and independently recovered 1,340. pre300187.log and test300181.log verify the source and round 262 rehearsal. watch300179.py watch queues the revision. join300190.py covers 204910 through 205100.

The fourth Danish rotation returned 98 drafts across 238 requests, 50 admitted by dan300079.py. Screening can wait for the slowest request in a 96-job batch while other batches are running. test300193.py compared local simulations of quota201916.py and the experimental quota300192.py using 39 contenders over 600 seconds. The 99th percentile admission wait fell from 46 to 40 seconds under the 144 cap and from 52 to 45 seconds under the 120 cap. Admission counts stayed at 1,300 and 1,085 respectively. The simulation excludes network and shared storage costs. Keep quota201916.py live because the extra queue writes have no demonstrated throughput gain.

### Fourth citizenship review and gap audit

The 238 jobs in dan300078.data yielded 98 drafts, 50 source and format passes, 38 automated review pairs and 14 matched dual approvals. Three passed blind review. decisions300084.json holds all three after checking prior300204.log. The foreign trade question duplicates the year 1856. The parliamentary debate and early retirement questions invert prior facts. No registration for this batch. reverse300207.py flags reversed answer and subject roles after normalizing Folketinget inflections and also flags shared numeric answers with overlapping content. On the first three packets it flagged ten of 111 questions and none of the 12 approved ones. On the fourth it flagged all three repeats plus one other row. Treat this retrospective test as a review aid only.

gaps201601-245.csv reconstructs the 460,500 published rows from the snapshot indices. Of 446 task and mode combinations, 185 still have gaps. EuroEval accounts for 19,296 missing rows and the two MMLU tasks for 13,523. pipeline300211.sh exercises the earlier slots1869 parent path. Of three attempts in forms300208.py, one passed both editors and failed lexical overlap at 0.603. No addition. At 15:09 CET a single 90-second Odin timeout activated the existing shared pause and conservative quota.

## Replay worker calibration on 21 December

The operator allowed up to 256 CPUs. bench300213.py compared fresh, read-only replays of the same 266 gate inputs from combined204908.py. All four runs returned equal mappings. With single-threaded numerical libraries, 32 workers took 6.75 and 5.98 seconds, 64 took 5.24 seconds and 96 took 5.35 seconds. Starting with SocialIQA batch 204960, pre300215.sh and scaffold300215.py select parallel300214.py with 64 workers for new preflights. The first dry run replayed 1,599 rows and admitted one addition. Earlier pinned scripts stay intact. These times measure one replay operation only. Publication still requires all existing proof and identity checks.

## Round 246 and seed recovery on 21 December

receipt201751.log and members201751.log verify 460,530 published rows, including 27 new SocialIQA and three Nordic math questions. The difference from the frozen baseline is exactly 4,089. The supplemental audit in content201797-246 records 452,694 score passes, 1,752 reviewed references and 6,084 holds. There are 39,824 open slots.

stock300220.py recovers 2,490 contexts from the original question pilot bank97861 and the failed rewrite pool retry98011. It excludes prior successful rewrites from that pool, previously allocated groups across eight later seed banks and live source rows. The earlier original questions remain excluded. pipeline300220.sh runs lexical and semantic comparisons followed by two independent rounds of dual Gemma seed review. Only the resulting reserve300223.json may feed new rewrites. The source totals in socialmeter98115.py include this rescreening. Recovered contexts are neither original question approvals nor published additions.

Of 2,490 contexts, 1,489 cleared both overlap checks. Both Gemmas approved 645 in the first round and 601 across both rounds. activate300228.sh verified the reserve and used switch300227.py to drain feed201941.py through 205080. feed300225.py started at 15:20:42 CET with the existing shared quota. The first three batches 205090, 205100 and 205110 use 288 distinct seed IDs with hashes matching reserve300223.json. Use pre300226.sh for new preflights so the reserve and extra votes are pinned. The 601 approvals concern source contexts only.

## Nordic math and first recovered seed outcomes on 21 December

The first 288 rewrites from the recovered pool yielded 39 dual approvals, 35 matches and 27 blind decisions. Four matched blind keeps reached scene review. The refund question had awkward wording and was held. Three were selected for preflight in batches 205090, 205100 and 205110.

Faroese attempts 300231 and 300238 encountered existing close examples. The three repaired prompts in 300234 each received a split vote. In 300241, slot 618 exceeded the lexical threshold and the independent reviewer held 646 for grammatical ambiguity. Its corrected version 300249 exceeded the semantic threshold at 0.868. Slot 613 passed both reviewers, overlap screening and an independent calculation of 90 km. register300247.py passed its dry run and test300260.py rehearsed the round 263 queue with that single addition. watch300259.py is waiting for its predecessor. This is a queued row, excluded from current publication counts.

## Exact MATH answers on 21 December

numsetup300262.py extends the source search to exact ordered pairs, triples, signed sums and fractional multiples of radicals or pi. numstock300263.py found 2,830 candidates from pinned nonsynthetic NuminaMath training records, including 2,690 cn_k12 and 140 aops_forum. It excludes previously tried number-masked forms and checks token length against the 861 absent MATH slots at round 246. This excludes 165 other slots with an existing row that still needs approval. numproof300269.py independently reconstructed all 2,830 source rows and matched their original boxed solutions and both upstream validity labels.

numnear300263.py compares against both banks, six earlier embedding pools and other candidates. numstart300264.sh waits for this check before the lexical comparison. numreview300266.py uses six concurrent jobs and the existing blinded dual Gemma checks, with the original source key retained. numwatch300268.sh requires a complete response inventory before numselect300267.py assigns at most 24 matched questions to blind packets. None of these retrieval or review totals count as published.

The round 247 comparison bank efdafe7eb400 cleared 522 of 2,830 candidates semantically. Of the 2,308 holds, 1,863 matched earlier candidate pools or another candidate only, 436 also hit a comparison bank and 9 hit a comparison bank only. The lexical comparison against 662,876 rows left 428 for independent verification. numreview300266.log records the first completed check at 15:30:48 CET.

## Math verification limits on 21 December

The first ten completions of numreview300266.py included five pairs that both stopped at the token limit. numsetup300270.py pins only these five receipts. numreview300271.py allows a single repeat with 1,152 verification tokens instead of 560, using two jobs and preserving all published keys. Of the first four retries three still had at least one truncated result. The fourth had differing classifications. Do not extrapolate from this small sample. numstats300272.py separates format, key and length failures. numrad300273.py tests exact signed single-radical equivalence for diagnosis only. It has no publication authority. In 16 Arbiter samples through 15:34:42 CET neither model showed a waiting request.

## Additional exact MATH exclusions on 21 December

numdedup300275.py rechecked all 522 semantic survivors against the full question and prompt keys and the earlier training pool. Two normalized question keys recur in math-extra-pool.data. Neither was an A/B or live Set C match. Index 397 already failed lexical screening at 0.591. Index 423 scored 0.405, so numselect300267.py now excludes both before any blind packet. The original automated queue remains unchanged. numtest300277.py confirmed the first three eligible questions still matched three slots. numpre300279.sh prepares a dry registration only after all three blind packets, independent solutions and decisions exist. The extended verification trial ended with zero of five qualifying and four of five still truncated.

## Superseding math retrieval correction and round 247 on 21 December

The earlier search excluded only the named early stocks. Its 2,830 candidate count is a rescan. numprior300281.py found 517 of 522 semantic survivors in seven later retrieval runs from 99310 through 99960. The three early matches described above all had prior GLM rejections and are now held. numhistory300283.py pins earlier reviewer files and excludes prior adverse decisions before blind selection. It found 426 historical holds among the 522. With lexical and prior exact exclusions, 63 questions remain eligible for checks. numselect300267.py confirmed zero eligible keeps at the transition. No math question from this rescan was published.

The original 428-job verifier drained before the filtered worker started. numreview300285.py resumes the same journal with only the 63 eligible UIDs, skipping already completed decisions. numrun300286.sh supersedes numwatch300268.sh and verifies full coverage of that filtered set before any blind packet. The meter counts the original 428 lexical passes and actual completed checks separately.

Round 247 verified 460,562 published, 4,121 beyond the frozen baseline. The 15:10–15:40 CET window added 62 net with 3,259 successful Odin requests. Round 248 entered staging at 15:40:47 CET.

## Equation and interval search on 21 December

numsetup300287.py enumerated all fourteen previous numstock files and excluded 33,038 distinct source locations and both the original and transformed number-masked question forms. numstock300288.py retained 6,255 candidates with broader algebraic answers. numproof300288.py independently reconstructed all 6,255 against the pinned source shards and boxed solutions. numprior300292.py found 18 normalized UID matches at different source locations. All 18 failed semantic screening against the active banks, the other candidates or the fourteen prior embedding pools. The source verifier retains the original keys.

numnear300288.py cleared 1,515 candidates. numdedup300289.py excluded one more exact match to the earlier training pool. numstart300291.sh waits for lexical comparisons of the remaining 1,514 before a pilot of up to 96 blind dual reviews in deterministic UID hash order. These are counts of retrieved questions only.

## Round 264 math supplement on 21 December

The 63 eligible UIDs in numrun300286.sh produced three fresh dual approvals. They are distinct from the earlier three historical GLM rejections. Blind reviewers independently solved and retained items 177, 306 and 341. numwait300294.log records the assignment to one geometry and two precalculus slots, successful source replay and a dry run of three. test300303.py rehearsed the round 264 handoff, with the original keys, source groups and slots tracked by numpatch300301.py. watch300302.py waits for round 263. This is queued work only.

The separate equation and interval inventory produced 1,276 lexical survivors. numreview300291.py started with 96 questions at 15:45 CET.

## Prompt mix and fresh math pilot on 21 December

Through 205380 the unexpected reaction style retained 77 of 5,257 SocialIQA attempts after scene review, versus 35 of 5,211 for preserving dignity. In the later segment starting at 203700 the corresponding manual decisions per keep were 7.48 and 24.71. These observational counts precede publication. setup300307.py checked the actual prompt of every earlier batch through 205380. From batch 205450, feed300308.py records the style in metadata, rotating styles 0–5 with counts 4, 2, 2, 5, 1, 4 per 18 batches. Use styles300306.py for comparisons and pre300309.sh for preflights. The original quota and screening gates remain active.

numreview300313.py tests explicit answer conventions and subject definitions on the next 96 questions in deterministic hash order. numtest300314.py verifies disjointness from the first 96, the 858 free slots after reserving the three queued additions and that masking the source answer leaves both blind requests unchanged. Source keys remain fixed.

## Math review and SAT pilot on 21 December

The two disjoint 96-question MATH trials yielded two dual approvals. Blind review rejected prism 1405 because the base and height are underspecified. The coterminal angle in 793 asks for degrees. The original replay in numwait300325.log failed on the missing unit in the blind response. The unmodified answers are 300 and 300 degrees. numfinal300318.py compares the exact digits plus the degree suffix only when the question explicitly ends in “in degrees.” and the blind answer is an unsigned ASCII integer. The original comparison remains in original300327.py. numwait300328.log confirms a successful replay and one dry-run addition for precalculus slot 3986. test300337.py passed and watch300336.py queues this for round 265. This row is still unpublished.

agisplit300319.py and agihold300320.py found 177 SAT math gaps in round 247, including 94 standalone slots without an authored candidate. sat300321.py pilots 32 with Odin under the shared quota, exact arithmetic checks and independent Gemma solves. The first 20 solve failures lack enough response detail to diagnose truncation. Hold these rows. sat300323.py uses 16 separate slots and records calculation text and completion reasons.

At 16:00 CET numrun300339.sh started the next 256 competition problems with five parallel jobs. numtest300340.py verifies that they are disjoint from the previous 192, neither blind request uses the answer, and 857 slots remain after reserving the pending additions. nummeter98090.py includes these checks and the manual decisions on packet 300318. join300338.py extends SocialIQA blind review through batch 205900.

Continued in the [round 248 review](mimir-benchmax-c-round248.md).
