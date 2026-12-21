---
type: Plan
title: Mimir BenchMax C training corpus
description: Source inventory, contamination controls and quality gates for the production task clone.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-20
confidence: high
---
# Mimir BenchMax C training corpus

For the clean C experiment, see [Benchmaxxing done right](mimir-benchmax-c-hybrid.md). The planned C run starts from the original parent and keeps both A and B held out.

On December 17 the user requested training on fresh C data with A and B both held out. The final scope supersedes a brief Danish and English restriction. Cover every production task, including multilingual and judged tasks. Prioritize Danish, English, math and code. Require quality at least as high as the corresponding evaluation. Use disjoint training splits first, then the two Gemma 4 teachers for missing material.

The 2026-12-19 user decision supersedes the earlier priority ordering. EuroEval is last across all languages, including Danish and English. Prioritize Danish, English, math and code within non-EuroEval work. Keep all EuroEval targets and existing evidence. Continue full-corpus screening and overlap checks across suites. See the [round 95 review](mimir-benchmax-c-round95.md) for dispatch details.

Use the pre-BenchMax Mimir v1.8 parent for any future comparison. [Run A and its hybrid fork](mimir-benchmax.md) trained on A. Earlier exposure in pretraining remains possible. Reserve model selection data inside C by family. Do not feed A/B items to generators or use A/B for tuning.

## Scope and artifacts

The directory containing the [coverage ledger](../../logs/analysis/mimir-benchmax-a-v1/set-c/status.csv) holds scripts and provisional data. Run there with the hrm environment. No training release yet.

| Scope | Target |
| --- | ---: |
| 439 production tasks with eligible A+B records | 490,573 |
| Four supplementary GSM-Symbolic language tracks | 8,000 |
| GovReport, long context | 973 |
| Generative Danish idioms, judged | 808 |
| Total | 500,354 |

The last two tasks use scored counts from the [production registry](../../outputs/dfm15-contamination-registry/coverage.csv) outside the original A+B quota. This matches the task inventory, not the number of unfiltered production records. BBH has two scoring modes.

The initial source pool contains 447,127 candidates. DaLA accounts for 283,072 rows across 142 tracks, with paired views sharing a group. Source rows retain paths and offsets. The refreshed EuroEval selection excludes 24 repeated SQuAD prompts. Removed the four-option auxiliary MMLU substitution for MMLU-Pro. The auxiliary standard MMLU pool and DGT translations need domain verification or replacement. Do not equate original train labels with verified quality.

## Reproduction and review

- Run exclusions.py, guard.py and registry.py for normalized exclusions, raw fields and sampled rare 13-word spans. The latter also extracts the two extra production tasks. Use profile_ab.py for quotas.
- Source builders include fetch_dala.py, dala.py, english.py, euro_train.py, fallback_euro.py, extra.py and special.py gov. English precedes EuroEval. Do not regenerate in place during a live snapshot.
- instructions.py, generate.py and special.py use the two Gemma 4 endpoints, resumable JSONL logs and per-worker file locks. initial.csv freezes the main queue deficits. Check instruction.log, generation.log, attempts.log and idiom.log. Instruction witnesses must pass local constraints. Choice, math, code, QA and tool candidates require an independent solve before review. Code uses isolated.py with both solutions. Model agreement alone cannot establish reference validity.
- Run RAYON_NUM_THREADS=6 python screen.py for a snapshot of screened-candidates.parquet and status.csv. These files include quarantined rows. Flags indicate review needs, including possible matches from boilerplate. The sampled span filter misses translations, paraphrases and some short matches. Investigate shared source IDs, translated families, symbolic templates, problem semantics and cross-task duplicates before release.
- Require per-task validation of language, scoring compatibility, answer correctness, ambiguity, difficulty, topic and format coverage. Compare blinded, stratified C and reference samples with qualified reviewers. Report uncertainty, disagreements and unresolved strata. Check generated math template diversity, code test strength, low-resource grammar and idiom authenticity specifically. Replace deficient rows and re-screen. No automatic release on quota or two-model agreement.

## December 17 refinements

The first screen flagged 36,163 of 448,504 rows. Field flags included shared formatting, so the raw number overstates confirmed contamination. Two known instruction suffixes were isolated. DaLA and GovReport were rebuilt using tighten.py to replace repeated source spans. The 14,042 auxiliary MMLU rows lack subject metadata. The main generation queue includes subject-matched replacements based on the 57 aggregate subject counts. The candidate screen substitutes each new row by slot.

The five-pattern arithmetic pilot is superseded. symbolic.py selects 2,000 English questions across 176 train families after excluding all 15 train IDs that also occur numerically among test IDs. IDs may be split-local, so this is a precaution. Associate each with its GSM8K train family. translate_math.py generates the three other languages with blind numerical solving and bilingual review. The family must remain grouped across languages. semantic_screen.py adds CPU multilingual nearest-neighbour review of a snapshot. Its threshold is provisional and truncated input representations can miss matches.

At 17:09 CET all 283,072 DaLA and 973 GovReport candidates passed the lexical screen. This did not test grammatical correctness or summary fidelity. The CPU semantic scan began on that snapshot. The first [local blind pilot](../../logs/analysis/mimir-benchmax-a-v1/set-c/local-review/README.md) contains 5,045 pairs across 433 tracks. Keep its A/B texts and provenance key out of teacher requests and training. Rebuild only in a new directory once review starts.

backfill.py found 6,670 replacement records for 6,749 flagged English slots from the 17:09 screen. Preserve english-replacements.data and the original source offsets. screen.py applies this overlay before writing a fresh ledger. refresh.sh runs a snapshot approximately every half hour during the current workers' lifetimes. Semantic review and blind sampling are separate operations. The instruction generator gained keyword, postscript, JSON, multiple-section and two-response constraints after the initial pilot. The instruction mix still needs comparison with production. Blind answer checks use solver.py before the separate accept/reject review.

wiki_qa.py recovered 2,938 alternative training passages for 4,767 flagged Wikipedia QA slots. The remaining five Bosnian slots and 1,824 Danish slots need replacements. passages.py screened 9,000 Danish Wikipedia training articles from the local SynQuid archive. grounded.py supplies candidate questions for the Danish slots and requires the second model to recover the answer independently. Keep the underlying article link with the generated item.

The Andersen pilot generated a historical spelling error despite peer review. This approach was superseded by andersen.py. The [local source manifest](../../data/dfm10_andersen_sources/manifest.json) reports 71 shared titles between the upstream splits. The builder checks the training digest, excludes validation titles and IDs, and selects 119 passages across 87 other titles from 358 candidates. screen.py ignores synthetic modernization rows, including any from a running generation queue.

## Coding and tool use on December 17

The production MBPP+ inventory includes 108 IDs numbered 602 or higher in the MBPP training range. source_tasks.py excludes production IDs from both MBPP tracks, filters names and text, and runs tests against the reference solution and a missing-function negative control in isolated.py. It recovered 208 provisional MBPP rows. Passing the bundled tests can still leave unclear specifications or faulty gold tests. mbpp_review.py requires two independent solves and an editorial review. coding.py separately attempts fresh tasks, retaining independently solved functions, multiple nonconstant expected results and sandbox-tested assertions.

The xLAM training archive supplied 246 provisional BFCL-style rows. They use adapted tool schemas and sampled distractors. The joint counts of required calls and offered functions match the original eligible split. Tool names shared with the eligible panel are excluded. The common output-format header must be stripped for segment comparisons while retaining full-prompt checks. tool_review.py requests both models' calls without providing reference answers. No functions are invoked. The 17:21 screen predates the new review flags. Subsequent screens quarantine pending and disagreeing source items. Review receipts are keyed by UID. A source rebuild that changes tests or gold requires fresh receipts.

For HumanEval-style candidates, examples.py parses the displayed doctests as literal function calls and checks their expected results against both solutions inside isolated.py. The first example pair passed both implementations. Substituting a wrong displayed output in memory triggered rejection. This checks examples in addition to the hidden tests.

## Domain matching and Danish citizenship on December 17

The 960 eligible WMT24++ English–Danish rows comprise 494 social posts, 206 literary passages, 149 news items and 111 speeches. translation_pool.py uses aggregate lengths by domain. It found separate English CNN/DailyMail training snippets for all 149 news slots and matching Europarl parallel candidates for 110 speech slots. translations.py uses fresh material where needed. Gemma supplies independent translations and a bilingual check of the proposed gold. source_slots.py substitutes each passing candidate by slot. DGT fallback rows remain flagged for domain mismatch. A translated or generated source can still contain errors or resemble held-out material. The screen checks full prompt hashes and uses the substantive source for span matching so the mandatory translation header does not count as shared passage content.

All 345 questions in the EuroEval Danish citizenship training file match normalized questions in the original inventory. The alternative Alexandra Institute training file yielded 84 three-choice questions outside exact matches. civics.py screened for stale wording, near-duplicate stems and options. Of the 25 remaining, 18 passed two independent blind answers. These still need subject and semantic review. Do not select by split name alone.

The initial coding.py run often produced ambiguous positional arguments and extraneous top-level code. The revised worker asks for explicit args and expected fields, keeps only imports and function definitions in both solutions and requires successful doctest checks before writing HumanEval variants. It resumed from the existing accepted row. screen.py serializes snapshot writes with a file lock.

Follow-up review supersedes the provisional citizenship count for inclusion. Eight of the 18 agreed items had broken typography, time-sensitive numbers or ambiguous conditions. civics-quarantine.json excludes these UIDs in source_slots.py, leaving ten provisional source items. Agreement from two teachers is insufficient by itself.

At 17:29 the live candidate inventory first contained all 441 production tasks and four extra arithmetic tracks, even excluding the DGT and auxiliary MMLU placeholders. status_now.py counted 437,406 provisional rows in that snapshot, including unreviewed and disputed rows. This is coverage only. The first mixed queue included 30 standard MMLU items in its first 100 and produced subject-matched candidates. Previously those 14,042 requests sat behind the other main jobs. The dedicated coding worker now owns remaining coding slots. refresh.sh uses live worker locks instead of pinned PIDs to keep snapshots running after worker changes.

## BBH subtask reconstruction on December 17

The standalone puzzle generator is superseded. The eligible BBH inventory has 23 subtasks, 4,071 multiple-choice rows and 1,500 short answers. Each production item contains three worked demonstrations and one target. bbh.py reads only UID and mode for quota calculation. bbh_rules.py and calendar_cases.py construct new problems for 16 subtasks from independent seeds. Raw references are used locally to exclude collisions. bbh_check.py verifies keyed slots, unique normalized questions, answer letters, answer values and prompt reconstruction. Its solver checks some problems from the displayed text and others from structured generation witnesses. This is not a fluency or difficulty assessment.

The first version had 196 within-C similarity flags including 188 for the date template. Version three varies date anchors, weeks, days, direction and wording, and resamples similar target questions. The checker passed all 15,584 questions in 3,896 prompts. The 1,675 remaining slots use bbh_language.py with two Gemma models, blind solving and review. Each of the seven subtasks builds its own demonstration pool, kept distinct from final questions. Screen the final item separately from repeated examples. source_slots.py and screen.py key the overlay by task, mode and slot, since BBH uses two modes.

Both tool reviewers agreed with 230 of the first 246 references. bfcl_repair.py targets 29 slots, including the 16 disagreements and 13 lexical flags. Replacements must preserve the joint schema count and call count and pass both blind solves. The source ledger retains old rows and overlays the new ones by slot. Re-screen the result for further collisions.

[Provisional coverage by task](../../logs/analysis/mimir-benchmax-a-v1/set-c/coverage-live.csv) omits DGT and unclassified MMLU substitutes. The snapshot includes candidates still under review. status_now.py now counts tool and MBPP review results for the current UID in each slot so replaced items and failed replacement attempts do not inflate totals. The separate status.csv screen includes flagged placeholders and is intentionally conservative about overlaps.

The 17:37:43 screen found no lexical flags among the revised 2,646 BBH choice and 1,250 short-answer prompts. The semantic pass started before their addition and must cover the new snapshot separately.

## DaLA rebalance and code review on 2026-12-17

The 17:47 CET inventory supersedes the first DaLA sample. In the [C workspace](../../logs/analysis/mimir-benchmax-a-v1/set-c/dala_balance.py) dala_balance.py resampled train pairs by length and character edit count with a penalty for reusing a document. The original remains in previous/dala-before-balance.jsonl. The 71,024 distinct parent pairs from 316 files produce 283,072 rows across 142 tracks. Preserve pair and document groups when partitioning. Unique document IDs increased from 48,598 to 61,912 and the maximum pairs per document fell from 141 to 38.

dala_audit.py checked the paired views, provenance, train split, upstream audit labels and available document IDs, hashes, pair IDs and normalized text against 70 pinned test sets containing 70,000 pairs. No issues surfaced in balanced-audit.log. The legacy Danish set still relies on prompt and field checks where document metadata is absent. The [distribution report](../../logs/analysis/mimir-benchmax-a-v1/set-c/dala-profile.csv) shows matching p10, median and p90 edit counts for all 71 correction tracks. Restricting option parsing to choice tasks removed four false flags on Finnish prose. All DaLA rows cleared the 17:47:52 lexical screen. Neither lexical screening nor matching marginal distributions establishes native quality or semantic disjointness.

run_semantic.sh launched a CPU search on 456,921 candidates against 519,272 reference records including variants. The initial extraction omitted 2,219 MBPP records and aborted. A full-prompt fallback restored all records. The restarted scan has 927,090 distinct chunks. semantic_match.py excludes the same family within C and passed a small brute-force comparison. Review cosine scores of at least 0.90 and rerun on changed snapshots before release.

All 246 current tool rows passed the two solves after replacement. Only 85 of 208 original MBPP rows passed both solves and the quality review. code_repair.py targets the remaining 123 and source_slots.py overlays successful replacements by original UID and slot. The provisional inventory includes quarantined originals until replaced. At 17:47, 442,434 of 500,354 slots had candidates excluding auxiliary MMLU and DGT placeholders. This is coverage before final quality review.

## BoolQ reconstruction on 2026-12-17

The first BoolQ pool had 333 flagged slots. boolq_balance.py now renders both production formats from the pinned Google BoolQ training Arrow file. It uses 6,540 distinct source rows with unique normalized questions and passages. Each task has 2,033 positives and 1,237 negatives. The two formats use distinct examples in C, so their difference in accuracy cannot be interpreted as a paired formatting effect. boolq_check.py verified all questions, passages, labels and source row IDs against the train file and checked question and passage disjointness against both held formats. Passage character length p10, median and p90 were 229, 496 and 943 for DFM and 219, 505 and 940.2 for standard. The production values were 229, 496 and 943 for both.

The 17:51:15 screen is superseded. The production instruction itself matched a held field in every DFM row. Standard BoolQ matches included short question endings joined to eight fixed answer-format words. screen.py now checks the full prompt for exact duplication and compares the underlying passage, question and combined text without fixed formatting. The math template exclusion also handles surrounding whitespace. Keep the option collision flags for review because normalization conflates case-sensitive genetics notation and signed numbers, while some source options really are duplicates.

semantic_review.py checks snapshot digest, ordered UIDs and both hit counts before publishing review.csv alongside each snapshot. A mismatched UID failed the test fixture. semantic_followup.py waits for the current process and its successful receipt before starting one incremental pass on a changed snapshot. This pass extracts BoolQ passages and questions separately and isolates MBPP specifications from example tests. Older semantic results do not cover the rebuilt pool.

At 17:54:51 all 6,540 BoolQ rows passed the cross-task lexical screen after replacing four passages flagged for within-C similarity. boolq-quarantine.json stores their group hashes. The selection changed exactly four passages. The standard p10 length became 218.9. The source and label checks passed again.

wiki_footer.py proposes trimming standalone bibliography or external-link sections from multilingual Wikipedia QA. footer-trim.json pins 517 original and transformed UID pairs from wikiqa.data with only a field flag. Each retained at least 65 percent of the original passage and 180 characters, identical questions and unchanged counts of every nonempty answer span. Preserve original document grouping and check original prompts and passages as well as edited content for held matches. Leave rare-span flags and generated rows outside this repair. Subsequent proposals are written to footer-proposals.json separately.

At 17:56:05 footer_check.py verified the 517 edited prompts in the screened parquet against the original questions, spans and document groups. Of these, 466 cleared the lexical screen and 51 retained field flags. Both BoolQ formats remained clear.

## EuroEval training split repairs on 2026-12-17

The 17:59:50 screen supersedes earlier EuroEval counts. euro_repair.py selected 1,446 unused training examples for 1,745 flagged slots and euro_verify.py verified the source fields and pinned 104 files in euro-repair-pins.json. Six length outliers were excluded. The resulting 1,440 replacements cover 609 QA, 326 classification, 283 choice, 204 summarization and 18 NER slots. Classification and choice labels were preserved per slot. The median candidate to prior token length ratio was 1.00. All 1,440 passed the lexical screen. Faroese QA reached 122 of 122 and GermanQuAD and NorQuAD reached 256 of 256 each. Semantic review is outstanding. The Polish PSC mini training file contains 1,024 rows but only 465 distinct normalized target summaries. At the same screen 74 PSC slots remained flagged.

screen.py applies euro-repair.data by prior UID after the wiki footer transform. The verification script expects the pre-overlay pool. Do not overwrite that active overlay with proposals generated from later snapshots. Preserve the source manifest and apply any new repairs as a separate layer.

## WinoGrande multilingual repair on 2026-12-17

wino_pool.py selects from the pinned 40,398-row WinoGrande XL training split. It excludes 2,697 previously used line IDs, normalized matches, sampled registry spans and seven-word matches against WinoGrande stems and earlier selections. wino_check.py verified all 17,857 remaining source rows, options and labels against the Arrow file. They are candidate parents pending cross-language checks. No held-out question is supplied to either teacher.

wino.py is running against 1,974 slots, comprising 1,893 initial deficits across 23 tracks and 81 flagged examples. Estonian was already filled. One Gemma translates without seeing the label and the other solves blind and reviews language, ambiguity and fidelity. English uses two independent solves. wino.data takes precedence over synthetic-main by task and line for initial deficits. Original EuroEval repairs require the prior UID. The existing general generator can still write to those slots until its current process ends. Its next launch skips this family. Verify with wino_check.py and screen.py. Early acceptance was four of twenty attempts. The inventory and receipts are provisional.

[Screen report](../../logs/analysis/mimir-benchmax-a-v1/set-c/screen-report.csv) reconciles all 446 task and mode combinations into mutually exclusive categories. screen_report.py checks UID uniqueness and quotas. At 18:02:43 the snapshot contained 441,502 lexically clear candidates, 1,929 other flagged candidates, 14,449 placeholders and 42,474 missing slots. All 1,440 EuroEval repairs and the first four WinoGrande repairs cleared the screen. The separate source verifier checked 16 WinoGrande outputs by 18:02:46. Snapshot and live ledger counts differ as generation continues.

## GSM-Symbolic answer audit on 2026-12-17

The earlier English selection and approved-translation counts are superseded for quality purposes. symbolic_check.py verified the 2,000 source rows against their pinned training file and checked source IDs and question hashes against all four test splits. Of 6,607 marked equations, some disagree with their displayed answers or evaluate incorrectly. At row level 169 require inspection, including 67 with no marked equation, 69 where the last equation does not match the final target, 25 with arithmetic discrepancies, 12 display issues and 11 parse issues. Categories overlap. An unmarked final calculation can be legitimate. Correct calculations alone cannot establish unambiguous problem wording.

math_parent.py audits every English parent, including rows with no equation flags. One Gemma edits the problem minimally and supplies a calculation. The second solves the edited problem without seeing the source answer, then reviews the edit and both calculations. math_ledger.py checks both expressions as exact fractions using a restricted arithmetic parser. Slot 153 was confirmed wrong. The source priced 405 minutes at 100 euros per minute as 4,050. Both independent calculations give 40,500. Preserve original UIDs and targets for comparison.

screen.py flags unverified English parents and previously generated translations with missing or stale parent approval. math_local.py translates approved questions and requires independent exact arithmetic and bilingual review. The first launch flagged all three fixed production headers as overlaps, produced no rows and was replaced with a corrected worker. It checks the full prompt hash and length and screens the translated question separately. Generated translations take precedence by language and parent slot. The next launch of generate.py skips the dedicated symbolic queue. Check symbolic-audit.csv, math-parent.data, math-local.data and math_ledger.py before relying on counts.

## MMLU-Pro curriculum and short field audit on 2026-12-17

The initial Pro generator always requested ten options and drew a generic topic. Supersede its rows for release and count them as unprofiled placeholders. pro_plan.py joined 8,221 eligible production IDs to TIGER-Lab MMLU-Pro metadata at the b189ec snapshot. All stems and correct labels matched locally. The shuffled generation plan contains 14 categories and 90 course labels, option count, answer position and length rounded to 20 tokens. No reference questions, choices, IDs or rationales are sent to the teachers. Of these slots 6,816 have ten options and 1,405 have three to nine. The old pilot also overproduced long items with a 287 token median against 166 in production.

pro_author.py started a dedicated queue with unseen subject-specific questions and shuffled distractors. Require an independent solution and an expert review from the opposite model, then run pro_check.py for plan and formatting consistency. pro.data takes priority by slot over synthetic-main. The existing general generator has its queue in memory. Its next launch skips Pro. Coverage reports now exclude old unprofiled Pro rows. Track actual subject coverage, distribution of lengths and acceptance rates before release.

The first chunk_collision.py pass compared exact token windows from the a6960a924a99 snapshot. Of 1,455 matching candidates, 42 were previously clear. These included one-word PIQA stems and short questions about unrelated passages. english_short.py extended the comparison to normalized short fields. short_check.py verified 66 unused train replacements against source labels and offsets including all 42. The overlay in short.data uses original candidate UID and slot. Shared short strings alone do not prove a copied question.

## Semantic review and MATH rebuild on 2026-12-17

The 18:13 search covered the earlier 456,921-row snapshot against 519,272 reference records. It flagged 17,561 candidates against held records and 45,499 within C at cosine 0.90. These sets overlap. semantic_triage.py checks UID, original prompt bytes and group before carrying a hit into a newer inventory. Changed prompts and removed neighbors require another scan. semantic_examples.py saved 2,910 local-only pairs in local-review/semantic-a6960a924a99-8b98e1e38e30. Do not send these comparisons to the generation service. Similarity included both true paraphrases in NQ-Open and TriviaQA and generic DROP questions about different passages. The second search on 458,359 candidates completed at 18:20 with 16,880 held hits and 44,734 internal hits. All 825 rows with exact shared chunks in that snapshot already had lexical flags.

qa_refill.py replaced 1,589 TriviaQA and 313 NQ-Open rows using fresh train records. qa_refill_check.py verified questions and original answer sets. All replacements scored below 0.90 against 955,105 cached chunks and each other and cleared the 18:16:13 lexical screen. The second search used a snapshot taken before these replacements.

The initial standard/MATH selection omitted precalculus and contained near-identical test variants. Supersede that selection. math_rebalance.py matches all 5,000 production prompts locally to establish 35 subject and difficulty quotas. It removes shared number-masked templates, lexical matches and high-cosine matches against references, other tasks and selected math examples. The first replacement attempt prioritized long items and biased the remaining lengths. Randomized target order supersedes it. After removing 29 further flags, math_freeze.py pinned 3,944 training rows and 1,056 deficits. math_stock_check.py verified file digests, source rows, boxed answers and stratum totals. Keep these slots stable while the supplement runs.

math_extra_pool.py used training-only question text to rank NuminaMath 1.5 candidates for retrieval. The subject classifier scored 80.8 percent and the difficulty classifier 42.1 percent on an internal training split. The solver emitted a convergence warning. Classifier scores are insufficient for acceptance. math_extra_screen.py filtered the candidates using cached semantic comparisons and the rebuilt MATH stock. supplement_check.py verified 3,272 distinct training candidates with both upstream validity labels and nonsynthetic source metadata. math_supplement.py requires two independent solves matching the recorded answer, subject agreement, adjacent or identical difficulty ratings, an available matching slot and peer review. This remains provisional and the pool may need expansion.

## Language and instruction checks on 2026-12-17

The dual-model Faroese quality assessment is insufficient. One approved translation included the English word “many” in a Faroese question. fo_gate.py replayed the fixed attached-percent Divvun pipelines and local checks on translated prompts. Findings appeared in seven of eight math-local questions, ten of eleven older math questions and all 23 sampled Faroese Multi-IFEval prompts. These are review signals because legitimate words can trigger spelling flags. screen.py quarantines Faroese instruction and symbolic rows without the additional language check. In fo_review.py only original proper names and exact numeric tokens with a colon-only spelling suggestion can be exempted. Keep the recorded findings. This does not certify native quality.

fo_templates.py uses seven manually authored Faroese templates keyed to verified English parent forms. Recompute the numeric answer independently from template quantities before using a translation. fo_review.py sent 30 eligible instances to both Gemmas for separate bilingual review. Sixteen passed all checks and fourteen were rejected. math_ledger.py applies fo-reviewed.data by parent slot ahead of unconstrained translations. Recheck new parent slots as the English ledger grows.

instruction_mix.py recovered 2,136 slots containing repeat-prompt or nth-paragraph opening constraints across the 20,646 eligible production instruction records. The general instructions.py generator omitted both. instruction-special.json contains checker names and allocated slots only. instruction_special.py generates fresh requests and witnesses and tests the actual production functions plus an independent review. verify_new.py confirmed the special combination counts and the first 35 witnesses. Special items override general items by task and line. General instruction coverage still requires matching the rest of the constraint mix.

## Passage audit on 2026-12-17

The third semantic receipt (4b0df9ac0240) contains 457,825 rows and 14,773 held hits at 0.90. All 745 shared token windows at row level were already flagged. Among previously clear NQ-Open, TriviaQA and MATH candidates there were no held hits. This supersedes extrapolation from earlier snapshots for these rows.

A source split alone did not guarantee CoQA independence. A 1,443-character story appeared twice in the training file and once in validation. Seven C questions used it. passage_audit.py checks raw training question and passage identity and compares normalized texts, available document and query IDs and unigram and bigram TF-IDF similarity against 3,145 held passages. For CoQA, document and query keys fall back to the story hash. The parser now strips the SQuAD Context prefix. It mapped every production reference in these four tracks.

passage_refill.py replaced 864 rows, including the seven exact story hits. Recomputing TF-IDF weights identified one additional passage above the 0.45 review threshold. passage_final.py replaced all 24 of its questions, bringing the total to 888. verify_new.py verified all source offsets and answers. The second post-refill audit mapped all 35,164 candidates across 4,342 passages in DFM DROP, standard DROP, SQuAD and CoQA. No held document, question ID or text matches remained. Maximum passage similarity was 0.431. These checks do not automatically resolve the generic question-only embedding flags. Repeat the semantic comparison on the repaired snapshot.

At 18:34 the final active passage overlay superseded the 888-row intermediate ledger. Within-C overlap review affected 61 DROP questions including five of the replacements. passage_expand.py kept 883 and added 61 unused rows, for 944 replacements total. verify_new.py confirmed the source questions, offsets, answer sets and conversation turns. post-refill3.log mapped all 35,164 candidates across 4,396 distinct normalized passages, with maximum held passage TF-IDF similarity 0.431 and no source ID or text matches. The fourth semantic scan started on the 18:34:14 snapshot before the last 61 changes were screened. Rescan changed rows.

The initial NuminaMath review prioritized high classifier confidence, which selected only predicted level 5 for the first 48 attempts. None passed. math_mixed.py samples eight examples per predicted level and records both models' completion text with a plain answer header instead of JSON. Early runs show truncation even on easier examples. Treat the supplemental pool as unapproved until independently solved and reviewed.

At 18:37 CET on 2026-12-17 both Gemma teachers independently answered a prism exercise with 9 faces and 14 vertices. Numina row 184200 stored only 14. The new math_prompt_gate.py quarantines 60 multiple-blank and 50 raw markup prompts among 3,272 supplemental candidates. It ignores Asymptote blocks because diagrams can show several blanks for a single aggregate question. No stock MATH rows triggered the revised rule. The central screen applies it to existing worker outputs and both math selectors apply it on subsequent starts. The 18:35 lexical snapshot cleared all 35,164 CoQA, SQuAD and DROP slots after passage replacement. The fourth semantic sweep started on the earlier overlay and cannot certify the revised set.

### Follow-up review on 2026-12-17 at 18:42 CET

The 18:38 lexical snapshot cleared 440,733 of 500,354 slots. The independent verify_new.py run checked 944 passage replacements against their original source, 114 constraint-specific instructions, and 19 Faroese templates. next_semantic.py follows the fourth semantic process by PID and start time, requires its terminal triage output and runs a fresh lexical snapshot before the fifth search.

fo_review.py now follows verified English parents until math-parent releases its lock. Its separate --extra worker covers six more source families through fo_more.py. The first seven rendered examples from five families passed Divvun before dual review. The sixth handles a feminine age question. The free-form fo_repair.py pilot stays outside the ledger. Its first run rejected the fixed production header as overlap, corrected by checking all exercise segments and the complete prompt hash separately. Nine of ten edited drafts then failed Divvun. The sole automatic pass used masculine “gamal” for Ella, so even two teacher approvals plus Divvun and a correct arithmetic expression are insufficient. Keep the template wording “gomul” for this example.

The first two math_mixed.py dual approvals also remain outside the ledger. An even function with period π has multiple valid answers, and the divisor-count prompt was ungrammatical. The revised math_prompt_gate.py flags seven potential non-unique supplemental questions in addition to the prior 110 issues. Three uniquely solvable stock cases have prompt-hash-specific explanations, with the remaining hyperbola item held for wording review. math_direct.py pilots 50 numeric questions with independent final answers, pinned Numina problem and solution lookup, dual solution review and difficulty classification. Early truncation is frequent. Neither pilot automatically promotes candidates.

### Passage component review and MMLU format drift, 2026-12-17

The fifth snapshot dc54c27486efc1a1669e5a9a939cb93c430a42dcaecc3be512d506067596a5a2 has 458,773 candidates and 441,026 lexical passes. qa_chunk_audit.py verified every passage token chunk against the semantic vector index for 35,164 QA rows, then compared 12,119 chunks from 4,396 distinct passages with all 442,616 held and 522,583 within-C chunk entries. Within-C search excludes the same passage family. The 0.90 context threshold flagged 216 rows across 20 passages against held data, with 79 standard DROP, 132 dfm DROP and five SQuAD. qa_pairs.py preserves the paired texts locally including reword references. The pairs include different sports events described similarly and topic overlap across languages. This filter alone cannot validate a question. Additional question-only alerts and internal similarities still need review.

passage_v4.py targets all 216 plus 200 other rows with probable missing fields such as omitted areas, measurements and dates. It rejects the same defects in replacement source passages. verify_passage_v4.py checks mapping to the previous slot, full raw text, conversation history and all reference answers. Only local source training rows are eligible. Earlier passage snapshots remain historical evidence.

mmlu_profile.py measured 552 provisional MMLU generations against the 14,042 held items. Median tokens were 112.5 versus 78 and median stem words 39.5 versus 19. The correct choice was uniquely longest by word count in 26.09 percent versus 17.16 percent, a possible shortcut. mmlu_matched.py is an isolated 114-item pilot using two slots per subject. It independently shuffles subject-level length profiles and answer labels, passes only length targets and course information to authors, and retains the second teacher's blind explanation. Do not mix the pilot directly into the running generator's outputs. Check subject and length balance, semantic overlap and actual distractor quality before promotion.

At 18:49 CET the v4 passage ledger superseded v3. promote_v4.py retained previous/passage-refill-v3.data and wrote passage-v4-receipt.json. There are 1,351 active replacements after retaining 935 old rows and switching 416 slots (164 CoQA, 161 dfm DROP, 86 standard DROP and five SQuAD). The source verifier checked all 1,351, including exact conversation prefixes. The 416 new contexts scored below 0.89 against held chunks and below 0.32 on lexical passage similarity. The fifth scan describes the preceding ledger. A sixth scan and component reconciliation are queued behind it. The joint release gate remains open.

At 18:50 CET all 35,164 QA slots passed the lexical screen. The active parquet contains every one of the 1,351 replacement rows and none of the 416 retired UIDs. Overall 441,470 of 500,354 slots passed this screen.

The numeric math_direct.py pilot ended with 23 truncations, 21 answer mismatches, three classification failures and three dual approvals, all predicted level 1. Four inspected disagreements involved multipart questions stored with one target. math_prompt_gate.py now sets multipart-review for supplemental prompts with several questions or numbered subparts. It caught all four observed cases and flagged 519 for review, bringing the union of supplemental quarantine flags to 624 of 3,272. No direct pilot results have been promoted.

See [follow-up audits](mimir-benchmax-c-audits.md) for subsequent source repairs and scans.

## Tool and coding verification on 2026-12-18

The proof report previously omitted BFCL and generated code even when review receipts existed. In the Set C directory, `bfcl_gate60.py` now reconstructs calls and schemas from the pinned xLAM train archive, compares call and tool counts to A+B, excludes held tool names and queries, and requires exact answers from both Gemma models. Of 246 slots, 245 pass the lexical screen and 242 also clear exact and semantic exclusions on snapshot `101a55dc8927`.

`code60.py` reran both solutions in the isolated scorer for 312 generated or repaired rows. It checked test diversity, exact output representations, input mutation and HumanEval examples. Of these, 311 passed. The independent solution for `merge_time_intervals` failed the strict check. This is separate from the earlier repair of `consolidate_intervals`. The pinned `code_gate60.py` also checks matching signatures, provenance and live versus snapshot identity. Original MBPP source rows require separate verification.

`python check60.py <snapshot-directory-name>` projected 480 provisional matches on that snapshot, including 242 BFCL, 107 MBPP, 121 MBPP+, six HumanEval and four HumanEval+. Both gates feed `confidence_now.py`. Use the next stable manifest for the combined total. The execution checks cannot establish correctness on untested inputs or rule out conceptual duplicates.

## Source MBPP and MMLU-Pro refresh on 2026-12-18

`mbpp61.py` matches 34 selected MBPP training examples to pinned source archives, checks disjoint source IDs against production, and records four additional boundary cases per example. The first run incorrectly used the first function definition for slot 15, which was a helper. The superseding `mbpp61b.data` uses the public entry point from each displayed assertion. All 34 source implementations and 68 blind Gemma solutions passed their original and expanded tests in the isolated scorer. Every negative control failed. All 34 cleared overlap on snapshot `101a55dc8927`. The probes are audit evidence. The production-style reference tests remain unchanged.

`pro_ledger62.py` added 54 MMLU-Pro candidates to the existing 374 supplemental rows after checking that every prior record was unchanged. `pro_replay62.py` reapplied the stem and answer-length checks. The eligible pool changed from 757 to 844, dropping three and gaining 90. `pro_gate62.py` retains earlier decisions only on identical eligible rows, preserves the manual overlays and requires both editorial votes from `pro_review62.py` for newly eligible items. The 90 include rows already present in the primary source stream. Do not add these counts together.

The initial cross-process MBPP replay failed because Python set representations can change element order across hash seeds. `mbpp61.render` now emits deterministic literals without changing the saved results. Replays under `PYTHONHASHSEED` 1, 2 and 3 matched all 34 pinned records. `resume62.sh` resumed at confidence verification on the unchanged snapshot after the failed process exited.

Assistant review of the next five jointly accepted language items admitted Serbian slot 23 and held four for spelling, unnatural wording or unsupported evidence. These judgments remain provisional. They are recorded by content digest in `language-manual47.data`.

## BBH demonstration reassignment on 2026-12-18

On snapshot `9a2c1e98bd3f`, the 3,896 BBH rules prompts had 1,071 targets below 0.90 cosine against other rules components, held BBH questions and the remaining C BBH questions. Only 232 had all three demonstrations clear as well. `bbh63.py` leaves those 232 unchanged. It exchanges demonstrations with blocked-target rows within a subtask, matching the answer and number of choices at each position. The target, its slot, and its answer stay fixed. All 15,584 original component IDs occur exactly once. No blocked donor becomes eligible through this exchange.

`bbh_check.py bbh63.data` verified the renderings and answers for all 3,896 prompts. `bbh_text63.py` solved all 3,812 displayed questions in 953 locally clear prompts without the stored construction trace. The gain of 721 is provisional pending the full cross-task scan. `bbh_gate63.py` pins the inputs and scores and checks the permutation and both live and snapshot records. The checks do not establish difficulty parity. Shapes, arithmetic, object counting, navigation, penguin tables and temporal sequences still had no locally clear target. Preserve the threshold.

The second screen attempt stopped when the instruction ledger moved Serbian instruction `19803c190e51` from slot 18 to 103. Both require no commas. `instruction_recovery_gate37.live_slots` now follows the exact prior UID and task only under an identical checker signature, retaining the assistant prompt check or replaying the source edit. Projection and proof use the same mapping. After the failed job exited, `coverage62.sh` resumed rounds 2 and 3 with output in `coverage63.log`.

## Faroese school mathematics on 2026-12-18

Snapshot `9a2c1e98bd3f` contained 116 provisional Faroese symbolic questions out of 2,000. English parent coverage was 1,341. `school64.py` and `school65.py` render assistant-written Faroese problems from exact source patterns in the verified English subset. The first wave covers file transfers, boxes of pencils, flower percentages and harvests. The second covers reading, hotel rooms, ferry capacity and seashells. The tree problems remain held for unresolved Faroese vocabulary, and a file problem failed the expression comparison.

`prepare64.py` and `prepare65.py` staged 45 and 42 problems respectively after checking the parent, recomputing the answer, comparing arithmetic structure, screening for overlap and running the full Divvun profile. Use the explicit import of the current renderer after the older review helpers. The initial import order selected an unrelated renderer and failed before writing any candidates.

`review64.py` and `review64.py 65` use the shared audit runtime to request independent bilingual decisions from both Gemma models. `school_gate64.py` pins both staged files, checks source and rendered text, and requires two accepts. `math_ledger.py` projects accepted items before automatic translations. `symbolic_gate40.py` requires the same English parent to pass in the same snapshot. The staged count is not an increase in verified coverage. Repeated wording across variants can still fail the global similarity check.

## Production format and coverage on 2026-12-18

Manifest `81781f5a3e79` verified 434,528 provisional rows. All 721 new BBH rule prompts cleared global checks. Total BBH rose to 993 with the language additions. Difficulty equivalence remains open.

The earlier 256 English EuroEval HellaSwag candidates all came from WikiHow and used a different option format. `hella66.py` supersedes this selection. `hella_gate66.py` verified all 256 production questions against the original validation contexts, options and answers. It checked the replacement set against the pinned training archive, excluded validation and test documents and the 20,084 English DFM and Standard documents, and required unique documents, unambiguous source labels and four distinct options. It matched the joint distribution of domain, correct letter and whether the correct option is longest by character count, with 180 WikiHow and 76 ActivityNet rows. Character count percentiles 10, 50 and 90 must each be within 10 percent of production in each domain. Production uses lowercase letters. Run the global screen before counting the replacements.

Danish PIQA has 95 A keys and 13 B keys in production. `piqa67.tsv` contains 36 assistant-authored Danish practical questions. The draft bank balances correct letters to avoid teaching the production position bias. `piqa_review67.py 67` sends the second Gemma model reversed choices, requires both blind answers and both editorial approvals, then projects accepted rows in the production wrapper. `semantic_full.components` compares the question alone and the question with both choices, stripping the fixed instructions on both sides. All 108 original wrappers parsed, as did the training and panel inputs. The old 18 synthetic candidates still lack proof. `coverage67.sh` queues three further scan rounds on the shared lock.

Both Faroese school review waves finished with 49 dual approvals out of 87. No hotel or harvest question passed both editors. Review decisions are binary so the precise reasons are unknown. `school68.py` rewrites those two families, keeping all quantities and answers. All 22 changed prompts passed Divvun and expression checks and entered fresh dual review. Prior rejections remain excluded.

See [reading comprehension](mimir-benchmax-c-reading.md) for the December 18 multilingual Wikipedia source recovery.

See [Set C verification](mimir-benchmax-c-verification.md) for reservation replay and projection checks.
