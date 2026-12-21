---
type: Plan
title: Mimir BenchMax C round 120 review
description: Verification of Set C intake, throughput during semantic refreshes and task-specific generation trials.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-20
confidence: high
---

# Mimir BenchMax C round 120 review

This continues the [round 116 review](mimir-benchmax-c-round116.md) under the [Set C plan](mimir-benchmax-c.md). Paths below are relative to `logs/analysis/mimir-benchmax-a-v1/set-c`. Assistant-reviewed results remain provisional.

## Handoff on 19 December 2026

At 21:19:12 CET, round 120 consumed the staged lexical screen 0f20055845b8. Its 135 additions await the full semantic and publication proof. Use the stable round 119 total of 455,143 until the new manifest is verified. For round 121, resume101637, launch101639 and launch101648 installed 32 MMLU rows, register101636, register101643 and register101655 installed 28 Pro rows, and register101642 brought ARC from 510 to 525. These 75 registrations await staging. Continue101657 and watch101657 follow round 121 with round 122. The numbered launch scripts are campaign-local.

## Capacity during refresh

The lexical cache took 25.61 seconds to rebuild. The semantic bank containing 1,166,352 entries became available around 21:22:30. While readers waited, both Gemma generators went idle. The one-minute controller now allows a draft batch to overlap a live preparation phase with fewer than 8,500 waiting screens, 150 pending model decisions and 100 pending manual decisions. The other capacity and pause guards still apply. The 88000 batch started at 21:21:25 with 6,790 pending screens and zero pending model decisions. Within 15 seconds the Gemma servers had 189 and 187 active requests. This establishes utilization only. Compare final joint survivors and publication time to evaluate yield.

## Prompt comparison and registrations at 21:24 CET

Launch101660 installed three further MMLU rows after withholding all three overlap alerts from 87011 and 87014. Round 121 now has 78 provisional registrations. The new ARC pass 67200 produced 1,280 receipts. Pro pass 22 (101400) is queued with the opposite concept assignment for each of the 4,475 covered plan entries. Compare matched slots still open in both passes separately from overall per-pass rates because intervening acceptances remove slots. The pass 21 queue advantage is preliminary while screening and independent review remain incomplete.

## Throughput and allocation at 21:31 CET

The last 6, 12 and 24 hours saw 1,485, 3,063 and 4,239 net additions from stable manifests at or before each cutoff. The one-hour gain of 701 reflects batched publication. With 45,211 remaining, extrapolation from the longer windows suggests 27–30 December without allowance for slowing near saturation. The outstanding inventory includes 19,297 EuroEval rows.

The controller can refill when two generators have fewer than ten active requests and no waiting requests, fewer than 275 requests are queued overall, and pending model and screen queues are under 1,000 and 2,000 respectively. Existing pause, memory and manual-review limits remain. Starting with future batches after 89000, varied settings supplement concept rotation for miscellaneous, mathematics and conceptual physics. The review found repeated 24-fps film examples in 88000. The paired101666 comparison covers 3,047 common slots in Pro passes 21 and 22 and must await full reviews. Four registrations through 101663, 101665, 101669 and 101671 added 6, 8, 8 and 4 questions to provisional intake.

## Local shutdown and remote handoff on 19 December 2026

The user's stop request superseded the throughput projections above. All 878 queued items across 31 queues received terminal receipts. The seven local servers stopped at 21:35:53 CET. All eight GPUs showed 4 MiB each before handoff to the training thread. Local generation and auto-refill remain stopped. Of the 878 items, 145 lacked complete responses. The assistants retained 18 of 82 full-panel survivors before further overlap checks.

Verified publication through round 122 with verify101688.py against the stable round 119 manifest. The three rounds added 135, 105 and 66 rows respectively, with zero losses. The 306 additions include 147 MMLU, 113 MMLU-Pro and 46 ARC rows. Round 121 includes an existing MMLU-Pro row 1571 whose nearest internal similarity fell from 0.9401 to 0.8164 after a candidate left the pool. Snapshot 3066eeac5b11 has 455,449 provisional rows.

After the user authorized Arbiter, arbiter101689.py reviewed the 754 candidates screened after local GPU shutdown. Of 1,050 independent checks, 978 returned usable responses. 446 candidates cleared the available Gemmas, 253 had a problem and 55 were incomplete. These are partial checks only. They do not replace the historical full-panel requirement for those rows.

## Odin remote generation

The user authorized a separate route for new Odin rows. Use OdinCore's advertised odin-2-large to generate from task specifications and original topics. Do not send A/B examples or secrets in prompts. Both Gemma 4 models on Arbiter must independently solve shuffled options and accept the question and explanation before blinded assistant review. Hold incomplete responses. Retain the original slot, overlap and publication checks. Do not use any local inference GPUs.

Waves 90000 and 90001 cover 480 distinct open MMLU slot specifications. Wave 90004 tests low reasoning on 48 others. The matching pool uses open slots of the same subject and serializes reservations in pool90002.py. Slice90002.py forwards completed portions of the first two waves without waiting for their last requests. Monitor90003.py records counts every 30 seconds, excluding slice copies from draft totals. Check the five- and fifteen-minute deltas alongside completion latency and manual retention before changing concurrency.

## Remote throughput and manual cost experiment

The user requested a half-hour measurement starting at 22:39 CET, when 455,449 rows were published. Use window90048.py to compare the two stable manifests at the cutoffs. Round 123 published exactly the 14 pre-window rows in overlap90006.json at snapshot 532acbe31b9a. No prior rows were lost. Report new registrations and pre-window work separately. The source proofs and semantic refresh are CPU work and continue independently of training.

The live Odin response headers advertised 180 requests and 450,000 tokens. The reset interval was not explicit. Quota90007.py tracks shared reservations for new workers, conservatively using 120 requests and 310,000 tokens in a rolling minute, retaining active reservations and honoring low headroom and 429 pauses. Individual responses can exceed estimates. The initial probes and original default workers preceded this governor. No credential belongs in the run directory.

On the first 61 blinded reviews, earlier overlap screening and focused second checks would have avoided nine reviews while preserving all 25 that cleared subsequent overlap. A semantic threshold of 0.65 instead of 0.70 would have lost four. Starting with packet90001, prescreen90008.py and challenge90008.py screen before a person or assistant sees the question. Use the filtered packet for blind answers. Replay90040.py verifies both model receipts, the slot and the independent assistant solution before approval. The additional Gemma accuracy check was weak on the initial sample. A correct key does not establish a correct rationale.

The original pool90002.py retained reservations for every matched draft until shutdown. This behavior is superseded for new matching by pool90045.py, which only releases rejected slots after checking complete review coverage. Keep all pending and retained reservations. Refit90045 and refit90046 recovered 72 of 73 and 34 of 65 previously unmatched drafts from waves 90043 and 90044. They reused the original draft and model provenance. Count these only once in generation metrics. Of the 106 recovered matches, 18 reached manual review and seven cleared final joint overlap. The original run and refit together are the correct comparison unit. First 1,072 attempts across routes gave 1,062 valid drafts, 773 matches, 364 queued, 236 dual approvals, 188 manual decisions, 74 retained and 69 clear on overlap90048. This includes the 14 already published in round 123.

## Concurrency comparison on 19 December

Use estimate90050.py and estimate90050.json for the comparison. Each wave used 96 attempts, medium reasoning, identical slot requirements, both Arbiter Gemmas, a quality and overlap screen before manual review, and a final cross-wave overlap check. The subject pools differed and each setting ran once. Generation elapsed time includes the last response.

| Odin concurrency | Wave | Generation seconds | Matched | Manual | Clear after overlap |
| --- | --- | --- | --- | --- | --- |
| 16 | 90042 | 154 | 80 | 19 | 8 |
| 24 | 90043 plus refit 90045 | 115 | 94 | 16 | 7 |
| 32 | 90047 | 108 | 93 | 14 | 5 |
| 40 | 90049 | 70 | 94 | 20 | 9 |

The fastest tested math setting was 40 concurrent requests with medium reasoning. Retain the shared admission controls and recycle rejected reservations. All 922 calls in the governor journal returned HTTP 200. The smallest observed remaining budgets were 92 requests and 324,609 tokens. This bounded sample does not establish a sustained rate ceiling or a per-setting publication winner.

After wave 90049 the remote experiment totaled 1,168 attempts, 1,156 valid drafts, 867 matched slots, 410 questions sent to both models, 263 dual approvals, 55 further automatic holds, 208 manual decisions, 83 retained and 78 clear after overlap. Of the 78, round 123 published 14. Next90048 and next90049 handle the remaining 55 and 9 respectively. Check track90048.log and track90049.log before counting them as published. Across the 147 manual decisions recorded since 22:39, 53 cleared overlap. Those checks can include drafts generated before 22:39.

At the 23:09 CET cutoff, window90048.log verified 455,449 to 455,463 with 14 MMLU additions, zero losses and 28 published rows/hour over 30 minutes. All 14 came from the pre-window batch. The 64 pending rows include 53 cleared in-window, equivalent to 106 qualified rows/hour. None of the concurrency trials had reached a stable publication by the cutoff. The provisional 40-request recommendation concerns generation and review only.

## Overlap and early screening trials from 23:10 CET

Round 124 published 55 more MMLU rows with no losses or missing registrations. Track90048.log verifies a stable total of 455,518 at f9aba730c918. The 69 additions since the 22:39 baseline include the earlier 14. They came from earlier trials. Compare manifest identifiers and times before attributing changes to a new route.

The new remote route keeps the local training GPUs untouched. Pool90100 serializes matching and preserves live and retained slot reservations. Prescreen90100 includes prior manual keeps in the cross-wave search. Preflight90100 checks the two Gemmas and forms blind review packets. Starting at 90104, quota90104.py caps in-flight requests across participating workers at 40 and reserves 5,200 tokens per medium request. The earlier sample of 980 calls had a 98th percentile of 5,154 tokens and a maximum of 17,630. The reservation is an estimate. Keep the 310,000-token and 120-request rolling budgets plus header and 429 safeguards.

Measure90124.py verifies the stream partitions against the original ordered journals. The following times are seconds from launch to the first and last available manual review packets. Variations in subjects, slow final responses, slot competition, and CPU publication overlap limit causal comparisons.

| Group | Attempts | First packet | Last packet | Manual reviews | Cleared overlap |
| --- | --- | --- | --- | --- | --- |
| 90100–01 sequential generation | 192 | 195 | 308 | 33 | 12 |
| 90102–03 concurrent generation | 166 | 283 | 396 | 27 | 12 |
| 90104–05 revised reservation | 192 | 250 | 332 | 33 | 19 |
| 90110–13 mixed subjects in completion order | 192 | 97 | 367 | 36 | 20 |
| 90120–23 math in completion order | 192 | 119 | 336 | 31 | 10 |

The two collectors split 192 completed attempts into groups of 48 for CPU matching and review. Earlier review is reproducible in these two trials. Neither improved last-packet time over the sequential reference. Keep checking both manual cost and stable publication. All 979 HTTP requests completed successfully. Across 934 attempts, 160 manual decisions yielded 73 new registrations. The expanded TF-IDF comparison changed two historical alerts on 90005 and 90042. Their original holds remain in effect. Count only the new waves for round 126. Next90124.sh coordinates staging behind round 125 and track90124.py checks publication. Verify track90049.log and track90124.log before adding the pending 9 and 73.

## Verified publication on 20 December

The pending counts above are superseded by verified receipts. Round 125 added nine rows, reaching 455,527. Round 126 published all 73 new registrations at 00:02:35 CET. Track90124.log and the per-wave UID receipts agree exactly with the selected new IDs. There were no losses. The stable total is 455,600 of 500,354 slots. The 14 waves in round 126 needed 160 manual reviews for 73 published rows (45.6%). The comparison table above therefore also gives the final published count for each of those five groups.

Hour90124.log records 69 net additions between 22:39 and 23:39. Rolling90124.log records 137 net additions between 23:03 and 00:03, including 64 from earlier work and 73 from the new experiment. Batch timing substantially affects short-window rates. From the first new generation at 23:10:06 through the 00:02:35 manifest, the new cohort yielded 83.4 published rows per elapsed hour including time behind the earlier CPU publications. No sustained throughput improvement can be inferred from the rolling-hour difference alone.

## Joint MMLU and MMLU-Pro intake on 20 December

Round 127 uses one CPU publication cycle for two task families. The 192 MMLU attempts in 90130–33 yielded 116 slot matches, 55 dual-review candidates, 27 manual reviews and 15 registrations. High school mathematics contributed 7 of 38 attempts and elementary mathematics 5 of 44. Statistics contributed 2 of 40, macroeconomics 1 of 41 and computer science 0 of 29. These small samples support trying more math before scaling the other subjects.

MMLU-Pro pilot 90200 used only vacant rows, with 64 attempts, 46 structurally matched rows, 13 dual-review candidates, five manual reviews and one registration. Four blind solutions matched the key but were held for scenario, rationale or difficulty defects. Keep the two-model and manual checks. Reconstruct the shuffled options and answer position with replay90201.py. `negative90201.py` rejected an altered answer and an altered vote in memory. `overlap90201.py` checks both tasks together and keys occupied positions by task and row. The three historical holds in overlap90201.log are outside these new waves.

All 16 new registrations cleared joint overlap screening. Count only additions confirmed against the published manifest by track90135.py. The 90140–43 follow-up starts its collector only after stream90140.json exists. An early collector exited before the plan appeared and was restarted against the same stream without repeating requests.

## Completion-order follow-ups on 20 December

The joint screen staged all 16 registrations in the expected positions with no flags (`verify90135.py`). The 00:17 CET rolling hour in `rolling90154.log` added 137 verified rows with zero losses, including carryover. The staged rows were outside that count.

| Intake | Attempts | Matched | Sent to both models | Passed both | Manual | Retained |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 90130–33 | 192 | 116 | 55 | 35 | 27 | 15 |
| 90200 Pro | 64 | 46 | 13 | 5 | 5 | 1 |
| 90140–43 | 192 | 110 | 50 | 35 | 29 | 17 |
| 90150–53 science and math | 192 | 134 | 53 | 34 | 25 | 14 |

Recompute with `python -I measure90154.py` from the Set C work directory. Of 640 attempts, 334 missed structural or slot matching and 135 more fell out before dual review. Only 86 needed manual review. In the first two MMLU streams high school math retained 15 of 81. The last stream broadened subject coverage without raising overall yield. Round 128 combines the latter two streams through `next90154.sh` with manifest verification by `track90154.py`. The 52-second near check for 90153 included waiting for the immutable index to match the changed screen. Keep the matching snapshot guard during refreshes.

At 00:23 CET all 31 follow-up keeps passed joint overlap and were registered for round 128 (`publish90154.log`). The earlier three holds in that overlap audit were historical. Registration alone does not establish a stable manifest addition.

## Slot length trial on 20 December

The first diagnostic, `diag90160.py`, approximates slot fit against the live open inventory. Of 212 unmatched valid drafts in 90130–53, 63 missed the option minimum alone for the closest slot and 123 had at least one nominal fit. The latter does not guarantee availability after reservations and one-to-one assignment. In 90160 and 90170 the generator targets each option’s word count. Long options pair a conclusion with a reason. The sampler favors accessible length profiles in each subject. Contents and subjects differ, so this comparison cannot isolate a prompt effect.

| Intake | Attempts | Matched | Sent to both models | Passed both | Manual | Retained |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 90160–63 quantitative | 192 | 153 | 69 | 41 | 27 | 10 |
| 90170–73 social science and philosophy | 192 | 116 | 85 | 69 | 54 | 16 |

`measure90174.py` reproduces these counts. All 394 Odin HTTP responses in the trial window were 200, including retries. The two streams shared the global limiter. The 26 manual keeps passed joint overlap in `overlap90174.json` and await round 129. Matching more quantitative drafts did not improve end-to-end retention. Do not infer publication from the overlap receipt.

`rank90174.py` tested stricter filters retrospectively. A semantic threshold of 0.60 would have excluded 47 retained rows in 99 flagged out of 241 earlier manual decisions and 12 in 31 flagged out of 81 trial decisions. No threshold change. `verify90154.py` confirmed 31 correctly placed rows without lexical flags in the staged round 128 screen before consumption.

### Legacy Pro inventory check

The word “new” from `classify90174.py` means missing from selected legacy records. It does not imply eligibility. In snapshot 100ad460d8d7, 670 rows of the historic Pro file carried this label. `inventory90174.py` found 198 already present in prior reviews or candidate banks. Its scan is limited to numbered JSON banks up to 10 MB with the task visible in the first 4 KB. Of 472 remaining, 192 passed the historical subject and format filters. All matched live rows. Of those, 166 passed balance, 29 passed the two similarity thresholds, and 24 passed both (`counts90210.py`). These are Gemma-authored drafts, so the pair of Gemmas cannot provide two independent reviews. No legacy rows were registered. Do not mix these counts with the Odin streams.

## Round 127 receipt and round 128 handoff

At 00:36:50 CET snapshot b8a71ddd53fe confirmed 455,616 provisional rows. `track90135.log` verifies exactly 15 MMLU and one MMLU-Pro additions with no missing, unexpected or removed UIDs. `rolling90174.log` records 98 additions and zero losses in the hour ending 00:37 CET. Round 128 consumed d12e3211d235 at 00:38:34. `live90154.py` confirmed 31 correctly placed rows without lexical flags. Round 129 registered 26 rows in `publish90174.log`. Both groups remain outside the round 127 total.

## Round 130 intake on 20 December

The first remote history and humanities trial paired new subject themes with concise parallel descriptions. Its math companion asked for feasible quantities and a backward check. The 384 attempts produced 412 HTTP 200 responses with retries. `measure90194.py` reproduces the first six numeric columns, and `overlap90194.json` supplies the last one.

| Waves | Attempts | Matched | Sent to both models | Passed both | Manual | Retained | Joint clear |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 90180–83 humanities | 192 | 103 | 57 | 52 | 41 | 14 | 13 |
| 90190–93 math and physics | 192 | 168 | 45 | 24 | 17 | 7 | 7 |

Joint screening held European history row 3331 (semantic 0.8183, lexical 0.2663). The extra three holds in the log predate round 130. The exclusion remains in force even though blind manual solving matched the original key.

`attrition90194.py` replays the pre-review exclusions and compares surviving UIDs with the actual queues. For math, 103 of 168 matches failed lexical screening and a further 19 failed semantic screening. Among the three closest lexical results for each of those 103 rows, 25 had hits above threshold only in the held inventory, 35 only within C and 43 in both (`matches90194.py`). `verifyhits90194.py` confirmed 95 distinct reference UIDs on each side. This describes the recorded top three only. Prefer fresh topics and settings without relaxing overlap checks.

The 90300–90399 range uses `pool90300.py` to reserve both prior and current MMLU slots under the same lock, excluding the 90200 Pro range. `preflight90300.py` and `monitor90300.py` are dedicated to this range. The existing preflight handles 90100–90199. Both use the same challenge and manual decision requirements.

### Round 130 combined registration

The separate round 131 plan for 90300–03 is superseded. `next90305.sh` combines all twelve waves in round 130 after round 129 consumes its staged screen. `overlap90304.json` includes the 90194 cohort before the 90300 cohort. Its decisions match all earlier decisions in `overlap90194.json`. Of 192 additional quantitative attempts, 152 matched, 48 entered dual review, 31 passed both, 22 reached manual review and 13 cleared manual and joint screening. These bring the combined intake to 33. `dry90305.py` verified the 33 selected identifiers by replay without installing gates. The active receipt path is `track90305.log` using tag 90304. Check publication separately.

The preceding round 129 staged all 26 rows at their expected positions with no lexical flags, confirmed by `verify90174.py` before screen consumption.

## Round 128 receipt and round 129 handoff

At 00:56:51 CET snapshot d12e3211d235 reached 455,647 provisional rows. `track90154.log` confirms all 31 expected additions and zero missing, extra or lost UIDs. The hour ending 00:57 CET added 120 (119 MMLU and one MMLU-Pro) per `rolling90305.log`. Round 129 consumed 6d22ee2934c6 at 00:58:40 and `live90174.py` confirmed all 26 placements without flags. Round 130 installed all 33 registrations under `publish90305.log`. Neither pending batch is in the round 128 receipt.

## Round 131 intake and review calibration on 20 December

The 90310 and 90320 streams shared the global limiter and returned 386 successful Odin HTTP responses for 384 attempts. `batch90310.py` creates the preparation, collection and launch scripts from a numbered subject file. Group assignment still uses the shared MMLU lock and only sends subject and shape requirements to the generator.

| Waves | Attempts | Matched | Sent to both models | Passed both | Manual | Initial keeps | After additional holds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 90310–13 business, geography and fallacies | 192 | 111 | 78 | 67 | 58 | 15 | 13 |
| 90320–23 formal logic, computing and general subjects | 192 | 161 | 108 | 83 | 66 | 22 | 20 |

`measure90324.py` and `counts90327.py` reproduce the intake. The second review held MMLU rows 13071, 7487, 7031 and 2560. Row 7031 independently failed joint semantic screening. The original decisions remain unchanged. `holds90327.json` records the issues and `dry90327.py` verified the resulting 33 selections before registration. Formal logic accounted for 10 of 43 attempts after holds.

`calibrate90325.py` used Gemma 31B to challenge assumptions and separately rate difficulty without the key. It saw no manual decisions. On 161 historical rows with 60 manual keeps, the premise challenge flagged nine holds and the difficulty challenge flagged one further hold. On the separate 124 rows in 90310–23, `score90326.py` found seven manual holds and two initial keeps among the nine objections. Secondary inspection upheld the objections to both initial keeps. The two tests missed most manual holds. Use these results for additional inspection, never to skip independent solving or manual review.

### Round 131 combined follow-up

The 90327 wrapper was superseded before registration by `next90335.sh` and `track90335.py` using tag 90334. The 90330–33 stream adds 17 manual keeps (five marketing, five sociology, four formal logic, two logical fallacies and one prehistory) from 192 attempts, 104 matches, 63 sent to both models, 54 dual passes and 45 manual reviews. `score90334.py` found two objections to premises, both already held independently. The difficulty test raised none. Counts for all three streams are 576 generation attempts, 582 successful HTTP responses including retries, 169 manual reviews, 54 original keeps and 50 after the four exclusions. `dry90335.py` replayed all 50 without changing the registered screen. The follow-up retained every earlier hold.

### Round 129 receipt

Snapshot 6d22ee2934c6 confirmed 455,673 provisional rows. `track90174.log` records 26 additions with no missing, unexpected or removed UIDs. `verify90305.py` confirmed 33 placements without lexical flags in the staged round 130 screen at 01:13 CET.

The hour ending 01:17 CET added 73 UIDs (72 MMLU and one MMLU-Pro) with zero removals per `rolling90335.log`. Round 130 consumed 0d58804fd337 at 01:19:04 and `live90305.py` confirmed 33 live placements with no lexical flags. Round 131 installed 50 registrations in `publish90335.log`. Neither pending cohort is in the round 129 total.

## Round 132 intake and long-question screening on 20 December

The 90340–43 intake tested government, ethics, jurisprudence, philosophy and religion. Of 192 attempts, 156 matched, 99 reached the teachers, 82 passed both, 71 reached manual review and 24 were retained. Waves 90350–53 mixed psychology, demographic reasoning and short, self-contained fictional legal cases. Their corresponding counts were 192, 105, 76, 66, 51 and 12. Eight of these keeps were professional law. All 36 cleared the subsequent joint overlap screen. In `score90354.py`, the supplementary checks flagged nine premise defects and three difficulty defects, all already held in manual review.

`lengths90350.py` found 1,122 available professional law positions with median reference stem length 140 words and median prompt length 263 tokens. The earlier preliminary check held any component exceeding 126 MiniLM tokens. The authoritative final search already uses 126-token windows at stride 108. For pilot 90400, `windows90360.py` and `near90360.py` apply the same window convention against both banks. `windowmax90360.py` takes the maximum over every pair of windows per document pair in `prescreen90360.py` and `overlap90360.py`. Preserve the lexical checks and both original thresholds. The 90400 series uses `pool90400.py` and `preflight90400.py`. The older pool does not reserve 90400 slots, so subsequent MMLU work needs a pool covering all active ranges.

`test90360.py` exercised boundaries, complete coverage and single-window embedding parity. The window maximum test compares against direct nested pairwise scores. `parity90361.py` reproduced 52 short nearest-neighbor results from 90350, added both sides for long row 11714 and matched the full 353-row overlap replay with zero score difference. The existing immutable history cache contains single-window vectors only. No earlier review decision was changed by these tests.

Wave 90400 targeted longer professional-law slots using only fictional rules supplied in the question. Of 48 drafts, 47 matched, 36 passed both teachers, 24 reached blinded review and 11 survived. Both supplemental checks in `calibrate90401.data` passed every case, including all 13 manual exclusions. They provide no evidence for replacing manual review. Seven further exclusions from the shorter waves are recorded in `holds90402.json` for repeated exercises, contradictory premises and unsupported inferences. The combined replay in `overlap90401.json` and `dry90402.py` verified 40 candidates for round 132, split 22, 7 and 11 across the three trials. The 11/48 versus 29/384 difference is exploratory because subjects and slot distributions also changed. For future cohorts include 90400 in the replay history and use `overlap90360.py` so long stems retain full window coverage.

`next90402.sh` waits for round 131 to consume its lexical screen before registering round 132 and for the proof gate before staging. `audit90402.sh` checks snapshot membership independently. Only stable snapshot additions count toward throughput.

## Round 130 publication and replication on 20 December

Snapshot `0d58804fd337` at 01:37:50 CET added exactly 33 UIDs with no removals, reaching 455,706 of 500,354. `rolling90402.log` at 01:38:04 counted 90 net additions in the preceding hour, all standard MMLU. At 01:39:39 round 131 consumed the staged screen. `live90335.py` found all 50 expected rows under the correct files and line numbers with no lexical flags. Round 132 registered all 40. These pending rows were excluded from the hour.

The replication `prepare90410.py` used 24 new fictional rule topics. All 48 attempts matched, 47 reached both Gemmas, 42 passed and 27 reached blind review. The three disjoint packets retained 4, 4 and 3. One rejected key disagreed with the blind solution. Secondary review held three further cases in `holds90412.json` over retroactivity, title to property and museum status. Across both long trials, 19 of 96 drafts survived manual and secondary checks, compared with 29 of 384 shorter drafts. This is a selection yield before publication. The long trials used a narrow subject mix and do not establish benchmark equivalence.

The 375-row joint replay in `overlap90411.json` preserved every previous overlap decision. All eight remaining candidates passed the replay and `dry90412.sh`. Round 133 is queued by `next90412.sh` after 132 with a separate `audit90412.sh` membership check.

## History slot matching and parallel screening on 20 December

The stable round 130 report still has 44,648 missing rows across 185 tasks. `gaps90422.py` counts 9,387 in standard MMLU and 6,557 in DFM MMLU-Pro. Open slot estimates from `slots3698.open_slots()` alone overstate the usable inventory because the matcher also reserves older manual and bank placements. In the 90420 trial 16 world, 16 US and 16 European history requests matched 8, 16 and 16 slots respectively. The post-match eligibility check excluding other pending banks found only 1, 11 and 16 of the original requested positions still eligible or assigned in that wave. Matching can move drafts to other slots. Both Gemmas cleared all 27 screened rows. Eighteen reached blinded review and two survived it. All 50 Odin replies including retries were HTTP 200.

`eligible90422.py` applies the matching pool and reads the two legacy exclusion lists from the syntax tree of `build90420.py`, also excluding bank 52210. This is a planning check. The authoritative matcher still locks and rechecks eligibility. `verify90430.py` confirmed 48 distinct eligible requests for the second trial before matching. The first launch stopped before a request on a stale reference to the old exclusion set. The corrected `intake90430b.sh` uses the filtered slots directly.

`overlap90420.py` starts the same full replay as `overlap90360.py` while the final cohort is in flight. It waits up to 20 minutes for the atomically merged verdict before adding the last wave, recomputing the full TF-IDF matrices and testing the same thresholds. The 375 earlier rows were ready at 01:44:39, before the 90420 manual packets were issued at 01:44:54. Check all previous decisions for changes before registration.

The second trial 90430 matched all 48 positions, 16 per subject. Of 39 sent to both Gemmas, 38 passed, 28 reached blind review and four survived. Topics changed alongside eligibility planning, so the 40 to 48 increase cannot be attributed entirely to the change. The two trials received 99 HTTP 200 replies including retries. The 381-candidate joint replay retained all previous decisions. Secondary checks in `holds90432.json` withheld three of six manual keeps for overstatement or giveaway alternatives. `dry90432.sh` verified one 90420 and two 90430 selections. `next90432.sh` queues those three together in round 134 after 133, with separate snapshot tracking by `audit90432.sh`. With only three of 96 drafts surviving, avoid scaling this history prompt unchanged. The reservation check can be reused for other subjects using the same matcher.

## Three-batch law replication on 20 December

Round 132 staged `539eb3c72b19` at 01:53:19. `verify90402stage.py` found 40 of 40 rows, each correctly placed without lexical flags. Staging is separate from stable publication.

`campaign90440.py` uses the full reservation check, 48 new topics and three forms of fictional rule application per topic. It requires explicit eligibility facts and resolution of conflicting clauses. It requests no real legal conclusions. The 144 drafts went into batches of 48 by completion order. This means the later batches can contain slower responses and are not randomized comparisons of prompt types. All 144 matched. The first, second and third batches passed 46, 47 and 45 to the teachers. `metrics90446.py` during the trial recorded 147 HTTP 200 responses including retries with minimum reported remaining allowances of 130 requests and 312,799 tokens. Median request time was 41 seconds and the longest took 218.9 seconds. The 5,800-token reservation is an estimate, not an upper bound. Actual usage reached 17,396 tokens on one request. Preserve the shared quota, actual usage reconciliation and pause mechanism.

`overlap90440.py` extends the earlier parallel replay to wait for each atomically merged verdict in order. `joint90444.sh` includes the earlier 381 cases. Only the combined replay decides the final lexical and semantic eligibility.

Both teachers passed 42, 38 and 36 cases. Preliminary overlap and challenge checks left 26, 24 and 11 for blinded review. Reviewers retained 12, 10 and 5. Secondary holds removed one, four and two for unsupported premises or ambiguous conditions. The 408-row replay preserved every previous decision and added no overlap holds. This leaves 20/144 new provisional selections compared with 19/96 from the earlier paired trials. The stricter generation prompt has no demonstrated yield advantage.

### Superseding the pending queue on 20 December at 01:57 CET

`handoff90446.py` superseded the idle 90412 and 90432 publication and audit wrappers after validating the dry replay, process identities, empty output logs and absence of registrations. It verified the replacement wrappers were alive before retiring the idle wrappers. Rounds 131 and 132 were left running. The combined round 133 uses `next90446.sh` and `audit90446.sh` after 132. It includes the earlier 8 and 3 rows plus 20 new rows, for 31 total. No separate 134 or 135 is needed for these cohorts. The combined hashes and holds cover all six waves. `track90446.py` requires the entire expected UID delta, zero losses and no held UID. Do not relaunch the superseded wrappers.

At 01:57:58 CET round 131 published snapshot `656dafd04019`. `track90335.log` confirms all 50 expected additions with zero missing, extra or lost UIDs. `rolling90446.log` at 01:58:04 shows 109 net additions in the preceding hour, all standard MMLU. The provisional total is 455,756 of 500,354 with 44,598 remaining. The 40 staged and 31 queued rows are separate.

## Locally keyed numerical trials on 20 December

Round 132 consumed `539eb3c72b19` and `live90446screen.py` found all 40 rows in position without lexical flags. Round 133 installed 31 registrations across six waves. Both cohorts await stable publication.

Wave 90450 sent original problem specifications to Odin without their locally assigned numerical keys. The renderer checks the integer answer, format and distinct choices before accepting a draft. The three subjects were college computer science, mathematics and physics. The local key proves agreement with the intended number only. Both Gemmas and a blinded reviewer must still verify that the generated text specifies the problem unambiguously, its rationale follows, and the level is appropriate. `test90450.py` switched the key with a distractor for every generated item and all 48 mutations failed the arithmetic check.

Of 48 attempts, 39 matched and ten passed initial overlap screening. Thirteen of 14 matched physics drafts exceeded the initial lexical limit. Six survived both Gemmas and three computer science questions passed manual review. `spec90460.py` is an unused draft. The second trial instead uses 24 applied problems in `spec90461.py` and `numeric_slots90452.py` to enforce the existing total option word tolerance before requesting bare integers. All 24 matched and `test90461.py` rejected all 24 swapped keys. This comparison also changed subjects and question types.

Wave 90461 passed seven of 24 through initial overlap checks. Five passed both teachers, four reached manual review and two survived. A reviewer caught a recurring percentage exercise despite automated clearance. Keep the independent duplicate check. Across 90450 and 90461 the 413-row replay preserved all earlier overlap decisions and cleared five new candidates. `dry90463.sh` verified all five. `next90463.sh` and `audit90463.sh` queue and verify round 134 after 133. The five remain outside the last stable total. The numerical key test is useful for filtering arithmetic mistakes, but the low net yield does not justify scaling these textbook-style specifications unchanged.

## Faroese symbolic recovery on 20 December

`missing90470.py` found 229 unused Faroese positions, four Swedish and three Danish inside the historical slots1869 inventory with English parents in the stable provisional manifest. This is a subset of the remaining gap. The pilot used assistant-written Faroese renderings of verified Set C English parents. It did not send held-out examples. The legacy arithmetic proof recomputes the expression, checks the English solution and peer answer, preserves quantities and group, and requires a clean Divvun result. Both remote Gemmas must accept the translation. A blinded manual reviewer then solves it before the pinned projection and stable snapshot checks.

Family 188 initially received no dual acceptance in seven drafts. Rewording the comparison and retaining the number words gave five dual approvals with matching independent answers. The three dual-approved family 126 items remain held because manual reviewers disagreed over the wording and unusually large roommate counts. The first 90472 vote launch stopped before dispatch because it inherited a stale bank hash. Regeneration from the original template fixed the pin. `vote90472b.log` records dispatch. Family 65 restates the tip as an extra payment from each customer. All three passed both editors and blind review in 90474. The vegetable family failed both rounds of editing.

Divvun flagged both mango and mangó variants. The word mangofruktir occurs in [Starvsblaðið, issue 1 of 2015, p. 24](https://www.starvsfelag.fo/media/vx5hls4e/106847-starvsbla%C3%B0i%C3%B0_1_2015.pdf#page=24). This suggests a lexicon coverage issue but does not validate all inflections or the translations. No spelling override or checker change was applied. Both mango families remain excluded.

`register90475.py` replayed eight selections against 5,047 existing local translation placements with no duplicate positions, yielding 5,055 in the test. `dry90476.py` independently verified the same eight via the pending installer and replayed the five numerical candidates. At 02:14 CET `activate90476.py` updated the pending round 134 installer and tracker under the manual lock, before either was invoked. This supersedes the five-row queue described above. Round 134 now expects thirteen additions. The installer will rerun the translation checks before registering the projection and parent gate. Round 133 staged `2c490e9f1e32` and `verify90446stage.py` confirmed 31 correctly attributed rows with no lexical flags. Neither round is counted as published yet.

See the [round 133 review](mimir-benchmax-c-round133.md) for subsequent Nordic translations, MMLU-Pro trials and publication checks.
