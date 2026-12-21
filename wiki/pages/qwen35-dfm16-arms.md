---
type: Plan
title: Qwen3.5 DFM16 experiments and Prelude loop controls
description: Historical Prelude controls, Qwen arm design, retokenization and qualification.
tags: [qwen, prelude, dfm16, looping]
status: draft
last_updated: 2026-12-17
confidence: medium
---
# Qwen3.5 DFM16 experiments and Prelude loop controls

See [Prelude SFT](prelude-dfm15-sft.md) and [Gemma tool-call integrity](dfm16-gemma4-tool-calling.md).

### Decontaminated 50K four-pass branches on Mimir′, 2026-12-08

For this experiment the December 8 schedule supersedes the earlier open warmup-duration question. Both branches start from decontaminated step 50,000, global epoch-1 row cursor 38,101,388, with the original 399 parameter tensors and their AdamW state. The injected branch adds a shared identity-initialized input adapter and diagonal decay parameters with new zero AdamW moments and counters. The two branches process the same next 50,000 updates. The parent epoch cosine LR continues on its original 531,827-update clock. There is no LR restart. Prefix and suffix run once, and the first middle pass always runs in full. Each of three extra middle passes blends its input and result with alpha clipped to [0,1] from (global update − 50,001)/4,999. All three use the same coefficient. The injected branch feeds the saved layer-11 output to its adapter at the beginning of each extra pass before blending. At update 55,000 both branches use the full four passes.

The eight-GPU job on port 2653 uses 16K packs, accumulation two, and checkpointing of eight physical middle blocks. Its SQLite plan runs an initial two-update checkpoint for each arm, followed by the plain continuation and then the injected continuation to global update 100,000. The restarts and separate checkpoints keep the two arms independent. Each arm has native target-loss validation at the endpoint on a common sample of later epoch rows. This is a within-corpus diagnostic. [Branch preparation and trainer changes](../../logs/repairs/prelude-loop-decon-50k/)

### Three-arm 50K–60K comparison on Mimir′

On December 8 the user superseded the 100K endpoints above for the current comparison. All three arms cover updates 50,001–60,000 from the same decontaminated 50K parent. The fixed four-pass arm finishes first, followed by learned gating without injection, then the original injected arm. The injection qualification already completed its first two updates. Its continuation starts from its own 50,002 checkpoint. The same 5K alpha schedule reaches full strength at step 55,000 in each arm.

The learned arm adds three independent tokenwise linear gates with zero initial weights and biases, 12,291 scalars in total. Each extra pass blends its incoming state with its candidate using alpha times twice the sigmoid of the gate applied to the RMS-normalized incoming state. New AdamW state starts at zero and the 399 original tensors retain their optimizer state. A small-width 36-block CPU test checked equality of logits and masked loss against the fixed arm at alpha 0, 0.45 and 1, plus finite gradients on all three gates at positive alpha. Production GPU qualification is the scheduled two-update disk checkpoint and restart. The fixed trainer received a live suspension request for step 60,000. Its already-claimed scheduler row retains the original target until the handoff verifies the regular 60K checkpoint and retires the old launcher. [Controller and qualification code](../../logs/repairs/prelude-gated-50k/)

## The four Qwen arms

Proposed December 9, 2026. Compare initialization and shared depth using the text decoder of Qwen3.5-0.8B-Base. Each arm trains for one epoch of DFM15-decontaminated with causal attention and target-only loss.

| Arm | Initial weights | Decoder execution |
|---|---|---|
| 1 | Released base checkpoint | All 24 layers once |
| 2 | Same checkpoint as arm 1 | Layers 0–7 once, 8–15 four times total, 16–23 once |
| 3 | One saved random initialization | All 24 layers once |
| 4 | Exact saved tensors from arm 3 | Same four-pass middle stack as arm 2 |

The proposed split preserves the three-linear-attention to one-full-attention pattern and doubles decoder-block applications from 24 to 48. Measure actual step time and GPU-hours. [Official architecture](https://huggingface.co/Qwen/Qwen3.5-0.8B-Base/blob/main/config.json)

Use the same Qwen-tokenized packed epoch, row order, target masks, 16K sample limit and 262,144-token global budget for all four arms. The proposed fixed loop runs the first middle pass in full and warms the three extra passes from α=0 to 1 over 5,000 updates. Verify equal initial logits within each pair at α=0 and packed-example isolation for convolution and recurrent state. Compare held-out loss and downstream scores both at epoch end and at matched compute.

Two decisions remain open. The proposed queue position is after fixed-loop Prelude reaches 60K and before the learned-gate and injection continuations. The proposed LR policy tunes one schedule per initialization and shares it within each pair; a single schedule across all four would also control LR in the pretrained-versus-random comparison.

### Qwen native conversion, 2026-12-13

DFM16 quality-revision sampled_dfm16_v6 supersedes DFM15 for the Qwen arms. The Gemma-formatted 10M-row pilot and partial conversion are ineligible for training. The [native converter](../../logs/repairs/qwen35-dfm16/full.py) reads source spans with bounded reads, reconstructs roles, reasoning and tools, and renders the bundled Qwen3.5-0.8B-Base template with its unmodified tokenizer. The DFM15 sampled-epoch command preserves source markers and is unsuitable unchanged. The native run uses 256 workers and 20,000-row shards. Failed shards require repair before publication. Source responses can end mid-answer at 4,097 tokens. Do not invent an end-of-turn label there.

The [CPU audit](../../logs/repairs/qwen35-dfm16/audit.py) round-tripped 3,000 evenly spaced rendered examples per epoch with no equal instruction/response offset pairs at matched positions between epochs. This measures order, not content disjointness. Epochs 1 and 2 have no category_id.npy. Category routing must stay off unless corresponding indices are rebuilt. Full validation and scheduler replacement are still pending.

### Superseding the sampled-row conversion, 2026-12-13

The sampled-row job above was stopped. Its results and ETA are withdrawn. Retokenize the complete retained DFM16 v6 backing once, including the suffix, before resampling three epochs. Preserve the [v6 exclusion and replacement policy](dfm16-v6.md). The inherited registry matches all 38,877 nonempty DFM15 coordinate ranges in data/dfm15-daen/v1/sources.json. Reuse coordinates only, not the DA/EN selection policy.

The DFM12–15 HF chat rebuild pins [tokenize_chat_template.py](../../scripts/tokenize_chat_template.py) as adapter.py in [rebuild_dfm12_hf.py](../../scripts/rebuild_dfm12_hf.py). DFM16 Silo Finnish and LumiOpen use the chat adapter too. The historical HRM parquet path in tokenize_hrm_hf.py does not apply the chat template. The [Qwen adapter smoke](../../logs/repairs/qwen35-dfm16/standard_check.py) passed direct, reasoning, history and tool call cases with the bundled Qwen template. No full-store qualification is implied.

### Full-store launch, 2026-12-13

[Source-index conversion](../../logs/repairs/qwen35-dfm16/store.py) started with 256 workers and the recent DFM chat adapter. It preserves source files and subdivides at 20,000 rows or approximately 8M input tokens, whichever comes first. These are new limits. The inherited manifest contains 38,875 source index sets and two math remapping tables, yielding 85,606 shards. [Addition reconstruction](../../logs/repairs/qwen35-dfm16/additions.py) verified another 8,606 parts against the five append stages ending at original offset 296,679,337,414. The suffix was processed separately from the original edit ledger and admitted replacements. All 7,885 required suffix rows per epoch matched.

The scratch backing is **not training-ready**. It applies the physical v6 cuts. The [eligibility cross-check](../../logs/repairs/qwen35-dfm16/v6check.py) separately verifies the strict DaLA, quality and pair rules. Preserve those index-only exclusions, rotation, edit overrides and exact source weights when resampling. A successful shard receipt alone does not clear its exceptions or authorize training.

### Ten Qwen arms and qualification, 2026-12-13

The December 13 request supersedes the four-arm design and the earlier proposed full training duration. Prepare three complete v6 epochs. Each [scheduled pilot](../../logs/scheduler/qwen35-08b-dfm16-v6-ten-10k/plan.tsv) runs 10,000 updates with 262,144 input capacity, 16,384 per rank and two accumulation batches on eight GPUs. Each initialization runs plain, fixed, gated, injected, combined in order, pretrained first. Shared blocks 8 through 15 run four times total, giving 48 block applications. The three extra passes use a common linear alpha ramp over steps 1–5,000. The December 13 common LR schedule was superseded on December 14 for the five pending random arms. All arms warm up linearly over 1,000 updates. Pretrained retains cosine decay from 2e-5 to 2e-6. The later December 14 instruction supersedes cosine decay for arms 6–10. Random holds 2e-4 through step 10,000 with lr_min_ratio=1.0. The trainer LR function was verified at every step for all ten configs. Automatic scaling is disabled. Compare loop variants within each initialization. Cross-initialization performance also reflects the different LR. The native validation slice is a later part of the same corpus. It is not an independent benchmark.

[CPU reference tests](../../logs/repairs/qwen35-dfm16/cpu_all.py) ran the full decoder on short examples for all ten arms, using PyTorch reference kernels. They checked identical decoder hashes within each initialization, equality to the plain arm at zero alpha, packed isolation and finite backward gradients. One random backbone saved from seed 160016 is loaded strictly into all five random arms. The local FLA dependencies use isolated Triton 3.7.1 on B200. [GPU tests](../../logs/repairs/qwen35-dfm16/gpu_all.py) use disposable optimizer updates and loaded training weights. Test step labels 1, 2500 and 5000 select schedule points, not the number of completed updates.

[Eligibility](../../logs/repairs/qwen35-dfm16/eligibility.py) counts 462,319,316 distinct approved span tuples across the verified three epochs. [Assembly](../../logs/repairs/qwen35-dfm16/assemble_store.py) maps source identities to Qwen rows, with complete original responses in place of historical 4,097-token cuts. [Resampling](../../logs/repairs/qwen35-dfm16/resample.py) uses the per-epoch multiplicities and new seeded permutations. Overlength rows are counted before exclusion. Source exceptions, including malformed calls, are separate from physical cuts. Inspect the active repair ledger and verify zero missing approved identities before handoff.

### DFM qualification results, December 13

[Thirty GPU measurements](../../logs/repairs/qwen35-dfm16/gpu-qualified.json) cover every initialization and loop mode. Each disposable run used two 16,384-token capacity microbatches on each of eight B200s per optimizer update. The identical short fixture was drawn from 7,252 approved source records. Initial losses matched exactly within each initialization. Peak allocated memory ranged from 38.98 to 38.99 GiB for plain and 71.34 to 71.75 GiB for the looped variants. The third updates took 0.51–0.52 s for plain and 0.87–1.02 s for looped arms. These single repeated-batch timings exclude initialization and are unsuitable for comparing model quality or predicting steady production throughput precisely. The initial plain update took 271 seconds including compilation.

Prelude suspended at step 261,520, generation 17. All eight GPUs were restored and the trainer advanced to 261,522. The [live comparison](../../logs/repairs/qwen35-dfm16/comparison.md) is reserved for production metrics. It excludes qualification updates.

### Pre-handoff index verification, December 13

After resampling, [qualification](../../logs/repairs/qwen35-dfm16/qualify.py) runs [epoch replay](../../logs/repairs/qwen35-dfm16/verify_epochs8.py) before authorizing a Prelude stop. It requires empty missing-source and missing-translation inventories, checks the policy receipt and weight hashes, applies the repair offsets, replays seeds 16000–16002 with the 16,384-input-token limit and compares every saved offset and length in all three epochs. It also checks the validation slice against the epoch-zero tail. This catches serialization and ordering errors. It shares the approved counts with resampling, so the separate source-policy audit remains necessary. A synthetic three-epoch test passed and a deliberately altered index failed. Require the real epoch-replay.json receipt before claiming full verification.

The December 13 [coverage scan](../../logs/repairs/qwen35-dfm16/coverage.log) found zero missing identities among 462,319,316 approved keys. Of 770,208,897 source rows, 748,477,777 survived physical cuts and 462,311,431 matched eligible keys. The suffix supplied the other 7,885. This establishes source availability only. Rendering, index replay and trainer checks remain separate gates.

The original epoch-zero tail alone is insufficient for validation because source weights permit repeat draws. [Validation selection](../../logs/repairs/qwen35-dfm16/validation_slice.py) now removes every tail identity that also occurs within the longest sequential prefix fitting 10,000 × 262,144 tokens. This bound uses the unshuffled prefix consumption of multipack_sampler.py and requires reconsideration if the packer or budget changes. It leaves all three training indices intact. It prevents shared span identities, not duplicate text at different source coordinates. The validation-split.json receipt records the retained size.

Each arm writes the four-batch step-10,000 validation aggregate to a separate validation.jsonl next to metrics.jsonl. The comparison reads training metrics only. Exact accuracy counts sequences where every supervised target token was predicted correctly under teacher forcing. Unsupervised sequences are excluded.

The [Nemotron terminal check](../../logs/repairs/qwen35-dfm16/check_terminal.log) distinguishes the original 29 source ranges with zero eligible spans from the 29 replacement ranges ending in :native with 1,811,516 eligible spans. The large exception count in the earlier ranges did not add any approved failures. A disposable conversion of the first 20 records in each replacement range yielded 578 successes and two incomplete targets. Eligibility reconciliation still applies to every replacement record.

### Completed conversion and repair reconciliation, December 13

All 85,606 inherited shards and 10,811 shards from the 8,606 addition parts completed. The assembled backing including suffix and repairs contains 290,096,308,537 Qwen tokens. The 240,853 distinct unresolved approved identities matched the repaired identity sequence exactly, each with a previously empty translation. The final missing inventory is empty. The backing also contains unsampled records and must be used only with the approved epoch indices.

The [revision 8 target audit](../../logs/repairs/qwen35-dfm16/audit_final8.log) and [wrapper comparison](../../logs/repairs/qwen35-dfm16/diff_wrappers.log) found 17,817 normalized matches, 96,597 empty thinking wrappers, 5,258 thinking-opener shifts, 211 converted channel wrappers, 175 whitespace differences and 120,795 tool targets. Of 49 apparent tool-name differences, 48 arise from literal braces in route names and one compound directions string became six calls. All 21,596 AgentGym environment_step command values matched the original strings. The 114 targets with raw argument bodies remain a data quality caveat. Structural checks cannot demonstrate semantic fidelity of all tool arguments.

All three [resampled epochs](../../logs/repairs/qwen35-dfm16/dataset-verified.json) passed full index replay and trainer label checks on December 13. In order, retained rows were 367,564,177 / 367,564,100 / 367,563,972 and overlength draws were 2,707 / 2,704 / 2,717. The validation tail retained 65,031 identities after removing 505 occurrences overlapping the conservative training prefix of 6,048,705 rows. The [handoff](../../logs/repairs/qwen35-dfm16/handoff-ten.log) armed step 263,500 after qualification.

Prelude [stopped](../../logs/repairs/qwen35-dfm16/prelude-stopped.json) on December 13 at step 263,500. Both ephemeral_step_263500 and step_263500 passed the distributed checkpoint completeness check with global row cursor 200,813,757. The ten-arm SQLite scheduler launched pretrained plain on all eight GPUs and the [production report](../../logs/repairs/qwen35-dfm16/comparison.md) received live training metrics. W&B is offline. The live report also appears in /tmp/table-qwen-arms.md.

### Production verification, December 14

[Completion checks](../../logs/repairs/qwen35-dfm16/check_finished.py) verify final distributed checkpoints, all 10,000 step metrics, validation and matching input-token counts and row cursors across completed arms. Pretrained plain passed at global row cursor 6,011,199. Its final 500 updates averaged 0.8940 training loss and 27.01% exact accuracy at 618,009 input tokens/s. Peak allocated memory was 39.07 GiB. Four validation batches gave 0.8445 loss and 25.74% exact accuracy. The scheduler advanced to pretrained fixed, which matched the first plain update's loss and exact accuracy at alpha zero.

Pretrained fixed completed 10,000 updates with identical per-step token counts and the same final row cursor as plain. Alpha reached one at 5,000. Final-window loss was 0.8880, exact accuracy 27.07%, throughput 344,789 input tokens/s and peak allocation 71.45 GiB. Validation gave 0.8392 loss and 25.38% exact accuracy. The smaller validation loss and lower validation exact accuracy give mixed evidence on this four-batch slice. Pretrained gated started with matching first-step loss and exact accuracy.

Pretrained gated passed the same 10K checks. The [branch parameter check](../../logs/repairs/qwen35-dfm16/check_branch.py) read just the additional weights on CPU. The three gate weight norms reached 0.3695, 0.3627 and 0.3553 from zero by step 10,000. Final-window training loss was 0.8876, exact accuracy 27.06%, throughput 343,252 input tokens/s and peak allocation 71.73 GiB. Validation gave 0.8389 loss and 25.74% exact accuracy. The scheduler advanced to pretrained injection.

### Pretrained 50K comparison after arm 10, December 14

The later December 14 instruction supersedes the proposed launch after arm 5. The [switch controller](../../logs/repairs/qwen35-dfm16/switch50.py) selects the variant after arm 5 and waits for all ten pilots to finish before launching either 50K run. The [pair builder](../../logs/repairs/qwen35-dfm16/pair50.py) requires all five pretrained pilots complete. Among arms 2–5 the primary criterion is lowest validation loss at 10K, with validation exact accuracy, final-window training loss, exact accuracy and speed as tie breakers. Report all metrics. A four-batch slice provides limited evidence.

The separate SQLite plan runs plain first and the selected loop second, both from the original pretrained snapshot. Each gets 50,000 updates with 5,000 linear warmup updates to 2e-5 then constant LR. The loop retains its 5K alpha ramp. Every candidate schedule and both data loaders passed [CPU checks](../../logs/repairs/qwen35-dfm16/test50.log). The [50K validation filter](../../logs/repairs/qwen35-dfm16/validation50.py) retained 63,285 tail draws after excluding response offsets within the first 30,241,784 training rows. Both arms validate every 10K on corresponding batches. The random pilots run before the pair with their own stable 2e-4 schedule.

Pretrained injection completed all 10K steps at the same row cursor and per-step token counts as plain. Final-window loss was 0.8795, exact accuracy 27.26%, throughput 343,800 input tokens/s and peak allocation 71.68 GiB. Four validation batches gave 0.8311 loss and 26.01% exact accuracy. All three injection tensors changed between 5K and 10K. Pretrained combined then started under the same scheduler.

### Host replacement and branch diagnostics, December 14

The old DFM host stopped logging combined at 4,465. On the replacement, [recovery](../../logs/repairs/qwen35-dfm16/recover14.py) used a local copy of the scheduler backup, preserved the four completed arms, restored the combined arm from complete ephemeral step 4,000 and archived its previous log. The fresh scheduler resumed with matching input counts and schedule. The report and post-ten controller were restarted.

A [CPU diagnostic](../../logs/repairs/qwen35-dfm16/probe_scale.py) froze each 10K backbone and scaled the learned branch displacement from initialization. On 32 short validation rows (3,963 targets), the learned 1× setting minimized loss among 0, 0.5, 1, 1.5 and 2× for both standalone branches. Mean gated multipliers were 0.134, 0.121 and 0.132. Bypassing the three extra passes increased loss from 1.1002 to 1.1430. This test measures coadaptation on a small sample, not the best training schedule.

### Prelude v3 evaluation between pilots 5 and 6, December 14

This updates the earlier uninterrupted pilot order. The [evaluation handoff](../../logs/repairs/prelude-v3-safe-55-25-20/handoff.py) requests a soft scheduler stop after combined, then starts the [external evaluation plan](../../logs/scheduler/external-prelude-9b-sft-v3-s2-merge-trio-safe-55-25-20-dfm-full/plan.tsv) on eight GPUs. The random queue resumes once all 1,045 GPU evaluation jobs are terminal and the GPUs are free. The 50K comparison remains after all ten pilots.

The requested openeurollm/prelude-9b-sft-v3 branch s2-merge-trio-safe-55-25-20 resolved to revision 5a3f8c694af45b6d296d42fcb3a218a7d93d8a62. All eight snapshot files passed hash checks. The plan mirrors the 441-metric Prelude v2 protocol with the new template, thinking disabled, Hermes tool calls and 16,384-token capacity. The combined trainer was offloaded at 4,620. One test server returned 4 for 2 + 2 and a structured get_weather call with Copenhagen. The server exited, all eight ranks restored and the trainer advanced past 4,634. See the [smoke log](../../logs/repairs/prelude-v3-safe-55-25-20/window.log).

The subsequent December 14 request for immediate evaluation supersedes the after-arm-5 handoff. The previous controller was stopped and its scheduler stop request removed. [Full evaluation window](../../logs/repairs/prelude-v3-safe-55-25-20/full_window.py) suspended the combined pilot at 5,050, generation 2, saved a disk checkpoint and offloaded all eight CUDA ranks to host memory. The receipt recorded zero owned MiB left on GPUs. [Evaluation dispatch](../../logs/repairs/prelude-v3-safe-55-25-20/eval_now.py) starts the persistent SQLite runner and waits for GPU work to finish and GPU memory to clear before in-place restore. The random pilots remain after combined.

The initial full runner failed before inference because the long plan-specific TMPDIR exceeded ZeroMQ's 107-byte Unix socket limit. Use a short local directory such as `/var/tmp/pv3-$UID` with a separate clients subdirectory. With the evaluation runner stopped, [requeue](../../logs/repairs/prelude-v3-safe-55-25-20/requeue.py) backed up the database, verified no inference successes, revalidated the graph and restored all 2,202 rows to pending. [Replacement controller](../../logs/repairs/prelude-v3-safe-55-25-20/continue_window.py) reused the existing generation 2 suspension and original hold ownership. This recovery is specific to the zero-success case.

### Combined pilot at 5K, December 14

The [CPU projection probe](../../logs/repairs/qwen35-dfm16/probe_fit.py) used 32 validation examples (10,350 input tokens). Projecting the carry and injected components separately onto their inputs gave approximately 0.364 times the current state plus 0.965 times the original prefix, with relative L2 reconstruction error 9.4–9.9% across passes. Mean channel coefficients were 0.367 decay and 0.9983 input scale before accounting for the learned matrix. The [scale probe](../../logs/repairs/qwen35-dfm16/probe_scale.py) measured loss 1.1528 at learned settings versus 1.2205 resetting gates or 1.2345 resetting injection, with all other parameters held fixed. This is a local sensitivity check on 3,963 targets.

The [single-parameter CPU probe](../../logs/repairs/qwen35-dfm16/probe_individual.py) independently multiplied each displacement from initialization while holding the other 5K parameters fixed. Against 1.152817 baseline, 5× A_log gave 1.153243, 5× dt_bias gave 1.152614, and 5× W gave 1.734685. Resetting W alone gave 1.234703. See [measurements](../../logs/repairs/qwen35-dfm16/individual5.log). This does not simulate training at a higher LR. The small dt_bias effect needs replication.

### Prelude v3 handoff completed on December 14

All 1,045 inference jobs finished successfully and the 441 primary results merged. The scheduler restored generation 2 in place from step 5,050. New training records at 5,085 and 5,091 verified continued optimization. The [comparison table](../../logs/repairs/prelude-v3-safe-55-25-20/table-decontaminated.md) uses the historical 439 metrics excluding BFCL v2 and generative talemaader. The [table script](../../logs/repairs/prelude-v3-safe-55-25-20/table.py) preserves the 20 previously saved rows and computes both the 250K and v3 rows. The [matched comparison](../../logs/repairs/prelude-v3-safe-55-25-20/compare.py) found 302 wins, 136 losses and one tie for decontaminated 250K versus OpenEuroLLM v3 safe 55/25/20.

### Pretrained pilot selection, December 14

All five pretrained pilots ended at 10,000 updates with matching input counts and cursor 6,011,199. Combined achieved the lowest validation loss (0.8306 vs 0.8311 for injection alone), while injection led on validation exact accuracy (26.01% vs 25.83%). The [recorded selection](../../logs/repairs/qwen35-dfm16/pair50/selection.json) used validation loss as its first criterion. The small gap does not establish a reliable advantage.

The 50K preflight rejected the recovery reference inherited from the interrupted combined pilot. The [builder](../../logs/repairs/qwen35-dfm16/pair50.py) now clears both resume fields for fresh comparisons and preserves the pilot configs. All four candidate pair checks passed. The separate two-row scheduler plan queues fresh pretrained plain then combined after all ten pilots, with 5,000 warmup updates to 2e-5 then constant LR. Combined also warms up its extra passes over 5,000 steps.

### Arms 11 and 12, December 14

This supersedes the two-row 50K order. The [50K plan](../../logs/scheduler/qwen35-08b-dfm16-v6-pair-50k/plan.tsv) retains its historical directory name. Its four fresh runs follow the ten 10K pilots in this order.

1. Pretrained plain baseline.
2. Arm 11, pretrained cross_gated.
3. Pretrained combined, selected by pilot validation loss.
4. Arm 12, cross_gated from the original random backbone.

All warm up for 5,000 updates then maintain 2e-5 for pretrained or 2e-4 for random through 50,000. The cross-attention parameters use the backbone LR for comparability. In [QwenModel](../../models/qwen35.py), passes 2–4 each have their own residual gate and causal cross-attention module. Each module reads the original layer 7 output for keys and values and RMS-normalizes its current state for queries. Eight query heads and two KV heads use width 128. Each zero-initialized output projection starts its pass at the gated-only behavior. No diagonal injection is used. The existing per-pass residual gate follows the shared block stack. Shared packed offsets isolate examples.

[CPU tests](../../logs/repairs/qwen35-dfm16/cpu_cross.py) passed for both initializations, including packed isolation and causal perturbation after moving the output weights, alpha zero equivalence, and nonzero query/key/value gradients after the first projection update. The [controller](../../logs/repairs/qwen35-dfm16/switch50cross.py) waits for all ten pilots and free GPUs, then runs [disposable GPU checks](../../logs/repairs/qwen35-dfm16/gpu_cross.py) before dispatching the four rows. GPU qualification is pending.

### Matched pilots before promotion, December 14

This supersedes unconditional inclusion of arms 11 and 12 in the 50K queue. After the original ten pilots and GPU qualification, the [two new pilots](../../logs/scheduler/qwen35-08b-dfm16-v6-cross-10k/plan.tsv) run for 10K, pretrained then random. [Pilot preparation](../../logs/repairs/qwen35-dfm16/cross10.py) compared both complete configs to their respective gated controls, allowing only model mode and run-specific identities to change. LR warms up over 1,000 updates to 2e-5 with cosine decay for pretrained or 2e-4 constant for random. Loop warmup remains 5K.

The [replacement controller](../../logs/repairs/qwen35-dfm16/switch12.py) verifies both tests and all 12 pilots before [selection](../../logs/repairs/qwen35-dfm16/promote.py). The operational interpretation of doing well is lower validation loss than plain, within 1% of the best existing loop by validation loss, and validation exact accuracy at most 0.5 percentage points below that loop. Each initialization is considered independently. All four possible schedules passed graph, job and artifact isolation checks. The 50K order is plain, qualifying pretrained cross-attention, combined, qualifying random cross-attention. The selection script copies the archived candidate plan to local temporary storage for SQLite inspection.

### Final 50K selection rule, December 14

The latest request supersedes conditional promotion of both cross-attention arms and the guaranteed combined slot. Run all twelve 10K pilots first. The [selector](../../logs/repairs/qwen35-dfm16/promote.py) then publishes exactly two fresh 50K jobs, pretrained plain followed by the best pretrained loop among arms 2, 3, 4, 5 and 11. Rank by ascending validation loss, then descending validation exact accuracy, lower final-window training loss, higher training exact accuracy and higher throughput. The combined job in the pending plan is provisional until the twelve pilots finish. The controller must regenerate the plan and write the final selection receipt before dispatch. All five possible schedules and the validation accuracy tiebreak passed preflight. Arm 12 remains a 10K pilot only.

### Completed pilots, December 15

The [12-arm verification](../../logs/repairs/qwen35-dfm16/finish12.py) confirmed all 12 scheduler rows, CPU and GPU qualification receipts, 10,000 updates per arm, matching input counts and final row cursor 6,011,199. Both cross-attention arms passed the disposable eight-GPU checks at zero, intermediate and full loop strength. The [pilot results](../../logs/repairs/qwen35-dfm16/pilots-final.md) include all metrics. The [final selection](../../logs/repairs/qwen35-dfm16/pair50/cross-selection.json) chose arm 5, combined gating and diagonal injection, with validation loss 0.8306 vs 0.8358 for pretrained cross-attention. Arm 12 led random validation exact accuracy at 16.00%, while injection alone had the lowest random validation loss, 1.4769. The fresh 50K plain run began at 07:20 CET.

### Larger validation pool feasibility, December 15

The [250K feasibility scan](../../logs/repairs/qwen35-dfm16/check250.py) used 250,000 updates × 262,144 tokens as a conservative training budget. It excluded response offsets appearing in the first 151,161,412 epoch-zero rows from the final 524,288 candidates. The remaining 457,814 draws featured 457,738 distinct offsets. Taking the first 250,000 distinct eligible offsets would yield 104,320,334 shifted inputs and 44,480,217 supervised tokens. This checks repeated source rows only. Identical texts stored at distinct offsets can still recur. The scan does not change validation or reserve those rows against later full-epoch training.

The [one-million-row scan](../../logs/repairs/qwen35-dfm16/check1m.py) used the same conservative prefix. Of the last 1.5 million draws, 1,309,240 distinct response offsets remained eligible. The first million eligible distinct rows contained 417,676,094 shifted input tokens and 177,452,824 supervised tokens. This is a feasibility measurement only.

### Matched 250K validation, December 15

The [250,000-row report](../../logs/repairs/qwen35-dfm16/val250/results.md) supersedes the four-batch accuracy ranking for the twelve 10K pilots. [Preparation](../../logs/repairs/qwen35-dfm16/make250.py) materialized the previously described distinct offsets from the epoch-zero tail. [Scoring](../../logs/repairs/qwen35-dfm16/val250/eval.py) loaded each endpoint strictly in BF16 and used the native packed causal input and target masks, 6,677 packs with 44,480,217 supervised tokens. A first-batch comparison checked the loss, token hits and exact counts against the trainer head. [Aggregation](../../logs/repairs/qwen35-dfm16/val250/report.py) checks for exactly one result per row per checkpoint. Exact accuracy is teacher-forced full target correctness. Paired intervals reflect row sampling only and do not account for correlated data or different training seeds.

Arm 5 leads pretrained on loss and exact accuracy. Its exact advantage over arm 4 was 0.0336 ± 0.0538 pp (paired 95% normal interval), versus 0.1672 ± 0.0631 pp over arm 11. Arm 9 led random runs on loss, while arm 12 led on exact accuracy. This was a separate evaluation during a CUDA suspension of the 50K baseline at step 6,211. The ongoing training validation configuration was unchanged.

### Depth sweeps for the 50K runs, December 15

Use the same 250K rows at 10K, 20K, 30K, 40K and 50K for arms 1 and 5. Each exit retains the complete prefix and suffix. [Arm 1](../../logs/repairs/qwen35-dfm16/depth40/eval.py) repeats layers 8–15 without training for repetition. [Arm 5](../../logs/repairs/qwen35-dfm16/depth40combined/eval.py) shortens the native loop while preserving injection and the corresponding learned gates, with alpha 1. Four passes use the full native forward. Compare depths within a checkpoint before drawing conclusions about early exit.

[Arm 1 at 40K](../../logs/repairs/qwen35-dfm16/depth40/results.md) scored 0.897628, 0.991316, 1.206179 and 1.553065 loss at one through four passes. Its separate 10K result of 0.905808 is from the stable-LR run. The cosine pilot at 10K scored 0.85244. The [matrix builder](../../logs/repairs/qwen35-dfm16/depthmatrix.py) combines both dedicated 40K sweeps and the [post-training sweeps](../../logs/repairs/qwen35-dfm16/depthafter.sh), reusing each native 10K score.

### Mimir2 portability assessment, December 15

The sibling Mimir package at /work/dfm/Mimir implements hierarchical and single-stream looped paths in src/mimir/model/mimir2.py. Its hierarchical invocation gates act on incoming injections. Arm 5 instead gates a completed core update, and only on extra passes. The [Sandwich variant](model-architecture/sandwich-looped-model.md) injects the prelude before the first pass too. Preserving these distinctions requires separate choices for state routing, pre-core injection, post-core writeback, first-pass behavior and normalization. This is a feasibility assessment. Native looped export and serving remain guarded in the sibling package.

[GLM-5.4](https://z.ai/blog/glm-5.4?lang=en) describes per-iteration token gates including the first pass. Its sparse index reuse and mixed global/local KV semantics require attention changes beyond a recurrence schedule. Arm 5's gate parameterization is an experimental choice.

The December 15 evening schedule supersedes the post-training batch above. [Boundary orchestration](../../logs/repairs/qwen35-dfm16/boundaries.py) uses the [paired sweep generator](../../logs/repairs/qwen35-dfm16/byboundary.py) and the original arm 1 one-pass 10K and four 40K scores. Both arms are evaluated for 10K and 20K at the step 20,286 suspension, both at 30K, arm 5 at 40K and both after 50K. Each sweep reads the corresponding exact regular checkpoints even when the trainer suspends a few steps later. The previous end-only and standalone 40K watchers were retired.

### Learned sequence-level halting proposal, December 15 (unscheduled)

Keep arm 5’s residual gates and injection. Add three scalar halting predictors on the last prompt state after passes 1–3. With conditional stop probabilities pᵢ and p₄ = 1, use qᵢ = pᵢ ∏ⱼ₍ⱼ<ᵢ₎ (1 − pⱼ). Compute the shared suffix and target-only loss Lᵢ at each exit. For each sequence optimize L₄ + β Σᵢ qᵢ Lᵢ + λ Σᵢ qᵢ(i − 1), with a small unconditional auxiliary term for intermediate exits to avoid starving them. β, λ and auxiliary coefficients remain open. The proposal warms up alpha through 5K, introduces intermediate losses through 10K, then trains the predictors and ramps the penalty through 20K before joint training to 50K. Route from prompt information alone and keep a fixed depth per sequence for consistent attention caches and recurrent states. The depth sweeps measure fixed depths and cannot demonstrate learned routing speedups.

#### Matched continuation option and oracle labels (December 15, unscheduled)

Branch from the regular step 10,000 checkpoint of `qwen35-08b-v6-pretrained-combined-50k`, with 329 model and 999 optimizer entries in DCP and row cursor 6,011,199. Keep the original continuation as control. Restore existing weights and optimizer slots by name, initialize only the three new predictors and their optimizer state, and verify identical initial four-pass logits and next batch before launch. Maintain LR 2e-5, alpha 1 and identical data order. Ramp ε(L₁ + L₂ + L₃)/3 from 10–15K, introduce learned halting and ramp the compute penalty during 15–20K, then train jointly through 50K. Three average passes is an exploratory target. Track both prompt counts and input-token-weighted compute. No branch has been scheduled.

Alternatively run every exit during training and select the minimum of mean target NLL per response plus c times the number of extra passes. This gives an oracle label because reference answers are unavailable at inference. Train a prompt-only predictor against detached labels or a soft distribution over negative penalized losses. Preserve L₄ and unconditional exit supervision to avoid starving losing exits. At inference choose depth before generating and retain that depth for the entire sequence. Evaluate learned routing against the oracle and fixed-depth baselines, including actual latency. [Offline analysis](../../logs/repairs/qwen35-dfm16/oracle.py) reports penalty, token-weighted NLL excluding penalty, mean passes per row, mean passes weighted by shifted input length, and exit percentages. Exact ties favour the deeper exit. At 20K the unpenalized oracle improves loss from 0.883099 to 0.882671, leaving little headroom on accuracy of next-token distributions alone.

#### Adaptive continuation scheduled, December 15 evening

This supersedes the unscheduled status above for the combined oracle and expected-loss variant. The [adaptive handoff](../../logs/repairs/qwen35-dfm16/adaptive/handoff.sh) follows the paired 50K sweep and precedes all DFM15-decontaminated Sandwich jobs. [Plan](../../logs/repairs/qwen35-dfm16/adaptive_plan.py) uses the original Qwen trainer, 8 GPUs, identical training stream, stable 2e-5, alpha 1, step 10,001 through 50,000. [Conversion](../../logs/repairs/qwen35-dfm16/adaptive/convert.py) restores all original weights and AdamW slots, adding three prompt-only linear predictors (zero weights, bias −2, fresh optimizer state). The source is the combined 50K run at 10K, not the cosine pilot.

[AdaptiveHead](../../models/qwen35_adaptive.py) uses per-response mean CE for exit labels, cost 0.02 per extra pass, and supervised-token weighting across responses. Ramp auxiliary mean CE weight to 0.15 over 10–15K. Over 15–20K ramp expected penalized CE weight to 0.2 and detached oracle-label NLL weight to 0.05. Full-depth CE always has weight 1. Conditional stop threshold 0.5. Route decisions use the last prompt token at each depth. All four suffixes are computed for supervision, so logged routed metrics simulate sequence exits and are not measurements of actual inference speed. Standard validation runs every 10K. [CPU](../../logs/repairs/qwen35-dfm16/adaptive/cpu.log) and [disposable GPU](../../logs/repairs/qwen35-dfm16/adaptive/window.log) tests passed, including first-batch full-depth loss 0.84595734 versus 0.84595740 on the control. GPU tests advanced three updates on the same pair of microbatches at synthetic schedule positions.

### Completed controls and adaptive handoff, December 16

[Verification](../../logs/repairs/qwen35-dfm16/checkpair.py) confirmed both 50K runs finished with 30,053,863 draws each, matching input counts at every update. All 40 [depth results](../../logs/repairs/qwen35-dfm16/depthmatrix.md) cover the same 250,000 rows. At 50K the plain model reached 0.893840 loss and 29.829% teacher-forced exact at one pass, while combined reached 0.868894 and 30.244% at four. Three-pass combined loss deteriorated from 0.943622 at 10K to 1.062458 at 50K. The [oracle](../../logs/repairs/qwen35-dfm16/oracle.txt) with cost 0.02 got 0.868891 loss at 3.528 passes per row or 3.819 weighted by input length. These are retrospective reference-based choices.

The adaptive scheduler started after the final sweep at 01:38 CET. Its first production update reproduced control loss 0.8459573984. The first 32 steps matched the control input token counts. The current [17-job GQA Sandwich handoff](../../logs/training/s24-gqa-dfm15-decontaminated-50k/handoff.sh) supersedes the earlier 15-job queue and retains adaptive precedence.

### Residual gate measurements, December 16

The [CPU probe](../../logs/repairs/qwen35-dfm16/gate_stats.py) measures g = 2 sigmoid(logit) before alpha on 7,985 token positions in the same 24 randomly selected held-out rows (seed 42, BF16 weights converted to FP32, CPU reference kernels). [Output](../../logs/repairs/qwen35-dfm16/gate_stats.log) gives mode, step, pass, mean, standard deviation, 5th and 95th percentiles and fraction above one. Mean g for passes 2–4 was 0.692/0.417/0.335 at 5K and 1.222/0.906/0.667 at 50K for the combined control. At 50K, 84.3% of pass 2 positions extrapolated beyond the candidate. The adaptive 20,335 checkpoint gave 0.729/0.634/0.203. These are sample estimates from full-depth execution. Gate values alone do not measure residual norms or exit probabilities.

### Adaptive resume after BenchMax, December 17

The user directed continuation after [Run A and its final production evaluation](mimir-benchmax.md#final-comparison-and-qwen-handoff-december-17). At 04:26 CET the [handoff](../../logs/analysis/mimir-benchmax-a-v1/normal/finish1000.log) released the manual hold at 20,335 after verifying the offload identity and GPU drain. The same scheduler and supervisor restored generation 1 in place. All eight ranks acknowledged restoration and [training metrics](../../logs/repairs/qwen35-dfm16/adaptive/metrics.jsonl) advanced consecutively through 20,349. The prior manual-pause receipt is historical.

### Adaptive routing at 24,599, December 17

Across updates 23,600–24,599, input token counts matched the plain and combined controls on all 1,000 updates. Mean training loss was 0.93771 plain, 0.91670 combined, 0.92016 adaptive at full depth and 0.93390 routed. Routed teacher-forced exact was 26.95%, versus 27.23% plain and 27.57% combined. [Adaptive metrics](../../logs/repairs/qwen35-dfm16/adaptive/metrics.jsonl) show 1.622 selected passes and 61.87% oracle agreement. Selected depth is a routing diagnostic. Training still computes four passes. The [four-batch validation](../../logs/repairs/qwen35-dfm16/adaptive/validation.jsonl) at 20,000 had routed loss 0.87114 and exact 25.22%. Check on the larger matched depth sweep before drawing a quality conclusion.

### Adaptive threshold sweep, December 17

Use only 5K checkpoint boundaries. The [evaluation](../../logs/repairs/qwen35-dfm16/thresholds/eval.py) saved predictions as token hit counts, CE sums and conditional exit probabilities for all four depths per row at 10K, 15K, 20K and 25K. All eight shards per checkpoint cover the same 250,000 held-out rows and 44,480,217 supervised tokens. Input hash and batch alignment passed. All exits were computed offline, so pass counts are proxies for compute. Training continued with temporary slowdown during evaluation.

[Threshold results](../../logs/repairs/qwen35-dfm16/thresholds/results.csv) cover 0.30 through 0.99. Routing supervision ramps from 15K to 20K. At 10K and 15K all tested thresholds used four passes. At 0.50, 20K to 25K mean passes fell from 1.655 to 1.600 and teacher-forced exact rose from 28.060% to 28.504%. [Routing diagnostics](../../logs/repairs/qwen35-dfm16/thresholds/learning.csv) show agreement with the cost-aware oracle rose from 61.26% to 62.40%, while always predicting first exit rose from 58.26% to 59.50%.

[Cross-checkpoint replay](../../logs/repairs/qwen35-dfm16/thresholds/replay.csv) applies both checkpoints' recorded exit decisions to the same per-depth outputs. On 25K outputs the 25K decisions gained 0.002 points over 20K decisions at threshold 0.50, 0.0744 at two average passes, and 0.0088 at three. On 20K outputs the two-pass gain was 0.008. This measures the evolving routing policy including the backbone's prompt representations. [Budget calibration](../../logs/repairs/qwen35-dfm16/thresholds/budget.csv) uses the same held-out inputs to match average depth or token-weighted depth. At 25K, fixed three passes beat the three-average-pass router on loss and exact accuracy. Recheck at 30K and subsequent 5K boundaries before claiming a trend. A zero-cost arm would still learn via expected CE and detached minimum-CE exit labels. Its oracle is retrospective and sees the answer.

### Matched cost experiment, December 17

The approved 30K pause supersedes the earlier intention to continue Adaptive A to 50K for now. Its [pause controller](../../logs/repairs/qwen35-dfm16/adaptive/pause30.py) requested 30K in the live queue and holds the trainer for resumable offload. Leave the user hold intact. The [handoff](../../logs/repairs/qwen35-dfm16/sequence.py) waits for the offload receipt and GPU release, runs the 30K sweep, then schedules B and C in order on all eight GPUs. Each arm gets its own SQLite plan and a sweep at completion over retained 15K, 20K, 25K and 30K checkpoints. The 10K seed is shared. Check [sequence status](../../logs/repairs/qwen35-dfm16/sequence.json) and each trainer's metrics for actual progress.

[Plans](../../logs/repairs/qwen35-dfm16/bc_plan.py) preserve A's converted 10K seed, 50K learning-rate schedule and routing ramp. B charges 0.0005 times squared extra depth, giving [0, 0.0005, 0.002, 0.0045]. C charges zero. Both passed CPU seed parity, packed-sequence isolation and gradient checks, and scheduler preflight. The [objective](../../models/qwen35_adaptive.py) defaults to linear cost for A. Compare routed CE and teacher-forced exact against fixed depths two and three at the same token-weighted depth. Replay 20K, 25K and 30K decisions on identical outputs within each arm to test whether allocation improves over training. A change in mean selected depth alone cannot establish that.

### Where routing matters at 25K, December 17

The [exit disagreement audit](../../logs/repairs/qwen35-dfm16/thresholds/gap.py) found 9,209 of 250,000 held-out rows where teacher-forced sequence exact varied by depth. Selecting any exact exit retrospectively would reach 30.508%. Against threshold 0.50, the linear-cost CE oracle gained 3,253 rows and lost 147. Of the gains, 2,461 involved a first-pass stop and 587 required a shallower exit. These are answer-dependent diagnostics. They motivate testing a first-exit continuation-value predictor on training rows while preserving the held-out comparison.

See [frozen first-exit probes](qwen35-frozen-probes.md) for the pilot and replication.

December 17 schedule update supersedes immediate B dispatch and the probe's earlier B-progress condition. The [replacement coordinator](../../logs/repairs/qwen35-dfm16/sequence_hybrid.py) waits for A's existing 30K hold and offload, runs its threshold sweep and [frozen probes](qwen35-frozen-probes.md), then dispatches the [BenchMax hybrid](mimir-benchmax.md) before B and C. Only the two idle waiting scripts were retired. A's trainer, scheduler and pause controller remain intact. Complete the three-arm comparison after C.

### Matched non-adaptive baselines, December 17

Across steps 17,364–17,463 input token counts matched at every update. Mean training exact was 26.827% plain, 27.078% combined, 26.470% routed A and 26.872% routed B. Mean training seconds were 0.422, 0.752, 1.523 and 1.538 respectively. These timings include full-depth training for adaptive arms and do not measure early-exit inference speed.

The [20K](../../logs/repairs/qwen35-dfm16/paireddepth20/results.md) and [30K](../../logs/repairs/qwen35-dfm16/paireddepth30/results.md) fixed-depth reports use the same 250K-row index hash as the [adaptive sweep](../../logs/repairs/qwen35-dfm16/thresholds/results.csv). At 30K A at 0.50 trails plain by 0.211 percentage points of teacher-forced exact. At 0.90 A beats plain by 0.178 points and trails combined by 0.228 points. Compare B at both thresholds once available.

2026-12-17. [50K for all adaptive arms](qwen35-adaptive-50k.md) supersedes the 30K stops.
