---
type: Plan
title: Mimir BenchMax C instruction coverage
description: Verification after round 67, Icelandic prompt and witness review, and internal overlap repairs.
tags: [mimir, grpo, benchmax, data, contamination]
status: draft
last_updated: 2026-12-18
confidence: high
---

# Mimir BenchMax C instruction coverage

This continues the [generation yield record](mimir-benchmax-c-yield.md) under the [Set C plan](mimir-benchmax-c.md). Relative script and receipt paths below use `logs/analysis/mimir-benchmax-a-v1/set-c`.

## Round 67 on December 18

Snapshot `503299e179e0` reached 450,403 provisional rows out of 500,354, leaving 49,951. The manifest verifier and delta363.py showed 141 additions and one removal. New rows comprised 122 symbolic math items, 14 instruction items and five multiple choice items. The loss was in MMLU-Pro. All 105 specifically tracked repairs survived, confirmed in watch1687.log, watch1697.log and watch1709.log. Provisional membership is subject to further quality review.

## Icelandic authoring

is1745.py supplies helpers for repeat, bullet, constrained and two-response formats. The hand-authored edits1746.py through edits1750.py cover all 171 Icelandic indices in pool1719.json, which contains a subset of the gaps in the production tasks. The first seven rejected drafts received new questions or answers. audit1751.py checked all 178 receipts and found 137 distinct dual approvals with 184 individual constraints. It verified that the slot arguments were preserved, apart from updating the literal text to be copied for new repeat questions. Each such witness begins with its exact question. Thirty-four indices remain outside these approvals.

## Internal overlap

input1752.py checked the refresh completed at 20:45 CET against 235 tracked English, Swedish, German and Norwegian placements. It found 227 without initial flags. Five English constrained questions and three Bokmål repeat questions shared long formatting instructions with other C items. Retain the original screen.py comparison on 13-grams. Inspect the nearest questions separately because matching mandatory response choices can raise lexical scores for different tasks.

Registration receipts track1746.log and track1748.log confirmed 54 and 83 Icelandic placements respectively. audit1751.py also verified the pinned review hashes. These placements are still subject to full screening.

repair1753.py changed only the formatting instructions on the eight internally flagged English and Bokmål prompts. Both Gemma models approved each new prompt with its original witness. gate1754.py verifies the receipt hash, prior UID and exact task content before replacing the earlier draft. All eight passed the local instruction overlap replay and were installed after the start of round 68. watch1755.py checks subsequent manifests for the absence of the old rows and exact placement of their successors.

## English WinoGrande source recovery on 2026-12-18

wino1756.py selected 250 unused XL training examples for open English slots. Both Gemma models solved with reversed option orders and reviewed the wording. Of 81 dual approvals, blind1756.py retained 40 after an independent assistant solve and ambiguity review. register1757.py verified the source and prior assignments and installed 24 standard and 16 DFM replacements. These still await central screening. The follow-up wino1758.py selected 187 more candidates and received 58 dual approvals, pending blind review.

The interim count of 58 approvals for 1758 is superseded by 59 in the completed ledger. Blind review retained 34. Subsequent batches 1760, 1762 and 1764 retained 14 of 79, 11 of 52 and seven of 41 respectively. Registration logs 1759 through 1765 (odd numbers) confirm replay and uniqueness across 2,534 positions after every installation. Across all five batches this adds 106 staged replacements, 53 in each task. watch1761.py checks snapshot slot identity, content and predecessor exclusion for these cohorts. Only count rows that survive the central confidence manifest.

## Round 68 follow-up on 2026-12-18

register1767.log confirms four additional standard WinoGrande placements after eight double approvals from 21 candidates. This brings the staged English recovery to 110. For euroeval/ifeval-et the manual batches 1768, 1769 and 1770 contributed eight, seven and three Estonian pairs respectively. track1768.log confirms installation of all 18 after lexical comparison, checker replay, live slot verification and dual review. Short uppercase answers sometimes failed the production checker even when visually uppercase. Preserve checker replay.

semantic1771.py compared the 289 earlier placements with snapshot 225c205817c5 and found 269 clear, 12 internal flags and eight held-out flags. All 20 flagged placements were Icelandic. inspect1772.py showed that some hit both thresholds. Identical formatting requests recur across different subjects. Keep these out of the verified count until replacements pass a fresh comparison.

gate1775.py installed 18 Icelandic revisions after double approval, replay and lexical checks. For the other two, both reviewers approved fresh question and witness pairs from batches 1776 and 1777 under the same constraints. combined1778.py verifies the original review ledgers and gate1778.py installed these two replacements. The highest lexical similarity among the recorded top three neighbors excluding the 20 outgoing rows was 0.609 (cross1778.log). The new rows still require the next central screen and semantic pass. Coverage rounds 71 through 73 are queued under coverage54.lock after rounds 68 through 70.

## Round 68 verification and multilingual drafting on 2026-12-18

The verified provisional manifest 225c205817c5 contains 450,667 rows, leaving 49,687. delta363.py found 265 new instruction examples. lost388.py and conflicts938.py identified one removed MMLU-Pro item at pro 3673 with internal cosine 0.91992 against pro 512. Both ask about a Stroop experiment. Neither is counted.

expand1782.py queues 3,078 previously unresolved slots for draft generation. Only language, constraint metadata with prior repeat text removed, and an independent theme are supplied. Do not register these outputs directly. The first five dual approvals included Czech word choice errors, Catalan spelling mistakes, malformed Lithuanian and Slovak, and a Bosnian word boundary error. inspect1783.py exposes these drafts and slots1786.py lists their underlying constraints. Use original assistant rewrites, independent checks against the production scorer, both editor votes and a new similarity comparison. The raw generation ledger is separate from the recovery gate.

track1780.log confirms five Luxembourgish installations. track1784.log confirms eight assistant rewrites across six languages. track1787.log confirms nine further installations. launch1788.sh generates a repair module with suffix matching for repeat prompts, including nine Catalan and one Spanish namespaced constraint in pool1719. This updates the question stored in the checker while preserving the original constraint name. The previously rejected Catalan example at index 1810 remains excluded.

track1789.log verified another ten placements. audit1790.py checks 271 distinct pending task and slot pairs against the next screened file, including the 110 WinoGrande placements. It checks content, source, group and predecessor exclusion before reporting flags. This screen alone does not establish confidence coverage.

## Round 69 input checks on 2026-12-18

watch1790.log confirms all 271 pending rows reached the screened file with distinct identities and matching content. One English IFEval row failed the field check because its last line contained a standalone response option also present in the protected fields. gate1800.py verified the precise match, rechecked the new prompt with inline options against the same field hashes, and installed the replacement after both reviewers approved. Do not count the outgoing version.

manual1791.tsv contains 20 original MMLU candidates with independent arithmetic checks in solutions1794.py. Eighteen matched available profiles. Two passed both blind solves and both editorial votes, twelve failed editorial review, two failed the solve and the remaining two were invalid. The two retained items cover survey response proportions and horizontal projectile motion, with maximum lexical similarities of 0.207 and 0.242 against the indexed inventory. install1796.py installed the pinned gate for slots 5589 and 4806 after subject and label checks, topical audit and a live occupancy check. They await the next screen.

For multilingual batches the same integer line can appear in different tasks. The line-only assertion in cross1726.py stopped batch 1798. cross1801.py and run1801.sh instead verify unique task and line pairs and preserve both fields in the neighbor log. The three-neighbor count remains mandatory. track1795.log and track1797.log confirm 13 and 24 further instruction placements.

track1798b.log confirms 11 additional installations after the task and line check. watch1802.py follows the 51 staged changes across the next snapshots, including the English replacement and the two MMLU rows.

## MMLU-Pro and Icelandic follow-up on December 18

pro_replay1804.py reproduced the source, solution, choice and label checks across the six MMLU-Pro ledgers. It held 414 rows for excess longest answers and one for a stem or cue. Of 240 newly eligible items, 193 passed dual precision review and 48 passed the additional placement and 0.25 lexical tests. blind1806.data records decisions on 35, with 20 correct blind solutions. The broader concept search in theme1808.py and extra1809.py found collisions even below 0.25, including another asexual population question about irreversible mutation accumulation. Exclude such items. register1806.log installed three proofs for rows already under the pro source at slots 306, 1252 and 7202. All three are in snapshot 633db705e21a without initial flags, with maximum held cosine below 0.674 and internal cosine below 0.741. Other items remain excluded pending further evidence.

semantic1810.py found 36 unique semantic flags, all Icelandic, among 271 tracked placements in snapshot 633db705e21a. No tracked placement had an exact collision. gate1816.py replayed the pinned reviews and verified replacement of all 36 slots. The three batches 1813 through 1815 contributed 30, five and one approved pairs. cross1816.log gives a maximum recorded lexical similarity of 0.673 rounded upward after excluding outgoing rows. This does not establish semantic clearance. track1807.log and track1811.log each confirmed another 14 multilingual registrations.

## Additional QA and instruction work on December 18

Batches 1817, 1818 and 1820 installed 11, 14 and 13 multilingual placements respectively. watch1821.py checks the 153 distinct staged rows since the round 69 screen against both snapshot and manifest. gaps1822.py reconciles the task and mode counts against the 500,354 slots, separating standard MMLU and MMLU-Pro from other choice questions. It found 4,224 flagged QA placements at round 68. Many involve shared upstream documents or held titles and need independent source material.

nor1823.py extends the earlier OCR editing trial on the 227 eligible newspaper records at source indices 70 and above. These previously failed the unedited news review and cannot enter directly. Require a new coherent source-faithful adaptation, a unique contiguous answer also present verbatim in the original, both blind extractions and both editor approvals. nor1823_replay.py rechecks those receipts and lexical exclusions. score1823.sh queues nor1823_score.py under the shared screen lock to compare passage and question chunks with the latest completed semantic snapshot and other candidates. Review surviving text, fit to target length and document identity separately before any registration.

## Round 69 verification

Stable snapshot 633db705e21a reached 450,904 provisional rows, leaving 49,450. delta363.py found 238 additions (125 instruction and 113 choice) and one removal. cohort1819.log confirmed all 110 WinoGrande and three MMLU-Pro placements, plus 124 of 161 tracked instruction rows. The remaining 37 had the one field and 36 semantic issues described above. conflicts938.py traced the one removed Icelandic item at line 115 to a newly similar question at line 250. Line 250 is among the 36 revised prompts. Check whether 115 clears again before changing its content.

## Repairs awaiting verification after round 69

Batch 1824 installed 17 of 20 rewritten instructions after paired review and replay (track1824.log). The 153 earlier placements in input1821.log passed the first screen. Count additions only after stable manifest verification.

NorQuAD source lines 319, 75 and 327 now have independent rewrites in nor1826.txt. Exclude the earlier generated versions from future selection. The sports report contained inconsistent score arithmetic and the migration question asked for a percentage while expecting a nationality. Both solvers recovered the new answers. register1827.py installed the three locally screened records at slots 24464, 24453 and 24436 respectively. Check nor1827_gate.verified against the next snapshot and confirm provisional membership separately.

Batch 1828 passed paired review and local replay for seven of ten prompts. The Estonian quotation task and both Belarusian drafts remain excluded. nor1830_review.py separates the three superseded Norwegian articles and holds lines 80, 93 and 113 for mixed material, question number mismatch or unclear wording. Its remaining queue still needs source review even with paired approval.

## Quantitative question review on December 18

All twelve original manual1831.tsv questions matched live MMLU subject and label profiles. solutions1834.py independently computed the twelve keys. compare1832.log and audit1833.log supplement paired blind solves and editorial checks. Exclude slot 5597 even though it passed both reviews and the maximum lexical score was only 0.207. The existing archive question (C/standard/MMLU/4e9b54bd17f5c5cce102324064dd783cdd2de4464e5cbe74660e4e662052badf) already asks for the weighted estimate with strata of 200 and 800. Also hold 4758 due to an existing MMLU-Pro motor lifting efficiency problem. The filter on wording alone misses these conceptual repeats.

Instruction batch 1828 installed seven placements (1,040 cumulative in that registry). The Catalan capital constraint in pool slot 2544 failed a local preflight with an uppercase answer. Omit that draft until the production checker can be reproduced. Batch 1836 sent the other eleven prompts for review and ten passed both reviews and local replay.

Final disposition for 1831 supersedes the pending review above. Four of twelve passed paired review, two passed the lexical ceiling, and neither survived concept review. install1835.py explicitly excludes both. No MMLU rows were registered from this batch. Batch 1836 installed ten instruction rows. The new 1838 batch includes a revised Lithuanian task and a Luxembourgish repeat prompt among four double approvals.

For slot 2544 the pinned EuroEval check_catalan_capital calls langdetect on the uppercase response directly. The short answer was detected as German in 25 of 25 trials. A longer natural notice was classified as English or German in 30 trials, while its lowercase counterpart was Catalan in 25 of 25 trials. This is a checker limitation. Leave the slot open and keep production scoring unchanged.

## Pre-review comparison and snapshot timing

concept1839.py searches the full choice, math and QA stems for twelve recurring quantitative setups. Replay on manual1831.json returned 76 possible matches including the archive, lifting motor and reversed digit repeats. This is a review aid only. Absence of a tag does not establish novelty. Use prequant1841.sh with a new numeric batch identifier and manual TSV before dispatching reviews. Check the nearest prompts, add a topic-specific audit, and run select1843.py with the batch number and explicitly selected slot numbers. The review module it writes uses the original pinned JSON and limits requests to that selection.

All eight keys in manual1842.tsv were verified by solutions1842.py. Four questions exceeded the lexical ceiling and audit1842.py found a closely related standing wave problem on the held side for a fifth. Only three proceeded to model review. Two failed editorial review and one failed a blind solve. No rows were installed. Batch 1840 installed nine instructions, reaching 1,063 tracked placements.

Snapshot dd01220c343d contains 170 of 177 tracked edits before confidence checks. inspect1846.py confirms that all three Norwegian slots still contained their original flagged UIDs. The screen process started before the nor1827_gate import was installed. watch1847.py tracks all three new UIDs through the next input change, exact proof replay and provisional membership.

## Norwegian newspaper review, second group

nor1848.txt adapts the Alta market report at line 209 and the Sola school reflector campaign at line 333. Both models independently extracted London and et refleksbånd respectively and approved the revisions against the original text. The maximum held similarity was 0.703 rounded up, internal 0.695 rounded up and within batch 0.227 rounded up. register1849.py excluded the first three Norwegian placements and document groups before assigning slots 24674 and 24653. watch1851.py checks both UIDs and provisional membership after refresh. Neither belongs in the round 70 count.

nor1830_review.py now excludes all five superseded drafts. Four other holds cover an unverified merger valuation, an adjective question with a noun phrase as key, an injury question answered with a body part, and a plural question with a singular key. Dual model approval alone remains insufficient for this source.

## Instruction review following the round 70 input freeze

Batches 1852, 1854 and 1855 registered nine, three and seven revised prompts respectively after checking the nearest lexical matches. The registry reached 1,088 placements. watch1856.py follows 55 distinct prior instruction UIDs from batches 1828 through 1855. It compares task, line, source, prompt, answer constraints and group against each available stable snapshot and checks that no corresponding predecessor is retained. audit1853.py checks the earlier 168 instruction placements in dd01220c343d and reports held and internal neighbors for missing items.

## Round 70 verification

Stable snapshot dd01220c343d verified 451,055 provisional rows, leaving 49,299. delta363.py found 155 additions (153 instruction and two choice) and four removals (three MMLU-Pro and one Icelandic). audit1853.py found 151 of the 168 tracked instruction placements retained. Sixteen Icelandic prompts and Belarusian line 44 failed semantic screening. Icelandic line 115 returned to the provisional manifest. Line 250 still conflicts with other prompts. Keep the 0.90 cutoff and rework these cases. The later 55 registered instruction placements and five Norwegian edits are outside this snapshot.

## Round 70 losses and repairs

The earlier gate512 protection against synthetic-main did not protect MMLU-Pro slot 2138 from a new pro.data draft. protect1858.py held that draft in source_slots.py and held two new conceptual duplicates, 1837 overlapping 668 and 1822 overlapping 4064. check1858.py confirmed all three original UIDs in acquired() and tracks their next manifest. Icelandic 83 collided with the rejected draft at 342. Check both again after the new instruction edits.

Changes 1859 through 1861 replaced the full text and answer witnesses for 16 Icelandic items and Belarusian line 44. Sixteen passed paired review immediately. The first two drafts for 263 received split votes. A new question on floating ice passed both. combined1862.py replays all decisions and pre1862.py checked all 17 production signatures and quota checks. The nearest lexical hits for 337 were fixed response strings with different question content. Keep full semantic screening.

Norwegian generation finished 227 records. Replay retained 64 for additional screening. nor1830_review.py assigns 52 to manual source review, five to already rewritten records and seven to specific holds. No raw drafts are approved by this count.

## Round 71 input and concurrent screening

The first screen for 0e3542c29e51 has the three restored MMLU-Pro UIDs and all five Norwegian replacements from 1827 and 1849 with empty flags. These still require full verification. The 17 revised instructions registered by gate1862.py passed lexical replay after the screen had started.

nor1864.txt replaces source articles 239 and 377. Both models found fredager and Raidna respectively, then accepted both edits against the source. The racing text omits a first-person quote with unclear attribution. The maximum held and internal scores were 0.7054 and 0.7015 rounded up. register1865.py excluded both prior cohorts and placed these at 24542 and 24469. watch1867.py tracks them separately. The raw queue now has 50 outstanding, seven superseded and seven held.

A shared screen.lock does not serialize semantic readers with semantic_full.py. The 1823 score run correctly failed its snapshot assertion after running.json changed before output. rescore1868.sh instead acquires a shared semantic-full/lock, which the writer holds exclusively, and preserves all receipt checks. The first lexical comparison for batch 1866 also detected an input change before registration. Acquire screen.lock in shared mode for cross1801.py during refresh and release before launching a long-lived watcher.

## Round 71 semantic checks and math translations

semantic1881.py confirmed that the 55 instruction items, three recovered Pro items and five Norwegian edits passed exact and semantic checks on 0e3542c29e51. These checks precede confidence verification. rescore1868.sh completed on the same bank. The only internal similarity alert among the 64 Norwegian drafts was the superseded source 327.

missing1869.py and slots1869.py identified 452 empty translation slots with verified parents and no active translation, comprising 373 Faroese, 41 Swedish and 38 Danish. local1870.py swaps the original drafting model, filters earlier draft texts, verifies quantities and requires independent arithmetic plus two editorial decisions. manual1871.py records an additional source comparison. One translated century became a single year and another problem assumed an exhaustive list without saying so. Keep such cases out even with two approvals.

register1874.py installed ten reviewed Danish and Swedish translations. The Danish gecko question at math-local slot 259 has the same UID as an unverified synthetic-main fallback at row 49. The existing screen check gives precedence to the math-local record. watch1880.py checks the source file, parent and answer in upcoming manifests. Divvun rejected both Faroese mango formulations in 1875 and 1876. Do not waive the spelling check. Two independently phrased glass-count translations from family 188 passed paired review and arithmetic checks.

## Translation run 1870 disposition

audit1884.py counted all 452 unique results. Of 373 Faroese drafts, 335 failed Divvun, 33 failed quantity preservation, two failed editorial votes, one failed arithmetic and one failed transport. The sole draft that passed those stages used epli for apples and Hví nógv for how many. The manual review rejected it. The independently written replacement for 594 in nord1885.py uses súrepli and Hvussu nógv and passed both reviews. Further automatic Faroese translation with the same settings has no demonstrated yield. Preserve the checker and use independently authored family-specific renderings with dual review.

Of 39 Danish and Swedish items reaching manual review, 11 passed (four Danish and seven Swedish). Ten registered in 1874. The Swedish bead translation is pinned separately in freeze1887.json. register1879.py installed two Faroese glass questions. register1883.py installed seven from twelve further Faroese drafts about letter writing and a sea monster. Three additional reviewed Faroese questions from 1885 are assigned to register1886.py, followed by register1887.py. Keep candidate counts separate from stable manifest inclusion.

## Authored translation batches after 1870

register1886.log and register1887.log confirm the remaining four registrations from the first 23 candidates. Batch 1888 produced 20 Faroese drafts with clean Divvun checks. Thirteen passed both reviews and registered through 1889. All four vegetable-count translations failed editorial review. Batch 1890 retained seven Danish and five Swedish drafts from fifteen. Batch 1893 retained four of eleven Faroese drafts. stage1891.py builds frozen registration scripts keyed by language and slot, so a valid translation into another language at the same slot can coexist. chain1889.sh queues each registration after the preceding installation and releases its lock before monitoring.

preview1895.py checked all 52 candidates from these cohorts against the round 70 provisional manifest. All have verified English parents and distinct UIDs. The only previous matching UID was the unverified synthetic-main fallback for Danish slot 259 noted above. These checks do not imply inclusion in a later manifest.

## Round 71 verification

Stable snapshot 0e3542c29e51 reached 451,119 provisional rows with 49,235 open. delta363.py confirmed 64 additions and no removals. All 55 tracked instruction replacements, the five Norwegian article edits and three restored MMLU-Pro UIDs were in the manifest. The total instruction gain was 56. This snapshot predates the new math translations.

## December 18 evening comparison

The SHA-256 verified provisional manifests ceb87422711e (16:20 CET) and 0e3542c29e51 (22:14 CET) differed by 2,529 incoming and 162 outgoing UIDs, a net gain of 2,367. Compare UID sets when measuring turnover because the count alone hides replacements.

Registrations 1891 and 1894 installed the final 16 of 52 math translations after round 71. Batch 1899 had nine dual approvals from fourteen instruction repairs. The 1896 MMLU-Pro replay had 91 dual approvals from 119 candidates. These votes alone do not establish inclusion. Use frozen1901.py for preliminary comparison against round 71 and compare1897.py for the live comparison before admitting any independently solved items. coverage1904.sh queues rounds 74 through 76 behind the existing coverage lock.

## Additional review after round 71

register1898.py installed two MMLU-Pro proofs (3524 and 2668). Of 119 candidates, 16 passed both the live lexical cutoff and initial eligibility checks. Eight received blind decisions, including two holds for underdetermined questions. Six answers matched. Only the Sidgwick dualism and ethical fading items were selected after topic review. sync1906.py transfers decisions only for identical frozen and live records. receipt1898.py pins both comparisons, blind decisions and the theme1902 and extra1903 searches.

Batch 1899 installed nine instruction repairs. Batch 1905 retained eight of eleven independently rewritten prompts after both reviews. The closest Luxembourgish messages share their greeting and request format but concern different actions. Check track1905.log for registration and subsequent manifest inclusion. All counts here precede the next complete semantic audit.

## Additional MMLU and instruction trials

Batch 1905 installed all eight dual approvals (1,110 cumulative registrations). Five of nine independently written instruction prompts in batch 1912 passed both votes and checker replay. track1912.log tracks the subsequent comparison and registration.

The nine original quantitative MMLU drafts in manual1907.tsv matched subject and answer profiles. solutions1910.py independently recomputes every answer, including enumeration of the linear image over the field of three elements. audit1909.py has many incidental substring hits, so focused1913.py supplements it with more specific searches. Exclude the two-cliff problem because the held inventory already includes an echo timing question. finish1914.py waits for all nine review records and 27 nearest-neighbor results, restricts consideration to the exhibit, weaving and two algebra drafts, and invokes install1911.py only on dual-approved rows with maximum lexical similarity below 0.25. Verify finish1914.log before counting any installation, then check the next stable manifest.

## Cross-mode review and Faroese math

Batch 1912 registered five instructions (1,115 cumulative). finish1914.log recorded two initial MMLU registrations. **Superseded on December 18** by the cross-mode check in other1921.py. The new weaving-frame question at 4417 scored just 0.158 lexically, but an existing standard/MATH item asks for the first return of a ball passed at fixed intervals around a circle. Hold 4417 for the shared cyclic return problem. gate1911.selected() now yields only 4352, verified by replay. The existing apartment-label problem asks for packages determined by maximum digit frequency, distinct from recovering a terminal label from total digits across a change in width. Future concept scans should include free-response tasks even for multiple-choice drafts.

Both Gemma editors rejected every speed translation in 1916 and 1920 despite clean Divvun output. Compound spellings for mango trees and fruits failed in 1916 and 1917. Keep these out. The 1918 cat drafts failed spelling. Rewriting with direct speech using «mjá» in 1919 passed Divvun, arithmetic replay and both votes for all nine. stage1891.py prepared registration 1922 with these nine. A copied script with a previously pinned bank hash failed closed before voting in 1920. Restore the unpinned template marker before running review1875.sh on a fresh bank, as in review1920b.log.

## Nordic math and multilingual instructions at 22:33 CET

register1922.log confirms nine Faroese placements. Of 34 bilingual drafts in waves 1924 and 1925, both editors accepted 16 of 20 and nine of 14 respectively. register1926.log confirms installation of 11 Danish and 14 Swedish translations. preview1928.py verified distinct UIDs and provisional English parents for all 34 accepted translations across 1922 and 1926. check1931.py replays all ten Nordic registries (86 approvals). Snapshot 193ca037f7db includes 48 earlier translations without initial flags. The other four from 1894 and 34 from 1922 and 1926 are absent from this snapshot. Verify final inclusion on a later stable manifest.

Instruction batch 1927 registered ten of eleven attempts. Despite dual approval, the Luxembourgish lost-key story at line 34 repeated a C premise with cosine 0.5174 in cross1927.log. Batch 1930 replaces it with a station conversion story at the same slot. Both reviewers accepted it. The closest cross1930.log match uses the same uppercase constraint but asks for a food waste slogan. install1930.py and gate1930.py verify the prior UID and new votes before substitution. Check install1930.log for completed replay. Batch 1929 retained eleven dual approvals from thirteen.

## Gemma instruction reuse on December 18

Batch 1929 installed eleven items. install1930.py wrote the Luxembourgish replacement but initially checked a function imported before the change. confirm1935.py loaded the current registry in a fresh process and verified the exact new prompt and witness against the live slot. The installer now reloads the module before checking.

cross1933.py froze 825 dual-approved expansion drafts starting at ledger offset 402. rank1934.py orders candidates by the higher of their closest lexical score against the screened inventory and their closest prompt similarity within the frozen batch. Low scores do not establish quality. Several Catalan prompts contained spelling errors despite dual approvals. Nine individually selected drafts from French, Spanish, Italian and Portuguese were retained without edits. freeze1936.py and replay1936.py pin original responses and votes and reconstruct the exact draft from its pool row. registry1938.py only recognizes a matching approved record, allowing the existing line remapping subject to the gate’s signature check. publish1938.py tested altered prompts and votes before installation. track1937.log confirms nine registrations. For future batches, validate the new receipt module in registry1938.py before admitting any additional model-authored drafts. Keep direct edits separately attributed.

Batch 1939 reworked twelve prompts and witnesses including four Catalan repairs. Nine passed both reviews including all four Catalan items. Track lexical comparison and registration in cross1939.log and track1939.log.

## Numbered sections trial on December 18

Batch 1939 installed nine repairs (1,154 registry entries). rates1941.py counts the finished expand1782.data trial. Of 3,078 attempts, 979 passed both votes, 1,352 failed editorial review, 531 failed checker replay, 183 raised assertions, 18 raised value errors and 15 failed generation. These approval counts precede human or assistant review, deduplication and semantic checks. The largest language deficits in this pool were Estonian (37 approved of 359) and Luxembourgish (25 of 248). The 79 multiple_sections requests had zero approvals and 68 checker failures. The pinned production checker counts numbered markers such as § 1, not bare separators.

build1942.py froze 703 unresolved technical and format retries, starting with 77 open multiple_sections slots. retry1942.py swaps the generating model, uses temperature 0.55, emits explicit marker guidance and keeps both votes. audit1943.py verifies the model switch and checks the sequence of section numbers. unique1945.py filters already repaired slots. Do not add retry counts to manual counts. Some dual approvals still contain agreement errors. In particular 1595 used the wrong adjective ending in Serbian. Assistant batches 1944 and 1946 rewrote the instructions and answers. Ten of ten and seven of eight passed both votes and production replay respectively. Check track1944.log and track1946.log for registration and inclusion.

## Round 72 verification and section repairs

audit1940.log verifies stable snapshot 193ca037f7db with 451,186 provisional rows (49,168 open). There were 68 incoming and one outgoing UID. The 48 incoming math translations have verified parents. The rest were 16 instructions, two QA and two choice rows. The outgoing MMLU-Pro item at slot 7254 had within-C cosine 0.952744 with a new maze-learning duplicate in slot 4221 and held cosine 0.693581. protect1948.py pinned and excluded the duplicate by UID in source_slots.py before round 73 started. watch1950.py checks the next stable snapshot for actual recovery.

The 77 retried section tasks yielded 15 dual approvals, 46 editorial failures, ten checker failures, four assertion failures and two generation failures. Several approvals coincide with manually repaired slots. The correction to numbered section markers improves checker passage but does not resolve grammar errors. Batches 1944 and 1946 registered 17 rows together. Batch 1947 registered seven Estonian repairs out of ten. Batch 1949 retained three of eight Luxembourgish drafts for comparison. These installations postdate the round 72 snapshot.

## MMLU and code rechecks at 22:47 CET

fresh1951.py attempted 108 distinct scenario cues in 13 MMLU subjects. One repeated a topic and 55 failed early overlap checks. Two received model approval, versus 13 of 454 and six of 178 in the prior fresh trials. The cue change did not establish a yield improvement. blind1951.data holds the imported table item for a missing question and missing output valuation. The florist item still needs current lexical and conceptual comparison. finish1952.sh checks complete attempt coverage and runs check1951.py under the screen lock.

code1953.py replayed the 262 coding records missing from the original code60.data receipts using the isolated scorer. Four failed strict type or input mutation checks. review1954.py checked both implementations and assertions with both Gemma models. Of 258 reviewed, 215 received both approvals. Example of a false approval to hold indefinitely is the solve_digit_sum_balance draft ending in 58d8b558. It says 123 cannot be split evenly, although 1 plus 2 equals 3. cross1955.py scored the documentation against the held code tasks and the round 72 snapshot using word and character features. The score is a review aid only.

extra1958.py independently derived additional expected results for four selected problems. Combined original and expanded test counts were 118 for local extrema, 98 for session scoring, 101 for meeting selection and 108 for layered lookups. Both implementations passed all four suites. build1959.py verified that these four did not duplicate the original code60 receipts and installed code_gate1959.py in confidence_now.py. Expanded tests remain verification evidence, with original benchmark answers preserved. Eligibility still depends on snapshot identity, flags and semantic separation. Do not blanket admit the other dual approvals.

## Additional cross-task and coding checks at 22:50 CET

Batch 1949 installed three Luxembourgish prompts. The live screen contains the original MMLU-Pro maze item at slot 7254 with empty flags and no duplicate at 4221. Manifest restoration is still pending. compare1952.log measured a maximum lexical score of 0.24498 for the florist item at MMLU slot 2300. theme1962.log found the held Kohlberg flower shop question in both standard/MMLU and dfm/mmlu_pro with the same subtraction followed by equal distribution of roses. Exclude both model-approved drafts from fresh1951.

extra1961.py checked seven more coding tasks with independent expectations. Both implementations failed the unmatched-parenthesis cases. Hold digit interleaving because the unbounded result is converted through a decimal string, and the prime powers task because its endpoint rule omits the divisor condition. code_gate1963.py admits only the four reviewed IDs with 537 combined cases. extra1966.py verified five suites, but the centroid task c71b6dd7 has a protected field match in both live and snapshot data. build1967.py stopped before installation when it found four passing instead of five. verify1968.py checked the exact surviving IDs, prior-gate disjointness and unchanged gate code before installing code_gate1967.py. The four eligible suites cover 529 cases. Across all three gates the 12 eligible tasks have 1,491 cases per implementation. These are execution and selection checks, subject to the full audit.

## Round 73 screening and paired editorial trial

Snapshot a24e8ee412d2 passed check1975.py for all 86 tracked Nordic translations, 43 instructions, 12 coding tasks and the original maze question at 7254. Their maximum held and internal scores were below 0.9. audit1976.py checks the eventual stable manifest separately. These 142 include previous placements.

Nine of twelve drafts in 1970 passed both votes. Exclude the Latvian birch story at slot 31 because an Estonian apple tree prompt already asks about seasonal changes. repair1971.py pins the original ledger and replays the eight retained approvals. Batch 1972 supplied a fresh Latvian school newspaper prompt at the same slot among seven approved items from sixteen. Both registrations completed, bringing the instruction registry to 1,196 entries.

build1973.py created 217 matched pairs across 13 languages from failed editorial reviews in expand1782.data. It excluded existing approved repairs and retry1942 reservations. Pairs share language, prior generator and constraint families and were matched approximately by draft length. The other Gemma model edits one randomly chosen member and generates a new example for its partner. Only Set C drafts are supplied. trial1973.py rejects unchanged edits and requires the normal production checker, profile and both reviews. paired1974.py verifies assignments and reports complete pairs and discordant outcomes. Approval is an intermediate measure. Check language quality and conceptual overlap before registration.

### Editorial trial and script checks, 2026-12-18

At 46 complete matched pairs, paired1974.py counted 27 dual approvals for editing and 11 for fresh generation. These are interim votes only. Greek slot 2497 passed both reviewers despite a Russian and English phrase embedded in Greek. Keep trial1973.data outside training pending local checks. Independently authored edits1978.py obtained four dual approvals from seven attempts, with three lexical neighbors checked per approved draft.

Run language1977.py 193ca037 for prompt triage. Of 10,181 provisional instruction prompts, six had unexpected script matches. Three were mathematics, one explicitly requested Bulgarian and two contained unrelated Russian fragments. holds1979.py checks the exact offending text and UIDs in Greek and Hungarian before confidence_now.py excludes those UIDs on the next fresh invocation. English formatting terms alone are weak evidence, including Danish use of asterisk. This scan does not assess witness quality or fluency.

### Nordic math follow-up, 2026-12-18

pool1980.py removes approvals through gates 1922 and 1926 from slots1869. Waves 1981 and 1982 produced five of seven Danish and four of four Swedish dual approvals. Wave 1983 rewrote the two remaining Danish slots (884 and 1203) and passed both reviews. Gate 1984 pins the votes across all three waves and checks eleven unique task and line pairs. Check register1984.log for installation and manifest inclusion before counting. Subsequent pools must also subtract gate 1984 after installation.

### Round 73 and quantitative checks, 2026-12-18

audit1976.log confirms snapshot a24e8ee412d2 with 451,321 provisional rows, 138 incoming and three outgoing. The tracked maze item, 86 Nordic translations, 43 instructions and 12 code items are present. Gate 1984 installed after the input cutoff. audit1985.py watches for its eleven UIDs and both exclusions in holds1979.py. This snapshot still contains the two bad prompts.

Round 73 leaves 11,441 standard MMLU slots without a candidate, while 2,118 MMLU-Pro rows await proof. pro_replay1991.py replayed 2,874 pro.data rows among other inputs. check1991.py distinguished 85 new candidates from 2,536 prior reviews. Of 62 dual approvals, 48 survived the initial slot and stem checks. early1995.py records independent decisions before looking at keys. filter1996.py intersects decisions with blind1993.eligible after compare1992.log has all 85 scores. Additional thematic review and registration remain necessary.

All eight drafts in manual1986.tsv passed independent calculations in solutions1988.py. Four had incomplete blind results and four had two correct blind answers followed by one editorial rejection each. No registrations. manual1997.tsv rewrites these items and their rationales with the same keys, independently checked in solutions1999.py. Review separately using quant1997-votes.data, compare1998.log and the cross-mode topic search audit1989.py. Never count the two waves as distinct questions.

### Additional overlap review, 2026-12-18

Of the 48 MMLU-Pro drafts after initial checks, 15 survived comparison with a maximum lexical score of 0.25. Independent review recorded in early1995.data and intersected by filter1996.py retained three key matches. Exclude 5517 because theme2000.log finds earlier wage and productivity questions. Gate 1993 registered 5419 and 5460 as proof for existing rows. The occurrence of reduplication in a BoolQ passage about mahi-mahi was unrelated to the question asked.

Wave 1997 had two dual approvals, two editorial failures and four incomplete blind responses. Exclude ferry slot 5597 on both score and structure. conditional2002.log found the same conditional sampling problem in held MMLU-Pro 7887 with balls in an urn. Gate 2003 registered paper strip slot 4284 only. Its nearest lexical hits concern keyboard layout and base conversion. Six Greek prompt and witness pairs from 2001 passed and registered, bringing the instruction repair registry to 1,206. audit2004.py tracks all nine UIDs across manifests and joins the two existing Pro records back to pro.data for task identity.

### Completed editing trial, 2026-12-18

paired2007.py verifies 217 complete pairs from 13 languages. Both reviewers accepted 125 edits and 57 fresh generations. The paired counts were 90 edit only, 22 fresh only, 35 both and 70 neither. The exact two-sided paired test gives p = 5.97e-11 for approval. The estimate concerns these matched slots, not final quality or the whole population. Bosnian favored fresh drafts 10 to 6 across 14 pairs and neither arm succeeded on the four Icelandic pairs. Manual inspection still found mismatches, including a Catalan request for ingredients answered with dishes.

build2005.py reserved 1,103 additional failed drafts across 27 languages outside the trial and already approved repairs. edit2005.py uses the other model as editor with additional guidance on local terminology, agreement, explicit markers and joint word limits. Review uses both models. audit2009.py checks every original receipt and completed edit for provenance, then flags suspicious language in both prompts and witnesses. Keep the output separate until local review, overlap checks and replay. Luxembourgish 3353 still mixed in German vocabulary and inconsistent address. A separate rewrite in 2010 received both votes.

Batches 2006, 2008 and 2010 received nine, three and three dual approvals respectively. pool2011.py prepares remaining approvals from trial1973 and retry1942 for lexical comparison. rank2012.py combines nearest external and within-pool scores. Neither script admits rows.

### Review of the remaining multilingual drafts, 2026-12-18

cross2011.log compared 313 dual approvals from trial1973 and retry1942 with 655,148 indexed texts. rank2012.py retained 206 below 0.35 after including within-pool similarities. freeze2013.py preserved original model authorship and review records for four individually inspected rows in 2017 (404, 553, 889 and 2359). registry1938.py replays all thirteen original model drafts across 1937 and 2017. The nine independent rewrites in 2018 passed both votes.

Batches 2008 and 2010 registered three each, reaching 1,212. The earlier registration of 2006 failed because three rejected rows already had later approved rewrites in 2008. The replay guard checks prior UID even for rejection records. conflicts2019.py confirmed no approved UID conflict. repair2020.py pins all sixteen original records and reconstructs just the nine approved ones for registration. Use approved-only replay batches when concurrent retries target rejected slots. check2021.py checks the snapshot hash and tracked UIDs. The input for 241d2a45 includes all eleven from 1984, four from 1978 and both existing Pro rows. The two erroneous prompts remain in screening input until the final editorial exclusion.

Batches 2008, 2010 and 2017 now have installation receipts through 1,216. accepted2023.py constructs a separately numbered subset by replaying the source module against every vote and retaining only dual approvals. First use was batch 2024 from 2022. The Bosnian rewrite at pool index 2351 removes an isolated Cyrillic word and a spurious keyword requirement.

### Faroese symbolic math, 2026-12-18

pool2035.py removes previous Nordic approvals through 1984 and excludes held families 0 and 26. Of 355 remaining source slots, 335 were Faroese. Independent Faroese rewrites in 2036, 2037, 2040 and 2041 yielded respectively 4/8, 8/9, 4/8 and 2/8 dual approvals among Divvun passes. Six more drafts failed spelling checks. Do not apply a suggestion that changes the mathematical unit or object. For example, the cottage problem retained square feet using ft² and passed, while the mango tree problem remained held. audit2043.py verifies 18 distinct source families against source questions, exact arithmetic, both votes and Divvun. Gates 2039 and 2042 stage twelve and six rows. Check register2039.log and register2042.log for installation and manifest inclusion before counting. Exclude both gates from subsequent draft pools.

### Round 74, 2026-12-18

Snapshot 241d2a45 has 451,356 provisional UIDs, 38 incoming and three outgoing. audit1985.log confirms eleven Nordic additions and both language holds. Two coding rows and both Pro rows from 1993 entered. check2049.py and lucas2050.py found a duplicate group about the Lucas critique. The original 2979 and new 5754 both failed internal similarity at 0.901112. Two other versions survived. hold2051.py pins the four records and excludes 2979, 5754 and 7141 on future confidence runs. Keep 945 as the single version of this question.

Both 2039 and 2042 installed. Waves 2044 through 2046 produced 16 more dual approvals. Exclude 1798 because the translation splits one competition into two. stage2047.py makes this explicit in gate 2048. audit2052.py verified 33 remaining Faroese candidates from 33 source families including the earlier 18. Check register2048.log for the last 15 and the next manifest for actual additions.
