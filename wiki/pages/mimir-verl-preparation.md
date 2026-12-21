---
type: Plan
title: Mimir veRL instruction-following RL preparation
description: Pinned veRL V1 preparation, lossless actor export, deterministic rewards, PrefixLM qualification and remaining integration gates.
tags: [mimir, verl, reinforcement-learning, instruction-following, prefixlm]
status: draft
last_updated: 2026-12-16
confidence: high
sources:
  - id: verl-source
    resource: https://github.com/verl-project/verl/tree/f4fb2b63fd00af9bf4c9f584c336436e3cdbc72c
    title: Pinned veRL source
  - id: verl-requirements
    resource: https://github.com/verl-project/verl/blob/f4fb2b63fd00af9bf4c9f584c336436e3cdbc72c/requirements.txt
    title: veRL dependency requirements
  - id: verl-fsdp
    resource: https://github.com/verl-project/verl/blob/f4fb2b63fd00af9bf4c9f584c336436e3cdbc72c/verl/workers/engine/fsdp/transformer_impl.py
    title: veRL FSDP actor input preparation
---
# Scope and status

User-authorized preparation for instruction-following RL under the
[Mimir v1.8 post-training plan](mimir-v1.8-post-training-plan.md). The follow-up
explicitly prefers our vLLM/llama.cpp implementations where appropriate.
Prepare RL qualification in parallel with the earlier phases; this does not
supersede the plan's reward/discrepancy, independent-data, SFT-selection or
confirmation gates. Both live pretraining jobs continue unchanged.

This is **CPU-prepared, not end-to-end RL-qualified or scheduled**. No veRL
installation replaced a live environment, no GPUs were reserved, and no training
or external judge calls were launched. There is no selected SFT winner or
reviewed RL dataset yet. No claimed instruction-following gain exists.

## Pinned artifacts and verified work

- veRL clone: `logs/deployment/verl-mimir-20261127/verl`, commit
  `f4fb2b63fd00af9bf4c9f584c336436e3cdbc72c`, version0.10.0.dev. Current main uses
  the V1 trainer; legacy V0 worker recipes are not assumed compatible.
- Baseline: the plan's evaluated Mimir v1.8 export at
  `/work/dfm/euroeval-runs/mimir-v1.8-3800000-validation/model`, H2/L3,
  width1536,16 layers per stack,262144 vocabulary,4096-token context.
- Baseline weights SHA256:
  `07e031ed49b740591a97039de4bad73e46f2818ee9d244631dabb6ad82190c27`.
  Prepared canonical split actor weights in
  `logs/analysis/mimir-verl-preparation-20261127/baseline-hf-split` have SHA256
  `177c45d9f78ba59c3042c843a1240a27efcfe003f80e0d92d78c28dfb6ce090a`.
  All259 packed source tensors round-trip bitwise through the split layout;
  resulting names and shapes match the custom HF model on the meta device.
  Tokenizer/template/config files are copied unchanged and separately hashed.
- A complete native step3800000 checkpoint is located under
  `incoming/mimir-xl-20261015/checkpoints/dfm15/XL-from-dfm14-epoch1`.
  Native EMA-to-export tensor provenance was not independently reconstructed in
  this preparation. The trainable HF baseline is derived exactly from the pinned
  evaluated export. A fresh RL optimizer is distinct from native pretraining
  optimizer continuation; later RL resumes must restore their own complete state.
- Archived the three referenced KineticEval evidence JSON files and pinned Result
  IDs under the preparation packet. These are evidence, never RL training rows.
- Thirteen CPU tests pass under our HF fork: content/format reward attacks,
  duplicate JSON keys, trailing garbage/repetition, strict JSON types, split
  leakage, packed/split weight round-trip, padding boundaries, FP32 tiny-model
  H/L gradients, bidirectional prompt behavior, response causality, and per-token
  teacher-forcing equivalence. This is not full-model BF16/vLLM parity.
- Candidate configuration composes against the pinned upstream Hydra schema.
  The validator explicitly clears upstream sample model/data defaults because
  OmegaConf merging ignores missing-value overrides; no GSM8K example dataset
  or vendor model can silently become this experiment's configured input.
- Candidate inventory identifies12 available locations from legacy packs.
  Availability is not admission: all remain unreviewed for this campaign.

Code: `post_training/mimir_verl/`, `scripts/prepare_mimir_verl.py`,
`scripts/validate_mimir_verl_preparation.py`, `tests/post_training/test_mimir_verl.py`.
Configuration and qualification order: `config/post_training/mimir_verl_grpo.yaml`
and `config/post_training/mimir_verl_qualification.json`.
Receipts: `logs/analysis/mimir-verl-preparation-20261127/manifest.json`,
`readiness.json`, `tests.log`, `candidate-inventory.json`.
These local ignored artifacts must be archived when moving machines.

## Backend and correctness decisions

Use **our custom vLLM** for rollout; the ordinary upstream model registry cannot
be assumed to implement this recurrent architecture. Pin its model source and
Mimir package fork/patch receipts. Preserve shared physical H/L parameters and
per-invocation cache slots. Use the HF split layout for the actor/reference and
our packed gate/query/key/value and gate/up layout for vLLM. The CPU conversion
helper exists; distributed live-weight-update transport still needs integration
and acknowledgement of each policy version. Reset stale KV caches after updates.

Initial FSDP2/GRPO candidate: full-parameter BF16 computation, FP32 master model
state, microbatch1, group size4,8 prompts/update, fixed KL reference, LR1e-6,
20 updates, seeds0/1 for shortlisted pilots. Hyperparameters are provisional
qualification settings, not selected production settings. No critic is required.
Disable padding removal, generic fused kernels, sequence parallelism, prefix
caching, chunked prefill, multi-turn trajectories and speculation initially.
Keep prompt+response within4096 tokens, template thinking disabled, and raw
log-prob comparison at temperature1/top-p1/no top-k filtering. Check EOS inclusion
and action masks explicitly. Re-enable optimizations only after separate parity.

PrefixLM is a critical integration requirement. Our HF model requires
`token_type_ids=1` on prompt positions and0 on responses; omitted boundaries
silently produce causal prompt attention. Pinned veRL FSDP input preparation
supplies input IDs, padding and positions but not this boundary. The helper
`prefixlm.scoring_inputs` is CPU-tested, but must be plumbed through V1
TransferQueue, actor/reference microbatches and synthetic padding rows. Do not
infer a prompt boundary from generated role-header tokens or from the RL loss
mask: generated tool/non-loss tokens are not prompt tokens.

Our vLLM PrefixLM path treats prefill as bidirectional and subsequent single-token
decode causally. Chunked/multi-token speculative prefill cannot be assumed safe.
Use **our llama.cpp** only for an optional frozen GGUF regression arm initially;
quantized rollout weights and incompatible live-update/log-prob interfaces would
introduce an additional policy mismatch into the first on-policy experiment.

## Reward and data scope

Initial implemented rewards are deliberately narrow: reviewed exact answers and
full-object JSON answers, plus explicit word-count/case/whole-word constraints.
Content correctness gates the total reward; formatting points cannot compensate
for a wrong answer. All components are returned separately. Parsing consumes the
whole output and rejects duplicate keys, non-finite constants and trailing text.
No inspector verdict becomes an automatic reward. Open-ended semantic rewards,
tool execution/trajectories, code execution, linguistic acceptability and
multi-turn RL remain unqualified extensions.

Data validators require EN/DA, accepted reviews, current source-policy decisions,
license/source revisions, policy and semantic-dedup receipts, and explicit
train/development/confirmation groups at source-document, problem, paraphrase and
preference-pair levels. They check normalized/near duplicates against a supplied
evaluation exclusion corpus and across splits. They do **not** prove semantic
independence; review receipts still need audit. Test fixtures are not training
data. No20K data pack has been generated or approved by these checks.

## Remaining gates before any launch

1. Select the plan's SFT parent, resolve/quarantine reward-critical discrepancies,
   review independent data and freeze the baseline/evaluation packet.
2. Resolve dependencies in an isolated environment: our CPU-tested Transformers
   is5.21.0.dev0, whereas pinned veRL requires>=5.5.3,!=5.6.0,<5.19. Do not force
   pip upgrades/downgrades into either live environment. Port the custom model to
   a supported pin or explicitly qualify a dependency-range change; also verify
   the actual custom vLLM worker/RPC/weight-loader version.
3. Implement V1 prompt-boundary plumbing and live packed-weight transport.
4. On dedicated scheduler-owned GPUs, compare native/HF/reference/vLLM token
   distributions and gradients, shared-weight updates and cache invalidation.
5. Verify exact RL checkpoint restart: actor, optimizer, LR scheduler, RNG,
   sampler/data cursor, reference identity and rollout policy version. Native
   pretraining's CUDA suspension support does not automatically cover Ray/veRL.
6. Prepare and normalize the scheduler's RL resource/checkpoint/evaluation plan,
   then run a bounded pilot. CPU publication must not gate GPU progress.

`validate_mimir_verl_preparation.py --require-launch-ready` currently exits2
because these gates are open. This is an intentional readiness result, not a
failed training attempt. The manifest is an evidence ledger, not a substitute
for actual qualification receipts. Retain matched no-tuning/DPO comparisons,
independent quality/retention measures, and no automatic promotion from the plan.

## Faroese GRPO pilot handoff, 2026-12-04

The approved Faroese pilot selects the Mimir v1.8 step-3,800,000 parent,
16 rollouts per English prompt and scheduler-managed GPUs 4–7 when free.
The generic selected-SFT-parent prerequisite does not apply to this pilot.
Pinned OPUS EN–FO archive and 299 aligned candidates are staged under
`logs/analysis/faroese-grpo-pilot-v1/input/`. Actor prompts and reference
records are separate. Candidate staging precedes quality review and splitting.
GPU availability alone does not establish PrefixLM rollout parity or live
policy updates. No executable training dispatch has been registered yet.

Pilot preparation follow-up: GPUs 4–7 reported zero memory use at inspection.
The paired screen admitted 160 OPUS records. The deterministic grouped split
contains 128 train and 32 development English prompts. The pinned Dyna-Instruct
constituents supplied 128 NTREX and 128 FLORES-devtest references after an
English near-match check against screened OPUS. Prior checkpoint exposure is
unknown. See `scripts/split_faroese_pilot.py` and the pilot artifact directory.

Pilot integration work: the pinned veRL checkout now injects PrefixLM token
types during padded FSDP scoring using the original nested prompts' lengths.
The actor export path packs HRM split tensors after DTensor gathering. Patch:
`post_training/mimir_verl/verl-v1-hrm.patch`. The 13 existing CPU helper/model
tests pass. This does not yet verify the live queue, GPU rollout or distributed
training. A dedicated pilot Python environment was initialized under
`logs/analysis/faroese-grpo-pilot-v1/runtime/env`.

Faroese pilot continuation: the isolated runtime imports the real veRL FSDP
worker. Its padded inputs converted two variable-length nested prompts to the
expected token types in the actual worker method. Reference-free parquet,
reviewed English obligations, and seed configurations are in the pilot folder.
The qualification plan passed SQLite definition preflight. GPU 4 runs the
two-prompt BF16 rollout/teacher-forcing comparison before the scheduler handoff.
Inspect the runtime parity and qualification-handoff logs for actual results.

GPU BF16 parity on 16 sampled tokens across two different prompt lengths:
mean absolute log-probability difference 0.02239, maximum 0.06220 (HF SDPA
versus custom vLLM FLASH_ATTN with intact prefill and single-token decode).
veRL's HFModelConfig reads `override_config.attn_implementation`; the former
underscored override fell back to flash_attention_2 and the model correctly
refused it. The scheduler client needs a short Ray socket root under /var/tmp.
The qualification retry initialized both dataloaders and the distributed worker
group. Consult the live SQLite state and optimizer checkpoint for later progress.

On December 4 the Faroese qualification assigned GPUs 4–5 to Mimir and
6–7 to dedicated Gemma reward replicas on ports 8816 and 8817. The
plain BF16 HRM rollout uses its native weight loader for actor updates.
The detached runtime/after-qualification handoff reads the qualification
SQLite job status and starts the two-seed pilot scheduler after success.
GPU memory allocation alone does not establish a successful optimizer step.

The first qualification run to reach sampling exited before the optimizer:
the reward-group filter called .tolist() on a transfer-queue LinkedList of
prompt IDs. The retry uses list() for both prompt IDs and evidence records
and waits for both dedicated judge health endpoints before launch. The
original traceback is preserved in runtime/qualification-linkedlist-error.log.

Both judge launches subsequently failed during FlashInfer fused MoE
compilation. The audit environment has cuda_runtime_api.h, cuda_fp16.h and
cublasLt.h under targets/x86_64-linux/include. The replacement launches
explicitly put that directory on CPATH. The reward-filter fix passed a CPU
test using the installed TensorDict LinkedList and mixed-validity groups.

The next qualification launch overlaps Mimir initialization and generation
with judge compilation. Each reward event loop shares a readiness task that
waits for both health endpoints before sending its first scoring request.
This supersedes waiting to launch the trainer until the judges are ready.

The overlapped qualification subsequently withheld its first optimizer update
because every prompt group contained unresolved reward evidence. A group-level
error alone could not distinguish checker failure from missing judge evidence.
The next handoff requires a live decoded development example scored through
veRL's NaiveRewardManager. With fixed mock reject verdicts, a separate check
using the real tokenizer and Divvun returned a valid score of -0.8 for all 16
concurrent calls. That check does not exercise Gemma or the transfer queue.

Both dedicated Gemma endpoints became healthy at 14:48 CET. The decoded
development probe passed with actual Gemma verdicts and Divvun, producing
reward -0.8 with reward_valid=true. Both servers completed requests. The
scheduler then launched the next qualification attempt.

Decoded training rollouts on December 4 exposed a more basic failure than
the checker error: the sampled text consisted of unrelated multilingual
tokens and unused vocabulary entries. In an exact replay, Divvun removed
combining marks from several scripts. Keep the offset check intact. The
next attempt keeps the rollout resident and checks samples from each live
parameter against the packed parent checkpoint after the initial transfer.

The initial serving-weight probe used float32 linspace for flat indices. At
embedding-table sizes the last index rounded out of bounds and triggered a
CUDA device assertion. Integer arithmetic now selects both endpoints exactly
and passed index-range checks for all 131 parent tensors. The failed probe
made no determination about weight fidelity.

With rollout residency enabled and integer probes, both live rollout workers
matched 23 parent sample positions per tensor across all 131 tensors. Both
already-running HTTP replicas returned the same greedy Faroese sentence and
matching token log probabilities for the saved parity prompt. These checks
are separate from completing the first GRPO update.

The resident-rollout qualification passed two GRPO updates and the scheduler
verified the step-2 checkpoint on both ranks. Eight prompt groups contributed
to the first update, six to the second; the latter excluded two groups with
unresolved rewards. The scheduler launched the first 20-update seed at
15:03 CET, with seed 1 dependent on seed 0.

Seed 0 reached 1/20 at 15:06 CET. Its first optimizer step took 55 seconds.
Five of eight prompt groups supplied 80 scored trajectories. Three groups
were excluded, and veRL padded the batch to its required multiple. The
initial development pass recorded reward_valid/mean@1 of 1.0. This verifies
pilot startup, without establishing improvement against held-out references.

The DFM16 Faroese parallel queue already pins barbaroo/Sprotin_parallel and
barbaroo/fo_en_synthetic. Comparing NFKC-casefolded, whitespace-normalized
English prompts, Sprotin train matches 31/128 pilot train and 3/32 development
prompts; Sprotin test matches two pilot train prompts. Neither corpus split
matched an English prompt in the 128-row FLORES or 128-row NTREX pilot
subsets. These are exact source-side comparisons only. The barbaroo 1.3B
EN→FO NLLB checkpoint was fine-tuned on both corpora. Its conditional
likelihood is a candidate for offline reward calibration; the active GRPO
reward has not been changed.

The [added Faroese Divvun rules](../../post_training/faroese/rules/added-divvun-rules.md)
list all reward-counted constructions and the 1,985 diagnostic agreement and
case-government patterns with their CG3 conditions.

Seed 0 reward analysis: on 32 development prompts the mean was 0.89375
before training and 0.88958 at steps 10 and 20, with every development
reward resolved. Over 20 training steps the whole-group validity rule
excluded 18/160 sampled prompt groups (288/2,560 rollout slots). Divvun
text round-trip failures appear in the run log. The aggregate scores alone
do not establish whether the reward ranks better translations within prompts.

A matched seed-0 versus parent comparison sampled 16 draws at temperature 1
per source. Mean sentence chrF improved by 1.66 on development, 1.13 on the
128 held-out FLORES rows and 1.35 on the 128 held-out NTREX rows. On four
manually reviewed development prompts, the reward gave full marks to four
major-defect draws. NLLB broke 48 of 56 current-reward ties in the preferred
direction among different manual grades. Seven unresolved development draws
received individual on-demand replacements. Shared Gemma on GPUs 0–3 served
the reward requests while Mimir on GPUs 4–7 served generation. See the
[sampling and hardware report](../../logs/analysis/faroese-grpo-pilot-v1/sampled-comparison-v1/report.md)
for endpoint assignments, dependent-pair accounting and limitations.

The separate 300-step run starts from the original Mimir v1.8 parent with
seed 0, eight English prompts per update and 64 draws per prompt. It uses
four training GPUs (4–7), actor microbatch 4 and old-policy/reference
microbatches 8 per GPU. Gemma servers 8800–8803 provide reward judgments.
The dedicated run300-v1 configuration and checkpoints preserve the pilot
artifacts. Its progress.log records a local scheduler snapshot every minute.

On December 4 the operator stopped run300-v1 after six logged updates and
requested a fresh parent initialization. The separate run300-v2 scheduler
plan uses the same sampling configuration. At validation boundaries it
submits the next training batch after dispatching validation and before
waiting for its rewards. Both partitions use the synchronized policy.
Training slots with unresolved rewards allow four additional draws before
group masking. Valid low rewards survive. Validation retains first draws.
The run's redraws directory journals attempts by worker and slot.

For corpus expansion, the first MMG-2026 source inspection used revision
`3431fbc88bc5911c9952581416c0ea38d01cd5a8`. A three-position spot check
in the WriFa essay XML found a title and prose with context-dependent
references. Akstovan document 00214 had a heading and navigation fused to
its first sentence, plus usable-looking administrative prose. These are
document observations, not estimates of corpus quality. Queue sentence-level
review of essay prose and public information, with Fróðskaparrit as a further
candidate. Recover original spacing from source text, retain source IDs and
text-specific rights, screen both languages for evaluation overlap, and
label any English translation of a Faroese original as synthetic.
[MMG source and per-corpus terms](https://huggingface.co/datasets/Setur/MMG-2026/blob/3431fbc88bc5911c9952581416c0ea38d01cd5a8/LICENSES.md).

Faroese runs launched with the updated veRL patch save per-step development
and training generations below the configured checkpoint directory under
`generations/development` and `generations/train`. Development records carry
the stable source ID in `gts`, decoded text, reward and reward validity.
Reference scoring runs in the trainer after decoding and logs corpus chrF,
corpus chrF++ and mean sentence chrF. Keep references out of actor prompts and
reward-worker inputs. The already-running run300-v2 originally logged only
aggregate validation metrics. Its `dev-chrf` directory holds CPU PrefixLM
checkpoint replays, separately identified from original online predictions.
The greedy parent and step-10 replays differ on two of 32 rows.

The separate [10,000-row corpus](../../data/faroese-rl/corpus-v1/README.md)
combines 9,574 audited Sprotin pairs, 103 pilot OPUS/Tatoeba pairs and 323
audited MMG originals with generated English. Training prompts exclude
Faroese references. The 32-row development split remains fixed.
The [paired rollout results](../../logs/analysis/faroese-grpo-pilot-v1/run300-v2/dev-chrf/sampled16/metrics.json)
cover 16 temperature-1 draws per development row from both parent and step
10. Equal weighting of the 31 distinct English prompts gives +1.13 mean
sentence chrF, with a paired prompt bootstrap interval of +0.48 to +1.86.
All generated strings, references, rewards and Divvun findings are retained.

The separate barbaroo/fo_en_synthetic audit accepted 57,100 pairs from
68,212 candidates. The original Faroese is from BLARK; GPT-SW3 supplied
English. A two-sided NFKC/casefold word-normalized exact comparison found
zero accepted rows sharing either side with the 10,000-row corpus and
57,073 distinct normalized pairs. This comparison does not address near
matches, held-out exposure or source terms. The earlier acceptance receipt
keeps inherited overlap and source terms open.

The [second 10,000-row corpus](../../data/faroese-rl/corpus-v2/README.md)
retains 5,574 Sprotin, 323 MMG and 103 OPUS/Tatoeba examples and includes
4,000 BLARK originals with GPT-SW3 English translations. Of 10,500
previously audited candidates, 7,220 passed the new bilingual review and
5,765 passed both the text filters and Faroese-only review. All selected
rows passed the independent split, sidecar and review receipt verification.

The [matched sample comparison through step 30](../../logs/analysis/faroese-grpo-pilot-v1/run300-v2/dev-chrf/sampled16/checkpoints-through-30.json)
finds mean sentence chrF of 49.80 at step 20 and 50.66 at step 30 versus
46.05 at initialization. The paired 95% interval for the 20-to-30 difference
is −0.40 to +2.16 points. The greedy development reward was 0.9500 at both.

The [sampled development sweep through step 180](../../logs/analysis/faroese-grpo-pilot-v1/run300-v2/dev-chrf/sampled16/sampled-checkpoints-through-180.json)
covers 19 checkpoints including the parent, with 512 translations each.
Step 40 had the highest observed mean sentence chrF (51.87); step 60 was
back at the parent score (46.06 versus 46.05). Step 180 scored 42.91.
Its paired bootstrap interval for change versus step 30 was −13.13 to
−2.16; these are pointwise intervals on 31 distinct development texts.

The 10K corpus selects grammar profile fo-full-v2 through grammar-profile.json.
Six new contextual local finding IDs give twelve reward-counted IDs. The pilot
uses its original six. Across the 9,728 development rollouts the new IDs
flagged 1,950 outputs (71 distinct strings); 1,728 contained the car-subject
finding. No new IDs fired on the 10,000 training references or 8,192 external
rollouts. On the external set, 559 outputs contained literal unused-token
markers, a separate generation-quality problem. See the [rule inventory](../../post_training/faroese/rules/added-divvun-rules.md)
and [coverage receipt](../../logs/analysis/faroese-grpo-pilot-v1/divvun-full-v2/coverage.json).

On December 4 the [Divvun inclusion audit](../../logs/analysis/faroese-grpo-pilot-v1/divvun-inclusion-v3/report.md)
superseded fo-full-v2 for the 10K corpus with fo-full-v3: 199 eligible
IDs comprising the twelve earlier rules, 181 DaLA mappings and six
upstream IDs. The typo ID admits only 1,029 tested spelling pairs. The
audited reward filters coordinated subjects, quotes and conflicting
suggestions. Native and reward integration tests passed (103). Of 96
fresh corpus-prompt draws, 91 were fully scorable and none triggered
these rules. Rule count alone is not evidence of broad error coverage.

On December 4 the 10K corpus switched to fo-full-v4, superseding v3.
Of 681 DaLA mappings with exactly one supporting document, 494 passed
the remaining checks. Of the 187 held, 117 had disputed edits after passing
the frame checks, 68 failed the constructed frames and two hit references
or controls. The 15 new rollout-derived rules cover ten Scandinavian
intrusions, two English phrases and three Faroese errors. This gives
708 eligible IDs. Both archived profiles still resolve independently.

The v4 replay flagged 79 of 2,261 resolved archived rollout texts (v3
flagged 63) and five of 92 resolved corpus-prompt rollout paragraphs (v3
flagged zero). These were rule-discovery sets. Across 19,971 resolved
reference controls there were zero additional findings. On 6,623 other
distinct saved rollout strings the 15 new local rules hit four, all close
variants of discovery examples. This was a local-rule scan, not a native
checker replay or an independent prompt-level precision evaluation.

[Replay and findings](../../logs/analysis/faroese-grpo-pilot-v1/divvun-inclusion-v4/report.md)

The December 4 [v5 rollout replay](../../logs/analysis/faroese-grpo-pilot-v1/divvun-inclusion-v5/report.md)
supersedes the v4 corpus selection. Adding 29 observed constructions raised
the inventory to 737 and increased archived flagged translations from 79
to 174 of 2,261. The corpus-prompt result remained 5 of 92 scorable
paragraphs. Neither reference panel gained a finding.

On December 4 [fo-full-v6](../../logs/analysis/faroese-grpo-pilot-v1/divvun-inclusion-v6/report.md)
superseded v5 for the full corpus. Its 263 new contextual spelling rules
bring the eligible count to 1,000. Archived replay gained one flagged text.
Every v6 reward result now reports word-weighted Faroese, non-Faroese and
uncertain language shares. The percentages are diagnostic. On 97 saved
rollout paragraphs the respective shares were 58.27%, 9.55% and 32.18%.

The [within-prompt LID evaluation](../../logs/analysis/faroese-grpo-pilot-v1/lid-within-prompt-v1/report.md)
found 64.8% FLORES and 62.9% NTREX chrF agreement when the detector
distinguished sibling rollouts. A 0.10 non-Faroese-fraction penalty improved
archived OPUS pilot-reward concordance by 1.00 percentage point (paired
prompt bootstrap 95% interval +0.32 to +1.68). A provisional external
spot check agreed on 9 of 16 manually distinguishable pairs. The full-run
detector retains diagnostic weight pending a training decision.

The [paired weight sweep](../../logs/analysis/faroese-grpo-pilot-v1/lid-within-prompt-v1/weight-sweep.json)
found OPUS chrF concordance of 68.91%, 68.89% and 68.89% at weights
0.10, 0.20 and 0.40. Raising 0.10 to 0.20 introduced one adverse
reversal; raising 0.20 to 0.40 turned one additional correct ordering
into a tie. Manual concordance was identical at all three weights.

On December 4 the user selected a 0.20 language penalty for the
[full 10K, 1,250-step run](../../logs/analysis/faroese-grpo-10k-v1/fullrun.yaml).
The launch starts from the Mimir v1.8 parent with eight prompts and 64 draws
per prompt. GPUs 4–7 run PrefixLM GRPO; GPUs 0–3 serve Gemma. Validation
saved 32 translations and recorded a nonzero penalty. Step 1 had 499 scored
draws plus 13 padding entries because the redraw journal directory was
missing. The directory was created and the launcher now creates it before
dispatch. Step 2 saved 64 rollouts for each of its eight prompts.
[Progress](../../logs/analysis/faroese-grpo-10k-v1/progress.log).

The full-run trainer's built-in development evaluation uses one greedy draw.
On December 4 a separate CPU PrefixLM evaluator began backfilling every
ten-step checkpoint and following new checkpoints through 1,250. It saves
16 temperature-1 draws per development row, with matched seeds and the
same parent baseline as the pilot. [Sampled metrics](../../logs/analysis/faroese-grpo-10k-v1/dev-chrf/sampled16/metrics.json)
report sentence chrF and chrF++ with equal weight per distinct English prompt.

Across the first 60 full-run steps, sampled chrF rose from 46.05 at base
to 52.36 at step 40, 52.44 at 50 and 51.91 at 60. The paired step-60
gain was 5.86 points (pointwise prompt-bootstrap 95% interval 2.00 to
9.86). The step-50 to step-60 change was −0.53 (−1.65 to +0.55).
[Paired comparisons](../../logs/analysis/faroese-grpo-10k-v1/dev-chrf/through60.txt).

By step 140, the earlier plateau had ended. Sampled chrF fell from
52.44 at step 50 to 40.52 at 110 and recovered to 44.90 at 140.
Step 140 was 1.15 below base, with a paired pointwise 95% interval
of −6.99 to +4.51. Greedy chrF was 44.41 versus 58.40 at base.
[Checkpoint metrics](../../logs/analysis/faroese-grpo-10k-v1/dev-chrf/sampled16/metrics.json)

[Matched temperature replay](../../logs/analysis/faroese-grpo-10k-v1/dev-chrf/temperature-comparison.json)
used 16 draws per development row at 0.7 and 1.0. Cooling raised mean
chrF by 10.41 at base, 4.61 at step 50 and 0.15 at step 140. At 1.0,
the mean per-prompt best of 16 fell from 74.08 at step 50 to 62.72 at
140. At 0.7 this decline was larger. The comparison varies only evaluation
decoding and does not identify a causal effect of training temperature.

The user restarted the full run at rollout temperature 0.7 on December 4.
The original 1.0 run stopped intentionally after saving checkpoint 160.
The new [run configuration](../../logs/analysis/faroese-grpo-10k-t07-v1/fullrun.yaml)
starts from the same parent and retains the 0.20 language penalty. Its first
update saved eight groups of 64 rollouts. The [sampled evaluation report](../../logs/analysis/faroese-grpo-10k-t07-v1/dev-chrf/report.md)
compares both decoding temperatures every ten steps, with 512 translations
per temperature. It reports per-prompt best, median, mean and worst chrF and
chrF++, prompt-weighted across the development set, with matched parent
seeds. The base panels reuse verified samples from the same parent.

A [step-60 smoke test with all 30 translations](../../logs/analysis/faroese-grpo-10k-t07-v1/smoke-step60/report.md)
used ten new assistant-authored inputs and mode-blind provisional manual
labels. Of ten greedy translations, one was usable, eight needed edits
and one had a major defect. The two temperature-0.7 draws per prompt
yielded one usable, ten needing edits and nine major. This small panel
has no native ratings, reference translations or paired parent evaluation.

## Faroese GRPO handoff and reference SFT, 2026-12-05

The temperature-0.7 GRPO driver was stopped on user request. Step 910
has the data cursor and all four ranks of model, optimizer and extra
state. Its scheduler row records failure from the intentional stop.
The [development evaluation](../../logs/analysis/faroese-grpo-10k-t07-v1/dev-chrf/report.md)
covers the parent and every ten steps through 910. Mean chrF and chrF++
peak at step 40 with 0.7 decoding and step 770 with 1.0 decoding.

The [reference SFT trainer](../../post_training/mimir_verl/faroese_sft.py)
joins corpus-v2 prompts and targets by ID. The corpus verifier passed both
held-out exclusions and the longest target including EOS was 89 tokens.
A disposable parent copy on CPU passed attention perturbation, shifted
loss, parameter-update and save/reload logit checks. The production plan
uses four data-parallel workers, two examples per rank and token-weighted
gradient averaging across all eight examples.

The SFT scheduler completed on attempt one. The [checkpoint cursor audit](../../logs/analysis/faroese-sft-10k-v1/completion.json)
verified 2,504, 5,000 and 10,000 distinct IDs at updates 313, 625 and 1,250.
All 258 trainable tensors reached each boundary. The architecture freezes
the low-cycle initial state. The [matched sampled development scores](../../logs/analysis/faroese-sft-10k-v1/dev-chrf/report.md)
increased at each boundary at both temperatures. Final mean chrF improved
over parent by 10.49 at 0.7 and 9.58 at 1.0. In the [blinded ten-prompt
greedy review](../../logs/analysis/faroese-sft-10k-v1/smoke/report.md),
major-error counts were six for parent, four for GRPO step 160 and two
for final SFT. These are provisional assistant judgments.

On December 5 a reference-free reranking replay on the saved final SFT
development draws selected the candidate with highest average sentence chrF
against the other 15 candidates (draw order breaks ties). Prompt-weighted
selected chrF / chrF++ was 72.76 / 70.99 at 0.7 and 73.23 / 71.93 at 1.0.
These are exploratory results on the existing development panel. The selector
costs 16 generations per prompt and this replay did not compare greedy decoding.

## SFT continuation comparison, 2026-12-05

The [follow-up protocol](../../logs/analysis/faroese-followup-v1/review-protocol.md)
froze 32 held-out Sprotin rows, a separate 16-pair BLARK reward calibration and
640 previously unused BLARK training pairs with both review receipts. The
repeat and fresh SFT controls each completed 80 updates on 640 distinct IDs
from the same final SFT parent. A lossless split-to-packed weight round trip
prepared the SFT parent for the veRL rollout identity check.

On the [fresh decoding panel](../../logs/analysis/faroese-followup-v1/DECODE.md)
greedy chrF was 65.27. Eight draws with 0.7 decoding reached 68.04
and sixteen reached 66.07. Every paired interval versus greedy included
zero. Ratings used provisional assistant review. The previous development
replay compared consensus with an average draw, a different baseline.

The separate reward root also needs the development reference sidecar for
veRL's initial validation. The first follow-up attempt reached validation
and exited before an update because this file was missing. The repaired
scheduler retry loaded both SFT actor and reference and completed updates.
The [blind reward calibration](../../logs/analysis/faroese-followup-v1/REWARD.md)
favored the higher-reward answer on meaning for 13 of 15 separated pairs.

An actual step-one rollout reproduced an upstream Divvun text mismatch:
the checker echoed `70%` as `%`, while `70 %` preserved both digits.
The runtime rejects untrustworthy offsets. After up to five draws per
slot, 17 slots of one 64-slot prompt group were unresolved. The remaining
seven groups supplied 448 real samples to step one. Steps two and three
retained all groups. This observation concerns the unchanged follow-up
reward and is distinct from a judge rejecting a translation.

**Superseded for the patched checker on 2026-12-05.** The numeric loss
above reproduces on the pinned upstream grammar. Its tokenizer emits the
whole percentage correctly, but orphaned percent-only TTS surface tags
cause the native multiword splitter to drop the digits. The
[native percent rule](../../post_training/faroese/rules/attached-percent.cg3)
runs before the splitter in both pipelines. It preserves attached
percentages, including following punctuation, without modifying scorer
inputs. The [installer](../../scripts/install_faroese_percent_fix.py)
builds separate release and derived resources. All 17 original exhausted
translations now return valid full rewards, ranging from −0.8 to 1.0.
The training handoff used the optimizer and data cursor at step 10,
with the original SFT-1250 frozen reference and a separate packed
step-10 rollout identity check. See the [repair report](../../logs/analysis/faroese-followup-v1/DIVVUN.md).

Step 11 verified the repair handoff: its saved rollout IDs matched
training rows 81–88 exactly, all 512 rollouts contributed, zero groups
were excluded, and the actor gradient norm was 1.264786. The
post-training test suite passed all 138 tests. Original percentages and
following punctuation survive both native pipelines.

For the December 5 Faroese follow-up, the user requested that the four
judges on GPUs 0–3 stay online after GRPO. The run finalizer was updated
and restarted to publish evaluations independently of the judge lifecycle.

**Superseded at 07:26 CET on 2026-12-05:** the user requested stopping
GRPO and freeing all eight GPUs, including the four judges previously
kept online. The scheduler stop request was set, the runner exited, and
all eight GPUs reported zero allocated MiB with no compute processes.
The last saved follow-up checkpoint is global_step_50.

## GSM-Symbolic arithmetic pilot prepared 2026-12-05

The [experiment runbook](../../logs/analysis/mimir-multilingual-gsm-symbolic-grpo-v1/README.md) records the data revision, reward, configuration and staged SQLite plan for an 80-update pilot from the 3.8M parent. The upstream dataset supplies English synthetic training problems and multilingual test problems. The fixed development panel covers the same 100 problem families in English, Danish, Faroese and Swedish. Different language variants can have different numeric targets, so compare accuracy by family and language. The preparation used no GPU training. [Pinned dataset](https://huggingface.co/datasets/danish-foundation-models/multilingual-gsm-symbolic/tree/9c3ab0d6e47d66abf7f7b35ddc525d0252bfbbd2)

## Python function synthesis pilot, 2026-12-05

The [coding pilot configuration](../../logs/analysis/mimir-python-functions-grpo-v1/grpo.yaml) pairs the 3.8M parent with a four-GPU veRL job on devices 4–7. Its [generator](../../logs/analysis/mimir-python-functions-grpo-v1/prepare.py) builds 816 train prompts and 48 held-out parameter combinations across six integer-function families. The [reward](../../logs/analysis/mimir-python-functions-grpo-v1/reward.py) interprets single-return Python expressions and scores the fraction of 32 cases passed. This measures within-family function synthesis. HumanEval benchmark items are outside the pilot. Evaluation runs before training and every ten updates through step 40. Concurrent pilots use separate Ray sessions and checkpoint directories.

The v1 scoring run was superseded on 2026-12-05. Whole-response parsing scored every baseline response zero even when its fenced function was correct. The [v2 scorer](../../logs/analysis/mimir-python-functions-grpo-v2/reward.py) selects the final fenced code block and accepts unfenced code. Replaying all 48 original baseline generations yielded 86.98% mean test-case success. Replaying the 64 first-update samples produced scores from zero to one. The corrected run starts again from the parent in separate output directories.

## Joint math and coding GRPO, 2026-12-05

The English GSM-Symbolic pilot reached 363/400 across four languages at step 80, up from 311/400. Faroese gained one item. The corrected coding pilot reached 48/48 complete functions at step 40, up from 40/48. Flat reward groups accounted for 474/640 math groups and 220/320 code groups. [Per-checkpoint pilot results](../../logs/analysis/mimir-joint-math-code-grpo-v1/pilot-results.json)

The joint run starts from the common Mimir v1.8 3.8M parent. It mixes 3,799 English math, 2,048 synthetic Faroese math, 816 original code and 5,032 composed code prompts. The new Faroese and code panels each contain 64 distinct held-out parameter combinations drawn from training families. The 448 pilot evaluation prompts are retained. The plan uses all eight GPUs for 1,250 updates of 32 prompts and eight completions each, with temperature 0.9 and validation/checkpoints every 50 updates. Report each panel separately. The new Faroese prompts are assistant-authored. The coding scores measure restricted integer functions. [Run configuration](../../logs/analysis/mimir-joint-math-code-grpo-v1/grpo.yaml)

### Joint GRPO retention comparison, 2026-12-05

The operator stopped the joint run after update 634. Step 600 is the last saved checkpoint. On the fixed 576-prompt panel, the parent solved 437, step 300 solved 539 and step 600 solved 540. The paired 300-to-600 comparison gained five and lost four solves. This panel alone cannot establish broad capability retention.

The Qwen/Gemma campaign's existing Gemma-phase SQLite queue includes full, matched evaluations for step 600 and the pre-RL parent. Each has 1,045 inference rows. They use separate serving and result paths and the campaign's existing dispatch gate. The [checkpoint export](../../logs/analysis/mimir-joint-math-code-grpo-v1/export_retention.py) reconstructs all eight actor shards and verifies the packed serving layout. The [queue preparation](../../logs/analysis/mimir-joint-math-code-grpo-v1/queue_retention.py) checks artifact isolation and graph dependencies before insertion.

Correction (2026-12-05): the initial two-model queue described above is superseded. The pre-RL parent was already evaluated. All 2,202 unstarted parent rows were removed; the 2,202 step-600 rows remain. Use the existing [3.8M EuroEval validation submissions](/work/dfm/euroeval-runs/mimir-v1.8-3800000-validation/submission/submission-index.json) with matching split and shot settings. The [checkpoint audit](model-architecture/h3l5-sqrt-lr-ablation.md) distinguishes summary-reported 3.8M headlines from suite aggregates labeled 3,768,319.

### BenchMax Run A preparation, 2026-12-16

Follow the [BenchMax campaign log](mimir-benchmax.md) for subsequent dispatch, decisions and results.

This is a deliberately benchmark-exposed GRPO experiment from the pinned 3.8M parent. Keep its artifacts and metrics separate from release evaluation. The [registry](dfm15-plan/benchmark-overlap.md) supplied 441 suite/task entries. The [Run A split](../../logs/analysis/mimir-benchmax-a-v1/coverage.csv) covers 439 plus four GSM-Symbolic language tracks. GovReport and judge-scored generative Talemaader are deferred. Grouping uses source IDs, normalized prompts, paired correction records, shared contexts and aligned indices for selected translations. Unknown translations and semantic duplicates can still cross folds. Held-out means withheld from this RL run. Earlier training exposure is possible.

The [preparation directory](../../logs/analysis/mimir-benchmax-a-v1/README.md) contains the launch settings, scorer checks and coverage. The one-update and full plans have separate scheduler databases and checkpoint roots. Both were staged stopped. Each needs eight GPUs. The first hardware check is the smoke plan, with full training held until that check is reviewed. The [fixed development panel](../../logs/analysis/mimir-benchmax-a-v1/panel.parquet) contains two original questions per side per entry plus controlled variants where available. Treat its scores as training diagnostics. The 64,000 training draws sample the eligible A pool with replacement.
