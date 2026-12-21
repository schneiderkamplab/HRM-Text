---
type: Plan
title: Mimir BenchMax C round 103 review
description: Verification of new Set C questions and overlap screening across production tasks.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-19
confidence: high
---

# Mimir BenchMax C round 103 review

This continues the [round 95 review](mimir-benchmax-c-round95.md) under the [Set C plan](mimir-benchmax-c.md). Paths below are relative to `logs/analysis/mimir-benchmax-a-v1/set-c/`.

## Round 103 registrations on 19 December 2026

Register4163, Register4171 and Register4177 finished proof verification of 60 symbolic rows. Wave 4180 matched 90 of 90 attempts. Of 49 screened questions, 33 received both teacher approvals. Independent review kept 14. Holds included two nested valid options for conditioned taste aversion, an inconsistent disparity change and a question too similar to a prior curfew scenario. Within4180 and Joint4181 checked these items alongside the prior 38 MMLU selections. Registration completed before staging.

This supersedes the earlier estimate of 98 expected additions. Preview4179 now checks 112 registered additions and two potential MMLU-Pro recoveries separately. The stable manifest determines actual admissions. EuroEval remains last.

## Round 104 preparation on 19 December 2026

Continue4186 waits for round 103 to adopt the staged lexical screen before allowing the next registrations. The symbolic batches 51006, 51105 and 51208 cover seven, 24 and 16 slots respectively. Compare4192 checked the 47 together with the preceding 60 across languages and found no cross-slot alerts. Register4193 and Register4195 serialize installs with manual2390.lock. Full replay remains necessary after registration.

Wave 4182 kept four of 21 dual approvals. Equivalent distractors and unstated assumptions accounted for many holds. Wave 4187 required distinct alternatives at one level of specificity and a clear discriminating cue. Nine of 19 approvals survived. The subjects differ, so these counts do not establish an effect from the revised prompt. Joint4191 checked both groups against 52 pending MMLU rows with no alerts.

Wave 4184 had 33 teacher-approved MMLU-Pro drafts from 61 attempts. Seven cleared overlap screening. Five survived manual review, then Within4185 held slot 7521 for similarity to 2718. Test4185 rejected eight altered fields. Preview4196 initially targets 64 additions including the remaining four Pro rows. Track4189 compares the previous round's expected IDs and possible recoveries against the matching published manifest.

Preview4179 verified all 112 registered additions in staged 1f44e2cd7cce without lexical flags. The two older economics questions are present and the two redundant drafts are absent. No semantic or manifest claim follows from staging.

Waves 4194 and 4197 added nine and one manual selections respectively. Joint4199 found zero cross-wave alerts among the 75 MMLU selections across rounds 103 and 104. This supersedes the initial round 104 estimate with 74 expected registrations including symbolic and Pro. Track52004 checks the 104 manifest against the staged receipt.

Length52002 measured ten wave 52000 drafts below their required token windows. Wave 52003 generated fresh two-result problems only for these ten unjudged slots. All ten fit the original length checks, and seven passed the teachers. No rejected editorial vote was retried.

## Round 102 publication and next Pro checks, 19 December 2026

At 12:04:01 CET the stable eb82d3ad320f receipt reached 452,760 provisional rows with 47,594 open. Receipt102-4165 confirmed exactly 137 new IDs and zero losses. These include 38 English, 28 Danish, 27 Swedish and 12 Faroese symbolic rows, 16 Danish idioms, 12 citizenship questions and four MMLU rows. Throughput4070 at 12:04:07 measured 372 additions and two removals over the trailing hour. This measure is sensitive to publication timing.

Register52006 queues two more independently verified Pro rows from 52000, superseding the round 104 estimate with 76. Test52001 rejected eight altered fields. Wave 52003 yielded no registrations. Only item 7265 cleared overlap screening. Three choices gave the correct percentage and the stem failed to request the second quantity, so Answers52005 holds it. Longer options alone do not ensure a uniquely answerable question.

### Round 103 handoff and encoder test, 19 December 2026

Round 103 promoted staged snapshot 1f44e2cd7cce at 12:05:48 CET. The eight registration jobs for 104 reported installation of 76 new rows by 12:11:13. Stable receipt checks remain separate.

Twelve encoder subprocesses spent much of their startup in filesystem waits when processing twelve chunks each. Replay52018 ran the original worker sequentially against copied inputs in isolated scratch. Test52019 exercised the actual new wrapper. Both matched all 144 vector arrays and indices byte-for-byte, preserving shard boundaries, ordering, dtype, shape and normalization. Test52019 measured 15.68 seconds inside the wrapper, excluding interpreter startup. Enable52019 selected this path for coordinated incremental screens with at most 1,152 chunks, one batch of at most 96 per shard. The canonical merge and exhaustive search still run. Larger increments keep parallel encoding. Confirm live elapsed time before claiming a speedup.

Classify52010 found 322 new drafts among 3,077 proof-pending Pro rows in eb82d3ad320f. The remaining rows included 2,344 reviewed, 386 held, 23 initial and two with earlier proof. Chain52011 examined 207 current candidates, retained 178 after balance checks and sent 27 to both teachers after overlap screening. Independent review selected six. Test52017 rejected a wrong answer and five modified artifacts. This proof check concerns existing rows, separate from the 76 new slots.

### Concurrent review and GPU allocation, 19 December 2026

At 12:13 CET the trailing hour had 280 provisional additions and two removals across three publication receipts. All eight local servers were online with zero active calls in the sample before the next wave. At 12:15:14 they served 48 simultaneous requests. Keep training running while testing continuous review supply. These samples indicate bursty demand and do not establish peak capacity. At a 20 minute publication interval the target of 1,000 net rows per hour needs about 334 net rows per snapshot.

The locked 52016 proof replay increased the verified Pro count from 1,306 to 1,312 with the previous set intact. In wave 52008, 96 paired approvals yielded 14 blind review candidates, nine independent selections and seven dry survivors after within-bank checks. Test52009 rejected eight altered fields. Compare52021 checked 142 symbolic rows with zero alerts including 18 from 51307, three from 51407 and 14 from 51508. Register52023 and register52024 wait for round 104 promotion before serial writes for round 105. Continue52022 stages 105 only after the 104 proof phase starts. Dry results and successful installations are excluded from published counts until the stable manifest changes.

Wave 52025 provides a timed example. The local servers drafted 80 questions between 12:15:14 and 12:15:26 CET. Seventy survived slot matching and replay. Lexical and semantic screening admitted 28 to paired review, ending at 12:16:30. Nineteen passed both teachers and six passed blind assistant review. Several marketing questions had nested answer categories, such as a trade allowance and a sales promotion. Explicitly require mutually exclusive options at the same level of specificity when drafting future batches. These rates are specific to this subject mix.

### Cross-wave review, 19 December 2026

Wave 52027 required mutually exclusive options at equal specificity. It produced 63 matched rows from 80 attempts, 25 entering teacher review, 21 dual approvals and six blind selections. Joint52027 flagged housing row 3977 against 4187 row 4088 at 0.765 cosine. Manual52032 excludes it and reuses the 52027 receipts. Five dry survivors versus six in wave 52025 provide no evidence of improved yield. Subjects matched but topics differed.

Joint52033 checked 60 rows without alerts, including 37 new MMLU selections from 52025, 52032, 52200 and 52301. The last uses installer 52302. Family 171 excludes six source conflicts per holds52116.txt. Compare52116 found zero alerts across 158 rows including 16 additions. Register52031 queues those for 105. Track52028 checks the staged 105 delta against the previous screen under shared lock and later the hashed stable receipts. Continue52034 waits for 105 promotion, proof start and changed registration inputs before staging 106 under the manual lock.

Funnel52038 reconciles actual draft, queue, review, manual and dry receipts across six MMLU waves (52025, 52027, 52030, 52200, 52204, 52301). Of 828 attempts, 752 matched, 306 entered paired review, 229 passed both models and 62 passed independent selection and dry verification. The 52030 within-bank lexical check flagged wage questions at 0.2041. Reselect52035 created a separate selection 52036 dropping 1823 and preserving original receipts. Joint52037 checked 85 pending rows including 23 earlier rows, zero alerts. At this observed mix only, 1,000 dry survivors imply about 13,355 attempts and 3,694 dual approvals to inspect. This is a workload estimate and excludes publication attrition. Stage-after-103 finished at 12:24:08 CET, 561 seconds after staging began.

### Round 103 receipt, 19 December 2026

At 12:25:05 CET the stable 1f44e2cd7cce receipt had 452,879 provisional rows, 47,475 short. Delta3860 found 120 additions (52 MMLU, 60 symbolic, eight Pro) and one removal. Track4189 verified both restored economics rows. Receipt52039 verified all six additional proof-only rows. Lost52041 traced the removed Pro row 599 to draft 2034. Both questions use a residential sale and an unrepaired roof at closing. Hold52042 confirmed 0.915063 cosine and a next nearest 0.829598 with 2034 excluded. Register52042 queues the exclusion for 105. Reinstatement requires a future stable receipt. The trailing hour at 12:25:11 netted 301 provisional rows.

Preview4196 verified 76 additions in the 104 staged file without lexical flags. Round 104 promoted ae97f6e4d89c at 12:26:51. Joint52040 found zero alerts across 97 MMLU questions including 12 more from 52303.

The first live single encoder in round 104 took 14.83 seconds for 116 incremental chunks. Time from screen promotion to the encoded log was 81 seconds versus 171 for 144 chunks in round 103. The different batch sizes and host load limit inference. The full search started at 12:28:18 CET. Family 32 had 33 dry successes and no alerts in Compare52130 across 191 rows. Register52043 queues it for 106.

Long symbolic proof replay can outlast the gap between promotion and the next staging call. The stage4052 CLI now takes manual2390.lock through guard52044 before reading staging inputs. It reuses descriptor 8 if that descriptor already refers to this lock, as in Continue52034. Test52044 verified inherited lock operation and contention in isolated scratch. The consume path is unchanged. Before52044.txt preserves the earlier source. First live use is scheduled for stage 105.

### Earlier teacher approvals, 19 December 2026

Inventory52045 and pool52047 examined Pro drafts already in the current screen but absent from the stable 103 manifest. The historical pro-proof3800.json check verifies replay and option balance. It does not by itself establish independent approval. Excluding previous negative votes, manual and blind records, flags, close neighbors and out-of-scope subject matter left 544 candidates. Build52048 excluded four more with prior records. All 540 remaining matched the historical proof tuple and original review prompt, key and line. Chain52048 repeats lexical and semantic checks plus comparison against pending selections before new shuffled independent solves and editorial checks. Nothing in this inventory is counted as newly published.

Register52043 queues 33 symbolic rows from 52130 for round 106. Joint52046 found zero alerts across 99 MMLU rows including 25 from 52210, queued through register52046 using the successful dry52217 replay.

Hourly52056 measured the six hours ending 12:34:38 CET using the most recent stable UID manifest at each boundary. Net changes oldest first were −119, +96, +585, +225, +273 and +301. The 211 first-hour withdrawals were the Estonian instruction originals documented in the [round 90 audit](mimir-benchmax-c-round90.md). The six-hour result was 1,581 additions and 220 removals, net 1,361.

Chain52048 admitted 54 of 540 to paired review. Both teachers accepted 51. Independent review selected 13. Test52054 rejected a wrong manual key and five changed artifacts. Register52057 queues 20 symbolic family 82 rows after comparison across 211 candidates.
Dry52053 confirmed all 1,318 earlier proofs plus 13. Register52058 queues this update after 105 promotion.

### Slot identity and compact math, 19 December 2026

Capacity52066 and slots52070 checked the promoted round 104 screen against stable 103. For all 2,690 common MMLU-Pro synthetic-main drafts flagged pro-domain, the parquet row is a file position different from the original benchmark line. Screen.py resolves synthetic-main collisions by the original line. Never use a generic draft file offset as its assignment. After reserving known prior attempts, 272 empty and 937 flagged lines remained in this conservative sample. The earlier file-offset rule would block 181 of their union. This is potential inventory, with no change to admissions. Recheck against the current manifest and any parallel work before using.

The stronger assumption in slots52069 failed because two Pro512 UIDs present in stable 103 were displaced by generic Pro drafts at 4335 and 4354. Restore52071 replayed all 31 expected Pro512 placements including those two. Register52072 queues exact UID exclusions for round 106 only if the displaced drafts remain unapproved. Verify the resulting stable receipt separately.

Compare52062 found zero alerts across 231 symbolic candidates including 20 new family 190 rows. Register52067 queues them for 106. Joint52600 found zero alerts across 107 MMLU rows including eight new selections. Continue52055 waits for 106 promotion and changed registrations to stage 107.

Waves 52060 and 52061 explored different slot lengths. The 32 longer attempts had 21 paired approvals and seven entering independent review. Four passed selection. Compact math used 101 attempts for length targets 60–120. Of 58 paired approvals only ten reached independent review. Four passed selection. Two omitted the question entirely, and one failed to specify the interpolation model. Dry and registration jobs use 52064 and 52065. No evidence that shorter prompts alone improve yield.

### Executable question trial and Qwen preflight, 19 December 2026

Round 104 published 452,953 at 12:44:20 CET (+74 net, 76 additions and two withdrawals). Round 105 promoted b9bb5c0916a1 at 12:46:12. Track52028 wrote its staged delta and then incorrectly assumed publication 104 already existed. Track52077 and its second instance logging to track52078 wait for the requested digest and verify the preceding digest at publication.

Spec52073 checks 24 arithmetic answers and distinct choices. It caught an erroneous distractor equal to 264 before drafting. Each Gemma model authored a stem per problem. Of 48 drafts, 38 had valid question format, 34 matched slots, three survived overlap and variant selection, and all three passed both shuffled solves, editorial and independent review. Joint52074 flagged panel question 4462 against 52301 row 4248. Reselect52035 created 52076 with two survivors. The small pilot has yet to show a throughput improvement. Rank52080 checks question form, quantities, units, rational equivalence, answer uniqueness and overlap, then ranks by the worst normalized overlap followed by slot fit and UID. Ten negative tests passed. Rerank52081 flagged one missing numerical quantity and reproduced the same three finalists.

Files for Qwen are in ../local-qwen. The [Qwen3.8 dense 27B QAD](https://huggingface.co/nvidia/Qwen3.8-27B-NVFP4-QAD) revision 34ab1b382201436efdc9868de50921981585958b and [Qwen4 35B-A3B](https://huggingface.co/nvidia/Qwen4-35B-A3B-NVFP4) revision 00b1f612ea8c24739c2fc38d010d92ce54349e22 passed size and SHA-256 verification against repository metadata for all 65 and four weight files respectively. Setup.sh installed the isolated vLLM nightly 1d65a268ae975eaa583ec3c38eeb482ffff75247 under /var/tmp/qwen-c-11042/env. The 0.35.0 registry lacked Qwen4MoeForConditionalGeneration. Serve.sh uses loopback 18914 and 18913, NVFP4 mixed weights, BF16 compute, FP8 cache and a 0.29 co-tenancy cap. Swap.sh checks exact Gemma process and idle pool membership before releasing one replica, then waits for at least 63,000 MiB free. Handoff.sh requires real English and Danish responses before swapping the next replica. Training remains scheduler managed.

For the two additional allocations the [Nemotron 3.5 Super VL 120B-A12B](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-NVFP4) weights total 69.86 GiB. [Mistral Medium 3.5 128B](https://huggingface.co/nvidia/Mistral-Medium-3.5-128B-NVFP4) totals 88.69 GiB. These estimates omit runtime overhead and cache. Neither deployment has been tested here.

### Qwen runtime diagnosis, 19 December 2026

Initial dense startup on GPU 4 loaded 17.21 GiB of weights and repeatedly attempted to build trtllm_utils during tuning. An isolated Ninja replay in /var/tmp/qwen-c-11042/env/diagnose reproduced missing cuda_runtime_api.h and cuda_fp16.h. Sourcing ../local-gemma/headers.sh and restoring the isolated venv first on PATH completed all five build targets. Serve.sh now applies these headers and disables optional FlashInfer autotuning. Restart4 stopped only the newly launched Qwen process. Handoff2 checks the dense reply before launching the MoE. Training advanced from step 45,941 to 46,169 during setup.

Register52072 replayed 30 Pro512 assignments on round 105 including 4335 and 4354 and installed the draft holds. The difference from the earlier 31-row simulation needs a receipt check. Register52700 preserved 42 swaps and installed ten AGIEval AQuA-RAT source replacements. Compare52809 checked 243 symbolic rows with no alerts and register52079 queues the 12 additions for round 107.

### Dedicated inference transition, 19 December 2026

The user suspended training and permitted 0.95 utilization per GPU. Training memory was released during GPU 4 startup. vLLM aborted memory profiling because free memory changed from 65.71 to 156.7 GiB. At 12:54:01 only the seven remaining Gemma engines occupied GPUs. Dedicated.sh now requires 181,000 MiB free before launch and uses the 0.95 cap for this dedicated interval. Handoff-dedicated verifies GPU 4 before replacing an idle Gemma replica on 3. Repair52087 waits on these probes. Do not resume training onto occupied GPUs. With dedicated capacity the earlier two-GPU estimate for Nemotron is superseded by a proposed single-GPU deployment alongside a separate Mistral server.

GPU 4 passed English and Danish arithmetic probes at 0.95 and processed five Qwen3.8 repair attempts. Screen52088-4 retained only 6588 for review after three passed structural validation. The repair adapter must advertise the served model name to audit_pipeline (repair52088.py). GPU 3's Qwen4 snapshot 00b1f612 requires explicit `--tokenizer "$path/tokenizer-compat"` with moe52089.sh. The default root failed tokenizer construction. The corrected frontend loaded the Qwen4 renderer and began loading weights. After52089 gates repairs on both probe answers.

Repair 6588 passed both independent shuffled solves (E and C), both editorial votes and provisional manual arithmetic review (100 × 0.80 × 0.75 = 60, option J in production order). Within52091 compared 200 items without an alert involving this repair. Install52091 dry replay returned one and register52091 waits for the round 106 screen before attempting registration. Pro53202 sends 27 fresh physics and college math slots to GPU 4 with chain53202 screening candidates before both Gemma reviews. These counts do not represent publication. Continue53201 follows round 107 for round 108, subject to changed registration inputs and QA completion.

GPU 2 was drained at zero active requests with 0 and 1 still online. Swap53204 started Qwen3.8 at 0.95 and probe2d verified both arithmetic answers. Waves 53205 and 53206 queue 60 English MMLU prompts apiece on 2 and 4. In 53202, 27 prompts yielded 23 structured drafts, four overlap survivors and three dual approvals. Manual screening retained only 2532 (wave speed halves when linear density quadruples, so 4 m at 2 m/s takes 2 s). Hold 3586 for unspecified exit speed, 4149 for unspecified acceleration direction and equilibrium, and 1547 for gravity and rounding ambiguity plus an incomplete review. Registration 53203 waits for round 106 to replay twelve AQuA source replacements from 53100 and 53111.

Round 105 snapshot b9bb5c0916a1 published 453,098 provisional rows, gap 47,256. Delta was 146 additions and one MMLU Pro loss. At 13:06:52 the trailing hour across three receipts was +338 net. Round 106 adopted staged screen e1992a827558 at 13:07:27. Qwen3.8 waves 53205/53206 yielded 109 structured drafts from 120 prompts, 44 after overlap, 33 dual approvals and nine manual selections registered after the round 106 handoff. Joint53211 found no alerts among 44 manual rows. Register52091 installed the Qwen discount repair.

GPU 3 compiled the MoE kernels and returned a correct answer with unwanted explanation in probe3b. Probe53212 added a digits-only system instruction. Both exact probes then passed in probe3c, and repair52088-3 produced five records, four structurally valid. Compare53211 found zero alerts across 300 symbolic rows. Compare53212 added 52996 and found four conflicts involving lines 326 and 896. Hold 52996 despite its earlier isolated check. Keep joint screening across concurrent workers.

Round 106 screening and new generation ran concurrently. Waves 53214, 53215 and 53216 on GPUs 2, 4 and 3 returned 193 structured drafts from 206 attempts. Slot matching replayed 55, 50 and 61 respectively. Compare53400 passed 308 rows after all translations of 896 were removed from the proposed family 17 batch. The original 52996 remains held.

Reader timing issue in 52085. A reader selecting the canonical folder just before publication of a new immutable index can remain blocked on the writer lock for the entire exhaustive search. Readbank53218 uses a nonblocking shared lock and reselects the validated snapshot on contention. Near53218 produced eight similarity scores in fast53219.log on snapshot e1992a827558 before the writer finished. Compare these with the original near52085.log before promoting the helper. Only Qwen4 repair 3479 qualified for review after excluding already registered slot 6588. Do not count it as published.

Reader parity confirmed on 19 December at 13:14:15. Match53222 used cmp and found fast53219.log byte-identical to near52085.log, including the snapshot ID, both nearest neighbors and all eight scores. The earlier helper finished before the exhaustive writer released its lock. Waves 53226–53228 now use near53218 without changing thresholds or final full screening. The benchmark subset is small, so this is evidence of parity on one bank only.

Both teachers accepted the 38 liter solution for 3479 and within53221 found no alert involving that question among 202 rows. Install53221 dry replay passed. The three prior Qwen batches 53214–53216 had 87 overlap survivors, 49 dual approvals and 14 provisional manual selections. Hold examples include 418 (the warranty expired before the proposed violation) and 5563 (the stated paired t statistic and p-value disagree). Joint53223 found zero alerts across 60 selections including earlier waves. Preflight53225 replayed 3, 5 and 6 respectively. Register53222 waits for the round 107 screen before editing. Reg53213 installed twelve further disjoint AQuA replacements from 53302. The provisional manifest remains authoritative for counts.

At 13:19:34 staging 107 began. The reduced symbolic registrations 53400, 53028 and 53029 installed and replayed 8, 24 and 16 rows respectively. Joint53512 checked 47 AQuA replacements without an alert. Register53230 queues 53502 and 53512 for round 108. Compare53624 covered 335 symbolic items including 53472, 53622 and 53624 without alerts. Those three pending batches total 27 and wait for the round 107 handoff.

Waves 53226–53228 matched 131 of 174 attempted prompts and retained seven manual selections. Author53229 contains 24 original math and programming items with executable answer expressions. All matched open slots, three passed both overlap thresholds and two passed dual review and manual inspection. Joint53233 checked 69 selections without alerts. Nine new items passed dry replay and await registration. Topics53235 starts a separate three-server trial at temperature 0.58 with more explicit conditions in the drafting prompt. The change is experimental and subject mix differs, so compare yield descriptively only.

Round 106 stable snapshot e1992a827558 published 453,225 provisional rows, leaving 47,129. Track52078 confirmed 128 added and one lost. At 13:28:57 the trailing hour across three receipts was +346 net. The lost MMLU Pro row 642 remained lexically clear but new draft 5812 asked the same question about switching from act to rule utilitarianism, with mutual cosine 0.92204. Hold53244 verified both snapshots and the prior manifest and queues exclusion of the new UID for round 108. Recheck 642 in a subsequent manifest before claiming recovery.

Topics53235–53237 returned 171 structured drafts from 180, 161 slot matches, 59 overlap survivors, 37 dual approvals and 13 provisional manual selections. Joint53239 found zero alerts across 82 rows and all three dry replays passed. The second 0.58 trial covers 148 prompts in 53240–53242. The ten matched abstract algebra rows all failed overlap screening.

Danish idiom53238 supplied 64 proposed glosses. Fifteen survived prior-expression filtering, twelve met the two-corpus and four-document evidence requirement, seven cleared semantic screening and five received double approval. Four were retained after reading the corpus contexts. Hold “lægge afstand til” because sports examples also use the expression for widening a lead. Cross53238 max cosine was 0.87351. Apply53238 dry replay increased the direct pool from 218 to 222. Registration waits for the round 107 screen. Continue53243 waits for the round 108 screen and proof before staging round 109.

Round 107 adopted 4a023698a774 at 13:30:51. Track53220 recorded 143 new UIDs, no flags on those additions and 118 removals from the lexical pool. Check53247 found zero previously published UIDs missing at this stage. Final semantic clearance remains pending. Reg53244 held the specific draft at 5812, reg53238 installed the four Danish expressions, reg53221 installed the Qwen4 paint repair and reg53230 installed 53502 and 53512. Verify manifest membership separately. Register53251 waits on the registration lock for another 16 AQuA selections after joint53702 checked 63 rows with zero alerts.

Preflight53245 replayed five selections from 53240–53241. Joint53245 checked 87 MMLU selections without an alert. Lengths53246 found many available high school history slots above the earlier 65-word stem limit. Topics53248 therefore tests 90 original historical vignettes targeting 60–175 stem words, preserving the per-slot production matching tolerances. Exclude invented quotations and unsupported historical claims.

### Review during round 107 on 2026-12-19

Reg53251 installed the 16 AQuA selections from 53702. The 12 registrations in waves 53214–16, 53226–29, 53235–37 and 53240–41 installed 41 MMLU rows. These are input registrations pending publication checks.

Of 12 historical vignettes reaching editorial inspection from 53248–50, retain only 5914 about the costs of alternate attendance in Edo. Other drafts used questionable historical assumptions, insufficiently supported conclusions or trivial restatements. Preflight53254 verified that row and joint53254 checked 88 rows with zero alerts. Topics53255 switched to statistics, professional psychology and formal logic. Stock53258 identified 593 potential MATH format recoveries. Stock53260 found zero unused eligible rows after filtering prior recovery banks, quarantine, length and multipart exclusions across all topics.

Compare53898 checked 395 symbolic rows with zero alerts. Reg53253 waits for the round 108 lexical screen to install 60 new rows from 53921, 53923, 53823 and 53897 under the registration lock. Use installer 53925 for family 63 because math_gate236 rebuilds its proofs from published rows. Track53259 monitors round 109 staging and subsequent publication.

### Dedicated review interval on 2026-12-19

The user chose [Red Hat GLM-5.3-Flash NVFP4](https://huggingface.co/RedHatAI/GLM-5.3-Flash-NVFP4) on GPUs 6 and 7 with tensor parallelism of two, superseding the Nemotron and Mistral proposal. All servers during this dedicated interval target 0.95 memory utilization. Training remains suspended. Do not restore into these allocations. Local-gemma/roll95.sh (sibling directory local-gemma) replaces one replica per model at a time after the active request count reaches zero. GPU 0 and GPU 5 passed both generation probes. GPU 1 started loading after GPU 0 became ready.

Local-glm/fetch.log in sibling directory local-glm verified all 11 weight SHA-256 digests at revision ac712b253f1a29b19eac05202a9f387550644f26, totaling 197,843,812,476 bytes. The local direct.jinja closes the default open reasoning tag to request non-thinking responses. Validate the output separately. Handoff.sh waits for a verified GPU 5 before releasing GPU 6 and 7. The GLM service targets port 18916 and is separate from the Gemma pool.

Third53264 adds an independent editorial check after both Gemma blind solves and votes. Pre53264 identified 33 eligible Qwen drafts from 53255–57 and 53261–63. GLM reviews those. Pilot53265 assigns GLM original generation in econometrics, computer science and psychology, with Qwen 3.8 inspecting its drafts. Gate53266 replays request digests, row identity, judge independence and positive decisions before manual selections may enter the registration path. Deployment and sample quality still require verification.

GPU 1 passed generation at 13:45:28. All seven vLLM commands covering eight GPUs were checked in procfs for 0.95. The first GLM launch failed on the fused in_proj_qkvbfg_a projection. The checkpoint omits the forget_gate path segment from projection weight names but includes it in the quantization ignore list. Sibling local-glm/alias.py creates a separate config adding 68 aliases verified against actual f_a_proj and f_b_proj weights. The weight shards and expert quantization groups stay unchanged. Serve2.sh specifies tokenizer mode hf for the direct template because the native renderer rejects custom templates. Retry2.sh requires both language probes and the known-good and known-bad editorial probes before launching the two GLM roles.

At 13:48:43 GLM passed English and Danish generation and returned accept for 14 and reject for 24 on the three bags of five minus one control. Third53264 and third53267–69 recorded 39 accepts and eight rejects across 47 Qwen drafts with prior dual Gemma approval. GLM accepted the flawed ceiling-effect item 12991 and rejected the correctly weighted library estimate 5552. Retain manual inspection and measure false rejections. GLM generation produced 59 parseable drafts from 60 attempts, with 48 matching slots before overlap screening. Qwen review of these drafts is conditional on both Gemma approvals. No throughput gain in published rows established yet. Joint53273 found no alerts across 93 selections including five newly inspected Qwen drafts.

Reg53272 queues eight AQuA selections after joint54202 verified 71 rows. Reg53274 queues 24 symbolic selections from 54121 and 54123 after reg53253. Compare54123 checked 419 rows with zero alerts. Continue53271 waits for changed registration inputs before staging round 110.

### Round 107 publication and GLM pilot review

Track53220 verified 453,338 provisional rows in 4a023698a774, gaining 113 and losing zero published UIDs. At 13:53:35 the trailing hour across three receipts gained 386 and lost one, net 385. QA chunk auditing still ran. Track53243 measured 132 additions to the staged lexical screen for round 108, including one pro-domain flag on 21560. This is separate from publication.

In 53265, 48 slot matches yielded 31 after overlap screening, 19 dual Gemma passes, 15 Qwen approvals and five manual selections (1846, 1868, 3199, 12759 and 12964). Hold 12783 because opposite effects need not cancel. Four independent solves returned an error on the Gemma 26B side. The retained receipts cannot differentiate a response format failure from a client error. Topics53280 adds failure diagnostics. Joint53279 verified 102 selections without alerts, including four Qwen psychology items from 53269. These registrations wait for the round 108 screen. The third-model review applies to these new exam waves, not retrospectively to prior publications or unrelated source reconstruction.

Compare54097 verified 443 symbolic rows without alerts. Reg53278 queues 24 further selections from 54046 and 54097 after reg53274. Wave 53277 tests the GLM path on statistics, physics and college mathematics.

### Round 108 screen on 2026-12-19

Continue53201 adopted 1a0260812bf1 at 13:55:00. Reg53249, reg53255, reg53269 and reg53272 registered the world history, statistics, psychology and AQuA selections. Publication still needs verification. Track53289 monitors round 110. GLM wave 53277 produced 57 valid drafts, 55 slot matches, 21 overlap survivors, 12 dual approvals and nine Qwen approvals. Retain 1097 and 5587 after independent inspection. Hold 5489 because random assignment does not exclude sampling variation, and 5511 because the bin edges need not be symmetric. Joint53284 compared 104 rows with zero alerts. No selections from 53280–82. Waves 53285–88 distinguish incomplete solves, model mismatches and invalid answer format in the failure logs.

Idiom53283 proposed 86 Danish glosses. Nineteen survived prior-expression filtering and 13 had evidence from at least four documents across two corpora. Score and manual review remain separate checks.

### Early screening trial on 2026-12-19

Triage53290 adds deterministic holds for equivalent physical quantities, repeated zero answers, conditions that state the requested invariant, verbatim option leakage and missing external inputs. Replay over 193 prior queue entries from waves 53248–50, 53255–57, 53261–63, 53265, 53267–69, 53277 and 53280–82 flagged 1849 and 1054. Both had been independently held. This small retrospective sample does not establish a general false-positive rate. Topics53291 uses this before model review and prepare53295 pins the filter for the associated registration. Group53295 extends joint comparisons from the previous selection list.

The new per-request diagnostics found incomplete Gemma 26B solves on 4884 and 9951. The latter was incomplete again on retry. Do not infer the same cause for earlier unspecific failures. The 53288 manual selection holds 12946 despite independent model approvals because the nearest existing C item also uses a supervisor scoring prescribed steps to measure fidelity. Selected 12901 for proof replay. Reg53253 installed the first 23 symbolic replacements, including family 63 through installer 53925. The two remaining installer checks are serialized on manual2390.lock.

### Review during semantic checks on 2026-12-19

Preflights 53296, 53297 and 54604 replayed eight more selections across physics, business ethics, psychology, biology and econometrics. Joint54604 checked 112 rows with zero alerts. Batch54605 extends that check to the five law selections from 54500. Defer54606 and defer54607 check for explicit deferrals after the round 109 screen before attempting any missed registrations. They do not replace partially installed batches.

The 53291–94 run produced 87 matched rows. Repeated incomplete independent answers from Gemma 26B occurred on 2912 and 8089. Topics54600 tests a shorter independent solve instruction and 768 tokens only on the single retry. The separate editorial verdict remains capped at 32 tokens. The quantitative pilot covers 115 topics with 110 matches before overlap checks. It permits stems of at least eight words while keeping the usual per-slot production checks.

Idiom53283 yielded six semantic survivors and five dual approvals. Cross53283 reported maximum 0.879946. Keep53283 retains 618, 674, 694 and 730 after reading contexts. Hold 611 because coming onto speaking terms need not imply prior conflict. Handoff53283 waits for a successful direct-pool replay and the round 109 lexical screen before installation.

Reg53253 completed all four installations totaling 60 rows. Verification and publication are distinct. Dry53283 confirms 222 to 226 direct idioms. Joint54605 checked 117 rows with zero alerts. Law54608 waits for successful dry replay before queuing 54500. Of 110 matched short quantitative items, 16 passed early screening. The lexical threshold held 90 including 52 that also reached the semantic threshold. Four more failed only the semantic check. Prefer distinctive multi-step scenarios for future math drafting and keep the overlap thresholds unchanged.

### Quantitative comparisons and execution on 2026-12-19

Compare54616 confirmed the short pilot 54600–03 matched 110 of 115 attempts and cleared 16 early screens. Manual inspection retained 1969, 1950, 2306 and 2395. The multistep pilot 54610–13 matched 92 of 106 attempts and cleared 18 screens. Only 1947 and 1942 survived manual inspection. The early pass share rose from 14.5% to 19.6% of matches, with fewer final selections. These unmatched samples do not establish an improvement. Joint54616 checked 123 selections with zero alerts. Hold the permutation item at 77 because the explanation incorrectly describes 10 as the product of 3 and 2. Arithmetic54617 catches this and two other incorrect equalities in pilot drafts. It skips common finite field and ring contexts after testing found a correct equality in F3 flagged as ordinary arithmetic. It is a narrow heuristic, never proof of correctness.

Pipeline54615 runs the stages for one wave in a single Python process, keeping overlap inputs under the shared screen lock and checking the third review receipt count against dual approvals. The first macroeconomics run took 145 seconds including 52 seconds drafting and 53 seconds on overlap. Four dual approvals were all rejected by Qwen. Waves 54618–21 use this runner, request only the worked solution and screen arithmetic before model review. Reg53274 verified both symbolic modules for 24 rows. Reg54622 waits for the 109 screen to register another 21 after compare54333 checked 476 rows without alerts. Law dry54500 passed and joint54605 cleared 117 rows. Its registration is also waiting for the screen.

### Cross-review on 2026-12-19

Waves 54618–21 used Qwen3.8 27B twice, Qwen4 35B-A3B and GLM-5.3-Flash respectively. Both Gemma models solve blind and review. Third53264 calls GLM for Qwen drafts and Qwen3.8 for GLM drafts. Manual review retained 4867, 7612, 7814 and 3205. Joint54625 checked 127 with zero alerts.

Review54627 separately revisited 137 unpublished coding candidates with prior Gemma approvals. Matching UID votes show 67 dual accepts, 63 GLM-only accepts, four Qwen3.8-only accepts and three dual rejects. This measures disagreement on a selected pool, not judge accuracy. Extra54626 checked 276 cases for weighted index 1215a285 with both solutions. Build54628 requires both supplemental approvals and original digest matches before eligibility.

Round 108 published 453,443 provisional rows at 14:20 CET, leaving 46,911. Track53243 compared the two manifests and found 105 additions and zero losses. Speed54629 measured 345 net over the preceding hour. The 132 new lexical candidates and 73 removals at staging therefore do not measure published change. Continue54629 and track54629 wait for the round 111 handoff. Dry54628 replayed the weighted-index item. Hold 9eef3a54 and d5b27dcf despite both extra approvals. Theme54635 found range sums f8705bb4 and union with exclusions 32accf97 and d51647a4 with closely related core logic. Joint54703 cleared 122 selections and dry54700 verified five law items for registration. Waves 54630–33 target geography, conceptual physics, college computing and microeconomics.

### Round 109 screening and additional reviews on 2026-12-19

Track53259 identified 146 additions and 92 removals in the staged lexical screen 08f7e27abfb8 with no new flags. These are candidate changes only. Joint54634 checked 138 including 54700 and found zero alerts. Dry replay verified 1744 from conceptual physics and 1002, 1082, 1055, 1057 and 1038 from computing. Hold geography 3490 even after three approvals. Its 20,000 ha subset exceeds a 40 km² plain. Area54642 reproduces the defect and passes equal-area, unrelated-region and mixed-unit controls. It checks a narrow subset of English land-area constructions in chooser 54643. Hold 1019 because the cache explanation claims four resident blocks when only two were loaded.

Reg54641 queues the 20 symbolic selections 54423 and 54470 after compare54470 checked 463 with no alerts. Handoff53283 failed before installation because noclobber refused to open an existing shared lock for truncation. Handoff54640 reuses the successful dry receipt and opens the same lock in append mode before flock. Waves 54636–39 cover two psychology cohorts, philosophy and prehistory. Wave 54643 covers geography and sociology.

Joint54645 checked 142 rows without alerts. Manual selections 12731, 5185, 4972 and 10276 passed dry replay. Hold 12505 because a score below the instrument minimum is impossible and 10308 because charcoal in the fill need not date post construction. The superficially similar platform announcement near 5185 tests echoic memory, distinct from distinguishing semantic and acoustic attention cues. No selections from 54643. Waves 54646–49 issued 125 requests across school mathematics, econometrics, formal logic and astronomy, asking writers to check assumptions explicitly.

Reg54628 confirmed installation of the weighted-index gate. Defer54606 recorded 16 and eight symbolic installations. Reg54700 installed five law questions. Compare54896 found zero alerts across 495 symbolic rows. Reg54650 queues 54846 and 54896 for 11 more rows. Defer54651 watches the round 110 screen for explicitly deferred exam registrations under the same writer lock. It skips completed waves and holds partial writes for inspection. Installation counts remain separate from publication.

### Review funnel and prompt correction on 2026-12-19

Funnel54652 checks draft identity, review coverage and third-judge coverage. For waves 54630–33, 54636–39 and 54643 the counts were 212 attempted, 205 drafts, 171 matched, 105 screened, 62 dual approvals, 49 third approvals and ten manual selections. Of the 66 overlap holds, 47 were lexical alone, six semantic alone and 13 both. Computing 54632 yielded five selections from 25 attempts. Pilot 54653–54 asks for explicit traces.

Waves 54646–49 yielded 123 drafts from 125 attempts, 103 matched, 37 screened, 15 dual approvals, nine third approvals and three manual logic selections. Joint54655 covered 150 rows including 54710 and 54720 with zero alerts. Hold 2535 because both universal statements hold for an empty table and 365 because a Polaris altitude of 15 degrees contradicts the Norwegian setting. Held 4354 because a map projection center need not be the dilation center. There were 23 incomplete responses and five invalid formats across attempts including retries. The blind solver had conflicting instructions to justify the result and answer with a letter only. Waves 54656–59 omit the final letter-only line from the review copy. Test54660 checked both permutations in each script against a fixture, including preservation of the answer and non-thinking setting. The production question remains unchanged. This test does not establish a change in review yield.

### Danish and programming follow-up on 2026-12-19

Reg54640 installed four idioms, increasing direct coverage from 222 to 226. For 54663, 44 authored glosses yielded 16 distinct expressions, nine with corpus support, four after semantic screening and three with both Gemma approvals. After checking concordances, retain 636, 669 and 727. Dry54663 shows 226 to 229, pending registration after the round 110 screen. Reg54641 installed 12 and eight symbolic rows. Compare54924 checked 507 with no alerts and Reg54664 queues 12 further rows.

Computing 54653–54 yielded 29 matches out of 60 attempts, 16 screened and nine third approvals. Retain 1013 and 1039 after independently tracing iterator exhaustion and distinct trie terminals, plus 3269 after testing adjacent separators. Joint54662 covered 153 with zero alerts. Hold 1083 because increment ten happens on the tenth iteration, and 1031 because two options identify the same root.

Waves 54656–59 yielded 71 matches from 93 attempts, 18 screened, 11 dual and four third approvals. Two of 18 review records had transport status versus five of 37 previously. Subject mix changed and these small groups cannot establish an effect from the prompt correction. No manual additions. In particular 6894 should specify a tie convention because every prediction from 4 to 6 minimizes absolute loss. Waves 54666–69 use the corrected review prompt for 120 new attempts. Joint54730 checked 130 law and prior selections without alerts. Three additional law items passed dry replay.

### Round 110 staging on 2026-12-19

Round 110 started staging at 14:38:52 CET. Continue54674 and track54674 wait for the round 112 handoff. Waves 54666–69 matched 114 of 120 attempts. Of 74 screened items, 40 passed both Gemmas, 30 passed the third judge and seven passed manual review and dry replay in preflight54673. Joint54673 checked 163 with zero alerts. Hold the burial question 10080 because the stem calls the second pit later. Hold 10215 because seed concentrations alone do not measure changes in processing activity.

The 59 Danish expressions in 54671 yielded 15 attested, four clear and three dual approvals. Keep 430 and 579. Hold 638 given the multiple senses in the inspected concordances. Cross54677 checks both pending Danish batches together, maximum 0.896532. Dry54671 confirms two new slots independent of the three in dry54663. Reg54678 queues the six arithmetic selections in 55112 and 55122 after combine55132 preserved the existing 113. Exclude 55102 because its updated lexical check failed.

Free54675 excludes both physical rows and logical source slots already in the MMLU Pro screen. Of 95 remaining ten-choice slots in the selected length band, 41 entered 54676 generation. Chain54676 lacks its shell variable n for postprocessing. Post54676 waits for generation termination and validates index completeness before performing that work. Last54676 checks review coverage before the GLM cross-review.

### Round 109 publication on 2026-12-19

At 14:42:23 CET snapshot 08f7e27abfb8 reached 453,548 provisional rows, leaving 46,806. Speed54679 found 326 additions and three losses across the preceding hour. Loss54680 verified 108 additions and three losses versus 108, including recovery of Pro slot 642. Two new drafts duplicated verified MMLU Pro slots 1896 and 3958 at cosine 0.991 and 0.979. A third displaced reviewed slot 3475. Hold54681 verified these three against both manifests and queued exact draft exclusions for the round 110 writer window. Protect54685 tested protection for 30 verified pro512 assignments against new incoming pro drafts, preserving pro-extra and unrelated slots. It found six historic collisions already handled by individual exceptions. Verify recovery after publication.

Post54676 recovered all 41 records. Of 36 drafts, five screened, three passed both Gemmas and two passed GLM. Hold 4003 for unspecified converter configuration. Retain 6038 after recomputing GDP in base-year prices and comparing the distinct held definition prompt. Within54682 checked 203 items with no alert for this addition. Dry54682 passed. Reg54684 queues eight Faroese supplements with unchanged English parents, two Gemma approvals, no Divvun issues on the selected rows and zero alerts across 515 in compare54948.
