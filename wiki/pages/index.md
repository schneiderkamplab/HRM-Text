# Operational Knowledge and Plans

* [Prelude first 50K schedule](prelude-mimir-sft-50k-schedule.md) - Qualification, Micro handoff, checkpoint evaluations and continuation.
* [Prelude16-GPU16K qualification](prelude-mimir2-16k-qualification.md) - Verified memory and throughput without transformer checkpointing or forward resharding.
* [Prelude DFM15 SFT](prelude-dfm15-sft.md) - Unlooped one-epoch preparation, LR proposal and deferred four-pass middle-layer experiment.
* [Prelude evaluation analyses](prelude-dfm15-sft/) - Paired checkpoint comparisons.

* [Training continuity recovery journal](training-continuity-recovery-nov2026.md) - November checkpoint replays, node recovery and CPU verification fixes.

* [Faroese dataset inventory](faroese-datasets.md) - Translation pools, training mixture, generation collections and held-out evaluations.

* [Benchmaxxing done right](mimir-benchmax-c-hybrid.md) - Clean-parent hybrid GRPO and zero-reward SFT on C with A and B held out.
* [Mimir BenchMax C](mimir-benchmax-c.md) - Disjoint production-task training data and quality checks.
* [Mimir BenchMax C follow-up audits](mimir-benchmax-c-audits.md) - Source repairs and semantic checks.
* [Mimir BenchMax C generative tasks](mimir-benchmax-c-generative.md) - Danish idiom and summary verification.
* [Mimir BenchMax C reasoning audits](mimir-benchmax-c-reasoning.md) - Science, logic and math verification.
* [Mimir BenchMax C reading comprehension](mimir-benchmax-c-reading.md) - Multilingual source excerpts and quality review.
* [Mimir BenchMax C verification](mimir-benchmax-c-verification.md) - Projection and manifest integrity.
* [Mimir BenchMax C repairs](mimir-benchmax-c-repairs.md) - Source checks and manual repairs.
* [Mimir BenchMax C localization](mimir-benchmax-c-localization.md) - Nordic math and remaining quality checks.
* [Mimir BenchMax C rechecks](mimir-benchmax-c-rechecks.md) - Revised candidates and production task coverage from round 41.
* [Mimir BenchMax C candidate review](mimir-benchmax-c-candidate-review.md) - Danish citizenship evidence and generation checks from round 55.
* [Mimir BenchMax C generation yield](mimir-benchmax-c-yield.md) - Paired trials and Danish passage coverage.
* [Mimir BenchMax C instruction coverage](mimir-benchmax-c-instructions.md) - Round 67 verification and Icelandic instruction review.
* [Mimir BenchMax C multilingual review](mimir-benchmax-c-multilingual.md) - Round 74 and multilingual rewrites.
* [Mimir BenchMax C placement review](mimir-benchmax-c-placement.md) - Coverage after round 80.
* [Mimir BenchMax C source recovery](mimir-benchmax-c-recovery.md) - Source and instruction recovery after round 85.
* [Mimir BenchMax C round 103 review](mimir-benchmax-c-round103.md) - New questions and overlap screening.
* [Mimir BenchMax C round 110 review](mimir-benchmax-c-round110.md) - Candidate review and protection of verified assignments.
* [Mimir BenchMax C round 120 review](mimir-benchmax-c-round120.md) - Semantic refresh throughput and registration checks.
* [Mimir BenchMax C round 133 review](mimir-benchmax-c-round133.md) - Nordic translations and MMLU-Pro publication checks.
* [Mimir BenchMax C round 140 review](mimir-benchmax-c-round140.md) - MMLU-Pro review trials and publication rates from round 140.
* [Mimir BenchMax C round 155 review](mimir-benchmax-c-round155.md) - Parallel semantic matching and publication proof comparisons.
* [Mimir BenchMax C round 180 review](mimir-benchmax-c-round180.md) - Combined science publication and English logic trials.
* [Mimir BenchMax C round 201 review](mimir-benchmax-c-round201.md) - BoolQ reserve and publication receipts.
* [Mimir BenchMax C round 218 review](mimir-benchmax-c-round218.md) - Nordic math verification, BBH prompt assembly and screening performance.
* [Mimir BenchMax C round 228 review](mimir-benchmax-c-round228.md) - Translation coverage, recovery after restart and independent pronoun reviews.
* [Mimir BenchMax C round 240 review](mimir-benchmax-c-round240.md) - Danish citizenship, Nordic math and parallel review throughput.
* [Mimir BenchMax C round 248 review](mimir-benchmax-c-round248.md) - SAT math, parallel screening and publication staging.
* [Mimir BenchMax C round 209 review](mimir-benchmax-c-round209.md) - BBH translation checks and consolidated publication.
* [Mimir BenchMax C round 116 review](mimir-benchmax-c-round116.md) - MMLU registration and English logical reasoning reviews.
* [Mimir BenchMax C round 95 review](mimir-benchmax-c-round95.md) - Quantitative item verification and production coverage.
* [Mimir BenchMax C round 90 review](mimir-benchmax-c-round90.md) - Multilingual instruction repairs and subsequent coverage.
* [Mimir BenchMax C generation trials](mimir-benchmax-c-generation-trials.md) - Generation quality experiments, candidate screening and coverage from round 48.
* [Mimir BenchMax campaign](mimir-benchmax.md) - Benchmark-exposed GRPO, split decisions, survey and Run A evidence.
* [Mimir veRL preparation](mimir-verl-preparation.md) - Pinned RL preparation, actor weights, PrefixLM/reward tests and integration gates.

* [Mimir v1.8 Post-Training Plan](mimir-v1.8-post-training-plan.md) - Evidence-led EN/DA SFT, preference/RL pilots, promotion gates, and later multilingual expansion.

* [Weekend readiness, November 21](weekend-readiness-20261121.md) - Two-node continuity checks and verified Mimir recovery fix.

* [Checkpoint evaluation windows](checkpoint-evaluation-windows.md) - Per-checkpoint deadlines, explicit boundary repairs and restarting Rich monitor.

* [GLM GPU Handoff](dfm16-glm-handoff.md) - Automatic eight-GPU GLM deployment alongside Odin when GPUs are free.
* [Full-scale English SimpleStories](dfm16-english-fullscale.md) - Running 502K-source campaign; approximate 300K accepted aim and combined GPU audit.
* [English SimpleStories Production](dfm16-english-production.md) - Authorized English rollout, running batch and outstanding audit configuration.
* [SimpleStories Staged Generation](dfm16-staged-stories.md) - Controlled stages, matched generators, and independent language qualification.

* [Historical SimpleStories Judge Studies](dfm16-story-calibration-history.md) - Preserved prose and multiview comparisons.
* [SimpleStories Role and Source Pilot](dfm16-role-source-pilot.md) - Matched judge controls and original/cleaned seed generation.
* [SimpleStories Context Calibration](dfm16-story-calibration.md) - Completed failed development policies and diagnostic repairs; production held.

* [DFM16 Additional Source Review](dfm16-additional-source-review.md) - Public model recipes, new candidate datasets, and multilingual SimpleStories SFT options.

* [DFM1-15 Decision Dataset Assessment](decision-datasets.md) - Systematic source inventory, bounded-choice conversion opportunities, label reliability and safeguards.
* [Decision Dataset Source Tables](decision-datasets/) - Detailed historical and multilingual source coverage, conversion recipes and source ledger.

* [DFM15 Metadata Routing Sidecar](dfm15-metadata-routing-sidecar.md) - CPU-only exact-provenance category builder and epoch-zero census; publication blocked by incomplete source ownership.

* [XL Andersen Evaluation Backfill](andersen-xl-evaluation-backfill.md) - Main-line checkpoint inventory and missing validation-split prerequisites.
* [Cooperative CUDA Suspension](cooperative-cuda-suspension.md) - Isolated prototype, atomic-file handshake, recovery controller and parity evidence.

* [Training Continuity](training-continuity.md) - Mandatory failure-tolerant evaluation handoffs and administrative-lock discipline.

* [DFM14/DFM15 Evaluation Baseline](dfm14-evaluation-baseline.md) - Required inherited suites, all-50-language coverage, Andersen and versioned additions.
* [DFM14 Evaluation Inventory](dfm14-evaluation-inventory.md) - Exact benchmark names and shard counts for campaign reconciliation.

* [Shared Audit Pipeline](shared-audit-pipeline.md) - Reusable continuous scheduling and minimal non-thinking accept/reject reviews.

* [DFM14 Additional Instructions](dfm14-additional-instruction-candidates.md) - New language-specific leads versus already registered multilingual sources.

* [DFM14 BAAI Access](dfm14-baai-access.md) - Verified gated-source access, candidate counts and source-selection boundaries.

* [European multilingual knowledge evaluations](european-knowledge-evaluations.md) - All-locale EU-MMLU and 50 First Facts.
* [DFM13 Multilingual Evaluation Preparation](dfm13-multilingual-evaluation.md) - Verified heldout tasks, EuroEval availability and new34-language averages.

* [DFM13 Evaluation Expansion](dfm13-evaluation-expansion.md) - Talemaader rejudging, new-language baseline scheduling, and held-out DaLA coverage audit.

* [New Language Expansion Recipe](new-language-expansion-playbook.md) - Six-component recipe, exact sizing bases, audit/repair gates and sharded bottleneck-resistant execution.

* [DFM13 Parallel Verification](dfm13-parallel-verification.md) - Thirty-two source workers, restart receipts and single-writer publication.
* [XL Non-Eager Evaluation Capacity](xl-non-eager-eval-capacity.md) - Bounded real-prompt eight-GPU capacity measurement, no W&B or plan changes.
* [DFM13 XL 3150K Handoff](dfm13-xl-3150k-handoff.md) - Verified-sample gate and CPU-only exact budget preparation; not an activated training switch.
* [DFM14 Plan](dfm14-plan.md) - Sixteen-language expansion and research scope; no changes to current DFM13 assembly.
* [DFM15 Plan](dfm15-plan.md) - Native reasoning and direct-answer supervision; serial HF-only DFM1-15 rebuild statuses; DFM14 remains unchanged.
* [DFM14 XL 3250K Handoff](dfm14-xl-3250k-handoff.md) - Verified-transfer gate, exact one-pass packing and steady-LR continuation on the original XL run.
* [DFM14 CPU Release](dfm14-cpu-release.md) - Accepted-only exports, publication, sampling and the 900K XXL-wide handoff gate.
* [DFM14 Remote Production Handoff](dfm14-remote-production-handoff.md) - Transfer inputs, implementation order and isolation from live DFM13 training.
* [DFM14 Non-DaLA Startup](dfm14-non-dala-startup.md) - Local readiness, code hazards and staged implementation without waiting on DaLA.
* [DFM14 Curated CPU Audit Handoff](dfm14-curated-cpu-audit.md) - Final instruction/grounding inventory, calibration requests and GPU admission gates.
* [DFM14 Additions and Translation Expansion](dfm14-additions-audit-expansion.md) - Audit submissions, translation gaps, knowledge preparation and calibration blockers.
* [DFM14 Production Estimate](dfm14-production-estimate.md) - Volume-dependent time budget based on previous generation and audit measurements.
* [DFM14 Language Source Readiness](dfm14-language-source-readiness.md) - Concrete instruction/text candidates and preparation gaps for ten main and six smaller European languages.

* [DFM14 Knowledge and Commonsense Sources](dfm14-knowledge-commonsense.md) - English enrichment candidates, Japanese research and inherited-source checks.

* [DFM14 Language Priorities](dfm14-language-priorities.md) - Missing-language shortlist, source/eval readiness and qualified MMLU/ARC-C transfer expectations.

* [Potential DFM14 Additions](dfm14-potential-additions.md) - Prioritized Dyna source candidates, replacement policies and resolved Faroese generation shortfall.

* [DynaWord and DynaInstruct Update Scan](dyna-source-updates-20261005.md) - Pinned inventory comparison and prioritized new-source recommendations.
* [October 27 Dyna Refresh](dyna-source-updates-20261027.md) - New Nordic grounding sources, unchanged instruction collections and Polish replacement warnings.

* [DaLA Audit SQLite Throughput](dfm13-dala-db-throughput.md) - Tested opt-in batching and memory/reporting improvements, parent-owned deployment.

* [Baltic Disconnect Diagnosis](dfm13-baltic-disconnect-diagnosis.md) - Inherited pacing, pre-header failures, keepalive mismatch and health-preserving recommendations.

* [Fars Final Strict Audit](dfm13-fars-final-strict-audit.md) - Failed one-shot source-fidelity gate and final exclusion of Persian summary components.

* [Baltic Semantic Reviewer Calibration](dfm13-baltic-semantic-review-calibration.md) - Bounded reviewer comparison, separate contract failures and false-accept deployment hold.

* [DFM13 Completion Status](dfm13-completion-status.md) - Finished-additions assembly and remaining audits, synthetic production, source holds and publication gaps.

* [DFM13 DaLA Compact Finalization](dfm13-dala-compact-finalization.md) - Terminal accepted subsets, frozen audit evidence and train-only CPU tokenization.

* [DFM13 DaLA V2 Audit Inventory](dfm13-dala-v2-audit-inventory.md) - Frozen26-language candidate exports, split counts and compact review contracts.
* [DFM13 DaLA Pair Audit](dfm13-dala-pair-audit.md) - Bounded full-pool batch client, canonical pair deduplication and source-preserving LA/GEC decisions.

* [DFM13 Local Wave Integration](dfm13-local-wave-integration.md) - CPU tokenization of quota-held accepted packages, separate from canonical publication.

* [Language Extension Waves](language-extension-waves.md) - Membership of waves 0-4 and the shared translation, instruction, transformation and DaLA recipe.
* [Fourth Language Extension Sources](fourth-language-extension-wave.md) - Eleven-language parallel/text/SFT research, Persian pointers and source-specific gates.
* [Fourth Wave Operational History](fourth-wave-operational-history.md) - Dated preparation, audit, repair and release observations moved from the source assessment.
* [DFM13 Wave Synthetic Calibration](dfm13-wave-synthetic-calibration.md) - Synthetic quality controls, source allocation and production-path probes.
* [DFM13 Source7 26B Calibration](dfm13-source7-26b.md) - Completed source-preserving seven-case probe and independent findings.
* [DFM13 Compact LV Fars Finalization](dfm13-compact-lv-fars-finalization.md) - Exact-hash accepted staging and source-fidelity publication gates.
* [DFM13 Baltic Compact Production](dfm13-baltic-compact-production.md) - Authorized70K-per-language26B successor, shared128/server budget and preserved holds.
* [Baltic To Wave4 Synthetic Handoff](dfm13-baltic-wave4-handoff.md) - Guarded140K-to-770K sequential generation/audit queue and explicit failure blockers.
* [W4 CPU Recovery and XL Resume](dfm13-wave4-xl-resume.md) - Final recovery policy, cancelled top-up, owned-server release and same-plan DFM12 resume.
* [DFM13 Inherited DFM12 Base Readiness](dfm13-inherited-base-readiness.md) - Base integrity, raw OpenHermes exclusion, and later inventory reconciliation gaps.
* [DFM13 Generation Constraints](dfm13-generation-constraints.md) - Model-neutral generation rules, compact audit adapter and preserved preparation history.

* [DFM13 Lithuanian and Latvian Sources](dfm13-baltic-language-sources.md) - Text, SFT and translation shortlist; DaLA remains separately owned.
* [DFM13 Baltic Publication Rights](dfm13-baltic-publication-rights.md) - Pinned P3 constituent terms, BLKT license partitions and Lithuanian summary privacy gates.
* [Baltic FinePDF and Europarl Rights](dfm13-baltic-finepdf-europarl-rights.md) - Exact-document FinePDF releases and unresolved Europarl excerpt/adaptation scope.
* [Baltic 31B Fresh Twelve Review](dfm13-baltic-gemma31-fresh12-review.md) - Independent paired content review, schema failures and judge limitations.
* [Latvian P3 Rights-Separated Export](dfm13-latvian-p3-export.md) - Review-only CC BY/CC BY-SA partitions, immutable ledger snapshots and terminal repair/re-audit refresh.

* [DFM13 RepoChat Full Campaign](dfm13-repochat-full-campaign.md) - Whole-source native trajectories and automatic bounded technical follow-up.

* [DFM13 Dataset Additions](dfm13-plan.md) - Vote-selected AI-Arenaen chats and incremental source preparation.
* [DFM13 Verified Additions Assembly](dfm13-verified-additions-assembly.md) - Explicit base references, completed wave snapshot, token-count bases and remaining non-wave adapters; no epoch sampling.
* [DFM13 jjzha Native Additions and Audit](dfm13-jjzha-native-additions.md) - Train-only structured conversions, IMDb sampling and full CroCo audit clients.
* [DFM13 Pending Arena Preparation](dfm13-pending-arena-preparation.md) - Local-only preferred-target audit candidates, source pins, duplicate ledgers and remaining coverage gaps.
* [DFM13 Arena Quality Review](dfm13-arena-quality-review.md) - Preferred-response samples and retrieval/tool-context feasibility.
* [DFM13 Search Reviewer Controls](dfm13-search-reviewer-controls.md) - Decoder recovery and bounded factual calibration on saved answers.
* [DFM13 Search Parallel Budget Recovery](dfm13-search-parallel-budget-recovery.md) - Paid-call ceiling, provider failures and cached-only recovery.
* [DFM13 RepoChat Reviewer Calibration](dfm13-repochat-reviewer-calibration.md) - Frozen-answer reviewer controls, trajectory gaps, and scale readiness.
* [DFM13 Preferred Arena Bulk Audit](dfm13-arena-bulk-audit.md) - Authorized triage, disconnect recovery and residual semantic risks.
* [DFM13 Arena Calibrations](dfm13-arena-calibration.md) - Shared GPU servers, XL pause/resume and 1000/100/100 audit/trajectory pilots.
* [DFM13 Arena Reviewer V4](dfm13-arena-reviewer-v4.md) - Reviewer implementation and frozen semantic calibration experiments.

* [DFM12 Multilingual EuroEval Registry](dfm12-euroeval-multilingual-registry.md) - Nineteen-language task coverage, cached-runtime access checks and benchmark contamination cautions.

* [DFM12 Audit Client Throughput](dfm12-audit-client-throughput.md) - HTTP-pool feeding investigation and runtime verification.

* [EMA Stochastic Review Handoff](dfm12-identity-stochastic-review.md) - Partial semantic review, targeted final-only SFT exports, parent packer verification and exposure/EMA readiness decisions.

* [EMA Identity Preferences](dfm12-identity-ema-preferences.md) - Full latest EMA review, final-only SFT/DPO exports and fail-closed pilot-dependent sampling queue.

* [DFM12 European CPU Preparation](dfm12-european-cpu-preparation.md) - Incremental screening, replenishment, evidence and audit queue ownership.

* [DFM12 Second European Language Wave](dfm12-european-expansion.md) - Twelve new languages, shared CPU preparation, TrustLLM answers and OPUS mesh.
* [DFM12 European Synthetic Production](dfm12-european-synthetic-production.md) - Twelve-language synthetic generation/audit targets, supply tiers and isolated execution.
* [Identity Full Evaluation Recovery](dfm12-identity-full-eval-recovery.md) - Final EMA checkpoint archive-path repair and W&B completeness verification.
* [Identity Versus Epoch 10](dfm12-identity-epoch10-comparison.md) - Suite changes, protocol failures, and temporary campaign pause.
* [Joint Nineteen-Language Production](dfm12-joint-synthetic-production.md) - Shared scheduling with preserved campaign ledgers and 512-client endpoint ceilings.
* [Identity EuroEval Regression Review](dfm12-identity-euroeval-regression-review.md) - Four largest declines and the tokenizer confound.
* [DFM12 Multilingual Reviewer Calibration](dfm12-multilingual-calibration.md) - Diagnostic controls and reviewer startup calibration.
* [DFM12 Multilingual Infrastructure Retry](dfm12-multilingual-infrastructure-retry.md) - Stage-aware quarantined transport retries, bounded ownership and half-GPU memory guard.
* [DFM12 Indexed Multilingual Review Contract](dfm12-multilingual-indexed-review.md) - New opt-in bounded evidence IDs, precise structural errors and CPU calibration preflight.
* [Multilingual Contract Repair and Recalibration](dfm12-multilingual-contract-calibration.md) - New generation/reviewer contracts and isolated post-retry calibration.
* [Multilingual Calibration V6 Client](dfm12-multilingual-calibration-v6.md) - Pinned pilot execution, results, and infrastructure recovery.
* [Generation Grammar Diagnosis](dfm12-generation-grammar-diagnosis.md) - Streaming evidence of compact-grammar content failures and expensive token masks.
* [Native-Schema 35K Pilot](dfm12-multilingual-native-pilot.md) - Authorized seven-language pilot, retained strict contracts and borrowed-server ownership.
* [Multilingual Quarter Production](dfm12-multilingual-quarter-production.md) - Accepted-row targets, broad source pools and resumable production ownership.
* [Multilingual Production Outage Recovery](dfm12-multilingual-outage-recovery.md) - Infrastructure-only replay with preserved generation, immutable failure archives and transactional quota safety.
* [21-Language Identity Extension](dfm12-identity-multilingual-extension.md) - CPU-prepared accepted-quota queue, corrected retained inventory and explicit coordination gate.
* [Non-Tool Generation Contract V4](dfm12-multilingual-generation-v4.md) - Strict raw JSON, escape-aware grammar, turn pairs and CPU Gemma context checks.
* [Native Multilingual Tool Dialogue Contract](dfm12-multilingual-tool-dialogue.md) - Opt-in v4 subtype schemas, canonical argument grounding and CPU-tested Gemma-native tool rendering.

* [DFM12 Multilingual Extension Plan](dfm12-multilingual-extension-plan.md) - 42 proposed datasets, language targets and cost estimates.
* [DFM12 Diagnostic Server](dfm12-diagnostic-server.md) - Bounded TP2 headroom server, exact-process cleanup and diagnostic endpoint.
* [DFM12 Multilingual Reviewer Calibration](dfm12-multilingual-calibration.md) - Diagnostic controls, heldout splits and actual Gemma review rendering inspection.
* [European Language Expansion Ranking](european-language-expansion-ranking.md) - Five-axis prioritization of 28 additional languages.
* [DFM12 Missing Instruction Candidates](dfm12-missed-instruction-candidates.md) - Additional existing-language SFT, native prompt seeds, duplicates and quality holds.
* [Portuguese Variant Reassessment](portuguese-expansion-reassessment.md) - AMALIA/GigaVerbo-v2 supply and remaining variant-specific DaLA gates.
* [Joint European Language Priorities](european-language-expansion-joint-priorities.md) - Combined broad-training and DaLA correction-readiness recommendations.
* [European Language Expansion Sources](european-language-expansion-sources.md) - HF source IDs, per-language supply and quality caveats.

* [Mimir Training Corpus Collections](mimir-training-corpus-collections.md) - Public DFM8 and DFM11 Hub memberships.

* [DFM12 audit readiness](dfm12-audit-readiness.md)
* [DFM12 Export Orchestration](dfm12-export-orchestration.md) - Accepted-only publication and completion handoff.
* [DFM12 Identity Export](dfm12-identity-export.md) - Audited identity packages and provenance validation.
* [DFM12 DA/EN Identity Extension](dfm12-identity-extension.md) - Original-preserving expansion with 500 new training and 50 held-out conversations per language.
* [DFM12 Second Identity Interlude](dfm12-identity-continuation.md) - Fresh-cursor continuation, non-EMA assessment and bounded full-suite approval gate.
* [DFM12 Third Identity Evaluation](dfm12-identity-evaluation-v3.md) - Fresh-holdout pins, old-heldout development policy, and review-required operational completion.
* [DFM12 Eight-GPU Identity Evaluation](dfm12-identity-evaluation-v4.md) - Whole-conversation dynamic sharding, atomic merge checks, and corrected-corpus review gate.
* [Sealed Identity Composition EMA Evaluation](dfm12-identity-composition-evaluation.md) - Pinned composition holdout, post-training EMA verification, bounded GPU memory and mandatory manual semantic review.
* [DFM12 Scoped Inclusion Audits](dfm12-scoped-inclusion-audits.md) - Isolated Scandi, NorQuAD and FLEURS audit queues.
* [DFM12 token accounting](dfm12-token-accounting.md)
* [DFM12 additional DaLA registration](dfm12-dala-registration.md)

* [DFM11 Nemotron Assessment History](dfm11-nemotron-history.md) - Superseded proposal retained during origin/local reconciliation.

## Operations

* [DFM13 Local Transfer and Build](dfm13-local-build.md) - Remote admitted additions and frozen DFM12 inheritance, tokenization and three-epoch sampling.

* [Mimir v1.5 Model Card](mimir-v1-5-model-card.md) - Published comparison and training-data provenance with checkpoint identities.

* [Mimir checkpoint evaluation archive](mimir-checkpoint-evaluation-archive.md) - Release coverage and recovery sources.
* [Benchmark Charts](benchmark-charts.md) - Tracked chart builders, score snapshot, and historical chart definitions. [Sections](benchmark-charts/)

* [Current State](current-state.md) - Local repository state, active operations, and verified commands.
* [Open Issues](open-issues.md) - Known blockers, risks, and future improvements.

## Data Policies and Pipeline

* [DFM12 Paragraph Repair](dfm12-paragraph-repair.md) - Pinned boundary diagnostics and isolated, bounded CPU paragraph recovery.

* [Data Mix Policy](data-mix-policy.md) - Dataset inclusion, licensing, provenance, and privacy policy.
* [Source Filtering](source-filtering.md) - Filtering rules applied before conversion and tokenization.
* [DFM9 Copyright and EU TDM Review](dfm9-copyright-tdm-review.md) - Token-reconciled source-level rights classification and Article 3/4 conditions.
* [DFM9 Article 3 Boundary Accounting](dfm9-article3-boundary-accounting.md) - Narrow component estimate, provenance-split triage, and no-override counterfactual.
* [DFM9 Memorisation Source-Text Plan](dfm9-memorisation-source-text-plan.md) - Deduplicated original-source cohorts grouped by legal basis for extraction testing.
* [DFM9 Source-Rights LaTeX Appendix](dfm9-source-rights-latex-appendix.md) - Deterministic linked appendix tables generated from the copyright register and provenance DAG.
* [Apertus Copyright Boundary Decomposition](apertus-copyright-boundary-decomposition.md) - Component and row-group findings for SmolTalk, OpenHermes, MoT, LongAlign, and EuroBlocks.
* [Download, Convert, Tokenize, Sample](download-convert-tokenize.md) - Data-pipeline runbook.

## Dataset and Training Plans

* [DFM6 Plan](dfm6-plan.md) - DFM6 data, training, and evaluation decisions.
* [DFM7 Plan](dfm7-plan.md) - DFM7 data, training, and evaluation decisions.
* [DFM8 Plan](dfm8-plan.md) - DFM8 dataset, synthesis, post-training, and execution plan.
* [DFM9 Plan](dfm9-plan.md) - DFM9 factual-knowledge, code, and instruction expansion.
* [DFM9 Plan Concepts](dfm9-plan/) - Focused DFM9 measurements, implementation records, and continuation operations.
* [DFM10 Plan](dfm10-plan.md) - DFM9 plus train-only Andersen and Alexandra Institute additions.
* [DFM11 Plan](dfm11-plan.md) - Deferred task-aware quality repairs from the frozen DFM10 residual audit.
* [DFM11 Post-Training Subset](dfm11-post-plan.md) - Built quality-weighted behavior mix with 33% broad capability anchors.
* [DFM11 Portability and Bootstrap](dfm11-portability.md) - Machine-to-machine corpus transfer and reproducible rebuild requirements.
* [DFM11 Folketing Error-Correction Repair](dfm11-folketing-error-correction.md) - Deterministic rebuild, task-aware full audit, and rejection-removing finalization.
* [DFM11 Mathagentic Export Packages](dfm11-mathagentic-exports.md) - Audited Python and verified Prolog arithmetic tool-use upload staging.
* [DFM11 FineInstructions Grounded Chats](dfm11-fineinstructions-grounded-chats.md) - Balanced bilingual chat generation, finalization, and extension policy.
* [DFM11 Koolbardi Integration](dfm11-koolbardi-integration.md) - Final bilingual controlled release, Hub publication, validation, and DFM11 admission.
* [Koolbardi Bilingual Synthesis Runbook](koolbardi-runbook.md) - Install, run, monitor, recover, and finalize the resumable Gemma-native Magpie pipeline.
* [DFM11 FineInstructions Runbook](dfm11-fineinstructions-runbook.md) - Approved-source manifests, extraction, retrieval, generation, and admission procedure for the DFM-owned FineInstructions pipeline.
* [DFM10 Publication and Sampling State](dfm10-publication-state.md) - Final 72-package Hub inventory, sampled corpus, and transfer state.
* [DFM10 XL Epoch-9 Continuation](dfm10-xl-epoch9-continuation.md) - Exact DFM9 endpoint resume into DFM10 and 50K evaluation campaign.
* [DFM10 Medical Data Plan](dfm10-medical-data-plan.md) - License-gated Danish and English medical training and evaluation candidates.
* [DFM10 Persona and Domsdatabasen Chats](dfm10-persona-doms-chats.md) - Audited Danish multi-turn generation runbook.
* [Long-Context Dataset Inventory](long-context-dataset-inventory.md) - Training candidates, project-derived sources, and evaluation-only corpora for 8K, 16K, and 32K stages.
* [DFM10 OpenStax Grounded SFT](dfm10-openstax-sft.md) - Audited derivative SFT from immutable historical CC BY artifacts and its DFM10 production gate.
* [DFM10 Open Grounded Chats](dfm10-open-grounded-chats.md) - Danish Wikipedia and OpenStax multi-turn grounded-chat production with assistant-turn size gates.
* [Open Book Corpus Candidates](open-book-corpus-candidates.md) - Ranked open-book sources, existing overlap, and provenance-preserving admission gates.
* [Danish Corpus Expansion Candidates](danish-corpus-expansion-candidates.md) - Andersen/DSL candidates, the current DynaWord delta, and a license-first Tidsskrift.dk expansion design.
* [Danish Research Data Landscape](danish-research-data-landscape.md) - Ranked NLP, linguistics, historical-text, archive, and digital-humanities sources with overlap and rights gates.
* [DFM10 Production Replacement Inventory](dfm10-repaired-datasets.md) - Exact original and repaired row/token totals for all disabled inherited sources.
* [DFM10 Source Quality Audit](dfm10-source-quality-audit.md) - Deterministic E4B inspection of every inherited and new DFM10 source.
* [DFM10 Residual Quality-Audit Queue](dfm10-residual-quality-audit-queue.md) - Ordered post-reconciliation audits over active tokenized and pending package representations.
* [DFM10 Final Source Reconciliation](dfm10-final-source-reconciliation.md) - Explicit Repair/Filter decisions and production sampling gates.
* [DFM10 Danish Hub Gap Integration](dfm10-danish-hf-gap-integration-plan.md) - Concrete duplicate cleanup and admission plan for newly identified alignment, preference, persona, and legal sources.
* [DFM10 Hugging Face Export Staging](dfm10-hf-export-staging.md) - Upload-ready local packages, inherited Hub availability, and redistribution boundaries.
* [Mimir v1 Evaluation Gap Analysis](mimir-v1-evaluation-gap-analysis.md) - Subject-level and cross-suite gaps in the DFM8 XL 1,650,000-step checkpoint, with targeted data-generation priorities.
* [Mimir Benchmark Data Priorities](mimir-benchmark-data-priorities.md) - Marginal curation and generation priorities for standard reasoning, commonsense, reading-comprehension, and instruction-following benchmarks after the expanded Mimir integration.
* [Mimir Benchmark Campaign Runbook](mimir-benchmark-campaign-runbook.md) - Reproducible request preparation, deterministic verification, shared GPU queue, and recovery procedure for the IFEval, BoolQ, DROP, and event/coreference campaigns.
* [DFM10 Danish University Portals Repair](dfm10-danish-university-portals-repair.md) - Full-corpus structural filtering and E4B audit of the Danish university-portals source.
* [DFM10 DynaWord Instruction Repair](dfm10-dynaword-instruct-repair.md) - Full-row audit and prompt-only repair of four Danish DynaWord instruction sources.
* [DFM10 Danish Corpus Expansion](dfm10-danish-corpus-expansion.md) - License-gated Tidsskrift harvesting, DynaWord transformation candidates, and DSL lexical SFT.
* [DFM10 OPUS DA-EN Quality Repair](dfm10-opus-da-en-repair.md) - Scalable language, direction, and bitext-alignment filtering for permissive OPUS pairs.
* [DFM10 DOLCI Tool Use Repair](dfm10-dolci-tool-use-repair.md) - Native Gemma call/result reconstruction and validation for DOLCI tool trajectories.
* [DFM10 GovReport Repair](dfm10-govreport-repair.md) - Complete-report 4K summarization conversion and grounding audit.
* [DFM10 WikiCatSum Repair](dfm10-wiki-cat-sum-repair.md) - Evidence-selected WikiCatSum rebuilding and row-level grounding filtering.
* [DFM10 NordjyllandNews Repair](dfm10-nordjylland-news-repair.md) - Headline-aware conversion and full-corpus grounding filter.
* [DFM10 DST Table Prompts Repair](dfm10-dst-table-prompts-repair.md) - Exact table extraction, target cleanup, and exhaustive grounding filter.
* [DFM10 Danmarks Statistik BT Repair](dfm10-danmarks-statistik-repair.md) - Answer-matched prompt regeneration and strict full-corpus coherence filtering.
* [Original L Reproduction](original-l-reproduction.md) - Sapient original-mix L reproduction runbook.

## Model and Runtime

* [DFM12 Dataset Plan](dfm12-plan.md) - DaLA and multilingual additions; final sampling deferred.
* [DFM12 Addition Status](dfm12-status.md) - Dataset-by-dataset status of identity, instructions, transformations and translations.
* [DFM12 Training Composition Report](dfm12-training-composition-report.md) - Language/task token accounting and corruption-statistics evidence boundaries.
* [XL DFM12 Epoch 11 Without Identity](dfm12-xl-epoch11-noidentity.md) - Original XL continuation, one-epoch sampling, exact LR boundaries and gated training/evaluation schedule.
* [DFM12 Identity Generation](dfm12-identity-generation.md) - Nine-language generation, pinned training template, recovery and pilot audit gates.
* [DFM12 Paragraph Repair](dfm12-paragraph-repair.md) - Paragraph-boundary diagnosis and isolated repair candidates.
* [DFM12 Island Instructions](dfm12-island-instruct.md) - Icelandic and Faroese instruction preparation.
* [DFM12 Polish Instructions](dfm12-polish-instructions.md) - Polish adapters, access blockers and deduplication.
* [DFM12 Danish Increments](dfm12-danish-increments.md) - Inherited-source comparison and incremental inclusion evidence.
* [DFM12 Norwegian DynaInstruct](dfm12-norwegian-dynainstruct.md) - Variant verification and eligible Norwegian instruction staging.
* [DFM12 Scandi Instructions](dfm12-scandi-translated-instruct.md) - Constituent review, contamination findings and unresolved holds.
* [DFM12 Structure-Preserving Reordering](dfm12-structure-preserving-reordering.md) - Native paragraph recovery and explicitly synthetic block fallbacks.
* [DFM12 Component Preparation](dfm12-components.md) - Identity, transformations, OPUS, source reviews and resumable generation/auditing.

* [XL DFM11 Epoch Ten Resume](dfm11-xl-epoch10-resume.md) - Transfer the 2,482,084-step XL endpoint and continue the same run with a 50K LR cooldown.
* [XXL Resume After DFM12 Audit](dfm11-xxl-after-dfm12-audit-resume.md) - Deferred GPU-release handoff from step 650500, preserved training settings, and estimated epoch-boundary timing.

* [Model Architecture](model-architecture.md) - HRM/CRM variants, checkpoint formats, serving, and resume behavior.
* [FlashAttention on B200](flashattention-b200.md) - NVIDIA B200 attention and CUDA integration reference.
* [CUDA 13.2 FA4/Triton Recovery](hrm-cu132-fa4-triton-recovery.md) - Reproducible evaluation-runtime recovery after CUDA/compiler loss.

## Detailed Collections

* [DFM16 Plan](dfm16-plan.md) - Hetionet source addition and natural grounded QA/chat synthesis.
* [DFM16 Decision Source Review](dfm16-decision-source-review.md) - Mimir-Decide sources worth converting to messages, with overlap and evaluation safeguards.
* [DFM16 Decision Preparation](dfm16-decision-preparation.md) - Native message conversion and safe 64-worker tokenization, without epoch sampling.

* [Current-State Records](current-state/) - Individually retrievable operational records.
* [Data-Mix Policy Records](data-mix-policy/) - Individual policy decisions and analyses.
* [DFM6 Plan Records](dfm6-plan/) - Focused DFM6 planning and execution concepts.
* [DFM7 Plan Records](dfm7-plan/) - Focused DFM7 planning and execution concepts.
* [DFM8 Plan Records](dfm8-plan/) - Focused DFM8 planning and execution concepts.
* [DFM15 Plan Records](dfm15-plan/) - Focused DFM15 planning and reconstruction concepts.
* [FlashAttention B200 Records](flashattention-b200/) - Focused platform and build findings.
* [Model-Architecture Records](model-architecture/) - Focused architecture and runtime concepts.
* [Original-L Reproduction Records](original-l-reproduction/) - Focused reproduction procedures and observations.

* [Linux PrefixLM qualification](linux-prefixlm-qualification.md) - Linux test environment, evidence, and acceptance gates.
- [First Pilot Re-audit](dfm12-first-pilot-reaudit.md) - Recheck historical multilingual accepts and credit quarter quotas.

* [Audited European DaLA](dfm12-audited-european-dala.md) - Passed-only producer packages and isolated local training additions.
* [Identity Final Eval Recovery](dfm12-identity-final-eval-archive-recovery.md) - Archive mapping and serialized W&B recovery for step 2897261.
* [Multilingual Headline Populations](multilingual-headline-populations.md) - Versioned complete-coverage averages with explicit metric units and origins.
* [TP8 Training Headroom](dfm13-tp8-training-headroom.md) - Small owned Gemma service beside XL training and measured capacity.
* [Repo Bulk Interlude](dfm13-repo-bulk-checkpoint-interlude.md) - Complete checkpoint gate, all-GPU-stage completion and automatic existing-plan resume.
* [Mimir Search](dfm13-mimir-evidence.md) - Danish/English/multilingual search corpus, temporal quotas and evidence-quality gates.
* [LT Summary Privacy](dfm13-lt-summary-privacy.md) - Hash-bound screening, manual holds, accepted-only publication and tokenizer/assembler integration.
* [Baltic QA Quality Holds](dfm13-baltic-qa-quality-holds.md) - Source-wide LTQA/LVQA gates, preserved Hub data, and unsubmitted source-aware 31B packets.
* [Baltic QA31 Consumer](dfm13-baltic-qa31-consumer.md) - Full-record held-source preparation and calibration-gated review, repair and fresh re-audit.
* [Baltic QA31 Article Twenty Review](dfm13-baltic-qa31-article20-review.md) - Independent casewise source fidelity, unsupported keeps and repair correctness.
* [31B Capacity Measurement](dfm13-31b-capacity-measurement.md) - Nonadmitting frozen workload, cache-isolated pressure and lifecycle-bound all-eight measurement evidence.
* [Persian Wiki Transform Review](dfm13-persian-wiki-transform-review.md) - Sixteen hash-bound examples: exact mechanical fidelity, metadata-window and inherited-source concerns.
* [Croatian Wiki Transform Review](dfm13-croatian-wiki-transform-review.md) - Sixteen exact source replays; one definite layout-versus-paragraph mismatch, with no blanket Persian filter transfer.
* [DFM13 Audit-First Processing](dfm13-audit-first.md) - Compact judgments, unchanged good rows and targeted repair/re-audit.
* [DaLA v2 Multilingual Audit](dfm13-dala-v2-audit.md) - Requested 26-language scope, frozen source exports and pair/control audit semantics.
* [TLPC Grounded Persian Campaign](dfm13-tlpc-grounded-campaign.md) - Sixteen independent QA/chat clients, pinned source preparation and accepted-only release gates.
* [DaLA Evaluation Coverage Snapshot](dfm13-dala-eval-coverage.md) - Read-only34-language source/version/split comparison, actual completed results and prepared-vs-scheduled coverage.
* [DFM13 Workspace Panel Readiness](dfm13-wandb-panel-readiness.md) - Exact Forge workspace backup, existing metric keys and pending multilingual/average panel changes.
* [XXL-wide 859500 Shared Gemma Handoff](dfm13-xxlw-859500-shared-gemma.md) - Checkpoint-safe local training pause and eight owned generation/audit servers.

* [DFM14 DaLA release](dfm14-dala-release.md) — authorized audited language export, train-only integration and verified HF publication.
* [DFM10 HF-only rebuild recipe](dfm10-hf-rebuild-recipe.md) - Frozen local source inputs, dual-mode tokenization and committed-builder assembly for the DFM10 serial rebuild.
* [DFM11 HF-only rebuild recipe](dfm11-hf-rebuild-recipe.md) - Pinned eleven-package additions pipeline, derived FineInstructions families and committed-builder assembly for the DFM11 serial rebuild.
* [DFM12 HF-only rebuild recipe](dfm12-hf-rebuild-recipe.md) - Pinned 369-package, 381-component additive reconstruction with provenance-ordered DaLA and exact DFM11 gating.
* [DFM13–15 HF-only rebuild recipes](dfm13-15-hf-rebuild-recipes.md) - Pinned additions and native-reasoning reconstruction, serial exact gates and run evidence.

* [Danish semantic reasoning evaluation](danish-semantic-reasoning-evaluation.md) - Pinned seven-family local adapter, source audit, deterministic scoring and separate DanWiC control.

* [MTC Benchmark Overlap](mtc-benchmark-overlap.md) - Verified QA reuse and treebank overlap across MTC v1/v1.5/v1.8, with retained-source lower bounds.

* [Other MTC Evaluation Overlap](mtc-other-benchmark-overlap.md) - Retained MMLU, HellaSwag, DANSK and Nordjylland overlap and scoped negative checks.

- [Weekend watchdog](weekend-watchdog.md) — two-node automatic recovery, persistent evaluation deadlines, safety ownership and repair procedures.

* [DFM11–DFM15 Danish/English changes](dfm11-to-dfm15-en-da-delta.md) - Additions, replacements, removals and repeat changes, excluding third-language translation.
* [DFM15-daen](dfm15-daen.md) - DA/EN source selection, mixture-aware 65,536-token reduction and isolated 64-worker retokenization.
* [DFM15-helpful](dfm15-helpful.md) - Refusal/safety-training source exclusions and remaining mixed-source review.

* [DFM16 quality revision](dfm16-quality-revision.md) - Full-parent comparison, reversible quarantine and DaLA census.
* [DFM16 paired DaLA and multilingual review](dfm16-pairs.md) - Reversible v4 sampling, calibration and verification.
* [DFM16 independent linguistic validation](dfm16-linguistic-validation.md) - Third-model calibration, contextual evidence and unresolved cases.
* [DFM16 review v5](dfm16-v5.md) - Calibrated primary screening and verified language and formatting edits.
* [DFM16 v5 qualification](dfm16-qualification.md) - Residual decisions, overlap exclusions and packing receipts.
* [Gemma 4 tool-call integrity](dfm16-gemma4-tool-calling.md) - DFM16 v6 source repairs and native rendering checks.
* [DFM16 v7 Gemma tool supervision](dfm16-v7.md) - Source repairs, conversation holds and frozen sample checks.
* [DFM16 v8 tool recovery](dfm16-v8.md) - Verified prefixes, single-call associations and revised sampling.
* [DFM16 v9 parallel result review](dfm16-v9.md) - Dual Gemma calibration, inferred result links and admission checks.
* [DFM16 v10 converter reconciliation and Icelandic recovery](dfm16-v10.md) - Source replay, stricter exclusions and paired result checks.
* [DFM16 v11 multi-round Dolci recovery and reasoning boundaries](dfm16-v11.md) - Complete history checks, ID-blinded controls and source provenance.
* [DFM16 v12 quality consolidation](dfm16-v12.md) - Inherited supervision audits and fresh bilingual story trials.
* [DFM16 v12 integration trials](dfm16-v12-integration.md) - Finnish output contracts and residual diagnostics.
* [DFM16 v12 editorial checks](dfm16-v12-editorial.md) - Later blind inspections and trial verification.
* [DFM16 v13 SimpleStories experiment](dfm16-v13.md) - Paired bilingual writing comparison.
* [DFM16 v13 expansion](dfm16-v13-expansion.md) - Writing, math and tool recovery trials.
* [DFM16 story growth and cross-language checks](dfm16-ten.md) - Larger bilingual dialogues, language probes and inherited-source review.
* [DFM16 bilingual dialogue quota](dfm16-quota.md) - Editorial calibration and verified repairs.
* [DFM16 dialogue review from receipt 00287](dfm16-dialogue-review.md) - Continued bilingual repairs and title checks.
* [DFM16 dialogue review from receipt 00844](dfm16-dialogue-continuation.md) - Continued quota verification and Danish language checks.
* [DFM16 dialogue review from receipt 01153](dfm16-dialogue-sources.md) - Source adaptations and admission counts.
* [DFM16 dialogue review from receipt 01366](dfm16-dialogue-adaptations.md) - Source adaptations and editorial review.
* [DFM16 dialogue review from receipt 01533](dfm16-dialogue-review-01533.md) - Continued SimpleStories review.
* [DFM16 dialogue review from receipt 01762](dfm16-dialogue-review-01762.md) - Continued SimpleStories review.
* [DFM16 local research edition of December 17](dfm16-final.md) - Final data selection, qualification and verification.
* [DFM16 bilingual scale and inherited audit](dfm16-scale.md) - Source coverage, exclusions and candidate replay.
- [Qwen3.5 adaptive continuations through 50K](qwen35-adaptive-50k.md) covers scheduling and checkpoint checks.
* [Qwen3.5 DFM16 experiments](qwen35-dfm16-arms.md) - Prelude loop controls and the ten Qwen arms.
* [DFM16 v6 recovery](dfm16-v6.md) - Decontamination floor, rotation and verified replacements.
* [DFM16 current inventory](dfm16-current-inventory.md) - Verified sampled additions and Dyna refresh status.

- [DFM16 native-source parallel generation](dfm16-parallel-generation.md) — Translation workflow and low-resource language expansion priorities.

- [DFM17 deferred language additions](dfm17-plan.md) — Eleven languages pending high-quality native sources.

* [DFM16 release preparation](dfm16-release-preparation.md) - Source selection, review provenance and package verification.
* [DFM16 open-work execution](dfm16-open-work-20261130.md) - Full-scale source preparation, overlap results, recovery and GPU handoffs.

- [Prelude first50K on Mimir2](prelude-mimir2-sft-50k.md) —16-rank HSDP, CUDA trial, baseline/final evals and queued XXL-wide continuation.
* [OpenDFM16 rights audit evidence](opendfm16-release-plan/) - Source findings, document scope and publication decisions.
* [OpenDFM16 release plan and rights inventory](opendfm16-release-plan.md) - Physical backing coverage, use profiles and release criteria.
- [Qwen3.5 frozen first-exit probes](qwen35-frozen-probes.md)
