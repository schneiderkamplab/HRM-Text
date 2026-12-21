---
type: Plan
title: Mimir BenchMax C round 133 review
description: Nordic symbolic translations, MMLU-Pro review and publication through round 133 and subsequent staging.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-20
confidence: high
---

# Mimir BenchMax C round 133 review

This continues the [round 120 review](mimir-benchmax-c-round120.md) under the [Set C plan](mimir-benchmax-c.md). Paths below are relative to `logs/analysis/mimir-benchmax-a-v1/set-c`. Assistant-reviewed results remain provisional.

## Nordic parent inventory on 20 December

The 236 open positions above describe the historical slots1869 subset only. `inventory90481.py` found 1,736 published English parents in the stable 656dafd04019 manifest. Among those parents, empty live positions numbered 47 Danish, 60 Swedish and 402 Faroese before pending registrations. Existing but unapproved translations were counted separately. Of those empty positions, 44 Danish, 56 Swedish and 173 Faroese fall outside the earlier subset. None of those 273 parent links match the original math-parent ledger by both UID and slot. `parents90481.py` captured their 211 distinct English parents, source filenames and SHA-256 digests across 83 files in `parents90481.json`. These links are planning inputs only. Revalidate each source-specific arithmetic proof, current parent UID, availability, language quality and overlap before any new placement.

Wave 90477 received one dual approval among 16 reviewed translations. Divvun held eight further Faroese translations containing propan. The propangas rendering in 90478 was also rejected, leaving an empty bank and stopping the review wrapper before dispatch. Wave 90479 revised the conversion wording and retained the currency symbol. Both reviewers accepted the Danish and Swedish coin problems. Blind review checked those two answers at 3,936 dollars and the Swedish birthday problem at 367 pieces. The birthday wording was considered slightly stiff but unambiguous. All three are provisional.

At 02:18:04 CET round 132 published snapshot `539eb3c72b19` with 455,796 provisional UIDs. `track90402.log` verified all 40 additions and no unexpected or removed rows. At 02:18:15 the trailing hour had 123 additions, all standard MMLU. `dry90480.py` verified 11 symbolic additions across 5,058 projected translation positions plus five numerical MMLU additions. `activate90480.py` superseded the 13-row round 134 queue before its installer was invoked. The pending installer and tracker now expect 16 rows across four tasks.

### Nordic symbolic intake on 2026-12-20

At 02:26:59 CET the stable manifest still had 455,796 provisional rows. The last hour added 123 MMLU rows with no losses. Round 133 had all 31 expected additions in its lexical screen without flags. Round 134 had registered 16 candidates. Neither figure counts as publication.

Of 273 possible translations of published Set C English parents, `revised90482.py` reproduced 207 source expressions, answers, prompts, slots and groups. Odin translated those questions without gold answers. Two drafts changed digits and 11 belonged to restricted families. Divvun cleared seven of 104 remaining Faroese drafts. The bank of 97 passed a full replay in `test90487.log`. Both Gemmas solved and approved 30.

The initial diagnostic held all 30. It included instruction boilerplate in lexical matches and treated the English parent as a competing question. Use `cross90485.py` on question text as in the earlier symbolic checks. In `near90486.py` only other Set C languages sharing both slot and group are excluded from internal semantic competition. All 97 held-out nearest UIDs and scores matched the initial semantic run exactly. Thresholds remain below 0.40 lexical and 0.85 semantic. Of 28 blind reviews, 17 Danish and six Swedish answers passed editorial and independent numeric checks. `register90487.py` verified open slots and queued installation via `next90487.sh` for round 135. The proof checks both manifests and requires admission of the English parent. Confirm actual additions via `track90487.log` before counting them.

The 90488 repair pilot sent Odin the source question, rejected translation and flagged words for 97 Divvun failures. Of 44 passing the next language screen, 11 cleared both Gemmas and seven cleared overlap. Blinded assistant reviewers held all seven for language or meaning. Do not scale this rewrite prompt solely on spelling gains. The shared Odin ledger recorded 310 HTTP 200 responses and no HTTP errors from 02:19:16 through both trials.

### Mixed MMLU test on 2026-12-20

The stable round 132 manifest had 9,297 open standard MMLU positions and 6,557 DFM MMLU-Pro positions. Together those two tasks contributed 15,854 of the remaining 44,558 rows. The former count includes held positions, so plan only from the eligible slot inventory.

For waves 90490 and 90491, `campaign90490.py` selected 12 topics per subject across astronomy, economics, logic, physics and chemistry using matching slot lengths. The shared Odin ledger recorded 98 successful HTTP responses for 96 valid drafts. Of 88 matched rows, 48 passed the first screen. `yield90493.py` counts 33 lexical failures followed by seven additional semantic failures. Both remote Gemmas passed 31 candidates. The challenge and overlap checks left 27 for blind assistant review and 12 survived. Additional editorial holds in `holds90493.json` cover an unspecified approximation tolerance, unspecified regression inference method and a distinction between speaking three languages and speaking the three official languages.

The joint overlap replay in `overlap90492.json` preserved all 413 prior decisions. The read-only replay in `preview90493.log` verified four and five new candidates respectively. Round 136 awaits 135 via `next90493.sh`. The installer rechecks live slots under the publication lock. Count additions only after stable manifest verification by `track90493.py`.

### MMLU-Pro numerical generation and slot accounting on 2026-12-20

Round 133 published snapshot `2c490e9f1e32` at 02:38:05 CET with 455,827 provisional UIDs. The tracker confirmed all 31 additions and no losses. At 02:38:16 the trailing hour had 121 additions. Round 134 consumed the previously checked 16 placements at 02:39:50 and round 135 registered 23 translations.

The initial estimate of 2,773 vacant MMLU-Pro positions from `inventory90210.py` is superseded. The 2,284 synthetic-main placeholders have file row numbers that need not equal their task positions. The screen omits them on matching filled task positions and always flags this source for Pro. Counting all their file indices as occupied spuriously blocked 143 positions. In snapshot 133, `true90283.py` found 5,305 distinct non-placeholder placements for 8,221 positions, leaving 2,916 vacancy or replacement opportunities. Of those already placed only 1,664 passed publication. `proslots90284.py` requires the placeholder flags and reserves the 96 new bank positions conservatively, leaving 2,820 planning candidates. Registrations must still recheck actual occupancy.

Wave 90210 collided with a prior diagnostic bank and nearest-neighbor log. Exclusive creation preserved them. `migrate90270.py` reused the complete generation ledger and plan under their original names and moved screening to 90270. New waves must check for diagnostic artifacts as well as previous registrations. The 96 original numerical prompts matched 72 positions structurally. Of those, 44 passed initial screening, 33 passed both solvers and editors, 31 reached blind review and 12 passed. The history replay preserved 425 prior overlap decisions. `dry90212.log` confirms all 12 positions.

For 90280, Odin rewrote the 24 failed targets using only course, slot metadata and original topic instructions. Requesting the unit inside the question and distinct absolute values among choices produced 24 structurally valid drafts. Across both trials 121 Odin requests returned HTTP 200. Only 14 rewrites reached the Gemmas and nine passed both. Keep screening and blind review for rewritten questions.

At 02:44 CET the combined round 136 queue superseded the waiting standard-only wrapper described above. All nine rewritten finalists reached blind review and two passed. `dry90282.log` verified both, and the final replay of 439 historical and new cases preserved earlier decisions. The two validated Pro batches therefore contributed 14 candidates from 96 original slots, including the 24 retries. After checking both provisional gate replays and the exact set of 23 expected UIDs, `handoff90283.py` replaced only the idle 90493 wrappers. The active 134 and pending 135 jobs remained in place. `next90283.sh` now registers nine standard MMLU and 14 Pro candidates after 135 starts, then stages them together. Use `publish90283.log` and `track90283.log` to check the actual result. The original 90493 logs no longer indicate progress.

### Review backlog and generation on 20 December

For round 133, `classify90285.py` reproduced all 3,361 MMLU-Pro proof-pending rows. Of those, 3,235 are in pro, 124 in pro-extra and two in smaller streams. A prior review record exists for 2,281 across the full set. `prior90603.py` found 1,547 with at least one pair of positive historical decisions. This is insufficient to admit them. The 3,235 pro rows are all Gemma authored (1,894 by 31B and 1,341 by 26B). The 672 potentially fresh pro entries after earlier exclusions include two with older proof, and cannot receive two independent Gemma reviews under the present campaign. They remain outside publication. Do not equate pending proof with a ready manual review queue.

The earlier Pro pilot accepted 14 of 120 attempts including retries. In `funnel90603.py 90270 90280`, high school mathematics retained four of 14 attempts, economics three of 13, and elementary mathematics zero of 15. The next 120 targets in `campaign90600.py` use 12 courses and an explicit multi-step requirement. The planning inventory reserves both prior Pro banks. Fresh source code and data files have distinct wave numbers.

Wave 90600 made 120 successful Odin requests. The last response followed the penultimate one by 60.7 seconds. Of 118 structurally valid cases, 72 reached the teachers, 45 passed the independent solutions and editorial votes, and 36 reached blind review. Reviewers retained 15. A further hold on 5436 concerns unspecified cash sales in the operating cash flow calculation. Joint replay retained earlier overlap decisions and `dry90602.log` verified 14 additions. The prior 120 attempts yielded the same net number, despite the improved structural success rate. Difficulty and false assumptions merit attention before scaling.

At 02:52:40 CET `handoff90602.py` superseded the idle 90283 wrappers after checking the replay and wrapper identities. Round 136 now combines 37 candidates (nine standard MMLU and 28 Pro). Follow `publish90602.log` and `track90602.log`. Round 135 remains on the original 90487 controller. `check90604.py` checks the staged screen against 23 expected parent-child pairs.

Round 135 staged screen 5b54d4fab083 at 02:54:09 CET. The independent checksum and slot replay in `check90604.log` confirmed 23 of 23 unflagged translations paired with their expected English parents. This does not yet establish stable publication.

### Round 134 publication and Faroese overlap on 20 December

Round 134 reached 455,839 provisional UIDs under snapshot f23b068e7b5a. The expected 16-row tracker failed its identity check. `reconcile90615.py` found 14 additions (five MMLU and nine symbolic translations) and two losses, for a net gain of 12. The two missing new Faroese translations in positions 237 and 413 each had a reciprocal nearest match to an earlier admitted Faroese item with cosine over 0.90. Their names and wording contributed to high similarity even though the arithmetic differed. Keep the existing cutoff.

The pre-staged round 135 still contains these two pairs. After the 37 new round 136 registrations completed, `withdraw90615.py` excluded exactly the two conflicting new UIDs from the round 136 projection. `withdraw90615.log` confirms two withdrawals. This supersedes the earlier eleven-row projection in 90480 for live screening. The original source and proof receipts remain intact. `verify90616.py` checks staging for the 37 new placements, absence of the withdrawn UIDs and both prior rows. The updated tracker in `track90602.py` requires the older pair in the next stable manifest and counts restorations separately from new work.

### Overlapping intake for round 137

The 90610 trial selected 120 distinct slots in 20 courses, reserving 90270, 90280 and 90600. The collector began screening the first 48 responses at 02:56:57 while generation continued. Six passed editorial and independent solution checks from 46 structurally valid cases, 21 sent for dual review, 12 dual approvals and 11 blind reviews. The verdict was available by 02:59:04. At 03:03:41 one request for slot 5369 was still in flight. `flush90617.py` verified the waiting collector and completed first group, retired only that idle collector, and preserved the first 119 responses in `snapshot90617.data`. This supersedes the original wait for a 72-row second group. Keep any later receipt for slot 5369 separate.

Of the next 71 responses, 67 passed structural checks, 45 reached both models, 25 passed, 22 reached blind review and 12 were retained. Response order is confounded with task mix. The joint replay preserved every earlier overlap decision, and `dry90614.log` verified all 18 selections. `next90614.sh` queues both groups for round 137 behind 136. Check `track90614.log` for actual publication. At 03:06:35 CET the stable total remained 455,839 with 85 additions and two losses over the preceding hour.

### Three-group intake on 20 December

Before registration, the 90614 installer was corrected to pin the immutable snapshot90617.data and flush procedure instead of hashing the outstanding producer's mutable output. The first 119 ledger entries must still match. Replay in dry90618.log preserved all 18 selections. At 03:13:44 the prior producer was still waiting for its last request.

Wave 90620 used 39 concurrent Odin calls to leave one place for the prior request. A 180-second outer deadline includes time spent in the shared limiter. Slot 4330 ended without an HTTP response after 140.96 seconds in the request itself. The other 119 returned HTTP 200 with no 429 responses. Three groups of 40 began screening at 03:09:14, 03:10:06 and 03:11:18 CET. The first two overlapped generation. Among 117 structurally matched rows, 86 passed initial screening, 51 passed both teachers, 39 reached blind review and 16 passed. Sixteen from 120 attempts compares with 18 from 119 completed drafts previously. The task mix changed and this does not establish a quality gain.

At 03:13:41 CET handoff90625.py superseded the idle 90614 wrappers after the 488-case overlap replay and verification of 34 distinct additions. Round 137 will register the prior 18 via install90614.py and 16 via install90625.py. Follow publish90625.log and track90625.log. These are pending additions.

At 03:14:15 CET round 136 staged ef9ce49ef873. The checksum and identity check in verify90616.log confirmed all 37 new positions without lexical flags and both prior Faroese rows present. Neither conflicting addition was present. Check the subsequent semantic publication before counting either recovery.

### Slot targeting and rationale trial on 20 December

At 03:18:51 CET snapshot 5b54d4fab083 reached 455,862 provisional rows. The tracker confirmed exactly 23 Nordic additions and zero losses. At 03:21:28 the trailing 30 minutes added 37 and lost two, or 70 net rows/hour extrapolated. Round 136 consumed its staged screen at 03:20:38 and the round 137 wrapper then registered both batches totaling 34. Registration is excluded from publication counts.

Wave 90630 reserved all earlier banks and excluded unresolved slot 5369. The 120 targeted numeric prompts returned 114 drafts and six transport timeouts. Of 109 structurally usable items, 61 cleared initial screening, 39 passed the automated solve/review stage, 28 reached blind review and 18 were kept. All 18 passed joint replay against 488 prior decisions and the installer dry run. Transport Phenomena contributed seven from 16 attempts, while Physics contributed zero from 16. Small course samples limit generalization.

The separate 90640 pilot reserves the full 90630 plan. Its prompt90636.py rewrite removes conflicting numeral instructions and asks for only the correct derivation because several prior rejections involved inaccurate discussion of distractors. Prompt construction shrank from 3,275 to 1,901 source characters. This is not a measured token reduction. The original model settings, shared quota, two independent Gemma checks and blind review remain in place.

At 03:27 CET the short pilot returned 39 drafts and one timeout. Of 32 structurally usable drafts, 17 reached both models, 13 passed, 10 reached blind review and six were retained. The valid drafts averaged 375 input tokens and 2,240 completion tokens versus 617 and 2,915 for 90630. Both yielded 15% retained per planned question. Five short-prompt drafts violated plain decimal syntax, so prompt90646.py explicitly restricts the representation for future trials. This revision has only been compile tested. The shared ledger during these batches recorded 154 HTTP 200 responses and seven calls without responses, with no 429s.

Joint replay 90644 preserved all prior decisions across 512 cases. Dry runs dry90635.log and dry90645.log verified 18 and six unique additions. The active round 138 wrapper next90645.sh waits for round 137 to consume its screen before running the two installers and then round90635.sh. Audit90645 (audit90645.sh) checks the exact 24 identifiers. At 03:27:29 the stable rolling hour remained +68 and −2, or 66 net. No pending rounds are included.

### Plain decimal trial on 20 December

The late response for 5369 is now recorded as a draft in draft90610.data. It remains outside the immutable 119-row input, unreviewed and excluded from reuse. With the old producer gone, 90650 restored the shared 40-call concurrency ceiling. The 80 requests in three groups of 30, 30 and 20 yielded 78 drafts and two timeouts without any HTTP 429. The second group entered screening at 03:29:53 CET, two minutes before the final group. Of 75 structurally valid rows, 40 reached the dual model checks, 24 passed, 17 reached blind review and nine were retained. The final yield of 11.25% fell below both prior trials despite improved structural survival.

No draft failed the decimal syntax guard. diagnose90656.py verified that three rows failed option normalization because key() collapses decimal placement or signs. For example, 2.45 and 24.5 collided. The compiled follow-up prompt90656.py asks for distinct digit sequences. It has not yet been tested on generated rows. Keep the existing normalization gates.

At 03:34:10 CET handoff90655.py superseded the idle 90645 wrappers after joint replay preserved every previous decision and dry90655.log verified the nine additional positions. Round 138 now uses next90655.sh and audit90655.sh with 33 expected additions across seven groups. This supersedes the earlier 24-row expectation. The stable manifest remained 5b54d4fab083 at 03:34:18. gaps90656.py checked all 446 task and mode counts against the verified manifest, finding 44,492 outstanding slots across 185 task names including 19,297 EuroEval slots.

### Distinct digit sequences on 20 December

Round 136 published ef9ce49ef873 at 03:38:49 CET. The tracker confirmed exactly 37 new MMLU and MMLU-Pro rows plus two restored Faroese translations, with neither withdrawn addition present and no losses. The stable manifest reached 455,901 provisional rows, leaving 44,453 open. The 03:38:56 rolling hour gained 74 net rows. The next staged file 96434daf11ce passed verify90666.py for all 34 positions and flags.

Wave 90660 tested prompt90656.py on 60 fresh slots in six quantitative courses, in three groups of 20. All calls succeeded. One stem failed and no options failed. Of 59 structural passes, 42 reached automated review, 24 passed it, 19 reached blind review and 13 were retained. This is 21.7% per planned question and 68.4% per blind review, with a different course mix from 90650. Joint replay preserved the previous 521 decisions and the installer dry run verified 13 distinct rows. Round 139 is queued via next90665.sh and audit90665.sh after round 138 consumes its screen. The 34, 33 and 13 pending additions are excluded from the stable count.

### Replication across courses on 20 December

Round 137 consumed 96434daf11ce at 03:40:39 CET. The round 138 wrapper registered 18, six and nine items. verifywait90676.sh waits for its stage to verify all 33 positions against the checksum. During the transition the first two 90670 groups waited for the matching immutable reader bank. Both resumed with bank 96434daf11ce. Stale bank fallback remains disallowed.

The same digit sequence prompt on 60 fresh slots produced 59 drafts, one transport timeout, one length hold and no duplicate option failures. reject90677.py replayed the recorded preliminary thresholds. Of 58 structural passes, 29 crossed only the lexical threshold, eight crossed both and one crossed only the semantic threshold. Twenty proceeded to the models, ten cleared the automated solve and review stage, nine reached blind review and six were retained. Math contributed three of 20 planned, Physical Chemistry two of ten and college computer science one of five. Across 90660 and 90670, 19 of 120 planned and 19 of 28 manually reviewed were retained. The high first-trial yield did not replicate. The largest observed difference was preliminary clearance, 42/59 versus 20/58. Course and prompt effects cannot be separated from these two samples.

At 03:45:53 CET handoff90675.py superseded the idle 90665 wrappers after 540-case joint replay and dry-run verification. Round 139 now uses next90675.sh and audit90675.sh to check 19 expected rows including the previous 13. The stable rolling hour remained +74 at 03:45:54. The 34, 33 and 19 pending rows remain outside that total.

### Context-dependent problem trial on 20 December

Wave 90680 assigned a distinct setting and problem constraint per request. The 60 calls yielded 59 drafts and one timeout. One stem failed, 38 of 58 cleared initial screening, both models passed 15 and blind reviewers retained nine. reject90686.py counted 15 lexical threshold crossings including two that also crossed the semantic threshold, down from 37 in 90670. The other holds were four semantic only and one additional filter.

match90686.py identified 50 requests per batch with matched course counts in Math, high school mathematics, Physics and Physical Chemistry. The prior and new batches sent 13 and 31 to the models, seven and 14 to blind review, and retained five and nine. Manual reviews per retained item rose from 1.40 to 1.56. The different topics and slots preclude a causal claim. Across the extra ten elementary mathematics requests zero survived. prompt90686.py is a compile-tested follow-up addressing missing sampling assumptions and unsupported necessity claims, not used in 90680.

At 03:52:47 CET handoff90685.py superseded the idle 90675 wrappers. Replay preserved 540 previous decisions and dry90685.log verified nine new positions. Round 139 now uses next90685.sh and audit90685.sh to track 28 expected additions. The stable manifest remained at 455,901 with +74 net in the trailing hour. Rounds 137 through 139 have 34, 33 and 28 expected additions respectively outside that total.

### Assumption and explanation trial on 20 December

At 03:54:25 CET 6800f2ee7275 was staged for round 138. verify90676.log confirmed the checksum and all 33 expected positions with no lexical flags. Round 139 has a corresponding watcher in verifywait90696.sh.

Wave 90690 tested prompt90686.py on eight subjects. The quota ledger recorded 61 successful HTTP responses for 60 drafts, including one retry. One length failure and three stems containing text after the question mark left 56 candidates. Of those, 38 passed preliminary screening, 17 passed the initial dual-model stage and 12 reached manual review. Six survived including two Business rows. The changed mix prevents attributing the decrease from nine to six solely to the prompt. prompt90696.py explicitly puts conventions before the final question. This follow-up has been compile tested only. The 555-case joint replay preserved all prior decisions. dry90695.log verified six distinct additions and next90695.sh and audit90695.sh queued them for round 140.

At 03:58:57 CET round 137 published 96434daf11ce. delta90696.py verified exactly the 34 expected new rows with zero losses. The stable total reached 455,935 with 44,419 slots remaining. At 03:59:07 the trailing hour added 96 with no losses. The 33, 28 and six rows in rounds 138 through 140 are still pending.

### Reclaiming unused targets on 20 December

For wave 90700, reclaim90700.py supersedes blanket reservation of every banked line for the eight completed banks 90270, 90280, 90600, 90611, 90612, 90621, 90622 and 90623. Continue to exclude actual placements, line 5369, every retained or joint-replayed candidate and all banked positions in later pending waves. check90706.log confirmed 381 released positions. All 60 selected positions were previously attempted without a retained candidate. Each received a new question and the full independent review process. The installer rechecks occupancy and pins the historical verdicts and reservation code. Reserve the new wave separately for later plans.

All 60 calls succeeded and passed structural validation with prompt90696.py. Of those, 43 cleared preliminary overlap screening, 23 passed initial automated review, 16 reached blind review and ten were retained. All 555 historical overlap decisions were preserved in the 565-case replay. dry90705.log verified ten new positions. At 04:05:03 CET handoff90705.py superseded the idle 90695 wrappers. Round 140 now uses next90705.sh and audit90705.sh for 16 expected additions including the previous six. The stable manifest remained at 455,935 with 96 net additions in the preceding hour. Rounds 138 through 140 have 33, 28 and 16 pending respectively.

### Second recovered-slot trial on 20 December

reclaim90710.py extends reservations to all 60 positions from 90700. check90716.log verified 321 still available from the earlier banks, with 54 selected alongside six other open positions. Wave 90710 produced 60 drafts from 60 successful requests. One stem failed. Of 59 structural passes, 40 cleared initial screening, 19 passed the two models and 14 reached blind review. Eleven were retained including three each in Economics and college mathematics. Heat Transfer yielded zero of ten. Both recovered-slot trials together retained 21 of 120 requests after 30 blind reviews.

Joint replay preserved 565 prior decisions. dry90715.log verified 11 new positions. At 04:10:12 CET handoff90715.py superseded the idle 90705 wrappers. Round 140 now uses next90715.sh and audit90715.sh for 27 additions. Reserve all 90711 through 90713 banks for subsequent trials. The 04:10:14 stable count remained 455,935 with +96 in the preceding hour. The 33, 28 and 27 expected in rounds 138 through 140 are pending. neighbors90716.py found all 33 expected round 138 identities in the completed semantic search report. This does not establish publication.

### Third recovered-slot trial on 20 December

reclaim90720.py reserves all previous banks and the complete 90710 plan including its rejected stem, retaining the explicit recovery exception for the eight completed banks named above. check90726.log verified 46 recovered openings among 60 requests. All returned drafts. Two stems failed and 38 of 58 cleared initial screening. Of 17 automated passes, 13 reached blind review and seven were kept. Economics contributed three, Math two, econometrics one and Machine Design one. High school mathematics and statistics yielded zero. Across the three trials 28 of 180 were retained from 43 manual reviews. Reserve the full 90720 plan for later waves.

Round 139 staged 628f326a964d at 04:14:32 CET. verify90696.log confirmed its checksum and all 28 expected positions. The 583-case replay preserved all 576 earlier decisions and dry90725.log verified seven additions. At 04:15:31 CET handoff90725.py superseded the idle 90715 wrappers. Round 140 now uses next90725.sh and audit90725.sh with 34 expected rows. At 04:15:32 the stable count remained 455,935 with +96 in the preceding hour. The pending rounds 138 through 140 account for 33, 28 and 34 expected rows.

### Fourth recovered-slot trial on 20 December

At 04:19:06 CET snapshot 6800f2ee7275 published exactly 33 expected additions and no losses, verified by delta90736.py. The stable total reached 455,968 with 44,386 slots open. Round 139 consumed 628f326a964d at 04:21:01 and round 140 registered 34 rows. verifywait90736.sh will check the staged identities.

check90736.log confirmed that 39 of 60 targets in 90730 came from recovered openings. All 60 requests yielded structurally valid drafts. Of those, 41 cleared initial screening, 24 passed initial automated review, 17 reached blind review and seven were retained. Math contributed three, high school statistics two, classical mechanics and high school microeconomics one each. Astronomy and Thermodynamics yielded zero. Across four trials 35 of 240 were retained from 60 manual reviews. Several holds involved insufficient difficulty. prompt90736.py is a compile-tested follow-up asking for a second meaningful constraint when the answer follows by direct substitution.

The 590-case joint replay preserved every prior decision. dry90735.log verified seven additions. Round 141 was queued via next90735.sh and audit90735.sh. Reserve all 90731 through 90733 banks for future trials. At 04:21:45 CET the trailing hour gained 106 with no losses. Rounds 139 through 141 account for 28, 34 and seven expected additions outside the stable count.

### Difficulty instruction trial on 20 December

Wave 90740 tested prompt90736.py. check90746.log verified 55 recovered openings among 60 targets. The ledger recorded 60 HTTP successes and one timeout including a retry. There were 59 drafts, 56 structural passes, 36 initial screening passes, 16 dual model passes, 15 blind reviews and ten retained questions. College physics contributed three. All three manually reviewed high school mathematics questions were held. The changed course mix limits comparison to 90730. Across five recovered-slot trials 45 of 300 requests were retained after 75 manual reviews. Reserve the full 90740 plan in subsequent trials.

The 600-case replay preserved all 590 prior decisions. dry90745.log verified ten new positions. At 04:28:34 CET handoff90745.py superseded the idle 90735 wrappers. Round 141 now uses next90745.sh and audit90745.sh for 17 expected rows. neighbors90746.py found all 28 expected round 139 identities in its semantic search report. The stable count remained 455,968 with +106 in the preceding hour at 04:28:36. Rounds 139 through 141 have 28, 34 and 17 pending respectively.

### Further slot recovery on 20 December

reclaim90750.py extends the completed bank recovery rule to 90631 through 90633, 90641 and 90651 through 90653 after round 138 was verified. Earlier actual placements, retained items, replayed candidates and pending banks remain excluded. check90756.log verified 310 recovered openings across all 15 completed banks of which 52 were selected. Reserve the full plan90750.json in subsequent waves.

Wave 90750 returned 60 drafts from 60 successful requests. Of 59 structural passes, 38 cleared initial screening, 15 passed the models, 14 reached blind review and nine were retained. High school mathematics contributed three, Math, Transport Phenomena and college physics two each. Electric Circuits yielded zero. Across six trials 54 of 360 were retained after 89 manual reviews. The 609-case joint replay preserved every previous decision and dry90755.log verified nine new positions.

At 04:35 CET handoff90755.py superseded the idle 90745 wrappers. Round 141 now uses next90755.sh and audit90755.sh for 26 expected additions. Round 140 staged cab6f843fef8 at 04:34:59 and verify90736.log confirmed all 34 expected positions. The stable count remained 455,968 with +106 net in the preceding hour. Pending rounds 139 through 141 comprise 28, 34 and 26 respectively.

### Seventh recovered-slot trial on 20 December

Round 139 published 628f326a964d at 04:39:32 CET. delta90766.py verified exactly the 28 expected additions and no losses. The stable count reached 455,996 with 44,358 open. Round 140 consumed cab6f843fef8 at 04:41:22 and round 141 registered 26 rows. verifywait90766.sh checks the staged positions.

Wave 90760 used 46 recovered openings among 60 requests. The ledger recorded 60 HTTP successes and one timeout including a retry. There were 59 drafts, 58 structurally usable, 42 initially clear, 20 dual-model passes, 18 blind reviews and 11 retained. Joint replay held position 1888 in 90762 at lexical similarity 0.213548 against the 0.20 cutoff, preserving every prior decision. dry90765.log verified the other ten and next90765.sh and audit90765.sh queued them for round 142. Across seven trials 64 of 420 requests survived pre-publication checks after 107 manual reviews. Reserve the full 90760 plan. The trailing hour gained 95 at 04:41:57. Rounds 140 through 142 have 34, 26 and ten pending respectively.

### Eighth recovered-slot trial on 20 December

check90776.log verified 55 recovered openings among 60 requests in 90770. The ledger recorded 60 HTTP successes and one timeout including a retry. There were 59 drafts, 58 structurally usable, 37 initially clear, 20 dual-model passes, 15 blind reviews and eight retained. Optics and Physics contributed three each. Electromagnetics and introductory physics contributed one each. The 628-case replay kept every prior decision, including the 90762 hold at 1888. dry90775.log verified eight additions. Across eight trials 72 of 480 requests survived pre-publication checks after 122 manual reviews. Reserve the full plan90770.json going forward.

At 04:48:54 CET handoff90775.py superseded the idle 90765 wrappers. Round 142 now uses next90775.sh and audit90775.sh for 18 expected additions. neighbors90776.py confirmed all 34 expected round 140 identities in the completed semantic search report. The stable manifest remained at 455,996 with 95 net additions over the trailing hour. Rounds 140 through 142 have 34, 26 and 18 pending respectively.

### Ninth recovered-slot trial on 20 December

At 04:56 CET check90786.log confirmed 58 reused slots among 60 requests. Wave 90780 produced 58 structurally usable items, 35 initial passes, 12 dual-model passes, eight blind reviews and five retained after joint replay. The three manual holds concerned slide geometry, steam volume and mixture stability. The 90785 installer dry run verified all five and handoff90785.py superseded the waiting 90775 wrappers. Round 142 now expects 23 items. Round 141 had all 26 planned identities in screen4052.tmp. Snapshot 139 still showed 455,996 provisional placements and 95 net additions over the trailing hour.

Use yield90788.py 90774 to compare usable drafts, blind reviews and joint clearances across the first eight recovered-slot trials. Match blinded records by line within wave and overlap records by UID. The totals were 468, 122 and 72 respectively. The 72 include 15 of 21 manual reviews in Math. Joint clearance precedes publication.

Continued in the [round 140 review](mimir-benchmax-c-round140.md).
