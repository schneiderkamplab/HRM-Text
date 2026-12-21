---
type: Report
title: DaLA Evaluation Coverage Snapshot
description: Actual legacy and accepted-v2 DaLA evaluation coverage traced to manifests and completed Inspect headers.
status: stable
last_updated: 2026-12-09
confidence: high
---
# DaLA Evaluation Coverage Snapshot

Read-only TODO4 audit: [detailed report](../../logs/diagnostics/dala_eval_coverage_20261006.md)
and [machine evidence](../../logs/diagnostics/dala_eval_coverage_20261006.json).
The machine report pins its live-plan snapshot and records UTC capture time;
Tesla owns concurrent TODO2 language additions, so later plan changes supersede
the snapshot rather than retroactively changing its findings.

At capture,21 languages have planned and completed acceptability/GEC tasks:
Danish legacy sources plus20 September30 pinned multilingual test pools.
Latest completed results at step3150000 were checked through163 successful
Inspect shard headers. Danish acceptability is `giannor/dala:test`; GEC is
`giannor/dala_gen_v3`, configuration `gec_dala`, test. These are not the DFM13
accepted compact-v2 publication. The20 retain1000 pairs/2000 samples per task.

All34 languages have separate accepted compact-v2 packages with test and
validation views. Thirteen additional languages have prepared accepted-v2
test/representative eval selections/configs but no jobs in the captured plan.
Adding those13 does not migrate the existing21 to accepted-v2 evaluation.
Old and new populations must not be equated merely from version-like filenames.

Training integration manifests are train-only; historical test manifests
provide same-producer exclusions, not whole-corpus decontamination. The old
English producer manifest records known source-label errors. Article overlap is
permitted by existing policy and was not treated as a violation. No plans,
task implementations, datasets, or GPU processes were changed by this audit.

### December 9 Danish benchmark refresh

The Danish Wikipedia refresh is a distinct evaluation version from the September multilingual pools above. [DaLA](https://huggingface.co/datasets/danish-foundation-models/dala/tree/193c4519432fe971ba7811a1831c15e555d3a801) and [GEC DaLA](https://huggingface.co/datasets/danish-foundation-models/dala_gen/tree/b0149c2b2768c06824f02a88eec1c5df5d00f4ad) each list 2,048 test rows. Direct comparison of the two text columns in the pinned GEC test parquet found 1,081 identical pairs and 967 changed pairs. [dfm-evals PR 10](https://github.com/danish-foundation-models/dfm-evals/pull/10) was open at inspection. These counts establish benchmark composition, not DFM16 overlap clearance.

The local evaluation suite `dala-da-2026` loads both pinned test splits under distinct task IDs. From the `dfm-evals` directory, run `.venv/bin/evals suite dala-da-2026 --target-model MODEL` with the intended model identifier. Classification reports MCC and macro F1. GEC reports overall exact match, unnecessary edits among correct inputs, and exact corrections among corrupted inputs. A copy-only baseline gives 52.7832%, 0% and 0% respectively. The [screening utility](../../scripts/dala_v2/screen.py) compares the complete validation and test sentences, including both GEC columns, with the physical training token stream. For a later snapshot, supply its directory with `--pool` and a distinct receipt directory with `--output`.

The completed [DFM16 screen](../../data/dfm16/dala-v2-holdout/result.json) checked 4,546 distinct validation/test sentences against all 296,679,337,414 stored tokens of the Silo Finnish snapshot. It found 110 distinct token offsets in the physical backing. Every affected benchmark row has a complete matched sentence within a sampled instruction or response in each of the three epochs. Six classification test rows, five GEC test rows and one validation row per benchmark matched. The DFM16-specific suite `dfm16-dala-da-2026` excludes every matching test row before sharding and preserves the original sample IDs. Its 2,042 classification and 2,043 GEC examples have separate task IDs from the official editions. The screened GEC test has 1,079 unchanged and 964 correction examples. Matching used exact token sequences with and without a leading space. Paraphrases and article-level overlap remain outside the scope of this screen.
