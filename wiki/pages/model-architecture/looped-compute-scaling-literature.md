---
type: Research Note
title: Looped-model compute scaling literature
description: Research context for the DFM11 24/48-block architecture comparisons.
status: draft
confidence: medium
last_updated: 2026-11-19
---
# Looped-model compute scaling

Primary-source abstract review on2026-11-19; these are published author claims,
not independent replication or a full methods review.

- [Iso-depth scaling](https://arxiv.org/abs/2604.21106): fitted recurrence-equivalence
  exponent0.46; shared recurrences improve effective capacity sublinearly,
  with worse validation loss than independent blocks at matched compute in
  their setup. This challenges universal compute-equivalence claims.
- [Truncate or Not](https://arxiv.org/abs/2610.26030): nearly600 runs varying
  model size, data and forward/backward loops; full BP with fewer loops wins
  their matched-compute comparisons. Two fully trained loops are their fitted
  preferred looped setting when model size is free, not a universal constant.
- [SMELT](https://arxiv.org/abs/2609.01343): middle-half twice-looped MoE,
  matched FLOPs/parameters/KV, four scales to54B non-embedding parameters;
  reports6.8–18% training FLOP savings on fitted compute-optimal frontier.
  MoE allocation changes prevent direct transfer to our dense models.
- [Sandwich design](https://arxiv.org/abs/2610.23036): matched topology/injection/state
  ablations favor prelude/core/coda; competitive downstream results versus
  feedforward baselines at matched FLOPs. Architecture study, not by itself
  a broad fitted dense compute-scaling law.
- [Huginn](https://arxiv.org/abs/2502.05171): latent recurrent test-time scaling
  at3.5B parameters/800B training tokens. Distinguish inference-compute scaling
  from training-compute optimality.
- [TRM](https://arxiv.org/abs/2510.04871): small puzzle reasoning networks;
  its parameter-efficiency results do not establish DFM11 LM scaling laws.

Our completed48-block Sandwich40.43 vs Transformer40.48 headline result is
one downstream comparison at fixed data/width, not a scaling law. Original B
uses truncated BP warmup and cannot establish matched training FLOPs.
The queued24-block comparisons add a useful second budget. Plot score and
held-out target loss versus measured cumulative training FLOPs/GPU-hours,
track forward and backward depth separately, and report inference cost and
resident parameters. At equal training compute,24-block models may consume
more tokens; compare48-block halfway checkpoints with24-block final checkpoints
using measured costs rather than assuming exact2× ratios. Do not fit a robust
power law from two depth budgets or infer clean generalization from contaminated
benchmarks. Keep overlap-excluded sensitivity beside the official scores.

## Epoch-two continuation decision

User approved extending completed B PrefixLM/TO, Sandwich48 and Transformer48
PrefixLM/TO beyond one epoch after the24-block comparisons. Preparation script
`scripts/schedule_dfm11_second_epoch_comparison.py` uses original optimizer/EMA
checkpoints and W&B identities, separate control roots and new eval outputs.
Actual epoch-one endpoint is393997 for all three. Scheduled eval coordinates
are400K through750K every50K plus actual epoch2 end (bound by finalizer).
B retains LR-auto and its attained BP8; setting BP warmup ratio0 prevents
changing the old warmup duration when total epochs increases. All maintain
flat LR and no rewarm. The finalizer now accepts an optional epoch argument,
filters by checkpoint tag, and has five passing regression tests including
preservation of historical epoch-one metrics. GPU resume remains a runtime
check. No clean-data generalization claim follows from repeating DFM11.

Installation completed2026-11-19:59,508 pending rows on the original node;
all row preflights passed. Readback verified Sandwich24 final compute → B epoch2
→ Sandwich epoch2 → Transformer epoch2 → Embla. Existing Ouro training remained
active. Admin lock released. Mimir queue unchanged by this continuation change.
