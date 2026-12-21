---
type: Plan
title: Mimir BenchMax C reasoning audits
description: Science, logic and mathematics quality checks and projection recovery for Set C.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-18
confidence: high
---

# Mimir BenchMax C reasoning audits

Continuation of the [Set C generative audits](mimir-benchmax-c-generative.md). Scripts and receipts are in `logs/analysis/mimir-benchmax-a-v1/set-c/`.

## ARC science expansion on 2026-12-17

qasc_fetch27.py downloaded only the [AllenAI QASC training split](https://huggingface.co/datasets/allenai/qasc/tree/a34ba204eb9a33b919c10cc08f4f1c8dae5ec070/data) under CC BY 4.0. Preserve AllenAI attribution and the revision in qasc-pin27.json. The file has 8,134 rows and SHA-256 b9a297b5ab55f1605c7682ffbb7042c26d7ecb9ff1e1aa5a820d4e791c8302d1. Questions can have multiple defensible choices and some facts are disconnected. Do not copy answers or present the source as validation. qasc_bank27.py screened 483 remaining sets of stems and supporting facts against be4c13d9, retaining 406 below 0.88 cosine. qasc_author27.py supplies only the two source statements as topic suggestions and generates new school science applications. Keep the source ID, draft, independent solution and editorial verdict. qasc_gate27.py also requires manual approval. Of the first four approvals by the peer model, only the earthworm tunnel question survived manual reading.

arc_rare27.tsv contains six assistant-written questions for the three- and five-choice standard ARC slots, matching the joint production answer and option counts. arc_rare27.py requires two independent solves and two editorial approvals. The first two passed. qasc_gate27.py verified those and one adapted four-choice question in distinct slots. They still require the next overlap scan.

## ARC diversity audit on 2026-12-17

The earlier generic standard ARC batch is on hold. Of 86 drafts, 66 used jars. screen.py flags the entire synthetic-main track for review on the next projection and status_now.py excludes it. Preserve its slot reservations pending replacement. Six more QASC proposals failed manual review despite peer approval, including a stream question with two plausible effects and a boiling point question missing pressure conditions. Four of six assistant rare-option drafts passed both model checks. Together with one reviewed QASC item these give five projected proposals before the common checks.

arc_topics28.txt and arc_author28.py schedule 128 science topics crossed with 12 reasoning formats, or 1,536 attempts. qasc_gate27.py replays the pinned topic inventory, model roles, blind solution, editorial vote and rendering. Require a manual digest approval and limit contributions to five per topic. The qasc27 projection includes both streams. Distinguish curriculum drafts by theme and form, and QASC adaptations by source_id. This wave alone cannot fill the whole task.

## BBH source and component checks on 2026-12-17

bbh_live28.py pins the v8 rules file at 1fecf362e74d96bfecee45944660a0c71b33cf673f888c2a953caf82b0e0d784 and checks the rendered rows in the current screen and the semantic snapshot. bbh_check.py reran successfully on all 3,896 prompts and 15,584 questions. Some solvers use the stored construction trace, so this is not independent validation of every English formulation. On b02602a5, bbh_components.py compared targets with held BBH components, other C targets and demonstrations. The common full-prompt checks left 232 rules prompts. All 232 passed those component checks as well, including 151 logical deduction, 37 date, 21 tracking, 19 truth telling and four colored object prompts. confidence_now.py now includes verified rules rows subject to the same global lexical and semantic exclusions. The language batch remains separate. Difficulty parity is open.

## Round 28 projection recovery on 2026-12-17

The initial round stopped after CoQA promotion when new MATH supplements consumed the remaining slots matching a pinned numeric item. The old supplement-first priority is superseded. source_slots.py now projects the 17 pinned numeric items first, reserves every original supplement position, and remaps only colliding supplements under the same topic, solver difficulty and length bounds. Leave surplus in the source ledger when no match exists. math_slot_check28.py verified 34 distinct assignments with seven remapped supplements and no surplus. round28_resume.sh resumed at screen.py after the failed process exited. The recovered screen contained 456,631 candidates and 444,010 lexical passes. All 34 passed the live lexical checks. math_supplement_proof28.py re-read 17 NuminaMath training records from the pinned parquet, matched prompt and answer, checked both solver reports and required the accepted review ledger. Keep the 28 proof immutable when staging newer additions.

pro_replay28.py supersedes the earlier static MMLU Pro proof for confidence counts. It verified 670 eligible records before holding 75 for excess longest correct options. pro_gate28.py checks the new proof with assistant replacements, matching both the scanned snapshot and live screen. The 595 pre-replacement records are not a final quality or overlap count. The original 24 hold list remains pinned for the existing manual edit provenance.

## CoQA and ARC authored additions on 2026-12-17

coqa_pick29.py selected passages already represented once in the checked training pool. The 35 new questions in coqa_omissions.tsv target information omitted from these passages. coqa_omission_review.py requires two blind unknown responses and two editorial approvals. The first pair passed and brought the staged CoQA count to 7,962 of 7,983 against 7fbeef9f. The next pair received two unknown answers but failed editorial unanimity. Continue to require the combined scan after promotion.

arc_school29.tsv and arc_school29.py provide 12 assistant-written school science applications with two independent solvers and two editorial reviews. These emphasize numerical reasoning and do not by themselves match the overall science topic distribution. The first draft had two choices that collided under punctuation normalization. The revised choices passed the distinctness check before review. qasc_gate27.py replays accepted records, reserves four-choice label slots and checks for prior stems. The source name is arc-school29. The first eight peer-approved curriculum drafts failed manual checks for unsupported inferences, implausible alternatives or ambiguous assumptions.

## Symbolic equal shares and Nordic translations on 2026-12-17

The prior eligibility of family 62 is superseded. All 12 oil problems omit the equal-share assumption required for a unique answer. symbolic_fix_gate.py removes the original parents and their translations from the proof. screen.py flags the originals on subsequent projections. symbolic_oil29.py explicitly distributes the remaining oil equally, preserving the four numeric inputs and exact targets. oil_prepare29.py produced 48 variants in four languages. All 12 Faroese variants passed the Divvun check. oil_review29.py requests two independent expression derivations followed by two editorial decisions. A translation requires the corresponding approved English repair. Original held rows can still be present in older lexical snapshots.

The new family 34 renderer in nordic_school.py handles 12 money-sharing questions, including the Jr. name suffix. school_money29.py queued 36 Faroese, Danish and Swedish variants. All reproduced the source quantities and target under the first share plus twice that share. Keep dual reviews, Faroese spelling checks, parent proof and common overlap checks.

## English WinoGrande spot audit on 2026-12-17

Snapshot 7fbeef9f finished with 456,631 candidates. Its initial provisional count of 429,992 is superseded by 429,987 at 23:59 CET after manual exclusions and new votes. The automatic reviewers had accepted run-on sentences, inconsistent references and weak inferences. wino_en_gate25.py excludes eight original training lines identified by wino_edit29.py. The eight proposed edits preserve the two options and original key. Line 12864 initially implied the ball instead of the puck. Only the revised ice rink version has a matching current UID. Keep the discarded review for provenance. Both independent solvers must match with opposite option orders and both editors must accept. screen.py projects approved replacements under wino-edit29 and confidence_now.py requires both live and snapshot matches. Continue manual sampling of other machine approvals.

## Nordic punctuation and review format on 2026-12-18

The first family 34 pass received 24 Danish and Swedish approvals. Two had doubled punctuation after Jr. and are excluded by math_ledger.py and symbolic_school23.py. Eleven Faroese versions failed review and one had the same punctuation defect detected by Divvun. fo_money30.py uses currency names, a shorter comparison and one final period. All 12 Faroese variants passed the spelling preflight. school_money30.py handles both the Faroese variants and the two corrected Nordic variants.

Early WinoGrande editorial requests accidentally retained the letter-only answer instruction. Some responses were option letters. wino_editor30.py strips the instruction and retries an invalid editorial response once, only after both blind answers agree with the source and neither editor has rejected. A further non-verdict remains unapproved. Training line 9772 received two valid approvals on retry. The combined checks remain necessary. Six of 12 direct arc-school29 drafts passed both solvers and both editors.

## Citizenship review and punctuation identity on 2026-12-18

Six of 25 pending wave 27 questions received manual approval. The other 19 had issues such as missing dates, unspecified referents, implausible alternatives or missing qualifications. Two later questions were rejected for oversimplification and questionable alternatives. civic-direct30.tsv contains 12 new versions grounded in the same guide passages. civic_direct30.py applies the existing checks. Item 28 failed proximity screening. civic_assign27.py replays the pinned drafts and retains evidence offsets and quotas. Round 30 is queued after snapshot 4788c4d1 and its CoQA refresh.

The Swedish and Danish corrections for slot 1616 passed both reviews but share normalized UIDs with the earlier doubled-period prompts. The original snapshot caused an assertion when compared with the new proof. symbolic_gate22.py excludes exactly these stale forms after checking the original source, slot, answer, group and full corrected text. All other mismatches retain the assertion. Replay returned 2,455 symbolic candidates before overlap filtering, excluding both stale prompts. Confirm the corrected versions against a later snapshot.

## Danish expression expansion on 2026-12-18

idiom30.tsv adds 70 assistant drafts with original Danish explanations. idiom30.py excluded held phrases, earlier drafts and close variants, leaving 47. DynaWord scans attested 44 across at least two of six collections and at least four distinct document IDs. idiom30_review.py held 12 borderline, literal or orthographically unsuitable phrases and submitted 32 for blind definitions and independent reviews. idiom30_score.py replays evidence offsets and checks held and internal similarity under the semantic bank lock. idiom_gate.additional30 requires the pinned score artifact and both approvals before assigning positions starting at 700. Combined screening is still required. CoQA staging against 4788c4d1 verified 7,967 rows, with 16 unanswerable slots outstanding.

## CoQA passage leakage on 2026-12-18

The earlier CoQA clearances are superseded. On 4788c4d1 the previous embedding and exact checks missed two related held narratives. coqa_text30.py and coqa_cross30.py used case and number masking with word bigram and trigram TF-IDF across the admitted stories and validation. Training line 5634 and validation 198 share the same job-search story, including the answer to the training question in the held passage. Line 5328 and validation 382 retell the same fable about recording kindness in stone. Neither should be used. The lower similarity alerts also include unrelated geographic descriptions. A score alone does not establish copying.

coqa_quality30.py holds 120 projected stories affecting 152 of 7,962 rows. These include the above matches, repeated templates, stray answer labels, damaged character encoding and pervasive missing spaces. coqa_reserve30.py screened 6,046 available stories and 14 additional flagged reserve passages are held for inspection. confidence_now.py excludes affected groups and screen.py flags earlier rows pending replacement. coqa_retained_select.py and coqa_complete.py exclude the entire held list when selecting anew. The staged 7,967 count predates these exclusions. Check all new stories for similar defects before release. The second manual omission wave submitted 32 additional questions for blind review.

## Cross-task passage checks on 2026-12-18

The earlier full DROP and SQuAD provisional clearance is superseded. On 4788c4d1, qa_cross31.py compared 11,429 distinct C contexts with 3,145 validation passages and one another. It flagged masked bigram and trigram TF-IDF similarity of at least 0.12 or an exact 12-token run, then measured matching token coverage. qa_spans31.py independently enumerated held span matches. Houston roster cc53ebb14 and Falcons–Bengals game 34e40fde7 shared 37 and 31 consecutive tokens respectively with validation. The latter is reported from opposing sides. Some SQuAD passages contained other C passages, with a longest common run of 127 tokens. These checks complement the embedding and source ID checks.

drop_events31.py found 68 candidate–validation pairs sharing at least two player names and two yard values in nearby text. This heuristic can flag different games. qa_quarantine31.py and the pinned qa-holds31.json hold those candidates, high-coverage or long shared passages, an Iranian history overlap and one side of suspect internal pairs. The coverage rule is 65 percent of the shorter token sequence in ordered matching blocks or a contiguous run of 24 tokens, applied to the prefiltered pairs. The ledger covers 400 DROP rows, 10 SQuAD and 20 CoQA on that snapshot, including one earlier CoQA hold. It is a provisional review queue. confidence_now.py excludes these groups immediately and screen.py flags them on subsequent projections. Recheck new source passages and both sides of any replacement against the full banks.

## DROP replacement stock on 2026-12-18

drop_refill31.py used unused training questions on retained non-held passages, excluding validation section IDs, query IDs and normalized questions. Of 21,187 candidates, 10,242 passed preliminary question similarity against both banks. drop_short31.py matched 400 affected slots to 756 alternatives on distinct passages, preserving the task, numeric answer and football strata and favoring similar question, passage and answer lengths. There are 153 slots with one candidate, 138 with two and 109 with three. These are surplus questions from existing contexts. They do not restore the former number of distinct documents.

drop_check31.py independently matched all 756 source records and answer annotations, checked task and slot identity, question uniqueness and strata. drop_review31.py requires two accept verdicts for the content. drop_gate31.py replays the pinned candidate digest and takes the first dual approval per slot. screen.py applies these after the original QA overlay. Initial screening is not a substitute for the next combined audit. The 98895520 CoQA refresh staged 7,974 records with no held story IDs and nine remaining unknown answers. Round 31 waits for that snapshot and its associated checks.

## SQuAD replacement passages on 2026-12-18

squad_stock32.py screened 135 fresh training passages for the three affected length targets. It checked held titles and queries, literal answer spans, masked text similarities and shared 12-token runs against the prior 11,429 C and 3,145 held contexts. It then compared passage and question chunks against both semantic banks for 98895520 and each other. Of 127 passages assessed semantically, 115 retained enough questions. Manual review excluded flawed questions including a mistaken Spanish king numeral and incomplete lists of correct answers. squad_select32.py chose three Valencia questions, two ASCII questions, two solar energy questions and three Eisenhower questions. The 1,007-character group was split between two passages within one character of the original length. Other lengths matched exactly. Replaying all 8,110 rows preserved the 525, 718 and 1,181 character percentiles. squad_gate32.py verifies the replacement ledger and requires identical clean rows in the live screen and scan. No staged rows counted on the prior snapshot. The Danish expression follow-up independently finished with 18 of 32 meeting both the similarity and dual review checks.

## Luxembourgish and refreshed instruction proof on 2026-12-18

The installed langdetect has no lb model. The zero Luxembourgish count cannot be read as a measured error rate. Some drafts also had genuine wording defects. lb32.tsv contains 16 independently authored prompt and witness pairs for existing single-constraint slots. lb32.py checked the exact production scorer, repeated requests and lexical guards before sending both fields and the constraint for two independent language reviews. lb_gate32.py verifies the pinned drafts, votes, task identity and slot before projection and requires the same clean text and fields in the snapshot and current screen. This exception is limited to the reviewed items. Existing machine drafts remain subject to the original language checks.

The older 429,664 report combined semantic snapshot 98895520 and live screen 38d1daae. Relative to the 4788c4d1 screen, 34 old instruction proofs were lost across Spanish, Catalan, French, Portuguese and Finnish tasks. The entire 136-row change cannot be recovered from aggregate logs. instruction_replay32.py checked 8,052 active records and retained 6,939. All 16 missing prior proof IDs correspond to updated records in the same slots. With the same overlap and live inputs, instruction_gate32.py counted 6,653 versus 5,965 for instruction_gate25.py, including the Danish manual exceptions. confidence_now.py now archives per-task counts and screen digests under each semantic snapshot in confidence-history. Do not publish a new live CSV if the underlying screen changes during counting.

## BBH language trial and additional audits on 2026-12-18

Snapshot 98895520 contained 1,116 generated language rows. All had within-C cosine rounding to 1.000 and all had held cosine below 0.9. The generator samples three worked examples from nine per subtask. Reusing the demonstrations makes otherwise different prompts collide under the current component checks. Some sarcastic comment drafts also shuffled the option letters independently of comment labels embedded in the question. Keep these drafts out of the verified subset.

snarks33.tsv contains 16 independently written English situations with two comments each. snarks33.py records two blind solves and two editorial decisions per item. All 16 passed both models. snarks_gate33.py pins the bank and replaces four existing snarks slots with three distinct demonstrations and a target each. snarks_test33.py checked question keys, rare spans and lengths of 263 to 300 tokens. The targets split evenly by answer. Require the current and scanned renderings, lexical and semantic clearance as usual. This trial does not establish difficulty parity.

Five further science items passed manual review in qasc-manual27.data. Three others were rejected for distractor quality or unsupported claims. The first Luxembourgish batch had 13 dual accepts out of 16. lb33.tsv adds ten new requests at different slots with the same production checker and independent review requirements. Fourteen additional Gutenberg questions are under review for the four remaining unknown-answer slots in the 7,979-row CoQA staging result.

## MMLU proof and further assignments on 2026-12-18

mmlu_proof34.py replayed 153 frozen precision approvals against the original generated drafts, subject and answer slots, exact prompt and length, blind solution, reviewer and both precision votes. One was already excluded for overlap. Additional scrutiny held 47 for cues, imprecision, scope or duplication. The 105 surviving rows matched the live and scanned records. Two had same-concept MMLU Pro matches at 0.936 and 0.905 on 003ed491. Both are now explicitly held in mmlu-precision34-holds.json so the parallel Pro rows can be rescanned. The 103 remaining records raised the MMLU subtotal to 1,165. The subset before the two additional exclusions had just 6 of 105 correct choices strictly longest, against 17.2% across production. Audit this again by subject before release.

mmlu_more34.py assigned 244 unused synthetic questions to disjoint previously reserved slots by subject and length. It moved the correct choice for 164 of them, maintaining answer text and distractor order. mmlu_proof34.py independently compared every stem, solution and remaining options with the original. The pinned ledger a8739d14 is reviewed from scratch by both models after rendering. One contradictory rate question is held regardless of votes. No MMLU validation data was used. The live count 430,926 at 00:32 CET matched stable screen e72826b2 and semantic snapshot 003ed491, with 260 tasks filled. This remains provisional.

The ten new Luxembourgish examples had eight dual accepts. The fourteen additional CoQA Gutenberg items yielded no dual accepts. A further five questions focus on unresolved events in the narrative.

## Quantitative and language trials on 2026-12-18

quant_plan35.py identified 1,268 previously reserved synthetic MMLU slots outside the earlier assignments. quant35.tsv contains 29 new assistant questions. quant_verify35.py matched all slot profiles and recalculated 25 numerical answers. The other four questions ask for physical effects. The first bank had a normalized option collision for opposite signs. The revised coefficient item uses four distinct magnitudes. Only three of the 29 passed both independent solves and both editorial checks. Of the 25 blind failures, 23 had at least one invalid or missing response and two had two parseable answers. These failures are not proof that the supplied keys are wrong. Keep all failed items out. The control blind_probe35.py gave the right letter from both teachers at 32 tokens and from the smaller model at 512. The quantitative failure mode has not been isolated.

exam35.py uses audit_pipeline.runtime on 170 other reserved slots in 18 subjects. Use the /v1 endpoint root for runtime.run. The earlier /v1/chat root returned HTTP 405 at the models check. The model list omits max_model_len, so context_length=0 skips that metadata comparison. The adapter records truncation and format failures separately and applies existing subject and length rules, two solves and two plain editorial votes. The first 25 completed drafts included one accepted and one truncated twice during generation. The old approval hold list had been applied only to the confidence proof. source_slots.py now also removes the 49 additional frozen UIDs from staging. audit35.py checks both the earlier and additional holds, slot uniqueness and exact projections.

snarks_check35.py verified that all four fresh BBH prompts and 21 Luxembourgish rows matched both renderings and passed the global lexical, exact and similarity exclusions in fb236d6d. CoQA staging reached 7,980, with three Gutenberg unknown answers outstanding. Of 50 new Danish idiom drafts, 46 passed the initial phrase checks, 44 had evidence from at least two collections with four distinct documents, and 34 cleared the similarity comparison. idiom_gate.additional35 requires both model checks and a pinned scored record before projection.

At 00:41 CET audit35.py confirmed zero of 51 held MMLU UIDs in screen 55244014. Its 1,211 standard MMLU rows had unique UIDs and slots. The 37 additional rematches and three hand-authored items matched their receipts with no lexical flags. They still require the global similarity scan on the corresponding renderings. The stable report of 431,060 was for the preceding 4e2443b9 screen.

## Grounding and answer parsing on 2026-12-18

summary_check36.py compared 522 Danish news and 277 GovReport candidates with the visible documents. The Danish subset had no missing numeric strings. 46 GovReport source answers used a number absent from the excerpt. Seven differences were entirely consecutive parenthesized list numbers. summary_ground36.py holds the other 39 for possible unsupported facts, even if both editors approved the originals. This is a conservative test. A missing numeric string is not proof of a factual error. The source reference has a median of four absent numbers, so matching that rate would be undesirable. The candidate median summary length of 2,777 characters was short of the production median 3,799. summary_rewrite36.py uses the shared runtime and writes new 1,900–5,200 character summaries based only on the visible report, retaining exact numeric notation, requiring grounding checks and two new editorial approvals. The first four accepted replacements were 3,695–4,269 characters. Require the rescored answer digest and current semantic bank before counting. summary_fixed_score.py serializes writers and semantic_round.py now refreshes the answer checks after each completed bank. The older 431,409 count predates this numeric hold.

probe36.py tested six questions with missing smaller-model answers without using the diagnostic replies for training. All six hit 32 tokens, three still hit 512 tokens and the other three returned more than a single letter. The one-letter format was unsuitable for these calculations. blind_math36.py tested six different arithmetic items with a 1,024 token allowance and one exact terminal line. All six parsed and matched their keys using 184–282 tokens. math_missing36.py uses this format only to replace missing solves, retains every valid prior solve and excludes any explicit disagreement, uncertain answer or editorial rejection. Both independent solves and two separate plain editor votes are required. No partial or truncated solve counts. The first queue contained 23 items.

CoQA staging reached 7,982 of 7,983 after the two additional Gutenberg items. In snapshot afed62a2 the sole lexical flag on the 7,980 rendered rows was an exact match to the standalone prefix “Passage: Chapter 6”. screen.py now handles a standalone one-to-three-digit chapter number like the existing Roman numeral rule, retaining the question, passage, title, other paragraphs and full prompt checks.

At 00:48 CET the isolated CoQA rerun reached all 7,983 staging slots. coqa_publish36.py verified every source, original answer or replacement review, domain and answer type quota before publishing 5bc4335c to coqa-checked.data and coqa-combined.data. The earlier 7,982-row stage is in coqa-baseline36.data. Three new assistant items on Gutenberg stories 2493, 2707 and 3000 passed both independent unknown answers and both editorial checks. The selection order displaced two prior Gutenberg unknown questions on stories 1048 and 3832. The checked mix is 7,372 original, 534 Gemma and 77 assistant questions, all using training passages. This is a staging result. The next combined scan still needs to check all 7,983 rendered prompts against the other tasks. coqa_heading36.py confirmed that only the bare chapter number had been flagged on the older 7,980-row projection.

## Faroese instructions and repeated requests on 2026-12-18

CoQA promotion 9eb47736 reached 7,983 rendered rows and 5,509 passages at 00:53 CET. coqa_live_check.py found all 7,983 clean with zero passage alerts and a maximum held passage score of 0.21023004. coverage37.py separately checks all source identities, labels, exact exclusions and global nearest neighbors for a completed semantic snapshot. The previous stable count was 431,508 across 260 full tasks on afed62a2 and f21ef5d7 after checking 367 repaired summaries, of which 361 cleared the similarity cutoff. It predates the full CoQA render.

fo37.tsv and fo38.tsv contain 43 assistant drafts for 41 distinct open Faroese instruction slots. Two entries in the second bank replace rejected first drafts. fo_prepare37.py and fo_prepare38.py checked slot signatures, scorer, lexical overlap, repeated requests and the full Divvun pipeline on prompts and witnesses. Of the 39 passing pairs, both Gemma editors approved 13 of the first 20 and 16 of the next 19. fo_gate37.py and fo_gate38.py pin the 20 and 19 item banks and require both receipts and matching renderings. fo_cases37.py reproduced case-sensitive typo flags for STILL, FÓLK and KVØLD only when capitalized in the tested sentences. Both replacement witnesses pass without changing the checker. A numeral and a proposed compound were also held in the second batch. These counts do not certify naturalness across the language.

instruction_recover37.py identified 470 current records whose sole detected issue was repetition. It kept the original task and witness, removed a repeated leading sentence or sentences from the formatting instructions, preserved the verbatim request for repeat-prompt tasks and rechecked scoring. It found 309 candidate edits across 30 languages. The remaining 161 are unresolved. The 307 sent for fresh dual review exclude two Danish wording errors. Independent rewrites of both Danish examples received split votes and remain excluded. instruction_recovery_gate37.py replays the pinned f1cffe57 bank against current original IDs and requires both reviews and the previous scorer. No benefit is counted until combined screening.

## Symbolic translation replay (2026-12-18)

The frozen round-22 proof omitted later reviewed translations. In the Set C analysis directory, confidence_now.py now uses symbolic_gate40.py. It preserves the previous parent, family repair and Faroese decisions and adds Danish and Swedish translations only when the replayed English proof matches the approved parent exactly. symbolic_replay40.py checks source and template identity, disjoint families, quantities, expression structure and peer verification. It archives each proof and hold list by digest. The first new proof starts with 37e5d29864c1f8ea. The current candidate table gained 156 Danish and 148 Swedish eligible rows before semantic matching. Running symbolic_delta40.py against snapshot afed62a2444e and the 00:56 live table confirmed 136 Danish and 129 Swedish additions after exact and semantic filtering, preserving all 2,512 previously eligible symbolic rows. These counts describe provisional screening. Translation quality still needs review for release.

A subsequent assistant spot check supersedes those provisional counts. Family 87 gives a cow's weight in the present tense and then describes completed growth, while the key uses the given weight as the initial weight. The gate now holds the whole family across languages pending explicit initial-weight wording and renewed review. On the same snapshot this withdrew seven English and two Danish prior rows and three potential additions. The resulting 2,765 include 134 new Danish and 128 new Swedish rows.

## Inventory arithmetic repair (2026-12-18)

Stable snapshot 663f00c76279 with live table 05640f5c02a5 counted 431,999 provisional rows and 261 fully covered tasks, including 7,983 CoQA rows. Passage and chunk audits are separate. Symbolic math contributed 2,797 before the inventory repair.

symbolic_stock41.py rewrites all 11 family-87 problems using initial and final coffee inventory at a fixed price per kilogram. stock_prepare41.py and stock_last41.py created 44 drafts. Slot 1490 uses the pinned raw source directly because it lacked an edited parent. stock_review41.py requests two independent arithmetic expressions, then two editorial decisions on matching derivations. symbolic_fix_gate41.py replays the template and arithmetic, requires both approvals and a cleared English parent, and retains the Faroese Divvun check. The first English draft passed both derivations and reviews. screen.py marks old family-87 prompts ambiguous-initial-weight. Any newly accepted inventory rows still need the subsequent overlap scan.

## Science decisions and CoQA boundary check (2026-12-18)

science42.py matched the first 43 drafts of qasc-pending42.txt by exact text and index after source and model replay. It saved digest-bound decisions in qasc-manual27.data. All 17 approvals reached distinct projected ARC slots. The 26 exclusions included ambiguous alternative answers, incorrect explanations and near duplicates. These approvals still need a new screening snapshot.

On snapshot 663f00c76279, coqa-coverage37.json confirmed 7,983 rows across 5,509 passages. coqa_border42.py and coqa-border42.txt identify the closest matches. Manual inspection of all seven held-out and four within-C directed matches scoring at least 0.899 found similar short question forms about different passages. For example, two questions about the timing of a letter concern a fictional visit and a news report. The passage and chunk checks also reported no CoQA hits. This spot check covers the immediate threshold boundary only.

## BBH language regrouping (2026-12-18)

bbh_language.py draws three demonstrations from a shared pool of nine per subtask. This makes repeated components common even for novel targets. language43.py freezes the first 1,170 records in language43-frozen.data (digest d92c4ee28c34) because the source ledger is still growing. Both Gemma models review each target and explanation after the original peer solve. language_gate43.py also requires scores below 0.9 against held BBH, other targets and other demonstrations in the pinned b02602a5 component table. Missing scores cannot qualify. It reserves the four snarks33 slots.

Each new prompt consumes four approved questions in one subtask and mode. Three illustrate at least two answer labels and the fourth retains its original target slot. source_slots.py omits the three former target rows, so provisional inventory can fall while usable coverage rises. confidence_now.py requires the same rendered row in both snapshots and the usual global filters. language_test43.py verified stable grouping under append, distinct roles and rejection of altered or duplicate inputs. Its all-positive simulation produced 160 prompts from 640 items without writing any votes. This is a capacity test only. The first seven actual dual approvals had yet to form a qualifying group.

## MMLU Pro refresh (2026-12-18)

pro_replay44.py reran the source, independent answer, slot and option-length checks. The new proof e83ed930a82a has 757 rows, including 169 absent from proof28. Seven earlier rows fell outside the recomputed allowance. This supersedes proof28 for the current gate. The supplemental ledger refresh loop had exited with the jobs it watched. pro_ledger44.py rebuilt the 331-row projection to 374, retaining 330 identical records, adding 44 and dropping a slot-4565 collision already taken by pro.data. The earlier projection is preserved as pro-extra-before44.data. This resolved all 39 missing new proof UIDs.

pro_review44.py holds slots 53, 5943 and 7500 for missing lease context, membrane assumptions or an unclear causal claim. It sends the other 166 new keys to both models. pro_gate44.py requires two accepts on those exact prompts, replays the prior assistant corrections and checks the live and scanned records. The global overlap checks remain separate. This does not certify the full proof as ready.

The first live BBH groups exposed a reversed Comment B and Comment A option list and an inconsistent film duration. language_gate43.py now excludes both patterns before grouping. Two groups formed after the change, awaiting screening.

After the exclusion, language_test43.py passed with 144 simulated prompts from 576 components, superseding the earlier 160-prompt capacity estimate.

## Danish idiom evidence and science follow-up (2026-12-18)

idiom45.py compared 60 assistant drafts with the earlier banks and benchmark phrases. Of 19 distinct candidates, 18 were attested, ten survived editorial exclusions and eight passed the embedding comparison against snapshot 2998115434fc and one another. Only independently defined, twice approved and scored rows can enter idiom_gate.additional45. The ten review requests include the two barred by score.

idiom_pool45.py instead starts from the DanNet multiword inventory and cached occurrence records. Its 424 phrases include literal phrases and names, so they are not automatically usable. idiom46.tsv selects 24 and supplies original Danish glosses. All 24 matched at least two collections and four document identifiers. idiom46_score.py replays the pinned source files and occurrence offsets before scoring, followed by dual review and the usual full scan. The two batches reserve distinct slots starting at 680 and 720. Neither batch is counted on evidence alone.

science45.py marked rows 44 through 66 of qasc-pending42.txt. Nine passed assistant review. Fourteen were rejected for reasons including overlapping answers and repeated science concepts. These decisions postdate the current snapshot.

## Language holds and direct repairs (2026-12-18)

Stable snapshot 2998115434fc verified 432,332 provisional rows and 261 fully covered tasks. language47.py selected only language-detector holds with clean global scores, matching source fields and exact slot identity. Five active UIDs had moved slots relative to the scanned table. Requiring identical indices and other metadata leaves 186 Serbian, 145 Bosnian and 105 Luxembourgish jobs. Both Gemma models review the prompt and answer, including constraints beyond the executable checker. language_gate47.py additionally requires a digest-bound assistant decision and rechecks the active witness, signature and both projections. Detector flags alone do not prove an error.

The first six dual approvals examined all had issues. Examples include Serbian utapanju (drowning) in a sleep description and the Bosnian claim that good cheese must be firm. Keep the original rows held. repair47.py and repair48.py replace prompts and answers without changing checker arguments. Both reviewers accepted the first three rewrites. instruction_recovery_gate37.project reproduced the current Bosnian slots 2 and 4 and Serbian slot 2. They still require the new global screen. The second three rewrites passed local constraint checks and entered dual review.

## Manual multilingual repair replay (2026-12-18)

The next ten dual approvals from language47.py also failed assistant review. Issues included malformed Luxembourgish, Serbian terminology and a fishing checklist recommending syringes. These cases are selected from language-detector holds and cannot estimate the error rate of the wider set. repair49.py and repair50.py supplied ten replacement pairs. audit50.py rechecked all 16 pairs from rounds 47–50 against the original active source, slot, exact checker arguments, new witness scores and manual exclusions. It found 12 dual approvals among the first 14 completed reviews. All 12 were reproduced in the projected input. The original Serbian solar proposal rewrite and the Luxembourgish jeans advertisement lacked unanimous approval. Global screening is still required.

idiom_gate.additional45 and additional46 each returned six distinct Danish expressions with confirmed corpus evidence, preliminary overlap scores and affirmative votes from both reviewers. Their next check is the combined scan.

## Mixed alphabets and spelling audit (2026-12-18)

The final audit50.py replay found 14 approved and projected pairs out of 16. The Serbian solar proposal and Luxembourgish advertisement remain held. These replacements were absent from the in-flight second coverage scan.

typo51.py and instruction_quality51.py identified 126 suspect records in instruction-proof32.json. The pinned hold list c4fc452ee11d contains 101 with mixed alphabets inside a word and 26 with editorial concerns, with one shared row. Keep normal Unicode across words, mathematical Δa and πr, and escaped JSON line breaks. The check is conservative and a flag warrants inspection. audit51.py matched 120 of these to clean source and overlap records in 2998115434fc, including 54 Greek and 16 Belarusian. The earlier 432,332 count predates this exclusion. confidence_now.py excludes the pinned UIDs immediately, and screen.py checks new instruction prompts and witnesses before admission.

repair51.py supplies six assistant replacements covering Danish, Swedish, Finnish, Bokmål and Nynorsk. All six pass the local scorers. The two Norwegian repeat requests update the associated literal to match their edited prompt. The replacement path checks both editorial votes and the original slot before projection. All edits still require full screening.

## Nordic, Belarusian and Greek repairs (2026-12-18)

Stable scan c619aa69e916 counted 432,589 provisional rows across 430 tasks, with 261 fully covered. Its recorded confidence code hash 6d85d940ae41 matches the version that excludes the round-51 editorial holds. All 7,983 CoQA rows again passed coverage37.py.

repair52.py and repair53.py add eight Belarusian and ten Greek replacements to the six Nordic pairs from repair51.py. audit53.py verified all 24 unique prompts and slot identities against the active ledger, compared the full checker arguments except for the literal required by an edited repeat request, replayed every answer and checked for script mixing. At the first check all 11 completed dual decisions were affirmative and all 11 pairs reproduced in the projected input. Counts here are pre-screen. Each pair remains subject to full lexical and semantic screening on its own rendering.

## Row-level screening receipts (2026-12-18)

confidence_now.py now calls manifest54.save only when the live table digest is unchanged and identical to the semantic snapshot. The provisional Parquet beside each matching report under semantic-full/<digest>/confidence-history records UID, task, mode, source file, source row, zero-based snapshot position and admission route. The JSON sidecar binds the manifest and count report by SHA-256. manifest_verify54.py rereads the snapshot at those positions, checks exact UID uniqueness, metadata, flags and task totals, excludes exact matches and verifies both nearest scores below 0.9. This records the screening decision only. It does not certify comparable difficulty, judge calibration or training readiness.

manifest_test54.py passed on all 7,983 CoQA rows from c619aa69e916 and rejected an altered report. The initial all-task test is pending. coverage54.sh waits for coverage37.sh to finish, then runs three further CPU scans with a shared screen lock during scoring so a concurrent lexical refresh cannot change the input underneath the confidence calculation.

The completed audit53.py replay supersedes the first 11 decisions. All 24 edited Nordic, Belarusian and Greek pairs passed both reviewers and projected correctly. The 01:25 lexical snapshot contains 15 of those and all 14 approved earlier pairs without flags. The nine later approvals await refresh.

## Remaining spelling holds and local drafts (2026-12-18)

rewrite55.py works from the pinned 120-row active spelling hold inventory 2d7a4171e1e0. It excludes the 24 already edited slots and assigns the other 96 to the two Gemma models for paired prompt and witness repair. The original prompt must change. The automatic path checks answer scores, script consistency, duplicate words, held text and both model votes. rewrite_gate55.py requires a separate manual decision bound to the reviewed record digest, exact source slot, prompt, answer and checker identity before projection. A model approval alone leaves the draft staged. rewrite_test55.py confirmed that the 96 original UIDs are held and rejected malformed output, a checker violation and mixed alphabets in a word.

repair56.py separately replaces three Bosnian and two Luxembourgish examples from the detector audit. All five passed local checker and script replay. Their old UIDs remain held. Subject each replacement to dual editorial approval and the combined live scan.

## Precision approvals reviewed on 2026-12-18

mmlu57-frozen.data (726e26229e59) pins 29 approved MMLU rows outside the previous precision snapshot. mmlu57.py holds 14 for issues including scope, lexical cues, implausible alternatives or duplicate subject matter. The remaining 15 reproduced the source, assignment, answer and precision receipts and occupied no earlier precision slots. audit57.py matched all 15 renderings against c619aa69e916 and the live table. Thirteen passed the paired exact and similarity filters. This is a retrospective intersection, not an increment to add to that archived report. source_slots.py omits the held UIDs and confidence_now.py includes the new proof.

The first three rewrite55 drafts reaching manual review were excluded. All repeated substantial parts of the request without being asked. The Hungarian example also appended English instructions and a Greek one retained malformed vocabulary. A blanket ban on repeated text would exclude tasks explicitly requesting repetition even when their checker does not encode that instruction. Keep the content review.

## First full row reconciliation (2026-12-18)

The full manifest test passed for snapshot 101a55dc8927. The confidence-history receipt 1797553934730390094-101a55dc8927 binds 432,876 provisional records, manifest digest f9dd16746278, with 261 fully covered tasks. gaps58.py checked all 459,454 candidate UIDs, matched file-local offsets and partitioned all 500,354 slots by task and mode. Numeric offsets alone repeat across source files 212 times. Always include source file, task and mode when looking up an offset. Use snapshot index and UID for a definitive lookup.

The gaps CSV uses the first applicable reason. It lists 40,900 missing slots, 564 placeholders, 11,751 flagged candidates, 1,392 held-set similarity hits, 5,424 internal similarity hits and 7,447 pending proof records. Zero additional exact hits at that stage does not clear flagged rows of possible overlap. report58.py identifies 19,496 empty MMLU and MMLU-Pro slots, 4,057 BBH internal hits and 2,006 pending English WinoGrande proofs. These counts describe the current screen only.

repair58.py supplied two Greek and two Hungarian drafts replacing four excluded rewrite55 attempts. All four passed local checks. Both Greek drafts passed dual review. Keep split decisions excluded.

## English WinoGrande alternatives (2026-12-18)

Of the first 980 original reviews, 536 passed, 250 failed editorial review and 194 failed the paired solve. wino59.py selected 444 unused alternatives from the pinned training bank for those failed items (236 standard and 208 DFM). It reproduces the source rows and avoids the existing choices and their recorded similarity conflicts. All preserve task, slot, answer position and name capitalization class. Word counts differ from the prior candidates by zero for 360, one for 65, two for 18 and three for one.

wino_review59.py uses both Gemma models with reversed options for one, followed by two independent editorial verdicts. wino_gate59.py replays the pinned bank e4f5ecb70caa, excludes current translation parents and additionally holds ambiguous source lines 20705 and 9647. The simulation found 2,534 distinct UIDs and training lines after substitution and rejected both corrupted votes. Only actual approvals enter screen.py. The first two live approvals passed replay and await full screening.

## Additional MMLU screening on 2026-12-18

The growing precision ledger had 32 additional dual approvals outside the two frozen batches. freeze74.py pinned these as mmlu74-frozen.data (c89de020120d). Manual inspection retained 14 and excluded 18 for reasons recorded per line in mmlu74.py. source_slots.py omits those holds and confidence_now.py replays the retained rows through the same checks as mmlu57.py. All 14 reproduced in snapshot bf429bbb without prior slot collisions or exact hits. Maximum cosine was 0.76342 to held data and 0.76808 within C. These results apply to the individual questions, pending the complete manifest. Do not equate generation's accepted count with approved coverage.
