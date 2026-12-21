---
type: Report
title: Prelude decontaminated paired regression audit
status: stable
last_updated: 2026-12-12
confidence: high
---
# Prelude decontaminated paired regression audit, 2026-12-12

Among the 439 benchmark metrics excluding BFCL, the ten largest 50K to 200K declines were all EuroEval. Ten validation prompts per task were selected without regard to correctness by hashing the archived prompt and task with seed paired-20261212. Both HF exports replayed the same prompts using greedy BF16 CPU decoding and the archived generation caps. Original generations were unavailable. On the sampled Albanian, Lithuanian and Luxembourgish acceptability prompts, both models returned valid JSON throughout, while 200K chose one label on 10/10, 9/10 and 9/10 respectively. Ukrainian was already strongly biased at 50K. On French NER one former exact match lost a span boundary; on Nynorsk NER aggregate typed-span counts were unchanged. These conditional samples diagnose output behavior and do not identify the effect of learning rate or training-data quality.

For the decontaminated run, 46 of the 439 metrics dropped by at least 10 percentage points using the rounded deltas in the local table `/tmp/prelude-50k-200k-declines.md`. Of these, 20 were NER and 15 linguistic acceptability. The mean across all 46 metrics was 61.39, 45.78, 44.77 and 44.09 at 50K, 100K, 150K and 200K. This selection is conditional on endpoint decline. The [checkpoint publications](../../../logs/repairs/prelude-decontaminated-dfm/evals/) show a later Danish decline. DaLA macro F1 was 85.56, 81.23, 85.45 and 68.37, and ScaLA-da was 77.46, 71.92, 77.67 and 61.77.
