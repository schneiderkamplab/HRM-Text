---
type: Plan
title: Mimir BenchMax C placement review
description: Verification of new Set C placements after round 80 and remaining coverage gaps.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-19
confidence: high
---

# Mimir BenchMax C placement review

This continues the [multilingual review](mimir-benchmax-c-multilingual.md) under the [Set C plan](mimir-benchmax-c.md). Paths below are relative to `logs/analysis/mimir-benchmax-a-v1/set-c/`.

## Coverage accounting on 2026-12-19

Round 80 is the baseline with 450,319 provisional slots of 500,354. Compare stable manifests by UID and record both gains and losses. A successful placement replay checks assignments before a full screen. Only count these toward coverage once the stable manifest includes them. Concurrent registration can miss the current screen even when the screen finishes after the registration.

## SocialIQA follow-up on 2026-12-19

Waves 2644 and 2651 registered 26 of 244 and 11 of 80 drafts respectively. `combined2656.log` confirms 876 placements with 1,078 remaining vacancies. These registrations occurred after the start of round 81. Use `prep_review2658.py N` after creating a fresh wave with `social_wave2511.py N` to prepare the review scripts and include each previously registered batch in the similarity comparison. The semantic and lexical outputs must be complete before ranking. Examine held and internal neighbors, especially repeated situations disguised by character name changes.

## Hungarian WinoGrande

Gate 2659 retained two of 13 rewrites. Parent 39191 compares the speeds of two devices and parent 40332 compares familiarity with wreath making. In both, either choice fits the article and case required by the sentence. Both teachers agreed and `verify2660.log` confirms placement. The screen and confidence scripts include the new gate.

## Round 82 placement check

Wave 2661 retained eight of 49 SocialIQA drafts. Hold draft 41 because an existing prank uses the same action and setting. `combined2666.log` confirms 884 distinct placements with 1,070 vacancies. The watcher `track2675.py` compares the next stable snapshot after `8de91fd3710d` against these 884 placements and 19 MMLU assignments from `replay2605.json` and `replay2643.json`, checking file, row, answer and membership separately.

Wave 2668 registered five of 32 drafts, bringing the replay in `combined2673.log` to 889 placements with 1,065 vacancies. These five postdate the watcher input. The CPU verification loop `coverage2676.sh` queues rounds 83–85 behind the existing round 80–82 loop using the same exclusive `coverage54.lock`.

## Social inference retry pilot

Wave 2677 registered eight of 71 drafts. `combined2682.log` confirms 897 distinct placements and 1,057 vacancies. Pilot 2684 pins 512 earlier editorial rejections from `rewrite2283.data` by source index, UID and line digest. New generations request interpersonal cues, a wider range of names and distractors that would work if one detail changed. `audit2685.py` verifies the original rejection and checks each replacement against its source, parsed answer, both blind solves and two editorial decisions. Use `social_wave2686.py` for waves from 2687 onward so the new source is covered by the registration receipt. Recheck repeated situations manually even after both teachers pass an item.

Wave 2687 selected seven of 68 drafts. Two of the four pilot 2684 drafts that reached this wave passed the final review. Exclude draft 22, which repeats the ignored-speaker phone scenario from wave 2677. Draft 61 has two plausible responses to eye strain. `combined2692.log` confirms 904 placements and 1,050 vacancies. The first four pilot drafts are too small a sample to project yield.

## Round 81 on 2026-12-19

Stable snapshot `8de91fd3710d` verified 450,550 provisional slots of 500,354 (90.05%), leaving 49,804. Relative to round 80, 232 UIDs entered and one left. The gains were 173 SocialIQA, 38 WinoGrande across nine languages, 19 standard MMLU and two MATH. All 773 placements tracked by `track2587.py` were present and no excluded SocialIQA UID returned.

The loss was MMLU-Pro row 4936. Its closest internal cosine rose from 0.7085 to 0.9900 after row 4788 appeared. Both ask about the bulk field inside a superconducting sphere with the same setup and different notation. Both remain held by the 0.90 internal threshold. The held-out similarity for 4936 remained 0.6327. Avoid restoring either question without specifying the field regime.

Wave 2694 registered six of 50 drafts after the round 81 screen. `combined2699.log` confirms 910 placements and 1,044 vacancies. Of the 910, the round 81 manifest includes 765.

## Matched author comparison and accounting review

Pilot 2709 compares the two Gemma authors on 600 distinct earlier editorial rejections. `pilot2709.py` excludes pilot 2684 sources and pairs assignments by intended question type, original reviewer decisions and answer position. Random assignment within pairs gives each author 300 items. The prompt, two blind solves, two editorial checks and final screening rules are shared. `audit2710.py` verifies source digests and balanced assignments. Use `social_wave2711.py` starting with 2722. `compare2718.py` accepts the latest combined replay number and distinguishes teacher passes from completed final reviews and registrations. Compare final yields only after both arms and all reviews finish.

Wave 2701 has an editorial shortlist pending refreshed lexical checks in `finish2712.sh`. Hold 14 and 69 for similar earlier situations, 64 for weak distractors. `next2721.sh` starts the next wave only after the combined replay.

For accounting wave 2713, `solutions2715.py` verified all seven option keys by independent arithmetic. Exclude 10550 because the residual income setup repeats an existing question with changed quantities. Only 10465 and 10520 passed both teachers. `finish2720.py` also requires the updated topic matches to be a subset of those manually inspected in `early2719.log`, the lexical gate and a semantic match below 0.75. Confirm the replay before counting additions.

## Placement results after the round 81 manifest

The refreshed lexical screen retained nine SocialIQA candidates from wave 2701. `combined2706.log` confirms 919 distinct placements and 1,035 vacancies. Pilot 2684 finished with 75 dual passes in 512 attempts. Six of 29 drafts reviewed through wave 2701 registered, with remaining candidates still subject to the same checks. Accounting line 10465 passed the refreshed comparison and `replay2720.json` confirms the placement. Line 10520 had a lexical score of 0.286, above the 0.25 cutoff.

Bulgarian gate 2729 registered parents 5534 and 37168 out of 13 drafts. Slovak wave 2731 produced no passes. Both solvers agreed on nine items, but all nine then failed the second editorial check. Revising the wording and retaining original names in wave 2733 yielded one dual pass, parent 39497. Both male names fit the same Slovak subject position. The changes were simultaneous, so the improvement cannot be attributed to names alone. Placement proofs are `verify2730.log` and `verify2734.log`.

## Author comparison results on 2026-12-19

`results2751.py` replayed all 600 assignments with `audit2710.py` and verified all 84 dual teacher approvals. The 31B author had 286 drafts reach solving, 202 correct on both blind solves and 56 accepted by both editors. The 26B-A4B author had 293 reach solving, 170 correct on both solves and 28 accepted by both editors. Per assignment these are 18.67% and 9.33% teacher approval respectively. Final placement yield remains a separate measure. Preserve both editors. The 26B-A4B reviewer alone rejected 77 of the 31B author’s drafts after both solves, while the 31B reviewer alone rejected three.

`scale2740.py` sampled 3,000 more editorial rejections from wave 2283 without reusing any index from 2684 or 2709. The 31B author uses the same generation prompt as 2684. Use `audit2741.py` for receipt replay and `social_wave2742.py` for waves starting at 2744. The first two approved items passed replay. `next2743.sh` waits for the combined 2727 replay before freezing wave 2744.

Wave 2722 had 340 drafts, 325 assigned and 116 shortlisted against the round 81 snapshot. The final gate in `finish2739.sh` intersects 31 manually selected rows with the refreshed shortlist and excludes close lexical matches. English WinoGrande wave 2738 retained zero of five. Both models solved all five, but the second reviewer rejected every draft. No English gate was installed.

## Danish idiom wave 2752

The 47 original glosses yielded nine distinct candidates after phrase exclusion. Eight had at least four document IDs across at least two of six Danish corpora. The pinned evidence replay in `idiom2752_score.py` verified document positions and retained three candidates below 0.8999 cosine. Only “komme op på hesten igen” passed both reviewers with independent explanations matching the gloss. `apply2754.py` registered slot 781 after checking that its former candidate was flagged for authenticity and no approved slot was displaced. Replaying `idiom_gate.direct()` verified 149 entries, up from 148. “Tage gas på” produced conflicting blind senses. “Slå på tråden” received only one affirmative editorial vote. Keep both out.

## Round 82 screen

The screen completed at 02:39:28 CET on December 19 with 475,929 candidates and 463,095 lexically clear. It contained 910 of the then registered 919 SocialIQA UIDs, each matching file, row and answer with empty flags. All 19 MMLU assignments in replays 2605 and 2643 were present. The nine later SocialIQA placements, accounting line 10465 and new idiom 781 need a later screen. `track2757.py` extends the earlier watcher to those 910 SocialIQA rows and the 19 MMLU rows. These screen checks are preliminary until the stable manifest is available.

## Six-hour coverage reconciliation on December 19

Comparing stable provisional UIDs via `report179.complete()` and `read()` from December 18 at 20:40 CET (`503299e179e0`) through December 19 at 02:25 (`8de91fd3710d`) found 2,162 newly covered slots and 2,015 losses, including 1,944 SocialIQA losses. Net coverage grew by 147 slots. Endpoint differences exclude intermediate churn. Separately, gate 2726 added 24 SocialIQA assignments from wave 2722. Replay `combined2727.log` confirmed 943 distinct assignments with 1,011 unfilled. Only 765 were present in the 02:25 manifest.

## Croatian and Slovene WinoGrande repairs

Waves 2769 and 2772 used pinned English training parents, keeping option order and testing both completions for grammatical agreement. Three of 11 Croatian drafts passed (4403, 36806, 35101) and three of eight Slovene drafts passed (3468, 8552, 33780). Verification scripts 2770 and 2773 checked projection onto the original source rows. Both integrations are registered for screening and confidence checks. These six still need the full overlap scan.

## Matched SocialIQA author results and MMLU wave 2774

Wave 2744 reviewed 246 drafts and registered 16 through gate 2748. Replay `combined2749.log` confirms 959 assignments and 995 vacancies. The matched 2709 trial is now fully reviewed. On 300 attempts per author the 31B produced 56 dual passes and six placements, while 26B-A4B produced 28 dual passes and five placements. See `compare2718.py 2749` and `audit2761.log`. The higher initial pass rate has not translated into convincing evidence of a higher final yield. The earlier 2684 trial registered nine of 512 attempts after reviewing all 75 dual passes. Measure placements separately from dual passes for wave 2740 as well.

All eight public relations questions in wave 2774 passed both teachers and the answer replay in `solutions2776.py`. Three failed the strict lexical maximum below 0.25. Gate 2778 registered lines 13060, 13101, 13112, 13116 and 13147. Replay 2779 confirmed five distinct reserved slots with matching profiles and no collision in the round 82 screen. Both new waves await a later stable manifest.

## Wave 2780

The next 172 SocialIQA drafts yielded 15 registrations. Replay 2785 confirms 974 distinct placements and 980 vacancies. The accounting replay 2720 also confirms line 10465. Watcher 2787 checks identity for those 974 SocialIQA placements and 25 standard MMLU assignments against a subsequent manifest containing all their UIDs. It reports separately how many clear that manifest's approval checks.

## Psychology and multilingual follow-up

For wave 2788 all eight psychology questions passed both teachers. Exclude 12540 because the selection exercises cue a held assessment-center item, 12983 because its lexical score was 0.259 and 12811 because its internal semantic neighbor exceeded 0.75. Gate 2792 and replay 2793 verified five placements on distinct free lines. Wave 2794 recovered six of 54 SocialIQA drafts. Replay 2799 verified 980 assignments with 974 vacancies.

Replays 2803 and 2805 verified four Lithuanian repairs from ten drafts (5699, 21102, 18916, 9154) and one Albanian repair from eight (25118). Both gates are registered for future screens. In the Serbian track, the production example uses Latin script but the Lingua comparison of Serbian, Croatian and Slovene assigned the Latin Serbian draft for 20167 to Croatian. Do not silently switch production script or assume that a Croatian label validates Serbian.

## Decision psychology wave 2813

The six drafts passed the option replay and both reviewers. Slot 13015 on the illusion of control failed the lexical cutoff at 0.259. Gate 2817 and replay 2818 confirmed five free placements. The lottery item retained at 12507 asks about ambiguity aversion, whereas the nearby held GSM8K item asks for a probability calculation. Watcher 2819 checks file, line, answer and stable membership for 980 SocialIQA, 35 MMLU and 11 WinoGrande assignments. The next SocialIQA batch 2806 is queued for 260 dual passes in 2740 or the end of that author process. It stops after ranking for manual inspection.

## Round 82 verified

Stable manifest `f7fa875c2344` reached 450,727 of 500,354 slots (90.08%) with 49,627 outstanding. Relative to round 81, 177 UIDs entered and none left. The gains were 145 SocialIQA, 19 standard MMLU and 13 WinoGrande (four each Romanian and Finnish, two Hungarian, one each Greek, Ukrainian and Polish). Watchers 2757 and 2819 independently confirmed all 929 tracked assignments in the snapshot. Another 97 in watcher 2819 were absent at screen time. The partition has 9,407 pending proof, 2,266 near internal, 695 near held, 10,216 flagged, 2,618 placeholders and 24,425 missing.

Wave 2820 had no eligible statistics placements. Seven of eight drafts fit available profiles. Only residual units and paired precision passed both reviewers, and their maximum lexical similarities of 0.327 and 0.307 exceeded the strict cutoff.

## Learning psychology wave 2826

Gate 2830 registered lines 12776, 12792 and 12941. Replay 2831 confirmed three unique free placements. Although all five drafts passed both teachers and the lexical checks, hold 12560 for proximity to a held pigeon generalization question and a Set C reinforcement schedule question. Hold 12682 because its suppression ratio wording risks cueing the other new item.

## SocialIQA wave 2806

The 98 new drafts from 2740 yielded 12 assignments. Replay 2811 confirms 992 distinct placements with 962 vacancies. Round 82 contains 910 of these and all 910 cleared verification. Exclude draft 81 because a prior question already uses Sarah and directions to a theater. The next wave 2832 is queued after 360 dual passes or completion of generation 2740.

## MMLU-Pro wave 2840

The December 19 replay covered 3,315 primary author records. After excluding 2,823 previously reviewed UIDs, the wave brought 191 fresh drafts to review. Of these, 134 passed both editors and 22 of those had slot or stem conflicts. The comparison against immutable round 82 in `early2843.log` left 26 of the remaining 112 at lexical similarity at most 0.25.

The preliminary semantic search `neighbors2845.py` excluded overlength prompts 4245 and 6170 from consideration. In `theme2844.log`, the unfinished-story question cues the Zeigarnik effect in held public relations line 3162. Hold that draft, the repeated diminishing marginal utility and bridge topics, and the kinetic isotope item with neighboring Set C questions. `choices2847.json` records independent answers before key comparison. Four candidates (3484, 5548, 5924, 6335) advance to `finish2848.sh`. This requires the new lexical comparison, matching earlier drafts, two semantic scores below 0.75, no fresh topic match, and exact clean projection in both snapshots. No new approvals counted yet.

## Round 83 screen and Faroese repairs

The round 83 screen finished at 03:04:18 CET with 476,043 candidates and 463,165 lexically clear. `screen2856-clean.log` confirms all 1,041 tracked SocialIQA, MMLU and WinoGrande UIDs with matching source, line and answer and no flags. Watcher 2856 checks the later stable manifest.

Faroese wave 2851 failed Divvun on baseball and mango terms. Wave 2853 used “grunnbólt” and passed spelling on all ten baseball drafts. Nine received both editorial votes. The independent check in `gate2855.py` multiplied monthly chore counts by off-season months and pay per chore to recover seasonal costs. Gate 2855 replayed all nine placements and registered them under one shared source family. Watcher 2855 checks parent approval. Party-cost drafts 2853 and 2854 failed on “propan” and “propangas” respectively. Forest drafts 2857 failed on “veslur”. Both empty batches tripped the nonempty bank assertion before review, with no assignments.

## MMLU-Pro decisions after the round 83 comparison

The refreshed lexical screen left 25 candidates. `finish2848.log` confirms gate 2842 registered lines 3484, 5548 and 5924. The additional topic search held 6335 because “floor effect” appeared in a new public relations question. Direct inspection showed a distractor in the vaccination campaign item at 13116, unrelated to the psychometric ceiling and floor interpretation required by 6335. `finish2858.py` asserts that this exact UID and prompt are the only new match and verifies the psychology prompt against both snapshots. `chain2858.log` confirms gate 2858 installed that single row. All four await confidence verification.

SocialIQA wave 2832 registered 14 of 95 drafts. Replay 2837 confirmed 1,006 placements and 948 vacancies. Wave 2860 waits for 460 dual passes or completion of author 2740.

## Additional symbolic families and SocialIQA retries

Faroese wave 2868 tested 25 drafts from five families. The six poultry drafts failed spelling on “kalkunir”. Wave 2869 corrected the plural to “kalkunar” and all six passed spelling. Both editors accepted five. `gate2870.py` independently subtracted a week of losses species by species and checked nonnegative counts and exact totals. Registration 2870 verified five placements. Hold the earlier yarn and lawn items from 2868 for wording. The rewritten lawn item 1293 in 2871 was evaluated separately. For wave 2871, five of 13 spelling passes received both votes. Exclude 1906 for awkward repeated possessive phrasing. Gate 2875 checks 1293, 848, 1024 and 1728 independently.

`scale2872.py` pinned the 545 remaining eligible editorial rejections from SocialIQA 2283 disjoint from cohorts 2684, 2709 and 2740. Use `audit2873.py` and `social_wave2874.py` for batches containing these retries. Keep wave 2860 on the earlier audit path as already queued.

## Round 83 overlap replay

`semantic2881.py` checked all 1,041 tracked UIDs in snapshot `29bc94a86b91` against exact.csv and both cosine scores in neighbors.csv. None had lexical flags, exact matches or a cosine at or above 0.9. This precedes the stable confidence manifest. `audit2880.py` verified the 545 unique source pins and replayed the first 33 dual passes of retry 2872.

For family 13, wave 2877 used “frískosti úr róma” and cleared Divvun on ten translations. Both editors accepted only 364. Explicitly clarifying the total cheddar cost in the remaining nine drafts in 2878 did not recover any further approvals. The independent computation in gate 2879 checks the total as cheddar price plus half that amount plus twice the price.

## Nordic math and SocialIQA follow-up

Registration 2879 verified and installed Faroese family 13 slot 364. Wave 2882 had eight double approvals from ten drafts. Gate 2883 registered two Danish and four Swedish questions after independent arithmetic replay. Hold 271 for repeated prepositions and 1714 because the original US rating was generalized. In the revised wave 2884, both of these and Danish 1853 passed. Swedish 147 still had a split decision. Registration 2885 is queued separately.

Family 137 initially had zero double approvals in 2893 and 2894. Wave 2895 explicitly retained the beach towels and the timing of replacement. All four Danish and Swedish items then received two approvals. The parallel revision 2896 passed full Faroese spelling on four items, but only 1887 earned both votes. Gate 2897 checks the identity between total towels used and loads multiplied by capacity. The parallel translations retain the same source group.

Wave 2860 registered ten SocialIQA assignments. Replay 2865 confirms 1,016 assigned and 938 vacancies. The remaining retry batch 2872 completed all 545 attempts. Replay 2880 verified 91 dual passes and cycle 2886 queued those drafts for the overlap and manual checks.

## Math registration and SocialIQA shortlist

Registration 2883 confirmed six distinct projected placements. Faroese 2896 passed full-sentence spelling with “strandhandklæði” but only 1887 passed both editors. Gate 2897 combines that item with the four 2895 approvals and checks total towels against exact full loads. No original 2893 or 2894 draft entered this gate.

In 2886, 80 of 91 dual passes received candidate assignments. The stricter ranking produced 30 items. Eight remained after direct review and comparison against earlier situations and lexical neighbors. Exclude 45 as too similar to the earlier scene involving stepping on Leo’s foot. Use `audit2898.py 2891` after placement replay to reconcile the author cohorts.

## Reconciliation and setting experiment

Registrations 2885 and 2897 installed the three revised translations and five towel items. Wave 2900 passed both economics reviewers on all six items. The lexical cutoff held 4594 and 4014. Hold 4709 for a held similarity of 0.752. Gate 2904 and replay 2905 confirmed lines 4545, 4607 and 4647 on free slots.

Replay 2891 confirmed 1,024 registered SocialIQA assignments with 930 vacancies. Supersede the one-prompt-per-pass assumption in audit 2898. Wave 2740 generated identical prompts at indices 21272 and 23006. `audit2906.py` verified the full UID multiplicities and that the duplicate was absent from the registration set. `audit2907.py` traced the four other distinct UIDs outside the reviewed batches to repeated contexts or questions. Across all 4,657 editorial retries from 2283, 76 placements survived (1.63%). The placement counts were nine in 2684, eleven in 2709, 48 in 2740 and eight in 2872.

Wave 2908 pins the other 1,503 source attempts that failed blind solving in 2283. Alternate after deterministic shuffle between the 31B baseline prompt and an added setting, contrast and repetition constraint. This tests the combined instruction change. Both variants retain identical independent answer and editorial requirements. Compare final registration rates within this cohort. The earlier editorial retries are a different population. Audit 2909 and generator 2910 include these pins. Batch 2911 waits for 100 dual passes or completion.

## Round 83 and the six-hour comparison on 2026-12-19

At 03:21 CET manifest `29bc94a86b91` contained 450,845 provisional rows, leaving 49,509. Comparing SHA-verified provisional UID sets against December 18 at 21:28 (`633db705e21a`) gives 1,957 additions and 2,016 removals, net −59 over 5h53m. The SocialIQA re-audit accounts for 1,944 withdrawals and 982 replacements. Other tasks gained 903 net. The last published state before 21:24 was 21:06 (`225c205817c5`), giving 2,194 additions and 2,016 removals on an as-of basis.

`delta2921.log` records 120 additions and two losses since round 82. `protect2922.py` held unapproved MMLU-Pro drafts 7093 and 7985 by UID to protect items 2181 and 7985. Restoration awaits a fresh screen. `pin2920.py` pinned 257 additional NuminaMath problems for dual review in `recover2920.py`. These are candidates only.

## Algebra review on 2026-12-19

Gate 2924 registered three NuminaMath problems from batch 2920 for slots 4739, 4785 and 4966. Independent calculations in `compare2923.py` give 25, 3840 and 49 respectively. Of the nine nearest matches across 656,463 records, the strongest (0.640 lexical similarity) also used base-three logarithms of geometric terms. That problem sums ten terms using a known central product. The new one instead asks for the first alternating partial sum exceeding a bound, with parity determining the solution. The other two problems require a row recurrence and a two-variable linear system. `verify2924.py` passed absence, acceptance, flag and altered-answer tests. Check `watch2924.log` for actual coverage and `watch2922.log` for restored items before counting either. Rounds 86–88 are queued via `coverage2925.sh` under the same coverage lock.

## Social inference prompt trial and psychology review on 2026-12-19

At 289 complete pairs in cohort 2908, `modes2939.py` found 2 passes among 111 earlier-interaction prompts versus 23 among 83 feeling prompts. The assignment by source index makes this exploratory. Trial 2940 randomly orders 90 earlier-interaction failures with seed 2940 and alternates the baseline with a requirement for a physical trace plus a social reaction. Each arm has 45 different inputs. `trial2940.py` pins prior receipt hashes. `paired2940.py` reports completed pairs, and `audit2941.py` replays the prior failure, both answers and both editorial decisions before any placement via `social_wave2942.py`. Manual and overlap checks still apply.

All eight professional psychology drafts in `manual2934.tsv` matched available answer and length profiles. Six passed both model checks. The group contingency question failed blind solving and the reinforcer assessment item failed editorial review. The six remaining questions await overlap review before any registration.

## Earlier-event trial outcome and Faroese screening on 2026-12-19

Of 45 attempts per arm in 2940, the baseline passed three and the additional trace and reaction constraint passed one. This small pilot offers no evidence for scaling the constraint. Manual inspection also found that the receipt question asked for a motive with multiple plausible answers, the candy question stated the answer, and the papers question relied on a near synonym. The frozen audit 2941 withholds all three. `verified2941.log` confirms just one candidate for subsequent screening. Counts by requested prompt type need manual verification because generated questions can change type.

`stock2943.py` found 167 Faroese, three Danish and two Swedish previously unattempted and unoccupied translation slots from the parent list in slots1869. Family 12 drafts in waves 2944, 2945, 2946 and 2948 all failed full sentence Divvun checks on mango terminology. None entered review. In family 188 only two smaller examples were attempted due to implausible numbers of broken glasses in the other four. Both editors rejected both drafts in 2949 and 2950 despite clean spelling. No additions from these waves.

For math recovery 2920, hold UID suffix `f42e624e51` for unmatched parentheses despite dual approval. Hold `0e8837b8d6` because one parameter produces coincident lines and the intended definition of parallel is unstated. Independent solution checks in 2947 and 2952 cover four further problems pending comparisons.

## Round 84 screen and review queue on 2026-12-19

At 03:33:51 the round 84 screen produced 476,199 records across 445 tasks, including 463,261 lexically clear rows. The process had loaded the earlier code before changes 2922 and 2924. Its output still contained the two held Pro drafts and lacked the three new algebra problems. Use the subsequent screen and stable manifest to confirm restoration and new coverage.

Gate 2938 installed six psychology items and `replay2966.json` confirms six disjoint placements. Of 102 SocialIQA drafts in 2911, manual preview selected 23 for detailed review. Within-batch repetition included two variations each on weeding for someone else to take credit and accidentally stepping on a dance partner. Gate 2915 registered just indices 60, 67 and 75. The baseline embedding bank covered 1,014 prior replacements. All ten retained originals were separately accounted for in the screened corpus.

Math placement 2953 rechecks pending reservations before assigning each approved row. With the three reservations from 2924, only one of ten unoccupied level-two algebra slots could fit a 66-token question under the existing length limits. Comparison 2952 ran out of compatible slots. Gate 2957 registered the constant-term problem in 4781 and the logarithmic extremum problem in 4961. The proof tests passed. Hold Numina suffix `8037477728` as a numerical variation of an existing C problem with the same central product and ten logarithms. Also exclude `0d4af2f4c1` because any parameter at most minus one works despite the request for a single value.

Gate 2962 assigned the two shorter algebra questions to 4949 and 4955. Missing, unchanged, flagged and altered-answer tests passed. `combined2916.log` replayed 1,027 SocialIQA assignments with 927 vacancies. Only 992 were present in round 83. `next2967.sh` queues the remaining cohort after 200 passes or the end of generation. All new placements remain pending the full screen.

## OpenStax source pilot on 2026-12-19

Use `stax2975.py` with local checkouts in `data/downloads/datasets/openstax_cc_by/checkouts`. The 2974 archive approach caused Git to fetch missing objects in a partial clone, so that extractor was stopped. The replacement verifies local CNXML bytes against the pinned tree and skips absent files. Across 19 book repositories the structural filter identified 2,907 four-option exercises with explicit single-letter keys. These are source candidates only.

In 2976, 449 items matched MMLU subject, original key and length profiles across psychology, American government and sociology. The second pass in 2980 matched 280 across anatomy, biology, physics and statistics. `source2984.py 2976 2980` verified all 729 prompts, option orders, keys, source hashes and module membership in CC BY 4.0 collections. Retain the textbook titles, origin links, license and normalization disclosure with any accepted data. These checks do not establish that the base model never saw textbook material.

The existing lexical limit of 0.25 left 106 and 42 candidates respectively. In 2978 and 2982 each Gemma solves blind, then checks the other model's rationale. Use `short2985.py 2976 2980` after both semantic passes to audit the remaining candidates manually. It withholds long inputs and either nearest similarity at or above 0.80. Check within the new batches and replay final placements before counting any rows.

SocialIQA 2908 finished 1,503 attempts. Among 751 complete pairs the baseline had 104 dual passes and the constrained setting had 81. Cycle 2967 began checking 84 remaining drafts including one from trial 2940.

## OpenStax registration and second subject pass on 2026-12-19

Of 148 lexical survivors, both solvers and both editors approved 117. Semantic and length triage retained 107 for manual review. Gate 2993 selected 27 after checking independent answer keys, exact textbook provenance, alternate formulations, distractors, assumptions, and nearest matches. The additions comprise 14 psychology, four sociology, four physics, three government, one biology and one anatomy item. Retain `attribution2993.json` with the data. Its UID records include title, author, CC BY 4.0 URL, immutable source link and formatting changes. The maximum within-batch semantic similarity was 0.530 and lexical similarity was 0.083. `replay2994.json` confirms all 27 slot assignments. `test2995.py` rejected three mutated source records and excluded five missing, changed or flagged placements. Final coverage remains pending.

Low lexical similarity alone missed equivalent questions on the origins of psychology, Jung's collective unconscious and inductive reasoning. Use the refreshed choice index and answer phrase checks in `check2986.py` plus targeted related-term queries. Held-out alternatives still matter when checking reuse.

Wave 2996 matched 199 further biology and 35 physics questions against high school profiles, with no case-folded stem intersection with the 729 earlier candidates. All 234 passed source replay. Require editorial and manual confirmation of course difficulty before placement. SocialIQA gate 2971 separately added seven rows. Replay 2972 verifies 1,034 assignments, leaving 920 slots open.

## Additional MATH and OpenStax placements on 2026-12-19

Of nine independently solved problems in 3000, three had no remaining compatible slots. Two more were too close to prior age and geometric series exercises. Gate 3001 registered the ellipse, complex number and two logarithm problems in 4956, 4948, 4950 and 4755. `apply3001.log` confirms four installations and replay of missing, flagged and altered-answer cases.

Of 234 OpenStax high school profile matches in 2996, 48 passed lexical screening, 30 passed both solvers and both editors, and 29 reached manual review. Gate 3006 registered four physics and three biology items with source metadata in `attribution3006.json`. Both OpenStax waves together have 34 questions with maximum internal semantic similarity 0.5441 and maximum internal lexical similarity 0.0868. `chain3006.log` confirms seven slot replays and rejection of three mutations and five bad or absent placements. `track3012.py` checks 1,137 assignments in stable manifests. Only 1,041 were present and approved in round 83.

## MMLU-Pro numerical prompt comparison on 2026-12-19

The ongoing Pro generator logged over 12,900 parse errors with an empty or unexpected first token. `plan3003.json` pins 60 open ten-choice profiles across six courses. The separate 3003 pilot requests twelve lines. Many drafts supplied an eleventh answer or unfinished corrections. The 3011 pilot uses the same slot list and requests a stem, calculation, correct response and pipe-separated distractors on four lines. It also lowers temperature and allows a short blind calculation, so outcome differences cannot be attributed to formatting alone. Neither pilot publishes rows. Keep independent calculations and strict duplicate checks. For example, an early machine disposal draft subtracted residual value twice.

## Round 84 verified on 2026-12-19

At 03:49 CET stable manifest `3830ca18c459` reached 450,909 provisional rows out of 500,354, leaving 49,445. UID comparison in `delta3016.log` found 64 additions and no withdrawals. SocialIQA contributed 32, Faroese math 16, Swedish math seven, Danish math six and standard MMLU three. In `track3012.log` all 1,076 tracked rows present passed, with 61 later assignments still outside that snapshot.

Gate 3015 assigned three more independently solved NuminaMath problems to 3985, 4796 and 4964. `apply3015.log` confirms replay tests. Several other level-two problems competed for the last compatible length profile. Keep the two near-identical logarithm exercises with suffixes db6d0d6925 and 16ae15ccf0 out. Do not treat different logarithm notation as independent data.

## Numerical pilot follow-up on 2026-12-19

The first ten completed common slots had zero approvals in 3003 and three in 3011, as checked by `audit3021.py verify`. These are interim results with completion-order bias. Hold draft 5783 despite dual approval. A predetermined overhead rate and actual hours determine applied overhead, but the stated budget does not establish actual overhead. Pilot 3018 has eight assistant-authored numerical items in different slots. All eight passed the original ten-choice profile check. Use `cross3019.log`, `neighbors3020.log` and both blind answers and editorial decisions before considering registration. No pilot approvals count toward coverage yet.

## Numerical review and format recovery on 2026-12-19

Of eight independently authored Pro items in 3018, three passed both model reviews. Slots 637 and 316 exceeded the existing 0.25 lexical threshold at 0.283 and 0.262 respectively. Gate 3022 registered Business slot 43 with 0.156 lexical and 0.618 semantic maxima. The 210 remaining packaging minutes cover 70 trays at a contribution of nine dollars per tray. `test3028.py` checked rejection of eight changed fields. `watch3022.log` tracks admission to a later stable snapshot.

Pilot 3003 finished all 60 attempts with zero dual approvals, including 41 format failures. Of the 18 drafts with exactly one surplus answer line, 13 passed the 3024 recovery prefilter. The frozen original hash is in `pro3024.py`. Recovery retains the original question, first answer, first nine distractors and final explanation. The two solvers and two editorial checks must run again. Compare these separately from the original pilot. `post3027.sh` queues receipt replay and lexical and semantic comparisons after each of 3011 and 3024 exits. No paired pilot slot can be registered twice.

## Round 85 intake and multilingual recovery on 2026-12-19

Comparing the 21:53 CET December 18 manifest `dd01220c343d` with `3830ca18c459` at 03:49 CET by UID gives 1,870 additions and 2,016 removals. SocialIQA contributed 1,014 additions and 1,944 withdrawals. The remaining tasks gained 784 net. Use the same stable manifest pair for gross additions and withdrawals since summing round deltas can include rows that re-enter.

The first round 85 screen restored Pro slots 2181 and 7985 and cleared 34 OpenStax placements, six psychology questions and 14 mathematics placements. These still require semantic and confidence verification. Separately, gate 3039 registered the base-ten logarithm exercise ending in c800f1da31 after independent solution and lexical review. The similar log product ending in 376a4f4402 was held.

For multilingual instruction recovery use the live active UID and slot intersection with the unverified portion of the inventory as in `pool3030.py`. In waves 3032, 3034 and 3036 both Gemma reviewers approved 13/17, 3/4 and 29/29 respectively. The four initially rejected slots received new drafts. Review of the closest Spanish matches in `cross3037.log` distinguished shadow formation from changing shadow length and a bicycle carriage notice from a platform change. Keep the semantic check for all of these rows.

Pilot 3024 recovered five dual approvals from 13 format repairs. Two exceeded the Pro lexical limit, including a marble sampling question with similarity 0.782. Keep the usual overlap checks even after successful format recovery.

Registration 3040 installed 45 assignments, bringing the live recovery map to 1,385. Of 15 French pairs in 3042, all passed local scoring and 14 passed both reviewers. Leave French line 155 out. Track inclusion with `watch3040.py` and `watch3044.py` before counting any of these in coverage.

## French recovery and math review on 2026-12-19

Of 32 French slots left after wave 3042, 27 received both approvals in 3045 and were installed by 3049. Wave 3050 replaced the five disagreements. Four passed, while both reviewers rejected the five-word slogan at line 109. Wave 3054 replaced it with a school venue notice under the same capitalization constraint and passed both reviews. `audit3058.py` compares approved prior UIDs and line assignments with the 46-row pool. This pool covers eligible active failures only.

Gate 3053 installed NuminaMath rows 263700 and 262958 at 4201 and 4787. Independent enumeration yielded 144 rhythm sequences and 126 people with neither pet. The highest lexical matches were 0.179 and 0.228, and the topic check found only unrelated Palm Beach material. Missing, clear, flagged and altered-answer tests passed.

The 3024 Pro semantic comparison confirmed the marble match at 0.938 against A+B and the accounting match at 0.801 against C. Hold 4113 because it does not explicitly identify the target of its weighted mean. Independent solutions give 36.00 expected spotted petals in 4672 and 8.0 cm apparent depth in 6801. Neither had a topic match in `topic3052.log`.

Correction on 2026-12-19. Supersede the five-replacement interpretation of wave 3050 and the proposed 3058 receipt check. Registration 3056 correctly refused a second accepted row for pool index 33 (line 4, already filled by 3045). The actual outstanding capitalization constraint was index 32 (line 488). Use the three byte-identical approvals in 3059 from 3050 and the line 109 approval from 3054. The first new line 488 draft in 3060 failed one review. Match future retries by prior UID and task plus line, avoiding manual transcription of the pool index.

Gate 3057 installed Pro slots 4672 and 6801. Replay rejected all eight altered fields in `test3057.py`. Track final inclusion in `watch3057.log`.

## Numerical overlap results and French replay on 2026-12-19

On the same 60 candidate profiles, 3003 produced no dual approvals and 3011 produced 15. None of the 15 were eligible after overlap screening. Thirteen exceeded the lexical limit. The two remaining rows, 8208 and 1396, reached 0.761 and 0.767 respectively against held-out data in `near3011.log`. Use `check3070.py` after both full comparisons. Wave 3071 samples 100 distinct open slots from ten courses with explicit topics, excluding the previous 60 profiles. `post3073.sh` runs the replay and both comparisons after generation. Treat this as a test of topic coverage, with no change in thresholds.

Registration 3062 installed four more unique French rows. `audit3063.py` verified the 45 approved prior UIDs and the unchanged source receipts. A newspaper headline for line 488 failed one review in 3064. The list of fruit names in 3066 passed both and had maximum lexical similarity 0.295 to a list of baby names.

Registration 3068 installed the last of these slots. `audit3069.py` verified one accepted pair per prior UID for all 46 French slots, 29 multi-IFEval and 17 IFEval. The live recovery map reached 1,431. Watch 3044, 3049, 3062 and 3068 for inclusion before adding to provisional counts.

## Round 85 verified on 2026-12-19

Manifest `4fbc1249e3a8` reached 450,974 provisional rows, leaving 49,380. Against round 84, `delta3091.log` confirms 40 MMLU, 14 MATH, 10 SocialIQA and two Pro additions with one Pro loss. All 1,137 assignments in `track3012.log` passed. The two Pro restorations are included. Slot 1977 duplicated the previously approved C3 plant question at 1136 (cosine 0.90035). The older question specifies the relative change in oxygen affinity and asks for the primary effect. `protect3093.py` excluded the exact newer UID and `watch3093.py` checks the next stable snapshots for recovery.

Continue with [source recovery](mimir-benchmax-c-recovery.md) for subsequent OpenStax and instruction work.
