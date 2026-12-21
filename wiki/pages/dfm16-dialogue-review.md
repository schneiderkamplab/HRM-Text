---
type: Runbook
title: DFM16 dialogue review from receipt 00287
description: Danish and English SimpleStories repairs, checks and accepted dialogue counts after receipt 00286.
tags: [dfm16, data-quality, multilingual]
status: draft
confidence: high
last_updated: 2026-12-18
---
# DFM16 dialogue review from receipt 00287

Continue the [bilingual quota runbook](dfm16-quota.md). Count verified
multi-turn dialogues separately toward 10,000 per language. The editorial
reads here are assistant judgments, without independent human validation.
Keep supplements local and separate from the sealed v2 mix.

## Source batch 30128 and Danish first reads, 2026-12-18

Receipts 00287 and 00288 add five Danish and eight English dialogues
on first review and one more Danish dialogue from three revised
candidates. All 16 first versions passed the assistant editorial read,
but three Danish versions lacked unanimous model approval. Keep the two
unresolved revisions excluded. Verified local counts are 1,504 Danish
and 2,818 English. The sealed mix remains unchanged. First reads for
Danish offset 3840 cover 180 rows through 4019 inclusive. Proposed edits
passed replacement replay, proofread and draft flag checks. These first
reads are pending model reconciliation and contribute zero to the tally.

## Danish title checks, 2026-12-18

Offset 3840 first reads now cover all 256. The initial 24 passes,
230 edits and two holds are superseded by 23 passes, 231 edits and
two holds after checking explicit title instructions. The advisory
check in proofread.py flagged 21 candidates. Five already had an
editorial veto after revision in patches 244 and 245. The other
16 received title prefixes before repair audit, including index 3865
whose provisional pass became an edit before original registration.
Longer opening anchors preserve the quoted first sentence when the
answer repeats it. Replay and draft checks passed. Receipts 00289
and 00290 added four and seven Danish repairs respectively, reaching
1,515 Danish and 2,818 English. Original votes are still in progress.

## Repairs through 00294, 2026-12-18

Patches 246 through 249 added 13, nine, 11 and five Danish dialogues.
The resulting local totals are 1,553 Danish and 2,818 English. The first
20 English reads for offset 3840 passed replacement and flag checks.
The title check distinguishes explicit naming from a supplied idea and
also recognizes English requests ending in “is the title”. It remains
advisory. The second editorial read of patch 251 caught an unnecessary
title repetition in 4006 and an agreement error in 3992. Keep both out.

## Danish offset 3840 reconciled, 2026-12-18

Of 256 originals, Gemma 4 31B approved 211 on both axes and A4B
approved 167. The 146 unanimous approvals included 12 ready as written,
133 edits and one hold. These are final editorial labels after the
title correction, which followed the initial blind reads. All 133 edit
indices were covered once by patches 244 through 255. Of those, 94
were selected, 16 still needed edits and 23 lacked model agreement.
Coverage reported no unregistered edits. Together with the 12 originals
this added 106 Danish dialogues. Receipt 00301 replay verified 1,610
Danish and 2,818 English. The first 64 reads of English offset 3840
passed replacement, proofread and draft flag checks. All 51 quota tests
passed. Retain independent review and keep rejected versions excluded.

## Source batch 30136, 2026-12-18

Receipt 00302 registered six Danish and six English dialogues after
assistant review and both model checks, reaching 1,616 Danish and
2,824 English. No receipt for revised_30136 is expected. Its two Danish
revisions had no eligible selection, so registration raised the empty
selection error. The mirror story retained a model veto and the monster
story had unanimous model approval but an ambiguous final hiding place
that failed editorial review. English offset 3840 first reads now cover
130 drafts through index 3969 inclusive. Replay, proofread and draft
flags passed. These provisional reads add nothing to the totals.

## English offset 3840 first reads, 2026-12-18

Of 256 first reads, 33 passed, 222 needed edits and one was held for
a severe tone mismatch. Proposed edits passed replacement, proofread
and draft flag checks. Through receipt 00314, patches 256 through 267
added 127 English repairs for local totals of 1,616 Danish and 2,951
English. Original registration and final coverage remain pending.

## English offset 3840 reconciled, 2026-12-18

This supersedes the pending state above. Gemma 4 31B approved 254
and A4B approved 221 originals across both axes. Of 219 unanimous
approvals, 29 were selected as written, 189 needed edits and one
was held. Patches 256 through 271 cover all 189 exactly once.
Coverage replay reported 169 accepted repairs, 18 editorial exclusions,
two model disagreements and no unregistered edits. This adds 198 English
dialogues. Cumulative replay through patch271 verifies 1,616 Danish and
3,022 English. Danish offset 4096 first reads cover indices 4096 through
4121 and passed replacement, proofread and draft checks. The review
worker continues on the remaining originals.

## Source families 30144 through 30151 (2026-12-18)

Receipts 00320 and 00321 add three Danish and seven English originals
and two Danish revisions. Local totals reached 1,621 Danish and 3,029
English. The two unanimous Danish approvals vetoed on first read
involved a newly sprouted tree implying a previous meeting and a broken
racket blamed on the wind. The revised racket story passed. The tree
revision still had a punctuation error before a dialogue attribution.
The other accepted revision made the raised drawbridge explicit in a
riddle story. Danish blind first reads now extend through 4171.

## Danish offset 4096 in progress (2026-12-18)

Blind notes and replacement checks cover 4096 through 4203 inclusive.
Receipts 00322 through 00325 for patches 272 through 275 selected
2, 3, 12 and 8 Danish repairs respectively. Local totals reached
1,646 Danish and 3,029 English. The originals await full shard replay.
Patch 276 has second reads recorded. The advisory Danish checks in
`python -m scripts.dfm16_quota.proofread da 4096` now flag a period
before a dialogue attribution, selected stray commas before *mellem*
and possible inconsistent start commas before *hvordan*. Both flagged
stories (4181 and 4189) were independently marked for further editing.
The latter warning also appears in the extracted answer. No warning
changes a verdict. The quota suite passed 52 tests.

## Danish offset 4096 complete (2026-12-18)

This supersedes the pending state above. Independent first reads found
16 clean originals, 238 needing edits and two holds. The 31B model
approved 215 across both axes and A4B approved 166. Of 148 unanimous
approvals, only nine passed as written. One hold (4318) placed a
character at a cliff edge in a storm for a request about a mildly sad
friend. Review emotional intensity against the intended audience even
when the ending includes help. The remaining 138 all have exactly one
repair in patches 272 through 286. Coverage replay found 92 selected,
28 review disagreements, 18 editorial exclusions and none outstanding.
This shard adds 101 dialogues. Edition replay through 00337 verified
1,722 Danish and 3,029 English locally. English blind reads through
4113 passed replacement, proofreading and draft checks. Neither the
sealed mix nor the reviewer threshold changed.

## English offset 4096 and source 30152 (2026-12-18)

Receipts 00338 through 00354 include two Danish and six English
dialogues from source batch 30152. Further revisions gained no
additional selections. Both English revisions passed editorial reading
but failed the A4B logic review. Keep the veto and check source term
overlap again after revision via `english_revision.py`.

Blind review of 256 English originals found 25 clean, 230 needing edits
and one hold. The 31B accepted all 256 and A4B accepted 224, including
the hold (4124, a knife ambush with no context for the betrayal).
Of those 224, 22 passed editorial reading as written. Patches 287
through 301 covered all 201 remaining edits. Coverage replay found 176
selected, six reviewer disagreements and 19 editorial exclusions.
The shard added 198 dialogues. Local totals reached 1,724 Danish and
3,233 English. The first 17 Danish drafts at offset 4352 have blind
notes. The sealed mix remains unchanged.

## Danish offset 4352 in progress (2026-12-18)

Blind notes through 4427 cover 76 originals. Patches 302 through 305
added 18 selections from 22 revisions in receipts 00355 through 00358.
Read the entire revision even when fixing only one sentence. At 4378
the landing made physical sense after editing, but the revision removed
the crew and retained a plural pronoun. At 4358 the continuation still
left an ambiguous relative clause. Neither passed editorial review.
The risk check caught a newly introduced thundercloud at 4397 before
the draft was written. A drum kept the reciprocal wish and sound joke.

## Danish offset 4352 calibration scope (2026-12-18)

Only the first 123 drafts, through 4474 inclusive, have independent
pre-vote notes. Among these 123, six passed editorial review, 116 needed
edits and one was held. Both models cleared 48 of them including three
clean originals, 44 edits and the hold. After the votes were available
I read the other 57 unanimous survivors directly. Do not treat this
second group as a blind sample of the entire shard. The complete
idiom votes include 38 missing 31B decisions compared with 17 at
offset 4096. Neither missing nor rejected votes authorize admission.

All 105 unanimous survivors have editorial decisions. Seven originals
passed, 97 have one revision each across patches 302 through 314, and
4474 remains held for unexplained distress on an exposed ledge. One
revision at 4492 depended on recognizing a capital I absent from the
inscription. The independent second read excluded it. Check literal
claims about quoted text even in otherwise coherent stories.

Coverage replay through receipt 00368 found 61 selected repairs, 19
review disagreements, 16 editorial exclusions, one duplicate and no
unregistered revisions. Including seven originals the shard added 68,
bringing the local book to 1,792 Danish and 3,233 English. English
pre-vote notes through 4367 passed the replacement, flag and
proofreading checks. No change to the sealed training mix.

## Source batch 30160 and English offset 4352 (2026-12-18)

The eight fresh families per language yielded three Danish and four
English selections on the first pass. All nine excluded dialogues had
one revision with a new editorial read and both model checks. Three
Danish and one English revision passed. The other five had reviewer
disagreements and remain excluded. English source overlap was rechecked
after edits. English revision 30163 is the first accepted entry from
`english_revision.py`. Preserve the code and notes pinned by its receipt.

The first 78 English originals at offset 4352 have pre-vote notes and
passed structural and proofreading checks. Patches 315 through 317
added 30 selections. Receipt 00374 recorded 1,798 Danish and 3,268
English including the fresh source additions. In further editorial
review check for body parts introduced by an edit that conflict with
a retained sentence, such as a mermaid with a tail being grabbed by
the ankle in 4401.

Receipt 00375 added nine English repairs from patch 318. Full edition
replay verified 1,798 Danish and 3,277 English. Independent original
notes through 4435 and patch 319 editorial decisions are recorded.

## English offset 4352 closed on 2026-12-18

All 256 originals received independent editorial notes. Of 16 clean
and 240 editable originals, both models passed 15 clean and 207
editable. The latter received one revision each in patches 315–330.
Editorial review still found 18 needing work and the models vetoed
five more. Coverage replay found no missing dispositions. The shard
added 199 dialogues including 184 repairs. Receipt 00388 replayed to
1,798 Danish and 3,437 English across the baseline and local additions.
The large gap between unanimous approval and editorial readiness
still rules out relying on the two model votes alone.

## Danish offset 4608 underway on 2026-12-18

Independent original notes cover 4608–4645 inclusive. Patches 331
and 332 added eight and four revised dialogues respectively, bringing
receipt 00390 to 1,810 Danish and 3,437 English. Editorial review
withheld 4615 because the revision introduced a pet death into a
young child's fog story. The two Maja diving openings at 4624 and
4627 illustrate how a shared first scene can survive exact duplicate
checks. The latter remains on hold. Original admission is still pending.

Receipts 00391–00394 added 4, 3, 7 and 3 Danish repairs from patches
333–336. The resulting totals are 1,827 Danish and 3,437 English.
Check the scope of wishes when revising endings. In 4652 the dog's
action remained within the wish, leaving its actual outcome unstated.
Repeated treasure-box reveals at 4658, 4660 and 4707 also warrant
cross-row comparison even when requests and characters differ.

Receipts 00395–00397 added 7, 4 and 7 Danish repairs from patches
337–339. Full replay verified 1,845 Danish and 3,437 English. Both
original review axes are complete for Danish offset 4608. Independent
notes cover 4608–4747 inclusive, reconciled through 4735. A new
advisory in proofread.py flags a possible stray comma before a second
verb with a shared subject. It caught the comma left by replacing
a relative clause in 4733, both in the story and its quotation.
The quota suite passed 57 tests. Votes and admission rules are unchanged.

## Danish offset 4608 closed on 2026-12-18

All 256 originals received independent notes (24 pass, 226 edit,
6 hold). The 31B approved 216, A4B approved 160 and both approved
138. Of those 138, only 17 passed editorial review as written. Four
were held and all 117 editable dialogues received one revision in
patches 331–346. Coverage found 87 selected repairs, 13 still needing
edits, 16 model disagreements, one duplicate and no missing decisions.
The shard contributed 104 accepted dialogues. Full replay through
00405 verified 1,902 Danish and 3,437 English. Local supplements
remain separate from the training mix.

For translated riddles, test whether the wordplay survives in Danish.
In 4769 the English catch-a-cold construction failed in Danish. The
replacement computer mouse and towel riddles passed both review axes
and the editorial reread. English 4608–4625 now have initial notes.

## English offset 4608 closed on 2026-12-18

All 256 originals received independent editorial notes (26 pass,
230 edit). The 31B approved 251, A4B approved 235 and both approved
231. Only 23 of those 231 were ready as written. Patches 347–364
cover all 208 remaining unanimous approvals. Of the revisions, 180
were selected, 21 still needed work and seven had model disagreement.
Coverage returned no missing dispositions. Full edition replay through
00424 verified 1,902 Danish and 3,640 English, a gain of 203 English.

Check new plot details on reread. In 4746 a shortcut added to finish
the rescue would have let the captive leave before the rescuer arrived.
For first-sentence quotations, separate any newly supplied title from
the sentence to avoid pulling it into the answer as happened in 4768.
Both revisions stayed out. Danish 4864–4895 have initial notes.

## Danish 4864 and fresh sources 30168 (2026-12-18)

Extended the blind Danish notes through 4953. Check safety in the actual
scene on reread. The tower in 4939 had a woman jump into darkness without
establishing any ability to fly. The proposed edit sends her down the
stairs and preserves the quoted view of the valley. In 4942 the proposed
edit explicitly sets underwater breathing inside a dream. Neither proposal
counts until the full review and registration steps succeed.

The next eight source families per language have four-turn editorial
reads in `source_30168-review.txt`. The English paintbrush story needs
evidence that Alex can identify the lost child's mother. The stone story
needs a more idiomatic question about the two figures. Keep the original
judgments separate from any follow-up edits. The Danish cloud story in
30174 explicitly allows uncertainty about the ending in its answer.

Receipts 00425–00429 take the local count to 1,920 Danish and 3,644
English. Fresh 30168 contributed 5 Danish and 3 English on first review,
then one further dialogue per language after revision. Danish repairs
365 and 366 contributed 4 and 8. Review through 4981 also exposed a
translated riddle whose English pun fails in Danish (4976). The proposed
replacement asks what has teeth but cannot bite, with a comb as the
answer. A correct quotation alone would miss a broken riddle.

Receipts 00430–00432 added another 5, 3 and 9 Danish repairs for
1,937 Danish and 3,644 English locally. Danish 4976 remained out.
Both logic checks and A4B idiom accepted the original, but 31B idiom
returned no usable decision on either attempt. Do not count this as
evidence of an explicit rejection by either model. Initial reads now
reach 5011.

## Repair calibration through receipt 00434 (2026-12-18)

Receipts 00433 and 00434 added 8 and 3 Danish dialogues, taking the
local count to 1,948 Danish and 3,644 English. For receipts 00000–00434
whose folder begins with `patch`, count ledger rows with `manual` and
`votes`. Require two pairs of literal accept votes for unanimity.

| Language | Revisions read | Unanimous | Still needed edits among unanimous | Editorial pass without unanimity |
| --- | ---: | ---: | ---: | ---: |
| Danish | 1,865 | 1,533 | 192 (12.5%) | 272 |
| English | 2,632 | 2,495 | 261 (10.5%) | 118 |

These are assistant rereads of targeted repairs in registered batches,
not native human error estimates or a random sample of initial drafts.
Missing decisions count as non-unanimous. Retain the editorial gate.
Examples caught on reread include 4900 (identifying everyone in an old
class photo without explanation) and 4901 (climbing broken masonry).

## Danish 4864–5119 complete (2026-12-18)

Receipts through 00442 bring local counts to 2,004 Danish and 3,644
English. All 256 originals had independent notes (22 pass, 227 edit,
7 hold). Across both axes 31B approved 181, A4B approved 165, and
127 had unanimous votes. Only 15 of those 127 passed as written.
Two were held, including the impossible raft in rapids. Patches 365–378
covered all 110 edit decisions exactly once. The coverage report for
`da 4864` found 81 selected after repair, 21 review disagreements,
8 still needing edits and zero missing. Net gain from this shard was
96. English first reads at the same offset have reached 4887.

## Supplemental reserve audit (2026-12-18)

`python -u -m scripts.dfm16_quota.reserve_screen` replays the original
source selection, held-family exclusions and immutable reserve before
screening. Of 918 Danish and 1,376 English reserve rows, the original
screen filters retained 825 and 1,358 respectively. Journals and filtered
decks live under `quota-01/reserve-screen/`. Their offsets are separate
from the primary decks. The two Gemma workers each run two requests
concurrently through the arbiter and replay the votes on completion.
The detached run logs to `/var/tmp/dfm16-reserve-screen.log`. Check the
live process and journal progress before resuming the same command.
This produces review candidates only. Before registration, reconcile
against the then-current edition, verify the reserve and votes again,
and require independent reads and fresh checks of any changes.
The partial-batch coverage test passed with the full quota suite (58 tests).

## Source families 30176–30183 (2026-12-18)

Receipts 00443–00445 add 7 Danish and 8 English, including 2 Danish
and 1 English revisions. This brings local totals to 2,011 and 3,652.
On Danish 30179 both models approved both axes despite an unclear
reference to the player who missed the earlier basket. On 30181
the advice after Luis spoke lacked attribution. Both repaired versions
passed fresh reviews. The revised 30182 Danish answer specified a male
friend where the photograph story left that open, so it remains out.
English 4864–4957 have first reads and proposed edits.

## English 4864–5119 through receipt 00464

On 2026-12-18 all 256 originals received independent editorial notes.
Both Gemmas approved 231, including 40 ready as written, 189 for
editing and two holds. The other 25 included five editorial passes.
Patches 379–396 recovered 161 of the 189. Another 21 needed further
editing and seven had reviewer disagreement. For example, 5084 still
put the fallen star beside the boy indoors despite a request to meet
on the roof. Coverage reported no unregistered edits. The 201 additions
bring the local cumulative counts to 2,011 Danish and 3,853 English
by edition replay. The sealed mix remains unchanged. Danish 5120–5142
have preliminary reads, including a hold for a storm rescue in 5137.

## Source batch 30184 through receipt 00467

On 2026-12-18 new source adaptations 30184–30191 added five Danish
and seven English dialogues initially. Revisions recovered Danish 30190
and English 30187. Danish 30184 still had reviewer disagreement and
the revision of 30188 introduced an ambiguous possessive before Maria
was introduced. Both remain out. Edition verification returned 2,017
Danish and 3,861 English. The next fresh start is 30192. Preliminary
Danish reads now cover 5120–5185. These proposed edits still require
the review and admission checks before they count.

## Through receipt 00477 on 2026-12-18

Edition replay returned 2,057 Danish and 3,868 English. Source batch
30192–30199 contributed eight Danish and five English initially, then
two English revisions. Revision 30195 still left the location of the
childhood memory ambiguous. Next fresh start is 30200. Danish patches
397–404 contributed 32 repairs. Preliminary reads cover 5120–5240.
The 5137 storm rescue received unanimous model approval but remains
on editorial hold. Patch 405 has second reads and is outside this count.

The advisory proofreading check now recognizes a possible extra comma
before a shared predicate beginning with *lagde*, including a sentence
after a question ending in a closing quote. On the Danish 5120 proposals
it flags 5203, 5215 and 5224, all independently excluded on reread.
The quota suite passed 58 tests. This warning does not change model
votes or admission rules.

Receipt 00478 registered all three repairs in patch 405, bringing the
local totals to 2,060 Danish and 3,868 English.

## Danish 5120–5375 through receipt 00493

On 2026-12-18 both models approved 123 of 256 originals. Independent
editorial reads marked 12 of these ready, 108 for editing and three
holds. The holds included the storm rescue, the prank by the rocks
and climbing a tree during high wind. Patches 397–419 recovered 79
of the 108. Twelve needed further editing, 16 had reviewer disagreement
and one was a duplicate. Coverage found no unregistered edits. The 91
additions for this group span several earlier checkpoints, including
32 repairs already counted at receipt 00477 and three at 00478.
Local cumulative totals are 2,116 Danish and 3,868 English.

A broad substitution inserted the title twice in 5308. The second
read excluded it and the new advisory repeated-heading check catches
it on the proposed text. The quota suite passed 59 tests. English
5120–5142 have first reads and proposed edits.

## English 5120–5375 completed on 2026-12-18

Receipts 00494–00514 add 193 English dialogues, bringing the local
counts to 4,061 English and 2,116 Danish. The two Gemma reviewers agreed
on 227 of 256 originals. Independent editorial review found 23 ready,
203 to edit and one hold for the hazardous kite chase. Patches 420–439
recovered 170, with 21 requiring further editing and 12 disagreements.
The coverage report matched every repair to its parent. Keep the second
read in place. A dangling modifier in 5329 attributed repair work to
the robot's eyes.

Danish 5376–5395 now have first reads. The advisory proofreader checks
irregular past tense and gender errors from these drafts and flags
“skeden” alongside spoon vocabulary. The selected story in patch371
correctly uses “skeden” for a sword sheath. Avoid global replacements.

## Danish 5376 onward on 2026-12-18

Receipts 00515–00518 cover patches 440–443 and add 21 repaired
dialogues, reaching 2,137 Danish and 4,061 English locally. First reads
extend through 5455. No original from this partial group is counted yet.
The assistant second read excluded 5432 because replacing a child's
disappearance with missing shells changed the central event too much.
The Danish advisory proofreader now flags repeated practice verbs,
three closely spaced uses of “lille” and “gav de ham en lille gave”.
It reproduced the findings on 5410, 5412 and 5414. The quota suite
passed 61 tests. These checks do not change votes.

Receipt 00519 adds four Danish repairs from patch444, reaching 2,141 Danish. Patch445 has second reads and awaits registration.

## Danish checkpoint through receipt 00525

Patches 445–450 added 18 Danish repairs, bringing the totals to
2,159 Danish and 4,061 English. Both review axes for group 05376-da
have completed. First reads cover indices 5376–5521. The proofreader
flagged “og så blev glasset” in 5471 as a possible shared predicate.
Here “så” is an adverb meaning “then”. The diagnostic now distinguishes
this construction from “og så et lys”. The quota suite passed 62 tests.

Receipt 00526 adds three Danish repairs from patch451 for 2,162 Danish. Patch452 has second reads and is under audit.

## Danish 5376–5631 completed on 2026-12-18

Through receipt 00539 the verified totals are 2,212 Danish and 4,061
English. Of 256 Danish first reads, 19 passed editorial review, 235
needed editing and two were held. The two models agreed on 137. Of
those, ten passed unchanged, 126 needed editing and one was held for
concealing chilies in food as revenge. Patches 440–463 yielded 86
accepted edits, 22 further edits and 18 reviewer disagreements. The
coverage report found no unregistered repairs. The 96 additions span
multiple checkpoints. Fifty came after receipt 00526.

The advisory proofreader now catches the stray commas in 5542 and
5615 and the missing question mark in 5612. The quota suite passed
63 tests. English first reads cover 5376–5395.

## English checkpoint through receipt 00546

English 5376–5467 have first reads. Patches 464–470 added 44 verified
English dialogues, bringing the totals to 4,105 English and 2,212
Danish. Holds include a makeshift raft in a dangerous current, an
unresponsive child left in snow and a capsizing presented as harmless
fun. Second reads also excluded ambiguous references introduced by
editing, including the mayor and Jose before the quote in 5413.

## English checkpoint through receipt 00551

Patches 471–475 add 34 verified dialogues for 4,139 English and
2,212 Danish locally. First reads now extend through 5523.
The second read excluded 5483 after an edit duplicated the end of
the requested quotation. The advisory repeated-fragment check finds
this case. Scanning 5,829 selected message records in the numbered
supplements through 00549 yielded one hit, an intentional Danish
parrot call in patch145. Keep the check advisory. The quota suite
passed 64 tests.

## English offset 5376 complete through 00563 (2026-12-18)

The blind read of 256 originals found 30 ready, 223 needing edits
and three holds. Both reviewers passed 244, including all three holds.
Only 29 of those 244 were ready unchanged. After the second read and
fresh votes, 167 of 212 repairs qualified, 33 still needed edits and
12 had reviewer disagreement. The coverage report found no missing
repair decisions. The shard adds 196 English dialogues across receipts
on both sides of 00551. Receipts 00552–00563 add 118 of those, bringing
local totals to 2,212 Danish and 4,257 English. Keep independent review
for now. For example, 5604 switched the object of a theft from a shield
to gold. The repair made lifting the shield trigger the trap. The
second read caught 5629 returning a notebook to shore while a character
underwater was still drawing in it. Danish blind reads resume at 5650.

## Danish offset 5632 complete through 00578 (2026-12-18)

Of 256 blind editorial reads, 21 passed unchanged. The two Gemma
reviewers agreed to accept 131 originals, including 11 of those 21.
Keep the other ten excluded pending independent adjudication. Of 120
edits, 81 qualified, 19 needed further editing and 20 had reviewer
disagreement. Coverage was complete for patches 487–500 and the
original shard. The 92 additions bring local totals to 2,304 Danish
and 4,257 English. The second read caught mixed quotation styles at
5797 and 5836, and a broken scale relationship at 5713. The latter
still had a child looking down at a giant stuck only up to his knees.

## English offset 5632 in progress through 00582 (2026-12-18)

Patches 501–504 added 43 English repairs, bringing local totals to
2,304 Danish and 4,300 English. The first 88 blind reads cover
5632–5719 inclusive. The transfer to notes currently ends at 5689.
Continue with patch505 using the remaining positive votes in the
blind notes. Original admissions await the full shard. The second
read flagged 5659 because it is unclear how a stone tablet in a cave
could split open in front of the friends after Alice left.

## English offset 5632 complete through 00599 (2026-12-18)

This supersedes the partial count at 00582. Blind editorial reading
found 40 of 256 ready unchanged. The two Gemma reviewers agreed on
230 approvals, of which 36 were ready unchanged. All 194 remaining
joint approvals received edits and a second read. Coverage reported
175 selected repairs, 11 still needing edits, eight disagreements
and no missing decisions. This makes 211 additions for the shard,
168 since 00582, bringing local totals to 2,304 Danish and 4,468
English. The four editor-only passes remain outside the selection.

At 5749 the initial proposed ending repeated the cue “were too many”.
The provisional hold attributed the failure to sentence boundaries
in error. Before shard registration the working notes were corrected
to edit, retaining a single cue and counting daisy petals instead.
Patch510 passed the structural check and all twelve edits qualified.
Keep checking cue uniqueness across the whole story after edits.
Danish offset 5888 has blind notes through 5907. No patch for that
offset has been submitted yet.

## Danish offset 5888, receipts 00600–00603

Patches 521–524 added 17 repaired dialogues, bringing the local
count to 2,321 Danish and 4,468 English. Original passes remain
pending shard registration. Blind reads cover 5888–5937 inclusive.
From 5938 onward the editorial pass uses the unanimous survivor
queue. Exclude this mixed shard from full blind calibration reports.

The second read caught a number mismatch in 5908 after changing the
gift to a single necklace but retaining “dem”. Check pronouns after
changing nouns even when all exact quote checks pass.

## Danish offset 5888 complete through 00614

The 256 drafts yielded 138 unanimous survivors. Only 17 qualified
unchanged. All 121 requested edits have one registered decision in
patches 521–534. The coverage report lists 105 selected, nine still
requiring edits and seven review disagreements. Net gain 122 since
00599, giving 2,426 Danish and 4,468 English. Keep editorial review
in place. In 6121 the proposed ending freed the dragon instead of
defeating it, so it failed the source fidelity read. In 6094 a
translated piano key riddle depended on English wordplay that
disappeared in Danish. Check riddles in the target language.

## English offset 5888 through receipt 00618

Patches 535–538 added 32 English repairs to reach 4,500 English
and 2,426 Danish locally. Original passes remain outside the count
until the full shard is registered. Blind notes and second reads
through 5939 include patch539, which is still pending at this
checkpoint. Next blind index is 5940. In 5923 changing the girl into
a mermaid fixed an underwater breath but changed the protagonist.
Keep this revision out and preserve the original character when
fixing such continuity errors.

## English offset 5888 complete through 00638

Blind review of all 256 drafts found 28 passes and 228 needing edits.
31B alone approved 254 including 27 passes, A4B approved 232 including
26 passes. Together they approved 230 including 25 passes. The three
editor-only passes stay outside selection. All 205 requested repairs
on unanimous originals have decisions across patches 535–557.
Coverage shows 168 selected, 23 still needing edits, 14 disagreements
and zero missing decisions. The shard adds 193 overall, including 161
since receipt 00618. Local totals are 4,661 English and 2,426 Danish.

The second read caught an orphaned pronoun after deleting the eye
closure in 6090, and a talking book asking a riddle that required
a silent book in 5991. Exact quotation checks cannot detect these.
The repeated fragment advisory at 6016 was an intentional repetition
of the subject at the boundary between dialogue and narration.
Danish 6144 has blind notes through 6153, with patch558 submitted.

Receipt 00639 adds three Danish repairs from patch558, reaching
2,429 Danish and 4,661 English. Blind notes and second reads now
cover 6144–6163. Patch559 is pending. Next Danish index is 6164.

## Danish 6144–6399 through receipt 00653

On 2026-12-18, coverage_report da 6144 confirmed 20 unchanged
selections and 122 edits from 142 unanimous candidates. Repairs
558–571 added 97 selections. Second reads left 14 needing edits
and 11 had review disagreement. No edit was missing a disposition.
Only 6144–6173 had blind notes, so exclude the shard from full
blind calibration. Local totals reached 2,543 Danish and 4,661
English. The sealed v2 mix is unchanged.

## English 6144 in progress

Receipts 00654–00656 add 20 English repairs from patches 572–574,
reaching 4,681 English. Blind notes and second reads cover 6144–6177
including pending patch575. The Harmony title advisory at 6148 is
a title-led prompt asking how the story goes. The revised performance
now has Maria sing a higher part alongside Lena. Next index is 6178.

## English repairs through receipt 00661

Receipts 00657–00661 add 29 English selections from patches
575–579, reaching 4,710 English and 2,543 Danish locally. Blind
reads include 6225. Second reads caught a modifier that placed
a hill inside a desk (6212) and a butterfly flying through a
caterpillar-sized loop (6217). Both stayed out.

On 2026-12-18 the advisory in proofread.py began comparing nearby
word repetitions in edited English story bodies against their
originals. Running python -m scripts.dfm16_quota.proofread en 6144
found streets (6185) and dress (6205), both independently held
on reread. Reciprocal waving (6198) also triggered it. Use these
as prompts for review only. The quota suite passed 65 tests.

## English repairs through receipt 00667

On 2026-12-18, patches 580–585 added 37 English conversations,
bringing local totals to 4,747 English and 2,543 Danish. Blind
notes reach 6287. The quote check caught an edit to the end of
the quoted sentence at 6247. Apply that replacement to both turns
before adding the ending with a longer story-only anchor.

The short-name advisory now catches the adjacent Jean giggled
and Jean grinned clauses at 6271. The earlier five-letter threshold
missed this. Common pronouns are excluded and the check changes
no votes. All 66 quota tests passed.

## English 6144–6399 through receipt 00679

On 2026-12-18, blind_report en 6144 found 40 of 256 originals
ready unchanged on editorial read. The 31B approved 254 including
39 of those, the 26B-A4B approved 237 including 38, and both
approved 235 including 37. Unanimity alone therefore selected
198 drafts needing editorial work. For example, 6289 had the
storyteller asking for another story instead of the listener.

Coverage_report en 6144 accounted for all 198 edits in patches
572–596. Rereads left 26 needing edits and seven had reviewer
disagreement. The 165 accepted repairs and 37 unchanged originals
bring the local totals to 4,863 English and 2,543 Danish. Receipts
00668–00679 account for the last 116 English additions. Danish
blind reads reach 6409, with patch597 submitted. Watch for
repeated words introduced by repair, including vandet in 6401
and igen in 6409. Both were withheld on reread.

## Danish 6400 in progress through receipt 00687

On 2026-12-18, receipts 00680–00687 (patches 597–604) added
29 Danish conversations, reaching 2,572 Danish and 4,863 English.
Blind notes cover 6400–6489. Patch605 is pending. Second reads
withheld 6463 because sølvfisk can suggest a household insect
where the intended transformation was into a silvery fish.
Prompt repairs for 6433 and 6434 are only proposals because
the originals did not receive unanimous approval. The repaired
request at 6478 removes the malformed word tænligt and the
vision now shows the flowers by the river where Emilie is found.

## Danish 6400 through receipt 00692

On 2026-12-18, patches 605–609 added 15 Danish selections,
reaching 2,587 Danish and 4,863 English. Blind notes and second
reads reach 6539 with patch610 pending.

A scan for U+0400–052F across 18,069 original rows in the two
quota decks found one occurrence, a Cyrillic small es embedded
in the word intended as lakridsgader (Danish 6525). Its corrected
proposal did not advance to repair review. No such character
occurred in the 6,938 records then in verified/*/selected/*messages.jsonl.
This check excludes the inherited baseline and does not detect
cross-language contamination within the Latin alphabet. The
proofreading advisory now warns about Latin and Cyrillic letters
in one word. All 67 quota tests passed.

## Danish 6400–6655 through receipt 00705

On 2026-12-18, blind_report da 6400 found 5 unchanged editorial
passes in 256 originals. The 31B approved 207 including all five,
the 26B-A4B approved 137 including three, and both approved 118
including three. Coverage_report da 6400 verified all 115 edits
across patches 597–621. Of those, 86 were selected, 15 still
needed edits on reread, 13 had review disagreement, and one
was a duplicate. The 89 selections bring the local totals to
2,632 Danish and 4,863 English. Receipts 00693–00705 add 45 Danish.

The clock riddle in 6602 used the English hands pun. Danish uses
visere. Despite the shorthand note in the receipt, the actual
repair uses the verb går for a clock that runs without going
anywhere. The quoted sentence was updated and both models accepted
the revision. English 6400–6409 have blind notes and patch622 has
second reads. Next English index is 6410.

## English review through 6429 on 2026-12-18

Receipt 00706 adds six English repairs from patch622, bringing the
local combined count to 4,869 English and 2,632 Danish. Blind notes
now cover 6400–6429. Patches 623–625 have second reads. Check their
registration logs before counting them. When adding a title before
a quoted opening or extending a quoted ending, include adjacent
story text outside the quote in the replacement key. Otherwise
the shared replacement also changes the exact sentence answer.

## Source batch 30200 and English review through 6489 on 2026-12-18

Receipts 00707–00718 include patches 623–631, source_30200 and
its two revision rounds. Local counts through 00718 are 2,639
Danish and 4,923 English. Blind notes reach English 6489 inclusive.
Patch632 needed a registration retry after the audits finished
before the second read was recorded.

Both models accepted every first version in source_30200 on both
axes. Editorial review held three of sixteen. In Danish the crow
now repeats its promise where the witnesses can hear it. The
sunflower edit still fails because the seeds for planting were
roasted. In English the forest storytelling evening is now a rare
event. Net yield including revisions was seven Danish and eight
English. Next fresh source index is 30208 in both languages.

The patch632 retry succeeded in receipt 00719, adding five English
for 4,928 English and 2,639 Danish. Next English index is 6490.

## English offset 6400 reconciled on 2026-12-18

Blind report across 256 English originals found 38 passes and 218
edits. Of 253 approvals from 31B, 37 passed editorial review.
For A4B that was 33 of 224. Unanimity left 223 approvals, only
32 ready without revision. Coverage report en 6400 verifies all
191 revisions across patches 622–633 and 639–641 and 644–656.
Of these, 167 were selected, 17 needed further edits and seven
had reviewer disagreement. Including the 32 originals gives 199.
Through receipt 00745 the local cumulative count is 5,070 English
and 2,666 Danish. Next English offset is 6656. Danish blind reads
cover 6656–6739. Patch636 registration succeeded on retry after
second reads. The working shell now waits for the notes file
before invoking commit_batch, with no delay in model requests.

Receipts 00746 and 00747 add six Danish edits, now 2,672 Danish
and 5,070 English. Danish notes reach 6749 inclusive. The second
read excluded 6748 because Lukas had both curly and straight
possessive apostrophes in the same story. The advisory Danish
proofreader now flags mixed use for a repeated name ending in
s, x or z. It reproduces this case. All 68 quota tests passed.

## Danish offset 6656 reconciled on 2026-12-18

Blind review of 256 Danish originals found seven passes, 248 edits
and one hold. Of 195 approvals from 31B, six passed editorial review.
For A4B that was four of 139. Both models approved 120, of which
only four were ready as written. Coverage report da 6656 confirms
all 116 revisions registered. Of these, 83 were selected, 17 lacked
unanimous model approval and 16 needed more editing. Including the
four originals gives 87 selections from this group. Receipts
00748–00764 add 54 Danish for 2,726 Danish and 5,070 English.
The next offsets are Danish 6912 and English 6656.

In 6880 a heading replacement matched a later occurrence of the
same opening words. The proofreader flagged the duplicate heading
and the second read excluded it. Include a longer unique anchor
in the replacement when a character performs the same action twice.

## English offset 6656 in progress on 2026-12-18

Blind reads through 6705 inclusive cover 50 drafts. Receipts
00765–00768 add 26 English repairs through 6695, reaching 5,096
English and 2,726 Danish. The original passes await shard reconciliation.
Both models approved 6704 despite a confrontation ending in a threat
without context or resolution. Keep it on hold. In 6680 the second
read confirmed the proofreader's shovel repetition warning. The
corresponding repetition in 6669 ("higher and higher") is idiomatic.
Keep these checks advisory.

Through 6725 inclusive, 62 of 70 drafts had unanimous approval.
The blind read passed nine of those, held one and requested 52 edits.
Receipts 00765–00771 selected 47 of those edits. Two needed more
editing, two lacked unanimous approval after revision and the duplicate
check excluded 6672 despite passing all four votes and editorial review.
Receipts 00769–00771 bring the totals to 5,117 English and 2,726 Danish.
Resume English at 6726. The nine original passes remain uncounted
until the offset closes.

## English reads 6726–6797 on 2026-12-18

Of 72 blind reads, 11 passed and 61 needed editing. Both models
approved 69 drafts including ten editorial passes. Receipts
00772–00777 added 45 repairs through 6787. Replay through 00777
confirmed 5,162 English and 2,726 Danish. Four revisions failed the
second read and two lacked unanimous votes. In 6761 the revised
party moved from behind an oak tree to an indoor floor without a
transition. Check scene continuity again after adding an ending.

Receipt 00778 selected seven more, bringing the verified totals to
5,169 English and 2,726 Danish. The second read excluded 6796 for
ambiguous pronouns. Resume at 6798. The original passes await
reconciliation after 6911.

## English offset 6656 reconciled on 2026-12-18

Blind review found 39 passes, 216 edits and one hold among 256.
31B approved 255 including all 39 passes. A4B approved 235 including
35 passes. Of 234 unanimous approvals, 35 passed as written, 198
needed editing and one remained on hold. Coverage report en 6656
matched all 198 revisions to their originals. It found 177 selections,
14 further edits, six review disagreements and one duplicate. This
gives 212 selections from the group. Receipts 00779–00789 added 113
English including the 35 original passes. Replay confirmed 5,282
English and 2,726 Danish. Next English offset is 6912.

Danish offset 6912 has blind reads through 6921. Four repairs
reached the second read. Receipt 00790 added three, with a missing
vote excluding 6913. Replay confirmed 2,729 Danish and 5,282 English.
Resume Danish at 6922.

## Danish reads 6922–6975 on 2026-12-18

Of 54 blind reads all needed editing. Both models approved 25
originals. Receipts 00791–00794 cover all 25 submitted revisions,
with 15 selected, six requiring further edits and four lacking
unanimous model approval. Totals reached 2,744 Danish and 5,282
English. Resume Danish at 6976.

The ordinary writer correctly rejected patch702 with no eligible
selection. Three revisions failed the second read and the other
three each had a negative vote. Running
`python -m scripts.dfm16_quota.paired_receipt patch702 patch705`
after both audits preserved the six negative decisions alongside
patch705 under receipt 00794. It replays both original vote sets
without new model requests, checks for previous registration and
repeated parents, and rejects eligible rows in the first batch.
Both batches are now sealed. The second supplied all seven
selections. All 72 quota tests passed.

## Danish reads 6976–7053 on 2026-12-18

Of 78 blind reads, 38 had unanimous votes. One original pass awaits
shard reconciliation. Receipts 00795–00801 match all 37 repair
indices exactly, with 26 selected, seven lacking unanimous approval
and four needing further edits. Replay confirmed 2,770 Danish and
5,282 English. Resume Danish at 7054.

Shortening a relative clause in 7045 left a stray comma before
“og råbte” in both the story and its quotation. The second read
excluded it. The advisory shared predicate check now catches both
turns and permits a new subject after the conjunction. All 72 quota
tests passed.

## Danish 6912–7167 closed on 2026-12-18

Receipts 00802–00812 bring the local totals to 2,813 Danish and
5,282 English. Across the complete Danish block, the blind read
found five clean originals, 250 edits and one hold. Of the 126
joint Gemma approvals only four were clean. All 122 other joint
approvals received repairs. The second editorial read excluded 17,
another 22 lacked joint approval and 83 were selected. The coverage
report found no outstanding repairs. Retain the editorial check
for physical continuity, including whether a recovered object
actually makes it home. The sealed mix remains unchanged.

## English review through 6999 on 2026-12-18

Receipts 00813–00821 added 49 English repairs through patch731,
bringing verified local totals to 5,331 English and 2,813 Danish.
The blind notes cover 6912–6999 inclusive. Patch732 has second
reads and is outside this count. Original passes await the full
block. Resume at 7000.

The advisory proofreader now flags mixed internal apostrophes
within a turn. It reproduced the three second-read exclusions
6940, 6962 and 6969, including one where the very same possessive
had two spellings. Surrounding single quotation marks do not count.
The quota suite passed 73 tests. Voting and admission rules are
unchanged.

## English 6912–7167 closed on 2026-12-18

Through receipt 00840, verified totals are 5,471 English and
2,813 Danish. Of 256 independent English judgments, 24 passed,
224 needed edits and eight were held. The two models agreed on
224 approvals, comprising 21 clean, 195 edits and all eight holds.
All 195 edits have receipts. Of these, 168 were selected, 19
failed the second read and eight lacked joint approval. Coverage
found no unregistered edits. The block added 189 English dialogues
including the original passes. Compare nearby plots during review.
Both judges approved 7019 and 7043 despite the same race stopping
for a fallen boy, and 7054 and 7057 both used Elias pursuing a
secret society through riddles. The later drafts stayed out.

Reserve screening finished. Replaying both axes with verify_votes
showed 508/825 Danish and 1,212/1,358 English joint approvals.
These need independent review and admission checks before counting.

Receipts 00841–00842 added eight Danish repairs. Edition replay
verified 2,821 Danish and 5,471 English. Blind Danish notes now
cover 7168–7191 and patch752 has second reads outside these totals.
Resume at 7192. Check germination timing as in 7181, where the
original kept children kneeling until sprouts appeared.

Receipt 00843 then admitted four patch752 repairs, reaching
2,825 Danish and 5,471 English.
