---
type: Runbook
title: DFM16 v6 tool-call integrity for Gemma 4
description: Diagnose ambiguous Gemma 4 tool spans, repair the original conversations and validate native tool supervision before resampling.
tags: [dfm16, gemma4, tool-calling, tokenization, data-quality]
status: draft
last_updated: 2026-12-13
confidence: high
---
# DFM16 v6 tool-call integrity for Gemma 4

## What broke

When converting [DFM16 v6](dfm16-v6.md) to Qwen3.5, some records could not be reconstructed unambiguously from their Gemma token spans. A native Gemma tool call can legitimately end in an opening tool-response marker. The [frozen template](../../data/dfm16/quality-revision/sampled_dfm16_v6/chat_template.jinja) emits that marker when a call has no attached result. It can also omit a new model header after a tool result. Neither pattern by itself proves the Gemma example is broken.

A converter that treats every marker as a complete message can turn a placeholder into a fake observation, attach the next call to the wrong role, or supervise a tool result. Further issues include lone system instructions, calls serialized inside a user turn, several operations joined in one string, invalid argument syntax and unparseable schemas. These can originate in the data, upstream serialization or the reverse parser. Check the original conversation before attributing the cause.

## Evidence from December 13

The first 20,281 **distinct v6-eligible identities flagged during conversion** all produced Qwen token sequences on retry. This is a selected early subset, not a corpus error rate. Approval concerns inclusion under the v6 policy. It says nothing about tool semantics. No Gemma data was edited.

| Target check | Rows | Interpretation |
|---|---:|---|
| Same answer after removing wrappers and normalizing NFC and edge spaces | 12,785 | Content comparison only |
| Additional whitespace differences | 155 | Inspect code and other whitespace-sensitive answers |
| Thinking opener shifted into the generation prompt | 39 | Verify reasoning and loss boundaries |
| Tool-name sequence matched | 7,298 | Includes 32 with unstructured argument bodies |
| Tool-name sequence differed | 4 | Three brace-containing paths and one compound call |

The comparison regex stopped early at the literal brace in `stock/earnings-history/{stock}`. In the compound directions example, multiple operations were split into individual calls. Check their count, argument order and result associations against the original. Name equality cannot detect missing parameters, changed types or reordered results. The 32 raw bodies require separate review. Some malformed declarations were preserved as descriptive text in the Qwen retry. That fallback does not recover an executable schema.

Evidence comes from the [source retry](../../logs/repairs/qwen35-dfm16/repair7.py), [parser](../../logs/repairs/qwen35-dfm16/repair7_messages.py), [target comparison](../../logs/repairs/qwen35-dfm16/audit_repairs.py) and [difference analysis](../../logs/repairs/qwen35-dfm16/diff2.py). These are working-run artifacts. Recompute counts when coverage changes.

## How to fix the Gemma dataset

1. Trace each affected identity to its source file, original row, conversation, target turn and pinned source version. Keep v6 immutable. Build an isolated candidate from the structured source messages, tools and call IDs. Preserve the original language, reasoning mode, target and sample weights.
2. Recover the ordered call list and the exact declared names. Resolve names against the schema before parsing braces. Decode arguments with a typed parser. Preserve quoted delimiters, escaping, numbers, booleans, nulls, lists and nested objects. Resolve positional values only when the original signature determines the binding. Never execute source text.
3. Match each observation to a preceding call ID. Preserve parallel calls and multi-round dependencies. Do not invent missing observations, replace malformed schemas with prose, guess parameter names, or move system instructions into user content without source evidence. Record ambiguous cases in a review ledger and hold the affected conversation from publication pending resolution.
4. Render prompt and full turn with the original Gemma 4 tokenizer and [native chat adapter](../../scripts/tokenize_chat_template.py). Compare token IDs at the supervision boundary. If the prompt is not a token prefix, inspect the decoded boundary and fix the serialization. Check that the first response token is predicted, prior turns and observed results are masked, and the assistant call ends at the native tool boundary. Verify the following assistant continuation after the result. Do not transplant Qwen XML, think wrappers or end tokens.
5. Test direct answers, one call, several parallel calls, repeated names with distinct IDs, missing results, a result followed by another call, literal braces in function names, nested JSON and malformed positional arguments. Compare normalized typed calls, IDs and result associations before and after rendering. Require zero unexplained differences for released rows.
6. Rebuild source indices and the full backing with bounded workers and source sharding. Reapply [v6 physical cuts, quality decisions, strict DaLA exclusions, edits and rotations](dfm16-v6.md) by source identity. Old offsets become invalid after edits. Resample all three epochs and reconcile weights and exclusion counts. Verify isolated packed examples and target masks with the trainer. Compare tool-call validity, argument accuracy and multi-turn completion on a held-out evaluation before claiming a benefit.

The reusable work is the source audit, typed corrections and regression tests. Gemma-specific rendering and downstream effects remain unverified.

## Sample exposure, December 13

Joining the 20,281 distinct keys in repair-audit.json to
store-v1/required-errors.jsonl under logs/repairs/qwen35-dfm16 and
looking up the source indices in source-check.jsonl followed by
additions.jsonl places this entire snapshot in DFM11. Summing
eligibility/counts.npy at those keys gives 23,618, 23,617 and 23,624
sampled occurrences, respectively. These 70,859 draws include repeats.
The [DFM12 check](dfm16-qualification.md) of 57,172 calls cannot clear
this cohort.

All 32 raw bodies and four name differences trace to Dolci Instruct SFT
shards 00013 and 00014 of 00015, source indices 5532 and 5533.
Each of these 36 identities appears once in each epoch. Start with
identity 201922901 at source 5532, tokenized row 107848 for the compound
directions example. The other three name differences occur in source
5533 at rows 231479, 231483 and 488963. These are tokenized row
coordinates. Recover original conversation IDs before editing.

## December 13 follow-up

The [isolated v7 candidate](dfm16-v7.md) supersedes the pending source investigation for the frozen cohort. The v6 artifacts remain unchanged. The later page records which identities were recovered or held and what remains before promotion.

## Nested dictionary keys, December 13 follow-up

Two later targets passed the function-name check but failed argument reconstruction. The earlier fallback absorbed multiple fields into the first parameter. Approved identity 63264855 contains a bracketed placeholder key in a product quantity dictionary. Identity 30447936 contains a clock key inside a date dictionary. The [revision 8 parser](../../logs/repairs/qwen35-dfm16/repair8_messages.py) recognizes these key forms before splitting on brackets or colons and leaves delimited strings alone. The rerendered calls have two and four separate parameters respectively. Comparing the first 20,320 repairs at the token level found 67 changed records, including exactly those two changed targets and 65 prompt-only changes. Revision 8 supersedes revision 7 for resampling. This test establishes those two fixes only. For Gemma, verify the typed nested dictionaries and complete key sets against source records in addition to the function names.
