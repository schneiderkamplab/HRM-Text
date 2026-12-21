---
type: Plan
title: Mimir v1.8 evidence-led post-training plan
description: Phased English and Danish post-training experiments grounded in the completed KineticEval failure-inspection campaign, followed by multilingual extension.
tags: [mimir, post-training, sft, reinforcement-learning, evaluation, danish, english]
status: draft
last_updated: 2026-12-04
confidence: medium
sources:
  - id: kineticeval-campaign
    resource: ../../../smarteval/wiki/Expanded-evaluation-campaign.md
    title: KineticEval expanded evaluation campaign and completed post-training synthesis
---
# Mimir v1.8 evidence-led post-training plan

## Decision and scope

Prioritize English and Danish instruction following, output control, factual
QA, tool use, and correction before multilingual expansion. Start with small,
matched SFT experiments; add preference optimization or verifier-based RL only
where the reward can distinguish real improvement from formatting tricks.

This is a proposed execution plan, not a training launch or a claim that these
interventions work. Findings below come from the completed
[KineticEval campaign](../../../smarteval/wiki/Expanded-evaluation-campaign.md);
experiment sizes, mixture weights, and promotion thresholds are proposed
starting points to freeze before execution. Confidence is high in the recorded
execution counts, medium in diagnostic interpretations and intervention choices.

The evaluated baseline is the pinned Mimir v1.8 export at
`/work/dfm/euroeval-runs/mimir-v1.8-3800000-validation/model`. Before training,
locate and verify its matching trainable checkpoint, tokenizer, chat template,
architecture, and optimizer requirements. Do not assume an HF export supplies
all resume state, or substitute a different active checkpoint without a new
baseline evaluation. Preserve the native 4,096-token context for this comparison.

## Evidence and implications

The source campaign audited 69 original runs, four HumanEval runtime-repair
follow-ups, and nine regeneration runs. The latter have 1,700 completed response
slots, including five attempts per MBPP/MBPP+ example. These are not 1,700
independent questions. Most task samples contain 100 examples; multilingual
family samples are not 100 examples per language. Reports use excerpts; full
inspection counts and persisted run/item IDs are the authoritative coverage.

| Priority | Recorded finding | Training hypothesis and measurement |
| --- | --- | --- |
| 1. EN/DA instructions and output control | Larger budgets leave strict IFEval at 80% EN and 71% DA. Inspectors mark 22 EN and 18 DA mechanically passing responses semantically wrong. | Teach substantive answers that also meet all constraints; measure content, strict compliance, repetition, and termination separately. |
| 2. EN/DA factual QA | NQ-Open 16% exact / 24% inspected semantic correctness; TriviaQA 26% / 29%; SDU-Daisy 13% / 15%. | Test verified knowledge-oriented SFT and entity/answer-type selection; consider continued pretraining separately if knowledge deficits persist. |
| 3. Danish tools, with English controls | Danish tool benchmark 26% score and 59/100 inspector format violations; investigations find degeneration after an initially valid call. | Teach correct tool/arguments, whole-response validity, and appropriate termination, not first-call salvage. |
| 4. Danish correction and acceptability | Correction 14% exact / 31% inspected semantic correctness; acceptability 53% with noisy paired labels and a near-constant affirmative tendency. | Train minimal meaning-preserving corrections and balanced classification as distinct tasks, after label cleanup. |
| 5. Code and residual reasoning | HumanEval 72%; regenerated HumanEval+ 63%, with extraction/harness caveats. GSM8K reaches 94% after a budget change. | Target boundary cases, secondary requirements, and residual reasoning; broad elementary-math remediation is lower priority. |
| 6. Multilingual transfer | Existing family-level samples cannot support confident per-language rankings. | Expand successful EN/DA interventions only after language-stratified evaluation and reliable local-language checks. |

Evidence: [priorities and interpretation](../../../smarteval/wiki/Expanded-evaluation-campaign.md#post-training-priorities-completed-campaign-synthesis)
and [final coverage](../../../smarteval/wiki/Expanded-evaluation-campaign.md#final-completion-and-interpretation).
Inspector semantic labels are diagnostic judgments, not replacement accuracies
or automatically valid preference/reward labels.

### Keep infrastructure improvements outside training claims

[GSM8K 4% → 94%, MMLU-Pro 15% → 53%, and DROP 1% → 73%](../../../smarteval/wiki/Expanded-evaluation-campaign.md#regeneration-campaign-complete-2026-11-27)
follow budget/stop changes. GSM8K's 1,792-token budget is a context-limited
adaptation; MMLU-Pro's larger budget and DROP's removed blank-line stop are
explicit diagnostic arms, not replacements for HRM source settings. MBPP changes
both budget and temperature, so its gains do not identify a single cause.

[HumanEval runtime and extraction caveats](../../../smarteval/wiki/Expanded-evaluation-campaign.md#humaneval-runtime-repair-and-validity)
include missing NumPy in the original sandbox, a defective HumanEval/32 harness,
and import-dropping extraction flagged by inspectors. Preserve source-faithful
scores and compare proposed corrected scorers separately. Never train against
an infrastructure failure or silently remove a difficult benchmark item.

## Phase 0 — freeze measurement and qualify rewards

Deliver an immutable experiment manifest containing checkpoint/tokenizer hashes,
evaluation revisions and example IDs, prompt/rendering settings, output budgets,
scorer/test-runtime identities, inspector settings, seeds, and source split hashes.
Use Result `b3aa8d49f01e48109740d77ce9e65a54` as the regeneration comparison
anchor and `7897177f551149ae93fe6dbb7a652eaa` for runtime repairs. Local supporting
artifacts live in `/work/dfm/smarteval/artifacts/`: `post-training-campaign-audit.json`,
`regeneration-paired-comparison.json`, and `regeneration-findings.json`.
These ignored artifacts/databases are not guaranteed to accompany a Git clone;
archive the manifest and required evidence before moving execution elsewhere.

Create a reviewed discrepancy ledger: scorer defect, reference ambiguity,
explicit format violation, semantic error, or unresolved. Prioritize translated
IFEval checks, HumanEval/32, import extraction, and disputed QA references.
Exclude unresolved examples from **training rewards**, while retaining their
original evaluation results and separately reporting their validity status.
Qualify verifiers on positive cases, single-fault counterexamples, and adversarial
outputs: repeated keywords, irrelevant yet valid JSON, correct initial calls
followed by garbage, and programs exploiting incomplete tests.

Freeze three disjoint populations: training, development/model selection, and
held-out confirmation. Deduplicate at source document, task/problem, paraphrase,
and preference-pair levels. Existing 100-example cohorts remain a longitudinal
regression panel; once repeatedly consulted they are not an untouched final test.
Add fresh confirmation examples before promoting a trained model.

**Exit gate:** reproducible baseline; discrepancy ledger; tested verifiers;
no detected leakage under the recorded checks; source/template qualification
complete. No unverified inspector verdict becomes an automatic reward.

## Phase 1 — build small, targeted data packs

Reuse the preparation/conversion mechanisms in the
[DFM8 post-training plan](/pages/dfm8-plan/dfm8-post-training-rl-subset.md)
and [transform/refine policy](/pages/data-mix-policy/post-training-transform-refine-mix.md).
Their inventories are candidates, not a fresh availability or quality audit.
Recheck files, provenance, licensing, current source policy, chosen/rejected
semantics, and actual rendered templates. Respect the latest
[DFM15-helpful source-selection decisions](/pages/dfm15-helpful.md) when drawing
from those mixtures; do not reintroduce excluded supervision through a legacy pack.

**Campaign-specific supersession, 2026-11-27:** the older DFM8 plan proposes
mining evaluation/smoke generations directly into preference pairs. For this
Mimir campaign, mine only *failure patterns*. Keep evaluated prompts, responses,
references, and close derivatives out of training. Generate independently sourced
analogues. The older plan remains a historical record, not authorization to
contaminate the evaluation panel.

Prepare four separately versioned packs:

- **Constraint/content pack:** independent EN/DA prompts combining 1–5 compatible
  constraints; correct concise answers; counterexamples violating one requirement;
  natural stopping and avoidance of padding/repetition.
- **Knowledge pack:** source-grounded EN/DA QA with entity/type annotations,
  accepted aliases, evidence provenance, and deliberately unanswerable controls.
  Distinguish missing knowledge from failure to use supplied evidence; report
  closed-book and evidence-provided results separately.
- **Tool pack:** correct calls, clarification/no-tool cases, missing arguments,
  multiple-call requirements, and negative examples with trailing garbage or loops.
  Use the pinned evaluated model's native tool contract, not an assumed template.
- **Danish editing pack:** independently reviewed minimal edits plus separate
  balanced acceptable/unacceptable classification. Split paired variants together;
  preserve semantic content and flag already-correct input. Do not use noisy
  linguistic-quality field labels as ground truth without review.

For production data reviews, use the existing
[shared audit pipeline](/pages/shared-audit-pipeline.md): non-thinking plain
accept/reject, at most one retry, durable journals. This is distinct from
KineticEval's multidimensional diagnostic inspector. KineticEval itself must
invoke that inspector; a coding agent must not manufacture its findings.

Proposed first integrated SFT pilot: **20,000 accepted examples**, stratified
approximately equally between English and Danish. Target shares of sampled
training tokens—not raw row counts—are 35% constraint/content, 25% knowledge,
20% tools, 10% Danish editing/classification, and 10% clean general/math/code
regression anchors. Check the realized language/token distribution and quality
before sampling; adjust caps explicitly rather than duplicating rare rows to
hit a quota. These allocations are hypotheses, not optimized proportions.

**Exit gate:** versioned manifests, actual token/length distributions, completed
review outcomes, zero known evaluation overlaps, and verified template/tool rendering.

## Phase 2 — isolated SFT pilots before an integrated mixture

| Arm | Starting point | Intervention | Purpose |
| --- | --- | --- | --- |
| B0 | Frozen Mimir v1.8 | None | Baseline |
| S1 | B0 | Constraint/content pack | Instruction and output control |
| S2 | B0 | Knowledge pack | Factual answer quality |
| S3 | B0 | Tool pack | Schema, arguments, termination |
| S4 | B0 | Danish editing/classification pack | Linguistic remediation |
| S5 | B0 | Proposed integrated mixture | Interaction and retention |

Keep every pilot at a predeclared token/optimizer-update budget, using smaller
pack subsets as needed; do not compare unequal training exposure as if it were
an isolated data effect. Hold architecture, context, tokenizer, serving template,
and evaluation decoding fixed. Qualify the supported SFT loss path first; choose
learning rate and checkpoint frequency on development data, then freeze them.
Do not assume full-parameter SFT and adapters are equivalent interventions.

First evaluate cheap deterministic development metrics and regression checks;
inspect representative successes, failures, and score/semantic disagreements.
Use KineticEval's cached generations for scorer-only changes and generate afresh
for changed model weights. Evaluate finalists on the full longitudinal 100-example
panels and fresh confirmation sets. Keep runtime/configuration ablations separate
from training arms, and pin model artifacts to unique output directories.

**Exit gate:** identify whether each pack improves its intended behavior without
unacceptable regression; select at most two candidates for the next phase.
Do not scale to a proposed 100,000-example mixture until the pilot passes.

## Phase 3 — preference optimization and verified RL

Start with **one** winning SFT checkpoint and compare matched continuation arms:
no further tuning, DPO-style preference optimization, and verifier-based RL where
supported. DPO is a preference-training alternative, not proof that an online RL
trainer already exists. Checkpoint/reference-policy handling, loss implementation,
rollout serving, and resume support require qualification before launch.

- DPO pairs must share the same prompt and differ in the targeted behavior.
  Include fluent but constraint-breaking negatives and correctly formatted but
  substantively wrong negatives. Audit preference direction and length bias.
- For RL, combine independently tested content/answer correctness, explicit
  constraint satisfaction, and whole-output validity. Log each component; do not
  let easy formatting points compensate for wrong content. Fix reward weights and
  anti-exploitation tests before the held-out comparison.
- Tool rewards must check the full trajectory, argument semantics, required call
  count, and termination. Use schema-valid wrong calls as counterexamples.
- Code/math rewards require clean references and sufficiently strong tests.
  Reserve independent hidden tests to detect reward exploitation. Preserve the
  source HRM benchmark as a separate comparison, including its known defects.
- Factual knowledge is not supplied by an RL reward. If verified QA SFT does not
  close the gap, propose a separate knowledge-focused continued-pretraining arm
  with a retention mixture and fresh baseline; do not silently fold it into S5.

Use at least two seeds for shortlisted training treatments where feasible;
report seed sensitivity rather than treating repeats from one checkpoint as
independent evidence. Expand compute only after reward quality and learning
curves justify it. Stop an arm if rewards rise while independent answer quality
falls, repetitive behavior increases, or valid-output diversity collapses.

## Phase 4 — confirmation and multilingual extension

Proposed development screening thresholds: at least **5 percentage points**
improvement in the targeted binary metric, or **25% relative reduction** in the
specified failure rate, with no more than **2 points** loss on an agreed EN/DA
retention metric. These are pilot screening rules, not statistical claims.
A 100-example panel cannot reliably establish a two-point non-regression bound.

Before promotion, size fresh confirmation sets from pilot variance and the
smallest practically useful effect. Use paired confidence intervals and a
predeclared non-inferiority margin; cluster repeated attempts by example and
report English and Danish separately. If uncertainty overlaps the decision
boundary, collect more confirmation evidence rather than declaring success.
Retain strict benchmark, semantic diagnostic, format, repetition/termination,
and scorer-disagreement measures side by side. Avoid a pooled mean across
incompatible tasks or duplicate protocols.

After EN/DA candidates pass, build language-stratified multilingual development
and confirmation sets, validate local-language constraints and references, and
reuse only interventions that transfer. Set exposure caps and retain EN/DA anchors.
Language expansion has no fixed ranking until those measurements exist.

## Execution, deliverables, and next actions

Training launches must follow the repository's
[training-continuity policy](/pages/training-continuity.md) and cooperative
scheduler plan, with artifact isolation, checkpoint/export identity, resource
preflight, and evaluation/offload/resume gates verified in advance. CPU scoring,
inspection, publication, and reports must not strand training behind GPU gates.
No running training is stopped or reprioritized by this document. Hardware/time
estimates follow checkpoint, data, and trainer qualification; none is promised here.

Maintain one experiment ledger with owner, arm/parent checkpoint, data hashes,
training tokens, seed, loss/hyperparameters, scheduler plan, effective model and
inspector settings, KineticEval run/Result IDs, costs, and promotion decision.
Keep historical failures and unsuccessful arms, including inspector retries.
Use KineticEval's corrected UCloud completion-budget mapping and streaming
support; record reasoning effort and validate final outputs, not just HTTP success.

Immediate backlog, in dependency order:

1. Pin the Mimir training checkpoint and export identity; archive the evaluation evidence.
2. Resolve or quarantine reward-critical scorer/reference discrepancies; freeze splits.
3. Inventory and re-audit candidate packs; build the independent 20K-example pilot manifest.
4. Qualify SFT and scheduler recovery on a small disposable job; prepare S1–S5 plans.
5. Run pilots, record paired development outcomes, and select candidates under frozen gates.
6. Qualify DPO/RL only for validated rewards; confirm finalists, then scope multilingual work.

Deliverables are the baseline/discrepancy packet, data manifests and audit ledger,
qualified training/evaluation plans, per-arm KineticEval Results, and a promotion
report explaining gains, regressions, uncertainty, and unresolved measurement issues.


## veRL preparation, 2026-11-27

The user selected veRL for RL preparation and requested reuse of our vLLM/
llama.cpp versions where appropriate. See [Mimir veRL preparation](mimir-verl-preparation.md)
for the pinned V1 source, exact baseline actor-weight conversion, CPU-tested
PrefixLM/reward helpers, candidate GRPO configuration and remaining gates.
Preparation can proceed in parallel; the phase0–2 data/reward/SFT-selection
gates remain in force. No RL run has been scheduled or launched.

## Faroese translation diagnostic, 2026-12-01

[Ten sampled duck-story translations](../../docs/reports/mimir_v18_fo_duck_10_rollouts_20261201.md)
all had language and meaning defects in provisional assistant-manual assessment.
This is one prompt at temperature 0.7/top-p 0.9, not ten independent tasks or a
native-speaker certification. It suggests vocabulary/grammar/fidelity weakness;
it does not prove a capability ceiling or that RL cannot help.

Recommendation, not an authorized training launch: first test supervised
adaptation using genuine Faroese target text and reviewed parallel data, then
compare the same SFT checkpoint with and without preference/RL training on
untouched multi-domain Faroese tasks. The queued native-FO-to-EN generation can
supply EN-to-FO supervision by reversing verified pairs, retaining authentic
Faroese targets. Paragraph translation additionally requires paragraph-aligned
examples; sentence pairs alone do not establish discourse competence. Keep this
inspected duck prompt and close derivatives out of training.

A Faroese reward needs separate language/grammar and source-fidelity checks;
a language-ID score or Danish-word blacklist is insufficient. Graded rewards
can distinguish imperfect candidates, but require validated discrimination.
Round-trip consistency alone does not establish idiomatic Faroese. RL may help
language choice and fidelity once reliable feedback exists; its value over SFT
is unmeasured here. [WALAR](https://arxiv.org/abs/2603.13045) reports low-resource
translation gains with alignment-aware rewards and failures from exploiting
quality-estimator weaknesses; it is supporting motivation, not Faroese/Mimir
validation. No RL job was launched for this diagnostic.

## Faroese checker as auxiliary reward, 2026-12-04

The Faroese Rættstavarin/Divvun checker is a concrete candidate for external
spelling and limited grammar feedback, beyond a generic language-ID reward.
The [University language-technology centre](https://mtd.setur.fo/en/resource/raettstavari/)
describes grammar coverage as a few contextual rules involving ð; do not assume
comprehensive Faroese grammar verification. [Divvun API documentation](https://divvun.github.io/divvun-api/)
describes machine-readable spelling/grammar results and local deployment. Live
Faroese API availability and scoring on our ten rollouts have not been tested.

Proposed use: qualify checker flags on authentic Faroese and known corruptions,
then use high-confidence error spans as an auxiliary reward alongside source
fidelity, completeness and repetition checks. Unknown names, productive compounds
and legitimate loans need special handling. No flags is not proof of correct
Faroese or faithful translation; count/rate rewards alone may favor deletion or
safe generic vocabulary. Compare SFT-only with SFT plus this feedback before
claiming benefit. This supplements the December 1 recommendation; no training
or checker-scoring job is launched by this note.

## Local checker verification and combined RL reward, 2026-12-04

**Supersedes the untested-local-checker status above:** Divvun is installed under
`/work/dfm/tools/divvun`; 54 local invocations across ten sampled translations,
the greedy output, the assistant translation and six constructed controls passed
execution, returned-text and UTF-16 span checks. [Full report and reward design](../../docs/reports/divvun_faroese_rollouts_20261204.md).
Full/spelling flags match on all ten samples (15–25 each; 10–20 excluding the
five Pip name flags). Grammar-only flags zero, but detects the explicit síggið
control. It flags badekar and misses hjelm in the mixed-language control; valid
words with wrong source meanings pass. Assistant prose is not a gold reference
and also receives flags. Do not apply suggestions blindly.

Propose frozen independent backtranslation (candidate only), direct source/target
LLM fidelity and target-language assessment, plus local Divvun as complementary
signals. Fidelity/completeness should limit the total; graded rewards preserve
learning signal among imperfect candidates. Qualify against deletion, padding,
source copying, wrong-language answers and plausible nonsense. Record overlapping
checks once, distinguish infrastructure failures, and retain every component.
No training or model-judge/backtranslation calls were launched. Reuse the pinned
local [veRL preparation](mimir-verl-preparation.md); its end-to-end integration
and GPU qualification remain unfinished.

## Online Faroese deployment comparison, 2026-12-04

Queried all three environments listed by the live Divvun web UI: stable, beta
and dev, using the same ten rollouts and three controls (39 successful calls).
Stable and beta return exactly the local full-checker error spans/codes on all
13 inputs. Suggestions can differ; this does not prove binary identity. Dev
matches except it omits the spelling flag on English `Control` in seed1001.
No online channel adds a grammatical error flag to these ten translations; all
detect the known síggið grammar control. No evidence of broader deployed grammar
coverage on this diagnostic. This is not exhaustive grammar equivalence.

The upstream grammar source remains focused on ð and related verb forms. Its
March19 change `33b1e60a3d94` adds an experimental tí→tíð rule with commit message
“ti-tid, funkar ikkje”; source presence is not deployment or validated coverage.
The noun-definiteness rule is explicitly disabled to avoid false alarms, and
quantifier/number sections are not evidence of enabled rules. Before extending,
review active rules rather than assuming section headings represent coverage.
Evidence, fetched front-end endpoint configuration, raw API results and normalized
comparison: `logs/analysis/divvun-faroese-20261204/online/`.

## Implemented local extensions and DaLA derivation, 2026-12-04

User authorized conservative grammar rules, general recurring-time expressions,
DaLA inspection and native adjective/noun agreement and case-government derivation.
Implementation: `post_training/faroese/`, `scripts/derive_faroese_dala_cg.py`,
`scripts/derive_faroese_dala_agreement.py`. [Review and measured results](../../docs/reports/faroese_dala_divvun_rules_20261204.md).
The wrapper preserves upstream, protects quoted/code spans for local rules,
checks UTF-16 offsets and groups overlaps. `--dala` enables the separately
compiled native CG extension. No production reward/promotion occurs.

Recurring-time determiners vary by noun: hvønn morgun/dag/seinnapart, hvørt
kvøld/ár, hvørja nátt/viku. Ambiguous nominative forms and noun forms are left
untouched. Reflexive checks require a third-person context; helm spelling is
separate. Native derivation contains three first-person checks and 1,985 attested
single-feature adjective/case mappings (not distinct grammatical principles).
On 32 DaLA corruptions, 16 flagged and zero of 32 originals flagged; development
samples only. Native rules add zero flags to the ten duck translations. Surface
rules produce nine findings across eight translations, with two newly detected
spans. Full defect recall is unknown. Tests and artifacts are in the report.

User explicitly leaves semantics to the LLM judge/backtranslation. Judge reverse
translation fidelity against the Faroese candidate first, without the original
English; then compare reconstructed to original English. An unreliable reverse
translation is an unresolved reward component, not evidence against the actor.
Keep native surface quality independent so backtranslation cannot conceal it.


## Gemma Faroese overall-quality judge diagnostic, 2026-12-04

User requested testing the live Gemma 4 26B A4B judge and authorized 128
parallel requests. [Diagnostic report](../../docs/reports/faroese_quality_judge_20261204.md)
records 89 texts × three repetitions, all 267 first responses valid. Existing
ports 8800–8807 were reused through `audit_pipeline.runtime`; no production
configuration changed. Frozen inputs and response receipts live in
`logs/analysis/faroese-quality-judge-20261204/`.

Scores are stable on 86/89 texts and all ten Mimir translations score 1–2/4.
However, clear erroneous `Eg hevur eina bók.` and `Hvert morgun lesur hon.`
receive 4/4 throughout; acceptable `Eg síggi eina bók.` receives 2/4. Among
32 provisional DaLA development pairs the original scores higher in 11,
equal in 19 and lower in two. These are not native-certified or independent
validation samples. Overall scoring is an auxiliary quality signal only;
it is not qualified as a standalone grammar gate or RL reward. A high score
must not override validated grammar findings. Evidence-based judging remains
an untested next diagnostic, not a proven remedy.


## Direct semantic judge diagnostic, 2026-12-04

Follow-up [semantic diagnostic](../../docs/reports/faroese_semantic_judge_20261204.md)
used the same Gemma servers and shared runtime: 34 examples × three repetitions,
102 valid first responses, all matching provisional assistant labels. Ten
controlled meaning mutations and all ten Mimir translations were rejected;
faithful controls including grammar-only errors were accepted. This supports
separating semantic fidelity from linguistic quality, not statistical
qualification. Controls are simple, the rollouts share one source, one faithful
control duplicates another, and no long faithful translations or diverse
paraphrases were tested. Backtranslation fidelity remains untested. No production
or RL reward change. Frozen evidence: `logs/analysis/faroese-semantic-judge-20261204/`.


## Backtranslation diagnostic, 2026-12-04

The earlier statement that backtranslation was untested is superseded by this
[112-call diagnostic](../../docs/reports/faroese_backtranslation_20261204.md).
Gemma 4 26B A4B translated 34 candidates with original English hidden, then
performed separate Faroese→English fidelity and English equivalence checks.
Same-model judgments are correlated, not independent. All ten deliberate false
repairs were rejected, but backtranslation itself mistranslated `í gjár`
(yesterday) as “into the gorge” (caught by fidelity) and `kálv` (calf) as
“cabbage” in seed1001 (missed by fidelity). The fidelity checker also rejected
a faithful short possession translation. Backtranslation cannot yet serve as a
trusted standalone reward. Unreliable reverse translations leave that component
unresolved; their errors must not be assigned to Mimir. No RL/production change.


## Reward calibration failed qualification, 2026-12-04

User authorized a small calibration dataset and reward test. The frozen v2
experiment contains 88 assistant-authored contrasts across eight story families,
four development and four held out. Labels are provisional, not native-speaker
gold. [Report](../../docs/reports/faroese_reward_calibration_20261204.md) and
[complete examples](../../docs/reports/faroese_reward_calibration_examples_20261204.md).
Artifacts: `logs/analysis/faroese-reward-calibration-v2-20261204/`. Preliminary
v1 remains preserved but was not scored; numeral mutations were reviewed before
freezing v2 and making any calls.

Tested the proposed semantic/grammar/overall-quality reward using Gemma,
conservative Divvun rule counts, negative-judgment evidence and verification.
Backtranslation remains weight zero. 648 model jobs required 659 actual requests;
six jobs remained invalid after bounded retry. No checker failed. All semantic
triplets agreed, demonstrating stability but not correctness. Same-model evidence
verification endorsed several erroneous lexical objections (including beiggja).
A systematic negation false accept survives all three repetitions. The earlier
short semantic diagnostic's perfect results must not be generalized to these
paragraphs.

No configuration in the 216-setting development grid met both targets. The
fallback selected semantic weight 0.6, overall-quality weight zero, stronger
normalized rule penalty and threshold 0.5. Development defects admitted fell
2/36→1/36, but clean withholding stayed 5/8. Frozen held-out results stayed at
4/36 defects admitted and 1/8 clean withheld; five cases unresolved. Corrected
versus grammar-error reward margins improved among resolved pairs, but longer
examples diluted penalties and whole-translation repetition escaped. Thus this
is a **failed calibration**, not an RL-ready reward or admission policy.

Implementation: `post_training/faroese/reward.py`; experiment scripts are linked
in the report. 71 reward/checker tests pass; restart replay preserved all completed
keys without new requests. A revision needs repetition contracts, non-dilutable
penalties for reliable grammar findings and better positive-semantic checks or
another bilingual judge, followed by newly frozen untouched families. Current
held-out failures are now development evidence. No veRL or production changes.


## Incremental rollout reward signal, 2026-12-04

User requested paired edits to actual rollouts, reconsidering the semantic cap
and normalizing penalties so individual fixes have value. The
[paired experiment](../../docs/reports/faroese_rollout_reward_pairs_20261204.md)
freezes 80 variants of the ten original Mimir stories and 70 contrasts, with
21 source obligations. This is one source and provisional assistant edits,
not independent or native-certified validation.

The current capped reward is −0.5 on all 65 resolved variants (15 unresolved),
so every resolved pair ties. An uncapped binary score still cannot value most
semantic repairs and can improve with output padding. A graded source-normalized
score instead counts failed source obligations and narrow grammar findings:
`R = .8*(1−2*E_s/21) + .2*(1−2*20*E_g/L_source) − .2*A − .2*P`.
Here source length is fixed (100 words), A is an unsupported-addition indicator,
and P is exact repeated-sentence fraction. This avoids numerical dilution by
candidate length and gives 0.0762 for a fully recognized fact repair and 0.08
for a weighted grammar repair, other judgments held constant. No admission
threshold or absolute error-free meaning is assigned to this scalar.

Observed corrective pairs: **34/40 increase, 3/40 decrease, 3/40 tie**; all ten
new-name corruptions reduce reward. Only 10/20 intended semantic target checks
themselves improve; collateral judgment changes and overlapping facts mean these
are failed-obligation units, not an independent root-error count. Normalization
alone did not prevent gaming: raw duplication increased scores in 9/10 cases.
Post-hoc exact semantic-input deduplication with reuse of identical judgments
and raw-output penalties fixed all ten duplication and ten once-versus-repeated
padding controls. This safeguard was tested on known cases, not a new held-out
sample. It remains vulnerable to untested paraphrased repetition and judge bias.

User explicitly noted that imperfect directional accuracy can still provide a
useful RL signal. Agreed: **promising for a controlled learning pilot** is a
different conclusion from passing an admission gate. This supersedes any blanket
inference that the earlier failed admission calibration makes the reward useless
for learning. Keep the two criteria separate; no RL launch was requested or done
in this test. The semantic cap should not flatten this experimental learning
signal. Future broader evaluation must measure policy exploitation and held-out
quality, rather than demanding perfect per-example reward labels.

Implementation: `post_training/faroese/dense_reward.py`; all artifacts and raw
votes: `logs/analysis/faroese-rollout-reward-pairs-v2-20261204/`. 6,579 jobs,
6,580 actual Gemma requests including retries, one unresolved evidence job;
all graded-obligation calls valid. 79 tests passed. No server, production data,
or veRL configuration changed. Backtranslation/overall-quality weights are zero.
