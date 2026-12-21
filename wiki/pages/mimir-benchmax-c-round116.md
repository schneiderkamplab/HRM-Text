---
type: Plan
title: Mimir BenchMax C round 116 review
description: Publication checks and independent review of new MMLU and English logic questions.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-19
confidence: high
---

# Mimir BenchMax C round 116 review

This continues the [round 110 review](mimir-benchmax-c-round110.md) under the [Set C plan](mimir-benchmax-c.md). Paths below are relative to `logs/analysis/mimir-benchmax-a-v1/set-c`.

## Registration on 19 December 2026

Retry58386 installed the 37 additional Pro selections after gate58380. Check both screen.py and confidence_now.py for these two gates. The 116 rows are eligible for screening at the next snapshot. They are not yet published. Round 116 lexical snapshot 08058e2f08a7 predates these edits.

Recover58385 restored 58319 using the ambiguous-neighbor hold and kept the failed near log separately. Two independent assistant reviews agreed to retain 2330 and hold 8386. Joint58390 caught the repeated twill question 60111/7538 against 58240/8003 at cosine 0.907. Omit wave 60111. Joint58391 had no alerts across 518 MMLU rows. Cross58391 then checked all 116 Pro selections against each other and those 518 rows, with no holds. Preflight58391 registered five selections.

## English logical reasoning

The five lanes of ../logic61000/draft.py wrote 2,560 attempts at temperature 0.8. Each lane used one local generator endpoint. Logic61000 retained 2,355 structurally eligible drafts. These use provisional source identifiers. Assign production slots by matching length and answer label after manual review. Preserve the actual author in the review evidence. Only unoccupied or rejected LogiQA slots are eligible.

Launch61000 runs screen61000, including near58369 and lexical checks, before review61000. The four nonauthor reviewers must independently solve and approve. Check61000 reports queue completeness and view61000 verifies the receipts. The first 228 screened questions received 11 unanimous passes, of which the assistant retained 6100305 and 6100425. The others have documented holds.

The initial rewrite parser classified Markdown-wrapped JSON as invalid. Children61000 uses repair61000 to parse rewrites, including those with outer JSON fences, only for rows routed to repair. It verifies author and parent, rejects unchanged items, and creates a new bank at parent wave plus 100. The first two repair banks held 66 and 68 candidates for fresh screening. Never transfer reviewer votes from the parent.

## Slot assignment and review diagnostics on 19 December 2026

Assign61050 uses one-to-one minimum log length distance among rejected LogiQA slots with matching labels and allowed lengths. Compare each new question with the prior 277 and retained peers before fitting. The first five retained items fit slots 612, 675, 798, 1058 and 1656 among 608 remaining eligible slots, within two tokens each. Test61053 replayed source drafts and repairs, checked all 1,914 stock positions, verified the five votes and keys, and preserved the 277 prior selections. Queue61053 waits for the round 117 lexical handoff under the manual lock. Continue61054 and watch61054 queue and monitor round 118. These five are not published yet.

All 19 original logic banks completed with 2,154 screened rows and 323 unanimous passes. The 19 child banks screened 656 of 674 repairs and approved 114. The children61000 message about 61043 reflects a nonexistent bank because lane four produced exactly three banks of 128. No fourth bank was expected. Diagnose61055 cannot distinguish network and parsing errors retrospectively for the 476 incomplete original reviews.

Echo61052 flagged 46 of 172 unanimous candidates from 12 batches for inspection. It identifies copied wording, explicit conclusions and forced alphabetic constraints. Trial 61200 uses new prompts, filters these flags before model review, normalizes outer JSON fences on repairs and separately logs request, response envelope and formatting failures. Of 1,280 attempts, 1,137 passed the initial filters. On the first three complete banks 61200, 61210 and 61220, 35 final failures were solve format and 12 were response envelope, out of 353 screened rows. There were no final request failures in this sample. The comparison does not isolate a single change.

Joint61056 flagged 60601/12294 against 58330/1232 and 60071/2704 against 58816/2711. Omit the former member of each pair. Joint61057 passed 558 MMLU rows with no alerts.

## Faster proof loading and trial totals on 19 December 2026

Round 116 still used the original parallel4050 launch. At 18:12 CET workers had spent over eleven minutes on startup, with repeated Weka waits, growing read counters and directory handles on the large Set C working directory. Fastproof61058 uses the same interpreter in isolated mode with direct top-level module lookup and calls the unchanged parallel4050.main. Both spawned and in-process probes returned identical proof mappings for gate1692 (three matches) and gate60119 (zero on the earlier snapshot). Probe61058 records their digests. The pending round57371.sh and round61054.sh launchers use this entry point for rounds 117 and 118. Their original files have the .before61058 suffix. Full publication timings remain unverified.

Preflight61057 completed dry replay of 40 MMLU selections. Cross61057 found no alerts among 558 MMLU and 116 Pro rows. Joint61059 held wave 60056 slot 13066 against 58151 slot 13105 (cosine 0.913). Preflight61060 excludes that one-row wave.

The complete 61200 trial screened 1,051 rows and produced 164 machine approvals. The final 128 incomplete reviews included 96 formatting failures and 32 response envelope failures. Its ten repair waves screened 355 revisions and approved 57 by model consensus. Child rows still require independent assistant review and joint screening. These are counts of candidates, not filled slots.

## Follow-up on 19 December 2026

Batch61063 retains the six survivors of the initial 44 across 58100–58114. Cross61060 flagged Pro slot 5751 against MMLU 60033/4158, so the new preflight excludes the latter and rechecks 575 MMLU alongside 116 Pro. Discarded setup 61062 failed the exact wave list check before launch.

Launch62000 started 120 waves with two variants for 6,103 eligible slots after excluding prior selections. Feed62000 removes the random initial-letter prompt, requests a complete question about a concrete application and discourages shared roots and causal overreach. All five generator endpoints had queued requests during startup. Early62000 overlaps small-model checks with screening. This does not establish sustained saturation or improved final yield.

## Selection and replay on 19 December 2026

Joint61063 and Cross61063 passed 575 MMLU and 116 Pro. Joint61064 flagged 60691/7061 against 58284/7242 at 0.751 cosine. The entire two-row wave was withheld. Cross61065 flagged 60712/1392 against Pro 1387 at 0.224 lexical similarity. Joint61067 passed the 578 remaining MMLU selections. Publication remains separate.

Assign61061 matched 26 new English LogiQA items with the five earlier pending slots reserved. Raw61061 verified 26 against the source banks. Queue61061 waits for 61053 installation and repeats the gate tests before installation. Three assistant reviewers retained another 22 of 170 four-vote survivors across 26 waves. Assign61066 reserves both earlier batches for matching and Queue61066 requires parent and child replay for repairs. Ahead62000 claimed 40 completed generation waves for independent CPU preparation and screening. Tail62000 claimed none because the normal supervisor had already claimed the eligible queues.

## Parallel Pro and logic trials on 19 December 2026

Cross61067 passed all 694 selections. Raw61066 verified 19 of the 22 retained logic items after matching, pending installation after 61061. Joint61068 flagged MMLU 62031/998 against 58130/1025 and 62004/13975 against 58154/14032 and 60704/13888. Withhold both new waves. Joint61069 and Cross61069 passed 586 MMLU and 116 Pro. All seven additional replay scripts passed.

Start61400 launched 1,280 fresh authored logic attempts with fewer template scenarios and explicit instructions to distinguish new evidence from given premises. Children61400 processes revised candidates with new identities. Start63000 samples 5,902 MMLU-Pro slots from the earlier pool excluding the 116 selections. Banks63000 uses attempt 5, preserves author and target slot, checks all options and the correct key under four permutations, then atomically links banks of up to 128. Proearly63000 starts both small reviewers in parallel with Screen63000. Pipeline63000 requires completed allopts files before Proconsensus63000 uses their fingerprinted checks. Revisit63000 validates revisions and sends them through screening and fresh uncached reviews. View63000 checks unanimous decisions and repair ancestry before manual review. Counts of generated records include failed attempts and cannot be used as publication totals.

## Partial wave recovery and second Pro pass on 19 December 2026

Joint61070 flagged 62033/9564 against 60002/12344. Joint61071 and Cross61071 passed 590 plus 116. Joint61072 flagged 62081/358 against 53214/248 and 62069/6637 against 58114/6592. Trim61074 kept the original unregistered 62069 evidence under .before61074, excluded only slot 6637 at manual export, verified exact agreement on both remaining lines and reran within-wave checks. The single-row 62081 wave was excluded. Joint61074 and Cross61074 passed 593 plus 116 and dry replay passed both incremental waves. This preserves the two nonconflicting selections.

Attempt 6 in ../pro63200 assigns the same 5,902 available slots to a different author from attempt 5. GLM takes the earlier Gemma slots and Gemma takes Qwen and GLM slots. The two Qwen endpoints were still busy with attempt 5 and reviews. Pipeline63200 uses the same permutation and consensus tests. Replay61076 reconstructs selected questions from saved generation records and rejects repeat slots across waves. It verified six assistant selections from 32 four-vote survivors in waves 63000–63008. The raw source files are still growing, so verify final provenance before gate installation.

## Source verification and recovery on 19 December 2026

Raw61075 passed 16 matched LogiQA selections. Banks63000 stopped at the permutation assertion after 32 complete banks. Recover61077 resumed from 4,096 unique banked slots, held slot 2287 for a line break and reran validation on remaining records. The 5,902 recorded attempts yielded 34 full banks plus 125 rows in bank 63034, or 4,477 structurally valid candidates. The original reviewer and screening processes continued.

Joint61076 cleared the six Pro selections against 593 MMLU and 116 earlier Pro. Test61076 verified raw records from finished generation lanes, source replay, prior identity and mutation tests. Queue61076 waits for the 117 handoff under the writer lock. Joint61079 flagged 62044/26 against 54602/2306 and 62083/6908 against 60028/6870. Both were single-selection waves. Launch61080 excludes them and includes the six additional Pro rows in the cross-task check.

Launch64000 uses 6,061 unreserved short MMLU slots twice with subject-specific generation instructions. Repair responses strip JSON fences and reject edits changing only the rationale. Generation began on all five endpoints. GLM concurrency is 72 for this stream during concurrent Pro generation.

## Combined Pro and MMLU screening on 19 December 2026

Cross61080 passed 733 selections. The 17 incremental MMLU dry replays completed. Raw61082 verified two additional logic selections after reserving the 343 earlier slots. The Pro pass with alternate authors produced 5,128 distinct structurally valid candidates, including 1,215 slots absent from the first pass. Combined coverage reached 5,692 of 5,902 attempted slots before overlap and quality checks. Run63400 targets the 210 remaining slots only, with length-specific instructions and attempt 7.

Superseded trials. Joint61081 flagged Pro 6323 against 2290. Test61083 found active unflagged pro-extra slots 6508 and 6204, so neither can be replaced. Joint61084 held 3517 and 4659. Merge61085 excluded these conflicts, but Test61085 exposed a replay mismatch caused by sorting within-wave selections by slot. Merge61086 restored queue order. Sorting both artifacts by line confirmed identical records. Joint61086 passed 753 selections (611 MMLU, 116 earlier Pro, six Pro in 61076 and 20 in 61086). Test61086 verified the 20 generated items, including raw source records and checks for altered decisions, displaced prior IDs and changed prompts. Queue61086 waits for gate61076 installation. Publication counts remain separate.

## Short and long Pro slots on 19 December 2026

Attempt 7 passed structural screening for 145 of 210 uncovered slots. Of the 65 failures, 28 missed length requirements, 22 failed generation, nine had bad choices, four failed rationale checks and two failed stem checks. Attempt 8 generated another 45 structurally valid drafts from the 65, leaving 20 of the initial 5,902 without a structurally valid candidate. These figures measure format coverage only. The first 145 yielded just one original four-reviewer survivor, which failed manual review. Run63800 revisits 5,718 slots excluding available prior assistant selections and active unflagged non-Pro sources. It varies reasoning patterns and avoids recurring examples identified in the holds.

Joint61087 flagged 64002/3239 against 54601/1969. Cross61089 passed 758 combined selections after excluding 64002. Cross61090 passed 770 including another 12 MMLU. Probe61088 verified the isolated direct loader against 446 profiles, 500,354 slots and matching stage consume code. Future rounds 117 and 118 invoke the same screen.py through direct57342 with the regular interpreter to reduce shared directory lookup time. The existing stage and publication workers were left running.

## Additional screening on 19 December 2026

Joint61091 held Pro slots 6376 and 2730 for overlap with Pro 2165 and 1523. Replay61092 validates authors and answer coverage across attempts 5–9. Joint61092 passed 784 combined selections after removing both, and Test61092 verified all 14 incremental records including mutation controls. Joint61093 flagged MMLU 64029/210 against 58299/142. Trim61094 preserved the unregistered originals and retained slot 592. Joint61094 and Cross61094 passed all 635 MMLU and 156 Pro. The seven incremental dry replays completed. Wait for 117 lexical publication before gate installation.

Science65000 targets 1,280 fresh English ARC drafts from 128 themes and ten reasoning forms. The two Gemma generation lanes yielded 248 and 250 structurally eligible drafts. Arc_author28.render enforces label formatting, length and parallel options. Screen61000 precedes Review65000, and repair65000 checks revised questions against parent identities. Only four-vote survivors may proceed to independent review. This run has no publication approval yet.

## ARC review and duplicate checks on 19 December 2026

Joint61095 found two conflicting single-selection MMLU waves, 64108/6946 against 55024/1912 and 64114/14036 against 58154/14032 and 60704/13888. Joint61096 and Cross61096 passed 650 MMLU plus 156 Pro. Registration is separate.

All ten original science65000 waves completed. Among 606 screened questions there were 159 unanimous model approvals, 28 assistant approvals and 21 retained by Assign65051 against the 404 prior projected questions and each other. The 186 screened repairs yielded 54 unanimous approvals and 17 assistant approvals. Queue65052 reserves the original selections when screening repairs. Replay65050 reconstructs the raw banks and verifies screened queues, authorship, solution permutations, four votes, label and review coverage. Install65050 tests existing ARC assignments and rejects mutated votes before allowing registration. Science65200 uses the same science themes with ten alternate reasoning forms, explicit controls and checks for equivalent options. All five generation lanes completed 256 attempts each.

## ARC label constraints on 19 December 2026

Assign65051 retained 21 originals after cross-wave checks. Test65051 failed the strict assignment count because only three of eight B keys still fit the label quota. No live installation occurred. Queue65052 stopped after its prerequisite exited. Assign65052 retained 12 of 17 manually approved repairs against the prior 404 rows and 21 pending originals. Quota65053 supersedes those two handoffs and simulates the unchanged projection on all 33 candidates. It fits 22 while preserving answer order and all previous assignments, with 11 held. Queue65053 repeats the source and mutation checks before any registration.

Joint61095 excluded 64108 and 64114 after three pairwise alerts. The 10 remaining waves in Launch61096 passed dry replay. The combined 806 includes 650 MMLU and 156 Pro. Counts are pending publication.

The archived answers and holds for 58100–58114 total seven assistant approvals and 37 holds. Six of those approvals survived joint screening. Test65053 verified 404 prior ARC assignments plus 22 additions. Capacity65251 found room for only three A and 21 D answers under the remaining quotas.

Launch66000 started 12,038 MMLU attempts over 6,019 slots with two variants and explicit checks on distractor specificity and quantitative assumptions. The GLM client limit increased to 144 and the early Qwen MoE limit to 160. All five generator endpoints had waiting requests during startup. Review demand depends on completed candidate banks.

## Joint checks and ARC allocation on 19 December 2026

Assign65252 retained 32 of 36 assistant selections across ARC originals and repairs. Quota65253 fits 11 after the previous 22, using the last three A and eight D positions. Only 13 D positions remain in this projection. Science65400 targets those positions before screening, without modifying an existing row. Blind65400 shuffles options again for assistant review and converts displayed letters back to the original key, holding disagreements. The final projection must still pass quotas, replay, and uniqueness.

Joint65055 found four alerts involving three newer MMLU rows. Trim65057 retained 64054/3608 while excluding 64054/13925. Cross65057 and Cross65058 found that both 64047/4748 and 64718/4818 overlap prior Pro row 1387. Launch65060 excludes both, plus 64061/7471. Joint65060 and Cross65060 passed 657 MMLU and 156 Pro. Joint65056 held three of 27 proposed additional Pro rows. Joint65061 passed 837 combined rows including the other 24, and Test65061 verified source replay and mutation checks. These figures are pending publication. Boot68000 started 5,689 more Pro slots after excluding previously selected slots and unflagged replacements. Replay68050 uses pass ID 10 for this batch.

Joint65062 flagged 66111/1016 against 58130/1025 and 66014/2228 against 64629/2194. Joint65063 passed the remaining 667 MMLU selections and Cross65063 found no holds across 847 combined selections including 180 Pro. This supersedes the earlier candidate totals only. At 19:09 CET the stable manifest remained b592325b4bc7 with 454,090 rows. Round 116 verification and round 117 staging both continued reading files.

## Throughput and source recovery on 19 December 2026

Probe65064 and Trial65064 resolved 571 local module paths and checked 446 profiles, 500,354 slots, matching stage inputs and the consume function. Run53224 now invokes the hash-pinned Direct57342 loader only for the isolated stage55053 command. This affects future invocations. The active round 117 builder keeps its original loader. Full timing remains unverified.

Joint65065 held 66029 and 66626. Cross65066 cleared 674 MMLU and 180 Pro together. ARC across 65400 and its repairs yielded 141 unanimous candidates, 26 assistant approvals, 19 overlap survivors and 13 quota fits in Quota65453. These checks do not count as publication. Launch69000 started two variants per 5,987 MMLU slots. Math65067 recovered 538 integer-answer NuminaMath training records after parsing failures in the earlier supplement pipeline. It checks pinned source hashes, record identity, validity flags, a single boxed answer and absence from the existing screen. Solve65067 requires five independent exact solutions and approvals with subject and difficulty agreement before assistant review. Additional joint overlap checks and source registration remain necessary.

## Incremental publication and monitoring on 19 December 2026

Superseded the Run53224 change above. Two hundred gates pin Run53224. Its original SHA-256 1e89491e95a1028f5bb3b436381b551bc3ea5b23b4852ea602a8779487fe879b was restored before installation. No historical pins were rewritten. Repository scripts/set_c_incremental.py and scripts/set_c_publish.py reuse source replays for supported MMLU gates. Private atomic JSON receipts depend on local import dependencies, reference content, pinned files and runtime versions. Unsupported gates run in full. Live and snapshot rows, flags, slot conflicts, global overlap and final manifest checks still run. SET_C_FULL_REPLAY=1 forces the original verification path.

Verify65074 compared all 251 gates exposing files. Mutate65075 checked cache corruption, changed reference content, altered pins, full replay and occupied slots. Compare65076 compared all 321 original and incremental proof results on the same live pair, identical across 1,187 entries with 250 hits and 71 full checks. Install65078 enabled this for proof rounds 117 and 118 and future staging via Stage55053. Preflight65080 confirmed that the staging entry point binds the cache. Round 116 proof and round 117 staging retain their previous behavior. End-to-end timing is still unmeasured.

Fit65070 matched 978 previously unused drafts outside their small source batches, increasing structural fits from 805 to 1,783 out of 1,961 usable drafts in a 20-wave sample. Rematch70000 uses the same originals with answer order for the new target, fresh overlap checks and a new review. Test65085 compared the parallel count-cache reader against the original on three waves, byte identical. Worker71000 uses it for subsequent builds. The reader pins an open descriptor across atomic replacement and still checks reference fingerprints before and after comparison. Cross65081 retained 701 MMLU and 180 Pro pending selections.

The generator report under generator-performance/report.md and its CSV files track recent author cohorts separately from published UID changes by task. Only cohorts with completed review are compared. Keep cohorts.json current when adding sources. Closed cohorts can still await joint checks and publication. Historical source volume alone does not establish a model advantage. The local CPU mirror runs scripts/set_c_generator_report.py with --interval 300. The scripts/set_c_control.py loop checks seven local serving endpoints, eight GPUs, generation, fit, overlap, model and assistant review queues, repair counts, joint logs and publication processes each minute. See pipeline-monitor/latest.json and history.jsonl. It applies bounded screening and review concurrency to new MMLU runs and can start the next 30-wave campaign in the reserved 72000–99000 series when queues and memory allow. Other task families and manual decisions still require separate attention. A controller pause file at pipeline-monitor/pause suppresses new actions, and pipeline-monitor/stop exits the loop. Neither interrupts existing work. The monitor is local to the node. First automatic refill 72000 verified 11,864 attempts and live requests on all five generation endpoints. No training change.

## Round 116 publication and generation balance, 2026-12-19

Round 116 completed all 321 gates in 5,877.89 seconds. Stable snapshot 08058e2f08a7 has 454,183 provisional rows, up 93, with 46,171 remaining. The long proof job kept reading files even while its log was quiet. Verify process I/O before treating a quiet proof as stalled.

For 72000, the two Gemma 31B endpoints finished in 138 and 142 seconds. Qwen and GLM needed approximately four minutes. The controller now sizes the next MMLU allocation using completed attempts per elapsed second on each endpoint with bounded lane weights and a queue penalty. Run 73000 launched 11,748 attempts with weights 5/5/2/2/2 in port order 18900, 18901, 18912, 18914, 18916. Live requests were verified on all five. This balances time per run. Use the separate generator report to check whether the resulting mix improves published yield. Combined lexical TF-IDF scores can shift with corpus size. Rerun joint checks after excluding flagged waves even for pairs previously below threshold.

## Pending round 118 additions, 2026-12-19

Cross65096 cleared 735 MMLU and 180 MMLU-Pro selections. Joint65098 flagged seven of 40 additional Pro selections. Joint65099 replayed the remaining 33 against the previous 915 without alerts. Test65099 passed its mutation checks, including a changed reviewer vote. Of the 33 Pro slots, 20 replace previously held rows. Queue65099 waits for queue65061 before registration.

The 538 pinned NuminaMath retries produced 43 unanimous five-model reviews with aligned difficulty and topic. Independent blind review of all 43 and strict matching to unused slots left three fits. The balls-and-boxes variant 4222 remains held for similarity. Slots 4157 and 4190 passed source checks, lexical and semantic neighbor inspection and the proof mutation test. Queue65255 waits for queue65099 and frozen65254 preserves the checked module. These counts describe pending selections and cannot be added to the published total before the manifest comparison.

## Round 117 handoff and screening, 2026-12-19

Stage-after-116 completed at 19:48:12 CET. The exclusive writer waited behind overlapping readers. Handoff65264 temporarily drained three dispatchers that held no screen lock. The lexical screen was published at 19:49:14, hash prefix 11f10e4bff81, with 467,248 lexically clear rows. All three dispatchers resumed at 19:49:15. This intermediate count precedes semantic and proof checks. Never reuse the process IDs in a prior handoff script.

Cross65258 cleared 760 MMLU and 213 Pro, followed by cross65262 with 782 MMLU and the same 213 Pro. The new Pro batch 68400 uses pass 12 for 5,649 slots with lane weights 3/3/2/2/2. All five generators produced requests. Its review replay is replay65263.py. The controller now decouples CPU-only screening from GPU congestion while retaining low-memory, endpoint health, model queue and manual queue limits. The previous coupling left 5,464 drafts waiting for matching. Simulated congestion, low memory, missing endpoint and downstream saturation tests passed. Eight workers were observed after the change.

## Response diagnostics and next Pro trial, 2026-12-19

A transport status includes invalid response formats as well as HTTP and completion failures. Of 1,462 primary decisions in MMLU 73000, 289 were incomplete. The cause cannot be assigned retrospectively from that status alone. The controller now embeds bounded per-model failure counters for request, model, finish and format stages into new MMLU reviewer clients. On format failure only, the single permitted retry restates the output format. Validation still requires the original vote or justified letter and rejects a second failure. Check65265 tested both clients including repeated failure. The first active batch using the new controller had not yet launched at 19:53.

In Pro 68200 the two Qwen lanes produced 201 errors across 946 attempts. The Pro 68600 trial uses 4/4/1/1/2 relative shares for Gemma, Gemma, Qwen, Qwen and GLM. It records separate output format and completion counters. Check65266 verified the Pro reviewer retry behavior. The local gate_launch65266.py waits for 68400 draft completion, healthy endpoints and reduced downstream queues. Review criteria and approval requirements remain unchanged. The semantic reader bank for round 117 became available before full semantic matching completed. Near75000 confirmed the new 11f10e4bff81 reference with 1,165,516 vectors.

## Joint review and prompt diversity, 2026-12-19

Joint65268 flagged five new stems, including an exact match to an earlier selection. Trim65269 preserved the original decisions and exported only the nonconflicting sibling in each of the five affected waves. The repeated checks passed with 805 MMLU and 213 MMLU-Pro selections. Cross65269 has no holds. Keep the final combined check even when each wave passed the separate inventory comparison.

The new controller uses separate concepts for the two attempts on a slot in eleven common subjects. Check65271 replayed the 11,560-attempt allocation without changing target specifications or lane order. All 2,116 covered slots received distinct concepts. This is a diversity trial, with publication yield still unknown. Pro68600 began at 19:58 CET with 5,636 slots and verified draft outputs on all five generators. Round 117 semantic matching completed with 479,370 candidates, 1,422 held-set flags and 4,972 internal flags before passage and proof checks.

Cross65273 flagged a new MMLU coating-volume question against Pro 7645. With MMLU slot 2131 held, cross65275 cleared 825 MMLU and 213 Pro. The 13 additional Pro selections in joint65274 triggered three holds. Joint65276 cleared the remaining ten against the 1,038, and test65276 rejected mutated votes and changed prior placements. Four of the ten replace held slots. The 1,048 total includes earlier rows and is not a net publication delta. Run 77000 launched the distinct-concept trial, verified in plan77000.json.

## Matched Pro drafts and registration, 2026-12-19

Pair65279 compared complete Pro 68400 and 68600 logs on the identical plan. Draft errors fell from 566 of 5,649 to 145 of 5,636. Across 2,319 common slots assigned to the same author, failures fell from 152 to 57. Gemma had 59 then 26, Qwen 91 then 29 and GLM two in each run on those matched subsets. Model allocation and prompts both changed. Draft rates do not establish final yield. Cross65278 cleared 840 MMLU and 223 Pro. Joint65283 added eight Pro after two holds, with six replacing held slots. Test65283 passed.

Profile65280 found six target-profile builds per registration. Fast65281 uses reuse55051 under unchanged reference checks. Equal65281 reproduced all ten dry logs exactly in 9.12 seconds after cache initialization. Continue65284 and watch65284 wait for round 118 and new source changes before round 119. Fast65284 and enroll65284 use the new round boundaries. Queue65286 checks for pending Pro gates after the 118 handoff and repeats the test before each install. These workers must not be interpreted as publication receipts.

### Round 117 and monitoring follow-up, 2026-12-19

Round 117 supersedes the round 116 count with 454,442 provisional rows (+259 net, 45,912 open), verified in `continue57371.log` at manifest `11f10e4bff81`. Stage 118 began during proof. Pending math and logic work (`deferred65288.py`) and 13 ARC candidates (`queue65293.py`) must recheck after the lexical handoff. Pro pass 68800 is in review.

The minute controller now persists a bounded counter history in `pipeline-monitor/rates.json` and records approximate five-minute and hourly differences with actual elapsed seconds in `latest.json`. Inspect pending queues alongside differences. Completed draft waves and verified manifests arrive in bursts. An unchanged model decision counter with queued work for five minutes raises a notice. The live controller launched 11,370 more attempts at 79000. Dispatch is bounded through 99000 and review still requires assigned agents.

A chronological simulation in `subject65294.log` across six MMLU cohorts estimated only 2.21 extra joint survivors over 123 (approximate standard error 1.59 assuming independent cohorts). This is weak evidence for subject routing. Keep the existing allocation pending stronger evidence from actual publication.

### Round 118 lexical handoff

The staged lexical screen reached 467,645 clear rows at 20:19 CET, pending semantic and publication checks. During writer contention, `handoff65459.py` drained three dispatchers for 43 seconds while existing checks finished. All resumed after the writer completed. New MMLU dispatch and repair templates in `scripts/set_c_control.py` defer new screen readers while `ready4052.json` exists. Generation and independent consensus can continue. This change applies only to newly prepared waves.

Four single-row waves were excluded after six joint alerts in `joint65296.log`. The retained 881 MMLU rows cleared comparison with 231 Pro rows in `cross65299.log`. Of 23 additional Pro selections, three triggered overlap checks. The remaining 20 passed `joint65457.log` (1,132 combined). Registration and subsequent publication remain separate checks.

### Pro pass 15 and the next review queue

Pro pass 15 uses waves 100000–100049 and repairs 100100–100149, outside the MMLU controller range. The gate `gate_launch65461.py` launched 5,600 slots at 20:21 CET. The five lane proportions are 30/30/10/10/20 percent (Gemma pair, Qwen pair, GLM). This is a throughput experiment. In fully reviewed passes 68200–68600 the joint survivors per thousand attempts were 1.64 for Gemma, 5.31 for Qwen, and 4.60 for GLM, before publication. Compare the next cohorts by net published yield before drawing conclusions. The Pro pipeline also defers screen readers at staged handoffs. The 80000 MMLU cohort is the first with both new dispatch and repair guards.

After lexical replacement the semantic reader bank and the lexical count cache refresh separately. The shared `cross1365.py` cache has an exclusive lock even for cache loads. During refresh inspect the owner and the timestamp of `/var/tmp/benchmax-counts-$UID/counts` before diagnosing waiting workers as stalled. ARC 65453 and LogiQA 61066 registered for the following round.

### Concurrent Pro screening and publication follow-up

Clarification to the cache note above (2026-12-19). MMLU already uses `cross65085.py` for concurrent reads of a matching cache. Pro used the exclusive reader through pass 15. In `concurrent65466.sh` three concurrent comparisons on banks 100000–100002 returned byte-identical logs to the exclusive path for all 384 candidates, including the three highest similarities per candidate. This establishes equivalence on those banks only. Pass 16 (`gate_launch65467.py`, base 100200) uses that reader with five screening workers. Cache misses still go through the exclusive writer. Keep the same screen lock, input fingerprint and final consistency check.

The combined check in `cross65465.log` cleared 897 MMLU and 251 Pro rows after exclusions. This count includes prior selections. Round 120 is queued via `continue65468.sh` and `watch65468.py`, conditional on changed inputs, round 119 proof progress and the previous audit completing before replacement.

### ARC held-slot replacements and ambiguous reference handling

The earlier ARC quota estimate is superseded after 65453. Capacity65472 confirmed zero spare A/B/C/D quota in the existing projection. Arcslots65473 identified 689 pinned synthetic assignments flagged for diversity review. The parquet row field for those rows is a source-file position. Use the UID-to-slot map in `arc4048.json` for their actual target line. None was published in 11f10e4bff81.

Recover65475 rechecked 38 previously quota-excluded assistant approvals against the existing ARC pool and one another. It held two for similarity and matched 36 by answer position and length. Install65475 preserved all 450 prior projected assignments, verified 486 after additions, and rejected mutated reviewer records. The additional rows replace only the held synthetic slots via the existing filled-slot exclusion. Arcfill65475 pins the original 7b6ed2f1aec6 snapshot and replays receipts. This is registration pending staging, semantic review and proof. Generation batch 65600 targets these held slots across all four answer positions.

Wave 81018 exposed an ambiguous held-out identifier resolving to different prompts. Resume65476 held line 9789, reran both overlap screens, and reproduced the 50 queued candidates via independent selection replay. The controller retains the original error log and checks the exact failed line and SHA-256 of bank, near, cross and queue against a rescreen receipt before clearing the scheduling hold. New MMLU workers and repairs use Near65476 to hold candidates with ambiguous nearest references. Controller restart launched 82000 with 11,284 attempts. Verified installs through MMLU 65465 and Pro 65457, the three outstanding LogiQA groups and two math replacements.

### Additional registrations before round 119

MMLU 65477 flagged wave 80011 line 3077 against an earlier question. Excluding that wave, 65479 cleared 920 MMLU questions with 251 Pro questions. Of 15 additional Pro selections in 65478, three triggered similarity checks. The remaining 12 passed combined replay 65480 at 1,183 rows. Launch65479 installed 23 questions across 20 waves. Register65480 installed the 12 Pro questions including eight held-slot replacements. Both screen and confidence scripts reference all new gates. Net publication is still pending. Cohort reporting now includes the 36 recovered ARC selections from 65475 separately from the publication count.

The ARC 65600 and Pro 100200 generators launched on 19 December at 20:32 CET. Match65481 is prepared for ARC after all originals and repairs have review decisions. It checks the remaining 653 held synthetic slots against 486 prior projected rows and the other ARC sources, retaining the existing label and length checks.

### Round 119 cutoff and ARC topic variation

The round 118 summary check cleared 931 of 953 rows. Round 119 started staging at 20:35:22 CET. The 18 additional MMLU rows in 16 waves from 65483 passed the 938-row joint check and the 1,201-row cross-check but missed that staging cutoff. Handoff65486 waits for the round 119 lexical handoff and checks that no earlier registration wrote gates before replaying all 16 dry logs and registering for round 120.

The five ARC 65600 lanes completed 1,280 generation attempts. The following ARC experiment 65800 uses 128 newly written physical science, Earth science and measurement themes in `themes65485.txt` to reduce repeated scenarios. Its prompt asks that wrong predictions reflect different misconceptions. Gate_launch65485 waits for Pro 100200 drafting and endpoint and review capacity. Keep full independent review and held-slot matching. This is a generation experiment with no acceptance credit yet.

### Round 119 staging audit and generation trial

Round 119 staged at 20:41 CET as `2352d0b3dada`. Monitor65284 counted 289 new UIDs without lexical flags (121 Pro, 80 MMLU, 49 ARC, 37 AGIEval, 2 math). Delta65493 confirmed that none of the 181 removed UIDs belonged to the prior published 11f10e4bff81 manifest, and all 36 substitutions from Links65475 matched the intended lines. This comparison predates publication of round 118. Recheck against the immediate predecessor after publication.

Cross65490 and Joint65492 retained 944 MMLU plus 271 Pro after excluding two newer MMLU and two newer Pro candidates. The 119 staging guard correctly prevented enrollment of batch 65483. Handoff65486, Launch65490 and Register65492 wait for the next lexical handoff. ARC 65600 completed its review pipeline with no unprocessed waves.

Pro pass 17 (`../pro100400/focus.py`) tests length retries on 5,574 targeted slots. On a first response truncated by length, a deterministic randomized split by slot keeps the original retry limit or adds up to 384 tokens capped at 1,800. Both arms permit only one retry and retain all quality gates. Test65488 simulated 100 truncated requests and confirmed both retry limits and rejection of second truncations. Evaluate by model and the recorded length_retry field after generation. ARC 65800 started alongside this pass.

### Reader admission during proof and ARC pass 65600

Staging round 119 finished while proof 118 was still active. The original ready-file check suppressed new screens through the entire interval, leaving 5,070 rows awaiting screening at 20:45 CET. For future MMLU dispatchers and repair supervisors, the controller now permits readers during that interval only while the prior proof PID, command line and working directory still match. The existing screen locks remain in force. Test65494 checked missing and malformed reports, a command mismatch, live process and process exit. Already running templates keep the original guard.

Match65481 retained 11 of 14 manually approved ARC rows, holding two for overlap and one for length. Register65481 passed the 486-to-497 proof test and waits for round 119 lexical handoff. Length65495 counts draft outcomes by retry arm, including failed retries. Report only completed records until all five pass 17 lanes close, since slower completions can bias the intermediate comparison.

### Round 118 publication and completed retry experiment

Published101601 and Monitor61054 verify 454,854 provisional UIDs at 7b6ed2f1aec6, adding all 412 expected UIDs with no losses. There were 322 MMLU, 33 ARC, 31 AGIEval and 26 Pro additions. Join the provisional UIDs to snapshot.parquet for source attribution. The provisional parquet has no source column. Qwen 27B authored 153, Gemma 31B 146 and GLM 113. These counts do not adjust for generation volume. Delta101603 repeated the staged round 119 audit against the immediate published predecessor and found zero published UIDs among the 181 displaced records.

All 5,574 pass 17 records closed. Length65495 counted 398 usable drafts from 475 standard retries (83.8%) and 368 from 433 expanded retries (85.0%). The early difference narrowed as the slower requests finished. By author, standard versus extended counts were Gemma 274/303 versus 244/273, Qwen 112/159 versus 112/148 and GLM 12/13 versus 12/12. The small aggregate difference and limited GLM sample do not establish an improvement. Await joint and publication outcomes before generalizing.

### Round 119 handoff and early cache construction

The staged screen was consumed at 20:48:13 CET. Prewarm101604 rebuilt the lexical count cache for snapshot 2352d0b3dada under the existing locks in 24.47 seconds (660,253 rows, 7,423,093 columns) while semantic preparation continued. Prewarm101607 waits for round 120 and verifies the consumed receipt and snapshot before using the same writer. Semantic readers still require the matching vector bank.

Confirmed round 120 registrations for 43 MMLU rows across 38 waves, 17 Pro rows from 65492 and 101602, and 11 ARC replacements from 65481. This is 71 newly registered candidates pending staging and publication. Gate_launch101605 made a single bounded exception to the Pro dispatch threshold when all five generation lanes had fewer than ten running requests and fewer than 100 candidates awaited either model or manual review. Pass 18 launched 5,567 attempts. Trial101606 compares the local embedding mirror with the unchanged summary scorer on the round 119 snapshot using separate outputs. Do not treat the trial as publication evidence.

### Replenishment during screening recovery, 20:54 CET

The one-minute controller in `scripts/set_c_control.py` now allows up to one minute of observed screen drain (capped at 1,600 rows) above the 4,000-row replenishment threshold. It requires a 45–90 second sample, fewer than 600 pending model decisions and no waiting inference requests. The existing manual queue, memory, server health, fit, pause and active wave guards still apply. Six boundary checks passed. Screening fell from 9,623 to 3,721 over 210 seconds after refresh. The first subsequent launch, 84000, fell under the normal threshold and completed 438 draft records in its first bank. This verifies dispatch, without establishing an improvement in accepted yield. The 121 publication watcher follows 120 via continue101610.sh and watch101610.py.

### MMLU-Pro generation allocation, 20:58 CET

The 20:56 generator report for fully reviewed passes 100200, 100000 and 68800 showed 16 joint survivors from 3,171 GLM attempts, 15 from 10,458 Gemma and 4 from 3,174 Qwen. These are small counts before publication. Pass 19 (100800, setup101616.py) assigns 30% GLM, 50% Gemma and 20% Qwen across 5,550 eligible slots instead of 20/60/20. Its first five lanes all produced records. The same proof-aware reader admission rule as MMLU applies here. Check eventual UID-matched publications and wall time before expanding this change. Longer queues at GLM could offset the gain.

Round 120 also gained ten MMLU questions from seven waves through 101612 after withholding 6167 in wave 83019. Pro replay 101613 withheld 5436 and 6849, then 101614 registered three questions after the 1,256-row check and mutation tests. These registrations remain provisional pending publication.

### Round 120 intake at 21:03 CET

Registered five additional MMLU rows through 101615 and fourteen through 101619. Pro replay 101620 withheld three overlap candidates (559, 5718 and 6979). The other thirteen passed the 1,288-row comparison and registration through 101621. ARC matching 101609 placed thirteen of sixteen reviewed questions. Both checks passed (497 to 510 preserved assignments) and the quota installation completed. This brings provisional new registrations to 129. The next ARC pass 67000 uses 128 new themes and waits on live capacity via gate_launch101618.py. The trial with a higher GLM fraction on Pro left GLM generating after all other lanes finished. Measure completion time along with joint yield before committing to the larger share.

### Summary scoring equivalence, 21:05 CET

Round 119 scored 953 repaired summaries (931 clear) on 2352d0b3dada. Trial101606 completed in 49.72 seconds against over six minutes for the production process. It verified identical score records and byte-for-byte equality of the 4,204 × 384 vector matrix, owners and 953 UIDs. Prepare101630 installed semantic101628.py for the still-unlaunched rounds 120 and 121. It invokes the original summary_fixed_score.py through direct58353.py with the local environment when the paths and hashes match. The existing semantic scan, collision checks, triage and publication proof remain in place. The first run with this wrapper still needs live verification.

Six more MMLU registrations through 101625 brought provisional intake to 135 before staging 120 started at 21:05:30. ARC pass 67000 began at 21:04:31 and produced all 1,280 draft receipts. Pro pass 19 finished all 5,550 attempts with GLM last. Count publication only against a completed manifest.

### Round 120 staging and next intake, 21:13 CET

Staging finished at 21:11:55 (0f20055845b8, 648 hits and one full replay). Delta101638 verified all stable UIDs and all 289 round 119 additions remain present. The 135 additions comprise 78 MMLU, 33 Pro and 24 ARC, with no new lexical flags. The 56 displaced candidates included 23 unflagged Pro source rows outside the stable manifest. Verify the final manifest independently.

The controller now records CPU ticks alongside read and write counts for publication workers, including the local scorer and semantic stages. A five-minute lack of movement triggers a notice. Pro pass 20 uses 45% Gemma, 30% Qwen and 25% GLM across 5,526 attempts. Round 121 intake has 19 MMLU and 21 Pro candidates through 101639 and 101641 pending registration. The 67000 ARC matcher encountered an empty post-screen queue in 67130. An absent consensus file is allowed only with an empty queue and an explicit zero-count review log. Nonempty queues still require complete vote receipts.

### Round 119 manifest and prompt tests at 21:17 CET

Published101650 verified that the stable manifest for 2352d0b3dada contains exactly the preceding 454,854 UIDs plus the expected 289, giving 455,143 provisional rows and 45,211 remaining. The additions comprised 121 Pro, 80 MMLU, 49 ARC, 37 AGIEval and two MATH. Generation attribution was Gemma 113, Qwen 99, GLM 75 and two NuminaMath source rows. Round 120 is separate.

The controller now rotates deterministic slot-specific concept lists for MMLU starting at 88000. Test101645 simulated 132,648 attempts across twelve passes on 5,527 slots. The 2,684 covered slots exhausted their individual lists before any repeat. Pro pass 21 (101200) randomized 1,555 slots to a specific concept and 1,504 to ordinary generation within covered courses. Concept101649 counts unique slots at successive stages. Exclude the remaining 2,463 uncovered slots from this comparison and wait for complete decisions before interpreting yield.
