---
type: Technical Reference
title: DFM15-decontaminated sampled dataset
description: Agreement-free DFM15 with benchmark exclusions, three resampled epochs, and training-loader checks.
status: stable
confidence: high
last_updated: 2026-12-15
tags: [dfm15, contamination, sampling]
---

# DFM15-decontaminated sampled dataset

The [dataset directory](../../../data/sampled_dfm15_decontaminated) contains a compact int32 token backing and three resampled epochs. Lex.dk and DBC are the two families in the DFM15 agreement-based acquisition category. All 47 source ranges were physically removed, including one Lex.dk shard, 24 original DBC shards and 22 repaired DBC shards. The final source map contains zero tokens from these ranges. Each epoch selects zero agreement-source rows and tokens. [Acquisition register](../mimir-training-corpus-collections.md) · [Zero-cap receipt and source list](../../../data/sampled_dfm15_decontaminated/agreement-caps.json)

Decontamination uses the combined-20 policy. It excludes verified answers, recorded paired evaluation inputs, full verbatim evaluation passages, and verbatim questions or prompts containing at least 20 words and eight distinct case-folded words. Demonstrations are included. Removal expands to whole training examples within source boundaries. The guarantee covers the audited examples and match rule; undetected paraphrases remain possible. [Policy definitions](benchmark-overlap.md#additional-removal-for-verbatim-passages-and-long-questions)

## Comparison with original DFM15

| Token count | Original DFM15 | DFM15-decontaminated | Removed |
| --- | ---: | ---: | ---: |
| Stored corpus | 264,134,952,845 | 261,400,546,235 | 2,734,406,610 (1.035%) |
| Scheduled epoch 0 | 134,516,630,734 | 133,801,645,061 | 714,985,673 (0.532%) |
| Scheduled epoch 1 | 134,515,708,238 | 133,800,904,238 | 714,804,000 (0.531%) |
| Scheduled epoch 2 | 134,516,078,539 | 133,801,222,136 | 714,856,403 (0.531%) |
| All three epochs | 403,548,417,511 | 401,403,771,435 | 2,144,646,076 (0.531%) |

## Sampling and validation

The sampler filtered the original draws without replacement or backfilling, preserving order and multiplicity for retained examples. Both instruction and response offsets were remapped. The epoch-zero category sidecar and addition positions in each epoch were filtered in lockstep. Each retained token block was checked against its original bytes. An independent pass verified every retained epoch row, and a packed batch was loaded through the training dataset entry point for each epoch.

The sample file contains 96 decoded instruction/response records, drawn uniformly without replacement, 32 per epoch with seed 20261206. [Decoded samples](../../../data/sampled_dfm15_decontaminated/samples.jsonl) · [Build receipt](../../../data/sampled_dfm15_decontaminated/validated.json) · [Qualification](../../../data/sampled_dfm15_decontaminated/qualification.json)

From the repository root, `python -m scripts.dfm15_audit.agreement_free` builds the agreement-free derivative from the original backing and audit evidence, or recognizes an already qualified build. The earlier combined-20-only build is superseded. The pre-agreement token estimate of 264,057,787,454 in the feasibility work describes that intermediate version.

On December 8 an export of sampled training epoch 0 was requested for the private dataset repository `hafsteinn/tokenized-data-shared`. The working directory is `/work/dfm/tmp/hafsteinn-dfm15-epoch0`. The export preserves epoch order, materializes instruction and response token slices, and includes per-example lengths, categories, the original tokenizer and chat template. Remote checksum verification is recorded separately in `verified-upload.json` after upload.

The [private epoch export](https://huggingface.co/datasets/hafsteinn/tokenized-data-shared/tree/bf222d947cbb78813f3f7d73cc9272469132d57d) passed remote size and content-hash verification for all 159 payload files (538,886,729,648 bytes). Its SHA256SUMS digest is `448869316e329d5fe9832d42ebbe21068f339ac72146a495e83cf0a99bb58e29`.

## Portable reconstruction (2026-12-15)

From the Mimir repository root, run `python tools/build_mtc_v18_decontaminated.py inventory`
to generate `/tmp/dfm15-decontaminated.md` or replace `inventory` with `build`
to reconstruct the corpus. The recipe and audit mask live in
`MTCv1.8/decontaminated/`. The inventory covers 27,602 pinned HF files across
1,423 dataset repositories. The separate Gemma tokenizer is listed alongside them.

The direct native MTC v1.8 baseline precedes the training mixture. Faroese and
Icelandic Dyna-Instruct, GSM-Symbolic English training data, Danish Linguistic
Quality and two math-answer conditioning passes account for the additional
331,478,973 tokens before filtering. The portable replay matched all appended
tokens and all 16 epoch arrays using the cached native baseline and pinned
addition files. On fresh builds the 47 agreement shards use only their backing
lengths and eligible row counts to preserve sampling. The frozen audit mask
removes their entire spans.

The 1,423 HF repositories span 21 owners. Counting stored tokens by acquisition
repository, including native repairs and attributing math edits through their
original row offsets, gives 104,157,080,527 tokens for schneiderkamplab and
86,624,743,676 for sapientinc. The total reconciles to 261,400,546,235.
Team-ACE and glaiveai are acquisition inputs with no directly attributed ranges.
The repaired ToolACE and Glaive packages count under schneiderkamplab.
