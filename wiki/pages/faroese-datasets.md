---
type: Reference
title: Faroese dataset inventory
description: Local translation pools, the 10K training mixture, Faroese generation collections and held-out evaluations.
tags: [faroese, datasets, translation, post-training, evaluation]
status: stable
last_updated: 2026-12-05
confidence: high
---

# Faroese dataset inventory

## English-to-Faroese translation

The 10,000-example SFT and GRPO corpus draws from four sources. The final column counts examples already included in that mixture. [Corpus description](../../data/faroese-rl/corpus-v2/README.md) · [Mixture counts and checksum](../../data/faroese-rl/corpus-v2/summary.json)

| Source | Available material | Rows in 10K |
|---|---|---:|
| [Sprotin Parallel](../../data/dfm16/faroese-parallel-v1/Sprotin_parallel) | 88,835 accepted bilingual pairs and a separate test split. | 5,574 |
| [BLARK via fo_en_synthetic](../../data/dfm16/faroese-parallel-v1/fo_en_synthetic) | 57,100 accepted pairs. The Faroese is original text and GPT-SW3 generated the English. | 4,000 |
| [Setur MMG-2026 selection](../../data/faroese-rl/corpus-v1/README.md) | 1,457 candidate Faroese sentences from WriFa essays, Fróðskaparrit and public-sector documents. The project generated English translations and retained 323 pairs after fidelity review. | 323 |
| [OPUS/Tatoeba pilot inputs](../../logs/analysis/faroese-grpo-pilot-v1/input) | Local bilingual archive. The pilot used 128 training prompts, of which 103 were retained in the 10K mixture. | 103 |
| **Total** | | **10,000** |

For BLARK, a stricter review of 10,500 candidates accepted 5,765 after checks for bilingual fidelity and standalone Faroese prose. Both review stages used Gemma. The follow-up experiment trained on 640 additional pairs outside the original 10K. [Review counts](../../data/faroese-rl/corpus-v2/summary.json) · [Follow-up protocol](../../logs/analysis/faroese-followup-v1/review-protocol.md)

The full Sprotin and BLARK pool manifests both mark training readiness as pending review of inherited overlap and source terms. The 10K corpus has its own selection and split checks. [Sprotin manifest](../../data/dfm16/faroese-parallel-v1/Sprotin_parallel/accepted-summary.json) · [BLARK manifest](../../data/dfm16/faroese-parallel-v1/fo_en_synthetic/accepted-summary.json)

## Instruction, native-text and linguistic collections

| Collection | Coverage |
|---|---|
| Faroese Dyna-Instruct | The catalog reports **79.07M tokens across 24 components**. It includes Fo-Instruct, Faroese FLAN tasks, dictionary and legal QA, Wikipedia instructions, parsing, named-entity recognition, grammar correction, reasoning and translation. [Catalog](../../docs/reports/dyna-source-scan-20261130/danish-foundation-models__faroese-dyna-instruct/README.md) |
| Faroese DynaWord | The catalog reports **59.82M tokens** from Faroese BLARK-small, Wikipedia, FPSC, Logir, Ravnursson ASR and Sosialurin POS. These cover prose, parliamentary and legal language, speech transcripts and news. Project policy selects only Danish DynaWord for raw continuation. [Catalog](../../docs/reports/dyna-source-scan-20261130/danish-foundation-models__faroese-dynaword/README.md) · [Repository policy](../../AGENTS.md) |
| DaLA and DFM14 Faroese derivatives | DaLA has a pinned source manifest at `/work/dfm/DaLA/config/fo_sources.json` and language settings at `/work/dfm/DaLA/config/languages/fo.json`. The local cache indexes DaLA v2 Faroese compact and DFM14 Faroese denoising, paragraph reordering, prefix continuation, span filling and translation. These derivatives can share underlying text with other collections. |

Four Dyna-Instruct Parquet shards were verified in the local DFM16 refresh. The token total above describes the full catalog. [Local shard directory](../../data/dfm16/dyna-refresh-v2-20261130/downloads/danish-foundation-models__faroese-dyna-instruct/data)

| Local shard | Rows |
|---|---:|
| MURI-IT Wikipedia | 5,795 |
| Gatitos translation | 3,999 |
| Multi-Zebra Logic | 2,560 |
| FarPaHC parsing | 1,621 |

## Held-out evaluations

- **Sprotin test** supplied the fresh 32-row follow-up panel. The original translation experiment used a separate 32-row development panel. [Fresh panel](../../logs/analysis/faroese-followup-v1/panel.jsonl) · [Original development references](../../data/faroese-rl/corpus-v2/development-references.jsonl)
- **FLORES-200 and NTREX** each have a local 128-example evaluation extract. The 10K corpus builder screened both sides of candidate pairs against the full pinned Faroese translation components, as well as Sprotin test and the development rows. [FLORES extract](../../logs/analysis/faroese-grpo-pilot-v1/flores200-translation-evaluation.jsonl) · [NTREX extract](../../logs/analysis/faroese-grpo-pilot-v1/ntrex-translation-evaluation.jsonl) · [Split policy](../../data/faroese-rl/corpus-v2/README.md)
- **EuroEval** cache entries cover Faroese grammatical correctness, metaphor explanation, semantic relations, ScaLA, FLORES English-to-Faroese, instruction following, function calling, hallucination detection and zebra puzzles.
