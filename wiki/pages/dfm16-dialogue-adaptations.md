---
type: Runbook
title: DFM16 dialogue review from receipt 01366
description: Source adaptations and editorial decisions for Danish and English SimpleStories after receipt 01365.
tags: [dfm16, data-quality, multilingual]
status: draft
confidence: high
last_updated: 2026-12-20
---
# DFM16 dialogue review from receipt 01366

Continue the [previous dialogue review](dfm16-dialogue-sources.md)
toward 10,000 accepted multi-turn dialogues per language. The local
totals include prior qualifying dialogues and verified supplements.
Editorial judgments are by the assistant. Each revision needs fresh
votes and a second editorial read. Keep the sealed mix unchanged.

## Source 30960

Receipts 01366–01367 added three Danish and seven English dialogues.
Three originals passed in each language. Four English revisions passed.
The second editorial read excluded English 30964 because moving cells
introduced ambiguity about the map. Danish revision registration raised
`ValueError("selection")`. Replaying `source_repair.reconcile([], 30960)`
confirmed zero eligible rows. Danish 30961, 30962 and 30966 had explicit
rejections, while 30963 and 30964 each lacked a required verdict. No
Danish revision receipt was issued. Coverage found no missing first
revision drafts through 904 reads per language. Replay verified 4,059
Danish and 7,526 English. Next source 30968, original English queue
8960. Sealed mix unchanged.

## Source 30968

Receipts 01368–01370 added five Danish and eight English dialogues.
Three Danish and five English originals passed. Revised Danish 30970
and 30974 passed, as did all three English revisions. Danish 30968
and 30972 lacked unanimous approval. The second editorial read excluded
Danish 30969 because changing the laundry reference to "vasketøj" left
"dem" without a clear plural antecedent. Coverage found no missing
first revision drafts through 912 reads per language. Replay verified
4,064 Danish and 7,534 English. Next source 30976, original English
queue 8960. Sealed mix unchanged.

## Source 30976

Receipts 01371–01373 added seven Danish and eight English dialogues.
Four originals in each language passed. Three Danish and four English
revisions passed. Danish 30983 lacked unanimous approval. The first
English 30983 edit failed the source or format check before audit.
Restoring the original ending and keeping the private log entry in a
fold of the map passed the check and both reviews. Coverage found no
missing first revision drafts through 920 reads per language. Replay
verified 4,071 Danish and 7,542 English. Next source 30984, original
English queue 8960. Sealed mix unchanged.

## Source 30984

Receipts 01374–01376 added seven Danish and eight English dialogues.
Four Danish and five English originals passed. Three revisions passed
per language. Revised Danish 30984 lacked unanimous approval. Before
audit, English 30985 replaced fireworks with a lit Ferris wheel and
a marching band. English 30991 localized the invitation to the castle
courtyard to remove a repeated nine-word sequence. No first revision
drafts were missing through 928 reads per language. Replay verified
4,078 Danish and 7,550 English. Next source 30992, original English
queue 8960. Sealed mix unchanged.

## Source 30992

Receipts 01377–01379 added two Danish and eight English dialogues.
One Danish and three English originals passed. Only Danish revision
30994 passed. Every other Danish revision had an explicit rejection,
including 30998 where the second editorial read found an ambiguous
mitten reference. All five English revisions passed. Before audit,
English 30997 replaced a repeated clock riddle with an envelope riddle
linked to the letter. Coverage found no missing first revisions through
936 reads per language. Replay verified 4,080 Danish and 7,558 English.
Next source 31000, original English queue 8960. Sealed mix unchanged.

## Source 31000

Receipts 01380–01382 added five Danish and seven English dialogues.
Two Danish and four English originals passed, plus three revisions
per language. Danish 31004 and 31007 and English 31006 lacked unanimous
approval. The second editorial read excluded Danish 31003 for repetition
and an abrupt transition from invitations to the meeting. Coverage
found no missing first revisions through 944 reads per language.
Replay verified 4,085 Danish and 7,565 English. Next source 31008,
original English queue 8960. Sealed mix unchanged.

## Source 31008

Receipts 01383–01385 added six Danish and six English dialogues.
Three originals and three revisions passed per language. Revised Danish
31008 and English 31010 and 31015 lacked unanimous approval. The second
editorial read excluded Danish 31012 for awkward phrasing in the final
sentence. English 31008 keeps Mia in the cabin while she helps locate
the injured wolf for the rescue team. Coverage found no missing first
revision drafts through 952 reads per language. Replay verified 4,091
Danish and 7,571 English. Next source 31016, original English queue
8960. Sealed mix unchanged.

## Source 31016

Receipts 01386–01388 added seven Danish and six English dialogues.
Two Danish and three English originals passed. Five Danish and three
English revisions passed. Danish 31018 and English 31019 and 31020
still lacked unanimous approval. The stage rocket now has a guide
line and a second line over a pulley. The caretaker and father have
distinct roles in the follow-up. Through 960 originals per language,
editorial review excluded 119 of 579 unanimously approved Danish
drafts and 173 of 848 English ones. Keep independent reads in both
languages. All eligible originals had a first revision draft.

## Source 31024

Receipts 01389–01390 added four Danish originals, three English
originals and two English revisions. English 31024 uses a forked
branch to retrieve the necklace from the bank. English 31029 replaces
repeated octave jumps with a surfing gesture. Danish revision
registration raised `ValueError("selection")`. Reconciliation confirmed
at least one explicit rejection on each of the four rows and a missing
verdict on 31029. The second editorial read also flagged 31026 for the
follow-up tense and 31031 for inconsistent sunset timing. No Danish
revision receipt was issued. Coverage found no missing first revisions
through 968 originals per language. Replay verified 4,102 Danish and
7,582 English. Next source 31032, original English queue 8960.
The sealed mix remains unchanged.

## Source 31032

Receipts 01391–01392 added three Danish and seven English dialogues.
English revisions 31035 and 31038 passed. The upside-down photograph
uses the reflection of a boat, and a chipped shell recalls a damaged
cup. English 31037 lacked unanimous approval. Danish revision
registration raised `ValueError("selection")`. Reconciliation found
missing verdicts on 31034 and 31035, explicit rejections on 31037
and 31039, and unanimous approval on 31036. The second editorial read
excluded 31036 because the repair refers to the backs of both halves
of a doll split at the hips and 31037 because the shadow's position
is inconsistent. No Danish revision receipt was issued. Coverage found
no missing first revisions through 976 originals per language. Replay
verified 4,105 Danish and 7,589 English. Next source 31040, original
English queue 8960. Sealed mix unchanged.

## Danish first-revision calibration through 31039

Run `python -m scripts.dfm16_quota.revision_votes` after completed
reviews. It includes batches without a selection receipt, joins both
vote files by draft ID and checks editorial labels against seed IDs.
A rejection takes precedence over a missing vote. These are review
outcomes before deduplication and any later edits.

Of 508 first revisions, 470 passed the second editorial read. Among
those, 224 had unanimous votes, 207 had an explicit rejection and 39
had only missing votes preventing unanimity. In 36 of those 39 cases
the first idiom vote was missing, in three the first logic vote.
Of the 38 editorial exclusions, 15 had unanimous votes. Keep the
editorial check and require complete reviews.

## Source 31040

Receipts 01393–01395 added seven Danish and eight English dialogues.
Preflight caught overlapping nine-word spans in the snowman opening.
The revised opening uses a stool to reach the snowman's nose. Six
Danish and seven English originals passed. Danish 31045 now shows
the shopkeeper operating the toy, and English 31046 tracks the jar
lid through the treasure hunt. Both repairs passed fresh review.
Danish 31046 still lacked unanimous approval. Coverage found no
missing first revisions through 984 originals per language. Replay
verified 4,112 Danish and 7,597 English. Next source 31048, original
English queue 8960. Sealed mix unchanged.

## Source 31048

Receipts 01396–01398 added seven Danish and eight English dialogues.
Four Danish and seven English originals passed. The second editorial
read excluded Danish 31055 for repeated route details and the phrase
“bundter bundet”. Three Danish revisions and the English fox story
passed. The revised fairy story now follows Saturday's move with a
Sunday phone call. Coverage found no missing first revisions through
992 originals per language. Replay verified 4,119 Danish and 7,605
English. Sealed mix unchanged.

## Source 31056 and first thousand adaptations per language

Receipts 01399–01400 added four Danish and eight English dialogues.
All English originals passed. Danish 31057 passed on first read and
31058, 31061 and 31062 passed after revision. The second editorial
read excluded 31059 and 31060 for unclear pronoun references. The
reviews of 31056 and 31063 lacked unanimity. Replay verified 4,123
Danish and 7,613 English. Next source 31064, original English queue
8960. Sealed mix unchanged.

Across source indices 30064–31063, the coverage report found no
eligible originals missing first revision drafts. Of the 603 Danish
and 884 English originals with unanimous approvals, editorial review
excluded 125 (20.7%) and 179 (20.2%) respectively. These are assistant
judgments on source adaptations, separate from the quarantine sample.
Counting selected language and index pairs across source, revised,
english_revision, missed_en, second_da, missing_da and idiom_edits
ledgers found no repeats. The series contributed 731 Danish dialogues
(478 originals and 253 repairs) and 922 English (705 originals and
217 repairs). These counts are included in the running totals.

## Source 31064

Receipts 01401–01402 added three Danish and six English dialogues.
Preflight detected two repeated spans in the clock riddle. The new
clue ties the clock hands to the town hall backdrop and curtain call.
Two Danish originals and the revised bird rescue passed. Editorial
review excluded revisions 31067 and 31069 for ambiguity about passing
the buoys and awkward word order in the football scene. Six English
originals passed. English revision registration raised
`ValueError("selection")`. Reconciliation confirmed one explicit
rejection on each of 31068 and 31070. No English revision receipt
was issued. Coverage found no missing first revisions through 1,008
originals per language. Replay verified 4,126 Danish and 7,619 English.
Next source 31072, original English queue 8960. Sealed mix unchanged.

## Source 31072

Receipts 01403–01404 added three Danish and eight English dialogues.
Three Danish and five English originals passed. The English sources
used Samuel four times. The owl kept that name and the other three
became Kit, Arthur and Jules. Editorial review flagged 31074, 31077
and 31078 despite unanimous English approval. All three passed after
editing and fresh review. Danish revision registration raised
`ValueError("selection")`. Reconciliation confirmed one explicit
rejection per revision, on idiom for 31073, 31074 and 31077 and
logic for 31076 and 31079. No verdicts were missing and no Danish
revision receipt was issued. Coverage found no missing first revisions
through 1,016 originals per language. Replay verified 4,129 Danish
and 7,627 English. Next source 31080, original English queue 8960.
Sealed mix unchanged.

## Source 31080

Receipts 01405–01406 added four Danish and six English dialogues.
Four originals passed per language. Revised English 31081 and 31084
passed. The second editorial read excluded 31083 because the call
comes from the grass before the birds land. English 31087 lacked
unanimous approval. Danish revision registration raised
`ValueError("selection")`. Reconciliation confirmed idiom rejections
on 31080 and 31084, logic on 31081 and both on 31086. No votes were
missing and no Danish revision receipt was issued. Coverage found no
missing first revisions through 1,024 originals per language. Replay
verified 4,133 Danish and 7,633 English. Next source 31088, original
English queue 8960. Sealed mix unchanged.

## Source 31088

Receipts 01407–01409 added six Danish and seven English dialogues.
Four originals passed per language. The second editorial read excluded
Danish 31088 for repeated prepositional phrases in the introduction.
Danish 31095 and English 31094 lacked unanimous votes. Coverage found
no missing first revisions through 1,032 originals per language.
Replay verified 4,139 Danish and 7,640 English. Next source 31096,
original English queue 8960. Sealed mix unchanged.

Comparing Danish original vote files for 30576–30831 and 30832–31087
(256 per group), first reviewer idiom rejections went from 20 to 18
while missing idiom votes went from 18 to 36. Second reviewer idiom
rejections went from 56 to 57 and logic rejections from 33 to 44.
The samples differ, so this does not establish a reviewer change.

## Source 31096

Receipts 01410–01411 added two Danish and eight English dialogues.
Five English originals and all three English edits passed. The diner
scene now ends with the return of a spare key, the fairy keeps a full
ribbon and Rita asks explicitly about taking her robot apart. Danish
revision registration raised `ValueError("selection")`. Reconciliation
confirmed explicit rejections on 31097, 31099, 31100 and 31102. The
first idiom verdict was missing on 31098 and 31099. The second read
excluded 31096 for inconsistent comma style despite unanimous votes.
No Danish revision receipt was issued. Coverage found no missing
first revisions through 1,040 originals per language. Replay verified
4,141 Danish and 7,648 English. Next source 31104, original English
queue 8960. Sealed mix unchanged.

## Source 31104

Receipts 01412–01414 added five Danish and seven English dialogues.
Four originals passed per language. The revised Danish fractions
story clarifies that the pupil feels she owes her friend a favor.
English revisions 31105, 31108 and 31111 passed. Danish 31104 and
31107 received idiom rejections. Danish 31111 and English 31110
received logic rejections. No revision votes were missing. Coverage
found no missing first revisions through 1,048 originals per language.
Replay verified 4,146 Danish and 7,655 English. Next source 31112,
original English queue 8960. Sealed mix unchanged.

## Source 31112

Receipts 01415–01417 added five Danish and eight English dialogues.
The English summer evening story uses a light show after preflight
flagged fireworks. Six English originals and both revisions passed.
Six Danish originals lacked the first idiom vote. Only 31113 passed
unchanged. Four revisions passed, including 31112 with a corrected
90-second midpoint for the three-minute route. The second editorial
read excluded 31115 for awkward wording about prints and 31118 for
repeated phrases. Danish 31116 lacked unanimous approval. Coverage
found no missing first revisions through 1,056 originals per language.
Replay verified 4,151 Danish and 7,663 English. Next source 31120,
original English queue 8960. Sealed mix unchanged.

## Source 31120

Receipts 01418–01420 added six Danish and five English dialogues.
Three Danish and four English originals passed. The editorial read
flagged the fountain angle, arcade sightline, spaceship warning and
cave lighting. Only the spaceship had unanimous approval among these
four. Revised Danish 31121, 31122 and 31124 and English 31125 passed.
The other five revisions each received one explicit rejection and
three accepts. All nine eligible originals have revision drafts.

For 31112 the 31B Danish idiom journal recorded six invalid responses
on both attempts. It gives the parsing error without the raw text.
Three initial 31120 Danish idiom verdicts were missing too. Neither
group counts as explicit rejection or approval. Replay through 01420
verified 4,157 Danish and 7,668 English. Next source 31128, original
English queue 8960. Sealed mix unchanged.

## Source 31128

Receipts 01421–01423 added five Danish and four English dialogues.
Two Danish and three English originals passed. Danish 31128, 31130
and 31131 lacked a 31B idiom decision. All eleven excluded originals
received revisions. Danish 31129, 31132 and 31135 and English 31129
passed after editing. The second editorial read excluded Danish 31131
for rushing the siblings off the rock and English 31133 for omitting
the visitor's request for help. Five other revisions lacked unanimous
approval. Coverage found no missing first revisions through 1,072
originals per language. Replay verified 4,162 Danish and 7,672 English.
Next source 31136, original English queue 8960. Sealed mix unchanged.

## Source 31136

Receipts 01424–01426 added five Danish and seven English dialogues.
Preflight caught nine-word overlaps in the echo riddle and the feather
discovery. Both passages were rewritten before audit. Three originals
passed per language. Revisions admitted Danish 31138 and 31139 and
English 31136, 31138, 31141 and 31143. Four other revisions lacked
unanimous approval, including the echo box after Lily's spoken farewell.

Through 1,080 original adaptations per language the editorial read
excluded 134 of 640 Danish and 198 of 947 English unanimous approvals.
These are assistant judgments. Coverage found no missing first revisions.
Replay verified 4,167 Danish and 7,679 English. Next source 31144,
original English queue 8960. Sealed mix unchanged.

## Source 31144

Receipts 01427–01429 added five Danish and eight English dialogues.
Preflight caught a repeated nine-word phrase about a falling star in
English 31146. The rewritten passage ties its arrival to Lena finishing
a question. Two Danish originals and five English originals passed.
All eight English originals had unanimous model approval. Editorial
review still required a playground setting for the final swing, a
demonstration of the wish's cost and clear distance from the petals.
All three English revisions passed. Danish revisions 31144, 31149 and
31151 passed, including a map whose arrow changes direction when held
upside down. The other three lacked unanimous approval. Coverage found
no missing first revisions through 1,088 originals per language.
Replay verified 4,172 Danish and 7,687 English. Next source 31152,
original English queue 8960. Sealed mix unchanged.

## Source 31152

Receipts 01430–01432 added eight Danish and eight English dialogues.
English 31157 initially retained only 45% of distinct source terms.
Restoring the faint voices gave Mia a reason to test for listeners
and cleared preflight. Four Danish and five English originals passed.
Five unanimous approvals required editorial changes, including moving
the butterfly into the requested flower bed. Danish 31158 lacked a
31B idiom vote and both logic reviewers rejected English 31153.
All seven revisions passed fresh reviews. Coverage found no missing
first revisions through 1,096 originals per language. Replay verified
4,180 Danish and 7,695 English. Next source 31160, original English
queue 8960. Sealed mix unchanged.

## Source 31160

Receipts 01433–01435 added five Danish and seven English dialogues.
Four originals passed per language. The editorial read excluded four
unanimous model approvals. Revisions admitted Danish 31164 after
aligning the question with the merchant's motive and English 31164,
31165 and 31166. The second read held Danish 31160 for repeated
sentence endings. Danish 31165 and 31166 and English 31161 lacked
unanimous approval after editing. Coverage found no missing first
revisions through 1,104 originals per language. Replay verified 4,185
Danish and 7,702 English. Next source 31168, original English queue
8960. Sealed mix unchanged.

## Source 31168

Receipts 01436–01438 added eight Danish and six English dialogues.
Five Danish and four English originals passed. Both models approved
the original pirate puzzle despite the implausible meeting of two
shadow tips. Revised English 31168 uses one tower's shadow reaching
the first of several painted stones. It passed along with English
31175 and all three Danish revisions. The second editorial read held
English 31169 for an unclear cooking location. English 31173 lacked
unanimous approval. Coverage found no missing first revisions through
1,112 originals per language. Replay verified 4,193 Danish and 7,708
English. Next source 31176, original English queue 8960. Sealed mix
unchanged.

## Source 31176

Receipts 01439–01441 added three Danish and eight English dialogues.
Preflight caught a repeated finish-line phrase in English 31179.
Two Danish and six English originals passed. Both English revisions
passed, clarifying the timing of the snore and the moving dragon tail.
Only Danish revision 31177 passed. Four other revisions had explicit
rejections, including 31180 with a missing vote too. Danish 31179 had
three accepts and a missing vote. All five remain excluded. Coverage
found no missing first revisions through 1,120 originals per language.
Replay verified 4,196 Danish and 7,716 English. Next source 31184,
original English queue 8960. Sealed mix unchanged.

## Source 31184

Receipts 01442–01444 added four Danish and eight English dialogues.
One Danish and four English originals passed. Initial registration of
revisions failed because English labels were appended to the Danish
file. Splitting unchanged labels by language and rerunning only
registration preserved the votes. All four English revisions and
Danish 31185–31187 passed. Four Danish revisions received explicit
rejections, including both editorial exclusions 31188 and 31190.
Only 31188 also had a missing verdict. Coverage found no missing
first revisions through 1,128 originals per language. Replay verified
4,200 Danish and 7,724 English. Next source 31192, original English
queue 8960. Sealed mix unchanged.

## Source 31192

Receipts 01445–01447 added six Danish and seven English dialogues.
English 31197 needed a repeated nine-word phrase rewritten before
audit. Three Danish and five English originals passed. Both models
approved all six editorial exclusions on originals. Checked matching
language and ID order across edits, audited drafts and review notes
before registering the revisions. Danish 31192, 31193 and 31199 and
English 31193 and 31195 passed after editing. Danish 31195 lacked
unanimous approval. The second read held Danish 31197 for changing
the notebook to papers and English 31197 for repeated sentence starts.
Coverage found no missing first revisions through 1,136 originals per
language. Replay verified 4,206 Danish and 7,731 English. Next source
31200, original English queue 8960. Sealed mix unchanged.

## Source 31200

Receipts 01448–01450 added five Danish and eight English dialogues.
Two Danish and four English originals passed. Five of six editorial
exclusions had unanimous model approval. All ten revisions passed
the second editorial read. All four English revisions and Danish
31200, 31203 and 31205 passed fresh model reviews. Each of the other
three Danish revisions received one explicit rejection. Coverage
found no missing first revisions through 1,144 originals per language.
Replay verified 4,211 Danish and 7,739 English. Next source 31208,
original English queue 8960. Sealed mix unchanged.

## Source 31208

Receipts 01451–01453 added five Danish and five English dialogues.
Four originals in each language passed. Three of five editorial
exclusions had unanimous model approval. Danish 31213 and English
31210 passed after editing. The second editorial read held English
31214 for an unexplained change in who pedals, despite unanimous
approval. Five other revisions received explicit rejections, with
a missing vote too on Danish 31214. Coverage found no missing first
revisions through 1,152 originals per language. Replay verified 4,216
Danish and 7,744 English. Next source 31216, original English queue
8960. Sealed mix unchanged.

## Source 31216

Receipts 01454–01456 added three Danish and six English dialogues.
English 31223 initially retained 44% of distinct source terms and
passed preflight after restoring the reason for the new letter and
more of the reply. One Danish and four English originals passed.
Danish 31217 and 31223 and English 31220 and 31223 passed after
editing. The second editorial read held Danish 31219 and 31220 and
English 31218, the last despite unanimous model approval. Four
other revisions received explicit rejections. Coverage found no
missing first revisions through 1,160 originals per language.
Replay verified 4,219 Danish and 7,750 English. Next source 31224,
original English queue 8960. Sealed mix unchanged.

## Source 31224

Receipts 01457–01459 added six Danish and seven English dialogues.
Two originals in each language passed. Editorial review held seven
unanimous model approvals, including the river riddle whose daily
routine did not fit a first-time visitor. Four Danish and five English
repairs passed. The English puzzle revision still suggested that an
invisible child had lost his sight. Totals reached 4,225 Danish and
7,757 English. Sealed mix unchanged.

## Joint registration for future windows

After both first revisions have been audited and reread, use
`flock data/dfm16/quality-revision/quota-01/verified/.writers python -m scripts.dfm16_quota.bilingual_receipt 31240`
for a new bilingual window with both sets of labels. This replaces
two separate register calls for that window. The standard supplement
writer performs a single full replay, checks each language through
its existing reconciliation function and records both streams in
`revised_pair_31240`. Keep separate registration for a single language.
The joint stream reproduced all 12 preselection records from 31224
including votes and editorial notes on a read-only comparison.
All 136 quota tests passed. No joint receipt issued through 31232.

## Source 31232

Receipts 01460–01462 added four Danish and six English dialogues.
Three Danish and one English original passed, followed by Danish
31236 and five English repairs. The second editorial read held
Danish 31232 despite unanimous model approval and English 31236
for revealing the watcher early. Coverage through 1,176 drafts
per language found no missing first revisions. Of unanimous approvals,
158/697 Danish and 229/1,026 English needed further editorial work.
Replay verified 4,229 Danish and 7,763 English. Next source 31240,
original English queue 8960. Sealed mix unchanged.

## Source 31240

Receipts 01463–01464 added six Danish and seven English dialogues.
Three Danish and four English originals passed. The first combined
receipt recorded nine separate repair decisions and selected three
per language. Danish 31243 and English 31240 still needed editing,
and Danish 31240 had reviewer disagreement. Replay verified 4,235
Danish and 7,770 English. The sealed mix remains unchanged.

## Source 31248

Receipts 01465–01466 added four Danish and eight English dialogues.
Two overlapping nine-word matches on English 31255 were removed
before audit by letting the girl speak her wish. Two Danish and five
English originals passed. Repairs added Danish 31248 and 31253 and
all three English edits. Danish 31251 mentioned only larvae despite
a request for butterflies, and 31254 lacked an idiom vote. Coverage
found no missing first revisions through 1,192 drafts per language.
Replay verified 4,239 Danish and 7,778 English. Next source 31256,
original English queue 8960. Sealed mix unchanged.

## Source 31256 and quoted replies

Receipts 01467–01468 added seven Danish and six English dialogues.
Three Danish and four English originals passed, followed by four
Danish and two English repairs. Unanimous reviewers missed extra
narration after the requested line in Danish 31259. Its repair passed.
English 31256 still compared race times over unspecified distances.
Danish 31261 and English 31258 had explicit reviewer disagreement.

Run `python -m scripts.dfm16_quota.line_scope` for selected packets
or pass draft JSONL paths to flag extra text after quotes and replies
absent from the story. This advisory detected the original 31259 issue
and cleared the correction. Among 183 Danish and 206 English selected
source line tasks, eight nonliteral flags were valid after reading
the requests, including omitted narration and an invented line.
All 141 quota tests passed. Coverage found no missing first revisions
through 1,200 drafts per language. Replay verified 4,246 Danish and
7,784 English. Next source 31264, original English queue 8960.
Sealed mix unchanged.

## Source 31264

Receipts 01469–01470 added two Danish and eight English dialogues.
Danish 31265 needed a nine-word overlap removed before audit.
One Danish and five English originals passed. Repairs added Danish
31267 and all three English edits. Five Danish edits received an
idiom rejection and one lacked a verdict. The line check flagged
no replies. Replay verified 4,248 Danish and 7,792 English.

## Source 31272

Receipts 01471–01472 added seven Danish and five English dialogues.
English 31277 needed a nine-word chest discovery phrase replaced.
Five originals per language passed. Danish repairs 31274 and 31279
passed. English 31272 still had ambiguous speaker changes despite
unanimous model approval. Three repairs received explicit rejections.
The quotation check found no line-answer flags. Coverage found no
missing first revisions through 1,216 originals per language. Replay
verified 4,255 Danish and 7,797 English. Next source 31280, original
English queue 8960. Sealed mix unchanged.

## Source 31280

Before this window, 605 Danish first revisions passed editorial
review. Among these, 151 passed logic but received an idiom rejection
and 44 passed logic with a missing idiom vote. Only 58 passed idiom
with a logic rejection. Counts use the two axes separately, treating
an explicit rejection as decisive within an axis.

Receipts 01473–01474 added five Danish and seven English dialogues.
One Danish and four English originals passed. Repairs added four
Danish and three English. Both models approved both 31282 repairs
but the Danish phrasing and the English transition from drummers to
guards still needed work. Danish 31283 and 31285 failed model review.
No line flags or missing first revisions through this window of
1,224 originals per language. Replay verified 4,260 Danish and 7,804
English. Next source 31288, original English queue 8960. Sealed mix
unchanged.

## Source 31288

Receipts 01475–01476 added three Danish and six English dialogues.
One Danish and four English originals passed. Repairs added Danish
31290 and 31291 and English 31291 and 31293. Both 31289 repairs
still needed editorial work for coffee continuity and repetitive
sentence openings respectively. Danish 31288, 31294 and 31295 lacked
an idiom verdict. Danish 31293 and English 31292 received rejections.
The quotation check found no line flags. Coverage found no missing
first revisions through 1,232 originals per language. Replay verified
4,263 Danish and 7,810 English. Next source 31296, original English
queue 8960. Sealed mix unchanged.

## Source 31296

Receipts 01477–01478 added six Danish and five English dialogues.
Two Danish and four English originals passed. Repairs added Danish
31298, 31299, 31302 and 31303 and English 31296. The Danish lunch
revision 31297 introduced an ambiguous speaker. Danish 31296 and
31297 received idiom rejections. English 31299, 31301 and 31303
had logic rejections. The quotation check found no line flags.
Coverage found no missing first revisions through 1,240 originals
per language. Replay verified 4,269 Danish and 7,815 English. Next
source 31304, original English queue 8960. Sealed mix unchanged.

## Source 31304

Receipts 01479–01480 added three Danish and eight English dialogues.
Six English originals passed. Repairs added Danish 31305, 31306 and
31310 and both English edits. The second editorial read held Danish
31308 despite unanimous approval because the repair repeated the
same sentence ending. It also held 31309 and 31311. Danish 31304
lacked an idiom vote and 31307 had an idiom rejection. The quotation
check found no line flags. Coverage found no missing first revisions
through 1,248 originals per language. Replay verified 4,272 Danish
and 7,823 English. Next source 31312, original English queue 8960.
Sealed mix unchanged.

## Source 31312

Receipts 01481–01482 added three Danish and seven English dialogues.
English 31317 changed the celebration to a drone show after the
fireworks risk flag, retaining the neighbors and garden comparison.
Two Danish and four English originals passed. Repairs added Danish
31312 and English 31313, 31318 and 31319. Editorial review held
Danish 31313 and English 31314. Danish 31319 lacked an idiom vote
and three further Danish repairs received rejections. No line flags
or missing first revisions through 1,256 originals per language.
Replay verified 4,275 Danish and 7,830 English. Next source 31320,
original English queue 8960. Sealed mix unchanged.

## Source 31320

Receipts 01483–01484 added three Danish and six English dialogues.
Two Danish and three English originals passed. Repairs added Danish
31323 and English 31324, 31325 and 31327. Both models endorsed two
Danish repairs held on rereading for missing moonlight and ambiguous
attachment. English 31322 had a spatial problem with the watering cans.
No line flags or missing first revisions through 1,264 originals per
language. Replay verified 4,278 Danish and 7,836 English. Next source
31328, original English queue 8960. Sealed mix unchanged.

## Source 31328

Receipts 01485–01486 added five Danish and eight English dialogues.
Four Danish originals lacked a 31B idiom verdict. Of the four repairs,
only 31332 passed. Both models endorsed the ambiguous English rhyme
in 31332. The revision clarifies who might leave and preserves the
exact quotation. Both original and revised quote checks passed.

Reconciliation of first revisions through 31327 missing from registered
revision ledgers found 79 Danish and 23 English drafts. Editorial
decisions account for 14 Danish and eight English exclusions, then
votes account for 65 Danish and 14 English. The remaining English
30236 is the [documented overlap](dfm16-dialogue-continuation.md#source-block-30232-on-2026-12-18).
No extra admissions. The local totals are 4,283 Danish and 7,844
English. Next source 31336, original English queue 8960. Sealed mix
unchanged.

## Source 31336

Receipts 01487–01488 added five Danish and eight English dialogues.
Three Danish and six English originals passed. Danish 31338 replaced
the English clock pun and corrected the lake riddle. Both quoted
answers matched. Repairs added Danish 31337 and 31343 and English
31337 and 31342. Danish repairs 31336 and 31339 failed reviewer
agreement. The edit to 31340 introduced an ambiguous pronoun and
also received a rejection. Replay verified 4,288 Danish and 7,852
English. All eligible first revisions through 1,280 originals per
language have drafts. Next source 31344, original English queue 8960.
Sealed mix unchanged.

## Source 31344

Receipts 01489–01490 added six Danish and six English dialogues.
Three Danish and six English originals passed. Preflight found five
overlapping nine-word spans in the English key riddle at 31349. The
new clue cleared preflight but the logic reviewers still disagreed
after revision. English 31345 failed editorial rereading for repetition
despite unanimous model approval. Danish revisions 31345, 31347
and 31349 passed, including the corrected question about a dancer's
misstep. Both original quotes and the revised quote matched exactly.
Replay verified 4,294 Danish and 7,858 English. No missing first
revision drafts through 1,288 originals per language. Next source
31352, original English queue 8960. Sealed mix unchanged.

## Source 31352

Receipts 01491–01492 added seven Danish and six English dialogues.
Three Danish and five English originals passed. Both quotes matched.
Revisions added Danish 31352, 31354, 31356 and 31359 and English
31354. The bird story keeps Leo's wish to help and the final flight
while replacing home feeding with observation. Danish 31353 failed
idiom agreement. English 31357 cleared a nine-word overlap after
rewriting the store description but failed logic agreement even after
the caller identified himself. Editorial rereading held English 31358
for ambiguous reference despite unanimous votes. Replay verified
4,301 Danish and 7,864 English. No missing first revisions through
1,296 originals per language. Next source 31360, original English
queue 8960. Sealed mix unchanged.

## Source 31360

Receipts 01493–01494 added six Danish and seven English dialogues.
Four Danish and six English originals passed. Both quotes matched.
Repairs added Danish 31365 and 31367 and English 31367. Danish
31363 and English 31360 lacked logic agreement after revision.
Danish 31366 had a missing idiom vote and an idiom rejection.
Replay verified 4,307 Danish and 7,871 English. No missing first
revision drafts through 1,304 originals per language. Next source
31368, original English queue 8960. Sealed mix unchanged.

## Source 31368

Receipts 01495–01496 added four Danish and seven English dialogues.
Three Danish and four English originals passed. The thunder simile
in Danish 31368 triggered the risk check and was recast before audit.
Both quotes matched on each pass. Repairs added Danish 31372 and
English 31369, 31372 and 31373. Danish 31368 lacked an idiom vote,
31370 and 31371 received rejections, and editorial rereading held
31375 for awkward map wording despite unanimous votes. English
31374 failed logic agreement. Replay verified 4,311 Danish and 7,878
English. No missing first revisions through 1,312 originals per
language. Next source 31376, original English queue 8960. Sealed
mix unchanged.

## Source 31376 and user pause

Receipts 01497–01498 added four Danish and six English dialogues.
Three Danish and five English originals passed. Both quotes matched.
Revisions added Danish 31383 and English 31376. Danish 31376 and
31377 lacked votes, 31378 received an idiom rejection and 31379 was
held on rereading for repetition. English 31377 and 31381 failed logic
agreement. Replay verified 4,315 Danish and 7,884 English. No missing
first revisions through 1,320 originals per language. Sealed mix
unchanged. User requested a break after this batch. On resumption
the next source is 31384 and the original English queue is at 8960.

## Source 31384 on 2026-12-20

The user's continuation request superseded the previous break for
this batch. Receipts 01499–01500 added eight dialogues per language.
Four Danish and five English originals passed. Both quotes matched.
All seven revisions passed, including five cases where editorial
review found gaps despite unanimous original approvals. Registry
replay verified 4,323 Danish and 7,892 English. No missing first
revision drafts through 1,328 originals per language. Next source
31392, original English queue 8960. Sealed mix unchanged.

## Source 31392

The user reactivated the goal. Receipts 01501–01502 added five
Danish and six English dialogues. Three Danish and five English
originals passed. Both original quotes and the revised Danish riddle
matched exactly. Repairs added Danish 31395 and 31399 and English
31397. Editorial review held Danish 31393 for ambiguous attribution
and English 31394 for inconsistent sign counts. Danish 31392 and
31396 lacked idiom agreement, English 31393 lacked logic agreement.
Replay verified 4,328 Danish and 7,898 English. No missing first
revision drafts through 1,336 originals per language. Next source
31400, original English queue 8960. Sealed mix unchanged.

## Source 31400

Receipts 01503–01504 added five Danish and seven English dialogues.
Four Danish and three English originals passed. Preflight found two
overlapping nine-word spans in the forest opening of English 31401.
The rewritten opening cleared the check. Both original quotes and
the revised letter matched. Repairs added Danish 31401 and English
31402, 31404, 31405 and 31406. Danish 31403 and 31407 failed model
agreement. Editorial review held Danish 31406 for a weak dilemma
and English 31407 for repetition. Replay verified 4,333 Danish and
7,905 English. No missing first revisions through 1,344 originals
per language. Next source 31408, original English queue 8960.
Sealed mix unchanged.

## Source 31408

Receipts 01505–01506 added five Danish and eight English dialogues.
Three Danish and five English originals passed. Both original quotes
and the revised dragon reply matched. Repairs added Danish 31413
and 31415 and English 31411, 31412 and 31415. Danish 31410 and
31411 failed idiom agreement. Editorial review held Danish 31408
because the revised question dropped the cups that the answer
presupposed. Replay verified 4,338 Danish and 7,913 English.
No missing first revisions through 1,352 originals per language.
Next source 31416, original English queue 8960. Sealed mix unchanged.

## Source 31416

Receipts 01507–01508 added four Danish and eight English dialogues.
Two Danish and five English originals passed. Both quotes matched
on both reads. Repairs added Danish 31420 and 31423 and English
31416, 31419 and 31421. Danish 31417, 31419 and 31422 lacked
model agreement and 31418 failed the editorial reread for phrasing.
Replay verified 4,342 Danish and 7,921 English. No missing first
revisions through 1,360 originals per language. Next source 31424,
original English queue 8960. Sealed mix unchanged.

## Source 31424

Receipts 01509–01510 added four Danish and seven English dialogues.
One Danish and four English originals passed. Repairs added Danish
31429–31431 and English 31428, 31429 and 31431. Danish 31424, 31426
and 31428 lacked complete model agreement. Editorial reread excluded
Danish 31427 for awkward dance phrasing and English 31426 for an
abrupt romantic turn. The cloud quotation matched on reread.
Replay verified 4,346 Danish and 7,928 English. No missing first
revisions through 1,368 originals per language. The first eight
Danish drafts for 31432 are staged only. Original English queue
8960. Sealed mix unchanged.

## Source 31432

Receipts 01511–01512 added five Danish and seven English dialogues.
Four Danish and six English originals passed, including both exact
quotations. Repairs added Danish 31436 and English 31438. Danish
31432 and 31438 and English 31439 lacked model agreement. Editorial
reread excluded Danish 31435 because Alex still expects a splash
after the turtle has swum away. Replay verified 4,351 Danish and
7,935 English. No missing first revisions through 1,376 originals
per language. Next source 31440, original English queue 8960.
Sealed mix unchanged.

## Source 31440

Receipts 01513–01514 added four Danish and eight English dialogues.
Reworded the snow footprint comparison before audit after overlapping
nine-word matches. Both original quotations and the revised English
riddle matched. Both English repairs passed after editorial flags
on unanimous originals for awkward speech and overinterpreting the
queen's actions. None of the four Danish revisions had complete
model agreement. Replay verified 4,355 Danish and 7,943 English.
No missing first revisions through 1,384 originals per language.
Next source 31448, original English queue 8960. Sealed mix unchanged.

## Source 31448

Receipts 01515–01516 added six Danish and eight English dialogues.
Reworded the puppy discovery after a nine-word registry match. Both
original quotations matched. Repairs added Danish 31451–31453 and
English 31449 after clarifying the mermaid question. Danish 31448
still lacked a verdict. Editorial reread excluded unanimous Danish
31449 because the ten-minute timeline undermined the jealousy.
Replay verified 4,361 Danish and 7,951 English. No missing first
revisions through 1,392 originals per language. Next source 31456,
original English queue 8960. Sealed mix unchanged.

## Source 31456

Receipts 01517–01518 added five Danish and eight English dialogues.
Both original quotations and the repaired Santa quotation matched.
Repairs added Danish 31460 and 31461 and English 31457, 31461 and
31463. Danish 31456 retained an ambiguous pronoun at the escape.
Danish 31458 and 31463 lacked complete agreement. Replay verified
4,366 Danish and 7,959 English. No missing first revisions through
1,400 originals per language. Editorial review excluded 203 of 818
unanimous Danish originals and 294 of 1,229 English before repair.
Next source 31464, original English queue 8960. Sealed mix unchanged.

## Source 31464

Receipts 01519–01520 added six Danish and eight English dialogues.
Both original quotations and the repaired rabbit quotation matched.
Repairs added Danish 31465 and 31466 and English 31464, 31467 and
31471. English 31464 now slows time outside the flower to explain
the suspended grape. Danish 31467 lacked a verdict. Editorial
reread excluded unanimous Danish 31469 for an unexplained switch
of measuring tools. Replay verified 4,372 Danish and 7,967 English.
No missing first revisions through 1,408 originals per language.
Next source 31472, original English queue 8960. Sealed mix unchanged.

## Source 31472

Receipts 01521–01522 added seven Danish and eight English dialogues.
Both quotations matched. Repairs added Danish 31472 and 31477–31479
and English 31472, 31475 and 31476. The revised rabbit calls from
the carrot to resolve the picnic location. Danish 31473 had a missing
verdict and a rejection on idiom. Replay verified 4,379 Danish and
7,975 English. No missing first revisions through 1,416 originals
per language. Next source 31480, original English queue 8960.
Sealed mix unchanged.

## Source 31480

Receipts 01523–01524 added six Danish and seven English dialogues.
Both quotations matched on both reads. Danish repairs 31480, 31484,
31485 and 31487 passed. Danish 31482 and 31486 and English 31486
lacked complete approval. The celebration was adapted to a light
show in preflight and remained excluded after revision. Replay
verified 4,385 Danish and 7,982 English. No missing first revisions
through 1,424 originals per language. Next source 31488, original
English queue 8960. Sealed mix unchanged.

## Source 31488

Receipts 01525–01526 added four Danish and six English dialogues.
Reworded the candle opening after a registry match. Both original
quotes and the revised swan quote matched. Danish idiom verdicts
were missing on six of eight originals and one of seven revisions.
Repairs added Danish 31489, 31490 and 31494 and English 31488 and
31491. Editorial reread excluded unanimous Danish 31491 for repeated
wording. Replay verified 4,389 Danish and 7,988 English. No missing
first revisions through 1,432 originals per language. Next source
31496, original English queue 8960. Sealed mix unchanged.

## Source 31496

Receipts 01527–01528 added five Danish and six English dialogues.
Both original quotes and the revised cat quote matched. Danish
idiom verdicts were missing on three originals and no revisions.
Repairs added Danish 31496, 31499 and 31503 and English 31498 and
31500. Danish 31501 failed editorial reread for awkward phrasing.
The other four excluded revisions lacked model agreement. Replay
verified 4,394 Danish and 7,994 English. No missing first revisions
through 1,440 originals per language. Next source 31504, original
English queue 8960. Sealed mix unchanged.

## Source 31504

Receipts 01529–01530 added five Danish and eight English dialogues.
Both quotes matched. Repairs added Danish 31507 and English 31505,
31506 and 31509. Danish 31509 lacked agreement. Editorial reread
excluded 31508 for repetition and unanimous 31511 for blurring a
preview with the actual choice. Replay verified 4,399 Danish and
8,002 English. No missing first revisions through 1,448 originals
per language. Next source 31512, original English queue 8960.
Sealed mix unchanged.

## Source 31512

Receipts 01531–01532 added seven Danish and eight English dialogues.
Both quotes matched. Repairs added Danish 31512, 31514 and 31517
and English 31513, 31515 and 31519. Danish 31515 lacked agreement.
Replay verified 4,406 Danish and 8,010 English. No missing first
revisions through 1,456 originals per language. Next source 31520,
original English queue 8960. Sealed mix unchanged.

Continue with [receipt 01533 onward](dfm16-dialogue-review-01533.md).
