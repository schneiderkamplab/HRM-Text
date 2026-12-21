---
type: Runbook
title: DFM16 dialogue review from receipt 00844
description: Continued SimpleStories Danish and English editorial checks and verified admissions after receipt 00843.
tags: [dfm16, data-quality, multilingual]
status: draft
confidence: high
last_updated: 2026-12-18
---
# DFM16 dialogue review from receipt 00844

Continue the [previous dialogue review](dfm16-dialogue-review.md)
toward 10,000 accepted multi-turn dialogues per language. The
editorial reads are assistant judgments. Keep these local supplements
separate from the sealed mix.

## Danish review on 2026-12-18

Edition replay through receipt 00848 verified 2,841 Danish and
5,471 English. A targeted scan for 42 English past-tense verb forms
in all message turns found three Danish draft hits among 8,795
originals. Check context individually. Draft 5060 used English
“hugged” for holding ice, 7229 used “hopped” for “hoppede” and
8551 used “hugged sig vej” where “huggede sig vej” is idiomatic.
The last case is consistent with a Danish inflection error.
There were no matches in the 825 Danish reserve drafts or 2,886
Danish records returned by replay, including 45 single-turn rows
outside the quota. This narrow vocabulary check cannot rule out
other language mixing. The advisory in scripts/dfm16_quota/proofread.py
flags whole words without changing admission decisions.

Receipt 00849 added four Danish repairs with no further verb hits,
bringing local totals to 2,845 Danish and 5,471 English. The first
77 Danish drafts of the block have blind judgments. Continue at
7245. All 74 quota tests passed.

## Danish block 07168 on 2026-12-18

Receipts 00850 through 00865 brought the verified totals to 2,897
Danish and 5,471 English. The remaining blind reads through 7423
are complete. Running `python -m scripts.dfm16_quota.blind_report da 7168`
gave 12 passes, 243 edits and one hold across 256 unseen originals.
31B cleared 221 and A4B cleared 162. Of 147 joint approvals, nine
passed independent review unchanged, 137 needed edits and one was
held. Joint approval remains insufficient. For example, 7417 reused
dough from the floor. The edit keeps Buster's mishap and the dog-shaped
buns but has the children clean up and make fresh dough. Check repaired
texts again for new repetition, as in 7421 with two uses of “hver gang”.

The Danish proofreading advisory now also checks listed, titted,
raged, skvulped, passed, hundre, skulderne, bladrte and trøtte.
A scan through 00851 found 25 matches across 8,795 original drafts,
five across 825 reserve drafts and none among 2,895 replayed Danish
rows including 45 singles. Check prompts as well as stories. For example,
7259 needed “Mads listede ind” in the prompt. No automatic admissions
or exclusions follow from these warnings. All 75 quota tests passed.

Through 00868, `python -m scripts.dfm16_quota.coverage_report da 7168`
accounted for all 137 repairs. Of these, 98 were selected, 15 still
needed edits and 24 had reviewer disagreement. Together with the nine
unchanged originals this yields 107 of 256. Cumulative local counts
reached 2,920 Danish and 5,471 English.

## New sources and English review on 2026-12-18

Through receipt 00874 the local counts reached 2,925 Danish and
5,495 English. Batch source_30208 contributed three Danish and seven
English directly, then two Danish and one English after revision.
This makes five of eight Danish and eight of eight English for this
small group. English repairs 777 through 779 added 16 more. The
next unused source offset is 30216. Keep checking repairs for spatial
continuity and repeated information. In 7168, catching a cookie in
each hand made picking up the tray implausible. In 7192, the repair
introduced the same dog and car twice with indefinite articles.
Both were withheld on rereading.

The advisory in scripts/dfm16_quota/proofread.py also compares the
last three words of adjacent sentences, including Danish dialogue
ending in «. It reproduced the introduced “in the shade” echo in
English repair 7231. No matches in the original story turns of 8,795
Danish and 9,274 English drafts. This check is narrow and cannot detect
paraphrased repetitions. All 76 quota tests passed. Receipts through
00877 verified 2,925 Danish and 5,512 English. Blind English reads
have reached 7247 inclusive. Original passes remain pending until
all 256 drafts in the block have been reviewed.

## English block 07168 on 2026-12-18

All 256 originals have independent judgments. The blind report gave
33 passes, 222 edits and one hold. Gemma 4 31B approved every original
on both axes. A4B approved 231 on logic, 246 on reader quality and
224 on both. Of the 224 joint approvals, 31 passed unchanged, 192
needed edits and one was held. The explicit missing-title advisory
matched 60 of 256 originals including 56 joint approvals. Even if all
56 had needed only a title, there would still be at least 136 edits
outside that subset. Continue independent checks of story continuity
and prompt fit. In 7333 both models cleared a storm scene for a child
whose parent explicitly wanted to avoid intense storms. The edit
keeps the pirate ship but uses map drawing to motivate finding calm
water. Receipt 00893 included the 31 unchanged English passes.

Receipt 00894 brought local totals to 5,669 English and 2,925 Danish.
The English coverage report at offset 7168 found zero unregistered
repairs. Of 192 edits, 159 were selected, 29 needed further editing,
two had reviewer disagreement and two were duplicates. This gives
190 accepted dialogues from 256 original candidates. Danish blind
reads at offset 7424 have reached 7433 inclusive.

## Completion of original draft screening on 2026-12-18

The recovery worker finished at 09216-en/logic. Replaying both axes
with `s.old.build.verify_votes` for every shard in `scripts.dfm16_quota.screen`
confirmed four accept votes on 4,230 of 8,795 Danish originals and
8,296 of 9,274 English originals. Offsets from 7424 inclusive account
for 307 and 1,663 respectively, including rows already under review.
These are review candidates, never quota counts.

The Danish tail is dominated by title follow-ups. For 7168 through
7679, A4B's logic review cleared 63/189 title tasks and 317/323
quote or cite tasks. For 7680 through 8794 it cleared 246/1,084 title
tasks and 28/31 quote tasks. The changing task mix complicates any
comparison across offsets. Do not infer a quality collapse or dismiss
vetoes from these numbers alone. Prioritize fresh source adaptations
with more varied follow-ups for the remaining shortfall.

Receipt 00898 verified 2,939 Danish and 5,669 English. In 7460 the
original had a child share a home address with a game contact. The
revision moves play to the schoolyard. In 7462 a revision introduced
an extra comma before the shared predicate “fulgte”. The advisory
now reproduces this case. All 76 quota tests passed.

## Source batch 30216 and Danish proofreading on 2026-12-18

Source batch 30216 contributed four Danish and seven English dialogues
directly, then two Danish and one English after revision. Continue
fresh sources at 30224. Edition replay through 00904 verified 2,955
Danish and 5,677 English dialogues. A scan for a full stop immediately
inside and outside a closing quote found zero matches across the
original and reserve decks and 3,000 Danish plus 5,710 English
replayed records including singles. The pattern did occur in the
withheld repair 7498. The proofreading advisory catches it, exempts
the valid adverbial “og så skød de” in 7469 and flags the stray
comma in “Næste morgen klokken syv, begyndte” in 7516. Blind reads
through 7524 are complete. Receipt 00905 added six Danish repairs.

Receipt 00906 verified 2,962 Danish and 5,677 English. All 77 quota tests passed.

## Source block 30224 and Danish edits on 2026-12-18

Receipts 00907–00910 reached 2,977 Danish and 5,684 English.
Source block 30224 contributed seven per language plus one revised
Danish story. Both reviewers accepted the English picnic story despite
an unexplained cookie inside a sandwich. The revision hid the cookie
under lettuce, still inconsistent with the reveal. Neither version
counts. The Danish second read also caught a comma after “I lyset fra
lygten” in 7536. The proofreading advisory now checks this pattern.
All 77 quota tests passed.

Receipts 00911 and 00912 added six more Danish repairs, reaching
2,983 Danish and 5,684 English. Blind reads cover Danish through
7574 inclusive. Patch 812 has separate second reads. Original passes
in the unfinished 07424-da block are still outside the count.

## Danish 07424 completed on 2026-12-18

Through receipt 00919 the counts reached 3,020 Danish and 5,684
English. Only 7424–7594 were read blind in this block. From 7595
onward the editor read all unanimous survivors directly. Exclude
this mixed block from full blind calibration. Coverage replay for
07424-da found 120 survivors, nine accepted unchanged, one held and
110 edited. All 110 repairs have receipts. Of those, 72 were selected,
16 needed further editing, 21 lacked unanimous approval and one was
a duplicate. The block contributed 81 accepted dialogues.

Receipts 00920–00921 added 14 English repairs from the first 20
blind reads of 07424-en, reaching 5,698 English and 3,020 Danish.
The English proofreading advisory now flags the stray comma in
“emerged from the reeds, and told” in 7439 while excluding the
three-part list in 7438. All 78 quota tests passed.

## English block 07424 on 2026-12-18

Through receipt 00926, replay counted 5,733 English and 3,020 Danish
multi-turn records. A revision of 7491 split a supplied opening into
two sentences despite the request mentioning a first sentence. The
second read withheld it. The bilingual proofreading advisory catches
that pattern in prompt openings after a blank line. Scanning the first
turn of all 8,753 replayed dialogues yielded zero matches. The rule
is advisory because abbreviations can resemble sentence boundaries.
All 79 quota tests passed.

Receipts 00927–00928 added 14 English repairs. Replay confirmed 5,747
English and 3,020 Danish with zero matches for the opening check.
English blind reads now cover 7424–7517 inclusive. Original passes
remain pending until the block closes.

## Source block 30232 on 2026-12-18

After patch 827 and initial source block 30232, receipt 00930 reached
3,024 Danish and 5,765 English. The remaining main Danish queue from
7680 has 187 unanimous original approvals across five blocks. Even
before further editorial exclusions, the existing main queue cannot
supply the remaining quota. Continue fresh adaptations and reserve
review separately. In 30236 the Danish source adaptation supports
which hero names the villain but leaves open who recognizes the villain
first. The original follow-up was withheld for revision.

Receipts 00931–00934 reached 3,024 Danish and 5,790 English after
English reads through 7569. No revisions of source block 30232 were
admitted. No Danish revision received all four approvals. English
30236 passed review after revision but shared a nine-word span with
the registry. Before auditing fresh sources run
`python -m scripts.dfm16_quota.source_preflight START` to build the
block and compare family, normalized prompt and nine-word spans
against replayed exclusions and earlier rows in the block. The check
exits 1 for overlaps. Registration still checks the current registry.
Replaying 30232 reproduced the span “turned the map over and began
to draw the” in the unselected English draft. All 80 quota tests passed.

## Source block 30240 and English calibration on 2026-12-18

Preflight found no duplicate in block 30240. Initial admissions were
four Danish and seven English. Fresh review of revised text recovered
the remaining four Danish and one English. Both models originally
accepted a miniature hat growing with its wearer yet becoming
oversized. The editor kept the hat miniature in the accepted revision.

English 07424 had 25 editorial passes and 231 requests for changes
across 256 blind reads. Gemma 31B approved 254 including all 25
passes. A4B approved 234 including 24 passes. The intersection was
identical to A4B, so requiring 31B on this block did not remove
any of the 210 drafts needing edits among A4B approvals. This
comparison concerns originals only. Retain independent second reads
and both model audits on edits.

Receipt 00948 replay confirmed 3,032 Danish and 5,899 English.
07424-en contributed 24 originals and 177 repairs. All 210 repair
decisions are registered, including nine model disagreements and
24 second-read exclusions. The accepted original 7497 has mixed
apostrophes in the prompt. Scanning each message of all 8,931
multi-turn dialogues with the proofreading advisory found 144 English
messages with mixed internal apostrophes, including 21 opening
requests and 111 initial responses, and none in Danish. These are
message counts. Preserve sealed text. Check quotation consistency
across turns before any typography normalization in a derived release.

## Danish title requests through receipt 00958 (2026-12-18)

Receipts 00949–00958 bring the local totals to 3,099 Danish and
5,899 English multi-turn dialogues. The two Danish shards had 106
unanimous candidates in 512 drafts. These were editorial reads after
screening, so they do not estimate rejection accuracy. Run
`python -m scripts.dfm16_quota.coverage_report da 7680` and repeat
with 7936. Both returned empty unregistered lists.

| Offset | Unchanged | Held | Repairs tried | Repairs selected | Model disagreement | Second read excluded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 7680 | 7 | 0 | 45 | 25 | 17 | 3 |
| 7936 | 9 | 2 | 43 | 26 | 13 | 4 |

For title follow-ups check the title against the revised event and
any spoiler restriction. At 7964 the old title revealed the heart
shape. At 7965 the edit introduced two buttons but the ending still
referred to one. At 8129 moving the light source changed what the
cobweb appeared to cover. Keep checking the entire edited conversation.

## End of original Danish screen (2026-12-18)

Replay through receipt 00967 confirmed 3,144 Danish and 5,899 English.
The last three Danish offsets had no unregistered repairs in
`coverage_report`. The table uses the same categories as above.

| Offset | Unchanged | Held | Repairs tried | Repairs selected | Model disagreement | Second read excluded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 8192 | 5 | 1 | 31 | 13 | 16 | 2 |
| 8448 | 4 | 0 | 23 | 13 | 5 | 5 |
| 8704 | 3 | 0 | 14 | 7 | 7 | 0 |

Across the final five offsets, 28 of 187 unanimous candidates passed
unchanged and another 84 passed after repair. Further Danish growth
requires other sources or separately reviewed revisions. Reserve votes
alone confer no admission. The new proofreading checks cover examples
7896, 8012, 8231, 8533 and 8691, including subordinate word order and
a comma before a shared predicate. Scanning the 9,043 replayed dialogues
for those patterns returned no warnings. All 81 quota tests passed.

## Source batch 30248 and English work in progress (2026-12-18)

Receipt 00976 totals were 3,151 Danish and 5,947 English including
English repairs 856–861. Source batch 30248 added three Danish and
six English initially, then four Danish and one English after further
editing and new votes. The outstanding exclusions were Danish 30251
and English 30253. Danish 30250 received all four positive votes even
though Peter asked about the sandcastle before Lena actually described
it. The selected revision has her tell him first. This is a useful
temporal consistency case for reviewer development. Next unused
source offset is 30256. Continue the blind English file from index
7760. Register the unchanged passes only after completing the shard.

## English 07680 adjudication (2026-12-18)

This supersedes the partial progress above. All 256 originals now
have blind reads. Run `python -m scripts.dfm16_quota.blind_report en 7680`.
Of 224 unanimous machine approvals, 14 were clean, 207 needed edits
and three were held. The same read found three clean among the 32
vetoed originals. No veto was overridden. Receipts through 00995 cover
all 207 requested repairs (169 selected, 27 second-read exclusions
and 11 model disagreements). This adds 183 English including originals.
The English advisory now flags possible edit boundaries at 7860 and
7861, an article before a weekday at 7734 and repeated sentence starts
at 7808 and 7929. Repetition can be intentional, so read in context.
All 82 quota tests passed.

## Reserve editorial workflow (2026-12-18)

Replay through 00995 confirmed 3,151 Danish and 6,089 English.
`python -m scripts.dfm16_quota.reserve_edit read da 0` replays the
two original review axes and shows unanimous originals in the first
32-source window of the separate reserve. Start must be divisible by 32.
Record one ordered line per survivor in
`scripts/dfm16_quota/reserve_da_00000.txt`, using the early review
format with reserve indices. Run the same command with `audit` in
place of `read` to rebuild edits and run both Gemma models. Reread all
four revised turns and supply independent decisions on just the edits
in `reserve_da_00000-review.txt` in the standard language-prefixed
format. Then use `register` with the same language and start. Registration
owns the writer lock, rebuilds reserve provenance, checks both original
and revised votes, and applies the current registry exclusions. As with
other supplements, a window with zero selections cannot append a receipt.
Keep reserve and original deck indices separate.

Receipt 00996 added nine Danish (one unchanged and eight revised) from
13 original approvals. Three edits failed their second read and one had
model disagreement. The reserve editorial files, including the module,
are now sealed by the receipt. Test counts and later totals follow below.

### Reserve follow-up on 2026-12-18

Receipt 00997 added 14 revised Danish dialogues. Of 20 unanimous
original approvals, two were held and four further edits failed editorial
rereading. Locked replay confirmed 3,174 Danish and 6,089 English. The
quota tests passed (85) and lint was clean. Advisory Danish punctuation
checks now catch commas left before med and og lod after sentence
restructuring (reserve indices 33 and 60). These warnings do not decide
admission.

Before auditing a new reserve window run
`python -m scripts.dfm16_quota.reserve_preflight da 96` with its language
and start. This reuses the actual reserve edit checks and the four-turn
proofreader without writing drafts or contacting the arbiter. A replay
on Danish window 64 flagged only the stray comma before og lagde in 65,
also found on editorial reread. A clean check missed three other editorial
issues including the implausible handling of a hidden note in 68.

Receipt 00998 added 11 Danish repairs after the two model reviews,
editorial reread, exclusion checks and loader validation. Local totals
are 3,185 Danish and 6,089 English. The refactored proofreader passed
all 85 quota tests and lint. Next reserve window starts at 96.

### Danish reserve through receipt 01000 on 2026-12-18

Windows 96 and 128 each yielded 19 unanimous original approvals.
Receipts 00999 and 01000 added 14 and 15 dialogues respectively.
Four passed unchanged, 25 were repaired, six repairs needed further
editorial work and three others failed reviewer agreement. This is
a selected reserve sample. The four clean originals out of 38 provide
little support for accepting model agreement alone.

The proofreader now flags stikkede, snørrede and the nearby repetition
of blikket and blik observed in the café revision. All 86 quota tests
passed, with lint and formatting clean for the changed files. The next
Danish reserve window starts at 160.

Locked replay through 01000 confirmed 3,214 Danish and 6,089 English.
A scan of every turn of the 3,214 Danish dialogues found no matches
for the three new advisory patterns. This check covers those specific
forms only.

### Danish reserve windows 160 and 192 on 2026-12-18

Window 160 added 15 dialogues in receipt 01001. An edited riddle
still assumed keyboards never have words on their keys. Another story
switched from fried apples to apple porridge. Neither passed rereading.
In 192, a comma persisted before og markerede after a clause rewrite.
The advisory proofreader now covers that case and måblandet in 177.
The quota suite passed 87 tests, including a new diversity test.

Run `python -m scripts.dfm16_quota.diversity` under the registry writer
lock to replay the receipts and measure exact tracked name tokens in
the request and first answer combined. Each name counts at most once
per dialogue. This measure excludes follow-ups, counts mentions of
secondary characters and misses inflected tokens such as Idas. The
tracked lists differ between languages. Avoid inferring overall
diversity from their relative totals.

Receipt 01002 added 16 Danish repairs. Across both windows 29 repairs
and two unchanged originals qualified from 43 candidates. Eight edits
needed more work, three failed reviewer agreement and one was held.
Locked replay through 01002 confirmed 3,245 Danish and 6,089 English.
Of the Danish dialogues, 1,529 (47.1%) mention at least one of Mads
(423), Ida (414), Alma (291), Elias (269) or Lukas (255). Prefer other
names or unnamed characters when the source leaves that choice open.
English counts were Leo 403 and Elara 305 with 706 mentioning either.
Next Danish reserve start is 224.

### Danish reserve from 224 on 2026-12-18

Starting at 224, vary names introduced by the draft when already
repairing a story. Retain reader-supplied names and recheck all four
turns, especially quote cues. Window 224 added 14 in receipt 01003.

The Danish advisory proofreader now queries possible Norwegian
spellings such as Lykter in reserve prompt 236 (repaired to Lygter).
Checking the first two turns of the original and reserve Danish decks
found Lykten in original indices 4258, 4758, 8096, 8258 and reserve
233 plus Lykter at 236. This is a narrow spelling diagnostic. Shared
forms such as nå and hvisket are valid Danish and should not be used
as contamination evidence. The 88 quota tests passed.

Receipt 01004 added 12. Across the two windows 23 repairs and three
unchanged originals qualified, six edits failed rereading and one
failed model agreement. For these same 26 families, 20 original
request/story pairs mentioned a tracked name versus three after editing.
All three retained mentions were specified by the reader. Locked replay
confirmed 3,271 Danish (1,532 with tracked names) and 6,089 English.
No new Norwegian spelling warnings fired on any accepted Danish turn.
Next reserve start is 288.

### Danish reserve from 288 on 2026-12-18

All 16 originals in window 288 needed edits. Receipt 01005 added
13 repairs after rereading and both audits. The proofreader now
queries Sanden var tung, et dump brag (both in 310) and håndtegnet
tegning (320). The 89 quota tests passed. These checks do not detect
story logic errors such as following rising bubbles into a cave on the
sea floor (339) or a reward before a pearl is returned (346).

Receipt 01006 added 17 from 23 candidates in 320. Locked replay
through 01006 yielded 3,301 Danish and 6,089 English with no matches
for the three new wording checks. In 352, the initial passes missed
both listed in the request and Bagt i buskene in the response to 377.
The latter and the comma before med øjne som in 358 now have advisory
checks. A further garden fissure story was held for repetition and
the depiction of a child descending into unstable ground.

Receipt 01007 added 15. Across windows 288, 320 and 352 the 58
original approvals produced 41 accepted repairs and four unchanged
acceptances. Nine edits failed rereading, three failed reviewer
agreement and one original was held. Locked replay confirmed 3,316
Danish (1,538 with a tracked name) and 6,089 English. No matches for
the five new forms or the Norwegian spelling list across accepted
Danish turns. All 90 quota tests passed. Next Danish reserve start 384.

### Danish reserve 384 on 2026-12-18

All 20 unanimous original approvals needed editing. Four revisions
failed rereading, including a contradiction between separate worlds
and a shared robot city in 395. The quote check caught sentence
boundary or cue changes in 390, 400 and 413 before draft creation.
Advisory proofing now queries glitrede bække, spillet indlæste and
farede vild for contextual inspection. On the first two turns these
flagged reserve 394, 395 and 401 and original 944. The latter was
already marked for editing because of the past tense. All 91 quota
tests passed and lint was clean.

Receipt 01008 added 12 repairs. Four others failed reviewer agreement.
Locked replay verified 3,328 Danish and 6,089 English. The new verb
checks did not match any accepted Danish turn. The tracked name count
remained at 1,538. Next Danish reserve start is 416.

### Danish reserve 416 on 2026-12-18

Of 24 original approvals, one was clean, 22 were edited and one
was held for repeating the garden hole, oversized hats and visitors
from 224. Two repairs failed editorial rereading. Correcting the
compound in the title at 422 required changing both the request
and story while leaving the requested first sentence intact.

New wording warnings caught 416, 428, 430, 432 and 446 as well as
original 3535, 5715 and 5995. Restrict the krøllede papir warning to
the observed contexts after med or og. Unqualified matching also
flagged eight legitimate definite forms such as det krøllede papir
in the original deck. These are review suggestions only. All 92
quota tests passed and the edited files passed lint and formatting.

Receipt 01009 added one unchanged and 17 repaired dialogues. Three
other repairs failed reviewer agreement. Locked replay confirmed
3,346 Danish and 6,089 English. No new wording warnings matched any
accepted Danish turn. The five tracked names occurred in 1,539
Danish dialogues. Next reserve start is 448.

### Danish reserve from 448 on 2026-12-18

Receipt 01010 added 14 dialogues from window 448. Of 17 original
approvals, one passed unchanged and 13 of 16 revisions qualified.
Three failed editorial rereading. Window 480 had 23 candidates,
20 edits and three holds including another garden fissure portal.
The new contextual checks include den gyldnet, lå og solte, med et
blødt land på, mørnede lærred, rækkede ud and kæmpelizard. Original
4154 contained both the mixed-language compound and the incorrect
verb and was already marked for editing. Avoid treating krummer i
skægget as a general error because its suitability depends on the
character. The quota suite passed 93 tests and lint passed.

Receipt 01011 added 15 revised Danish dialogues. Four revisions failed
editorial rereading and one failed reviewer agreement. Locked replay
verified 3,375 Danish and 6,089 English with no matches for the new
wording checks on accepted Danish turns. The five tracked names appear
in 1,541 Danish dialogues. Next reserve start is 512.

## Danish reserve 512 through 607 on 2026-12-18

Receipts 01012 through 01014 added 11, 15 and 17 revisions. Of 62
unanimous original approvals, one was held and 61 needed editing.
Rereading excluded ten revisions, model agreement failed for seven and
one was a duplicate. Locked replay through 01014 verified 3,418 Danish
and 6,089 English. The five tracked names appear in 1,543 Danish rows.
The latest receipt SHA256 is
`1c5aee79f61fdc957d6f3f5788e9caf81cf690dd84c7f6ac3756a87f8bfbb849`.

Advisory proofreading now covers a skateboard on both wheels, standing
on fingertips, lyste som en fest and sneemandens from 540, 541, 554
and 572. No accepted Danish turn triggered these checks. All 94 quota
tests and lint passed. Review of the next 21 unanimous approvals in
608 through 639 found Mads in 20 stories. Only 621 omitted the name. Preserve requested names
and vary incidental names when editing. The mix remains sealed.

## Prompt and story names on 2026-12-18

Use `diversity.name_sources(rows, name)` on each reserve-screen JSONL.
Count a case-sensitive whole name once per story and check whether it
also appears in the initial user turn. Ignore quotation follow-ups.
This measures exposure, without proving who originally chose a name.

| Reserve | Drafts | Name | Also in request | Only in story of first two turns |
| --- | ---: | --- | ---: | ---: |
| Danish | 825 | Mads | 21 | 429 |
| English | 1,358 | Leo | 70 | 715 |
| English | 1,358 | Elara | 2 | 18 |

All 20 Mads hits among the 21 unanimous approvals at 608 were
incidental. Among the remaining 185 Danish reserve drafts before
filtering, 146 introduce Mads and three repeat it from the request.
Review individual contexts before changing names. These are draft
frequencies and do not estimate the accepted mix. New proofreading
checks caught bukkete in 620 and lugtede til røg in 628.

Receipt 01015 added one unchanged story and 15 revisions. One
original was held, two revisions needed more editing and two lacked
reviewer agreement. Locked replay verified 3,434 Danish and 6,089
English. Only one of the 16 additions contains Mads. The five tracked
names occur in 1,544 accepted Danish dialogues. No accepted Danish
turn triggered the new wording checks. All 96 quota tests passed.
Next Danish reserve start is 640. Receipt SHA256 is
`502cdda1f71ca420e5cf5de4ba494a765f57cf7fe7fdbf006f48649e953cecf2`.

## Danish reserve from 640 on 2026-12-18

Receipt 01016 added 15 of 19 repairs. Two failed rereading and
two lacked model agreement. Receipt 01017 added three originals
and 14 of 16 repairs. Rereading caught the implausible recognition
of ring initials in 675 and a new misspelling in 701. The cumulative
receipt totals reached 3,466 Danish and 6,089 English.

Proofreading now flags tegnebog in contexts that may mean a sketchbook,
two nearby occurrences of i hånden within a sentence, and lynnede.
Review in context because a wallet may be intended. The earlier edit
notes for 3495, 4967 and 6812 had already identified the drawing
context. The new cases came from draft 667 and revisions 646 and 701.
The 97 quota tests and lint passed.

Receipts 01018 through 01020 added 17, 14 and 16 dialogues,
respectively. Across those 64 unanimous approvals, four originals
and 43 edits were selected. Two originals were held, ten revisions
failed rereading and five lacked model agreement. Replay verified
3,513 Danish and 6,089 English. The existing listed inflection
warning matched 14 original and five reserve drafts, including
requests. There were no such matches in accepted Danish dialogue
turns through 01020. Do not infer the cause from a spelling error
alone. New contextual warnings include mørnegrøn, det glimtrede lys
and bamsetøj.

## Danish reserve complete on 2026-12-18

Receipt 01021 added nine revisions and excluded four on rereading.
Run `python -m scripts.dfm16_quota.reserve_coverage da` alongside
edition replay. It checks ordered source IDs against reverified votes
and one receipt per window. All 508 unanimous approvals from 825
screened drafts have decisions covering 26 windows. Only 24 were ready
unchanged (4.7%). Thirteen were held. Of 471 revisions, 347 were
selected, 83 needed further editing, 40 lacked model agreement and
one was a duplicate. The reserve contributed 371 accepted dialogues
(45.0% of screened drafts). The reserve reads were conditional on
model approval, so these results cannot estimate false negatives.
Continue independent review. The quota suite passed 99 tests.

Replay through 01021 verified 3,522 Danish, with 1,550 containing
one or more tracked names. The latest Danish wording checks and
listed found no accepted dialogue hits. English blind reads at
offset 7936 now cover 7936 through 7945. Receipt 01022 (patch880)
added six repairs. Two intact approvals await the original shard
receipt. Continue at 7946 with patch881. The next fresh paired
source window starts at 30256.

## Source window 30256 and English offset 7936 on 2026-12-18

The first preflight for 30256 detected two overlapping nine-word
spans in the fisherman's dream. The revised wording cleared preflight.
English edits retained 61–80% of source vocabulary using the pilot
overlap measure. Receipt 01025 selected six of eight per language.
The follow-up revision of the Danish skateboard story was accepted
after a new read and fresh votes. The fisherman still lacked reviewer
agreement. Keep that exclusion. The next fresh paired start is 30264.

Patches 881 through 884 selected 8, 4, 6 and 7 English revisions.
The reread rejected a blocked garden gate and the unexplained position
of a note across a fence. One revision lacked reviewer agreement.
Original approvals await complete shard reconciliation.

Both English revisions passed, giving seven Danish and eight English
admissions from source window 30256. Patch885 added seven English
repairs. The first 60 blind reads at English offset 7936 include
50 original unanimous approvals. Six passed editorial review intact
and await shard registration, one was held and 43 were edited.
Patches 880 through 885 admitted 38 of those 43 edits. Continue at
7996 with patch886. Locked edition replay through 01030 verified
3,529 Danish and 6,135 English. No mix rebuild.

## English offset 7936 reconciliation (2026-12-18)

Blind reads of 256 drafts yielded 23 passes, 228 edits and five holds.
Of 224 unanimous approvals, only 20 passed unchanged. Four were held.
Of 200 repairs, 166 passed, 26 needed more work on reread and eight
lacked reviewer agreement. Coverage found no unregistered decisions.
Patches 886–901 and the originals added 148 beyond receipt 01030,
bringing the whole shard to 186 admissions including patches 880–885.
Locked replay through 01047 verified 3,529 Danish and 6,283 English.
The original approvals remain insufficient for automatic admission.

At offset 8192 the first 18 blind reads yielded 13 unanimous
approvals. Three intact passes await shard registration. Patches
902 and 903 added five and three revisions through 01049. Repeated
Queen sentences and turning a lock instead of a key failed reread.
Continue at 8210 with patch904.

## Source window 30264 and English offset 8192 (2026-12-18)

Receipts 01050, 01052 and 01054 added five Danish and eight English
dialogues from 16 fresh sources. The first round selected two Danish
and seven English. Fresh votes and editorial rereads added three of six
Danish and the remaining English revision. One Danish garden scene
failed reread because Jean came outside without having gone inside.
Next paired start 30272.

Patches 904–909 added 3, 5, 8, 6, 7 and 6 English repairs. Across
8192–8265 inclusive there were 74 blind reads, 64 unanimous approvals
and 43 accepted repairs out of 55. Nine intact passes await completion
of the original shard. Resume at 8266 with patch910. At 8262 the
replacement expanded one handwritten word to four in both the story
and the exact quote. The second read excluded it. The advisory check
in proofread.py now catches both turns. All 100 quota tests passed.

Locked replay through receipt 01058 verified 3,534 Danish and 6,334
English. The new single-word check found no matches in the 9,360
dialogues under verified/*/selected/edition-messages.jsonl. That scan
excludes earlier baseline material. The sealed mix remains unchanged.

## English offset 8192 reconciliation (2026-12-18)

Of 256 blind reads, 25 passed and 231 needed edits. The 31B approved
250 including all 25 passes. A4B approved 225 including 22 passes.
Only 22 of 221 unanimous approvals survived unchanged. Of 199 edits
in patches 902–927, 159 passed, 30 needed further work on reread,
nine lacked model agreement and one (8261) was a duplicate.
Coverage found no missing decisions. This gives 181 admissions from
this window. Locked replay through 01077 confirmed 3,534 Danish and
6,472 English including the eight English admissions from fresh
source window 30264. The sealed training mix remains unchanged.

A stray comma before a shared predicate in the crab story at 8309
failed the reread. The advisory checker now includes “and tapped”
with regression tests for shared versus distinct subjects. The quota
suite passed all 100 tests.

At English offset 8448 the first 20 reads had 18 unanimous approvals,
two intact passes waiting for reconciliation, and 16 revisions.
Patches 928 and 929 each admitted six. Locked replay through 01079
confirmed 3,534 Danish and 6,484 English. Continue with 8468 and
patch930.

## Source window 30272 (2026-12-18)

First reads and dual reviews selected three Danish and five English
adaptations. Revisions added all three remaining English stories plus
the Danish dog and detective stories. The dog takes a nap rather than
using the translated idiom “fange en lur”. The detective now asks who
is in the garden because the door camera captured only a shadow.
Danish 30274 had both missing and negative votes, 30277 a missing
vote and 30279 a negative vote after revision. Keep all three out.
Receipts 01080, 01082 and 01083 cover these five Danish and eight
English admissions. Next paired start 30280.

Patch930 admitted five English revisions. Reread excluded 8468
(extra stop after a quoted question, also flagged by proofread),
8471 (repeated patterns) and 8477 (missing dialogue comma).

Patch931 admitted eight. Through 8487 inclusive, 40 blind reads
yielded 36 unanimous approvals. Four original passes await shard
registration. Of 32 revisions in patches 928–931, 25 were selected,
six failed reread and one lacked reviewer agreement. Resume with
8488 and patch932. Locked replay through 01084 verified 3,539
Danish and 6,505 English. No matches for the new “, and tapped”
check across 9,536 dialogues in verified/*/selected/edition-messages.jsonl.

## Source window 30280 and English offset 8448 (2026-12-18)

Receipts 01086 and 01088 selected six Danish and eight English
dialogues in total. The first round admitted three Danish and all
eight English. The fish fable passed both models but failed editorial
review because only the turtle checked for danger. The revised fish
spot a heron and postpone the race themselves. That version, the
garden key and the morning coffee revision passed. The boat riddle
and space mission still lacked reviewer agreement. Next paired
source start 30288.

The first 128 blind reads at English offset 8448, ending at 8575,
include 118 unanimous approvals. Thirteen intact passes await full
shard reconciliation, and 105 edits received fresh reviews. Resume
with 8576 and patch941.

Receipt-linked ledgers matched all 105 requested edits by index with
105 distinct parents. Of those, 85 passed, 17 failed editorial reread
and three lacked agreement. Locked edition replay through patch940
confirmed 3,545 Danish and 6,573 English. No mix rebuild.

## English offset 8448 completed on 2026-12-18

Supersedes the partial counts above. Across all 256 independent first
reads, 21 passed as written. Gemma 4 31B approved 253 and 26B-A4B
approved 239. Both approved 237, of which 20 passed editorial review
as written. The duplicate check excluded 8540, leaving 19 originals.

Run `python -m scripts.dfm16_quota.title_scope 8448` after coverage
reconciliation. It counts only exact insertions of a curly-quoted
requested title plus separator before the unchanged story, with all
other turns identical. Any additional change, even punctuation, goes
in the other bucket. At offsets 7680, 7936 and 8192 this accounts for
0/207, 2/200 and 6/199 repairs respectively. This diagnostic changes
no verdicts. The quota suite passed 101 tests.

Across patches 928–952 all 217 requested repairs are accounted for.
Only 12 changed just the title, all selected. Among the remaining 205,
174 passed, 28 needed further edits and three lacked reviewer agreement.
In particular, changing the cow's paint to a costume in 8621 left its
self-description inconsistent. Recheck all turns after safety edits.
The batch adds 205 admissions in total. Receipt 01108 records 6,693
English and 3,545 Danish locally, with no change to the v2 mix.
Resume at English 8704 and fresh bilingual source 30288.

## Fresh bilingual sources from 30288 on 2026-12-18

Receipts 01109–01110 added four Danish and seven English dialogues
from source_30288 and three Danish repairs. The single English revision
still had a dissenting vote and no selection. In Danish 30293, a new
question about the illustrator left the old answer starting with
“Den” without a clear reference to the planet. The reread excluded it.

Both Gemmas approved “Her nede!” in the unrepaired Danish 30290.
The revised call “Hernede!” passed. The new advisory check in
`proofread.danish_warnings` covers short calls with nede, oppe, inde
and ude, leaving longer constructions for contextual review.
Scanning all 9,744 selected dialogue rows in the numbered receipts
through 01110 returned zero matching calls. 102 quota tests passed.

Receipts 01111–01113 added four Danish and six English originals
from source_30296, then three Danish and two English revisions.
Locked replay confirmed 3,559 Danish and 6,708 English through 01113.
At English offset 8704 the first ten blind reads yielded eight
unanimous candidates, all edited. Patch953 added five under 01114,
bringing English to 6,713. Continue at 8714 and fresh source 30304.
These are local assistant-reviewed supplements. The mix is unchanged.

## English offset 8704 through index 8767 on 2026-12-18

Of the first 64 blind reads, 60 had unanimous original approvals.
Only 8729 passed as written and awaits shard registration. In
patches 953–958, 49 repairs passed, nine failed the second read
and one lacked reviewer agreement. At 8766 both models approved
the revised sentence where “they” could denote the robots or the
children. Check pronouns after expanding subjects during repairs.
Receipts 01115–01119 added 44 English beyond patch953, for
6,757 English and 3,559 Danish locally. Resume at 8768 with patch959.
Fresh bilingual sources still resume at 30304. No mix rebuild.

## English offset 8704 through index 8831 on 2026-12-18

This extends the first 64 reads above. Among 128 blind reads the
replayed Gemma votes agreed on 118 approvals. Only 8729 passed as
written and remains pending until full shard registration. All 117
requested revisions match distinct original IDs in patches 953–963.
Of those, 96 passed, 20 needed further editing and one lacked reviewer
agreement. The shared predicate warning correctly caught the stray
comma in “climbed the stone steps, and sat” introduced at 8786.
Receipts 01120–01124 added 47 English for 6,804 English and 3,559
Danish locally. Continue with 8832 and patch964. No mix rebuild.

## English offset 8704 through index 8895 on 2026-12-18

Of 192 blind reads, 178 had unanimous original approval. Only 8729
and 8887 passed unchanged and await full shard registration. In
patch968 the opening “Rita spotted” in 8881 also occurred inside
the quoted sentence, causing a second title prefix. The reread and
proofreading warning caught it, and votes split on both axes.
After correcting a failed early parse, rerun proofreading before
transferring notes. Wait for the last writer to exit before final
replay as the writer may still be initializing before taking its lock.

Receipts 01125–01129 added 48 English dialogues locally. Continue
with 8896 and patch969. Fresh bilingual sources resume at 30304.
No change to the training mix.

Final replay through 01129 verified 6,852 English and 3,559 Danish.
All 176 requested repairs matched distinct original IDs. Of these
144 passed, 30 needed editing and two lacked reviewer agreement.

## English offset 8704 full first reads on 2026-12-18

Supersedes the partial counts above. Across all 256 independent
reads, five passed as written. Gemma 4 31B approved 250, 26B-A4B
approved 240, and 236 passed both. All five clean originals were
among the unanimous approvals. In 8905, removing a reference to
Rita’s dreams left an unexplained “She” before the first mention of
her name. The second read excluded the repair. In 8930 the original
quote cue also needed updating when the sentence was rewritten.
Preflight and proofreading were rerun before transfer.

Receipts through 01134 account for all 231 requested repairs in
patches 953–972. Of these, 190 passed, 39 needed further edits and
two lacked reviewer agreement. Exact title insertions alone account
for 12 attempts and 11 admissions. Together with five unedited
originals this adds 195 English dialogues across the full shard,
51 beyond receipt 01129. Local totals are 6,903 English and 3,559
Danish. Next English offset 8960, patch973, fresh sources 30304.
No change to the training mix.

## Source 30304 preflight on 2026-12-18

The pinned English dangling-modifier heuristic flags “Upon entering
an old library, a boy felt a shiver” although the subject is correct.
The match was in the opening. Changing the ending had no effect.
The revision uses a finite clause and also completes the mystery
with sleeping stars. Leave the pinned gate intact and inspect the
matched clause before attributing failures to narrative structure.

Receipts 01135–01137 added five Danish and eight English local
dialogues. Three Danish and six English passed first review. All
seven exclusions received source-preserving revisions and full
reassessment. Both English revisions and Danish 30308 and 30309
passed. Danish 30310 still lacked agreement. Both models accepted
the revised 30307 and 30311, but editorial review excluded the
English-sounding interjection and filler before the king's question.
The follow-up at 30309 now asks who explains why Leo does not notice
Mia, avoiding the implication that Mia was unaware she hid herself.
Totals are 3,564 Danish and 6,911 English. Next fresh batch 30312,
English queue 8960 and patch973. The mix remains unchanged.

## Source 30312 on 2026-12-18

Receipts 01138–01139 added six Danish and seven English dialogues.
Three Danish and seven English passed first review. All six exclusions
received new edits and fresh votes. Danish 30313, 30317 and 30318
passed after revision. Danish 30314 and 30319 and English 30314
still lacked agreement. The English revision has no selection.
English 30317 moves the cliff dive into a dream and keeps the waking
observer on a bench. The Danish bell mystery now ties the night
journey to the first ferry to the foundry. Local totals are 3,570
Danish and 6,918 English. Next fresh batch 30320, English queue
8960 and patch973. The sealed mix remains unchanged.

## Source 30320 on 2026-12-18

Receipts 01140–01141 added seven Danish and seven English dialogues.
Both reviewers passed Danish 30324 and 30327 initially, but the
repeated endings needed editorial work. The revised 30327 passed.
The revised 30324 lacked idiom agreement. In English 30325 the
revision added a second action with the clouds without updating
the answer. Both logic reviewers rejected it and the editorial
read also excluded it. Recheck the scope of broad questions after
adding actions to a story. English 30320 now uses an imaginary
shower of stars in the town square after the fireworks risk flag.
Totals are 3,577 Danish and 6,925 English. Next fresh batch 30328,
English queue 8960 and patch973. The sealed mix remains unchanged.

## Source 30328 on 2026-12-18

Receipts 01142–01143 added seven Danish and seven English dialogues.
Four Danish and seven English passed first review. All five exclusions
received new edits and votes. Danish 30332, 30334 and 30335 passed.
Both models originally passed Danish 30331, but editorial review
flagged the unrestricted magic affecting everything the girl touched.
After limiting the ring to soil, idiom votes disagreed. English 30329
still lacked logic agreement after revision. Neither counts.
Local totals are 3,584 Danish and 6,932 English. Next fresh batch
30336, English queue 8960 and patch973. The sealed mix remains unchanged.

## Source 30336 on 2026-12-18

Receipts 01144–01146 added six Danish and eight English dialogues.
Five Danish and seven English passed first review. Both models
accepted Danish 30336 and English 30340 before editorial review
clarified speed entering bends and introduced the virtual wings
before the boy uses them. Both revisions passed. Danish 30337 and
30341 still lacked agreement after revision. Replay confirmed 3,590
Danish and 6,940 English. Next fresh batch 30344, English queue
8960 and patch973. The sealed mix remains unchanged.

## Source 30344 on 2026-12-18

Receipts 01147–01149 added six Danish and eight English dialogues.
Three Danish and six English passed first review. Both models
initially accepted Danish 30348 and 30350 before editorial changes
clarified who offered the date and improved the rainy street scene.
Both passed again, as did Danish 30346 and both English revisions.
Danish 30347 lacked a valid idiom vote and 30349 lacked agreement
on both axes. Replay confirmed 3,596 Danish and 6,948 English.
Next fresh batch 30352, English queue 8960 and patch973. The sealed
mix remains unchanged.

## Source 30352 on 2026-12-18

Receipts 01150–01152 added five Danish and seven English dialogues.
Five of nine revisions passed. Both models initially missed the bus
timing error in English 30352 and the missing prize in 30354. Edits
resolved both. Danish 30355 and 30358 still had repetition and
pronoun issues respectively. Danish 30356 and English 30353 lacked
agreement. Replay confirmed 3,601 Danish and 6,955 English. Next
fresh batch 30360, English queue 8960 and patch973. Mix unchanged.

See [later receipts](dfm16-dialogue-sources.md) from 01153.
