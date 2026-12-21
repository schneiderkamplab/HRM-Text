---
type: Runbook
title: DFM16 bilingual dialogue quota
description: Editorial calibration, verified receipts and repair coverage for 10,000 accepted dialogues per language.
tags: [dfm16, data-quality, multilingual]
status: draft
confidence: high
last_updated: 2026-12-18
---
# DFM16 bilingual dialogue quota

See [initial screening and quota rules](dfm16-ten.md#accepted-dialogue-quota-on-december-17).
These totals include the eligible baseline and local additions. The sealed v2 mix remains unchanged.

## Editorial calibration and quota receipts on December 17

Receipt 00016 added 53 of 56 English repairs. Receipt 00017 added nine
paired repairs per language. Receipt 00018 added nine unchanged Danish
dialogues from offset 1280, leaving 106 for editing and seven on hold.
That brings the cumulative local count through 00018 to 470 Danish and
833 English multi-turn dialogues. The sealed v2 mix remains unchanged.

The [reader brief experiment](../../scripts/dfm16_quota/anchored.py)
used source indices 30048 through 30063 per language. Reproduce the
comparison with `python -m scripts.dfm16_quota.anchored_report`.
All 16 Danish and 13 of 16 English responses parsed. Of four Danish
unanimous passes, three needed edits and one was held. Of eleven
English unanimous passes, ten needed edits and one was clean. These
are assistant editorial judgments on a small development sample.
The experiment itself contributes no quota rows. Keep independent
review in place before scaling this approach.

Receipt 00019 admitted 30 of 37 Danish repairs from patch09 after
both benchmark scans and the loader check. Cumulative totals reached
500 Danish and 833 English. Patch10 is a separate 51-row Danish
review with 41 editorial passes and ten further edits requested.

Receipts 00020–00022 added 13 English edits from patch11, 85 unchanged
English dialogues from offset 1280 (122 edit and five hold), and 36
Danish edits from patch10. The cumulative local count is 536 Danish
and 931 English. Replay with `python -m scripts.dfm16_quota.diversity`.
Through receipt 00022, 345 English stories used a form of “whisper”,
260 within the last twelve words. The Danish equivalents matched 43
and three respectively. The [review view](../../scripts/dfm16_quota/view.py)
now flags this English ending for editorial attention. This is a
distribution concern even when the individual story reads well.

The arbiter returned HTTP 503 after the rolling screen verified through
02304-en. A retry at twelve slots per model also hit 503. The model
list still advertised both models even when the health endpoint marked
both unavailable. Some outstanding requests still completed. Run
`python -u -m scripts.dfm16_quota.recover` once when rolling has exited.
It checks backend health before restarting from journals with twelve
slots per model by default. Check fresh decisions in each journal to
confirm recovery. Keep the two-attempt limit and exclude unresolved
votes. The separate repair batches have their own journals.

Later on December 17 both models returned actual votes even while
`/health` still marked them unavailable. This supersedes relying on
that endpoint alone for recovery. The [recovery worker](../../scripts/dfm16_quota/recover.py)
now checks a short known-answer review with both Gemmas when health
is negative. Only two correct plain controls permit that fallback.
The resumed run used `DFM16_ROLLING_CONCURRENCY=6` after two 503
interruptions. The combined quota suite passed 19 tests.

Receipts 00023 and 00024 added 22 and 19 English repairs. Receipt
00025 admitted 13 unchanged Danish rows from offset 1536 with 128
marked for editing and six held. Receipt 00026 added 14 Danish edits,
reaching 563 Danish and 972 English. If registration collides with
another registry writer, wait for that writer to finish and rerun
only the unregistered batch's register command. Patch14 succeeded
this way without a second model audit.

The Danish review view now highlights observed suspect spellings in
the prompt and story. Nine of 8,795 deck rows matched through the
December 17 check, including two instances each of “skvulpedede”
and “sammen sammen”. None matched among 563 verified Danish rows.
This is a narrow warning list. Keep reviewing for missed idiom,
inconsistent subjects and missing story transitions.

Receipts 00027–00031 added 21 Danish patch15 edits, 21 Danish patch16
edits, 64 unmodified English rows from 01536-en, then 25 and 23 Danish
edits in patches 17 and 18. Cumulative local counts reached 653 Danish
and 1,036 English. For Danish at offset 1536 this is 13 unchanged plus
104 admitted after individually editing and rereading all 128 repairable
rows, or 117 out of 256 initial drafts. English at that offset had 152
marked for editing and seven held among the 223 unanimous passes.

Use `python -m scripts.dfm16_quota.commit_batch patch20` to queue a
reviewed batch for registration after both audit axes finish. The
[writer wrapper](../../scripts/dfm16_quota/commit_batch.py) also accepts
a reviewed shard such as `01792-da`. It serializes cooperating receipt
writers and retains the registry's own checks. Avoid concurrent direct
registration commands that bypass the queue.

## English editorial review continued on December 17

Receipts 00032 and 00033 added 25 and 23 English dialogues from
patches 19 and 20. This brings local reviewed totals to 653 Danish and
1,084 English, including the inherited multi-turn rows. The sealed mix
is unchanged. Count only registered selections. For example, on rereading
patches 21 and 22 the assistant editor flagged five of 48 for further
work, including redundant phrasing and a character motivation that did
not explain the next action. See the [first](../../scripts/dfm16_quota/patch21.txt)
and [second](../../scripts/dfm16_quota/patch22.txt) editorial records.

## English offset 1536 closed on December 17

Receipts 00034 through 00038 added 20, 14, 7, 17 and 11 English
dialogues respectively, for 1,153 English and 653 Danish locally.
The union of patches 19 through 25 covers each of the 152 English
edit decisions once, including index 1549 in [patch 25](../../scripts/dfm16_quota/patch25.py).
Their ledgers show 117 selections, 19 review disagreements and 16
remaining editorial issues. Combined with 64 unchanged selections,
this yields 181 of 256 original drafts. Keep the remaining drafts
outside the quota. These are assistant editorial decisions plus model
checks, with no external native-speaker certification.

## Danish offset 1792 and receipt coverage on December 17

Of 147 unanimous Danish survivors, 23 passed independent editorial review
unchanged. All 124 edit requests have distinct revisions and a second
editorial decision in patches 26 through 32. The editor flagged 19 again.
The first two batches contained 30 drafts in total, correcting the earlier
estimate of 31. Index 1808 was included in patch 28 and flagged because
a claim that all lights came on contradicted the final unlit lantern.

Receipts 00039 through 00042 registered 12 revisions, 23 unchanged
dialogues, then 12 and 11 more revisions. This brought the local counts
to 711 Danish and 1,153 English. The remaining repairs still need
their own receipts before counting.

After running edition verify, use
`python -m scripts.dfm16_quota.coverage_report da 1792` to reconcile
the [registered repair ledgers](../../scripts/dfm16_quota/coverage_report.py)
with the original shard. This diagnostic is for line batches and reads
numbered receipts in either order. Unregistered indices include live
audits. Check for running writers before preparing more edits. The
English check at offset 1536 returned no missing repairs.

## Danish offset 1792 closed and English originals reviewed

Receipts 00043 through 00046 closed the Danish group at 766 accepted
locally. The coverage report matched all 124 repairs to their original
decisions. Of these, 90 were selected, 15 had review disagreements and
19 still needed editing. Together with 23 unchanged selections that is
113 of 256 initial drafts. English receipt 00047 added 37 unchanged
dialogues for 1,190 total. Of 228 unanimous English survivors, 190
needed editing and one was held for near duplication. Compare indices
1935 and 1991 in the English deck. Both use the same title, injured
bird, makeshift nest, seed feeding and release from a window, despite
the different character names. Retain the independent semantic check.

Receipts 00048 and 00049 added 16 and 19 English repairs. Replay
verified 1,225 English and 766 Danish. During concurrent registration,
a direct verify returned BlockingIOError on the nonblocking book lock.
Queue verification behind cooperating writers with
`flock data/dfm16/quality-revision/quota-01/verified/.writers python -m scripts.dfm16_quota.edition verify`.
This succeeded without stopping any audit. Patches 33 through 37 have
editorial decisions through English index 1936. Check receipts before
counting later batches.

## English offset 1792 closed on December 17

Receipts 00050 through 00056 cover patches 35 through 41. Registry
replay reached 1,342 English and 766 Danish locally. All 190 original
edit requests now have receipts. The coverage report showed 152 selected
revisions, 19 review disagreements and 19 further editorial flags.
Together with the 37 unchanged rows this yielded 189 of 256 initial
drafts. The near-duplicate at 1991 stayed out. Danish review at offset
2048 has reached index 2135 with [patch 42](../../scripts/dfm16_quota/patch42.txt)
and [patch 43](../../scripts/dfm16_quota/patch43.txt) reread separately.

### Danish review at offset 2048 (2026-12-17)

Receipts 00057 and 00058 added 11 and 17 revised Danish dialogues
respectively. The verified local totals reached 794 Danish and 1,342
English toward separate 10,000-dialogue quotas. These are cumulative
counts including the sealed baseline. [Original reviews](../../scripts/dfm16_quota/notes.tsv)
through index 2194 include a hold on 2162 for a close literary echo.
The [second read](../../scripts/dfm16_quota/patch44.txt) caught a
misplaced verb particle and punctuation problem in 2142. Keep the
independent editorial check after applying substitutions.

Receipts 00059 and 00060 added 12 and 11 Danish repairs. Receipt
00061 added 21 unchanged originals, reaching 838 Danish and 1,342
English locally. Of the 256 Danish drafts at 2048, 132 reached
editorial review. All 108 edit decisions have one proposed revision
each in patches 42 through 49. Three holds cover a literary echo
and two risky depictions involving water or a fall. Count revisions
only after the second read and successful registration.

Receipts 00062 and 00063 registered patches 47 and 46 in that order,
adding seven and nine Danish dialogues. The local count reached 854
Danish and 1,342 English. All 108 Danish revisions have second reads.
English review at the same offset has begun through index 2053.

Receipts 00064 and 00065 added ten and five more Danish revisions.
`python -m scripts.dfm16_quota.coverage_report da 2048` found no
unregistered edits. Of 108 repairs, 82 were selected, ten had review
disagreements and 16 had further editorial issues. Together with 21
unchanged dialogues this yields 103 of 256 initial drafts and local
totals of 869 Danish and 1,342 English. The English second reads
began with [patch 50](../../scripts/dfm16_quota/patch50.txt) and
[patch 51](../../scripts/dfm16_quota/patch51.txt).

Receipts 00066 and 00067 selected 15 and six English repairs
respectively, reaching 1,363 English locally. English original
reviews reached index 2120. Second reads through patch 53 cover
repairs through 2113. Later edits begin with 2114.

Receipts 00068 through 00070 selected nine, 13 and 14 English
revisions from patches 52 through 54. Totals reached 1,399 English
and 869 Danish. Check continuity after the requested deletion as
well as verbatim accuracy. At 2130 the edit placed the only
introduction of a balloon inside the deleted sentence, then referred
to it again. The [editorial reread](../../scripts/dfm16_quota/patch54.txt)
kept that example out.

### English review at offset 2048 (2026-12-17)

Both models cleared 241 of 256 initial drafts for editorial reading.
Only 42 were clean unchanged. The other 199 original edit indices
match the union of patches 50 through 63 exactly, with no repeats.
Each revision has a separate second read. Receipts 00071 through
00077 include patches 55 through 60 and the 42 unchanged originals,
bringing local totals to 1,512 English and 869 Danish. Do not count
the remaining patches until their audits and registrations finish.

Receipts 00078 through 00080 added 14, seven and 14 English
revisions from patches 61, 63 and 62 respectively. Local totals
reached 1,547 English and 869 Danish. The English coverage report
at 2048 shows all 199 repairs registered, 163 selected, seven
review disagreements and 29 remaining editorial flags. With the
42 unchanged dialogues this group yielded 205 out of 256 drafts.
Danish original review at 2304 has reached index 2370.

### Danish review at offset 2304 (2026-12-17)

Receipts 00081 through 00083 added eight, six and nine Danish
repairs, reaching 892 Danish and 1,547 English locally. The first
read reached index 2470. Check kinship across generations during
revision. In [patch 68](../../scripts/dfm16_quota/patch68.txt)
the letter was from the girl's mother, so her mother's father
should have been called *morfar*. The edit stayed out.

Receipts 00084 and 00085 selected ten dialogues each from patches
67 and 68. Totals reached 912 Danish and 1,547 English. Original
reviews now reach index 2495 and second reads through patch 70
cover edits through 2484. The next edits start at 2487.

Receipts 00086 through 00088 added eight Danish repairs from patch
70, twelve from patch 69 and ten unchanged originals, reaching
942 Danish and 1,547 English. Of the 256 Danish drafts at 2304,
139 reached editorial review. The 129 original edit indices exactly
match patches 64 through 73 without repeats. Await registration
before counting the remaining revisions.

Receipts 00089 through 00091 completed the Danish group at 2304.
Of 129 repairs, 92 were selected, 25 needed further editing and
12 had reviewer disagreement. Together with ten unchanged originals,
102 of 256 qualified. Receipt 00092 added twelve English repairs
from patch 74, reaching 971 Danish and 1,559 English locally.

### English review at offset 2304 (2026-12-17)

Receipt 00093 added eight repairs from patch 76 and 00094 added
eleven from patch 75. Verified totals reached 971 Danish and 1,578
English. Original and revision reads reach index 2377. Patches 77
and 78 still need receipt checks. Continue at index 2378.

Receipts 00095 through 00099 added 9, 7, 10, 12 and 7 English
repairs from patches 77, 78, 79, 80 and 82 respectively, reaching
971 Danish and 1,623 English. All 131 edit indices from English
2304 through 2480 match patches 74 through 85 exactly, with no
duplicates. Second reads are recorded for all 131. Continue at 2481.

Receipt 00100 added ten English repairs from patch 81, reaching
1,633 English. Check registration of patches 83 through 85 before
including their rows in totals.

Receipts 00101 through 00103 added 7, 8 and 6 English repairs
from patches 83, 85 and 84. Receipt 00104 registered 40 unchanged
dialogues from 02304-en, reaching 971 Danish and 1,694 English.
All 229 unanimous candidates were read. The 189 edit indices match
patches 74 through 89 exactly without duplicates. Verify coverage
after the last four batches register.

Receipts 00105 through 00107 added 13, 11 and 13 English repairs
from patches 86 through 88, bringing the totals to 971 Danish and
1,731 English. Patch 89 covers the final 14 pending English edits.
Danish review resumed at 2560 and completed second reads through
2591 in patches 90 and 91. Watch for inconsistent quotation marks
when adding Danish dialogue to a story using straight quotes.

Receipt 00108 closed English offset 2304 with eleven more repairs.
The coverage report shows 155 selected repairs, 12 disagreements,
22 still needing edits and none unregistered. Including 40 unchanged,
195 of 256 qualified. Receipts 00109 and 00110 added three Danish
repairs from patch 91 and six from patch 90, reaching 980 Danish
and 1,742 English.

### Danish review at offset 2560 (2026-12-17)

Receipt 00111 added ten Danish repairs from patch 92, reaching 990
Danish and 1,742 English. The first 59 Danish edit indices through
2666 exactly match patches 90 through 95. All have second reads.
Check registration of 93 through 95 and continue at 2667.

Receipts 00112 through 00114 added four Danish repairs from patch 95,
eight from 93 and seven from 94. Local totals reached 1,009 Danish
and 1,742 English. The verified v2 mix remains unchanged.

Original and second reads through 2709 are recorded. Check registration
of Danish patches 96 and 97 before counting them. Continue at 2710.

Receipts 00115 and 00116 added 14 and 7 Danish repairs from patches
96 and 97. Receipt 00117 admitted twelve unchanged at offset 2560.
Receipts 00118 and 00119 added eight from patch 99 and eleven from
98, reaching 1,061 Danish and 1,742 English. All 148 unanimous drafts
were read. The 136 edit indices match patches 90 through 101 without
duplicates and all have second reads. Check the last 29 registrations
in patches 100 and 101 before closing this group. English offset 2560
has both vote files.

Receipts 00120 and 00121 closed Danish offset 2560 with seven and
fourteen further repairs respectively. Coverage confirms 99 selected
repairs, 17 disagreements, 20 further edits and none unregistered.
Together with twelve unchanged originals, 111 of 256 qualified.
Verified totals reached 1,082 Danish and 1,742 English.

### English review at offset 2560 (2026-12-17)

Original and revision reads through 2627 are recorded for patches
102 through 105. Continue at 2628 and check registration separately.

Receipts 00122 and 00123 added sixteen and twelve English dialogues
from patches 102 and 103, reaching 1,082 Danish and 1,770 English.
All 70 English edits through 2643 match patches 102 through 106
without duplicates. Revisions have second reads. Check registration
of patches 104 through 106 and continue at 2644.

Receipts 00124 and 00125 added nine and eleven English repairs,
reaching 1,082 Danish and 1,790 English. The first 110 edit indices
through 2693 match patches 102 through 109 without duplicates.

Receipt 00126 added eleven English repairs from patch 106, reaching
1,801 English. Second reads are recorded through 2693. Check receipts
for patches 107 through 109 and continue at 2694.

Receipts 00127 through 00129 added 34 English repairs, reaching
1,835 English and 1,082 Danish. Original reads and repair rereads now
extend through 2733. Check registrations for patches 110 and 111.
Exclude the escaped stage breaks at 2700 and the extra period at 2711
even if both models agree. Resume English at 2734.

Receipts 00130 through 00135 bring the local total to 1,927 English
and 1,082 Danish. On 02560-en, 232 of 256 drafts survived both reviewers
on both axes. Of those, 43 passed editorial review unchanged, one was
held and 188 were edited. Each edit index appears exactly once in patches
102 through 116. All were reread. The first 164 registered revisions
contributed 142 selections, with 18 editorial exclusions and four review
disagreements. Check 115 and 116 for the last 24.

Receipt 00136 added ten more from 115, reaching 1,937 English.
Only the 13 revisions in 116 remain to register for 02560-en. Danish
02816-da has both vote files. Editorial reads and second reads through
2839 are recorded in notes.tsv and patch117.txt. Check registrations
for 116 and 117, run coverage_report en 2560 and resume Danish at 2840.

Receipt 00137 closes English 02560-en at 1,949 cumulative English.
The coverage report confirms 43 selected originals plus 164 selected
repairs from 256 drafts. Of the 188 repairs, 18 still needed editing
and six had review disagreement. No repair index remains unregistered.

Receipt 00138 added eight Danish repairs, reaching 1,090 Danish.
Danish original reads and second reads through 2886 include patches
118 and 119. Check these registrations before reporting further totals.
Resume at 2887. Similar invisibility stories at 2872 and 2886 now use
different mechanisms, with only the stone disappearing in the latter.

Receipts 00139 and 00140 added ten and eight Danish repairs, respectively.
The verified totals are now 1,108 Danish and 1,949 English.

For 02816-da through index 2945, 76 originals have editorial judgments.
Four passed unchanged. The 72 edit indices match patches 117 through
122 one to one and all revisions have second reads. Check registrations
for 120 through 122 before counting selections. Resume Danish at 2946.

Receipts 00141 through 00144 added 12, 10, 5 and 7 Danish revisions,
respectively. This brings Danish to 1,142 and English to 1,949.

Receipt 00145 registered the nine unchanged Danish dialogues from
02816-da, reaching 1,151 Danish. Of the 144 unanimous survivors, one
was held for an abrupt fatal fall in a sisters' nature outing. The
remaining 134 edit indices match patches 117 through 127 exactly once
and every revision has a second read. Check the last 52 registrations
in patches 124 through 127 with coverage_report da 2816. Continue at
02816-en, where both vote files exist.

Receipts 00146 through 00149 close Danish 02816-da with 1,180 Danish
and 1,949 English cumulative. The coverage report matched all 134 edits
to registered revisions. Nine unchanged dialogues and 89 revisions
qualified from 256 drafts. Of the revisions, 24 had reviewer disagreement
and 21 were marked for further editing. On English 02816-en both original
reads and revision reads extend through 2844. Check registrations for
128 and 129 and resume at 2845.

Receipts 00150 and 00151 added eight and eleven English revisions,
reaching 1,968 English and 1,180 Danish. On 02816-en through 2886,
65 drafts have editorial reads. Ten passed unchanged and all 55 edit
indices match patches 128 through 132 without duplicates. Second reads
are complete for those revisions. Check 130 through 132 for registrations
and resume at 2887.

Receipts 00152 through 00154 added 10, 9 and 9 English revisions,
reaching 1,996 English. On 02816-en through 2941, 113 originals have
judgments, with 22 unchanged passes. The other 91 indices match
patches 128 through 135 one to one.

Receipt 00155 adds 12 English revisions, reaching 2,008 English and
1,180 Danish. Second reads through 2941 are complete. Check 134 and
135 before counting additional selections and resume at 2942.

Receipts 00156 through 00158 added nine, thirteen and twelve English
repairs, reaching 2,042 English and 1,180 Danish. The first 122 edits
through 2983 match patches 128 through 138 one to one.

Original reads and revision reads now extend through 2995. Check
registrations for 137 through 139 before counting further selections.
Resume English at 2996.

Receipts 00159 through 00164 bring totals to 2,129 English and 1,180
Danish. English 02816-en had 233 unanimous survivors. There were 42
unchanged selections, one hold and 190 edits matching patches 128
through 144 one to one. Second reads are complete. Check registrations
142 through 144 and run coverage_report en 2816. Next is 03072-da.

Receipts 00165 through 00167 close English 02816-en. The coverage
report accounts for all 190 revisions with 171 selected, 14 still
requiring edits and five reviewer disagreements. Including unchanged
selections, the shard contributed 213 of 256. Receipt 00168 adds
12 Danish repairs from patch 145 for 1,192 Danish and 2,162 English.
The Danish logic review is still filling in 03072-da. Recheck earlier
indices for late survivors before registering the originals.

Receipt 00169 adds five more Danish repairs for 1,197 Danish.
Provisional original reads through 3164 and second reads through
patch 149 are recorded. Check registration of patches 147 to 149
before crediting them. Continue at 3165 and backfill late survivors.

Receipts 00170 through 00177 bring the verified totals to 1,269
Danish and 2,162 English. Both axes for 03072-da closed. Of 256
drafts, 147 had unanimous reviews and only 26 were selected unchanged.
One missed issue was a translated piano riddle relying on the English
double meaning of keys. The revised clue uses black and white teeth.
Patches 145 through 156 cover all 121 edits exactly once by index,
with second reads recorded. Check registration of 154 through 156
and rerun coverage_report da 3072 for the final yield. At handoff
03072-en still lacked the 31B logic journal. Begin English at 3072
as paired verdicts arrive.

## December 18 follow-up

Receipts 00178 through 00180 close 03072-da at 1,289 Danish and
2,162 English. Coverage accounts for 121 revisions with 83 selected,
17 requiring more editing and 21 model disagreements. With 26 unchanged
selections, the batch contributed 109 dialogues.

The fixed-request experiment now has separate repairs for the 11 Danish
and 12 English edit labels. Run anchored_repair read to inspect all
four turns, audit to resume unfinished axes, and register under the
verified/.writers lock only after checking no existing anchored_edits
receipt. Original holds and the lone previously clean example stay out.
The module verifies original seed and model artifacts before registration.

The 31B reader is still processing 03072-en. Blind first reads and
proposals for 3072 through 3113 are in early-en-03072.txt. Each
line is an index, action and note followed by pipe-separated pairs
of literal before and after text. Only transfer records for unanimous
survivors into notes.tsv and numbered patches once both axes have
finished. Every revision still needs a second read and independent
reviews. No blind proposal alone counts.

Receipt 00181 registered anchored_edits after all 23 second reads.
Eight Danish and twelve English selections passed, with three Danish
model disagreements excluded. This small, manually rewritten sample
supports repair of source-based comprehension turns. It does not
validate automatic acceptance. Totals are now 1,297 Danish and 2,174
English. The quota test suite passed 22 tests.

## Source expansion and blind review, December 18

After 03072-da and 02816-en the untouched queues contain 5,467
Danish and 6,202 English originals. Even accepting all of them would
leave gaps of 3,236 and 1,624 respectively against receipt 00181.
The first direct source batch uses unused families 30064 through
30071 per language. The assistant edited the source text and wrote
individual reader requests and follow-ups, including perspective
changes and dialogue. Both Gemmas still review both axes.
Use source_batch read, audit and register with the same numeric start
in each command. A batch spans eight indices per language and the next
start is 30072. Check the source text and reread the rendered turns
before writing source_<start>-review.txt. Register under the .writers
lock. Never change a module pinned by an existing receipt.

Blind reads in early-en-03072.txt extend through 3173. The provisional
queue from python -m scripts.dfm16_quota.early en 3072 checks the
replacement pairs, filters to currently unanimous rows and skips indices
already transferred to notes.tsv. It does not register rows. Original
admission still requires completed reviews and verified replay. The
quota tests including draft provenance and queue validation passed
32 tests.

Receipt 00182 selects three Danish and six English direct edits,
bringing totals to 1,300 and 2,180. One Danish item still needs an
edit after second read. Six other rows lacked unanimity, including
two Danish idiom verdicts missing after retry. Keep those excluded.
The first seven provisional survivors have moved to notes.tsv, six
with revisions in patch157. Continue transferring only unrecorded
survivors. Check the original shard again after both axes close.

## 03072-en first reads complete

All 256 English originals have independent first readings in
early-en-03072.txt, with 28 passes, 226 edits and two holds. The
first-reading file covers model vetoes as well as survivors. None of
the original passes count until the entire shard has been reconciled.
Receipts 00183 through 00193 bring totals to 2,287 English and 1,302
Danish, including English repairs through patch166. Check patches 167
through 169 for pending registrations. Continue transferring outstanding
survivors with the provisional queue and verify edit coverage against
the completed shard. The next fresh batch starts at 30080.

Source batch 30072 contributed two Danish and six English selections
in receipt 00188. Two English adaptations needed additional original
wording before the source overlap check passed. Across the two direct
batches, five of sixteen Danish and twelve of sixteen English were
selected. Two Danish second reads still requested editing. Of the
remaining nine excluded Danish dialogues, four lacked a valid 31B
idiom decision after retry. Do not equate every disagreement with
a defect in the story or count malformed votes as assent.

Receipt 00194 adds eleven English selections from patch167, bringing
the verified totals to 2,298 English and 1,302 Danish. Patches 157
through 170 account for 166 distinct edits in notes.tsv at this
checkpoint. All have second reads. Check 168 through 170 registrations
and use early en 3072 for the remaining survivors before registering
03072-en. The 31B logic journal had reached 207 of 256 with zero
missing verdicts among the first 207. Original passes remain uncounted.

## Blind English calibration, 2026-12-18

The pending 03072-en first reads above are now reconciled. Run
`python -m scripts.dfm16_quota.blind_report en 3072` to replay the
pinned votes for both axes against early-en-03072.txt. All 256
originals received independent editorial decisions before reconciliation.

| Both axes passed by | Ready | Needs editing | Hold |
| --- | ---: | ---: | ---: |
| All drafts before filtering | 28 | 226 | 2 |
| Gemma 4 31B | 28 | 220 | 2 |
| Gemma 4 26B-A4B | 26 | 205 | 2 |
| Both models | 26 | 201 | 2 |

Agreement retained 26/28 clean examples, but only 26/229 agreed
examples were ready as written. Both holds survived, including a leap
presented as a test of belief at 3305. Keep independent reads in place.
Editorial decisions here are assistant judgments. This shard measures
a selected draft population and includes style edits in the edit class.
Receipts 00195 through 00199 include patches 168–171 and the 26
originals, reaching 2,364 English and 1,302 Danish locally. Patch171
registration was retried after second-read labels were present.

Receipts 00200 and 00201 close patches 172 and 173. The command
`python -m scripts.dfm16_quota.coverage_report en 3072` found no
unregistered repair among the 201 requests. Of those, 175 were
selected, 16 still needed edits and 10 had review disagreement. The
shard contributed 201 dialogues including the 26 originals. Local
totals reached 2,387 English and 1,302 Danish. The sealed v2 mix is
unchanged. Blind Danish preparation in early-da-03328.txt covers
3328–3359 inclusive. Continue at 3360. None of these provisional
edits count before reconciliation, second reads and registration.

The Danish blind first reads now cover 3328–3391. Of 64, two
passed as written, 60 have provisional edits and two were held
(3349 and 3391). The early.parse replay checked the replacements
and follow-up structure. At 3380 the original gave the trolls the
wrong object to return. The revised quote repeats the exchange of
scales for marbles verbatim. Continue at 3392. The live 31B idiom
journal advanced from 63 to 85 rows during these reads. The 31B
logic votes are still pending, so none have entered the ledger.

## Danish output format trial and receipt 00202, 2026-12-18

Source batch 30080–30087 used individual requests and follow-ups for
eight new sources per language. The verified ledger selected seven
English and zero Danish. Local totals reached 2,394 English and 1,302
Danish. Of the Danish rows, two needed editorial work and six had
review disagreement. Four 31B idiom votes were invalid after retry,
but only 30086 had that as the sole obstacle. Continue new sources
at 30088. The sealed mix remains unchanged.

Across the first 3,328 Danish original reviews, 311 final 31B idiom
votes failed exact binary parsing versus three on logic. On 1,096
Danish patch reviews the corresponding counts were 26 and zero.
On source batches 30064, 30072 and 30080 combined the 31B idiom
failure count was eight of 24. A separate diagnostic replay with
`python -m scripts.dfm16_quota.idiom_trial` retained the same Danish
criteria and specified the exact one-word output in English. Both
models returned valid decisions on all 24. Across both models the
original idiom check agreed on six editorial passes and one edit.
The trial agreed on 16 passes and three edits. The A4B model changed
seven rejections to approvals, so the change affects selectivity too.
Keep trial votes separate from registration. The four editorial edits
are too few to establish reliability. No production prompt changes.

Blind Danish reads cover 3328–3455 inclusive. The early.parse replay
checked 119 provisional edits, five passes and four holds. Continue
at 3456. The 31B idiom journal reached 202 of 256 before logic review.

## Danish blind calibration, 2026-12-18

The early-da-03328.txt file is complete through 3583. The 256
independent first reads yielded eight passes, 242 proposed edits and
six holds. All replacements replayed with early.parse and passed the
structural filter used by linebatch. The completed idiom votes alone
agreed on 151 originals including six passes, 141 edits and four
holds. Forty 31B idiom votes were missing after retry. The language
check alone cannot distinguish editorial readiness. Run
`python -m scripts.dfm16_quota.blind_report da 3328` once the logic
votes are frozen. Use `python -m scripts.dfm16_quota.early da 3328`
to reconcile the remaining survivors before shard registration.

The first 24 provisional logic votes included a unanimous pass for
3349, the snowball revenge story. Preserve its editorial hold even
though neither model objected. Recheck using the frozen shard before
reporting final agreement. Patches 174 and 175 have second reads.
The revised 3343 is still marked edit because the description of
faded letters glinting remains awkward.

Receipt 00203 records the revised octopus story from patch174.
Totals reached 1,303 Danish and 2,394 English. Patch176 also has
second reads. Check registration of 175 and 176 before counting
their selections. Continue pending edits at patch177.

Receipts 00204 through 00206 add five, three and three Danish
dialogues from 175–177, reaching 1,314 Danish and 2,394 English.
The first 50 independent reads in early-en-03328.txt passed parse
with ten clean, 39 edits and one hold. Resume at 3378. The Danish
logic journal now also shows provisional unanimity for the bottle
projectile example 3391. Keep that hold through reconciliation.

Receipts 00207 and 00208 add seven and four Danish edits. Across
175–179 the ledgers contain 22 selections, five remaining edits
and three review disagreements. Verified totals through 00208 are
1,325 Danish and 2,394 English. The English blind file now covers
3328–3395 with 13 passes, 54 proposed edits and one hold. Resume
at 3396. The Danish logic review continues in the rolling worker.

Second reads for 180 and 181 are written. Check their registration
logs and continue with patch182. The revised 3426 still mixes two
dialogue quotation styles. Check typography across the whole story
when adding quoted dialogue to an existing draft.

Receipts 00209 through 00213 cover 180–184, with 19 selected,
three returned for editing and two excluded by review disagreement.
This brings verified local counts to 1,344 Danish and 2,394 English.
The blind English notes reach 3455 inclusive. Resume at 3456.
Danish 3451 about children diving toward a dark cave also received
provisional unanimity despite an editorial hold. In patch185 the
second read caught a question mark followed by a stray period in
3466 and mismatched dialogue quotes in 3459. Check both kinds of
error before submitting later edits. Structural validation alone
does not catch them.

Use `python -m scripts.dfm16_quota.proofread da 3328` or the
equivalent en command for punctuation warnings on reconstructed
edits before auditing. These are review hints only. It surfaced
seven Danish indices through 3583 and none in English through 3455.
The three affected Danish indices transferred to notes.tsv (3426,
3459 and 3466) were all independently returned for editing. The
two focused tests in tests/test_dfm16_quota_proofread.py passed.
English first reads now cover 3328–3455 with 22 clean, 103 edits
and three holds. Continue at 3456.

Receipt 00214 adds six from patch185, reaching 1,350 Danish and
2,394 English. Second reads for 186 and 187 are complete. Check
their registration logs and continue the Danish queue with patch188.

### Completed Danish reconciliation, 2026-12-18

The completed 03328-da replay supersedes the provisional counts
above for final admission. Both review axes passed for 174 drafts
on 31B (seven clean, 163 edits, four holds) and 166 on 26B-A4B
(six clean, 155 edits, five holds). The intersection comprised six
clean, 115 edits and four holds. Only six of the 125 unanimously
approved originals met the editorial standard unchanged. All four
votes also accepted the revised fox story at 3515 despite a key
already on the fox's collar and a reference to the fox still on
the bed without establishing it there. The patch189 ledger records
the editorial exclusion.

Receipts 00215–00222 include patches 186–192 and the originals.
`python -m scripts.dfm16_quota.coverage_report da 3328` found all
115 repair decisions registered across patches 174–192. Of these
84 were selected, 17 needed further edits and 14 had review
disagreement. With six originals this adds 90 from the shard.
Receipt 00222 brings local totals to 1,392 Danish and 2,394 English.
The sealed training mix remains unchanged.

English 03328 first reads are complete with 33 passes, 219 edits
and four holds. early.parse and proofread passed. The 31B reader
journal was still in progress at 39 rows. Begin at patch193 using
`python -m scripts.dfm16_quota.early en 3328` when both axes have
votes. Independent second reads remain necessary.

## Source batch 30088 and Danish first reads on December 18

Receipt 00223 adds five Danish and eight English dialogues from source
indices 30088 through 30095. Both benchmark scans and the CPU loader
completed. Local totals are 1,397 Danish and 2,402 English. These are
assistant editorial judgments with both Gemma reviewers, without human
native-speaker certification. Neither the sealed mix nor training changed.

The Danish idiom votes split on 30089, 30090 and 30093. The editor
independently flagged 30090 and 30093 for awkward expressions.
For the next fresh batch start at 30096. Blind Danish first reads in
`early-da-03584.txt` cover 3584 through 3629 inclusive, two passes and
44 proposed edits. The proofread check passed. Resume at 3630 and keep
these proposals out of the totals until reconciled and reviewed again.

## English 03328 reconciliation and Danish midpoint on December 18

Danish first reads reached index 3711 inclusive (128 rows, eight passes
and 120 proposed edits). Proofread passed. Resume at 3712.
English 03328 reader votes were verified. The logic review is ongoing.
Receipts 00224 and 00225 selected six and eight English repairs respectively.

English 3354 was an independent hold despite four provisional approvals.
Grief followed by a cliff jump with a fragile homemade glider warrants
contextual review. A retrospective keyword scan of the first two turns
in the 3,883 replay records through receipt 00224 paired cliff, ledge
or precipice terms and Danish equivalents with jump, leap or gliding
terms. The matches included puffins taking flight and a flame springing
up on a ledge. No comparable case was identified in the matches.
This narrow check has unknown recall and does not justify automatic
exclusion or replacing independent review.

Receipts 00226 through 00230 registered patches 195, 197, 196, 198
and 199, in that order. The totals at 00230 were 1,397 Danish and
2,460 English. Danish first reads continued through 3727 inclusive.
The English logic journal passed 134 responses.

`python -m scripts.dfm16_quota.risk_read en 3328 3584` now flags
3354, 3399 (drone in a crowd) and 3442 (diver ignoring warnings).
These rules were constructed from those same three blind holds.
All three had four provisional approvals. The Danish range 3584 to 3840
illustrates the ambiguity of these clues, including flowers springing
open near a rock. The tool only displays stories for review and has
no effect on admission.

## English 03328 closed and Danish 03584 first reads on December 18

Both frozen axes and `blind_report en 3328` show 254 approvals by
31B and 229 by A4B. Their intersection contains 228 rows. Only 28
passed unchanged. All four blind holds survived both judges, including
3537 with an unresolved crash during a storm. The keyword aid missed
that case. Use it for review prompts only.

Receipts through 00245 include the 28 originals and patches 193 through
213. `coverage_report en 3328` reconciled all 196 edits, with 154
selected, 33 still needing edits and nine review disagreements. Net
gain from the shard was 182 English dialogues. Edition replay confirmed
1,397 Danish and 2,584 English including the baseline. The sealed
training mix is unchanged. The quota suite passed 37 tests.

Danish 03584 blind notes are complete with 19 passes, 236 edits and
one hold. The proposals passed early.parse, proofread and a dry run of
the linebatch flag filter. Votes are still in progress. Resume at
patch214 when paired decisions arrive, using
`python -m scripts.dfm16_quota.early da 3584`. Reread every revised
dialogue and reconcile against frozen votes before counting it.

## Source repair trial on December 18

Receipt 00246 covers source indices 30096–30103 and adds two Danish
and eight English dialogues. Continue fresh sources at 30104.
`source_repair.py` allows one revised Danish batch per source batch
for edit or review-disagreement rows only. It checks the original
dialogue and source hashes against the registered ledger, applies
literal changes to the four turns, and assigns a new ID. Audit with
`python -m scripts.dfm16_quota.source_repair audit 30096` using the
appropriate batch number. Read the resulting drafts and supply separate
editor notes before registering with the same module's register command
under the verified directory's .writers lock. Review votes are fresh.
Receipt 00247 adds only 30102 from six revisions. Two revised idiom
verdicts were null on 31B after retry, both also had logic vetoes.
Do not infer that repeated edits alone will resolve low Danish yield.
Edition replay verified 1,400 Danish and 2,592 English. All 49 quota
tests passed. The training mix remains unchanged.

## December 18, first reads at offset 3584

Receipts 00248 through 00252 added 29 Danish dialogues from patches
214 through 218 after editorial rereads and paired model checks.
The cumulative local count is 1,429 Danish and 2,592 English. The order
of repair receipts follows completion, so use the folder field when
reconciling. The Danish logic review is still running. Neither full
original shard at this offset has been admitted.

The English first read in early-en-03584.txt has 36 passes, 216 proposed
edits and four holds across 256 rows. Replacement replay, proofread and
the draft flag check excluding compound and possible-cliffhanger passed.
These are assistant judgments pending model review and rereads of edits.
Check the full quoted sentence after editing. Adding a separate sentence
inside the replacement for a quoted span broke answer alignment on 3830
and 3832 during preparation. Both proposals were corrected before use.
The sealed training mix remains unchanged.

## Danish review at 3584 completed December 18

Supersedes the partial Danish counts above. The 256 independent first
reads gave 19 passes, 236 edits and one hold. On both axes 31B approved
223 and A4B approved 139. Both approved 121 including the hold, 110
edits and 10 passes. The models alone would have admitted the story
about stalking and captivity at 3718. Keep independent editorial review.

The coverage report for da 3584 reconciles patches 214 through 224
against every requested edit. Of 110 repairs, 68 were selected, 20
still needed editing and 22 had review disagreement. The group yielded
78 dialogues including the 10 originals. A trailing period after a
quoted question in 3734 led to an additional proofread warning for
closing quotation marks between terminal punctuation and a period.
The check found no such matches in 3,535 selected message records
through receipt 00255. All 50 quota tests passed.

Receipt 00259 added two Danish and five English source edits from
30104 through 30111. On the Danish idiom axis three 31B verdicts
remained missing after retry. All eight Danish stories passed both
logic votes. Receipt 00260 brought the local totals to 1,480 Danish
and 2,597 English with the last seven Danish edits from patch224.

Source repairs for 30088 produced no unanimous selections among three
revisions. The register command raises ValueError("selection") for an
empty result and writes no receipt. Preserve the audit journals.
The six Danish revisions for 30104 yielded three selections in 00261,
bringing local totals to 1,483 Danish and 2,597 English. Two missing
31B idiom votes and one A4B idiom veto account for the remainder.

## Source batch 30112 on December 18

Receipt 00262 added four Danish and seven English dialogues. Both models
approved Danish 30114 and 30119 on both axes despite independent edits
for an awkward singular and an inference about haste unsupported by the
Frisbee story. Both were withheld. Receipt 00263 added one of eight
Danish revisions from source batch 30080. Receipt 00264 added Danish
30114, 30117 and 30119 after revision and fresh review. The fourth
revision, 30118, retained an A4B idiom veto. The cumulative local count
is 1,491 Danish and 2,604 English. The next fresh seed offset is 30120.

First reads for Danish 3840 through 3907 inclusive are staged in
early-da-03840.txt with eight provisional passes and 60 edits. Replacement
replay and proofread passed. These have no admission status yet.

## English repairs at 3584 and source batch 30120 on December 18

Receipts 00265 through 00274 brought local totals to 1,498 Danish and
2,678 English. Source 30120 contributed five Danish and seven English
dialogues, plus two of three Danish revisions. The snowman revision
lacked a valid 31B idiom vote after retry. The next fresh offset is
30128. English patch225 through patch232 contributed 67 repairs.
Original English index 3589 passed both reviewers despite making a
step off a bridge into an abyss the route home. Keep the editorial hold.
Danish first reads through 3923 have replacement and flag checks.

## English review at 3584 completed December 18

Supersedes the partial English counts above. Of 256 first reads, 36
passed, 216 needed edits and four were holds. The 31B model approved
251 originals on both axes and A4B approved 240. Their intersection
of 236 included 32 editorial passes, 201 edits and three holds. English
coverage at offset 3584 reconciles all 201 edits in patches 225 through
243 with no omissions. Of those, 167 were selected, 26 retained an
editorial concern and eight had review disagreement. The group thus
added 199 English dialogues. Receipt 00286 gives local totals of 1,498
Danish and 2,810 English. The sealed mix remains unchanged. All 50
quota tests passed. Danish first reads through 3963 inclusive passed
replacement replay, proofread and draft flag checks, pending reviews.

Continue with [Danish title checks and subsequent receipts](dfm16-dialogue-review.md).
