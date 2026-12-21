---
type: Plan
title: Mimir BenchMax C multilingual review
description: Round 74 coverage, multilingual instruction rewrites and duplicate screening.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-19
confidence: high
---

# Mimir BenchMax C multilingual review

This continues [instruction coverage](mimir-benchmax-c-instructions.md) under the [Set C plan](mimir-benchmax-c.md). Paths below are relative to `logs/analysis/mimir-benchmax-a-v1/set-c/`.

## Round 74 on 2026-12-18

Comparing unique UIDs in stable provisional manifests verified by `report179.complete()` at 17:25:49 and 23:28:55 CET shows 2,415 additions and 166 removals. Coverage grew from 449,107 to 451,356 of 500,354. This is a snapshot comparison and includes neither pending reviews nor a final quality certification.

After round 74, `hold2051.py` retains Lucas critique item 945 and excludes competing items 7141, 2979 and 5754. Verify the effect in subsequent manifests.

## Instruction review

Use `open2053.py` to identify remaining slots from the expanded edit pool. Model agreement alone was insufficient for Estonian. Independently authored rewrites in waves 2054 and 2057 received dual approval on 17 of 18 and 15 of 16 respectively. Mixed wave 2060 received 15 of 16. Use `precheck2055.sh` to replay only approved receipts into 2056, 2058 and 2061 before lexical review so rejected drafts cannot conflict with subsequent repairs. The additional same-language character comparison in `theme2059.py` reached 0.444 across these waves, including similar formatting constraints. Review neighbors before registration and verify inclusion separately.

## Later registrations

The 47 approved rows above passed comparison against 655,272 indexed prompts and registration in `register2062.log`. For example, the high Estonian overlap at line 145 reflects the prescribed answer choices shared with unrelated questions. Wave 2063 added 13 of 15 Greek, Croatian and Slovenian drafts through 2064. The closest Croatian match used the same two-message format for a different purpose. `register2065.log` confirms 1,295 total registered instruction repairs. These 60 new rows still need the subsequent stable manifest check.

Faroese waves 2066, 2068 and 2069 preserved source quantities and recomputed answers. Slot 1148 failed spelling on two variants and failed reviewer agreement on the third. Only slots 206, 1958 and 1961 qualified for gate 2070. The repeated spelling diagnostics during replay come from the discarded drafts.

Gate 2070 verified and installed three rows in `register2070.log`. Round 75 had already started screening, so verify all 63 registrations in a subsequent snapshot. `coverage2067.sh` queues rounds 77 through 79 behind the coverage lock.

## Quantitative MMLU review

Five of six new questions in `manual2071.tsv` matched free subject and answer profiles. The covariance question did not fit. `solutions2072.py` independently recomputes the five placed keys. Its covariance example only checks a special case and is outside the placed set. `focused2072.log` showed incidental terms in unrelated questions. The stricter lexical comparison in `compare2073.log` excluded the stamps, towing and permutation questions at 0.25 or higher. The mosaic question at 4422 and polynomial quotient at 64 have unrelated nearest neighbors. `finish2075.py` restricts registration to their intersection with complete dual blind and editorial approvals.

The completed 2075 review admitted none. Four rows failed editorial agreement and the mosaic review was invalid. Do not treat successful independent calculations as editorial approval.

## Applied MMLU and Spanish and Catalan instruction review

All eight questions in `manual2076.tsv` matched screened vacancies. `solutions2078.py` checks the keys through arithmetic, enumeration and numerical differentiation, with the tile as the explicit unit of random assignment for the glaze study. Three passed blind and editorial review by both teachers. `compare2077.log` excludes two of those at 0.389 and 0.273. The survey question also resembles an existing sample-size question. Only the rotating beacon passed. Gate 2084 installed it at 4770 with maximum lexical score 0.173 and maximum cross-language cosine 0.609. The nearest held question concerned a blinking light and proportional reasoning.

Wave 2079 received 15 of 17 dual approvals. `neighbors2082.py` compares the short stems and instructions with both sides of the multilingual vector bank under its shared lock. The 1,155,422 cached vectors for the round 75 search include historical entries, so use the active side arrays to select matches. The Spanish train notice at line 491 scored 0.820 against a Spanish platform change notice with the same audience and capitalization. Its character match in `theme2081.log` was 0.365. Exclude it from 2083 despite passing the automatic threshold. `audit2085.py` tracks 78 rows from 2056 through 2084 by UID, slot, task, prompt and truth against stable manifests.

## Faroese family trials

After 2070, `pool2087.py` found 299 Faroese, 11 Swedish and nine Danish slots among the remaining eligible parents in the 1869 pool. These counts do not measure all missing symbolic slots. Wave 2090 yielded zero approvals. Eight mango-tree items failed Divvun in context and both reviewers rejected all ten desert driving variants. A vocabulary list alone produced no spelling findings in probe2089, so test full sentences. Keep the spelling and review requirements in force.

For families with previous successes, `nord2092.py` produced 19 full-sentence Divvun passes. Both editors agreed on nine rows for gate 2093. Of eleven additional variants in 2094, seven passed spelling and three received both votes. Two rewritten items in 2095 passed both checks for five total in gate 2096. The four sea monster items and seven broken glass items did not earn dual approvals despite previous success in their families.

`audit2097.py` independently verified 14 distinct parents and answer keys with one group per source family across six families. Gates 2093 and 2096 use per-row receipts and separate manifest watches. Multiple numerical variants within a symbolic family retain the same split group. Their individual approvals do not establish independent concept coverage.

## Round 75 on 2026-12-18

Stable manifest 07f068bf129c verified 451,411 of 500,354 slots, with 48,943 remaining. Relative to round 74, `delta363.py` found 58 additions (36 instruction, 18 Faroese symbolic math, two idiom, one code and one choice) and three MMLU-Pro removals. The 18 Faroese additions were from gates 2039 and 2042. Gate 2048 and all 78 candidates tracked by `audit2085.py` were absent from the snapshot. Gates 2093 and 2096 installed after that screening pass.

`audit2086.py` confirmed only 945 survived among the four previously flagged Lucas critique items. `conflicts938.py` also revealed 7582, a paraphrase of that expectation adjustment question. Two incoming questions had pushed existing verified questions beyond the 0.90 internal threshold. The borrowing question at 7128 repeats 77 (0.915), and the aromaticity question at 7066 repeats 2424 (0.929). After inspecting the prompts and keys, `protect2102.py` excluded the three newer UIDs at source selection with source and row checks. `audit2103.py` tracks restoration without changing thresholds.

Wave 2099 produced ten dual approvals from 17 translations. Wave 2100 added five of nine, including the rewritten 1148. `audit2104.py` checked 15 distinct parents in ten groups, answer keys, exact English source, Divvun findings and reviewer agreement for gate 2101. The source credit questions with ambiguous weekday order were left out.

## Danish citizenship guide on 2026-12-18

`stock2106.py` found 194 short dated guide spans outside the wave 27 output and previous TSV drafts after accounting for both tab and pipe delimiters. This is a drafting pool. Date mentions alone do not establish that the facts are new or that the question is sound.

The 53 assistant questions in `civic2107.tsv`, `civic2108.tsv` and `civic2109.tsv` used the pinned guide, page offsets, literal answer check, production quotas, both teachers solving blind and both checking the page. Of those, 25 passed, 11 failed proximity, eight failed overlap, six failed blind and three failed editorial review. The initial Storebælt question failed the source anchor because both answers appeared in the passage. The revised year question passed before the review run.

`civic2110.py` compared accepted stems with the Danish citizenship inventory, existing candidates and other new questions. Exclude 301 as a near repeat of the UN deployment question and 291 because the neighbor gives away the answer about absolutism. The topic scan in `theme2113.py` also caught 52 repeating the Danida responsibility question. Exclude 53 and 104 for weak distractors. `install2114.py` verified that all 390 earlier placements were unchanged and added 20 to `civic_assign27.py` via `civic2111.py` and `civic2111pins.py`. The independent quota replay in `audit2115.py` confirmed 17 DFM and three EuroEval rows. Await manifest inclusion before counting these. Gate 2101 also installed the 15 earlier Faroese rows. `audit2105.py` covers the combined 122 pending rows from before this citizenship batch.

## Additional Danish and multilingual checks on 2026-12-19

Waves 2117, 2118 and 2120 used 55 more source spans. The automated checks rejected 13 on blind answers, ten on proximity and nine on overlap. Of the 23 dual approvals, omit the Black Death question 854 (0.952 against another citizenship question) and 499 and 710 because other prompts disclose the Skagen and EF package answers. Also hold 1002, 725, 696 and 688 over wording or distractor quality. `civic2121.py` and `theme2123.py` cover semantic and topic checks. `install2125.py` added 16 DFM questions while preserving all 410 prior placements. The independent replay in `audit2126.py` confirmed 426 placements and no quota excess. `install2125.log` tracks their manifest results.

`audit2122.log` verifies completion of the 1,103 planned edits. The 541 dual approvals remain a review pool. For example, item 2351 mixes Cyrillic and Latin in a Bosnian sentence. The independent replacement already in `repair2022.data` uses Latin script throughout. Keep excluding model-only drafts from automatic publication. Wave 2127 yielded 11 of 15 independently written Bosnian questions and witnesses with both votes. The largest same-language character match against the round 75 snapshot, held examples and this batch was 0.274.

Round 76 screening started before gate 2101 and the second Danish citizenship batch were installed. `live2136.py` found 127 of the first 142 candidate UIDs with empty flags. The missing 15 match gate 2101 exactly. The later 16 Danish rows were also absent. Pro slots 77, 945 and 2424 were present without flags and the three newer duplicates were absent. This checks the live screen only.

`neighbors2130.py` identified Bosnian line 259 as another station lost-property form, with cosine 0.786 against a Serbian railway station draft. Exclude this despite the different transport mode and number of fields. `repair2131.py` limits the first wave to ten originals. Wave 2132 adds eight dual approvals out of eleven. The largest character score across these 18 against the same-language comparison pool was 0.307.

Registration 2137 installed all 18 retained Bosnian rewrites for 1,327 instruction repairs. The malformed Bosnian notice in the lexical neighbors of 199 was the rejected draft of that very slot. Its prior UID matches the replacement receipt.

Of eleven further Danish drafts in 2138, five failed proximity, one failed blind solving and one failed editorial review. The semantic comparison in `civic2139.log` showed that 397 repeats the question about who oversees the administration. Exclude it even though the five explicit Ombudsman mentions in the topic scan are all flagged synthetic drafts. Registration 2142 added 322, 352 and 480 without displacing earlier placements, for 429 total. The 18 Bosnian and three Danish additions require a later screening pass.

## English ARC repairs and semantic screening on 2026-12-19

The earlier ARC queue had no unreviewed output. `unused2144.py` found 302 rejected curriculum drafts without a previous replacement in ARC TSV files. Waves 2145 and 2148 supplied 22 new science questions on these topics. Eight and five respectively passed both solves in opposite answer orders and both editor votes. Retain only nine. The sealed syringe repeats the particle-density question about a cylinder almost exactly despite cosine 0.828. Exclude the paper airplane design comparison, ramp and wet sand questions for proximity to existing tasks. See `compare2146.log`, `compare2149.log`, `theme2147.log`, `theme2150.log` and `neighbors2151.log`. The latter uses 2146 and 2149 as comparison identifiers for the two waves. Gate 2152 pins both banks and votes, checks the selected UIDs and expands the projection from 353 to 362 without changing prior slot assignments. `audit2153.py` watches for the nine in subsequent stable manifests.

Snapshot 46c056c1d111 had 126 of the 127 recent screened UIDs clear exact and semantic exclusions in `semantic2154.py`. The exception is Faroese symbolic 714, about a sea monster consuming ships. `inspect2155.py` identifies the top matches as Icelandic news about police calls and severe weather, at 0.913 held and 0.910 internal. The row stays excluded. `rrn2156.py` found 34 semantic flags among 841 otherwise unflagged Faroese symbolic rows. Only this one had all above-threshold nearest matches in RRN. These comparisons do not rule out additional matches beyond the nearest neighbor. No threshold change or waiver was made.

Waves 2158 and 2160 yielded 18 dual approvals from 24 drafts. Gate 2164 retained seven, expanding the projection from 362 to 369 pending manifest verification. See `compare2159.log`, `compare2161.log`, `neighbors2162.log` and `theme2163.log`. Manual review excluded similar spoon-temperature, wetland peak and leaky gauge questions even at cosine 0.842, 0.799 and 0.780 respectively. The rubber ball rebound question remains on hold due to mmlu_pro/10015. Wave 2166 has nine dual approvals from twelve drafts pending selection. Exclude line 6 (zero-based) for overlap with dfm/arc_easy/Mercury_7116358.

Gate 2170 selected lines 0, 2, 4, 7 and 9 of wave 2166 after `compare2167.log`, `neighbors2168.log` and `theme2169.log`. The cloth question asks for a rate ratio while the prior cloth item concerns experimental controls. The dissolved sugar question asks for excess solid at equilibrium while the prior mass question asks for total solution mass. Hold the frost, skaters and volcanic cooling questions given existing scenarios. `install2170.log` verifies 369 to 374 projected ARC repairs with old assignments intact. `audit2171.py` checks future manifests separately.

## Round 76 and instruction follow-up

Stable snapshot `46c056c1d111` verified 451,541 provisional rows, leaving 48,813 slots. Compared with 07f068bf129c, `delta363.py` found 76 new instruction, 31 Faroese symbolic math and 24 choice rows and one MMLU-Pro removal. Of 107 rows from the earlier tracked batch visible in this screen, 106 passed.

Luxembourgish batch 2172 received four dual approvals from twelve drafts. `neighbors2174.log` identified a sibling key message at cosine 0.861 in C. Exclude line 99 despite different circumstances. Subset 2177 replayed the remaining three against the original receipts and registered them. Estonian batch 2176 received ten dual approvals from sixteen drafts. `cross2178.log`, `neighbors2179.log` and `theme2180.log` distinguish the request for guitar strings from a thank-you for lending a guitar. Both subsets require a later stable manifest.

Registration 2178 installed all ten Estonian rows, bringing the instruction repair projection to 1,340. Wave 2181 found 131 new MMLU-Pro candidates. Both teachers accepted 96. Eighteen survived slot checks and the lexical comparison in `compare2182.log`. Seven matched an independent blind answer in `blind2183.data`. Use `neighbors2186.log` for the self-excluding search because 2184 returned the candidate itself for six rows. `theme2185.log` revealed near repeats for ecological validity, universalism and sequential consistency. Hold the retrotransposition and anatomy items for conceptual proximity and awkward wording respectively. Gate 2183 registered only the proofs for lines 583 and 7954. Both are from the live pro stream. `verify2187.py` found 7954 in round 76 but 583 was absent. The latter is record 2987 of `pro.data`. Recheck both against a subsequent stable manifest before counting them.

## Subject targeting in standard MMLU

Round 77's screened parquet contains all 20 UIDs tracked by `track2202.py`, including both MMLU-Pro proofs. All lack initial flags. The older round 76 provisional manifest contained none of the 20. Inclusion remains subject to semantic checks and proof replay.

All twelve algebra and computer science drafts in batch 2189 had their keys recomputed by `solutions2191.py`. Only the rotating seal at slot 64 passed both blind solves and both editorial checks. Gate 2193 installed it. Batch 2194 had twelve dual approvals. `audit2198.py` compares answer choices as well as stems. It found held or internal repetitions for unfinished tasks, sound habituation, relative intensity and unused appointment capacity. Gate 2201 kept six after additional topic and lexical exclusions. The exploratory `early2199.py` comparison correctly aborted on a changing input fingerprint. Use the completed lock-protected `compare2190.log` and `compare2195.log` instead.

`scarce2200.py` checks candidate concepts against English terms in existing choice items. Treat absence as a drafting cue only. `pending2208.py` reads registered manual MMLU gate slots, which can still be absent from the latest screen. Reserving them avoids conflicting placement such as 7267 and 7215 in wave 2203. `cross2214.log` compares all 45 drafts from waves 2189, 2194, 2203 and 2209 to one another. Keep at most one of the two consideration set questions.

Gates 2207, 2213 and 2221 retained 10 of 12, 8 of 9 and 7 of 12 respectively. All 33 passed both blind solves and editorial checks. Exclusions include the prior consideration set draft, derived demand, the soap product mix question, child conservation tasks and an interrater reliability scenario already present in held MMLU. `neighbors2206.log`, `neighbors2212.log` and `neighbors2220.log` searched the d905b8c684dd bank. The 7222 held neighbor was a report, govreport/292, at cosine 0.676 with no prompt returned in the inventory preview. No semantic waiver. `replay2224.py` replayed all five gates against the round 77 screen with 32 distinct available slots and UIDs from 57 drafts. `watch2225.py` checks subsequent provisional manifests. These 32 are pending. Topic selection is promising in the sampled subjects but cannot be extrapolated to all subjects.

For future MMLU drafting use `python topic_index2222.py 'inter-rater reliability' 'share of voice'` for phrase counts or set SHOW to a small integer for examples. The index normalizes case and punctuation across prompts including options for 73,877 held and 58,804 screened choice rows. It rejects stale input digests. Rebuild under `flock -s screen.lock python topic_index2222.py` without arguments. The first builds compared a SQL tuple to an integer. The corrected scalar comparison and integrity check passed, and `check2223.py` matched ten phrase searches against direct scans. This exposed four hyphenated inter-rater reliability hits missed by the unhyphenated drafting cue. Phrase counts are for planning only.

`prepare2216.py 2217` generated the pilot's placement, teacher review, lexical, topic and semantic comparison scripts from a new TSV and per-line topic patterns. `process2217.sh` completed all 12 examples, with parallel comparisons and independent teacher votes. `mk_gate2216.py` builds an installer for a separately reviewed subset. Keep manual key checks and review of neighbors before registration. The placement helper conservatively reserves all other recent draft slots from wave 2203 onwards and registered earlier manual slots. Reconcile unused reservations before trying to fill the final vacancies.

## Subject expansion and retrospective overlap audit on 2026-12-19

Of 16 public relations drafts, all passed both models. Gate 2230 installed 11. The press kit already exists under a synonym. The media control question overlaps the independent editorial coverage scenario, and the situational publics classification has close held coverage. In sociology nine of fourteen matched open profiles and eight passed both models. Gate 2235 retained six. Hold the library queue example because the held thumb-sucking item already asks for the same informal negative sanction. In professional psychology 16 of 16 passed both models. Gate 2241 retained 12 after lexical, held and internal topic checks, including dropping the written contingency contract and preparation stage scenarios. See `focused2228.log`, `focused2233.log`, `focused2239.log`, corresponding neighbors logs and `cross2242.log`. Combined replay 2246 verified 61 unique MMLU assignments across eight gates. All remain subject to screening and manifest validation.

The earlier 451,541 for snapshot 46c056c1d111 is superseded for candidate accounting by **451,502** after exclusions. The original verified receipt remains intact for provenance. `legacy2243.py` found 13 provisionally included choice items mentioning the Zeigarnik effect. Some were distractors. After checking keys and stems, hold 2245 pins 24 exact MMLU-Pro UIDs covering repeated unfinished-task recall, a stem disclosing the answer to held MMLU 3162, duplicated spills and an ambiguous advertising item. Eleven were previously counted. `clusters2248.py` groups normalized correct options for review. A shared key alone does not establish overlap. `view2249.py` and `held2250.py` helped identify 28 additional previously counted rows in hold 2251, including repeated upstream order amplification, the same 250 ms target interval, the same chemistry study setting, and direct repeats of held bystander and drawing reward concepts. The two sets are disjoint. Both holds match full row identity and feed the editorial exclusion stage of `confidence_now.py`. No source rows were deleted.

Round 77 started confidence computation before these holds. Run `python adjust2253.py` on new stable snapshots to apply both pins separately until the checks are reflected in the regular manifest. The adjusted parquet and JSON under the snapshot's `editorial2253/` directory retain the parent digest, output digest and removed UIDs. The adjusted file is provisional. The round 76 readback verified 39 removals and 48,852 remaining. `check2252.py` tracks both holds and the 61 pending UIDs. This was a targeted audit. Other concept duplicates may remain even where exact and automatic semantic checks are clear.

## Round 77 and SocialIQA quality reset on 2026-12-19

Round 77 d905b8c684dd verified 451,628 provisional rows before the retrospective review. All 20 candidates tracked by `audit2216.py` were included. The earlier adjusted reports from scripts 2253, 2261, 2263 and 2270 are **superseded for this snapshot** by `adjust2286.py`. The latter verified 449,625 provisional UIDs, leaving 50,729 slots, after removing 2,003 unique UIDs. Of these, 59 came from the combined 72 pins of 2245, 2251 and 2255. The 20 additions to the hold list in 2255 include a question about splitting that names the answer in its stem and repeated scenarios involving insurance, sunk assets and cognitive biases. Script 2256 then flagged 29 cases across choice tasks where exactly one answer appeared verbatim. This is a review signal only. Fourteen were SocialIQA and included missing actors, implausible alternatives and answer leakage.

Both Gemma models reviewed all 1,954 existing SocialIQA rows in `social2257.data`. Of 775 dual approvals, three still had manual flags. Opposite answer permutations in `blind2264.py` are ABC and BCA (a rotation). Blind checks passed for 717 of 772. Consistency checks in `surface2268.py` retained 589. Copy review 2274 found only 15 that both models accepted under the stronger English and distractor criteria. Five were then excluded manually for missing context or weak distractors. Thus 1,944 originals remain withheld. These figures reflect a much stricter quality policy than the original source replay, not an estimate of wrong answer frequency in the original benchmark.

`stock2258.py` found 23,916 disjoint source candidates by checking pinned training and validation material, original contexts, exact and rare terms, formatting and other quality signals. The first 6,000 went through dual editing, the 0.87 proximity exclusion, blind solves with different permutations, surface checks and copy review. This produced 52 distinct assignments to replace prior rows. Source receipts, validation exclusion, score and model checks, and slot, length and gold preservation are in `social_gate2266.py`, `plan2277.py` and `register2278.py`. The first rehearsal failed before registration because the reduced original row schema omitted source. `fix2285.py` reads that field from the pinned snapshot and verifies UID identity. The corrected installation replayed 52 replacements and 10 retained originals, leaving 1,892 slots. These replacements require a later full screen. The 61 MMLU assignments and the 52 SocialIQA replacements were not in round 77.

Rewrites use only the remaining unused source indices. Half-open intervals are 6000–6064 in wave 2275, 6064–6192 in wave 2276, 6192–16192 in wave 2279 and 16192–23916 in wave 2283. The pilots passed 15/64 and 18/128 dual blind and editorial checks. Both teachers continue to judge all revisions. The last wave uses 31B as author following its higher early yield. `audit2284.py` replays generation receipts. `semantic2287.py` screens a frozen prefix of the live streams against both semantic banks, the 52 pending replacements and other revisions. Do not equate this shortlist with registered slots.

The previously screened 61 MMLU assignments were all present with empty initial flags in the round 78 screen. Final validation remains separate. Wave 2287 screened 118 distinct rewrites that had passed both solves and copy edits. Its 0.84 bank cutoff and 0.80 internal cutoff left 113 assignment candidates. These include repeated situations with different names or objects, such as a laptop being slammed shut, a tower being knocked over, an exacting person and a trait of meticulousness. `list2288.py` prints the correct answer and the two alternatives for manual review. `pick2289.py` carries only the 55 shortlisted indices into the independent lexical search against the following round. Use source-line IDs for this search and shortlist indices for editorial decisions.

Gate 2291 excluded shortlist indices 53 and 89 after lexical review for the job search and nursing school reference scenarios. It registered 53 frozen receipts against previously withheld slots only. Its 0.50 lexical ceiling is specific to these short English SocialIQA stems, with separate manual review of all nearest hits. The MMLU 0.25 check is unchanged. `combined2293.py` replayed both replacement projections in order over the pinned 1,954 original rows and verified distinct assignments for 115 candidate UIDs (10 retained, 52 source replacements, 53 authored revisions). There are 1,839 remaining SocialIQA vacancies. The round 77 manifest still included the 1,944 withheld originals and no replacements. Use the adjusted counts. For subsequent rounds check `combined2293.log` and `replay2246.log`. Future batches should exclude all prior reviewed UIDs in `review2287.json` and previously filled slots in `combined2293.json`, including pending replacements, before matching.

### Additional SocialIQA and management review (2026-12-19)

Waves 2294 and 2306 froze 121 and 144 additional rewrites. The similarity searches in `semantic2295.py` and `semantic2307.py` used snapshot `7b8c5d56dd8e`, prior reserved replacements, and within-batch comparisons. Of 265 candidates, 264 received a compatible slot. Editorial review narrowed these to 55 and 65 registered replacements, respectively. Exclusions included multiple plausible motives, repeated stock scenarios and a game controller incident matching C Winogrande. Preserve both the reviewed batches and the selections. Future batches should exclude all attempted UIDs from `batch2294.json` and `batch2306.json` in addition to earlier exclusions. Include the accepted vectors and assigned slots from gates 2298 and 2310 when checking pending replacements.

`combined2311.py` replayed 235 distinct SocialIQA candidates across 1,954 slots (10 retained, 52 source replacements, 173 revisions), leaving 1,719 unfilled before final screening. The first log entry still reflects round 77 with 1,944 withheld originals. Pending candidates are excluded from published coverage until the refreshed screen and confidence manifest agree.

For management, nine of twelve wave 2301 drafts matched available profiles and passed both models. Two exceeded the lexical ceiling and a third tested the same succession planning concept as a held-out question. Gate 2305 registered six after independent solution checks and nearest-neighbor review. The MMLU assignments and the 120 SocialIQA revisions postdate the round 78 screen.

### Additional review waves (2026-12-19)

Use `social_wave2312.py N` to prepare a fresh numbered SocialIQA wave after registering the preceding one. Run the generated cycle, inspect all prompts and matches, write the selected zero-based indices to the keep file, check `hits2312.py N`, then install and replay. The scripts derive reserved slots and prior vectors from the registered gates. Waves 2313 and 2325 reviewed 89 and 76 items. Gates 2317 and 2329 installed 30 each. The lunch and watch scenario matched an existing question despite a semantic score below 0.84. Keep checking lexical and scenario matches. `combined2330.py` replayed 295 distinct candidates, leaving 1,659 SocialIQA slots open before refreshed validation.

MMLU-Pro wave 2319 replayed 3,105 records from the main author stream and screened 71 fresh candidates. Nine reached blind review. Gate 2321 recorded two preexisting rows on rhetorical pacing and olfactory neuron regeneration. `verify2324.py` found both at the expected slots (2119 and 1736) without flags in snapshot 7b8c5d56dd8e and the live screen. The bicycle risk compensation question duplicated a tested idea and was excluded. Count the two only once a confidence manifest includes their UIDs.

### Round 78 follow-up (2026-12-19)

SocialIQA waves 2331 and 2342 reviewed 62 and 80 candidates. Gates 2335 and 2346 installed 26 and 32. The `combined2347.py` replay verified 353 distinct candidates over the original slot map with 1,601 vacancies. These replacements still await the next full screen. For MMLU economics, nine of ten wave 2337 questions matched profiles, six passed both models and two passed lexical screening. The existing timber quota calculation disclosed the answer to the rice quota question, so only line 4580 on voluntary export restraints was registered in gate 2341. Check for answer disclosure even when the new question tests a different skill. Coverage rounds 80–82 are queued in `coverage2348.sh` behind round 79 using the shared coverage lock.

Wave 2349 registered 13 of 39 SocialIQA candidates. The cumulative replay in `combined2354.log` confirms 366 distinct candidates and 1,588 remaining slots. The round 78 manifest check in `check2355.py` compares its adjusted UIDs with the adjusted round 77 snapshot. This check is specific to the pre-replacement inventory. Later snapshots must account for the original UIDs that were actually replaced.

Round 78 snapshot `7b8c5d56dd8e` verified **449,688 of 500,354** provisional rows (89.87%, 50,666 remaining). `check2355.log` confirms that the exclusion replay removed zero further rows. The adjusted UID comparison with round 77 added 61 standard MMLU and two MMLU-Pro rows without losses. Only the ten retained SocialIQA originals were in this snapshot. Wave 2356 added 15 registrations from 41 candidates. The cumulative replay in `combined2361.log` verified 381 distinct SocialIQA candidates with 1,573 slots still unfilled. The 371 replacements are pending a refreshed screen and confidence manifest.

### Targeted MMLU pilot and rewrites (2026-12-19)

SocialIQA wave 2362 registered 18 of 46 candidates. `combined2367.log` replayed 399 distinct candidates before the round 79 refresh. Wave 2384 has 202 candidates and 198 provisional assignments before lexical and editorial checks.

`draft2368.py` selected 114 topics across seven subjects using the snapshot 7b8c5d56dd8e choice index. Six passed the initial workflow and all six passed the further dual checks in `quant2369-votes.data`. These counts do not establish uniqueness or correctness. Exclude 7137 for the ambiguous confidence versus lift question, 10526 for a unit error in the justification and a slot collision with wave 2372, and 3585 for weak distractors. Keep the remaining items pending independent editorial and overlap review. Do not feed draft receipts directly into the manifest.

Assistant rewrites of rejected concepts passed dual checks on 10/12 in wave 2372 and 15/16 in wave 2378. The workflows and selected topics differ, so this is not a controlled estimate of author performance. Reviews of the pinned round 78 snapshot in `preview2377.log` and `preview2383.log` narrowed these to 6 and 8 candidates. Examples excluded include the edge city definition already present in A+B and a sofa purchase closely matching C. The queued `finish2390.py` requires the full live comparisons to finish and excludes changed lexical neighbors, new topic hits and scores at or above 0.25 before calling the gate installers. Inspect `finish2390.log` before counting any registrations. Only stable manifests establish provisional coverage.

### Round 79 initial screening (2026-12-19)

The screen finished at 01:17:36 CET with 475,530 materialized candidates, 462,864 lexically clear. All 399 SocialIQA UIDs in `combined2367.json` were present without flags. This precedes semantic and confidence verification. Wave 2384 retained 46 of 202 drafts after matching 198 and inspecting scenarios, lexical hits and prior reserved vectors. `prior2393.py` checked the nearest reserved scores for the shortlist against all 389 previously registered replacements. `combined2389.log` confirms 445 distinct SocialIQA candidates, leaving 1,509 vacancies before refreshed validation.

For targeted MMLU rewrites, gates 2376 and 2382 installed 11. The fresh comparisons held back three for new topic or nearest-neighbor hits. After inspection the new matches concerned unrelated questions, including test scores in school selection and word usage. Gates 2395 and 2396 registered the remaining three. `replay2403.py` independently verified 14 distinct free slots with the expected profiles. These 14 and the 46 new SocialIQA replacements postdate the round 79 screen. None of the six initial pilot drafts from wave 2368 were registered. In addition to the prior holds, 3641 exceeded the lexical limit, 13498 gave insufficient context for delayed gratification and 7093 had weak distractors.

### Additional review after the round 79 screen (2026-12-19)

Gate 2401 retained 36 of the 152 SocialIQA rewrites in wave 2397. The cumulative replay in `combined2402.log` confirms 481 distinct candidates, leaving 1,473 gaps before validation. Marketing, public relations and statistics waves 2405, 2410 and 2415 placed 14, 8 and 10 drafts. The dual checks passed 13, 8 and 9 respectively. Gates 2409, 2414 and 2419 registered 11, 6 and 5 after further review. `replay2422.json` contains 22 verified free-slot assignments. Hold out the unused-appointment example because A+B already asks about unused transport capacity, the persuasion example because A+B already covers inoculation by refutation, and the regression slope example because A+B already tests influence by deletion. All 58 registrations postdate the round 79 screen.

`pin2421.py` verified 35 additional non-synthetic NuminaMath source rows from earlier parsing failures, excluding previous recovery waves and the quarantine list. There were 23 counting and probability, six geometry, four number theory and two precalculus candidates. `recover2421.py` runs both teachers on each. Require manual verification of the problem and both solutions, slot fit and overlap before any registration.

### Further SocialIQA and math review (2026-12-19)

Waves 2423, 2430 and 2445 registered 36, 26 and 16 SocialIQA replacements after checking prior reserved vectors, lexical and semantic neighbors, wording and answer ambiguity. The cumulative replay in `combined2450.log` confirms 559 distinct candidates with 1,395 gaps. Round 79 predates these three waves.

In the 35-row math recovery, hold back UID suffix 9ba5254264 despite agreement on the final answer because the binary addition in one solution is wrong. Also withhold b07c2e468e because the last odd term for n = 45 is 2,069, whereas a solution gives 2,061. Gate 2438 checks the two heavier three-weight subsets by exhaustive enumeration. The comparison covered 655,950 stems. The separate proof test rejects changed answers and ignores absent or flagged candidates.

Wave 2458 added 18 more SocialIQA candidates. Replay 2463 confirms 577 distinct candidates with 1,377 gaps. Math gates 2453, 2455, 2457 and 2466 registered five more for six total including gate 2438. Their proof tests covered missing, clear, flagged and altered records. Exclude the binomial minimum-exponent problem 3e1e2632e2 because a nearby item already uses the same exponents with the requested minimum supplied. A separate topic search found that match outside the lexical top three. Also exclude 5f0d6a816d because the premise incorrectly claims exactly one arrangement. Only a later stable snapshot can establish provisional coverage for these additions.

### Round 79 verified (2026-12-19)

Snapshot `4743773a726d` verified 450,083 provisional rows (89.95%), with 50,271 remaining. `track2420.log` confirms 396 additions (389 SocialIQA and seven MMLU) and one removal. All 399 expected SocialIQA rows passed. Wave 2467 brings the subsequent registered pool to 592, including 193 awaiting a later snapshot.

The lost MMLU-Pro row 5205 has within-C similarity 0.972645 to row 3117. Both ask which property guarantees that every Cauchy sequence converges in a metric space. Completeness, compactness and finiteness are all sufficient among the provided choices. Both are already outside the verified manifest. `hold2476.py` pins both UIDs for explicit exclusion even if the other disappears. Also withhold math UID suffix 56a48863e7 because `compare2474.log` finds the complementary-angle version in C.

### Additional recovery and independent checks (2026-12-19)

The 35-question NuminaMath pass is complete. Gate 2478 adds the magazine inclusion-exclusion and concert attendance problems to the six preceding registrations. `register2478.log` confirms replay tests for missing, clear, flagged and altered rows. The minimum concert crowd is 300 before the bus, since the initial count must be divisible by 12 and the arrival of 50 preserves divisibility by 25. This gives 154 adults after arrival with 29 on the bus. The two registrations are later than the round 80 launch.

SocialIQA wave 2279 finished 10,000 attempts. Pilot 2497 used 160 original source situations from that wave whose first drafts failed editorial review. The first drafts remain withheld. The fresh drafts passed both blind solves and both editorial checks in 25 cases. Pilot 2502 uses a separate 192 situations from failed solves and targets motives. `audit2503.py` checks the hashes of the original rejected receipts and the source mapping before reconstructing fresh candidates. These pilots do not cover the same input population, so their rates cannot establish a causal advantage.

HumanEval+ drafts 2500 received no dual editorial approvals. In `diagnose2501.log`, both independent solutions to each of the four tasks passed 128–132 distinct tests with strict output representations, input preservation and displayed examples. Neither test success nor the rejection of two faulty implementations per task overrides the editorial requirement. Revision 2505 clarifies boundaries and adds three examples per item. `demo2506.py` independently checks the twelve displayed outputs and membership in the test bank.

### Reviewer controls and source retries (2026-12-19)

All four revised HumanEval+ drafts 2505 failed dual approval despite the twelve verified examples. Keep them out. In `calibrate2507.py` the controls were all 14 provisional HumanEval and HumanEval+ items in the coding bank for round 79. Each was paired with a deliberately incorrect third test assertion in memory, isolated from Set C. `validate2507.log` confirms all 14 reference solutions passed their original samples and failed the corrupted samples. Both Gemma models rejected all 14 altered samples in each format. With the same review instructions, dual approval for intact samples was 11/14 for a positional list and 12/14 for named fields. Use named fields for future drafts. This small, previously selected sample cannot establish general reviewer accuracy.

Pilot 2502 passed 37/192 dual solves and editorial checks. The completed 2279 generation yielded 1,295 passes in 10,000 attempts. Follow-ups 2508 and 2509 revisit 3,200 failed solves and 4,800 failed editorial checks from that generation, with 8,352 unique original indices including the two pilots. `audit2510.py` verifies the original failed receipt and both new solves and editorial votes. The candidates must still pass the normal manual and overlap reviews before registration.

### Round 80 initial screen (2026-12-19)

The screen finished at 01:45:34 CET with 475,689 candidates and 462,953 lexically clear. All 592 expected SocialIQA rows and the first six math recoveries were present without flags. Both ambiguous metric-space questions were explicitly flagged. `track2513.py` compares the next stable manifest with round 79 and checks the 598 assignments.

Wave 2485 subsequently retained 22 of 106 drafts, reaching 614 distinct registered SocialIQA rows with 1,340 open slots in `combined2490.log`. MMLU waves 2479 and 2492 placed ten accounting and twelve marketing questions, with four and twelve passing both teachers respectively. Gates 2483 and 2496 registered one and nine after overlap review. `replay2514.json` confirms ten independent assignments. Withhold the constrained machine-hour example because C already asks almost the same contribution comparison in MMLU-Pro, even though its lexical score was only 0.179.

### Round 80 follow-up reviews (2026-12-19)

SocialIQA wave 2515 screened 436 drafts, including the first candidates from the retry pilots. Of 421 assignments, gate 2519 retained 69 after lexical, context, semantic and manual review. `combined2520.log` confirms 683 registered SocialIQA candidates and 1,271 vacancies. Wave 2531 is checking another 212 drafts. Marketing wave 2522 placed 12 items, 11 cleared both teachers and nine were registered. `replay2529.json` confirms 19 distinct assignments across gates 2483, 2496 and 2526.

WinoGrande revisions use the original disjoint English training parents in `wino408.json`. The two teachers solved opposite answer orders and reviewed the translations. Two of 14 Danish and six of 20 Swedish drafts passed. `verify2527.py` and `verify2528.py` checked production suffixes, answer keys, group identity, previous coverage and language holds. `verify2530.log` confirms projection onto the eight intended source rows and no premature credit on the preceding screen. These registrations postdate round 80 screening. Germanic language agreement and option inflection still require case-by-case review.

### German, Dutch and Spanish repairs (2026-12-19)

German gate 2537 retained five of 17 WinoGrande revisions and Dutch gate 2539 retained four of 14. `verify2546.log` confirms their projections. Spanish batch 2548 stopped at the overlap guard. The diagnostic excluded parents 12297 and 28175 before the 23-row batch 2549 went to the teachers. Seven passed both blind solves and both editorial checks. The final gate holds parent 15510 for awkward wording, leaving six. `verify2550.log` confirms projection. The three batches add 15 pending repairs.

SocialIQA waves 2531 and 2540 assigned 208 of 212 and 76 of 77 respectively. Manual selection retained 35 and 14. In wave 2531 the surprise behind a door at index 6 closely matched an earlier replacement despite surviving the initial filters. `combined2545.log` confirms 732 registered candidates and 1,222 open slots. These changes postdate round 80 screening.

### Additional language coverage (2026-12-19)

Gate 2557 registered seven Portuguese and one Italian WinoGrande revision from 23 drafts. Six of 25 Catalan drafts passed both teachers in wave 2560. Hold parent 36194 for idiom and 24885 for punctuation. Four remain. For Icelandic, three of 16 passed in wave 2569. Projection logs 2559, 2567 and 2570 verify all 15 placements. All use their original production suffix and option heading, including the Spanish heading in the Catalan template.

SocialIQA waves 2551 and 2561 registered 17 and 16 of 76 and 87 drafts. `combined2566.log` confirms 765 registered candidates with 1,189 vacancies. When a similarity query has no neighbors above 0.69, `closest2558.py` explicitly reports the empty side before calling PyArrow, avoiding a null-typed filter on a string column.

### Round 80 and retrospective changes (2026-12-19)

Snapshot `576976cf4740` reached 450,319 provisional slots of 500,354 (90.00%). `track2513.log` confirms all 598 tracked placements and 236 gains over round 79 with no losses (193 SocialIQA, 36 standard MMLU, six MATH and one MMLU-Pro). Comparing provisional parquet UID sets with `cafb99331b5a` at 19:55 CET on December 18 shows 2,146 additions and 2,058 removals through 02:01 CET, net +88. SocialIQA accounted for 1,944 removals. This comparison includes the retrospective exclusions and measures slot membership, so replacements under the same UID do not count as additions.

### Continued review after round 80 (2026-12-19)

Wave 2571 registered 11 of 66 SocialIQA drafts. The replay in `combined2576.log` confirms 776 registrations with 1,178 slots still open. Polish WinoGrande gate 2585 retained only parent 21798 of ten repairs after independent solves and editorial checks. `verify2586.log` confirms placement. These registrations occurred after the start of the round 81 screen, so verify their inclusion separately. The round 81 watcher `track2587.py` checks the earlier 765 SocialIQA placements and eight math placements.

### Finnish and Greek repairs (2026-12-19)

Finnish WinoGrande gate 2588 registered parents 38965, 22639, 14335 and 39553 from 13 drafts. Greek gate 2595 registered parent 29675 from 11 drafts. Both teacher checks and the placement replays in `verify2589.log` and `verify2596.log` passed for these five rows. Both gates are present in screening and confidence accounting. Check the next fresh screen for actual gains.

For statistics wave 2590, exclude line 5643 even if teachers accept it. Its correct pooled mean coincides with the unweighted average of the two supplied means, so an incorrect method would earn credit. The eight option keys were checked in `solutions2592.py`.

### Romanian and Ukrainian repairs (2026-12-19)

Romanian WinoGrande gate 2600 retained parents 7253, 30822, 13476 and 29438 from ten drafts. Ukrainian gate 2603 retained parent 38690 from eight. Placement replays `verify2601.log` and `verify2604.log` checked their language, source rows and open positions before integration. The round 81 screen began before either gate was installed.

### Statistics and SocialIQA replay (2026-12-19)

Gate 2594 registered three statistics questions from eight drafts. Lines 5554, 5566 and 5580 test repeated observations, time-weighted sampling and sampling without replacement. Both teachers accepted them and the topic and nearest-neighbor checks found distinct questions. `replay2605.log` confirms all three placements. Gate 2582 registered 26 of 131 SocialIQA drafts. `combined2583.log` verified 802 distinct placements with 1,152 vacancies. Wave 2606 froze another 310 drafts for review. These registration totals do not replace the stable coverage reports.

### Matching short questions to open slots (2026-12-19)

Only one of nine public relations drafts fit in wave 2620. Use `free2626.py` and `profiles2632.py` to inspect unreserved length profiles. Shortening the eight unplaced drafts in wave 2627 yielded eight dual approvals and seven lexical passes. Both psychology subjects favored about 20 question words and ten total option words.

SocialIQA wave 2606 registered 37 of 310 drafts. `combined2611.log` confirms 839 placements and 1,115 vacancies. Wave 2644 froze 244 drafts.

The combined placement replay `replay2643.json` confirms 16 distinct MMLU slots across gates 2624, 2631, 2637 and 2642. Eight are public relations, five psychology and three macroeconomics. These and the 37 SocialIQA registrations postdate the round 81 screen and await coverage verification.
