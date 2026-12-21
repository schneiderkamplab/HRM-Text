---
type: Plan
title: Mimir BenchMax C round 248 review
description: SAT math, parallel screening and publication staging.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-21
confidence: high
---

# Mimir BenchMax C round 248 review

This continues the [round 240 review](mimir-benchmax-c-round240.md) under the [Set C plan](mimir-benchmax-c.md). Paths are relative to `logs/analysis/mimir-benchmax-a-v1/set-c`.

## Round 248 on 21 December

receipt201803.log and members201803.log confirm 460,562 to 460,580 at 16:02 CET, 4,139 additions over the frozen baseline. The confidence snapshot is 325c86bde56ad9e056a704726605f2ed971355f7ed626271163c2feef48ff119. The new total leaves 39,774 slots. The supplemental answer audit runs separately.

The completed SAT pilot had three question format holds, two arithmetic holds and 27 without dual solutions. All 27 second-model responses were invalid under the original parser, including 17 where both models returned invalid. No row advanced. satscreen300342.sh waits behind the disjoint diagnostic pilot. satbank300342.py replays the generated questions and checks raw fields, blocked questions, option combinations and rare spans. satnear300341.py retains the maximum over every semantic window per reference side, including earlier windows, and also measures within-batch similarities. These screens do not publish anything. numwatch300345.sh waits for the separate 256-row math trial and verifies the exact source UID set before preparing blind packets.

## Supplemental receipts and SAT follow-up

content201797-248/receipt.json and audit300124.log reconcile 452,744 score passes, 1,752 reviewed references and 6,084 holds. Use the resulting 454,496 reviewed rows. This supersedes the intermediate 6,083 holds in members201803.log because the supplemental review includes the second parent hold. Round 249 began staging at 16:04 CET.

In the 16-slot SAT diagnostic, both independent solvers returned usable calculations on 2056. Both editors still rejected it. Item 1670 cleared both stages. satwatch300347.sh requires three lexical neighbours below 0.40 and all recorded reference and internal semantic maxima below 0.85 before sending a question for blind review. The follow-up satnext300350.sh queues 24 additional slots with three jobs under the same shared quota. sattest300350.py confirms 72 disjoint slots across the three trials. The new pilot removes the conflicting letter-only instruction from the calculation request and preserves the production prompt. satwatch300353.sh includes the earlier exact survivors in cross-batch comparisons and excludes them from the new packet.

## Short contexts and SAT overlap on 21 December

The first stock300356.py run stopped on an exclusive output collision with bank201829.json. replay300356.py confirmed the same 129 context hashes and wrote bank300356.json separately. Of those shorter seeds, 23 cleared overlap, 12 passed both rounds of Gemma review and only five remained after excluding previous clean pools. They remain outside the live generator. socialmeter98115.py includes these checks.

switch300365.py drained through 205890. feed300363.py began 205900 at 16:09:46 under quota201916. It retains the 20-entry minimum when eight or more batches are awaiting screening and a large pool is available. Otherwise it permits pools with at least eight entries. Prompt, review and publication criteria remain unchanged. Use pre300364.sh for the new batches and stop300363 for a graceful drain. join300361.py covers 205910 through 206100.

Three of 16 SAT diagnostics passed both automated stages. satwatch300347.log holds 970 on lexical similarity. Blind review rejected 1670 for prescribing a solution method and confirmed 81. satproof300368.py found no shared six-token span for these three in AGIEval A+B or the round 248 snapshot. Synthetic placeholders are keyed by logical line in synthetic-main.jsonl, not necessarily snapshot row. Their generic labels differ from the actual SAT plan. Use agi-plan.json for the SAT target label. No SAT diagnostic is published yet.

## SAT publication rehearsal on 21 December

satline300370.py checked the six automated survivors against both the full snapshot and the published UID list in round 248. All six correspond to unpublished synthetic-main placeholders flagged agi-domain. The physical placeholder for logical slot 81 is row 21436. The follow-up group of 24 produced three automated survivors. The screens held 1137 and sent 585 and 664 to blind review. Both passed. satgate300375.py replays the original question build, answer letters under both orderings, editorial votes, overlap results and independent manual decisions. satpre300375.log records a dry run of three rows for slots 81, 585 and 664. SAT insertion claims the logical slot before the synthetic fallback runs and checks the physical placeholder identity before installation.

test300384.py omitted the two incoming SocialIQA rows in its expected count. test300385.py counts the actual two SocialIQA and three SAT additions over the previous mock total of 4,042. The rehearsal passed at 4,047. watch300383.py waits for the round 265 handoff before preparing round 266. All three are still queued. sattest300372.py verified that the last 22 standalone pilot slots are disjoint from the previous 72. sat300371.py and satwatch300374.sh cover this final group.

## Parallel screening and publication trial on 21 December

The 15-batch queue filled during the round 249 semantic index refresh. At 16:16 CET, 52 editor-approved drafts across 15 batches awaited screening and none awaited blind review. Generation resumed as soon as the first packet finished. trial300392.sh reproduced the review JSON for 205870, 205880 and 205890 byte for byte with parallel execution and the original reservation sets. switch300393.py drained screen201660 through 205930. From 205940 screen300391.py permits three concurrent searches, waits for preceding packets before allocating slots, and reserves all pending pairs until a later batch can see final dispositions. Input freezing remains ordered. The ranker and scene checker now use rank300393.py and neighbors300393.py. Use pre300396.sh to include the new pins, join300397.py for 206110–206300 and stop300391 for a graceful drain. The median start interval for the first 12 searches fell to 22 seconds from 34 for the last 12 earlier searches. This is a stage metric only.

bench300395.py compared 16 real queries against the round 249 reader bank. CPU warm searches took 0.077 and 0.086 seconds for the two sides. The GPU mode checks for a single free card, disables TF32 and checks nearest indices, score tolerance and four decision thresholds. All eight GPUs were occupied by other work. No GPU benchmark has run. shadow300394.py started a separate round 250 staging trial at 16:21:51 while 249 was still verifying. It uses separate registration files, output names and a read-only ARC projection. compare300398.py checks both registration files and both output hashes against the later live stage. This is a trial only. Do not promote the files until that comparison succeeds and the predecessor receipts are verified.

## Additional math decisions on 21 December

The 22-question SAT group yielded five dual approvals, two overlap survivors and two blind keeps, 450 and 1800. The 32 replacement drafts in sat300387.py used different topics and settings for the initial pilot slots. satbank300388.py excludes shared seven-word spans from the original pilot. Only 2209 reached blind review and was rejected for missing units and a weak distractor. Neither group is published.

The 256 competition math decisions yielded four matched questions, three retained. The first replay stopped because a degree symbol was written with and without braces. numfinal300345.py now compares the two terminal LaTeX spellings while preserving the original values. original300401.py records the previous check. numwait300402.log records the successful three-row dry run. test300411.py rehearsed the round 267 handoff, which watch300410.py queues after round 266.

At 16:28:30 CET the last 17 packet completions under screen201660 had a median interval of 34 seconds. The first 17 under screen300391 had a median interval of 17 seconds. Empty packets are included. Batch sizes vary, so do not project this ratio onto publication throughput. Round 249 reached 460,589 provisional members with 4,148 additions over baseline and no membership differences in the receipt comparison. Answer reconciliation follows separately.

### Overlapping publication trial, 21 December

Round 249 verified 460,589 provisional rows with 4,148 retained additions in receipt201820.log. The separate build of 250 started at 16:21:51 CET and finished at 16:37:35, during round 249. Its screen digest starts with 9cc3a787. It has no publication authority. compare300398.py requires the conventional build to match the private registration code, confidence code, Parquet and status hashes.

From round 251, combine201887.py schedules buffer300414.py alongside prior checks. Only the supported SocialIQA plus Nordic registration shape can reuse staged work. The shell still waits for the previous handoff and checks its receipt and proof. It installs the reviewed batch normally before testing for reuse. The private build requires existing ARC assignments, unchanged inputs, the successful 250 comparison and matching files under staging and screen locks. Any mismatch falls back to conventional staging. test300415.py rejected four altered inputs in isolation. rehearse300438.py exercised generation of the new handoff with ten real SocialIQA additions.

The separate tail300434.py trial runs the passage and QA context audits against the same snapshot with output redirected. tailcompare300435.py checks all four files against the conventional results. tailfast300436.sh requires this evidence and pinned implementation hashes to run those independent audits in parallel via the local environment mirror. The normal serial path remains the fallback. Measure publication cadence separately from private build time.

Round 268 has a rehearsed two-question SAT supplement for slots 450 and 1800, following dual independent solves, both editor votes, overlap checks and blind review. See satgate300418.py and test300427.log. Competition math restarted with 256 distinct source questions at offsets 448 through 703 under numreview300428.py. numtest300429.py checks answer masking and 854 remaining eligible openings after reservations.

### Screening cache and audit results

At 16:42:13 CET tailcompare300435.log confirmed byte identity of both passage and both QA files. The parallel rehearsal took 80 seconds versus about eight minutes for the live serial pair. Local mirror imports and filesystem delays contribute to that difference. Both registration code hashes for 250 also matched, with the conventional data build still pending. The 249 answer audit retained 452,753 scorer passes plus 1,752 reviewed candidates, with 6,084 holds.

profile300439.py attributed 14.92 of 19.06 profiled seconds to revisiting historical approvals. history300440.py recorded 6,976 prompts and metadata for 334 workspace inputs. fast300441.py checks the cache digest and file metadata before supplying historical prompts to the existing duplicate checks. It falls back to full historical replay on a changed input. The six fast300441.log replays matched the original batches byte for byte. screen300442.py took over after the old worker drained through 206650. It processed 206660–206690 with rank300442.py and neighbors300442.py. The new screening controller uses the original three-way parallel limit. Historical reads remain unchanged for final publication checks.

### Slot replenishment and round 269

At 16:50:51 CET the first 44 packet completions in screen300442.log averaged 9.81 seconds between completions versus 16.56 across 72 packets under screen300391. Packet sizes shrank and these counts include empty packets. This measures screening cadence only.

The retry inventory was down to 59 contexts across eight groups at 16:46:35. feed300455.py succeeded feed300363 under the same lock and rolling quota. It permits groups of four, adds five previously unused double-checked training contexts from reserve300359.json and favors styles 3, 5 and 0. No seed with a prior successful generation is eligible. The first new batch 207030 completed both generation and screening. Monitor depletion separately from HTTP capacity.

Competition math offsets 704 through 959 passed numtest300446.py including masking and disjointness. numreview300445.py checks these in parallel with offsets 448 through 703. Final slot assignment must account for the earlier selection. sat300451.py targets 51 prior unsuccessful SAT slots with fresh settings. satbank300452.py checks all prior pilot question seven-grams as well as cumulative screened items.

Faroese slot 233 passed both reviewers and the independent blind calculation of 889 kg. Its lexical and semantic maxima were 0.324 and 0.821. Slot 127 failed semantic separation at 0.871 and 194 failed Divvun. pre300462.log and test300472.log confirm a single addition in the round 269 rehearsal. watch300471.py schedules it after 268.

### Staging equivalence and SAT follow-up

The raw byte comparison for 250 failed on Parquet ordering. Both code files and the status CSV were identical. The conventional build was used for 250. diff300487.py identified a permutation of 210 math-local rows. order300488.py built a bijection from their unique IDs while leaving every other position untouched, then proved equality of all 482,457 rows and 13 columns including schema metadata after that permutation. The two file digests remain distinct. Do not copy semantic results or receipts between the two snapshots.

This supersedes the pending byte-equality test for activation. buffer300490.py requires the pinned full permutation proof from order300488.json and its verifier, retains exact private output hashes and normal input guards, and runs before fresh semantic checks against the actual resulting digest. test300491.py rejected altered inputs including a damaged equivalence receipt. rehearse300492.py verified the shell wiring. The first live use remains pending. vectors300485.py separately matched all 5,286 vectors from 508 files plus five score comparisons. The original loop took only two seconds in this test, so the vector cache remains experimental.

Of the 51 new SAT attempts, both editors accepted 14. Twelve cleared overlap checks. Blind review retained slots 234, 289 and 1130. satpre300475.log confirmed three additions and test300484.log rehearsed the round 270 handoff. watch300483.py follows round 269. The rest were held, including weak alternatives, ambiguous fees and an impossible eight-day week.

### Further audit overlap, 21 December

The first redirected CoQA trial stopped because the wrapper expected two path occurrences. The script has three, including two references to its temporary output. The corrected front300495.py and front300496.sh trial finished both CoQA and generative checks in 19 seconds, with a byte-identical CoQA proof and equal statistics under the same input hashes. frontfast300497.sh runs both in parallel with the local environment mirror and falls back to the original pair on failure or pin drift.

The round 250 semantic snapshot became available for screening around 16:59:22 CET. After the search, checks300535.sh independently ran exact-window and semantic hit classification in 11 seconds. post300546.log verified exact.csv, triage.csv, by-task.csv and report.json byte for byte. semantic300546.py retains the production search and summary scoring, parallelizing only the two independent checks. Their guard falls back to the existing runner. rehearse300548.py verified the combined round 251 script. Actual publication cadence remains to be measured.

Competition math offsets 448 through 703 had two dual approvals. Blind review retained the ellipse locus problem and held the ambiguous meaning of most circular. numwait300504.log and test300513.log verified one scheduled addition in round 271. Offsets 960 through 1275 passed numtest300520.py before numreview300519.py started. audit300517.sh extends answer verification through 290, conditional on the preceding receipts.

The 68 fresh SAT attempts yielded 18 dual approvals, 13 after exact checks, 12 after overlap screening, five blind keeps and four selected. satdiversity300536.json holds 1446 because it repeats the ticket-price scenario in 227. This supersedes the five-row dry run. Only watch300544.py was launched for 272 after test300545.py verified four additions.

## Overlapping publication and small source pools

At 17:09:25 CET on 21 December, handoff201887.sh.buffer.log recorded isolated staging for round 251 while round 250 still had verification work in combined201861.log. This confirms concurrent execution. The parent receipt and staging checks must still succeed before promotion. Window 59 ended at 17:10:41 with no new publication and 460,589 provisional rows. The live handoff has no measured speedup yet.

Competition math offsets 704 through 959 yielded six matched items and four retained. equiv300562.py and test300563.py check item-specific equivalence for 594, 846 and 860. numredo300565.log confirmed the four-row dry run. test300559.py passed after correcting the dry-run log path in numpatch300557.py, with results in test300568.log. watch300558.py schedules round 273. numwatch300577.sh waits for the remaining 316 decisions before matching, excluding the previous four slots.

At 17:15 CET stock300304.py found three unused contexts per source in eight SocialIQA pools. The four-context scheduling minimum prevented dispatch. feed300573.py supersedes feed300455.py under the same exclusive lock, permitting one to three contexts with unchanged exclusion, quota and review checks. Batch 207820 started at 17:16:06 and returned two dual approvals out of three. satrun300572.sh separately started 50 new SAT attempts on targets without earlier dual approval.

## Round 250 and grouped registration rehearsal

At 17:17:30 CET combined201861.log recorded snapshot e10ceef81ced0fcf39a948b84bab014d09afb738342e90fb04d0b4d1e1d45fc8. receipt201861.log and members201861.log verified 460,589 to 460,605 with all prior members preserved, leaving 39,749 unfilled. The preliminary answer ledger counted 452,771 score passes, with the content audit separate.

The SAT run sat300570.data yielded five dual passes in 50 attempts. Four cleared exact and overlap screening. Blind review retained slots 217, 273 and 1321 and rejected 753 over wording and distractors. satpre300580.log confirmed three. test300594.log verified the round 274 rehearsal and watch300593.py was launched. satrun300585.sh continues with 45 new attempts on unapproved targets. The SocialIQA candidate in 207880 was withheld for repeating the ear-covering cue and noise inference.

group300581.py installed 22 queued supplements for 252 through 273 onto isolated script copies. The 49 additions plus the three new SAT keeps have 52 distinct task slots and UIDs in verify300597.json. verify300595.py incorrectly required unique symbolic groups and verify300596.py compared against an earlier parent ledger. Use parents201724.json and math_ledger.compatible for these translations. Four Faroese pairs intentionally share a source template with separate English parents. Slots 1141 and 613 both yield 90, one about hay and the other about walking. This is a registration rehearsal only. Production overlap and full membership checks remain required.

## Supplemental checks after the grouped rehearsal

The 45 SAT attempts in sat300583.data produced five screened questions and four blind keeps. satdiversity300606.json holds 678 because 1165 already tests the same five-face prism calculation. satpre300606.log supersedes the four-row trial and test300615.log verified the three-row round 275 rehearsal.

The last 316 competition math candidates in numreview300519.data yielded seven matches. Three passed blind review and numwait300616.log verified them. The other four had ambiguous geometry, natural-number conventions, circle degeneracy or multiple asymptotes. test300629.log verified round 276.

Of 40 SAT attempts in sat300603.data four cleared screening and three passed blind review. The live registration check rejected the set. collision300634.py identified physical row 1538 of synthetic-main already using the same numeric row as one proposed target, with distinct group and UID. satdiversity300635.json holds that target. satpre300635.log and test300644.log verified only the remaining two for round 277. Checking unpublished logical targets alone is insufficient. None of these rehearsals is a publication receipt.

## Grouped round 252 supersedes separate supplement rounds 252 through 277

Round 250 passage and chunk checks finished by 17:33 CET. The final content201797-250/receipt.json supersedes the preliminary answer ledger with 452,769 score passes, 1,752 individually reviewed candidates and 6,084 holds. audit300124.log confirms 454,521 reviewed. Round 251 began isolated staging at 17:09:25, completed it at 17:33:47 and verified its buffer at 17:34:01. combined201887.log confirms consumption of the identical staged screen digest 4225779930465ffda7e80b5aefc3b081610a8bb737fb0bc9d27509f2aab8bf69 at 17:34:07. This confirms reuse before full semantic and publication proof.

The former chain required fresh SocialIQA approvals to release each supplemental batch. verify300652.py and bundle300653.py replayed 61 distinct slots from 27 batches including one further SAT keep from 36 attempts. The inventory includes 21 AGIEval, 20 Faroese symbolic math, 15 competition math and five Danish citizenship questions. test300658.py rehearsed a grouped round including three additional SocialIQA rows. switch300659.sh retired fill201902.py via stop201902 before any old round 252 handoff and started fill300657.py at 17:33:56. All previous per-round numbers after 251 are now historical rehearsal labels. The active controller generates handoff300650.sh after the 251 proof milestone. It retains all individual registrars, prior member checks, full-set verification and the answer audit. Do not separately launch the old chain or count the 61 as published.

During round 251 the new reader bank appeared at 17:37 CET. Candidate overlap checks waiting on the updated snapshot resumed by 17:38:20. forms300666.py translated eight additional verified parent questions. Divvun rejected one, five of seven received dual approval and only slot 937 passed both overlap checks. See packet300668.log.

## Supplemental publication without a SocialIQA dependency

At 17:44:46 CET on 21 December, handoff300650.sh.buffer.log confirmed the grouped round 252 launch during proof of round 251. Three SocialIQA keeps through 208168 and 61 supplemental slots are staged for 64 potential additions. The expected cumulative delta over baseline is 4,242. Approval still requires the live proof and roster comparison.

Round 253 uses fill300715.py, which starts queue300714.py at the previous proof milestone even if no new SocialIQA keeps have arrived. test300716.py exercised an empty SocialIQA queue and a simulated one-row queue. bundle300711.log verified six distinct additions and checked the combined 67 supplemental slots against verify300652.json. satpre300675.log and satpre300678.log supplied three SAT additions. All candidates in the next two packets were rejected by blind review, so the positive-selection assertions in satpre300687.log and satpre300694.log appropriately prevented registration. The two subsequent batches of 18 yielded zero dual approvals.

pre300680.log and pre300704.log supplied three Faroese math translations. Of the seven further translations in forms300696.py six cleared both reviewers and three passed overlap. Blind review retained the printer and quiz problems and held the ambiguous slide terminology. The two verified slots 943 and 1575 join 937. These are translations of verified parents with unchanged answer keys.

Window 60 ended at 17:40:41 CET with 16 published. The seven completed SAT batches totaled 254 attempts, 30 dual approvals and 25 exact and overlap passes. SocialIQA recorded 223 attempts, 217 parsed, 177 dual solves, 22 dual approvals, 14 manual decisions and two final keeps. The remaining small SocialIQA pools have very high retry counts. Repeated generation on these sources alone cannot sustain the publication target.

## Round 251 reconciliation and GPU comparison on 21 December

The final publication at 17:55 CET retained 460,618 rows, 13 new SocialIQA rows. This supersedes the expected 14. The first receipt stopped on the missing Faroese slot 528. editor300750.py isolated the standing holds1667.py rule for templates 0 and 26, which exempts only repair1668.py itself. The parent passed and the translation remained excluded. recover300745.py and member300745.py verified the exact addition set and unchanged prior members. The original failed receipt remains in receipt201887.log. After the answer audit, 452,782 scored directly, 1,752 had reviewed answers and 6,084 remained held. No new answer generation ran.

The 252 buffer began at 17:44 CET during 251 verification. restart300746.sh waits for this isolated work and the corrected membership check before continuing through recover300746.py. The new expected delta is still 64. pipeline300759.sh now screens out source IDs 0 and 26 before translation review. The separate 225-row stock passed that filter. verify300652.json had no row in the two excluded groups.

bench300744.log supersedes the pending GPU comparison for bench300395.py. On the round 251 bank, 16 queries produced identical nearest indices and decisions at all four cutoffs with absolute score tolerance 0.000002. With eight CPU threads, warm searches took 21.8 and 26.8 ms versus 1 ms each on GPU. GPU load and first search together cost 4.77 s on the first side. No persistent GPU was allocated. A small isolated batch would pay more in startup than it saves in search.

stock300763.py found no fresh SocialIQA contexts under the previous document and quality rules. Only one eligible retry context remained around 18:04 CET. rank300757.py extends prior-packet scoring across batch 210000 under the same lock. For Danish citizenship, full300755.log verified 130 draft quotes from 196 attempts, 18 were matched and three passed blind review. decisions300756.json retained the Nordic Council item and held two repeated facts. prep300756.log verified the retained source.

Round 252 reused its verified buffer at 18:08:57 CET. The staged lexical screen installed at 18:09:28 while generation and concurrent screening remained active. precheck300789.log found no further editorial exclusions in verify300652.json and confirmed one additional Danish citizenship dry run. satpre300733.log, satpre300773.log and pre300770.log are three separate one-row dry runs. These four are outside the 252 and 253 counts. The 253 controller is fill300749.py with the corrected predecessor count and launch300749.sh. The latter substitutes both watcher PIDs from the original carry and member templates.

The previous SocialIQA stock ran out at 209880. stock300778.py admitted longer source passages and exclamations as possible seeds only. Of 31 previously unused document groups, 26 passed overlap screening and three passed both reviews twice, as recorded by pool300781.py. switch300786.py pinned reserve300781.json and drained the previous controller. feed300787.py started batch 209890 at 18:08:36. Generated text, overlap and review criteria are unchanged.

Window 61 ended 18:10:41 CET with 13 published, 29/h over one hour and 64.67/h over six. The original Nordic subtotal inferred one publication from registration and a successful round. This is superseded by meter300790.py, which verified the actual math-local UID set remained unchanged, preserved the original files and corrected the 61 counters. socialmeter98115.py now counts manifest additions relative to 250. All 13 were SocialIQA additions from earlier batches. The 119 new SocialIQA attempts produced 109 parsed drafts, 90 dual solves, nine dual editorial passes and four manual decisions without a keep. The four SAT batches 300718, 300765, 300775 and 300783 totaled 63 attempts, four dual passes and two retained after screening and review. The extra three SocialIQA seeds were exhausted by batch 209960. The controller remains available but has no eligible source in its current pools.

## Round 252 exclusions and fresh math review on 21 December

The first proof failed at satgate300418.verified. This supersedes the earlier expectation of 64 additions. The live and snapshot screens agreed on all 61 supplemental UIDs and both flagged Faroese slots 57 and 233 for implausible premises and AGIEval slot 450 for options. holds300822.py verifies the original SAT replay and exact row contents, excludes the flagged UID and demands a clean sibling. Its replay checks all 61 rows and the exact three flags before returning 58. The subset plus three SocialIQA rows is awaiting the complete publication checks. The retry via retry300825.sh at 18:20:11 CET retains the existing semantic snapshot, checks its digest, then runs proof, coverage and final QA. The earlier failed attempt remains in combined300650.log. A completed proof and membership receipt are still required.

Round 253 now uses bundle300796.py. test300799.py verified both possible SocialIQA handoffs and bundle300796.log confirmed 10 disjoint candidates. This supersedes the previous six-row plan. After 252 stopped, launch300826.sh restarted isolated staging for 253 with the corrected proof dependency, using proof300824.py, buffer300827.py and check300835.py. The abandoned b300710 buffer must not be published.

SAT 300805 and 300816 separated the exam, answer key and arithmetic evidence in the editor input. Eight of 23 passed both editors and six passed overlap checks. Five failed blind review. The one retained scaling question passed satpre300829.sh. No sustained improvement is established. The original Faroese carp premise was rejected in manual300803_0.json.

numstock300814.py expanded the eligible length and exact answer formats while preserving source validity, non-synthetic provenance and overlap rules. numproof300814.log reconstructed all 1,021 source answers. numprior300820.py found 41 prior normalized matches. numnear300814.py cleared 392 before lexical and prior exclusions. numreview300821.py began dual review for 293 candidates against 846 unoccupied physical slots in snapshot 12cf6762cab7. numwait300833.sh requires all 293 decisions before matching and blind packet preparation.

Round 252 published at 18:24:57 CET. compare300842.log independently checked the stable manifest and snapshot for all prior members and 61 additions, bringing the provisional count to 460,679. receipt300650.log found 4,238 additions since the historical baseline with no missing or extra IDs before the answer refresh. The new rows comprise 20 AGIEval, 18 Faroese symbolic math, 15 competition math, five Danish citizenship and three SocialIQA. The three excluded IDs remain flagged.

early300841.py replicated the full option check, identifying the normalized collision between 7.2 and 72 in slot 450, and found source 61 in Faroese slot 937 for round 253. This supersedes the expected ten additions. holds300843.py and adjust300844.py require that exact premise hold and nine otherwise clear rows in the next live screen before the receipt succeeds. The staging input still contains all ten. pipeline300840.sh now excludes these restricted template families before new translations. The extra SAT slot 156 passed both independent review and the registration dry run in satpre300829.log. It is not in 253.

## Overlapping publication and review on 21 December

delta300857.py checked the round 252 membership and statuses separately from the changed snapshot bindings. delta300858.log found no prior answer record changed across UID, task, mode, source coordinates, origin, answer and status. The 61 additions passed scoring. The subsequent content audit retained 452,843 scored and 1,752 reviewed records with 6,084 holds.

Round 253 published nine additions at 18:41:39 CET, reaching 460,688. receipt300710.log verified 4,247 additions since baseline with no missing or unexpected IDs against snapshot 6a4789af7dc1956367eb53c1c23e8013cc5377e29b839e4718d2414c89a70e6f. launch300863.sh began speculative staging for round 254 before this receipt, using two SAT rows. Installation still requires the preceding receipt, completed internal checks and a validated buffer or fresh staging.

satflow300864.py starts the next generation batch during overlap screening of the previous one. Of 47 follow-up attempts in sat300865.data, ten passed the editors and four reached blind review. None survived, mainly due to weak distractors. readpairs300884 through 300896 attempted 31 paired reading items. Five passed both automated views. Independent full and excerpt reviews retained no pair, including cases with ambiguous alternatives or claims stronger than the quoted text. These pilot batches are absent from the legacy generation counters in throughput91690/62.md. Use per-worker records for stage totals and the snapshot series for actual net publication.

delta300904.log and delta300905.log confirmed all nine additions passed scoring and all prior answer records and status labels survived the manifest change. The round 253 content audit lists 452,852 scored, 1,752 reviewed and 6,084 held. The 293 competition math candidates produced five matched reviews. Independent review declined all five, including a key missing part of the requested response and an instantaneous velocity problem outside its assigned topic.

SAT runs 300870 and 300875 contributed four blind approvals from 65 attempts. launch300910.log confirmed replay for round 255 while round 254 was still staging. satflow300912.py continues with only the 20 unpassed slots and keeps the previous banks in duplicate checks. rank300934.py matches Faroese rows to source templates by group. This supersedes direct indexing in rank300933.py, which failed on physical row numbers outside the source range. All 1,486 Faroese snapshot rows mapped by group. Among 192 remaining candidates the ranker found 13 from two templates without a Faroese representative. Counts only guide drafting. The complete language, model and overlap checks still apply.

Round 254 verified the speculative buffer at 18:48:58 CET. Preparation began at about 18:38, leaving 5 minutes 32 seconds from the 18:43:26 handoff. Overlap is partial. Round 254 had not yet published at handoff. The first 20 attempts in satflow300912 passed four dual editor checks, two exact checks and one overlap check. Blind review retained 2245 and satpre300918.log confirmed its dry run.

pipeline300938.log stopped at a nonempty assertion. Both votes were complete and split, so zero rows qualified. pipeline300945.sh uses outcome300945.py to distinguish a complete batch with no dual approvals from missing, duplicate or invalid decisions. It checked the original votes against each pinned record and reproduced zero approvals on 300938 and one on 300941. The latter failed semantic overlap at 0.870.
