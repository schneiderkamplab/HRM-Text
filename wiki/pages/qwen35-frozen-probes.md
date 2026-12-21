---
type: Plan
title: Qwen3.5 frozen first-exit probes
description: Measuring first-exit decisions on a fixed Qwen backbone.
tags: [qwen, looping, routing]
status: draft
last_updated: 2026-12-19
confidence: medium
---
# Qwen3.5 frozen first-exit probes

Part of the [adaptive arm comparison](qwen35-dfm16-arms.md).

## Frozen first-exit probes, December 17

The [25K pilot](../../logs/repairs/qwen35-dfm16/probe25/run.sh) started alongside A. A [30K replication](../../logs/repairs/qwen35-dfm16/probe30/wait.py) waits for the scheduled A sweep and B progress. Both use the same [split](../../logs/repairs/qwen35-dfm16/probe30/prep.py) from the first six million training rows, with 100K fitting and 20K calibration prompts after excluding exact tokenized prompt duplicates within the sample and against the 250K validation prompts. This does not exclude semantic duplicates. The [validation extractor](../../logs/repairs/qwen35-dfm16/probe25/reuse_val.py) reuses the saved per-depth scores. A 97-row check matched full feature extraction and scoring at 25K.

[CPU probes](../../logs/repairs/qwen35-dfm16/probe25/probes.py) replace only the first gate, retaining the native later gates at 0.50. Linear and MLP heads use the first halt representation. Additional variants use first-token logit margin, log probability, entropy, prompt length and native halt probability. These confidence features require the output layers and projection. Calibration targets the native token-weighted depth and actual held-out compute must be checked. Prediction targets are CE improvement to the retrospective best later exit, CE improvement under actual continuation, and change in teacher-forced sequence exact. Report paired uncertainty and treat exploratory comparisons as descriptive.

The [25K results](../../logs/repairs/qwen35-dfm16/probe25/results.csv) cover 250K held-out prompts. Linear exact-gain regression improved teacher-forced sequence exact from 28.5044% to 28.8544% (paired SE 0.0245 points) at 1.980 versus 1.994 token-weighted passes. CE worsened from 0.89640 to 0.90545. No probe improved CE. Replication at 30K remains queued.

The [updated handoff](qwen35-dfm16-arms.md) supersedes the B-progress wait. The 30K replication now follows the A sweep directly, ahead of the hybrid RL arm.

## Online routing alongside B, December 17

The approved B+D configuration supersedes standalone B. The [existing handoff](../../logs/repairs/qwen35-dfm16/sequence_hybrid.py) dispatches B+D after BenchMax GRPO+SFT finishes global 1,000. C remains queued afterward. Only [B](../../logs/repairs/qwen35-dfm16/adaptive-b/training.yaml) enables the detached predictors. B retains its gentle quadratic objective and 10K seed.

[Predictors](../../models/qwen35_utility.py) take the detached last-prompt representation at passes 1, 2 and 3. Each linear head predicts the mean CE reduction on the next pass and the probabilities of rescuing or losing teacher-forced sequence exact. The targets compare adjacent passes. Fit squared error on ten times the CE reduction and binary cross-entropy on the two events, averaged across rows and exits. Synchronize gradients across ranks after accumulation, clip at 1 and step a separate AdamW optimizer at 1e-4. D cannot change B's stopping decisions during training. Save model and optimizer separately every 500 steps under adaptive-b/utility for restart. Both the B checkpoint and matching D file are required for resuming after step 10K.

[Evaluation](../../logs/repairs/qwen35-dfm16/thresholds-b/utility.py) uses 15K, 20K, 25K and 30K outputs. Compare B with predicted CE improvement, rescue probability minus damage probability, and their unweighted sum. Continue while utility exceeds threshold. Calibrate to two and three token-weighted passes on 25K rows and measure realized compute, CE and exact with paired uncertainty on the other 225K. The retrospective best-CE comparator has unconstrained compute. These measurements do not establish generation speed.

[CPU parity](../../logs/repairs/qwen35-dfm16/adaptive-b/shadow-test.log) confirmed identical B loss and parameter gradient hashes with D enabled, unchanged RNG and the same 335 backbone state entries. [Two-process CPU tests](../../logs/repairs/qwen35-dfm16/adaptive-b/dist-test.log) checked gradient synchronization and optimizer restoration. [Preflight](../../logs/repairs/qwen35-dfm16/enable_d.py) confirmed B pending and C unchanged. Eight-GPU execution remains to be verified at dispatch.

### 30K replication, December 17

The [replication](../../logs/repairs/qwen35-dfm16/probe30/results.csv) completed before hybrid RL. Linear exact-gain regression again improved teacher-forced exact, by 0.2408 points. The confidence-based exact-gain probe reached 28.9872% versus 28.6876% native at 1.932 versus 1.961 token-weighted passes. CE worsened from 0.89657 to 0.90489. Confidence features require output projection and the depth proxy excludes this cost.

### B+D dispatch verified, December 17

Supersedes the pending eight-GPU dispatch check above. The running B job
wrote [D training metrics](../../logs/repairs/qwen35-dfm16/adaptive-b/utility/metrics.jsonl)
and predictor checkpoints through 16500, matching B's ephemeral checkpoint.
The logged composite training loss does not measure held-out routing gains.

### Early B+D sweep scheduled, December 17

Supersedes waiting until 30K for the first two checkpoints. The
[20K window](../../logs/repairs/qwen35-dfm16/thresholds-b/window20.py)
requests cooperative suspension after B's usual 20K validation and regular
checkpoint. It pairs the 15K and 20K backbone checkpoints with matching
D predictors, runs the existing 250K-row evaluation on eight GPUs, and
requests restoration of B before CPU reporting. A's separate user hold
remains in place. Check `thresholds-b/window20.json` and `window20.log`
under `logs/repairs/qwen35-dfm16`. Expected early outputs are
`summary20.txt`, `results20.csv` and `utility20.csv`. The 30K sweep reuses
completed per-rank files and fills missing checkpoints. C remains after B.

## Prompt representation ablation on frozen B at 50K, December 19

The earlier pending B+D status is superseded by [the 50K results](qwen35-adaptive-50k.md). The user approved five fresh probes on exactly the same frozen B weights. The [extraction job](../../logs/repairs/qwen35-dfm16/probe50/run.sh) shares the eight GPUs with C for bounded inference, enforcing at least 32 GiB free before launch and an 8 GiB PyTorch allocation cap per worker. No backbone gradients or checkpoint changes. [CPU fitting](../../logs/repairs/qwen35-dfm16/probe50/fit.py) can overlap the validation extraction through [the early launcher](../../logs/repairs/qwen35-dfm16/probe50/early.sh). The first process holding cpu.lock writes the five-epoch model. Inspect [extraction and scoring](../../logs/repairs/qwen35-dfm16/probe50/run.log) and [fit progress](../../logs/repairs/qwen35-dfm16/probe50/fit.log). The temporary bf16 cache uses 527.4 GB across per-user /var/tmp (fit) and /dev/shm (validation) and is released on successful reporting.

The [audit](../../logs/repairs/qwen35-dfm16/probe50/audit.py) verified the B checkpoint metadata digest, token hashes and zero exact prompt or response-offset overlap between the first 100K probe30 examples and validation. This does not rule out semantic duplicates. The [extractor](../../logs/repairs/qwen35-dfm16/probe50/extract.py) gathers only prompt positions from normalized recurrent states at each of the first three decisions. The last vector must exactly equal the original input to D. The 50K sweep provides validation per-pass outcomes, with a scoring cross-check on the first pack per rank.

Train last-token, mean, concatenated last and mean, single learned attention query per exit, and concatenated last, mean and change in the last-token state since the previous pass. The first delta is zero. All use the same zero-initialized linear utility outputs, event biases, adjacent-pass targets, loss, batch ordering, gradient clipping and AdamW settings. Concatenations divide by the square root of the number of blocks. Input dimensionality changes parameter count. Online D has a different training history and serves as a reference. Use the freshly fitted last-token head for paired differences.

The [report](../../logs/repairs/qwen35-dfm16/probe50/report.py) calibrates separately for two and three token-weighted passes on D’s 25K subset using no outcome labels. Primary routing uses predicted rescue minus damage. Secondary routing uses predicted CE decrease. Measure actual token and example depth, exit distribution, exact, CE and paired standard errors on the other 225K. Repeat on 224,256 unique test prompts excluding calibration prompt matches. The [report test](../../logs/repairs/qwen35-dfm16/probe50/test_report.py) replicated D’s exact score using saved predictions. This comparison measures teacher-forced quality at selected depth and does not measure serving latency.

### Frozen B results, December 19

All five probes finished. [Scoring](../../logs/repairs/qwen35-dfm16/probe50/results.csv) reproduced D’s saved predictions and evaluated both routing objectives. At two token-weighted passes, last-token exact was 30.0387%. Adding mean and pass change reached 30.0738% (+0.0351 points, paired SE 0.0117). Learned attention reached 30.0729%. D trained online reached 30.0947%. At three passes, mean alone led at 30.1231% versus 30.0849% last-token (+0.0382 points, SE 0.0159) and fixed three at 30.1040%. The differences versus last-token persisted on unique prompts. The last-token probe had the lowest CE among the five when routing by predicted CE reduction at either budget. These small exploratory gains vary by objective and budget.

The [transition diagnostic](../../logs/repairs/qwen35-dfm16/probe50/transitions.csv) measures ranking only on rows where exact correctness flips. Between passes three and four, 1,031 rows improved and 926 regressed. Among the five fresh heads, the best rescue-versus-damage AUC was 0.539. This limits confidence in the final continue decision. [Weights](../../logs/repairs/qwen35-dfm16/probe50/router.pt) and [utility predictions](../../logs/repairs/qwen35-dfm16/probe50/predictions.npz) are retained for replay.
