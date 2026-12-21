---
type: Runbook
title: DFM16 story growth and cross-language checks
description: December 17 local candidate, story diversity, Nordic language checks, translation fidelity and numerical review.
tags: [dfm16, data-quality, multilingual]
status: draft
confidence: high
last_updated: 2026-12-17
---
# DFM16 story growth and cross-language checks

This follows [the bilingual scale trial](dfm16-scale.md). Run from the
repository root in the hrm environment with
`python -m scripts.dfm16_ten.MODULE`. Artifacts live under
`data/dfm16/quality-revision/ten-01`. Use the [shared audit pipeline](shared-audit-pipeline.md)
with both Gemma 4 models via the arbiter. The models participate in
drafting and reviewing. They cannot establish an independent human
quality estimate.

## Superseded design from earlier on December 17

Retain the 1,000 four-message dialogues per language. The next target
is 10,000 each including those. The initial pilot is superseded and
kept under `pilot`. Of 449 English 26B pilot outputs, 222 opened
with “The smell of”. A small set of negative examples or prohibitions
alone would leave openings concentrated. The next batch varies the
first word, reader context, form, seed and follow-up independently.
The reserve starts at source offset 50,000 and skips previous selected
families. Pilot indices end at 601. The new batch starts at 1,000.

The historical launch was `bash scripts/dfm16_ten/start.sh 1000 30000 24000`.
Do not resume it. Never start multiple writers on an active journal. Use `select`
for progress only. The offline `proof` checks hashes, prompt histories,
votes and seed echoes, applies corpus diversity constraints and requires
the full quota before writing final story exports. Two separate reviews
per model check naturalness and meaning. The initial 1,000 are governed
by the previous trial's review receipts.

## December 17 editorial decision

The preceding retention plan is superseded. The local sample omits the
previous 2,000 dialogues and keeps all new story work in a separate
preview. The initial prior-export sample had 4/10 clean Danish and
7/10 clean English. Fresh free generation after automatic approval had
5/30 and 18/30 clean respectively across rounds A and G. Of ten rejected
controls in A, none were clean. Supplying an intact original English
story in D yielded only 6/20 clean dialogues. Problems included
inconsistent prompts and follow-ups, dangling plots, and literal
translations. In particular, even the Danish seed input used English
source stories. The value of generation is adaptation and conversational
supervision. Preserve usable prose when possible. Of 16 specifically
edited dialogues, 10 passed re-review in `story-repairs`.

The replacement campaign used `bash scripts/dfm16_ten/growth.sh` once.
It produced 43,500 source-based drafts with a story, title and premise.
The parser derives exact quotation, deletion and title follow-ups and
varies the opening task. Both models separately judged language and fit.
Of 43,008 parseable drafts, 13,446 Danish and 13,187 English passed all
four decisions. Round I sampled five survivors per writer per language
before the final name-frequency preference. Danish had 4 clean, 3
borderline and 3 failures. English had 6 clean, 3 borderline and 1
failure. These are assistant editorial judgments, blind to authorship,
on small development samples. They do not establish native human
approval or population rates. See [204 judgments across nine rounds](../../data/dfm16/quality-revision/ten-01/editorial/results-abcdefghi.json).

`finalists export` checks the writer and review journals, omits known
borderline and defective IDs and selects unique families and prompts
with no shared nine-word story spans. The 10,000 rows each in
`stories-da.jsonl` and `stories-en.jsonl` remain quarantined. Follow-up
templates still repeat. Use the trace in `selection.jsonl` to repair
specific examples and review the complete exchange again before reuse.

## Historical languages

The [original story quotas](dfm16-plan.md#pilot-quotas-accepted-conversations-repeat-1)
also covered Japanese and Hindi. These differ from the parallel-text
languages. The [staged experiment](dfm16-staged-stories.md) found
serious defects in the raw Hindi material. `probe` reuses 20 original
Japanese and 20 edited Hindi development families from v3, with two
drafts per family. The [diagnostic](../../data/dfm16/quality-revision/ten-01/probe/summary.json)
has 35 Japanese and 21 Hindi drafts passing format, script and copy
checks, with 30 and 18 respectively passing both models across 19
and 14 families. Script checks exclude mixed Latin text, even when
natural. This is a feasibility probe on reused material. Keep it
out of training. Prefer Japanese for a fresh native-reviewed pilot.
For Hindi preserve the English family link and qualify the seed process
before increasing volume.

## Source checks

Use `math_scan` on the scale sample. Its 7,313,565 sampled draws
from 1,327 source ranges produced 91,195 checkable examples and 417
leads. Run `judge math` to check the full context. A false equality may
be quoted, modular, hypothetical or subsequently corrected. Unparseable
votes do not justify an exclusion. `solutions` links 20 individually
inspected errors to independently computed answers. Nine replacements
passed both models.

Use `languages` then `judge language` and `judge pair`. The first
pass distinguishes source and target languages, screening 2,546,833
epoch-zero draws including a systematic sample of 1,198,127 OPUS
Danish-English draws. Numerical discrepancies and a comparison sample
go to semantic review. The language cues are a screen for leads.
Do not infer prevalence from these counts.

`nordic` uses two character profiles fitted on disjoint text hashes
for Faroese, Icelandic, Norwegian and Danish. Each DynaWord passage
is scored on the other fold. The closed set initially routes many
English passages to Norwegian. `nordic_review` uses a second detector
for candidate foreign languages and two contextual reviews. Lingua
has no Faroese label in this environment. It cannot certify that
a text is Faroese. Danish legal quotations can be appropriate.
Sports tables, bibliographies and place names are particularly
unreliable signals. Do not blanket-delete a source or language.

## Verified local trial

`more_math` extended the individually verified errors to 42 with 15
approved repairs. `judge pair` reviewed 12,790 selected translations.
`translations` preserved numerical values and `semantic` addressed
comparison examples including reversed inequalities and negation.
`changes` rechecked coordinates and source identity, retaining 887
translation and 15 math replacements for 6,413 distinct holds. Of the
Faroese holds, 1,419 were likely Danish, 50 Bokmål and 8 Nynorsk.
See the [full breakdown](../../data/dfm16/quality-revision/ten-01/changes.json).
This targeted review leaves unscreened rows and uncertain cases.

`practical`, `format_fix` and `validate_practical` yielded 483 conversations
(208 Danish and 275 English) with 966 computed responses covering calendar,
time and structured updates. `edition` combined them with the replacements
and 97 earlier non-story conversations. `trial` reapplied prior holds and
removed another 6,413, 4,099 and 5,211 draws, respectively, in the three
epochs. Readback verified 1,099,246,611 draws across the local
`sampled_dfm16_ten_trial01` sample. Use `manifest --verify` to recheck
the evidence under `ten-trial-01`. Training and distribution remain disabled.

## Faroese recovery and story calibration on December 17

The separate [recovery manifest](../../data/dfm16/quality-revision/recovery-01/checksums.json)
preserves the frozen trial. Run `python -m scripts.dfm16_recovery.verify`
from the repository root in hrm to verify source reconstruction, 1:1
hold coordinates, audit pins, loader receipts and the 51-file manifest.
Only `fo/final` passed both benchmark scans. The first two intermediate
folders `fo/candidate` and `fo/verified` failed with two and one hits.
On a fresh run alternate modules `fo`, `overlap`, `fo`, `overlap`, `fo`
to record and replace those matches. Further spelling and translation
exclusions came from manual inspection and checking rare transpositions.

Of 2,984 candidate exercises, 1,940 dual-approved examples replace
all Faroese holds by task. These are new examples with different subject
matter. The Faroese sides of accepted fo_en_synthetic training pairs
supply 694 spelling, 694 continuation, 381 gap and one ordering exercise.
Reversing Sprotin training pairs supplies 170 Faroese-to-English examples.
The passages recur in parallel data. Check inherited duplication, terms
and native quality before mixing. Do not silently restore the old rows.

Run `blind`, `editor`, `calibrate` for the diagnostic. Apply
`stories/holds.jsonl` to any future reuse of the frozen originals.
Assistant editorial review of eight new Danish survivors found five
borderline and three failures. Of five accepted Japanese probe dialogues
two were clean. Both additional controls failed. The preview has eight
Danish edits, two Japanese edits and two of three new Japanese source
adaptations from previously inspected development inventory. This is
a development comparison only. The new general rubric accepted all
ten previous Danish round I items including six with defects. The
Danish-specific rubric accepted just one borderline case, rejecting
all four clean comparisons and all eight new edits. Neither is reliable
for automatic promotion. Keep both languages at editorial pilot scale.

## Faroese row review on December 17

Superseded for editorial use on December 17, the previous
`recovery-01/fo/final` remains frozen. Use the
[reviewed preview](../../data/dfm16/quality-revision/fo-editorial-01/final/edition-messages.jsonl)
and [decisions](../../data/dfm16/quality-revision/fo-editorial-01/decisions.jsonl).
The assistant read all 1,940 references, including the English translations,
the changed words in spelling exercises and boundaries of continuation
and gap tasks. This was an AI editorial assessment without native human
certification or independent fact checking. No obvious entire Danish or
Norwegian passages were found. Prior dual approval missed missing quantities,
merged headings, language errors and translation defects.

The assistant retained 1,178 exchanges, edited 654 and replaced 108
with individually selected training-source reserves in the same task.
The edit count includes punctuation and style choices. In
`scripts/dfm16_fo_edit/review.txt`, each @ line closes a reviewed interval
with unmarked rows retained. Apply substitutions to the clean reference
or translation, then derive the exercise anew. The first 762 changed
exchanges had 22 disagreements with dual review. After further editing,
one proposed reserve translation failed review and was replaced.
The automated retest repeated the small resolution batch, so the final
unanimity is a selection condition and cannot estimate quality.
Only `fo-editorial-01/final` includes the resolutions. All 1,940
tasks passed reconstruction, benchmark scans and loader checks.
Run `python -m scripts.dfm16_fo_edit.verify` from the repository root
in hrm to replay the decisions and check votes and hashes. The preview
does not alter the sampled trial. Parallel-source overlap and terms
still require reconciliation before mixing.

## December 17 final selection

The [local research edition](dfm16-final.md) supersedes the pending
mixing decision above. It uses 1,467 one-for-one Faroese substitutions
and preserves the story quarantine. The original trials remain gated.

## Blind review of 1000 quarantined dialogues on December 17

The released local edition remains unchanged. One assistant editor read
all four turns of 500 Danish and 500 English dialogues with generator
and vote metadata hidden. These are editorial judgments without human
native-speaker certification. The family hash draw from the selected
20,000 excluded known prior editorial families and the eight late holds.
See `scripts/dfm16_jury/protocol.md` and `labels.txt`. A lowercase
diagnosis can be a preference or a minor edit. Uppercase diagnoses
require substantive review. Tags can overlap.

| Language | Keep intact | Edit or borderline | Hold | Main diagnoses |
| --- | ---: | ---: | ---: | --- |
| Danish | 168 | 284 | 48 | Language 192, continuity 85, request fit 32 |
| English | 333 | 141 | 26 | Continuity 64, ending 37, language 31 |

The first 300 per language informed the audit. Before reviewing the
remaining 200 each, freeze.txt pinned those labels, the rubric, rules
and prompts. Both Gemma 4 models via the arbiter checked copy, plot
and task fit independently on the four turns, plus a language-specific
editorial prompt on the initial request and story. The frozen primary
comparison prioritizes explicit 31B editorial acceptance with no rule
flag. Missing votes defer. Existing approval covers every sampled row.

| Held-out sample | Original clean | Prioritized clean | Clean retained | Serious cases missed |
| --- | ---: | ---: | ---: | ---: |
| Danish | 65/200 | 33/75 | 33/65 | 5/15 |
| English | 133/200 | 111/161 | 111/133 | 4/7 |

The Danish editor alone retained 41 clean, 50 borderline and five
serious cases. The English editor alone retained 114, 46 and four.
Adding rules caught no additional serious cases in either held-out
group. All ten Danish double-request flags in that group needed review
under the rubric requiring both title feedback and a story. All four
English cliffhanger flags were clean. Treat these as leads only. The
26B strict prompt rejected 63 of 65 clean held-out Danish dialogues and
returned no usable decision on 122 of 200 English dialogues after the
retry budget. Both generic copy checks accepted every held-out English
dialogue. The models also wrote the drafts. No tested filter warrants
automatic release or automatic removal.

Prioritize source-preserving edits. In review 331 the translated English
riddle does not work with “konvolut”. The proposed clue uses a flap and
a letter inside. In 278 a broken chain replaces the empty fuel tank so
the bicycle parts can solve the problem. Keep the 400 test cases intact.
Examples 861 (fish stranded in grass) and 998 (moonlight to afternoon)
illustrate remaining continuity misses. For the next experiment test
actor, location and time consistency on a fresh blind draw. Do not
recalibrate on this test split and report it as new evidence.

Run `python -m scripts.dfm16_jury.report` offline in hrm. This replays
the sample, verifies vote journals and hashes, and checks reproducible
outputs in `data/dfm16/quality-revision/jury-01`. Use `reviewed.jsonl`
for row-level judgments and `metrics.jsonl` for full diagnostic counts.
The queue uses one-based lines in `ten-01/selection.jsonl`, preserving
source IDs and family IDs. The 1,000 calibration rows and eight prior
holds are separate from the 18,992 scored for routing. A rule flag takes
precedence over the editor and the raw decision stays visible.
`proposals.jsonl` contains 22 development edits and 35 additional
Danish local fixes. Dependent quotation and deletion answers are checked
again. All proposals need fresh review. For a new blind sample use
`python -m scripts.dfm16_jury.deck 1 25`. Its shuffled order excludes
prior reviews and proposals. No training export is produced.

Offline replay verified 20,000 distinct IDs and families. Of 13
historical holds, eight Danish rows intersect this selection. The
review-first queue contains 4,536 Danish and 7,552 English rows.
Of four missing Danish votes, two have rule flags and two are routed
solely for the missing vote. The next blind deck contains 18,948 rows
after excluding nine older editorial decisions and 35 new proposals
from the 18,992 routed rows.

## December 17 follow-up adjudication

The [blind sample](#blind-review-of-1000-quarantined-dialogues-on-december-17)
was followed by a fresh hash draw of 100 dialogues per language from
the remaining deck. The assistant reviewed them with author and vote
metadata hidden. A new four-turn continuity check via the arbiter asked
both Gemma 4 models to track actors, time, place, objects and causality.
The original blind sample and this review used a single assistant
editor. Neither establishes native human agreement.

| Fresh sample | Clean | Edit | Hold | Unanimous by label in same order |
| --- | ---: | ---: | ---: | --- |
| Danish | 31 | 61 | 8 | 31, 59, 7 |
| English | 71 | 27 | 2 | 71, 25, 2 |

The new check missed nine serious cases. It cannot admit unseen drafts
on its own. For example, the small kitchen robot cannot reach the stove
but sprinkles spices into the boiling soup. Keep all 600 held-out rows
outside training, including the 400 earlier tests. The development
portion was inspected separately from the tests and its clean labels
are eligible for further checks. This makes it unsuitable for future
independent evaluation.

The [story ledger](../../data/dfm16/quality-revision/rescue-01/variety/ledger.jsonl)
covers 20,000 distinct IDs. Of the 303 intact clean development dialogues,
258 passed new full-conversation idiom and logic checks from both models.
The assistant reread 57 proposals, revising 32 a second time. Of those
57, 43 cleared the model checks including continuity. In total 59
candidates had a dissent or missing decision. Eight older holds remain
in force. The 19,032 marked excluded were outside this admission pool.
That status concerns selection for this edition, not a judgment that
all those examples are defective.

The initial spelling repair pass concentrated “regnbuens farver” in
16 of the 108 Danish stories. The assistant revised 15 passages in
context. Thirteen revisions passed the idiom and logic checks, retaining
the earlier reviewed wording for the other two. Three occurrences
remain. The new dialogues include 108 Danish (67 intact and 41 repaired)
and 193 English (191 intact and two repaired). Use the
[final story records](../../data/dfm16/quality-revision/rescue-01/variety/selected/edition-packets.jsonl)
with the source and edit lineage. Earlier rescue exports outside
`variety` are superseded. Only `variety/combined` is the new mix.
All generation and review evidence is local.

### Japanese review of all 35 formatted pilot drafts

The [full reread](../../data/dfm16/quality-revision/rescue-01/ja-development/judgments.jsonl)
is a new assessment of the historical pilot, distinct from the old small
comparison. Among the 30 unanimously approved dialogues the assistant
graded three clean, nine editable and 18 on hold. The five others also
needed substantive review. Many requests referenced absent text or
asked for a different story. Other replies accepted false corrections
or attributed unmentioned motives to characters. One answer invented
magic embroidery on a dog's suit.

The [20 development examples](../../data/dfm16/quality-revision/rescue-01/ja-development/examples.jsonl)
select one per family, retaining three intact and editing 17. Both
models accepted all 20 in a Japanese-language recheck. This measures
agreement on reused material only. Some families have historical holds.
Preserve those holds and exclude all of these examples from the mix.
Run `python -m scripts.dfm16_rescue.japanese verify` for offline replay.

## Danish editorial supplement on December 17

The [second Danish pass](../../scripts/dfm16_continue/finish.py) leaves
[the v2 edition](dfm16-final.md) unchanged. It revisits 34 excluded
development dialogues. All 11 prompts that asked for both a title opinion
and a story now request only a story with that title. Nine of those 11
survived. The other 23 received targeted edits. Read the
[first decisions](../../scripts/dfm16_continue/decisions.txt) and
[second decisions](../../scripts/dfm16_continue/second.txt) as assistant
editorial judgments on its own edits, recorded before inspecting the votes.
These are neither independent human labels nor a population estimate.

Six revised texts received fresh checks from both Gemma 4 models via
Arbiter. Five survived. Across the final 34 versions, six editorial holds
include five unanimous model passes. For example, the silver door did
not make the whole room silver as the proposed title implied. Another
five received negative votes and one lacked a usable vote. Even the
contradictory wet and dry soil passed all four initial checks. Keep
manual review and check for extra periods after closing quotation marks
when propagating patches.

The [local supplement](../../data/dfm16/quality-revision/danish-02/selected/edition-messages.jsonl)
contains 22 dialogues with 17 quotation tasks, three title tasks and two
deletions. Screened against 395 existing and 600 evaluation stories by
family, normalized request and nine-word story overlap. Both benchmark
scans and the CPU loader passed. Run `python -m scripts.dfm16_rescue.seal --verify`
and `python -m scripts.dfm16_continue.finish` for offline replay.
Manifest SHA-256 is `8d5928411982c4b8ba0774d13968c48d8cfde7fa5d0d712f8a446559b122080c`.
Keep separate pending mix qualification. Prioritize other follow-ups
before adding more quotation tasks.

## Accepted dialogue quota on December 17

The user clarified that **10,000 accepted dialogues per language** is
the goal. This supersedes treating completion of 10,000 drafts each as
the endpoint. The original draft counts remain historical facts. Count
distinct families with at least two assistant turns. Exclude all 78
single-turn stories in v2. The remaining inherited examples contribute
eight each. With v2 additions the totals are 116 Danish and 201 English.

The [deletion pass](../../scripts/dfm16_cut/finish.py) covered the 17
remaining Danish development cuts marked for editing. Hold 453 for an
unresolved accident on the ice. Of 16 repaired, two failed the editor's
reread, three others lacked unanimous Gemma approval and 11 passed.
The dependent answer must remove exactly the requested sentence.
The 11 cleared both benchmark scans and CPU loader replay in
`data/dfm16/quality-revision/danish-03/selected`. With the 22 previous
Danish repairs this brings the reviewed local total to 149 Danish and
201 English. These supplements remain separate from the qualified mix.
Run `python -m scripts.dfm16_cut.finish` and
`python -m scripts.dfm16_quota.status` for offline checks.

The [screening queue](../../scripts/dfm16_quota/screen.py) uses
`data/dfm16/quality-revision/quota-01`. It isolates untouched excluded
drafts, interleaves follow-up types, and sends 8,795 Danish and 9,274
English candidates to dual idiom or reader and logic checks. Only one
writer may own each journal. Replay with `python -m scripts.dfm16_quota.screen`.
A manual queue is never a release. The [reserve replay](../../scripts/dfm16_quota/reserve.py)
verified the original generation and four review histories and recovered
918 additional Danish and 1,376 English candidates after diversity and
family exclusions. Neither deck is accepted. Keep test and prior holds
separate. The [new follow-up experiment](../../scripts/dfm16_quota/pilot.py)
uses fresh seed indices 30000 through 30031 in both languages.

### Follow-up pilot and rolling review

The [pilot](../../scripts/dfm16_quota/qualify.py) retained 15 parseable
Danish and 22 English drafts from the 64 inputs. I reread all 37 before
checking individual votes. None passed both editorial and model review
unchanged. All 11 unanimous raw passes still needed attention. Common
problems included English requests to polish absent text and Danish
narration instead of a requested final line of dialogue. Keep this
generation prompt in development. Of ten Danish and 13 English manual
repairs, five and ten passed respectively, including both benchmark scans
and the loader. Replay with `python -m scripts.dfm16_quota.qualify`.
The [account](../../scripts/dfm16_quota/account.py) verifies the pilot
receipt and parent manifests. Run `python -m scripts.dfm16_quota.account`
for the cumulative total through this pilot, 154 Danish and 211 English.
These are reviewed local dialogues only.

A [rolling worker](../../scripts/dfm16_quota/rolling.py) uses 48 requests
per model across subsequent journals. The initial screening process owns
`00000-da/idiom`. The rolling worker starts with `00000-da/logic` and
skips completed votes. Run only one rolling instance. The shared runtime
keeps separate model queues and replays journal histories before writing
paired votes. The [provisional reader](../../scripts/dfm16_quota/view.py)
can show rows before a shard finishes. Use only complete, verified votes
for admission. Editorial indices in notes.tsv are zero-based per language
in the fixed deck. The [title repair deck](../../scripts/dfm16_quota/titles.py)
has 353 proposals retaining all three later turns. It has no admission
authority.

### First 512 screened drafts

The initial process completed both first shards before it encountered
the rolling worker's exclusive journal lock on a later shard. The lock
protected the active writer. Do not restart the initial process while
the rolling worker is active. Only the rolling worker is needed for the
remaining votes. Its pairing receipts are sufficient for offline review.

The [review notes](../../scripts/dfm16_quota/notes.tsv) cover all 129
Danish and 231 English unanimous survivors among the first 256 per
language. I accepted 25 Danish and 102 English intact. The notes also
include provisional readings that did not achieve unanimity. Among
24 Danish edits, 16 passed fresh review. For instance, an occupied swing
was described as empty and then multiplied into two. Another child took
a pumpkin without meeting the seller's condition of telling a stranger
a story. Both original versions passed all four votes. The reader knew
the later rows were unanimous survivors. These are editorial decisions
for development, not blind generalization estimates.

Rebuild using `python -m scripts.dfm16_quota.admit 00000-da+editorial-01`
and `python -m scripts.dfm16_quota.admit 00000-en`. Each command compares
its shard with the baseline through the pilot. Use
`python -m scripts.dfm16_quota.total` for combined verification against
all pinned supplements. It found 195 Danish and 313 English dialogues
through these two shards. The new outputs remain isolated in
`quota-01/admitted`. V2 is unchanged.

### Quota ledger and second Danish shard (2026-12-17)

The user clarified that the target counts 10,000 accepted multi-turn
dialogues in each language. Run `python -m scripts.dfm16_quota.edition verify`
to check the cumulative chain under `quota-01/verified`. The titles entry
added 5 Danish and 25 English after 39 targeted edits. Entry 00256-da
added 29 of 151 unanimous survivors after individual assistant review,
bringing the running totals to 229 Danish and 338 English. Model unanimity
still misses Danish agreement, awkward phrasing and continuity defects.
These supplements remain separate from v2 and disabled for training.

For 00256-da, 111 of the other 122 survivors were marked repairable
and 11 held. Separately, the first Danish copyediting pilot sent 62
earlier findings to both Gemmas. Of 124 attempts, 101 distinct proposals
passed preliminary parsing and preservation filters. Use
`python -m scripts.dfm16_quota.recheck da drafts` for writer replay.
Omit `drafts` only after both axes finish to verify the manual queue.
These proposals carry no quota credit until separately accepted.

### Second English shard (2026-12-17)

Receipt 00256-en adds 111 of 224 individually read unanimous survivors.
The other 113 have specific editorial findings. Running totals are 229
Danish and 449 English. A correct verbatim extraction can coexist with
a defective story, for example a boy requesting the basketball while
dribbling it. Check the sequence of actions independently of span fidelity.

The next title repair batch (`scripts.dfm16_quota.third`) covers 12
Danish and 29 English originals from these two shards. Reconstructed
texts were read again and four English revisions retained edit labels.
Use `python -m scripts.dfm16_quota.supplement third` after both languages
finish both axes. It checks reconstructed messages and votes against
the saved journals before adding any qualifying rows.

### Third Danish shard (2026-12-17)

Receipt 00512-da added 22 of 158 individually reviewed unanimous candidates,
bringing totals to 251 Danish and 449 English before the next repairs.
There were 131 edit findings and five holds. Batch editorial-04 targets
42 of those edits. Three still needed changes on rereading. A sentence
split in 540 invalidated the intended extraction and two substitutions
in 576 and 740 changed quotation hints. The revised patches preserve
the sentence boundary in 540 and synchronize the hints and answers in
576 and 740. The draft checks passed before review. Reconcile with
`python -m scripts.dfm16_quota.lines` after both axes finish.

Receipt third subsequently added 10 Danish and 24 English title repairs,
bringing the counts to 261 and 473. The 41 edits produced 38 unanimous
model passes. Four of those were withheld on editorial grounds. The
42 Danish line edits remain separate until their own review completes.

### Third English shard and Danish copyediting (2026-12-17)

Receipt 00512-en added 92 of 233 unanimous survivors, with 137 edit
findings and four holds. Receipt copy_da added 18 unique Danish families
after full writer and vote replay, giving 279 Danish and 565 English.
The assistant read all 101 distinct parsed proposals against their
original editorial findings, including the seven vetoed proposals.
Both axes approved 94. Only 20 of those passed editorial review, with
two redundant family variants. Two of seven vetoed proposals also read
clean. The 31B editor supplied 17 of 22 editorial passes and 26B-A4B
supplied five. Exact duplicates inherit the first model attribution, so
these counts cannot establish a controlled model comparison.

Ten revisions echoed the supplied opening or entire reader prompt.
None passed editorial review. Run `python -m scripts.dfm16_quota.contrast`
to compare a prefix check and defect-specific paired Gemma review with
the original screen on this development set. The diagnostic uses the
original finding and both versions without the final editorial label.
It cannot add rows. Do not extrapolate development precision to unseen
families. The copyediting registry uses
`python -m scripts.dfm16_quota.edited da` once per completed batch.

Receipt fourth added 32 more Danish dialogues after the two model checks
on 42 hand-edited cases. Of 34 unanimous approvals, two still had
editorial defects. The running totals are 311 Danish and 565 English.
The hand-edited and model-edited sets differ in source cases and selection,
so compare their recovery counts descriptively only.

### Fourth Danish shard (2026-12-17)

Receipt 00768-da added 18 intact rows of 134 individually read
unanimous survivors, with 110 edit findings and six holds. Running
totals reached 329 Danish and 565 English. For 60 targeted Danish
revisions, `python -m scripts.dfm16_quota.linebatch audit patch05`
applies recorded changes consistently to all turns and checks structural
flags before sending to the paired judges. After rereading the resulting
turns, 792, 879 and 911 still have punctuation issues and remain marked
edit. After audit completion use
`python -m scripts.dfm16_quota.linebatch register patch05` to reconcile
the independent votes with the saved readings and existing ledger.

### Checking original defects in Danish repairs (2026-12-17)

`python -m scripts.dfm16_quota.diagnose` replays the diagnostic on
94 previously unanimous Danish proposals (20 clean, 74 defective).
An exact opening echo check alone removed nine defects and no clean
proposals. Combined with that rule, a new review showing both versions
and the original finding retained the following proposals.

| Additional review | Clean | Defective |
| --- | ---: | ---: |
| 31B | 18 | 31 |
| 26B-A4B | 8 | 14 |
| Both | 7 | 12 |

Use the echo check in future copyediting and prioritize 31B-positive
examples for reading when available. Do not use any of these results
as automatic acceptance or an extra mandatory model veto. Requiring
both new votes would discard 13 of 20 clean proposals while still
retaining more defects than clean examples. These are development
results on proposals, including variants of the same family.

### December 17 quota receipts 00009 and 00010

The English shard starting at 768 added 93 dialogues from 228 unanimous
survivors. Editorial review marked 132 for repair and held three. In
particular, check whether a proposed title spoils an ending when the
reader asks for discretion. Danish patch05 selected 50 of 60 line edits.
Seven editorial passes had model disagreements and three needed more
editing. Both selections passed the benchmark scans and CPU loader.
Cumulative local totals through 00010 are 379 Danish and 658 English,
including the multi-turn baseline. The sealed v2 mix is unchanged.

The [paired experiment](../../scripts/dfm16_quota/paired.py) compares
two style examples with no examples at fixed source, task and writer
on seed indices 30032 through 30047 in each language. Each writer gets
both arms on its eight sources. Run `python -m scripts.dfm16_quota.paired`
once. Read the deduplicated blind files before joining source IDs to
arms. Count parser failures in the denominator. Look for copied details,
prompt naturalness, narrative continuity and a grounded follow-up.
Sampling varies between calls. This small development comparison cannot
establish production precision. No arm receives automatic quota credit.

### December 17 quota receipts 00011 through 00014

Of 133 Danish survivors at offset 1024, 15 were ready as written,
110 needed edits and eight were held. The [first 26 edits](../../scripts/dfm16_quota/patch06.py)
added 22 after both review axes, both benchmark scans and loader checks.
Two failed editorial review and two had model disagreements. The
English counterpart added 81 of 228, with 139 edits and eight holds.

The English copyediting trial used 91 parents. I read all 118 parsed
proposals before comparing votes. The four automated votes agreed
on 113 passes. Only 40 of those passed editorial review. One of the
other five was editorially clean. Among the 49 parsed 31B proposals,
24 passed editorial review. Among the 69 parsed 26B-A4B proposals,
17 passed. Deduplication removed eight variants, all from 26B-A4B.
Selection order affects this breakdown. Run
`python -m scripts.dfm16_quota.edited en` only once. The 32 selected
passed both scans and loader checks. Receipt 00014 brings the local
count to 416 Danish and 771 English.

The [paired report](../../scripts/dfm16_quota/paired_report.py) verifies
writer and audit replay and joins the blind notes. With examples,
three of 16 Danish attempts passed both editorial and model review,
versus zero of 16 without. All 30 parsed Danish requests started
with the same three words. Eleven of 14 unanimous approvals needed
work. Keep these out of the quota pending diversity repairs.

Receipt 00015 added 36 of the 42 [second Danish repairs](../../scripts/dfm16_quota/patch07.py)
from offset 1024, bringing Danish to 452. English remains at 771.
English paired attempts passed both gates on one of 16 sources without
examples and three of 16 with examples. The former success also had a
successful variant with examples. Of 22 parsed English attempts, 21
began with “Can you tell” or “Could you tell”. Only four of 21 unanimous
model passes were clean by editorial review. The paired sample suggests
a small yield improvement, with too much repetition to scale as written.

The [paired repair](../../scripts/dfm16_quota/paired_repair.py) retains
one parent per family, varies the reader requests and repairs local
continuity and grounding errors. It covers 14 Danish and 11 English
proposals. Use `python -m scripts.dfm16_quota.paired_repair read`,
then `audit`, then `register` once after all votes and editorial notes
are present. Original paired outcomes remain separate from these edits.

See [continued editorial review and quota receipts](dfm16-quota.md).
