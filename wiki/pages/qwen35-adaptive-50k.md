---
type: Plan
title: Qwen3.5 adaptive continuations through 50K
description: Scheduler handoff, checkpoint checks and evaluation cadence for the three adaptive arms.
tags: [qwen, looping, routing]
status: draft
last_updated: 2026-12-21
confidence: medium
---
# Qwen3.5 adaptive continuations through 50K

See the [original experiment design](qwen35-dfm16-arms.md).

The user’s 50K instruction supersedes the earlier indefinite A hold and the 30K endpoints for B and C. The [existing sequence](../../logs/repairs/qwen35-dfm16/sequence_hybrid.py) retains B+D and C through 30K with their sweeps. The [continuation coordinator](../../logs/repairs/qwen35-dfm16/sequence50.py) then uses all eight GPUs in order A, B+D, C. See [live state](../../logs/repairs/qwen35-dfm16/sequence50.json). It releases only A’s original 30K hold after validating the offloaded generation, process identities and GPU availability. A resumes in place under its existing scheduler.

The [new SQLite plans](../../logs/repairs/qwen35-dfm16/extend50.py) continue B and C from their respective step 30,000 checkpoints in separate output directories. Both retain the original 50K learning-rate schedule and objectives. [Resume checks](../../logs/repairs/qwen35-dfm16/check50.py) verify sharded optimizer metadata and the exact row cursor at dispatch. D continues alongside B from the matching saved predictor and optimizer. Initial CPU checks used A’s 30K checkpoint for cursor resolution and D’s 19,500 state for predictor restore. B and C’s own 30K checks remain pending until dispatch.

Each arm’s [staged sweep](../../logs/repairs/qwen35-dfm16/stage50plans.py) evaluates 35K, 40K, 45K and 50K together after reaching 50K on the same 250,000 held-out rows. CPU reports can overlap the next arm. Check the coordinator log for failed evaluations before comparing results.

## B and D at 30K (2026-12-18)

B completed its [sweep](../../logs/repairs/qwen35-dfm16/thresholds-b/results.csv). The pending B check above is superseded by a CPU check of B’s own 30K sharded optimizer metadata and cursor 18,033,180 plus successful D predictor and optimizer restore. C started at 02:21 CET.

On 250K examples at threshold 0.50, B reached 29.121% teacher-forced exact at 3.27 mean passes versus [A](../../logs/repairs/qwen35-dfm16/thresholds/results.csv) at 28.688% and 1.56 passes. On the [225K test subset](../../logs/repairs/qwen35-dfm16/thresholds-b/utility.csv) after calibration, D exact reached 29.167% at two token-weighted passes versus B at 28.190% and fixed two at 29.000%. D exact had worse cross-entropy (0.9307 versus 0.8970 and 0.9147). At three token-weighted passes it tied fixed three within 0.003 percentage points.

## 50K comparison and Adaptive E (2026-12-18)

The user approved the full comparison followed by E. The [dispatcher](../../logs/repairs/qwen35-dfm16/compare50/dispatch.py) is armed behind A, B+D and C through 50K. Check [state](../../logs/repairs/qwen35-dfm16/compare50/state.json) and [progress](../../logs/repairs/qwen35-dfm16/compare50/dispatch.log) before any restart. The [launcher](../../logs/repairs/qwen35-dfm16/compare50/start.sh) requires fresh pending plans. Do not start a second copy. Failed evaluations are recorded separately and CPU publication does not gate E. The relaxed-KL 500–1,000 RL fork and clean Set C training remain unscheduled ideas.

The [paired comparison](../../logs/repairs/qwen35-dfm16/compare50/compare.py) reuses the 250K sweep files. For all policies use the same seed-42 split as D. Calibrate two and three token-weighted middle-block passes on 25K rows using scores and lengths. Report achieved depth, exit distribution, target-token cross-entropy, teacher-forced exact and paired uncertainty on 225K other rows. D uses B’s checkpoint and its detached exact rescue minus damage estimate. The D CE and combined variants remain diagnostic. The [30K rehearsal](../../logs/repairs/qwen35-dfm16/compare50/comparison-ab-30000.csv) reproduces D exact at 29.167% for the two-pass budget.

The [production plans](../../logs/repairs/qwen35-dfm16/compare50/plans.py) use the external Qwen no-thinking suite with 1,045 inference jobs and 441 merges per policy, generation archival, the normal semantic headline and local-only reporting. Plain uses its native single pass. Combined runs at two, three and four. A, B, C and D each use both calibrated thresholds. E follows with two further production runs after its training and sweep. Each policy has a separate SQLite plan, serving directory, checkpoint receipt and results. The [summary](../../logs/repairs/qwen35-dfm16/compare50/summary.py) writes production.csv and all_metrics.csv in the comparison directory.

The [exporter](../../logs/repairs/qwen35-dfm16/compare50/export.py) unrolls the shared middle layers into separate serving caches. The isolated [vLLM adapter](../../logs/repairs/qwen35-dfm16/compare50/plugin/router50.py) restores injection, gating and prompt-level routing. It retains the decision across decode batches. Prompt logprob requests use only the first token for routing to avoid looking at the scored suffix. Adaptive batches execute all four middle passes and select the appropriate hidden state before the final eight layers. Selected depth is a logical budget, not measured speedup. Production uses frozen thresholds and reports actual selected token depth, which may drift from calibration. Compare task quality separately from latency.

The [E plan](../../logs/repairs/qwen35-dfm16/plan_e.py) starts from the common 10K seed at row 6,011,199 and ends at 50K. [GainHead](../../models/qwen35_gain.py) trains the three conditional stop decisions jointly with the backbone. Utility is exact success minus mean CE capped at four minus B’s quadratic depth cost. The signed target weights the next pass and the average gain per additional pass over all later exits equally. Magnitude-weighted binary log loss trains every exit. The auxiliary expected CE uses detached routing probabilities. The ramp and deep supervision follow B. Thresholds and replay cover every 5K from 15K through 50K after training.

[CPU tests](../../logs/repairs/qwen35-dfm16/compare50/tests.log) covered delayed rescue, gradient direction, D predictions, request reordering and injection. The [seed test](../../logs/repairs/qwen35-dfm16/adaptive-e-50k/cpu.log) checked packed isolation and gradients. All plans passed combined artifact isolation. GPU parity is pending until C releases the GPUs at 50K. Each [qualification](../../logs/repairs/qwen35-dfm16/compare50/parity.py) checks two greedy tokens against [native inference](../../logs/repairs/qwen35-dfm16/compare50/reference.py) on 32 prompts, and checks aggregate adaptive route counts. Failed policies are excluded and flagged.

## Completed 30K comparison (2026-12-18)

C finished its threshold sweep and A resumed in place. At threshold 0.50, [C](../../logs/repairs/qwen35-dfm16/thresholds-c/results.csv) used 3.93 passes on average and scored 29.200% teacher-forced exact on 250K examples. In the [matched comparison](../../logs/repairs/qwen35-dfm16/compare50/comparison-abc-30000.csv) on the other 225K rows after calibration, C scored 27.955% and 28.263% at two and three token-weighted passes. D exact led the four learned routing policies at both budgets. The CSV’s combined-baseline delta columns are placeholders at 30K because the script only loads the combined control at 50K.

## A at 50K and B+D restart (2026-12-18)

A completed the [50K sweep](../../logs/repairs/qwen35-dfm16/thresholds-a-50k/results.csv). The [225K comparison](../../logs/repairs/qwen35-dfm16/compare50/comparison-a-50000.csv) gives A routed versus fixed exact of 29.506% versus 29.776% at two token-weighted passes and 29.912% versus 29.944% at three. At two, routed CE improves from 0.8948 to 0.8861. Plain one-pass exact was 29.807% and combined four-pass exact was 30.222%. B resumed at row 18,033,180 and D restored step 30K. Both logged updates beyond 30K.

## B+D at 50K (2026-12-19)

The [225K comparison](../../logs/repairs/qwen35-dfm16/compare50/comparison-ab-50000.csv) shows D exact at 30.095% versus B fixed two at 29.864%. The paired difference is +0.231 percentage points (SE 0.025), with worse CE of 0.9280 versus 0.9069. At three token-weighted passes the difference is +0.006 points (SE 0.019). The [utility sweep](../../logs/repairs/qwen35-dfm16/thresholds-b-50k/utility.csv) tracks D as B’s backbone also changes. These comparisons do not isolate router learning over time. C resumed at 04:57 CET.

## Explicit pause of C (2026-12-19, 12:54 CET)

The user paused C at step 46,200. Its [pause receipt](../../logs/repairs/qwen35-dfm16/adaptive-c-50k/pause-user.json) identifies generation 1. The checkpoint passed completeness checks, the offload receipt matched and the trainer owned zero GPU memory. Preserve the explicit hold until the user requests resumption. The scheduler retains its running lease and the comparison and E wait behind C. Seven separate vLLM engines remained resident at offload. Recheck all devices and process identities before restoring.

## Conditional resume of C (2026-12-19, 21:32 CET)

The user authorized resumption as soon as all eight GPUs are free, superseding the indefinite hold above. The [one-shot watcher](../../logs/repairs/qwen35-dfm16/adaptive-c-50k/resume-free.py) polls every five seconds for no compute processes and less than 4 GiB used on each GPU. It verifies the original generation, live identities and specific user hold before requesting restore through the existing supervisor. [Watcher state](../../logs/repairs/qwen35-dfm16/adaptive-c-50k/resume-free.json) distinguishes waiting, restoration and confirmed step advancement. All eight GPUs were occupied at activation.

The watcher requested restore at 21:35:56 CET and confirmed in-place progress at step 46,203 at 21:36:46. The hold was released and the watcher exited. C passed 46,789 with all eight GPUs active.

## Production retry and E interruption, December 20

C reached 50K at 23:15 CET December 19 and finished its sweep at 23:27. All 12 production qualifications failed before generation because the vLLM FlashInfer sampler could not find nvcc. The queue advanced to E. The [serving wrapper](../../logs/repairs/qwen35-dfm16/compare50/serve) now selects the audit CUDA toolkit including its target headers and libraries. The [sampler build](../../logs/repairs/qwen35-dfm16/compare50/rebuild.log) completed for SM100a.

The user directed immediate retry followed by resumption. This supersedes waiting for E to finish. The [retry controller](../../logs/repairs/qwen35-dfm16/compare50/window_e.py) requested step 26,090, verifies the checkpoint and offload, reuses the 32 native reference prompts per policy and dispatches the existing SQLite plans only after parity. Its own hold releases after GPU drain. Check [retry state](../../logs/repairs/qwen35-dfm16/compare50/retry12.json) and [retry log](../../logs/repairs/qwen35-dfm16/compare50/retry12.log) for outcomes. The original dispatcher retains the first attempt’s failure list.

E offloaded at 26,090 with zero trainer GPU memory remaining. All 12 configurations passed the retry checks with 31 or 32 matches out of 32 at each token position. D at three passes shifted 194 of 3,454 selected tokens from depth three to two relative to the reference, within the predeclared tolerance. The other seven adaptive configurations reproduced the aggregate depth counts. Plain production started at 06:26:41 CET. All eight servers returned successful chat completions and the judges processed requests by 06:29:41.

## Stop-token correction, December 20

The 06:26 plain run is superseded. By 07:18 CET it had 152 completed inference jobs, but almost all sampled server completions had hit the length limit and two engines showed no token progress. The serving snapshot used only token 248044. All 250,000 validation targets ended in 248046 (im_end) followed by 198 (newline). The two-token parity check deliberately ignores EOS and could not catch this. The stall cause is unconfirmed.

The [configuration builder](../../logs/repairs/qwen35-dfm16/compare50/plans.py) and all 14 local generation configs now include both 248046 and 248044. The prior plain results remain isolated. Use the [new plain plan](../../logs/scheduler/q35-dfm16-50k-plain1-eos/plan.tsv) for scoring. Its 2,202 rows passed preflight and isolation against the 30,828 existing rows. The [replacement controller](../../logs/repairs/qwen35-dfm16/compare50/window_e_eos.py) took over E’s existing hold with the same resume condition. Do not restart the old controller.

## Tokenizer and rescore preflight, December 20

For every model, resolve EOS, padding and end-of-turn tokens from its own tokenizer, generation config and actual chat template. Verify against training targets and a small live completion sample before scaling out. Check finish reasons and preserve generated token IDs or unstripped raw output for later rescoring. The Qwen builder now resolves IDs from tokenizer files. All 14 serving configs matched. The corrected baseline recorded 796 stops and 88 length limits in an early sample.

Before regenerating, check saved outputs for recoverable first turns. The [archive audit](../../logs/repairs/qwen35-dfm16/compare50/recover_plain.py) truncated 1,230/1,319 GSM8K and 4,727/5,000 MATH generations at the first turn delimiter, retaining the rest unchanged. Production extractors and graders yielded provisional 59.51% and 12.34% respectively. Keep these diagnostics separate from the corrected production run. None of the 4,853 DFM, 541 Danish IFEval or 440 EuroEval IFEval outputs checked exposed the delimiter or completion token IDs. Text alone cannot identify stripped boundaries reliably. Rejudge any changed answer for judged tasks.

## ULT 20-task comparison, December 20

The user's reduced scope supersedes the 441-task production queue for all 12 current policies and E2/E3. The [new plans](../../logs/repairs/qwen35-dfm16/compare50/ultplans.py) use the ULT A08 plan as a template, retaining the Qwen model, serving adapter, chat template and tokenizer-specific stops. This changes evaluation coverage, not the 50K source checkpoints or training schedule. The [ULT scorer](../../scripts/ult_report/summary.py) checks 57,228 examples per policy across 162 inference jobs, 77 exports and 20 merges. Average the 20 scores equally (seven English, three math/code and ten Danish). This is separate from the usual production headline. Qwen uses raw weights, while the ULT reference plan uses EMA.

ULT uses five shots for MMLU high school European history instead of the production override of three. [ULT summaries](../../scripts/ult_report/paper_tasks.py) use 500 examples each, seed 4242, without BERTScore. GovReport inputs are capped at 7,000 characters instead of 9,000. Nordjylland uses test parquet and 256 output tokens instead of the normal evenly spaced subset and 128 tokens. Angry Tweets, DAISY and Danish HellaSwag use ULT's specific task implementations.

The corrected full baseline was stopped and archived. The [reuse record](../../logs/scheduler/q35-ult20-50k-plain1/reuse.json) maps 104 completed jobs from that run to the new plan (72 math and 32 Danish IFEval). The [current controller](../../logs/repairs/qwen35-dfm16/compare50/ultwindow.py) retains E's original hold and resumes E in place after GPU drain. Follow [current state](../../logs/repairs/qwen35-dfm16/compare50/ult20.json) and the local ult20.csv. The old E full plans have stop requests so the original dispatcher exits after completing E's sweep and qualification. The [E continuation](../../logs/repairs/qwen35-dfm16/compare50/ulte.py) waits for that exit and checks parity before launching the two reduced E plans. Leave the old full-plan stops in place.

## Parallel ULT scheduling, December 20

The [parallel controller](../../logs/repairs/qwen35-dfm16/compare50/ultparallel.py) supersedes ultwindow.py. The eight-GPU serial queue left seven servers idle while plain MMLU shard 1 stopped advancing at 3,063/3,511 on GPU 2. A retry also stalled on GPU 0. Recycling only the affected engines let the scheduler retry with smaller client batches. Batch 32 finished. The reason for the stalls is unresolved. Use [live per-engine counters](../../logs/repairs/qwen35-dfm16/compare50/ultmonitor.py) to distinguish queued requests with no token progress from idle servers or cold compilation.

Combined4 kept its in-flight eight-GPU runner. The [group dispatcher](../../logs/repairs/qwen35-dfm16/compare50/ultgroups.py) gives A/B/C/D independent two-GPU SQLite runners with disjoint CPU sets, followed by Combined2 and Combined3 on four GPUs each as capacity becomes available. The [E watcher](../../logs/repairs/qwen35-dfm16/compare50/ulteparallel.py) supersedes ulte.py and schedules qualified E variants on four GPUs each. Model paths, generations and serving caches stay independent. The wrapper seeds empty Triton caches with complete local compilation groups from the same GPU in plain, to reduce repeated compilation.

[Plain](../../logs/scheduler/q35-ult20-50k-plain1/report20.json) completed all 20 tasks at 28.51 overall. The strict format invalidated 100% of Winogrande and 98.81% of ARC. Saved answers include prose containing an option letter. Preserve the official scores and report any relaxed parsing separately.

## Serving concurrency trial, December 20

Combined4 initially sustained 64 active sequences per GPU with hundreds queued. Early decode-heavy samples showed median 46% GPU utilization at roughly 2,700 generated tokens/s per GPU. Eager inference with a shared middle block unrolled to four passes leaves gaps between small kernel launches. The adaptive serving adapter also executes all four passes before selecting states. Logical selected passes therefore do not measure accelerator savings in this comparison.

The [batch experiment](../../logs/repairs/qwen35-dfm16/compare50/ultbatch.py) changes only the maximum concurrent sequences on unclaimed plans after validation, preserving the 16,384-token batch budget, stop tokens, model and scoring. A2/C2 start at 128 and B2/D2 at 256. [Throughput sampling](../../logs/repairs/qwen35-dfm16/compare50/ultperf.py) records utilization, token deltas, queues and preemptions. This is an operational comparison across policies, not a paired benchmark. Batch changes may affect greedy ties. Do not mix those data with the 64-sequence parity test.

**Superseded before dispatch on December 20.** The user requested client-controlled concurrency and a 1,024-sequence server ceiling. The 128/256 trial never ran. All twelve unstarted plans including E2/E3 were revalidated and updated to 1,024, as was the Qwen production builder. An explicit per-plan max-num-seqs takes precedence over the shared pool server-concurrency setting. Keep them aligned and use the benchmark clients to control offered load. Plain and the already running Combined4 retain 64 for this run. The separate short parity test remains at 64.

## Danish IFEval repetition, December 20

The [archived length audit](../../logs/repairs/qwen35-dfm16/compare50/inspect_lengths.py) found 450 of 541 corrected Plain answers terminated at the length limit (median 16,317 generated tokens in this group). For 403 of these, the last 2,000 characters occurred verbatim earlier with no overlap. The other 91 stopped on token 248046 (median 24 tokens). Strict prompt success was 138/450 and 51/91 respectively. This is descriptive and confounded by prompt difficulty. The first 54 accessible Combined4 answers included 51 length stops, 49 with repeated final spans. That partial sample is biased by completion order.

Danish IFEval uses greedy decoding without a separate short output limit in this plan. Repetition can consume nearly all of the 16,384-token context. This persisted after the EOS correction. The sampled natural stops confirm that im_end is recognized. Keep the official task unchanged for comparability. Distinguish token progress on long generations from a stalled engine with no token progress.

## Blackwell GDN serving stall and recovery, December 20

The first adaptive ULT run is superseded. All eight engines stopped advancing with nonempty request queues, high utilization and near-idle power. Client retries also stalled, including one at 53 active sequences. Synchronous CUDA launches on selected replacement workers distinguished transient compilation pauses at zero GPU utilization from an active device spin. On B2, GPU 2 had 151 active requests and remained at 46,216 generated tokens. Repeated [worker stacks](../../logs/repairs/qwen35-dfm16/compare50/diagnosis/trace-1898431.log) from 08:24:47 through 08:25:55 CET showed the FlashInfer Blackwell chunk_gated_delta_rule_sm100 prefill call at gdn_prefill.py line 279. This identifies the blocking operation on that worker. The precise internal cause and the other original workers' stacks are unknown.

Use the [Triton ULT plans](../../logs/repairs/qwen35-dfm16/compare50/ulttriton.py) for all twelve remaining policies. These use --gdn-prefill-backend triton, keep FLASH_ATTN, disable synchronous tracing, and retain 1,024 max sequences with client batching. The 39,784-job combined isolation check passed. The four incomplete policies restart in fresh -triton folders so their scores do not mix backends. Plain (28.51) and Combined4 (26.42) were already complete with FlashInfer and a 64-sequence limit. Cross-backend differences could affect close comparisons.

All eight adaptive [native checks](../../logs/repairs/qwen35-dfm16/compare50/qualtriton.log) passed at 1,024. The first and second token matched in 30 to 32 out of 32 cases per position. A/B/C matched aggregate route counts. D2 shifted 106 of 3,454 tokens from two to three passes and D3 shifted 194 from three to two within the established tolerance. Combined2/3 are checked before their respective launch. E follows its original training, sweep and qualification schedule.

The [stall guard](../../logs/repairs/qwen35-dfm16/compare50/stallguard.py) runs from the performance sampler during this comparison. It requires active work, prior output, no advancing prompt, generation or completion counters and at least 98% utilization for 150 seconds. It checks engine and server identity, backend, plan, stop flags and live counters before allowing one replica recycle per policy/GPU. The scheduler retries unfinished work. A timer alone is insufficient during compilation or long IFEval answers.

## Offline client incident (2026-12-20)

MATH shard clients listed configurations on the Hub even with all seven subsets staged. HTTP 429 responses and subsequent default-config cache failures caused retries and shared server recycling. A2/B2/C2/D2 recorded 9/5/6/21 retries before stabilization. The [standard loader](../../evaluation/benchmarks.py) now reads the complete cached test revision 21a5633873b6a120296cce3e2df9d5550074f4a3 directly and uses explicit subset names otherwise. All 5,000 questions and answers matched plain1 across 64 shards. GEC DaLA also needed a default-only offline cache fallback for giannor/dala_gen_v3. Socket-audited initialization of 8 standard and 12 DFM tasks covered 57,228 rows without DNS or connection attempts. See [offline client policy](training-continuity.md#offline-evaluation-clients-2026-12-20).

## Danish IFEval at the start of ULT20 (2026-12-20)

This supersedes the earlier standard-first ordering for pending runs. A3–D3 reached 130/162 with only the 32 long Danish IFEval shards left on each GPU pair. The [ULT builder](../../scripts/ult_report/plans.py) and [campaign builder](../../logs/repairs/qwen35-dfm16/compare50/ulttriton.py) now place those inference shards first. The [queue update](../../logs/repairs/qwen35-dfm16/compare50/early_ifeval.py) reordered only unclaimed Combined 2, Combined 3, E2 and E3 jobs. Inputs, scoring, generation limits, dependencies and replica limits are unchanged.

The [coordinator](../../logs/repairs/qwen35-dfm16/compare50/ultgroups.py) assigns four disjoint GPUs per Combined checkpoint as each group becomes available, subject to the existing parity checks. Each first wave has room for 32 Danish IFEval and 40 standard clients at two CPU cores per client. This describes dispatch order, not guaranteed request arrival order. All four ready queues passed preflight and the combined isolation check covered 39,784 rows.

At the 09:05–09:08 CET handoff, the live scheduler confirmed Combined 2 on GPUs 4–7 and Combined 3 on GPUs 0–3. Each replica registered 18 clients in the initial wave, with 7–9 Danish IFEval and 9–11 standard shards. All 40 standard clients per plan reached the prompt-ready marker before server admission. Server startup took 96 and 90 seconds respectively. All eight replicas had completed requests by 09:08:07. This confirms preparation overlap, with initial Triton compilation still visible after admission.

## ULT20 results before E (2026-12-20)

All 12 [policy reports](../../logs/repairs/qwen35-dfm16/compare50/ult20.csv) published without failed policies. E resumed in place at 09:16 CET. The equal-task mean is highest for C3 (29.89), followed by C2 (29.59) and B3 (29.27), versus plain (28.51). C3 leads math/code at 43.82 versus Combined4 at 43.42. Combined2 and Combined3 score only 7.92 and 18.12 overall. The suffix is a calibrated target for adaptive policies and fixed depth for Combined. These are generation evaluations, separate from the teacher-forced sweep.

C2 leads Danish at 33.63 versus plain at 32.36. Removing the 108-example PIQA task as a sensitivity check reverses that comparison to 29.65 versus 31.74. ARC invalid rates reach 99.57% for C3 and 98.81% for plain. Audit response format and output limits before interpreting differences as knowledge or routing effects. Keep the official scores unchanged.

## Training duration and output diagnostics (2026-12-20)

C fixed-four validation loss on the same 250K examples fell from 0.8772 at 35K to 0.8750, 0.8724 and 0.8700 at successive 5K checks. Teacher-forced exact rose from 29.61% to 30.20%. The [depth comparison](../../logs/repairs/qwen35-dfm16/depthmatrix.md) shows that Combined at fixed depth two worsened from 1.746 to 2.817 between 10K and 50K while its four-pass loss improved.

The [saved-output audit](../../logs/repairs/qwen35-dfm16/compare50/format_audit.py) and [results](../../logs/repairs/qwen35-dfm16/compare50/format_audit.jsonl) cover 541 Danish IFEval prompts per policy. C3 hit max_tokens on 474 and repeated the final 2,000 characters verbatim earlier without overlap on 434. Plain recorded 450 and 403. No longitudinal generation comparison establishes whether more updates reduce repetition. Before extending training, recheck held-out offsets. Relative to C's 50K row cursor 30,053,863, the next six million epoch-zero draws contain 373 matches to 371 distinct validation50 response offsets. The existing split was filtered only for the 50K budget.

## Explicit E suspension (2026-12-20, 10:04 CET)

The user paused Adaptive E after its earlier in-place resume. This supersedes automatic continuation. Step 27,940 has a verified regular checkpoint and generation 2 offload receipt for all eight ranks with zero owned GPU MiB remaining. Keep the [supervisor hold](../../logs/repairs/qwen35-dfm16/adaptive-e-50k/control/hold) until explicit resume authorization. E2/E3 remain downstream of E completion.

## E resumed (2026-12-21, 06:57 CET)

The user's resume request superseded the December 20 pause. All eight GPUs were free. The existing scheduler supervisor restored generation 2 in place from step 27,940 after verification of the checkpoint, offload receipt and eight rank identities. The [training log](../../logs/repairs/qwen35-dfm16/adaptive-e-50k/control/training.log) confirmed the matching resume and optimizer progress past 27,943. The target remains 50K.

## Interim report and exact oracle (2026-12-21)

The [five-page report](../../reports/qwen35-adaptive/report.pdf) and [LaTeX source](../../reports/qwen35-adaptive/report.tex) cover the 50K controls, A–D, frozen probes and ULT20. E is pending. Rebuild with the hrm Python environment and `bash reports/qwen35-adaptive/build.sh`. The [analysis](../../reports/qwen35-adaptive/analysis.py) uses the existing 25K calibration and 225K test split. Its exact oracle succeeds if any exit is fully exact, distinct from the original loss-minimizing oracle. A, B and C reach 31.39%, 31.75% and 31.73% respectively. Picking the earliest successful exit and otherwise stopping at one fits both target budgets in hindsight. The [paired results](../../reports/qwen35-adaptive/routing.csv) put D2 at +0.231 points over fixed B at two passes, about 14% of the possible improvement. This is a retrospective upper bound. The serving adapter still executes all four adaptive passes.

## E interrupted after 30,997 (2026-12-21, 08:45 CET)

The earlier in-place resume succeeded but the last [logged update](../../logs/repairs/qwen35-dfm16/adaptive-e-50k/metrics.jsonl) was 30,997 at 08:17 CET, before the current host started. No live trainer, scheduler runner or local plan database was present at inspection. The [scheduler backup](../../logs/scheduler/qwen35-08b-dfm16-v6-adaptive-e-50k/state.backup.sqlite) passed SQLite quick_check but its running claim is stale. The latest ephemeral checkpoint at 30,500 records row cursor 18,333,896. All 8,171 storage extents fit their eight shard files. This is a structural check only. Recovery needs disk resume and scheduler recovery, including downstream evaluation coordination. The regular fallback is 30,000.

## E disk recovery (2026-12-21, 08:53 CET)

The preceding 30,997 count reflects the progress bar. The archived metrics end at 30,999, so the 30,500 recovery replays 499 updates. The [recovery script](../../logs/repairs/qwen35-dfm16/compare50/recover_e21.py) verified the ephemeral optimizer checkpoint and cursor 18,333,896, archived the old control and logs in adaptive-e-50k/archive-20261221, and rebuilt the training and E2/E3 SQLite plans from backups after isolation and preflight checks. The [restart coordinator](../../logs/repairs/qwen35-dfm16/compare50/restart_e21.py) started one scheduler-managed eight-rank trainer and retains the 50K sweep, parity checks and IFEval-first ULT20 plans. The training log confirms exact batch resume at 61,000. The first 16 replayed updates matched original batch numbers and input-token counts, with maximum absolute loss difference 0.000266. Offline W&B logging created a new local segment. The archived metrics preserve the superseded trajectory.

## Overlap E checkpoint preparation with GPU work (2026-12-21)

This supersedes sequential CPU staging before the E sweep. The [staging helper](../../logs/repairs/qwen35-dfm16/thresholds-e-50k/staging.py) prepared 15K through 45K on CPU during training. All seven files contained 335 tensors including six halt parameters. The packing check covered 6,677 packs and 44,480,217 targets. Cache receipts bind checkpoint metadata, rank files and local outputs. Missing files on a fresh host require restaging.

The live restart coordinator invokes the updated sweep scripts as subprocesses. At handoff the GPU sweep begins with 15K while the [CPU companion](../../logs/repairs/qwen35-dfm16/thresholds-e-50k/overlap.py) stages 50K. Each rank picks up 50K at its next checkpoint boundary after verification. The companion starts comparison after all eight 50K shard files are published, then exports E2 and E3 concurrently during the remaining sweep. [Preparation receipts](../../logs/repairs/qwen35-dfm16/compare50/e_ready.py) let the existing coordinator verify and reuse completed work. Native reference and Triton parity still gate inference. The [CPU test](../../logs/repairs/qwen35-dfm16/thresholds-e-50k/test_overlap.py) checked all checkpoint arrival orders, receipt invalidation and exact reproduction of the 26 prior comparison rows. The live E handoff remains unmeasured.
