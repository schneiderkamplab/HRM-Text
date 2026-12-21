# Conservative Faroese checker extensions

Run from the HRM-Text root:

```bash
printf 'Hvert seinnapart lesur hon. Eg hevur eina bók.\n' | python -m post_training.faroese.checker --language fo --dala
```

This combines an unchanged local Divvun release with a separately versioned
surface-rule layer and, with `--dala`, native CG rules derived from a pinned DaLA
export. Without `--dala`, only upstream plus surface rules run. `--local-only`
runs surface rules alone. Input must be a single Faroese prose paragraph. The
wrapper excludes quoted/code ranges for the local rules; callers can supply
additional protected character ranges. Native CLI use alone does not provide
that quote protection. No automatic rewriting or RL reward is implemented.

## Surface rules

The recurring-time table handles incompatible `hver`, `hvert`, `hvønn`, `hvørt`
and `hvørja` before these exact noun forms:

| Noun forms | Correct determiner |
|---|---|
| morgun, dag, seinnapart | hvønn |
| kvøld, ár | hvørt |
| nátt, viku | hvørja |

It changes only the determiner and preserves case. Nominative `hvør`, subject
forms `dagur`/`vika`, intervening modifiers, newlines and unknown nouns are not
rewritten. Thus `Hvør dagur er ymiskur` remains untouched. Sources include
[Málráðið](https://www.malrad.fo/starvsfolk-og-stovnsbygnadur),
[KVF's morning/afternoon/evening usage](https://kvf.fo/greinar/2020/03/16/barnasjonvarp-hvonn-morgun),
and [Snar's nátt examples](https://snar.fo/kvaedi/riddarakvaedi/ccf-151-moyin-og-sveinurin/ccf-151).

The reflexive rule changes `sig` to `seg` after listed øva forms only with a
simple third-person subject context. It abstains for first/second-person,
embedding and competing pronoun contexts. `ein hjelm` receives a separate
spelling suggestion `ein hjálm`; this is not labelled a grammar rule.

## DaLA-derived native rules

`scripts/derive_faroese_dala_cg.py` builds three traced first-person verb checks.
`scripts/derive_faroese_dala_agreement.py` builds 1,985 lexical rules (190 adjective
gender, 42 adjective number, 486 adjective case and 1,267 preposition-case
mappings). These are lexical mappings, not 1,985 independently validated grammar
principles. The scripts preserve the upstream bundle, write explicit CG source
and mapping provenance under `rules/`, and compile to a separate local bundle.

Only single-feature substitutions are used; 37 multi-feature mappings are
excluded. Attributive adjective checks require an adjacent common noun with
unambiguous matching gender/number/case analyses. A surviving correct adjective
reading vetoes the correction. Proper-name and adjacent coordination readings
are excluded. Case government follows the DaLA controllers `frá`, `hjá` (dative)
and `til` (genitive) for attested noun mappings, with an immediate preposition
and no surviving correct-case reading. This narrow genitive coverage is not a
blanket prohibition on other `til` constructions. Inflected alternatives,
idioms and parser/morphology errors still need native review.

DaLA is a corruption generator, not an independent grammar oracle. Source
mappings are not inverted indiscriminately. Ordinal/determiner agreement,
predicative agreement, distant dependencies, multiple interacting errors and
ambiguous spatial prepositions remain outside this version.

## Findings and limitations

62 regression/integration tests pass. Thirteen native verb checks also pass.
A diagnostic of 32 existing DaLA corruptions and their originals catches 16
corruptions, four in each family, and flags zero originals. These are training
examples consulted in development, not held-out or native-certified precision.
The current DaLA Python suite could not collect in the HRM environment because
spaCy is absent; the live tests above run the actual compiled Divvun pipeline.

On ten Mimir translations, the surface rules yield nine findings across eight
outputs: seven contextual improvements to existing Hver/Hvert spelling findings,
plus one sig and one hjelm finding. Native DaLA agreement/case rules add zero
findings on these translations. This does not measure total defect recall.
Semantic fidelity, wrong concepts, quantities and omissions belong to the LLM
judge/backtranslation. Grammar rules must not encode the story's intended facts.

JSON retains raw upstream/local findings and overlapping groups. Effective
findings count each overlapping group once; local context-specific suggestions
are preferred to generic spellchecker guesses. UTF-16 offsets are checked.
Checker failures raise errors rather than becoming clean results. These are
provisional rules, not qualified production RL rewards.


## Experimental reward calibration

`reward.py` implements the proposed decomposed reward, with a null/masked reward
for missing required evidence, capped semantic penalties, and a narrow weighted
rule allowlist. It is not wired into RL. Its defaults preserve the original
baseline; they are not recommended training parameters.

The 88-example family-split experiment failed calibration: no development setting
met both targets, and the frozen held-out configuration admitted 4/36 defects.
See `docs/reports/faroese_reward_calibration_20261204.md`, the human-readable
examples beside it, and `logs/analysis/faroese-reward-calibration-v2-20261204/`.
The selected experimental configuration removes the overall-quality weight but
still has semantic errors and length-diluted grammar penalties. Do not silently
use it as a production reward. Backtranslation retains zero numerical weight.


## Incremental reward experiment

`dense_reward.py` tests a source-normalized, uncapped learning signal. It counts
failed source obligations, conservative grammar findings and separate addition/
repetition penalties. Source length is fixed, so candidate padding cannot dilute
the numerical grammar penalty. `canonical_semantic_text` collapses exact copies
for semantic judgment; raw outputs still receive grammar/repetition penalties.
Identical canonical inputs must reuse judgments to avoid resampling noise.

On real-rollout paired edits, 34/40 corrections increase reward, three decrease
it and three tie. This supports a controlled pilot hypothesis, not production
admission. The full report is `docs/reports/faroese_rollout_reward_pairs_20261204.md`.
The scalar is not a probability and can go below −1; it is not wired into RL.
Uniform facts can overlap, lexical judge errors remain, and exact repetition
handling is not a general rule for tasks with legitimate refrains. The previous
capped reward and failed admission calibration are preserved unchanged.
