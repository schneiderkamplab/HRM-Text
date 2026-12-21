---
type: Report
title: Remaining training ablations across nodes — December 3
description: Read-only inventory separating pending comparisons from completed pilots and deferred proposals.
status: draft
confidence: high
last_updated: 2026-12-03
---
# Remaining training ablations

Read-only audit on December 3. No queue changes or training launches authorized
by this inventory. Sources: local `/var/tmp/dfm11-recovered-20261129/jobs.sqlite`,
Mimir port2322 `/var/tmp/mini-helpful-migrated-20261130/jobs.sqlite`, and shared
`logs/training/prelude-mimir2-sft-20261130/plan/state.backup.sqlite` accessed
through Mimir. Mimir2's old endpoint is unavailable; its running row is saved
scheduler state, not evidence of a live trainer. Train-row completion counts
are not proof of completed evaluations or convergence.

## DFM queue

- Objective controls: B causal/all-token has five pending training markers;
  B causal/target-only six; Transformer48 causal/target-only eight, all pending.
- Transformer48 PrefixLM continuation has seven pending markers; ordinary
  Sandwich continuation has six. These are unfinished continuations, not
  completely missing architectures.
- Both B and Transformer48 MixedLM arms have eight pending markers each.
- Embla causal/all-token and looped PrefixLM/target-only each have eight
  pending markers. Embla PrefixLM/target-only has one failed first marker
  and seven pending; reconcile the failure before treating it as runnable.
- B-cycle sampled-recursion arm has eight pending markers.
- Delayed-cross Sandwich has eight pending markers. Its first-launch GPU
  qualification remains required; older prose saying it is unqueued is
  superseded by November 26 publication and current database rows.
- H3L5 concat/sqrt/BP-warmup has 23 pending markers. Cross/sqrt/full-BP18
  and cross/inverse-LR/BP-warmup have unfinished continuations. The matched
  cross/sqrt/BP-warmup arm is current Micro, with an active850K boundary.
- Ouro, T24 and S24 have completed training markers; do not list them as
  unstarted experiments. Historical all-token Transformer training also ran.

See [objective controls](../current-state/2026-11-14-dfm11-objective-ablation.md),
[Embla](embla-experiments.md), [Sandwich](sandwich-looped-model.md), and
[H3L5 LR controls](h3l5-sqrt-lr-ablation.md).

## Mimir and Mimir2

Mimir's recovered queue contains only Mini-Helpful through epoch3 at1536268,
with1450000 active and1500000/final pending. No successor training is present
in this active queue; historical plans elsewhere are not silently cancelled.

Mimir2's saved plan contains low-LR Prelude through534406, high-LR Prelude
continuation to50000, and XXL-wide continuation. The equal-step50K high/low-LR
comparison remains unfinished. XXL is a continuation, not a new ablation.
The separately proposed Prelude12/12/12 four-middle-pass experiment remains
deferred and absent from these queues. See [Prelude preparation](../prelude-dfm15-sft.md).

## Pilots versus missing convergence evidence

Mini BF16/FP8/MXFP8/NVFP4100-update precision qualification is complete;
long-run convergence comparison is not established by that pilot. Engram and
source-biased MoE/MoS20K training pilots also completed historically; do not
label them unrun based on stale index descriptions. This inventory does not
certify their downstream evaluation completeness. See
[precision](mini-precision-experiment.md), [Engram](engram-preparation-20261020.md),
and [expert pilots](biased-expert-pilots-20261020.md).

## Single-node Prelude continuation feasibility

December 3 read-only inspection found the low-LR71000 ephemeral checkpoint
metadata on shared storage:16 ranks,16384 local tokens,GAS1,global262144,
carry_policy=none, exact batch metadata and global row cursor54246542. Payload
completeness/load has not yet been qualified. Current HSDP shard degree8 means
each node already holds one full eight-way-sharded model/optimizer replica.
One node with16384 tokens/rank andGAS2 preserves global token capacity; two
accumulated microbatches still require a fresh memory and gradient check.

This is not currently a configuration-only resume: Prelude training_contract
includes world_size and gradient_accumulation_steps and compares the entire
contract for exact equality. An explicit validated topology-migration path is
needed; do not remove optimizer/schedule/data checks wholesale. Generic resume
supports row-cursor recovery on world-size change and DCP loads model/optimizer
state, but the actual16-to8 checkpoint migration remains untested. Preserve
16K sample admission, causal target-only objective, LR/update clock and data
position. No migration or successor queue was installed by this assessment.

Further checkpoint inspection: the actual Prelude low-LR configuration uses
native AdamW with ema=null and reset_ema_on_resume=false. The71000 DCP metadata
contains399 model entries and399 each of exp_avg,exp_avg_sq,step;16 shard files
are present. Prelude currently has no EMA state to preserve (unlike the
AdamATan2 Mimir runs). Native AdamW initialization explicitly rejects EMA.
Metadata inspection alone does not establish payload integrity or successful
cross-mesh loading. A16→8→16 migration should preserve saved tensor values
and optimizer counters, but different accumulation/reduction order cannot
promise bitwise-identical future trajectories. Check row-cursor/sample grouping
and LR continuity in qualification in both directions.

## Superseding migration authorization and queue

Later December3 the user authorized CPU preparation and queue publication.
The [single-node migration runbook](prelude-single-node-migration.md) records
22050 installed Prelude continuation/eval rows after Mini epoch3 GPU evals,
with a mandatory GPU qualification gate. This supersedes the earlier
no-successor-on-Mimir and unprepared-migration statements in this audit.
