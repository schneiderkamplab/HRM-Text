---
type: Plan
title: Mimir BenchMax C reading comprehension
description: Source replay, language coverage and passage quality for multilingual Set C reading tasks.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-18
confidence: high
---

# Mimir BenchMax C reading comprehension

This continues the [Set C plan](mimir-benchmax-c.md) and [generative source audits](mimir-benchmax-c-generative.md). Scripts and receipts are in `logs/analysis/mimir-benchmax-a-v1/set-c/`.

## Multilingual Wikipedia coverage on 2026-12-18

All available candidates for Greek, Latvian and European Portuguese had upstream document conflicts on the 81781f5a snapshot. The early reserve filter also required an ASCII question mark. This excluded 5,003 Greek source questions ending in a semicolon. The Portuguese source uses the directory `pt-pt`. The training file was downloaded from the same pinned revision of alexandrainst/multi-wiki-qa and verified against its LFS digest. Use European Portuguese for the production task ending in `-pt`.

`wiki69_excerpt.py` extracts disjoint runs of complete paragraphs from previously unused articles. It excludes held titles, passages, questions and the earlier reserve selection. It preserves the exact source characters and requires a unique contiguous answer at the original offset. It also checks punctuation, token budget, malformed text and shared spans. Up to four disjoint passages may share a document. Keep the document hash and the precise passage hash separately. `wiki69_score.py` checks both passage and question chunks against A+B and C. `wiki69_select.py` enforces within-bank uniqueness and assigns candidates to flagged slots of similar length.

Of 865 candidates, 635 matched open slots and passed preliminary screening against ad706be1. `wiki69_gate.py` replayed all 635 from 313 articles before `wiki69_review.py` started. The bank digest is `1613405aadcf19a99234e566b2d71c1aa0972a7b2cd24a71e3358bfae5c26d40`.

| Language | Staged | Median prompt tokens | Production median |
|---|---:|---:|---:|
| Greek | 232 | 558 | 886.5 |
| Latvian | 183 | 446 | 747.5 |
| European Portuguese | 220 | 398.5 | 570 |

Require both blind answers to match the source exactly and both editors to accept. Do not silently normalize inflection or quotation marks after a mismatch. Document `836cdfa506a9` is held for inconsistent Ozoma and Ozomo spellings despite joint acceptance. The source subset is shorter than production. Review the final length distribution and difficulty before release. A source match alone cannot establish equal difficulty.

The follow-up `wiki70_excerpt.py` extends the search to the remaining 18 languages, favoring longer passages for the first question per document. `wiki70/` holds an isolated copy of the ad706be1 search bank and the candidate snapshot so the live screen can advance. The 4,165 initial pairs still require similarity selection, source replay, blind answers, editorial votes and a combined scan. `wiki70/review.sh` waits for scoring to finish and checks the count before selection and replay.

## Selection replay on 2026-12-18

The second selector assigned 3,042 passages from 1,431 articles to open upstream-conflict slots in 18 languages. The bank digest is `666df754c4a2f2f92bbd961e9c26e965c7a45a8670c21c471c171e6818b35b65`. The selection contains two Danish and 183 English questions, queued first. `wiki70_gate.py` independently checked the original article and span offsets before launching reviews. `wiki70_check.py` confirmed no shared candidate IDs, displaced rows, documents or passages between the two banks. It checked the slot mapping, prompt length and component parsing for every selected row. Combined staging covers 3,677 pairs from 1,744 articles. Live count changes depend on votes and the next semantic scan.

The ad706be1 manifest preceding the new QA projections contains 435,010 provisional rows and 262 complete tasks. All 256 revised EuroEval HellaSwag examples passed. The Faroese symbolic math subset reached 160. The Danish PIQA draft batch received 29 paired approvals, 14 A and 15 B, after this screen started.

## Serbian and Bosnian summary language audit on 2026-12-18

`sr71_profile.py` replayed the same low-accuracy Lingua detector used in `summary_lang22.py`. All 256 Serbian production articles and all 256 Serbian candidate articles use Latin script. The detector classified zero article and summary pairs as Serbian on either side. It classified both parts as Bosnian for only 28 production and 36 candidate rows in the Bosnian task. These labels cannot reliably distinguish the two tasks. This does not imply that all training rows are in the requested language.

`summary71.py` verified the pinned EuroEval train articles, summary references and source split exclusions. It retained the original pair alignment floor of 0.1 and first-place character TF-IDF match, held unsupported numeric strings, direct copies, suspiciously long answers and shared spans, and compared the answers to held and candidate prompts and summary references. Exclude the answer's own document from its prompt comparison. On ad706be1, 196 Serbian and 190 Bosnian rows qualified for fresh editorial checks. The bank digest is `52266c83d84d9008b4c5cfb3102c2f67868c08bb5756ee9e90d52d03288ae783`.

`summary71_review.py` asks both Gemma models to check the language variety, news prose, main point and every claim and attribution against the visible article. `euro_summary_gate.py` now supersedes detector-only language acceptance for these two tasks. It requires the pinned source and pair proof plus two positive editorial decisions bound to the exact pair digest. This also sends the 32 previously counted Bosnian examples back through the stricter checks. Keep all other summary language checks unchanged.

## Danish PIQA integration on 2026-12-18

The first fourth-round screen exited because it referenced the parsed choices before parsing the Danish wrapper. `screen.py` now parses the two options before validating them and compares the question and both options without the shared instructions. The repaired branch passed all 29 approved items from `piqa67.tsv` and the restarted lexical screen matched all 29 live proofs. `piqa72.tsv` adds 32 assistant-authored drafts for the same blind, reversed-order and dual editorial review. Read completed waves in ascending order to preserve assigned slots.

## Manual summary review on 2026-12-18

Manual inspection rejected the first five jointly approved summaries. This supersedes relying on dual approval alone for the Serbian and Bosnian recovery cohort. `summary71_gate.py` requires a digest-bound manual decision. Two assistant corrections preserve the conditional April 12 ceasefire and omit an unsupported museum name respectively. The initial scoring attempt stopped on a cohort identity assertion. `summary73_replay.py` retained the 386 original selections and excluded each replacement's own prior answer from its comparison. Both corrections passed numeric and similarity checks and both Gemma reviews. `summary73.project` checks the original article, answer, group and source before substitution. Count them only after a refreshed full screen and manifest.

## Danish PIQA expansion and snapshot bf429bbb on 2026-12-18

The stable provisional manifest contains 435,267 distinct UIDs across 446 target cells, 262 cells complete. It includes all 14 retained mmlu74 questions and none of the 18 manual exclusions. Danish PIQA contributed 29/108 in this snapshot. The first two Danish batches subsequently reached 54 dual approvals. The next 24 assistant-authored items in piqa75.tsv are pinned in piqa_gate67.py. Run `python piqa_review67.py 75` to resume interrupted reviews with reversed option order on the second teacher. Only count manifest entries after global screening.

## WinoGrande replacement review on 2026-12-18

wino76.json (34b1362ce023) freezes 337 additional English training candidates, 195 standard and 142 DFM. wino76.py uses the first 1,408 original votes and 332 prior replacement decisions. It excludes the first 1,025 translated parents, previous selections and their conflict neighbors. wino_gate76.py rechecks current translated parent use. audit76.py reproduced both frozen banks and tested all 2,534 projected source lines, UIDs and task slots for uniqueness with the new alternatives taking precedence in the dry run.

Resume with `python wino_review76.py`. Each item needs independent solves with reversed order and two editorial approvals. Seven initial manual holds include ambiguous referents and unnatural constructions. Inspect remaining dual approvals with `python wino_gate76.py` and record decisions via `wino_gate76.mark({source_line: 'ok'})` or a rejection reason. The pinned UID ties the decision to exact content. Only manually accepted alternatives enter the existing wino59 projection and proof path. The full similarity screen and provisional manifest still apply.

## Science and coreference inspection on 2026-12-18

science77.py records manual decisions on entries 67–98 of qasc-pending42.txt. Eleven passed. Twenty-one were rejected for reasons including external work omitted from a constant-speed energy argument, competing valid responses and nonsensical distractors. audit77.py replayed all 32 content digests and verified the 11 retained and zero rejected drafts among 53 projected rows with unique slots and UIDs. The first five dual-approved wino76 examples reviewed manually yielded two approvals. The other three had pronoun disagreement, insufficient evidence about nail length or a weak inference from game preferences. These additions need a subsequent screen before counting.

## Symbolic arithmetic recovery on 2026-12-18

symbol_gate78.py rechecks a pinned set of reviewed templates in questions78.txt (d0aa71e27cd7) where structural expression comparison had rejected equivalent calculations. The independent results for families 36, 57, 148, 100 and 180 are one quarter of earnings, one fifth of the butter, four fifths of winnings less the fee, five twelfths of sales and three eighths of the initial book budget respectively. The replay checks both English calculations against the original target and tests translated quantities in order, currencies, participants, parent identity and translated calculation. No changed-key cases or previously replaced families qualify. symbolic_gate40.py now applies this narrow recovery after the existing source replay.

audit_symbol78.py found 79 of the 80 new proofs matched snapshot bf429bbb and the live screen with exact and cosine exclusions applied. These comprise 51 English, 18 Danish and 10 Swedish questions. One further Danish proof did not clear that comparison. Wait for the next stable manifest before adding these to overall coverage.

## Second symbolic arithmetic recovery on 2026-12-18

symbol_gate79.py pins questions79.txt (5f86cd95f693) and independently derives answers for six more families. The checks cover marble loss and gifts, uncommon cards per pack, attendance and canteen fractions, weighted allowances, admissions by school, and pizza portions by participant. The jelly-bean items remained held because they do not exclude coconut flavor among non-red beans. No changed targets qualify. audit_symbol79.py verified all 70 additions against the live screen and snapshot bf429bbb with parent, exact and similarity checks, comprising 43 English, 16 Swedish and 11 Danish questions. Overall coverage still depends on a fresh stable manifest.

The next 14 dual-approved WinoGrande candidates yielded eight manual approvals. The six exclusions include a stereotype and an unsupported link between writing ability and statement length.

## Faroese math batch 80 on 2026-12-18

school80.py and prepare80.py produced 30 assistant-authored Faroese items in previously empty slots with eligible English parents. They cover 12 fabric-area, 11 semester-budget and seven digit-memory questions. Divvun flagged the initial spellings of pi and square feet and a compound for piece of fabric. The revised forms use π, ft² and “eitt petti av toyi”. All 30 passed the existing full checker, arithmetic comparison, expression structure and source-slot checks. No dictionary exceptions were added. school_gate64.py pins school80-stage.data at 409efd6ca315 and includes the new wave in the existing approval path. Resume with `python review64.py 80`. Dual approval, verified English parents and the global screen are still required.

## BBH component reassignment on 2026-12-18

Stable snapshot eee8ef42 contains 435,780 provisional rows including 1,022 BBH rows. bbh81_plan.py and bbh_gate81.py reassign unused clean components between demonstration and target positions inside each subtask with matching answer and option counts. This extends the earlier demonstration-only approach. The 306 changed prompts had no intersection with the 1,022 provisionally accepted IDs. All 15,584 component questions in the 3,896-row bank remain unique. bbh_text81.py independently solved all 368 components of the 92 newly eligible prompts. The other 214 changed prompts remain outside this proof. No threshold was changed.

bbh_live81.py pins bbh81.data (a9a1095dc29b), replays the permutation and checks exact live and snapshot matches. source_slots.py, confidence_now.py and bbh_components.py use this path. These 92 require the next global screen and manifest before counting.

## EuroEval WinoGrande verification on 2026-12-18

wino82.py pins the first 1,043 localized rows to the original WinoGrande XL training split, slot plan, original answer and ordered source options. wino_score82.py embedded the English parents separately from the rendered prompts. Maxima across those parents were 0.824 internally, 0.859 against the held inventory and 0.804 against other C rows in eee8ef42. The additional ceiling is 0.895. The ordinary global screen on rendered questions remains in force.

wino_review82.py queued 1,041 lexically clear prompts, prioritizing the four zero-coverage variants (Danish, English, Spanish and Dutch). It requests two independent answers in opposite orders followed by two comparative editorial votes. wino_gate82.py requires a manual decision bound to the pinned UID before confidence_now.py can count a prompt. Run `python wino_gate82.py` for pending texts and use `wino_gate82.mark({parent_line: 'ok'})` or a rejection reason. Four of the first five dual approvals failed manual review, including a Spanish gender shortcut and a missing preposition. The English sandwich item passed.

## Bosnian manual corrections on 2026-12-18

Seven manually reviewed Bosnian references were withheld. Four articles had conflicting dates, repeated passages or extensive spelling issues. summary83.py corrects the remaining three summaries to restore the main event, name the specific election decision and repair an incomplete headline. summary83_replay.py compared all three together with the two earlier Serbian corrections against the pinned bank and held inventory. Maximum score among the three was 0.7254. Both models approved all three. audit83.py verified exact original article and label matches before substitution and preservation of source identity. The next coverage rounds in coverage83.sh wait on the existing coverage lock. These edits are outside the current round-six input. The first 14 manually inspected wino82 dual approvals yielded seven retained candidates in English, Spanish and Dutch.

## Danish WinoGrande editing on 2026-12-18

Manual inspection caught a Danish lige/lide substitution and a tense mismatch despite two approvals. wino84.tsv contains 31 assistant revisions preserving the original English parent, option order and key. The first launch stopped before dispatch because item 12331 duplicated the original. Rewording the sentence and pinning the new digest fixed it. The second launch queued 31 items in wino84b.log. Resume via `python wino84.py`. audit84.py replayed the full 1,043-row bank with all revisions and found 1,043 unique IDs. All 31 prior IDs also matched live source slots. wino_gate84.py requires reversed independent solves and two positive editorial votes before substitution. The screen and confidence checks require the revised text and UID, excluding inherited original votes.

## MMLU draft rematching on 2026-12-18

Of the 170 exam35 attempts, 105 failed the token or option profile before any solve. exam85.py used minimum-cost assignment over open reserved slots of the same subject and the original profile checks. It rerendered 68 distinct drafts in 11 subjects without a live slot collision. exam85.json (b67ae133b5de) pins the assignments. exam_gate85.verify replayed the 68 source drafts, authors and profiles. exam_review85.py requests independent blind solves and two editorial decisions. Inspect passing candidates with `python exam_gate85.py` and record decisions via `exam_gate85.mark({line: 'ok'})` or a rejection reason before screening.

Separately, mmlu85-frozen.data (58f1a142326a) pins 12 new precision approvals. Manual inspection retained three and excluded nine for reasons including answer cues, missing qualifications and weak distractors. mmlu85.py replayed the three with no prior batch slot collisions.

## Round seven and MMLU corrections on 2026-12-18

Manifest 92c73ea4 contained 436,270 distinct provisional rows across 443 tasks, including all 92 BBH reassignments. The two empty tasks were Bosnian LR-Sum and Danish WinoGrande. Eight of the 31 Danish edits passed both solves and both editorial checks. audit86.py matched all eight and the three Bosnian corrections to their exact rendered prompts, keys, sources and groups in the round-seven screen. All 11 were lexically clear. Global similarity and stable manifest inclusion remain separate.

Of the first eight dual approvals in exam85, manual review retained slots 2357 and 4674. Defects included missing questions, a confused economic model and a mismatched regressor. exam86.tsv contains eight replacement items for rejected or failed slots. The new LRU answer is seven misses and one hit. exam_gate86.py reproduced all eight distinct revised slots against their profiles. Resume fresh solves and editorial checks with `python exam_review86.py`. No original votes transfer.

## Subject-based MMLU assignment on 2026-12-18

Six of eight exam86 rewrites passed both blind solves and both editorial checks. The LRU and vertical-demand questions each had one negative editorial decision and remain withheld. The exam85 manual review also found incomplete stems and unsupported claims about effect size or direction among dual approvals.

topics87.tsv and plan87.py reserve 321 unoccupied slots for high school psychology, philosophy, marketing, high school geography, prehistory and sociology. plan87.json (b7927a8e5ebd) excludes preceding reserved plans. exam87.py generates a fresh application or comparison with an explicit question and selects the closest open same-subject profile within the existing tolerances. It preserves the author identity when reordering options to match the assigned label. exam_review87.py consumes new drafts while generation runs and records independent answers and editorial decisions from both models. exam_gate87.py replays original drafts, slots and receipts. Inspect pending cases with `python exam_gate87.py` and use `exam_gate87.mark({line: 'ok'})` or a rejection reason. Only manual approvals enter the next screen. Early profile matching statistics do not measure quality.

## MMLU-Pro proof refresh on 2026-12-18

pro_replay88.py replayed the source, solution, course, option count, answer position and length controls. pro-proof88.json (31beb090b7e3) supersedes proof62 for current selection. The new set contains 1,028 source-checked items, including 189 additions and excluding five prior entries after recomputing the longest-answer allowance. One excluded item previously matched the live verification path. The refreshed supplemental file retained 424 identical records, added 102 and removed four whose slots now belong to the primary source. audit88.py matched all 1,028 against unique slots and stems before pro-extra.data was atomically replaced. These are candidates, not an approved count.

pro_review88.py queued 189 comparative editorial reviews. pro_manual88.py lists pending dual approvals. Use `pro_manual88.mark({line: 'ok'})` or record a rejection reason. pro_gate88.py retains the earlier reviews and manual corrections, requiring a manual decision for each new dual approval. Of the first four, only slot 5837 passed manual review and an exhaustive Boolean truth-table check. The other three had scope, cueing or distractor problems. The production-style screen and global comparison remain required.

## First full task representation on 2026-12-18

The stable manifest 1797558673514809963-90a01a2dcb87.provisional.parquet contains 436,600 distinct UIDs of 500,354 slots. All 445 production tasks and 446 task/mode combinations have provisional examples. Only 262 tasks meet their full count. The remaining 63,754 slots comprise 39,250 missing, 11,085 flagged, 7,090 awaiting evidence, 4,353 internally similar, 1,402 similar to held data and 574 placeholders. These are first-failure counts.

audit89.py found all eight Danish revisions plus two of three Bosnian corrections in the manifest. The election commission article exceeded the unchanged threshold against held and internal text (0.9224 and 0.9319). The task totals are nine Danish WinoGrande and two Bosnian LR-Sum. summary89.py prioritizes remaining articles without current similarity hits. Manual inspection excluded three more original Bosnian pairs for source or attribution defects. manual89.py also recorded 19 approvals among 40 additional English WinoGrande candidates for future screening.

## English to Danish translation audit on 2026-12-18

translation_replay90.py extends the prior 709-row replay to 943 completed candidates. All 639 previously cleared references were reproduced and another 226 cleared the initial checks. The remaining 78 have at least one hold for language, disagreement, duplicate or collision. Seventeen production-profile slots still lack candidates. The refreshed proof fb63e394d553 supersedes the earlier snapshot for source checks.

Inspection of 61 short new pairs and one longer pair selected 36 for a second editorial pass and held 26. translation90.py queues 839 original pairs including the earlier 639 for two independent language reviews. translation_gate90.py removes negative or invalid decisions from provisional eligibility. Earlier matches remain provisional during review. New pairs require manual and dual editorial approval. Run translation_gate90.py to inspect pending dual approvals and record decisions via `translation_gate90.mark({slot: 'ok'})` or a rejection reason.

Of 13 assistant revisions, 12 cleared language, exact overlap, numeral and chrF++ checks. Slot 630 remains below the agreement threshold. translation_gate91.py queues both reviews against the pinned revisions. audit91.py replayed the substitution of all 12 while preserving 943 distinct source IDs and slots. Only dual approvals can replace original labels in a subsequent screen. Do not append additional candidates to translations.data without extending the frozen source replay and hash checks.

A further nine dual approvals received manual review on December 18. Five passed unchanged. Four required revisions for an inferred gender, idiom, register or redundant phrasing. All four revisions cleared translation_review92.py and audit92.py preserved all 943 distinct IDs and slots. Both reviewers accepted 132, 552 and 890. Slot 133 remains held on disagreement. translation_gate91.approved now combines disjoint approved revisions from both batches for the next screen and snapshot replay.

## Science and social science review on December 18

In the Set C directory, science93.py records the manual review of QASC pending lines 99–120. Eleven passed. Rejections included missing heat conduction, an unsupported assumption about hydraulic head and an intact animal treated as isolated cells. The first 12 dual approvals inspected from exam87 yielded one usable sales orientation question. The others included ambiguous explanations, answer leakage or inadequate premises. This small selected sample warrants continued manual review.

exam94.tsv replaces ten rejected drafts. exam_gate94.py replays all ten against the original slot profiles and pinned bank. Both teachers must independently solve and approve a revision before source_slots.py can select it. confidence_now.py checks matching fields and flags in both snapshots. The coverage94.sh follow-up uses the existing coverage54.lock for rounds 10–12.

Nine of the ten exam94 revisions passed both blind solves and both editorial checks. Both teachers chose the correct fixed-ratio answer on slot 5029 but one rejected its quality. Keep it held. Snapshot c9e63d32 contains 436,885 provisional IDs and none of the 250 original navigation prompts. Their 1,000 move sequences are distinct, yet all 250 targets failed the internal component similarity screen in bbh81_stats.py. A different rendering must preserve the moves and independently reproduce answers before the global similarity check.

nav_search95.py encountered an overlong variant during its ninth search pass and produced no bank. The separate four-pass nav_search96.py kept 177 route descriptions with pairwise cosine below 0.89. nav_gate96.py pins this bank and replays the permutation, preserving each answer position. It parses every chosen instruction, matches turns and distances against the original proof and solves the route. Across 118 changed prompts only 44 complete groups can enter the proof. The other 74 are donors. All 15,584 questions remain distinct. The projection feeds source_slots.py, confidence_now.py and bbh_components.py. The previous screen returned zero matches as expected. Require full lexical, semantic and manifest verification. nav_search97.py extends the 177 with a pre-encoding length check that skips oversized variants without truncation.

nav_gate97.py supersedes the first navigation projection. The length-filtered search ended at 235 candidates and the replay preserved all 44 prior groups exactly. Of 155 changed prompts, 58 complete groups can proceed. All 15,584 component questions remain unique. The source tag nav96 remains common to the two projections for replay. The round-nine screen predates this change and contains no nav96 records.

The next eight manually inspected exam87 approvals failed on ambiguities, duplicate options or unsupported premises. exam98.tsv rewrites these items. All eight retain their subject and target answer position. Slot 10211 received two different blind answers, neither matching the key, and remains held. Separately, freeze99.py pinned another 12 MMLU candidates excluding all prior frozen cohorts. mmlu99.py held eight on manual inspection and replayed the other four against the live screen. These checks do not establish global similarity clearance.

## Faroese math and stock consistency on December 18

school100.py and school101.py yielded 46 and 39 translations respectively after checking the parent, peer calculation, operation structure, template, exact overlap and full Divvun results. The second batch corrected day names and poultry vocabulary before pinning. Run review64.py with 100 or 101 for independent editorial reviews. school_gate64.py replays both banks and requires both approvals. A clean spelling check alone is insufficient. The first 16 completed pairs in batch 100 had only two dual approvals.

The 436,885 count for snapshot c9e63d32 is historical. Withdraw four provisional rows for English and Danish slots 520 and 872. Their arithmetic results matched the keys but weekly losses of 63 or 56 geese exceed the initial 50. flock101.py also detected a Swedish copy at synthetic-main row 1193 outside that provisional manifest. screen.py checks each species rather than the aggregate stock for the whole family across languages. Exact depletion is allowed. confidence_now.py excludes affected IDs in either the snapshot or live screen during the transition. Future revisions must resolve the impossible premise across all translations.

Manifest c835a1c4 has 437,114 provisional IDs and none of the five infeasible poultry versions. flock102.py shifted 20 birds from turkeys to geese in the initial inventory so all species remain positive throughout, preserving the total, arithmetic structure and results 107 and 319. Both teachers reproduced both calculations, but one rejected both English parents on editorial review. No translations from this round qualify independently.

flock103.py supersedes those drafts in symbolic_fix_gate41.py and symbolic_gate40.py. It specifies a closed inventory and transfers each afternoon from Monday through Sunday. The eight pinned variants passed exact, feasibility and arithmetic checks and the Faroese variants passed Divvun. flock_review103.py requests independent expressions and strict editorial votes before flock_gate103.py can replace any parent or translation. audit103.sh waits for all eight receipts before replaying the source and proofs. A translation requires an accepted English parent and subsequent global checks.

audit103.py verified both English, Danish and Swedish repairs. The initial Faroese wording led the 31B model to count six days and the 26B model to subtract only one day of transfers on both items. flock105.py explicitly says “Í sjey dagar á rað” and retains Monday through Sunday. Both models independently derived seven days and approved both revisions. flock_gate105.py combines the six earlier approvals and the two revised Faroese items. audit105.py replayed all eight proofs. They require a new screen and similarity pass. Round ten already has all 58 navigation prompts lexically clear with matching source fields.

Batches 100 and 101 completed with 14 of 85 dual approvals, 67 decisions where only the 31B reviewer accepted, one where only the 26B reviewer accepted and three dual rejections. diagnose104.py examines two fixed items from each of 12 families across batches 64, 100 and 101. It adds reference arithmetic and pairs each translation with a deliberately altered numeral. diagnose_report104.py checks the receipts. These are diagnostic examples only and must never enter training or replace a screening decision.

## Danish WinoGrande follow-up on December 18

Manual inspection of 11 dual approvals in wino82 held eight. Item 26070 had Norwegian vocabulary throughout despite the Danish prompt suffix. One of the three passing items, 17179, already has a reviewed rewrite in wino84. wino106.tsv provides 13 separate Danish edits without touching accepted wino84 replacements. wino_gate106.py requires both independent solves with reversed option order, two editorial approvals, then matching fields in the screen and snapshot.

danish107.py checked 13,547 live prompts tagged da with provisional IDs in c835a1c4 for at least two distinct terms from a short Norwegian marker list. The one hit, a Chamonix passage, used the proper name Mer de Glace and the Danish infinitive nå. Do not automatically reject these hits. This diagnostic cannot exclude language mixing outside the vocabulary tested.

Both reviewers rejected all 24 intentionally corrupted Faroese controls. With explicit arithmetic, 31B approved 17 of 24 originals and 26B approved 10. Their earlier approvals were 21 and eight respectively. The additional context did not resolve the disparity. There is no independent native quality label here, so neither false rejection rates nor reviewer superiority follow from these counts.

audit106.py replayed 13 changes with 1,043 unique IDs preserved. Two drafts passed both reviews and solves. Hold 7181 because twin bed sizing does not reliably establish pillow dimensions. Only 31969 proceeds to screening from this revision batch.

## December 18 exam and navigation checks

pro108.py checked four numerical keys against their complete option lists. All were correct but the setup-fee equation was too elementary. Two manual passes over pending108.txt accepted 22 of 38 MMLU-Pro items. All 22 matched the current screen in pro_gate88.py, bringing the matching proof count to 759 before the global filters. freeze110.py pinned 19 further MMLU items, of which mmlu110.py retained nine and held ten. None of those nine had been screened at the time of this decision. The live mmlu-approved.data is republished and may lose earlier IDs. Continue requiring exact live and snapshot matches for every frozen cohort.

audit109.py found 54 of 58 rewritten navigation groups clear in e74cbf8f. Four had internal similarities at or above 0.9 and none had an exact or held hit. This check alone is not a manifest count.

## Danish idiom expansion on December 18

Snapshot e74cbf8f contains 437,380 provisional rows including 95 of 808 generative Danish idioms. idiom111.tsv adds 41 assistant definitions from the DanNet pool. Of these, 39 survived initial phrase exclusions with at least four distinct document IDs across at least two corpora. idiom111_score.py verified occurrence positions and source hashes for six corpora. Twenty-five cleared preliminary similarity below 0.8999. idiom_gate111.py pins both the drafts and evidence and requires independent definitions and both affirmative reviews. Slots 600–640 were all held for authenticity in the preceding live screen.

idiom112.tsv supplies 50 additional drafts. Twenty-two survived the exclusion of earlier banks and held phrases. idiom112_run.sh starts the source scan itself before scoring and review. The previous shell template depended on a stale scan PID and exited before doing work. Use idiom112b.log to follow this run.

All 22 distinct batch 112 phrases met the multi-corpus evidence minimum. idiom_gate112.py pins the glosses and attestation data for slots 550–599. No applicable original approval occupied this range. Manual comparison of batch 111 excluded “enhver svigermors drøm” and “diske op med” despite dual approvals. One independent definition lost the person as the referent and another assumed a prior request. The round-eleven live screen has no direct idiom absent from the amended bank.

Round 11 exited at semantic_full.py because idiom112_score.py held a shared read lock. run_semantic.sh now sets SEMANTIC_WAIT_READERS=1 for blocking acquisition of the exclusive lock. Direct callers retain fail-fast behavior. After confirming the runner exited, coverage113.sh resumed at the completed screen, rerunning the read-side checks and scheduling fresh screens for rounds 12–14. Batch 112 cleared ten of 22 preliminary embedding checks. The already-running reviewer queued all 22. idiom_gate112.py ignores unscored IDs and checks duplicate receipts. Subsequent reviewer launches filter at input. Also hold “gøren og laden” and “ikke drømme om” from batch 111 for inconsistent glosses.

## Quantitative MMLU additions on December 18

slots114.py removes accepted exam35 slots, all exam85 rematches and plan87 reservations from the unused subject profiles in the exam35 allocation. quant114.tsv fills 20 of the remaining slots. quant_gate114.py replayed the pinned renderings and validated 16 mathematical keys using separate calculations, including exact fractions and exhaustive counting of distinct permutations. Coordinate distractors had to stay distinct after punctuation normalization. The other four questions cover algorithms and machine learning. quant_review114.py queues fresh blind answers and two editorial checks. Only full agreement may enter source_slots.py and subsequent proof matching.

The round-eleven screen also reproduced all eight poultry repairs, 14 additional Faroese school items, seven exam98 revisions and the single retained wino106 edit with no lexical flags. They still need the semantic and manifest checks.

## MMLU auxiliary law candidate recovery on December 18

The pinned cais/mmlu auxiliary_train Arrow file (f6c2ece8686c) has 99,842 blank subject fields. The earlier unclassified auxiliary substitution remains excluded. aux115.py inspected the transition near source row 1115. law115.py considers only rows 0 through 1114 as potential professional law items, with no inference of eligibility from position alone. Development and validation remain excluded from training.

Law vocabulary, context, full and stem exact checks, held spans and repeated 12-word sequences across test, validation and development professional law stems and retained candidates left 771. The most conservative of the global and internal chunk scores had to be below 0.895. Against aa7e18ea, 769 survived. law_match115.py assigned 209 to already reserved slots. law_match116.py assigned 560 to other open slots. Both retain source order within each question, original label and choices, with whitespace trimming only. Both gate scripts replayed every row against the pinned source and checked the requested profile. The two sets share neither IDs nor slots. All 769 slots were empty on the round-eleven screen.

law_review115.py and law_review116.py require two blind solves followed by two strict editorial reviews, including subject fit and sufficiency of context. source_slots.py projects the first bank. screen.py gives existing assignments precedence over the second bank if a slot has since filled. confidence_now.py requires both live and snapshot matches. These candidates have no blanket approval. The next global scan and editorial audit remain necessary.

## WinoGrande source reuse and editorial checks on December 18

audit117.py checked 79 pending English questions against their frozen wording and marked 34 usable. The other 45 included ambiguous pronouns, grammatical giveaways and answer restatements. audit119.py checked 24 English and Spanish entries in the multilingual bank. Twelve matched the live screen after manual approval. Spanish 22735 and 21493 revealed the answer through article gender. In 17618 the masculine determiner disagreed with the keyed feminine plural. Keep all three out.

wino118.py uses the first 2,272 original votes and 1,186 multilingual parents. It excludes previously tried source lines and their conflicts, preserving prior accepted replacements. audit118.py replayed 683 fresh candidates, 378 standard and 305 DFM, together with 246 prior replacements. All 2,534 projected source lines and IDs remained unique. wino_review118.py uses opposite answer orders for the two teachers. Inspect wino_gate118.py output and record manual decisions before projection by wino_gate59.py. The replay simulates all replacements and does not establish approval.

## AGIEval source replacements on December 18

Of 905 original LogiQA and AQuA selections, 885 failed the joint review. agi120.py found 376 alternative LogiQA and 238 alternative AQuA training questions with the original task and key positions, leaving 271 LogiQA slots without a match in this pool. agi_select.verify replayed the proposed bank against the pinned sources. test_agi121.py confirmed the projection preserves 1,914 distinct question IDs even with all 614 substitutions enabled.

agi_review120.py collects two blind solutions and two editorial decisions. agi_gate120.py additionally requires an explicit manual approval before replacing the rejected UID. The confidence check compares both screened and snapshot rows against the pinned replacement. No proposed swap counts on source replay alone. In a separate exam_gate87.py review only two of twelve dual approvals passed manual inspection. Examples of defects included inferring year-round habitation from faunal diversity and assuming that opposite income and prestige trends necessarily imply unequal status levels.

## Social science repairs on December 18

Three of the first 22 exam121.txt items passed manual review. exam122.tsv rewrites eleven rejected items, retaining subject and key position. exam_gate122.py reproduced the pinned eleven drafts and the slots were disjoint from exam94 and exam98. It corrects the topic tags for 5372 and 5346, which now test confirmation bias and random allocation respectively. Inclusion requires a recorded manual rejection of the original, fresh blind agreement, two editorial approvals and the usual screening and snapshot checks.

audit123.py finished the remaining 45 exam121.txt decisions against the exact prompts. Eight passed, bringing the batch to 11 of 67. exam123.tsv contains eleven additional rewrites, disjoint from cohorts 94, 98 and 122. The length and key checks and replay passed before fresh dual review. AGIEval replacement 34 failed manual review despite both models approving its awkward translation.

Snapshot a60b34ec4bb7 recorded 437,762 provisional rows of 500,354. The manifest SHA-256 is 090c5e1ac8cf67fecd77117dc47289dac731bbc08106bfb1ac0ca14939df2fb1. This predates the new replacement reviews.

## BBH temporal sequences on December 18

None of the 250 prior temporal rows appeared in the a60b34ec4bb7 provisional manifest. calendar124.py keeps all five occupied intervals in chronological order, opening hours, options and answers. It varies activities, venues and wording. The verifier parses twelve timestamps from each displayed question and requires exactly one option fully inside opening hours without overlapping any occupied interval.

calendar_search124.py retained 853 of 1,000 components below 0.89 local cosine in six passes. calendar_gate124.py pins calendar124.data (531084b68638), admits only 138 complete four-question packs, and replayed all 3,896 projected rows with 15,584 distinct questions. The source projection, confidence check and BBH diagnostics now include these substitutions. Global overlap checks remain necessary. calendar_search125.py keeps the first bank intact and searches for further matches in the remaining 147 positions.

### Complete local calendar replay on December 18

calendar_gate128.py supersedes calendar_gate124.py for projection and proof while retaining the calendar124 file label and all 138 original replacement packs. Passes 125 through 128 retained 969, 995, 996 and 1,000 components respectively. The final bank SHA-256 is caaa813fca57af89a6d084f4481849460e3eebcc0b6685767d7bff587304c7b5. The final four used fresh names in a compact workshop scenario. calendar_stage128.py verifies earlier banks are preserved. calendar_verify128.py checks all 250 packs with a separate half-hour availability solver, retaining the original key distribution of 66 A, 67 B, 53 C and 64 D.

calendar_overlap128.py subtracts the earliest timestamp from each time sequence to detect duplicates despite name or clock shifts. All 1,000 C sequences were distinct and none equaled a sequence among 1,000 A+B temporal question occurrences. The held sequences use waking and closing times as bounds, whereas C has explicit opening and closing times. This check supplements full semantic screening. Round 13 had already screened inputs before integration, so look for these in round 14 or later.

## BBH penguin tables on December 18

No penguin pack appeared in a60b34ec4bb7. penguin_overlap129.py compared 584 starting tables against 584 production question occurrences across both folds. The maximum number of shared age, height and mass triples was zero against the held tables and one between C tables. Compact rendering alone retained just two questions at the local cosine cutoff of 0.89. penguin130.py varies aquarium setting, column order, table labels, replacement instructions and query wording, preserving measurements and option positions under a bijection of names. The settings are fictional exercise contexts.

The verifier parses the original compact rendering and the final text separately. It checks the initial data, removes and adds the named birds, verifies the final measurements and eligible set, and checks the unique winner and key. Search 130 retained 365 questions in three passes including 29 complete packs. Search 131 extended that bank to 582 questions. coverage132.sh queues rounds 15 to 17 behind coverage113.sh using the same exclusive lock.

penguin_gate132.py pins all 584 questions (7e5ce7edec96). penguin_check132.py replayed 146 complete packs, retained all prior accepted components, and verified 3,896 distinct projected IDs and 15,584 distinct component questions across the programmatic BBH bank. Source projection, confidence and diagnostics now include these packs. Count only those passing global screening.

## BBH object counting on December 18

No original object counting rows appeared in 5f87b6276c64. count_check133.py normalized list order and singular articles across 1,000 C inventories and 1,000 held question occurrences (252 distinct held inventories). No C inventory matched a held one. count134.py retains quantities and categories while describing pictures, explicitly distinguishing kiwi fruit and woodwind recorders. count_search134.py checked 1,000 components against held counting questions and one another at the 0.89 local cosine cutoff. The bank SHA-256 is b3e5180b2d8c18164526939ce1cb91d9317f2af80d5fa28096a783d7bf1fca7e.

count_verify134.py checked displayed quantities against original proofs and separately summed quantities excluding household distractors for category questions. All 250 four-question packs passed. The 1,000 components cover objects (225), vegetables (222), fruits (198), musical instruments (184) and animals (171). The projection retains 3,896 distinct programmatic BBH IDs and 15,584 distinct component questions. Round 14 had already started when integrated. Check the actual snapshot file labels before counting any gains.

## BBH arithmetic structural audit on December 18

arith135.py and arith_receipt135.py replayed the arithmetic rows in 5f87b6276c64. All 250 nearest held and 250 nearest internal neighbors were themselves arithmetic. Held cosine ranged from 0.97918 to 0.99463. The audit independently parses the expression as signed sums of products and distributes outer multiplication. It retains literal factors, signs and zero terms and sorts commutative factors and summands. It does not claim general algebraic inequivalence. No pair involving C matched in this representation, by operand and operator multisets, or with one token masked in the ordered eight operands and seven operations. All 1,000 answers and the target distribution by zero count, multiplication count, result magnitude in digits and sign checked out.

The 1,000 component receipts are in semantic-full/5f87b6276c640ede64046eb2ecf66167c328ad285358b0326b948d025f55d793/arithmetic-structural135.jsonl (SHA-256 63e63a8d496131110d14b04b53f506264ce982917d2edc5ed8731fe47260b4c8). This evidence leaves all 250 held alerts in place. arith_cross135.py uses the shared semantic lock to check each component against every non-arithmetic chunk on both sides, excluding only the exact BBH arithmetic UID sets.

## BBH formal fallacies on December 18

Snapshot 5f87b6276c64 contains three provisional formal rows at slots 135, 143 and 170. logic136.py leaves these alone and rewrites the remaining implications as premises about named collectibles. It preserves positive and negative literals, direction, conjunctions and inclusive disjunctions. The verifier parses each new rule, requires a one-to-one name mapping and tests all truth assignments as well as running the earlier solver on the original. The settings differ from production kinship stories, so structural agreement alone cannot establish equal difficulty.

logic_gate137.py pins 988 components (4c26a5006f47). logic_check137.py verified 247 packs with 132 valid and 115 invalid targets. It checked the three retained rows against the manifest and the complete 3,896-row projection for 15,584 distinct questions. The 0.89 local search covers rewritten components only. Full held and internal checks are still required.

Snapshot c2cb5ef78b18 gave all 250 calendar and 146 penguin packs both cosine scores below 0.90 (report137.py). arith_cross135.py found no arithmetic component at 0.90 against other tasks. Maximum cosine was 0.898565 across 433,621 distinct held chunks and 0.882512 across 478,080 distinct internal chunks after excluding BBH arithmetic. The 1,000 per-component comparisons are in arithmetic-cross135.csv inside that snapshot. The ordinary manifest still excludes arithmetic.
