---
type: Incident Report
title: BFCL native tool handoff overgeneration
description: Investigation of Sandwich's near-zero BFCL score and the missing tool-response generation boundary.
status: draft
last_updated: 2026-11-20
confidence: high
tags: [evaluation, bfcl, sandwich, serving]
---
# BFCL native tool handoff overgeneration

## Scope and interpretation

The user's investigation request followed the matched epoch-end suite comparison:
B HRM-Text BFCL70.88 versus Sandwich1.40, with Sandwich otherwise leading the
17-task EuroEval diagnostic mean46.95 versus44.70. This investigation supersedes
interpreting that BFCL gap as established architectural tool-use weakness. It
reproduces a serving-protocol failure; it does not establish corrected full-suite
scores or explain the separate IFEval differences.

The static audit found identical sets of250 outgoing requests, identical tokenizer
hashes, EuroEval18.1.0 and LiteLLM1.88.1 on both runs. Native tool adaptation
succeeded on244/250 Sandwich responses and246/250 B responses; no parser-coercion
errors were logged. The historical proxy recorded requests and adaptation flags,
not raw answers. EuroEval's `generation.py` removes its model-output cache after
successful non-debug evaluation, explaining the empty model-cache directories.
The retained Arrow caches contain datasets/indices, not predictions.

## Reproduced mechanism

`evaluation/chat_templates/gemma4_native_chat.jinja` emits `<|tool_response>` after
an assistant's completed tool calls, handing control to the external tool. Both
export configs have only normal end-of-turn EOS106. Recorded native BFCL requests
have no effective stop marker for the handoff, and the installed Gemma4 parser's
request adjustment does not add one.

CPU-only native BF16 replay, using strict loading of the original EMA HF exports,
reproduced correct initial Sandwich calls followed by `<|tool_response>` and
additional invented/repeated calls. Passing these strings through the installed
`Gemma4EngineToolParser`, the existing proxy adapter and EuroEval18.1.0's exact
scorer produces extra calls and fails its required call-count equality check.

Example: the question asks for GCD calls on(45,60) and(81,27). Sandwich emits both
correct calls, hands off, then repeats them. In the180-token exploratory replay,
the production parser extracts9 calls and the scorer fails; terminating at the
first handoff preserves exactly2 calls and passes. A color lookup similarly
changes from7 calls/fail to1 call/pass. A musical-scale example retains a genuine
wrong argument and fails with either boundary. B passes the GCD and color examples
with either boundary. Its post-handoff content can be ignored prose rather than
extra calls, creating an asymmetric penalty from the shared protocol defect.

## Diagnostic method and limits

Exploratory examples were the three shortest real requests, not a representative
accuracy estimate. A separate sample shuffles the original250 requests with
seed20261120 and uses the first12, with the original500-token cap and greedy
native CPU generation. It compares original parsing against truncation at the
first handoff. Both modes use the same generated prefix and unchanged scoring.
This is an offline counterfactual, not an official corrected benchmark.

CPU native BF16 inference can differ numerically from production GPU/vLLM. The
original raw generations are unavailable, so exact historical per-example replay
is not claimed. A controlled full BFCL rerun on both original checkpoints is
required before publishing corrected scores. No production GPU was used, trainer
stopped, job reordered or published score changed during this investigation.

## Proposed correction and verification

For native Gemma BFCL requests, append `<|tool_response>` to the generation stop
markers while preserving caller markers. Stop after **all** parallel calls, not
after the first `<tool_call|>`. Do not deduplicate calls or weaken argument scoring.
The patch is staged, not applied or deployed:
`logs/diagnostics/bfcl-handoff-20261120/proposed-proxy-stop.patch`.
Four isolated HTTP-proxy tests passed for absent, empty, string and existing-list
stop conditions, preserving tool schemas and token budgets. The real parser/scorer
replay separately checks multi-call preservation and remaining semantic failures.

Before a production repair, preserve old evaluation evidence, retain raw responses
and finish reasons for the controlled rerun, verify GPU admission and immutable
checkpoint/export identity, and publish corrected results with explicit provenance.
Do not silently overwrite historical scores or add checkpoints to a live watchdog
window beyond its frozen membership/cap.

Evidence directory: `logs/diagnostics/bfcl-handoff-20261120/` (static audit, native
replay scripts, generated token/text records, exact-parser/scorer reports and
proposed patch tests). The pinned EuroEval wheel/source used by the diagnostic is
under `/var/tmp/bfcl-investigation/`; production packages were not changed.

Related: [suite comparison](2026-11-14-dfm11-objective-ablation.md),
[Sandwich contract](../model-architecture/sandwich-looped-model.md),
[checkpoint-window limits](../checkpoint-evaluation-windows.md).

## Completed diagnostic sample

All24 generations finished (12 matched prompts per model, seed20261120). The
installed production parser/proxy and pinned scorer yielded:

| CPU diagnostic | Original termination | Stop at tool handoff |
| --- | ---: | ---: |
| HRM | 7/12 | 7/12 |
| Sandwich | 0/12 | 6/12 |

HRM: 12/12 emitted the handoff marker; 8/12 reached the500-token diagnostic cap.
Sandwich: 12/12 emitted the handoff marker; 12/12 reached the500-token diagnostic cap.

This is a small deterministic diagnostic, not a corrected250-example benchmark
or a significance estimate. It demonstrates a substantial recoverable protocol
penalty and residual model/scorer errors. Local production training advanced to
262755 with original trainer2548058/supervisor2650755 alive, no watchdog error or
incident. `sample-summary.json` and `sample-parser-results.json` retain the counts
and per-example outcomes. The proxy proposal passed4 isolated tests. OKF validation
introduced no new errors; the existing oversized request-shared scheduler page and
14 prior unresolved artifact links remain unrelated validation failures/warnings.
