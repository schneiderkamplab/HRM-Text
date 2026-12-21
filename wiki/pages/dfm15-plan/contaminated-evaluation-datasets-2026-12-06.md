---
type: Report
title: DFM15 evaluation datasets with verified training overlap
description: Scored evaluation items with verified answer matches after the completed DFM15 corpus audit.
status: draft
confidence: high
last_updated: 2026-12-06
tags: [dfm15, evaluation, contamination]
---

# DFM15 evaluation datasets with verified training overlap

The completed scan covered all 264,134,952,845 stored DFM15 tokens. Across the 441 registered suite/task combinations, 31 evaluation editions had at least one scored question with a verified answer in a selected training row. Each item counts once per edition. Exposure by a specific checkpoint also depends on training order.

| Suite | Evaluation dataset | Verified scored items | Denominator | Verified share |
| --- | --- | ---: | ---: | ---: |
| dfm | `multi_wiki_qa` | 2,048 | 2,048 | 100.00% |
| dfm | `commonsense_qa` | 1,219 | 1,221 | 99.84% |
| dfm | `arc_easy` | 2,371 | 2,376 | 99.79% |
| dfm | `arc_challenge` | 1,167 | 1,172 | 99.57% |
| standard | `ARC` | 1,145 | 1,172 | 97.70% |
| euroeval | `multi-wiki-qa-da` | 245 | 256 | 95.70% |
| standard | `MMLU` | 7,555 | 14,042 | 53.80% |
| euroeval | `norquad` | 105 | 256 | 41.02% |
| euroeval | `squad` | 66 | 256 | 25.78% |
| standard | `Winogrande` | 198 | 1,267 | 15.63% |
| dfm | `hellaswag` | 1,250 | 10,042 | 12.45% |
| euroeval | `sst5` | 16 | 256 | 6.25% |
| dfm | `openbookqa` | 15 | 500 | 3.00% |
| dfm | `mmlu_pro` | 198 | 8,221 | 2.41% |
| dfm | `gec_dala_sv` | 30 | 2,000 | 1.50% |
| dfm | `gec_dala_fo` | 16 | 2,000 | 0.80% |
| dfm | `gec_dala_bs` | 12 | 2,000 | 0.60% |
| dfm | `gec_dala_is` | 12 | 2,000 | 0.60% |
| dfm | `gec_dala_pl` | 12 | 2,000 | 0.60% |
| dfm | `gec_dala_nn` | 9 | 2,000 | 0.45% |
| dfm | `triviaqa` | 75 | 17,944 | 0.42% |
| dfm | `gec_dala_hr` | 8 | 2,000 | 0.40% |
| euroeval | `csfd-sentiment-sk` | 1 | 256 | 0.39% |
| euroeval | `nordjylland-news` | 1 | 256 | 0.39% |
| euroeval | `norec` | 1 | 256 | 0.39% |
| dfm | `gec_dala_nb` | 5 | 2,000 | 0.25% |
| dfm | `nq_open` | 8 | 3,610 | 0.22% |
| standard | `GSM8k` | 1 | 1,319 | 0.08% |
| standard | `MATH` | 3 | 5,000 | 0.06% |
| dfm | `gec_dala_sr` | 1 | 2,000 | 0.05% |
| dfm | `squad` | 1 | 8,110 | 0.01% |

Percentages use the expected scored count where available and the recovered count otherwise. The matcher can miss paraphrases or other transformations. The table counts only verified answer matches in selected training examples. The underlying data also record passage-only and near matches separately. [Confirmed answer counts](../../../outputs/dfm15-contamination-registry/coverage-confirmed.csv) · [Raw candidate counts](../../../outputs/dfm15-contamination-registry/coverage.csv) · [Scan receipt](../../../outputs/dfm15-contamination-registry/report.json) · [Audit method](benchmark-overlap.md)

The full-corpus counts supersede the December 6 partial snapshot, which listed six candidate editions. Earlier letter-only matches in PIQA, AGIEval and MMLU-Pro required rechecking against the evaluation choices. [Earlier sample counts](../../../outputs/dfm15-contamination-registry/validated-sample/coverage.csv)


## Training sources with confirmed matches

The Danish MultiWikiQA training shard contains all 2,048 DFM evaluation questions with their passages and expected answers. Natural Instructions and the FLAN copies of its tasks are major sources for other high-overlap editions. Natural Instructions task 228 contains 2,371 ARC Easy items, task 229 contains 1,167 ARC Challenge items, task 073 contains 1,218 CommonsenseQA items, and task 1389 contains 1,250 HellaSwag items. The same evaluation item can occur in multiple training sources. [Corpus source ranges](../../../data/category_preparation/dfm15-epoch0-source-domains-20261020/category-manifest.json) · [Selected training-row evidence](../../../outputs/dfm15-contamination-registry/evidence.sqlite)

The final multiple-choice check requires evidence for the evaluation options and the correct target. DFM English PIQA (0/1,838) and AGIEval (0/2,546) had no confirmed answers under this check. DFM MMLU-Pro has 198/8,221 confirmed. This corrects the preliminary counts of 11, 2 and 475 respectively. Short shared question fragments and a coincidentally matching letter produced false positives in the initial check.

## Contamination pathways into DFM15

The table shows up to three leading training-source families for each affected evaluation edition. Each count in parentheses is the number of distinct scored items found in that family. The final column counts each item once across all sources. The same item can appear in both a Natural Instructions task and its FLAN copy. Attribution uses the corpus ranges containing the verified instruction and response. For a cross-dataset match, that establishes where the example was found but does not establish which dataset originally copied it. [All source shards and counts](../../../outputs/dfm15-contamination-registry/contamination-pathways.csv)

| Evaluation edition | Selected DFM15 training sources (distinct items per family) | Verified items / evaluation items |
| --- | --- | ---: |
| dfm / `multi_wiki_qa` | Oliver Kinch MultiWikiQA High Quality, Danish train (2,048) | 2,048 / 2,048 |
| dfm / `commonsense_qa` | FLAN NIv2 task 073 (1,219); Natural Instructions task 073 (1,218); allenai_tulu_3_sft_mixture (7) | 1,219 / 1,221 |
| dfm / `arc_easy` | FLAN NIv2 task 228 (2,371); Natural Instructions task 228 (2,371); allenai_tulu_3_sft_mixture (19) | 2,371 / 2,376 |
| dfm / `arc_challenge` | FLAN NIv2 task 229 (1,167); Natural Instructions task 229 (1,167); allenai_tulu_3_sft_mixture (11) | 1,167 / 1,172 |
| standard / `ARC` | FLAN NIv2 task 229 (1,145); Natural Instructions task 229 (1,145); allenai_tulu_3_sft_mixture (10) | 1,145 / 1,172 |
| euroeval / `multi-wiki-qa-da` | Oliver Kinch MultiWikiQA High Quality, Danish train (245) | 245 / 256 |
| standard / `MMLU` | Natural Instructions MMLU subject tasks (7,554); AllenAI Big Reasoning Traces, DeepSeek (1) | 7,555 / 14,042 |
| euroeval / `norquad` | DFM12 NorQuAD Wikipedia train (105) | 105 / 256 |
| euroeval / `squad` | FLAN NIv2 task 1608 (30); Natural Instructions task 1608 (30); FLAN NIv2 task 1625 (25) | 66 / 256 |
| standard / `Winogrande` | FLAN NIv2 task 1391 (198); allenai_tulu_3_sft_mixture (4); dolci_instruct_sft (4) | 198 / 1,267 |
| dfm / `hellaswag` | FLAN NIv2 task 1389 (1,250); Natural Instructions task 1389 (1,250); allenai_tulu_3_sft_mixture (8) | 1,250 / 10,042 |
| euroeval / `sst5` | Nemotron Instruction, reasoning off (11); Natural Instructions task 888 (6); AllenAI Big Reasoning Traces, DeepSeek (1) | 16 / 256 |
| dfm / `openbookqa` | FLAN NIv2 task 1286 (14); Natural Instructions task 1286 (14); Platypus OpenBookQA (14) | 15 / 500 |
| dfm / `mmlu_pro` | Natural Instructions MMLU subject tasks (198) | 198 / 8,221 |
| dfm / `gec_dala_sv` | DFM13 DaLA sv baseline correction (30) | 30 / 2,000 |
| dfm / `gec_dala_fo` | DFM13 DaLA fo baseline correction (16) | 16 / 2,000 |
| dfm / `gec_dala_bs` | DFM13 DaLA sr baseline correction (7); DFM13 DaLA hr baseline correction (5) | 12 / 2,000 |
| dfm / `gec_dala_is` | DFM13 DaLA is baseline correction (12) | 12 / 2,000 |
| dfm / `gec_dala_pl` | DFM13 DaLA pl baseline correction (12) | 12 / 2,000 |
| dfm / `gec_dala_nn` | DFM13 DaLA nn baseline correction (9) | 9 / 2,000 |
| dfm / `triviaqa` | FLAN NIv2 task 1564 (58); Natural Instructions task 1564 (58); DFM8 OpenHermes English (8) | 75 / 17,944 |
| dfm / `gec_dala_hr` | DFM13 DaLA sr baseline correction (8) | 8 / 2,000 |
| euroeval / `csfd-sentiment-sk` | Sapient synthetic FLAN NIv2 task 634, Allegro Reviews (1) | 1 / 256 |
| euroeval / `nordjylland-news` | Nordjylland News repaired train (1) | 1 / 256 |
| euroeval / `norec` | Tasksource NLI-FEVER (1) | 1 / 256 |
| dfm / `gec_dala_nb` | DFM13 DaLA nb baseline correction (5) | 5 / 2,000 |
| dfm / `nq_open` | FLAN Natural Questions Open (8); FLAN NIv2 task 582 (1); Natural Instructions task 582 (1) | 8 / 3,610 |
| standard / `GSM8k` | AllenAI Big Reasoning Traces, DeepSeek (1) | 1 / 1,319 |
| standard / `MATH` | dmmath (2); OpenMathInstruct-2 repaired (1) | 3 / 5,000 |
| dfm / `gec_dala_sr` | DFM13 DaLA hr baseline correction (1) | 1 / 2,000 |
| dfm / `squad` | Nemotron Instruction, reasoning off (1) | 1 / 8,110 |

## MMLU headline using the completed audit

Each score weights the 57 subjects equally. The full audit adds one abstract algebra item to the original 7,554 verified overlaps, leaving 6,487 scored items without verified overlap.

| Checkpoint | All questions | Verified overlap | Remaining questions | Change after exclusion |
| --- | ---: | ---: | ---: | ---: |
| Mimir v1.8, step 3,800,000 | 69.77% | 70.18% | 67.36% | −2.41 points |
| Prelude SFT, step 150,000 | 71.28% | 71.76% | 72.22% | +0.94 points |

These are changes in evaluation-set composition. The comparisons do not isolate the causal effect of training on the overlapping examples. [Exact counts and subject averages](../../../outputs/dfm15-contamination-registry/mmlu-final-score-split.json)

## Training sources ranked by affected evaluation rows

Of 17,794 distinct scored evaluation rows with verified answer matches, 15,029 occur in Natural Instructions, 7,416 in FLAN and 2,293 in Oliver Kinch Danish MultiWikiQA High Quality. Natural Instructions and FLAN share 7,198 of those rows. Each row counts once per training-source family across its shards and once per evaluation edition. [All 32 training sources ranked by distinct rows](../../../outputs/dfm15-contamination-registry/training-source-contamination-ranking.csv)
