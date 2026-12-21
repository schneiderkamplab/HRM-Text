---
type: Runbook
title: European multilingual knowledge evaluations
description: All-locale EU-MMLU and 50 First Facts supplements for the DFM scheduler.
last_updated: 2026-12-14
status: draft
confidence: high
---
# European multilingual knowledge evaluations

Use `--include-european-knowledge` on scheduler plan creation for checkpoint or external models. Supply the same local judge model and managed server weights or local judge endpoint across all compared checkpoints. Each plan adds 90 inference rows and 90 per-locale merges. The historical 439-benchmark table has its own fixed population. [Suite configuration](../../config/dfm_evals_european_knowledge.yaml)

EU-MMLU release v1.1 contains 21,118 test presentations across 24 locales, ranging from 391 to 1,058 per locale. The evaluator preserves every test row, uses four-choice accuracy and weights locales equally in its macro score. Subject and upstream index are retained as metadata. Some indices repeat within a subject and some subjects lack full translations, so locale score differences alone do not measure paired-item accuracy. English reuses original MMLU under MIT and the translations are CC BY 4.0. [European Commission dataset card](https://huggingface.co/datasets/EC-DGT-AI/EU-MMLU)

50 First Facts v0.3 contains 33,000 presentations in 66 country-language files, covering 30 countries and 30 languages. All files for a given country have the same 500 item IDs. Each locale reports normalized alias exact match and factual accuracy. Exact matches pass both metrics. A local judge checks unmatched answers for semantic equivalence. Native results average language variants within country before averaging countries. English parallel results average the 30 countries independently. The approved research account stages gated files in a private directory. Keep Inspect and sample-level export directories restricted to approved researchers and publish aggregate scores only. The research licence prohibits redistribution and training. [50 First Facts card](https://huggingface.co/datasets/henrikhoffmanndk/50-first-facts)

From the repository root, an approved HF account can stage the data with `python scripts/prepare_european_knowledge_evals.py` in an environment with PyArrow, Requests, PyYAML and huggingface_hub. The checked-in inventory records each file's pinned revision, SHA-256 and row count. The task loader checks hashes before inference. Use `python scripts/report_european_knowledge.py DFM_LOG_ROOT` after the merges for a checkpoint. The report checks all 90 locale counts and the checkpoint step. [Inventory](../../config/european_knowledge_inventory.json) · [Inspect tasks](../../evaluation/european_knowledge.py) · [Aggregate report](../../scripts/report_european_knowledge.py)

## DFM 180K window, December 11

The requested evaluation pair is released Mimir v1.8 at 3.8M and unlooped Prelude-SFT decontaminated at 150K. The trainer's 180K boundary supplies the GPU window. Each model has its own SQLite plan, served identity and private output tree. The 178K request had already been accepted before the boundary was revised. The window controller releases it in place and waits for 180K before CUDA offload. The plan merges Inspect scores locally and writes aggregate JSON per model. The continuation monitor requires two new training updates after restoration. [Window and progress receipts](../../logs/repairs/knowledge-178k/)

The subsequent December 11 instruction moved this evaluation window to step 178,500. The live trainer accepted the new exact step before reaching it. The two evaluation plans and model identities are the same. The former 180,000 request had already been accepted by the trainer. Its release watcher respects subsequent holds and only releases that superseded boundary after the 178,500 continuation is verified. [Window state](../../logs/repairs/knowledge-178k/state.json)

The Mimir 3.8M run exposed a formatting effect in Inspect's choice scorer. On Greek, 826 of 1,036 answers lacked a parsed choice. A diagnostic recovered 658 complete single-line responses with a one-word prefix, colon and Latin option letter, of which 427 matched the target. Greek rose from 13.32% to 54.54% under that diagnostic. The strict macro score across 24 locales was 50.45% and the diagnostic macro was 52.79%. Use the same rule for every model, retain strict scores, and treat this recovery as a format sensitivity check. [Scoring script](../../logs/repairs/knowledge-178k/choice_format_audit.py)

Both 178,500-window plans completed all 90 locale evaluations, with 54,118 scored responses per model. The strict EU-MMLU macro accuracies were 50.45% for Mimir and 61.37% for Prelude. The localized-label sensitivity check gives 52.79% and 62.25%. First Facts judged accuracy averaged 40.11% and 61.49% across countries in native languages, and 44.95% and 70.35% on the English versions. The trainer acknowledged CUDA restoration at generation 9 and advanced beyond step 178,505. [Mimir report](../../logs/repairs/knowledge-178k/mimir-v18/knowledge-results.json) · [Prelude report](../../logs/repairs/knowledge-178k/prelude-decon/knowledge-results.json)

The external comparison uses Qwen 3.5 9B and Gemma 4 E4B-IT with their full-evaluation non-thinking templates, the same knowledge suites and the same First Facts judge. DFM accepted a new evaluation window at step 182,182. [Window and progress receipts](../../logs/repairs/knowledge-qwen-gemma/)

Qwen completed all 54,118 examples. Strict EU-MMLU accuracy was 41.18%. Inspect could parse an option from only one of the 9,551 responses that reached the output cap, versus 11,513 of 11,567 normally terminated responses. Interpret this as performance under the published generation and parsing settings. First Facts judged accuracy was 60.91% native and 70.21% English. Two Qwen EU-MMLU engines stalled during this window. Recycling the individual engine after confirming flat token counters with active requests allowed the SQLite scheduler to retry and finish all locales. [Qwen result audit](../../logs/repairs/knowledge-qwen-gemma/qwen/result-audit.json)

Gemma completed all 54,118 examples at 15:24 CET. Both EU-MMLU scoring variants gave 59.42%. First Facts judged accuracy was 53.13% native and 64.62% English. The trainer resumed from CUDA memory at generation 11 and reached step 182,185. [Gemma report](../../logs/repairs/knowledge-qwen-gemma/gemma/knowledge-results.json)

The pinned Prelude base snapshot bc971693b7c3a0928d88aaac758aa56f9ff20b72 completed all 54,118 examples. Strict and localized-label EU-MMLU both scored 46.72%. First Facts judged accuracy was 42.26% native and 44.65% English, with zero normalized alias exact matches across the suite. Generation 12 restored from CUDA memory at step 183,853 and training advanced to 183,858. [Base report](../../logs/repairs/knowledge-prelude-base/prelude-base/knowledge-results.json)

The December 12 DFM 200K plan adds 90 locale inference jobs and 90 CPU merges to the full evaluation of unlooped decontaminated Prelude. Each supplemental inference job waits for the 200K HF export. The next training cycle waits for these GPU jobs in terminal mode alongside the original full-suite GPU dependencies. Result validation checks locale IDs, counts, scores and the checkpoint step. [Plan extension and live receipts](../../logs/repairs/knowledge-200k/)

The 200K window completed all 441 regular benchmarks and all 54,118 supplemental examples. Strict and localized EU-MMLU both scored 61.97%. First Facts judged accuracy reached 63.06% native and 71.39% English. The long-lived runner predated First Facts support and omitted the judge endpoint. Soft-draining and reloading the runner, then retrying the affected locales, preserved completed scores. Generation 13 resumed from CUDA memory and training advanced beyond 200,008. [Supplemental results](../../logs/repairs/knowledge-200k/knowledge-results.json) · [Full score audit](../../logs/repairs/knowledge-200k/full-score-audit.json)

## Few-shot comparison preparation, December 12

The pinned EU-MMLU v1.1 release includes a separate development parquet for each of the 24 evaluated locales. The files are staged beside the test split and every scored subject has at least five development rows in its locale. The pinned 50 First Facts release has no separate demonstration split. A fixed five-item holdout per country would leave 495 scored items per locale and require recomputing the zero-shot aggregate on the matched IDs. Parallel translations must use the same held-out country item IDs.

The approved five-shot protocol selects the five country IDs with the smallest SHA-256 digests of their string IDs, uses each locale’s first accepted alias as the demonstration answer, and scores the remaining 495 items. EU-MMLU uses the first five development examples in release order for the same locale and subject. Six isolated plans preserve prior model serving settings. [Plans, matched zero-shot scores and progress receipts](../../logs/repairs/knowledge-five-shot/)

During the five-shot Mimir run, EU-MMLU requests exceeded the earlier 4,096-token server cap. Retrying at the same cap repeats the HTTP 400 error. The retry plan uses an 8,192-token context and sets the Mimir RoPE model's position limit explicitly for affected locales. Interpret those answers as context extrapolation. First Facts uses the original generator and judge settings.

All six five-shot runs completed 90 locales each on December 12. Each item audit verified 21,118 EU-MMLU and 32,670 First Facts scores. The four Mimir retries covered Greek, French, Italian and Polish. Qwen required recycling stalled engines after verifying active requests and flat token counters. CUDA generation 14 restored at 219,220 and the trainer advanced to 219,230. [Matched comparison](../../logs/repairs/knowledge-five-shot/comparison.md) · [Continuation receipt](../../logs/repairs/knowledge-five-shot/training-continuation.json)

## Prelude decontaminated 250K, December 13

The live DFM plan includes both zero-shot and five-shot evaluations at 250K. Each setting has 24 EU-MMLU and 66 First Facts inference jobs and 90 CPU merges in separate output directories. Both depend on the 250K HF export. The 300K training marker waits in terminal mode for all 180 supplemental inference jobs. For matched comparisons, exclude the five fixed demonstration IDs per country from the 500 zero-shot First Facts responses before comparing with the 495 five-shot responses. [Plan extension](../../logs/repairs/knowledge-250k/extend.py)
