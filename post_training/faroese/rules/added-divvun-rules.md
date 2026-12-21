# Faroese rules added to the local Divvun checker

The pilot runs upstream Divvun with a Python rule layer and two local Constraint Grammar passes. The additions below are provisional. Native-speaker precision has yet to be established.

## Rules counted in the original pilot grammar reward

| Rule ID | Trigger | Suggested form |
|---|---|---|
| `local-fo-recurring-time` | One of `hver`, `hvert`, `hvørja`, `hvørt` immediately before **morgun** | **hvønn morgun** |
| `local-fo-recurring-time` | One of `hver`, `hvert`, `hvørja`, `hvørt` immediately before **dag** | **hvønn dag** |
| `local-fo-recurring-time` | One of `hver`, `hvert`, `hvørja`, `hvørt` immediately before **seinnapart** | **hvønn seinnapart** |
| `local-fo-recurring-time` | One of `hver`, `hvert`, `hvønn`, `hvørja` immediately before **kvøld** | **hvørt kvøld** |
| `local-fo-recurring-time` | One of `hver`, `hvert`, `hvønn`, `hvørja` immediately before **ár** | **hvørt ár** |
| `local-fo-recurring-time` | One of `hver`, `hvert`, `hvønn`, `hvørt` immediately before **nátt** | **hvørja nátt** |
| `local-fo-recurring-time` | One of `hver`, `hvert`, `hvønn`, `hvørt` immediately before **viku** | **hvørja viku** |
| `local-fo-reflexive` | **sig** after **øva, øvar, øvaði, øvaðu, øvdi** or **øvdu** in a simple clause beginning with **hann, hon, teir, tær** or **tey** | **seg** |
| `local-fo-helmet` | **ein hjelm** | **ein hjálm** |
| `local-dala-eg-hevur` | **eg hevur**, with **eg** analyzed as a first-person nominative singular pronoun and the verb as indicative | **eg havi** |
| `local-dala-eg-eru` | **eg eru**, with **eg** analyzed as a first-person nominative singular pronoun and the verb as indicative | **eg eri** |
| `local-dala-eg-varst` | **eg varst**, with **eg** analyzed as a first-person nominative singular pronoun and the verb as indicative | **eg var** |

The recurring-time rules change only the determiner. The reflexive rule skips clauses with competing pronouns or embedding markers. The wrapper protects recognized quoted spans, inline and fenced code, and URLs. Overlapping findings count once.

## Full-run profile fo-full-v3

The December 4 inclusion audit supersedes v2 for the 10K corpus. The new
profile enables 199 IDs. Context and spelling restrictions are part of the
policy. See the [complete selection](fo-full-v3.json) and the
[evaluation report](../../../logs/analysis/faroese-grpo-pilot-v1/divvun-inclusion-v3/report.md).

## Full-run profile fo-full-v2

The corpus-v2 reward configuration adds six local checker IDs. Reproduce the
profile with the checker flags `--language fo --dala --full-run`.

| Rule ID | Example | Suggestion |
|---|---|---|
| local-fo-car-subject | Bilen er gulur. | Bilurin er gulur. |
| local-fo-predicate-colour | Báturin er grøn. | Báturin er grønur. |
| local-fo-inverted-du | Talar du føroyskt? | Talar tú føroyskt? |
| local-fo-modal-mast | Tú måst lesa. | Tú mást lesa. |
| local-fo-hospital-preposition | Hann er på sjúkrahúsi. | Hann er á sjúkrahúsi. |
| local-fo-meget | Tað var meget gott. | Tað var sera gott. |

The colour rule checks five forms after four definite masculine nouns
and requires a clause-final predicate. The other rules require their
documented local contexts. These rules were developed on the 32 development
rows. Reach over the pilot draws is strongly influenced by repeated car
prompts. The new rules flagged zero of 10,000 corpus-v2 references and zero
of 8,192 external rollouts. Absence of flags does not establish error-free
translations or general precision.

## Additional DaLA agreement and case-government rules

The checker reports these rules for diagnosis. The original pilot counts six IDs. The full-run profile adds the six IDs in the preceding table. Each row below is one compiled pattern. Similar-looking rows can require different morphological readings. In the CG3 conditions, position 0 is the target, −1 is the preceding token and 1 is the following token. A C condition requires all surviving readings at that position to match.

[Python checker](../checker.py) · [Reward allowlist](../reward.py) · [First-person CG3](dala-eg-v1.cg3) · [Agreement and case CG3](dala-agreement-v1.cg3) · [Derivation records](dala-agreement-v1.provenance.json)

### Adjective gender (190 patterns)

| Rule ID | Flagged form → suggestion | Target reading and required context (CG3) |
|---|---|---|
| `local-dala-adjective_gender-0` | algildan → **algilt** | `("<algildan>" "algildur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-1` | alment → **almennan** | `("<alment>" "almennur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-2` | alment → **almennur** | `("<alment>" "almennur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-3` | alsamur → **alsamt** | `("<alsamur>" "alsamur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-4` | alstórt → **alstóran** | `("<alstórt>" "alstórur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-5` | borgarligan → **borgarligt** | `("<borgarligan>" "borgarligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-6` | breitt → **breiðan** | `("<breitt>" "breiður" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-7` | bretskt → **bretskur** | `("<bretskt>" "bretskur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-8` | bráðneyðugt → **bráðneyðugan** | `("<bráðneyðugt>" "bráðneyðugur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-9` | dagligan → **dagligt** | `("<dagligan>" "dagligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-10` | daglig → **dagligur** | `("<daglig>" "dagligur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-11` | danskt → **danskan** | `("<danskt>" "danskur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-12` | deiligan → **deiligt** | `("<deiligan>" "deiligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-13` | demokratiskt → **demokratiskan** | `("<demokratiskt>" "demokratiskur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-14` | egnan → **egið** | `("<egnan>" "egin" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-15` | egið → **egnan** | `("<egið>" "egin" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-16` | einstakt → **einstakan** | `("<einstakt>" "einstakur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-17` | einstakan → **einstakt** | `("<einstakan>" "einstakur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-18` | einstakt → **einstakur** | `("<einstakt>" "einstakur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-19` | endaligan → **endaligt** | `("<endaligan>" "endaligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-20` | fastan → **fast** | `("<fastan>" "fastur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-21` | fast → **fastan** | `("<fast>" "fastur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-22` | føst → **fastur** | `("<føst>" "fastur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-23` | fitt → **fittan** | `("<fitt>" "fittur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-24` | fjølbroytt → **fjølbroyttan** | `("<fjølbroytt>" "fjølbroyttur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-25` | franskt → **franskan** | `("<franskt>" "franskur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-26` | frálíkt → **frálíkan** | `("<frálíkt>" "frálíkur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-27` | frálíkan → **frálíkt** | `("<frálíkan>" "frálíkur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-28` | frælsur → **frælst** | `("<frælsur>" "frælsur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-29` | frælst → **frælsur** | `("<frælst>" "frælsur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-30` | fult → **fullan** | `("<fult>" "fullur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-31` | fullgott → **fullgóðan** | `("<fullgott>" "fullgóður" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-32` | fullkomnan → **fullkomið** | `("<fullkomnan>" "fullkomin" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-33` | full → **fullur** | `("<full>" "fullur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-34` | fullan → **fult** | `("<fullan>" "fullur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-35` | fullur → **fult** | `("<fullur>" "fullur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-36` | fyrisitingarligt → **fyrisitingarligur** | `("<fyrisitingarligt>" "fyrisitingarligur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-37` | fíggjarligt → **fíggjarligan** | `("<fíggjarligt>" "fíggjarligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-38` | fíggjarligan → **fíggjarligt** | `("<fíggjarligan>" "fíggjarligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-39` | fíggjarligur → **fíggjarligt** | `("<fíggjarligur>" "fíggjarligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-40` | fólkaræðisligt → **fólkaræðisligan** | `("<fólkaræðisligt>" "fólkaræðisligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-41` | føroyskt → **føroyskan** | `("<føroyskt>" "føroyskur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-42` | føroyskan → **føroyskt** | `("<føroyskan>" "føroyskur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-43` | føroyskur → **føroyskt** | `("<føroyskur>" "føroyskur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-44` | føroysk → **føroyskur** | `("<føroysk>" "føroyskur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-45` | føroyskt → **føroyskur** | `("<føroyskt>" "føroyskur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-46` | gagnlig → **gagnligur** | `("<gagnlig>" "gagnligur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-47` | gomul → **gamal** | `("<gomul>" "gamal" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-48` | gamalt → **gamlan** | `("<gamalt>" "gamal" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-49` | grammatiskt → **grammatiskan** | `("<grammatiskt>" "grammatiskur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-50` | greitt → **greiðan** | `("<greitt>" "greiður" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-51` | grikskt → **grikskan** | `("<grikskt>" "grikskur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-52` | grovt → **grovan** | `("<grovt>" "grovur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-53` | harður → **hart** | `("<harður>" "harður" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-54` | heilt → **heilan** | `("<heilt>" "heilur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-55` | heilsufrøðilig → **heilsufrøðiligur** | `("<heilsufrøðilig>" "heilsufrøðiligur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-56` | heilsugott → **heilsugóðan** | `("<heilsugott>" "heilsugóður" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-57` | heilur → **heilt** | `("<heilur>" "heilur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-58` | heilt → **heilur** | `("<heilt>" "heilur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-59` | herviligan → **herviligt** | `("<herviligan>" "herviligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-60` | holt → **hollan** | `("<holt>" "hollur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-61` | hvítan → **hvítt** | `("<hvítan>" "hvítur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-62` | hálvt → **hálvan** | `("<hálvt>" "hálvur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-63` | hálvan → **hálvt** | `("<hálvan>" "hálvur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-64` | hálvur → **hálvt** | `("<hálvur>" "hálvur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-65` | innspælt → **innspældan** | `("<innspælt>" "innspældur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-66` | kanadiskt → **kanadiskur** | `("<kanadiskt>" "kanadiskur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-67` | katólskt → **katólskur** | `("<katólskt>" "katólskur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-68` | keðiligan → **keðiligt** | `("<keðiligan>" "keðiligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-69` | kinesiskt → **kinesiskur** | `("<kinesiskt>" "kinesiskur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-70` | klassiskt → **klassiskan** | `("<klassiskt>" "klassiskur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-71` | kongaligt → **kongaligur** | `("<kongaligt>" "kongaligur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-72` | kristið → **kristnan** | `("<kristið>" "kristin" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-73` | kynsligt → **kynsligan** | `("<kynsligt>" "kynsligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-74` | kynsligan → **kynsligt** | `("<kynsligan>" "kynsligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-75` | langan → **langt** | `("<langan>" "langur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-76` | lang → **langt** | `("<lang>" "langur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-77` | lang → **langur** | `("<lang>" "langur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-78` | lutfalsligt → **lutfalsligan** | `("<lutfalsligt>" "lutfalsligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-79` | lutvísan → **lutvíst** | `("<lutvísan>" "lutvísur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-80` | lært → **lærdan** | `("<lært>" "lærdur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-81` | lítlan → **lítið** | `("<lítlan>" "lítil" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-82` | lítið → **lítlan** | `("<lítið>" "lítil" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-83` | lívleyst → **lívleysan** | `("<lívleyst>" "lívleysur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-84` | lógligt → **lógligan** | `("<lógligt>" "lógligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-85` | lýtaleysur → **lýtaleyst** | `("<lýtaleysur>" "lýtaleysur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-86` | mangt → **mangur** | `("<mangt>" "mangur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-87` | mentanarlig → **mentanarligur** | `("<mentanarlig>" "mentanarligur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-88` | mest → **mestan** | `("<mest>" "mestur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-89` | miðvísur → **miðvíst** | `("<miðvísur>" "miðvísur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-90` | munadygt → **munadyggan** | `("<munadygt>" "munadyggur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-91` | møguligan → **møguligt** | `("<møguligan>" "møguligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-92` | møguligur → **møguligt** | `("<møguligur>" "møguligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-93` | natúrligt → **natúrligan** | `("<natúrligt>" "natúrligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-94` | negativt → **negativan** | `("<negativt>" "negativur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-95` | neyvt → **neyvan** | `("<neyvt>" "neyvur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-96` | neyðugt → **neyðugan** | `("<neyðugt>" "neyðugur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-97` | neyðugan → **neyðugt** | `("<neyðugan>" "neyðugur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-98` | norskt → **norskan** | `("<norskt>" "norskur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-99` | norsk → **norskur** | `("<norsk>" "norskur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-100` | næst → **næstan** | `("<næst>" "næstur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-101` | nýtt → **nýggjan** | `("<nýtt>" "nýggjur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-102` | nýggj → **nýggjur** | `("<nýggj>" "nýggjur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-103` | nýmálsligur → **nýmálsligt** | `("<nýmálsligur>" "nýmálsligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-104` | persónligt → **persónligur** | `("<persónligt>" "persónligur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-105` | politiskan → **politiskt** | `("<politiskan>" "politiskur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-106` | politiskur → **politiskt** | `("<politiskur>" "politiskur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-107` | politisk → **politiskur** | `("<politisk>" "politiskur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-108` | radikalan → **radikalt** | `("<radikalan>" "radikalur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-109` | raskt → **raskur** | `("<raskt>" "raskur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-110` | regluleysan → **regluleyst** | `("<regluleysan>" "regluleysur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-111` | regluligt → **regluligan** | `("<regluligt>" "regluligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-112` | reitt → **reiðan** | `("<reitt>" "reiður" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-113` | reyðan → **reytt** | `("<reyðan>" "reyður" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-114` | ringt → **ringan** | `("<ringt>" "ringur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-115` | russiskt → **russiskan** | `("<russiskt>" "russiskur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-116` | rætt → **rættan** | `("<rætt>" "rættur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-117` | rættarligt → **rættarligan** | `("<rættarligt>" "rættarligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-118` | rættarligur → **rættarligt** | `("<rættarligur>" "rættarligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-119` | rættiligt → **rættiligur** | `("<rættiligt>" "rættiligur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-120` | rættulig → **rættuligur** | `("<rættulig>" "rættuligur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-121` | rættvísan → **rættvíst** | `("<rættvísan>" "rættvísur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-122` | rúmdan → **rúmt** | `("<rúmdan>" "rúmdur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-123` | samfelagsligan → **samfelagsligt** | `("<samfelagsligan>" "samfelagsligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-124` | samlitt → **samlittan** | `("<samlitt>" "samlittur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-125` | sannan → **satt** | `("<sannan>" "sannur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-126` | sein → **seinur** | `("<sein>" "seinur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-127` | seksuell → **seksuellur** | `("<seksuell>" "seksuellur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-128` | serligt → **serligan** | `("<serligt>" "serligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-129` | serligan → **serligt** | `("<serligan>" "serligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-130` | serligur → **serligt** | `("<serligur>" "serligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-131` | serlig → **serligur** | `("<serlig>" "serligur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-132` | serligt → **serligur** | `("<serligt>" "serligur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-133` | serstakt → **serstakan** | `("<serstakt>" "serstakur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-134` | serstakur → **serstakt** | `("<serstakur>" "serstakur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-135` | sjálvlærd → **sjálvlærdur** | `("<sjálvlærd>" "sjálvlærdur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-136` | sjálvstøðugt → **sjálvstøðugan** | `("<sjálvstøðugt>" "sjálvstøðugur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-137` | sjálvstøðugur → **sjálvstøðugt** | `("<sjálvstøðugur>" "sjálvstøðugur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-138` | skaldsligt → **skaldsligan** | `("<skaldsligt>" "skaldsligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-139` | skilaleysan → **skilaleyst** | `("<skilaleysan>" "skilaleysur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-140` | skrivligan → **skrivligt** | `("<skrivligan>" "skrivligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-141` | skrivligt → **skrivligur** | `("<skrivligt>" "skrivligur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-142` | slakt → **slakur** | `("<slakt>" "slakur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-143` | sosialt → **sosialan** | `("<sosialt>" "sosialur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-144` | sosialan → **sosialt** | `("<sosialan>" "sosialur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-145` | sterkt → **sterkan** | `("<sterkt>" "sterkur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-146` | sterkan → **sterkt** | `("<sterkan>" "sterkur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-147` | stórt → **stóran** | `("<stórt>" "stórur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-148` | stóran → **stórt** | `("<stóran>" "stórur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-149` | stórur → **stórt** | `("<stórur>" "stórur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-150` | stór → **stórur** | `("<stór>" "stórur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-151` | stórt → **stórur** | `("<stórt>" "stórur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-152` | stórvaksið → **stórvaksnan** | `("<stórvaksið>" "stórvaksin" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-153` | størst → **størstan** | `("<størst>" "størstur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-154` | stýrdan → **stýrt** | `("<stýrdan>" "stýrdur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-155` | sundurbrotnan → **sundurbrotið** | `("<sundurbrotnan>" "sundurbrotin" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-156` | svensk → **svenskur** | `("<svensk>" "svenskur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-157` | teknisk → **tekniskur** | `("<teknisk>" "tekniskur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-158` | toksiskur → **toksiskt** | `("<toksiskur>" "toksiskur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-159` | treytaleysan → **treytaleyst** | `("<treytaleysan>" "treytaleysur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-160` | trygt → **tryggan** | `("<trygt>" "tryggur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-161` | tungt → **tungan** | `("<tungt>" "tungur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-162` | turran → **turt** | `("<turran>" "turrur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-163` | tvørfakligt → **tvørfakligan** | `("<tvørfakligt>" "tvørfakligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-164` | tvørfakligan → **tvørfakligt** | `("<tvørfakligan>" "tvørfakligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-165` | tvørfakligur → **tvørfakligt** | `("<tvørfakligur>" "tvørfakligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-166` | tílíkt → **tílíkan** | `("<tílíkt>" "tílíkur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-167` | tøkiligan → **tøkiligt** | `("<tøkiligan>" "tøkiligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-168` | tøknilig → **tøkniligur** | `("<tøknilig>" "tøkniligur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-169` | týskt → **týskan** | `("<týskt>" "týskur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-170` | umsitingarligt → **umsitingarligan** | `("<umsitingarligt>" "umsitingarligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-171` | vanligt → **vanligan** | `("<vanligt>" "vanligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-172` | vanligan → **vanligt** | `("<vanligan>" "vanligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-173` | vanlig → **vanligur** | `("<vanlig>" "vanligur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-174` | veldigur → **veldigt** | `("<veldigur>" "veldigur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-175` | verkligan → **verkligt** | `("<verkligan>" "verkligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-176` | veruligur → **veruligt** | `("<veruligur>" "veruligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-177` | ymiskt → **ymiskan** | `("<ymiskt>" "ymiskur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-178` | álvarsligan → **álvarsligt** | `("<álvarsligan>" "álvarsligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-179` | árligan → **árligt** | `("<árligan>" "árligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-180` | átrúnaðarligt → **átrúnaðarligur** | `("<átrúnaðarligt>" "átrúnaðarligur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-181` | ávíst → **ávísan** | `("<ávíst>" "ávísur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-182` | ævigan → **ævigt** | `("<ævigan>" "ævigur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-183` | óbygt → **óbygdan** | `("<óbygt>" "óbygdur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-184` | óbótaligt → **óbótaligan** | `("<óbótaligt>" "óbótaligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-185` | ógvusligan → **ógvusligt** | `("<ógvusligan>" "ógvusligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-186` | óneyðugt → **óneyðugan** | `("<óneyðugt>" "óneyðugur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-187` | óneyðugan → **óneyðugt** | `("<óneyðugan>" "óneyðugur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-188` | óvanligt → **óvanligan** | `("<óvanligt>" "óvanligur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_gender-189` | øgilig → **øgiligur** | `("<øgilig>" "øgiligur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |

### Adjective number (42 patterns)

| Rule ID | Flagged form → suggestion | Target reading and required context (CG3) |
|---|---|---|
| `local-dala-adjective_number-190` | danskir → **danskur** | `("<danskir>" "danskur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-191` | einsamallir → **einsamallur** | `("<einsamallir>" "einsamallur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-192` | einsligir → **einsligur** | `("<einsligir>" "einsligur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-193` | einstakir → **einstakur** | `("<einstakir>" "einstakur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-194` | fastir → **fastur** | `("<fastir>" "fastur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-195` | franskir → **franskur** | `("<franskir>" "franskur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-196` | funktionellur → **funktionellir** | `("<funktionellur>" "funktionellur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-197` | fátækir → **fátækur** | `("<fátækir>" "fátækur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-198` | fíggjarligir → **fíggjarligur** | `("<fíggjarligir>" "fíggjarligur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-199` | føroyskir → **føroyskur** | `("<føroyskir>" "føroyskur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-200` | gamlir → **gamal** | `("<gamlir>" "gamal" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-201` | giftur → **giftir** | `("<giftur>" "giftur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-202` | hetlendskir → **hetlendskur** | `("<hetlendskir>" "hetlendskur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-203` | indiskir → **indiskur** | `("<indiskir>" "indiskur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-204` | kirurgiskir → **kirurgiskur** | `("<kirurgiskir>" "kirurgiskur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-205` | kvinnuligur → **kvinnuligir** | `("<kvinnuligur>" "kvinnuligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-206` | kynsligir → **kynsligur** | `("<kynsligir>" "kynsligur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-207` | leikir → **leikur** | `("<leikir>" "leikur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-208` | nýggjur → **nýggir** | `("<nýggjur>" "nýggjur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-209` | nýggir → **nýggjur** | `("<nýggir>" "nýggjur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-210` | persónligir → **persónligur** | `("<persónligir>" "persónligur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-211` | politiskir → **politiskur** | `("<politiskir>" "politiskur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-212` | serligir → **serligur** | `("<serligir>" "serligur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-213` | sjónligir → **sjónligur** | `("<sjónligir>" "sjónligur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-214` | slakur → **slakir** | `("<slakur>" "slakur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-215` | slakir → **slakur** | `("<slakir>" "slakur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-216` | sterkir → **sterkur** | `("<sterkir>" "sterkur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-217` | stuttir → **stuttur** | `("<stuttir>" "stuttur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-218` | stórt → **stór** | `("<stórt>" "stórur" A Neu Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-219` | stórt → **stór** | `("<stórt>" "stórur" A Neu Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-220` | stórur → **stórir** | `("<stórur>" "stórur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-221` | stórir → **stórur** | `("<stórir>" "stórur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-222` | sunnir → **sunnur** | `("<sunnir>" "sunnur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-223` | syrgiligir → **syrgiligur** | `("<syrgiligir>" "syrgiligur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-224` | tekniskir → **tekniskur** | `("<tekniskir>" "tekniskur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-225` | vanligir → **vanligur** | `("<vanligir>" "vanligur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-226` | veruligur → **veruligir** | `("<veruligur>" "veruligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-227` | vinnuligur → **vinnuligir** | `("<vinnuligur>" "vinnuligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-228` | átrúnaðarligir → **átrúnaðarligur** | `("<átrúnaðarligir>" "átrúnaðarligur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-229` | óbrúktur → **óbrúktir** | `("<óbrúktur>" "óbrúktur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-230` | ógiftur → **ógiftir** | `("<ógiftur>" "ógiftur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_number-231` | óskepnuligir → **óskepnuligur** | `("<óskepnuligir>" "óskepnuligur" A Msc Pl Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |

### Adjective case (486 patterns)

| Rule ID | Flagged form → suggestion | Target reading and required context (CG3) |
|---|---|---|
| `local-dala-adjective_case-232` | alnum → **alin** | `("<alnum>" "alin" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-233` | alnum → **alin** | `("<alnum>" "alin" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-234` | alnum → **alin** | `("<alnum>" "alin" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-235` | alljósur → **alljósan** | `("<alljósur>" "alljósur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-236` | almennum → **almennan** | `("<almennum>" "almennur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-237` | almennur → **almennan** | `("<almennur>" "almennur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-238` | almennum → **almennir** | `("<almennum>" "almennur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-239` | alstórs → **alstóran** | `("<alstórs>" "alstórur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-240` | alstórur → **alstóran** | `("<alstórur>" "alstórur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-241` | andaligs → **andaligt** | `("<andaligs>" "andaligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-242` | andaligs → **andaligt** | `("<andaligs>" "andaligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-243` | andligum → **andlig** | `("<andligum>" "andligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-244` | andligum → **andlig** | `("<andligum>" "andligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-245` | avmarkaðar → **avmarkaðari** | `("<avmarkaðar>" "avmarkaður" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-246` | beinur → **beinan** | `("<beinur>" "beinur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-247` | blóðugs → **blóðugt** | `("<blóðugs>" "blóðugur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-248` | blóðugs → **blóðugt** | `("<blóðugs>" "blóðugur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-249` | borgarligar → **borgarligari** | `("<borgarligar>" "borgarligur" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-250` | botnleysrar → **botnleysari** | `("<botnleysrar>" "botnleysur" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-251` | breiður → **breiðan** | `("<breiður>" "breiður" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-252` | bretskum → **bretsk** | `("<bretskum>" "bretskur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-253` | bretskum → **bretsk** | `("<bretskum>" "bretskur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-254` | bretskum → **bretskur** | `("<bretskum>" "bretskur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-255` | búskaparligur → **búskaparligan** | `("<búskaparligur>" "búskaparligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-256` | búskaparligum → **búskaparligir** | `("<búskaparligum>" "búskaparligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-257` | búskaparligs → **búskaparligt** | `("<búskaparligs>" "búskaparligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-258` | búskaparligs → **búskaparligt** | `("<búskaparligs>" "búskaparligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-259` | dagligs → **dagligt** | `("<dagligs>" "dagligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-260` | dagligs → **dagligt** | `("<dagligs>" "dagligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-261` | dansks → **danskan** | `("<dansks>" "danskur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-262` | deyðum → **deyðir** | `("<deyðum>" "deyður" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-263` | deyðan → **deyður** | `("<deyðan>" "deyður" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-264` | deyðum → **deyður** | `("<deyðum>" "deyður" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-265` | dugnaligum → **dugnaligt** | `("<dugnaligum>" "dugnaligur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-266` | dugnaligum → **dugnaligt** | `("<dugnaligum>" "dugnaligur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-267` | egnum → **egin** | `("<egnum>" "egin" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-268` | egnum → **egin** | `("<egnum>" "egin" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-269` | egnum → **egin** | `("<egnum>" "egin" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-270` | egnum → **egið** | `("<egnum>" "egin" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-271` | egins → **egið** | `("<egins>" "egin" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-272` | egnum → **egið** | `("<egnum>" "egin" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-273` | egins → **egið** | `("<egins>" "egin" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-274` | egnum → **egnan** | `("<egnum>" "egin" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-275` | egins → **egnan** | `("<egins>" "egin" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-276` | egnar → **egnari** | `("<egnar>" "egin" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-277` | egin → **egnari** | `("<egin>" "egin" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-278` | einføldum → **einfalt** | `("<einføldum>" "einfaldur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-279` | einføldum → **einfalt** | `("<einføldum>" "einfaldur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-280` | einoygdum → **einoygt** | `("<einoygdum>" "einoygdur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-281` | einoygdum → **einoygt** | `("<einoygdum>" "einoygdur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-282` | einstakur → **einstakan** | `("<einstakur>" "einstakur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-283` | einstøkum → **einstakar** | `("<einstøkum>" "einstakur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-284` | einstøkum → **einstakar** | `("<einstøkum>" "einstakur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-285` | einstøkum → **einstakar** | `("<einstøkum>" "einstakur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-286` | einstøkum → **einstakir** | `("<einstøkum>" "einstakur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-287` | einstaks → **einstakt** | `("<einstaks>" "einstakur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-288` | einstaks → **einstakt** | `("<einstaks>" "einstakur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-289` | einstaks → **einstakur** | `("<einstaks>" "einstakur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-290` | einstøkum → **einstøk** | `("<einstøkum>" "einstakur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-291` | einstøkum → **einstøk** | `("<einstøkum>" "einstakur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-292` | endaligum → **endalig** | `("<endaligum>" "endaligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-293` | endaligum → **endalig** | `("<endaligum>" "endaligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-294` | endaligs → **endaligt** | `("<endaligs>" "endaligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-295` | endaligs → **endaligt** | `("<endaligs>" "endaligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-296` | endaligs → **endaligur** | `("<endaligs>" "endaligur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-297` | ensks → **enskt** | `("<ensks>" "enskur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-298` | ensks → **enskt** | `("<ensks>" "enskur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-299` | evropeiskum → **evropeisk** | `("<evropeiskum>" "evropeiskur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-300` | evropeiskum → **evropeisk** | `("<evropeiskum>" "evropeiskur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-301` | fakligum → **faklig** | `("<fakligum>" "fakligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-302` | fakligum → **faklig** | `("<fakligum>" "fakligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-303` | fakligur → **fakligan** | `("<fakligur>" "fakligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-304` | faklig → **fakligari** | `("<faklig>" "fakligur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-305` | fakligs → **fakligt** | `("<fakligs>" "fakligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-306` | fakligs → **fakligt** | `("<fakligs>" "fakligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-307` | føstum → **fastan** | `("<føstum>" "fastur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-308` | føstum → **fastur** | `("<føstum>" "fastur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-309` | fesks → **feskan** | `("<fesks>" "feskur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-310` | flats → **flatt** | `("<flats>" "flatur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-311` | flats → **flatt** | `("<flats>" "flatur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-312` | formligs → **formligt** | `("<formligs>" "formligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-313` | formligs → **formligt** | `("<formligs>" "formligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-314` | fornar → **fornari** | `("<fornar>" "fornur" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-315` | framfýsnum → **framfýsnir** | `("<framfýsnum>" "framfýsin" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-316` | framkomnum → **framkomin** | `("<framkomnum>" "framkomin" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-317` | framkomnum → **framkomin** | `("<framkomnum>" "framkomin" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-318` | framkomnum → **framkomin** | `("<framkomnum>" "framkomin" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-319` | fremmands → **fremmant** | `("<fremmands>" "fremmandur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-320` | fremmands → **fremmant** | `("<fremmands>" "fremmandur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-321` | frysts → **frystan** | `("<frysts>" "frystur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-322` | frystur → **frystan** | `("<frystur>" "frystur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-323` | frískum → **frískt** | `("<frískum>" "frískur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-324` | frískum → **frískt** | `("<frískum>" "frískur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-325` | fríðum → **frítt** | `("<fríðum>" "fríður" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-326` | fríðs → **frítt** | `("<fríðs>" "fríður" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-327` | fríðum → **frítt** | `("<fríðum>" "fríður" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-328` | fríðs → **frítt** | `("<fríðs>" "fríður" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-329` | fuls → **fullan** | `("<fuls>" "fullur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-330` | fullur → **fullan** | `("<fullur>" "fullur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-331` | fullar → **fullari** | `("<fullar>" "fullur" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-332` | full → **fullari** | `("<full>" "fullur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-333` | fullgóðum → **fullgóðan** | `("<fullgóðum>" "fullgóður" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-334` | fuls → **fult** | `("<fuls>" "fullur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-335` | fuls → **fult** | `("<fuls>" "fullur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-336` | fyrigeviligum → **fyrigeviligar** | `("<fyrigeviligum>" "fyrigeviligur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-337` | fyrigeviligum → **fyrigeviligar** | `("<fyrigeviligum>" "fyrigeviligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-338` | fyrigeviligum → **fyrigeviligar** | `("<fyrigeviligum>" "fyrigeviligur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-339` | fyrisitingarligum → **fyrisitingarlig** | `("<fyrisitingarligum>" "fyrisitingarligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-340` | fyrisitingarligum → **fyrisitingarlig** | `("<fyrisitingarligum>" "fyrisitingarligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-341` | fátækum → **fátæk** | `("<fátækum>" "fátækur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-342` | fátækum → **fátæk** | `("<fátækum>" "fátækur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-343` | fátæks → **fátækt** | `("<fátæks>" "fátækur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-344` | fátæks → **fátækt** | `("<fátæks>" "fátækur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-345` | fíggjarligs → **fíggjarligan** | `("<fíggjarligs>" "fíggjarligur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-346` | fíggjarligur → **fíggjarligan** | `("<fíggjarligur>" "fíggjarligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-347` | fíggjarligum → **fíggjarligar** | `("<fíggjarligum>" "fíggjarligur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-348` | fíggjarligum → **fíggjarligar** | `("<fíggjarligum>" "fíggjarligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-349` | fíggjarligum → **fíggjarligar** | `("<fíggjarligum>" "fíggjarligur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-350` | fíggjarligum → **fíggjarligir** | `("<fíggjarligum>" "fíggjarligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-351` | fíggjarligs → **fíggjarligt** | `("<fíggjarligs>" "fíggjarligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-352` | fíggjarligs → **fíggjarligt** | `("<fíggjarligs>" "fíggjarligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-353` | føroyskum → **føroysk** | `("<føroyskum>" "føroyskur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-354` | føroyskum → **føroysk** | `("<føroyskum>" "føroyskur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-355` | føroyskum → **føroyskan** | `("<føroyskum>" "føroyskur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-356` | føroyskur → **føroyskan** | `("<føroyskur>" "føroyskur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-357` | føroysk → **føroyskari** | `("<føroysk>" "føroyskur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-358` | føroyskum → **føroyskt** | `("<føroyskum>" "føroyskur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-359` | føroysks → **føroyskt** | `("<føroysks>" "føroyskur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-360` | føroyskum → **føroyskt** | `("<føroyskum>" "føroyskur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-361` | føroysks → **føroyskt** | `("<føroysks>" "føroyskur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-362` | føroyskum → **føroyskur** | `("<føroyskum>" "føroyskur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-363` | gamlan → **gamal** | `("<gamlan>" "gamal" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-364` | gamal → **gamlan** | `("<gamal>" "gamal" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-365` | gamlar → **gamlari** | `("<gamlar>" "gamal" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-366` | gomlum → **gamlir** | `("<gomlum>" "gamal" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-367` | giftra → **giftir** | `("<giftra>" "giftur" A Msc Pl Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-368` | glaður → **glaðan** | `("<glaður>" "glaður" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-369` | glæsiligum → **glæsilig** | `("<glæsiligum>" "glæsiligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-370` | glæsiligum → **glæsilig** | `("<glæsiligum>" "glæsiligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-371` | greiður → **greiðan** | `("<greiður>" "greiður" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-372` | grikskum → **grikskur** | `("<grikskum>" "grikskur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-373` | grovur → **grovan** | `("<grovur>" "grovur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-374` | grøns → **grønan** | `("<grøns>" "grønur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-375` | grønur → **grønan** | `("<grønur>" "grønur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-376` | grønum → **grønt** | `("<grønum>" "grønur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-377` | grønum → **grønt** | `("<grønum>" "grønur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-378` | gudleysum → **gudleysan** | `("<gudleysum>" "gudleysur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-379` | góðkendum → **góðkendir** | `("<góðkendum>" "góðkendur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-380` | harðs → **harðan** | `("<harðs>" "harður" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-381` | harðar → **harðari** | `("<harðar>" "harður" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-382` | hørð → **harðari** | `("<hørð>" "harður" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-383` | harðligs → **harðligan** | `("<harðligs>" "harðligur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-384` | harðligs → **harðligt** | `("<harðligs>" "harðligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-385` | harðligs → **harðligt** | `("<harðligs>" "harðligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-386` | heilum → **heil** | `("<heilum>" "heilur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-387` | heilum → **heil** | `("<heilum>" "heilur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-388` | heilags → **heilagt** | `("<heilags>" "heilagur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-389` | heilags → **heilagt** | `("<heilags>" "heilagur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-390` | heilagan → **heilagur** | `("<heilagan>" "heilagur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-391` | heils → **heilan** | `("<heils>" "heilur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-392` | heilum → **heilar** | `("<heilum>" "heilur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-393` | heilum → **heilar** | `("<heilum>" "heilur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-394` | heilum → **heilar** | `("<heilum>" "heilur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-395` | heilsugóður → **heilsugóðan** | `("<heilsugóður>" "heilsugóður" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-396` | heils → **heilt** | `("<heils>" "heilur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-397` | heils → **heilt** | `("<heils>" "heilur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-398` | heimleysum → **heimleys** | `("<heimleysum>" "heimleysur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-399` | heimleysum → **heimleys** | `("<heimleysum>" "heimleysur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Gen Indef)) (1C (N Msc Sg Gen)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-400` | heimleysum → **heimleys** | `("<heimleysum>" "heimleysur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Gen Indef)) (1C (N Neu Sg Gen)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-401` | heimleysum → **heimleys** | `("<heimleysum>" "heimleysur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-402` | heimligs → **heimligt** | `("<heimligs>" "heimligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-403` | heimligs → **heimligt** | `("<heimligs>" "heimligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-404` | hernaðarligum → **hernaðarligir** | `("<hernaðarligum>" "hernaðarligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-405` | hernaðarligs → **hernaðarligt** | `("<hernaðarligs>" "hernaðarligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-406` | hernaðarligs → **hernaðarligt** | `("<hernaðarligs>" "hernaðarligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-407` | hildnum → **hildnar** | `("<hildnum>" "hildin" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-408` | hildnum → **hildnar** | `("<hildnum>" "hildin" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-409` | hildnum → **hildnar** | `("<hildnum>" "hildin" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-410` | hollur → **hollan** | `("<hollur>" "hollur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-411` | humoristiskur → **humoristiskan** | `("<humoristiskur>" "humoristiskur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-412` | hvít → **hvítari** | `("<hvít>" "hvítur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-413` | hvíts → **hvítt** | `("<hvíts>" "hvítur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-414` | hvíts → **hvítt** | `("<hvíts>" "hvítur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-415` | hálvur → **hálvan** | `("<hálvur>" "hálvur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-416` | hálvar → **hálvari** | `("<hálvar>" "hálvur" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-417` | hálvum → **hálvt** | `("<hálvum>" "hálvur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-418` | hálvum → **hálvt** | `("<hálvum>" "hálvur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-419` | inniligs → **inniligt** | `("<inniligs>" "inniligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-420` | inniligs → **inniligt** | `("<inniligs>" "inniligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-421` | jaligs → **jaligan** | `("<jaligs>" "jaligur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-422` | jøvnum → **javnan** | `("<jøvnum>" "javnur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-423` | javns → **javnan** | `("<javns>" "javnur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-424` | kaldum → **kalt** | `("<kaldum>" "kaldur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-425` | kaldum → **kalt** | `("<kaldum>" "kaldur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-426` | kinverskar → **kinverskari** | `("<kinverskar>" "kinverskur" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-427` | klassiskur → **klassiskan** | `("<klassiskur>" "klassiskur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-428` | knappligs → **knappligt** | `("<knappligs>" "knappligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-429` | knappligs → **knappligt** | `("<knappligs>" "knappligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-430` | kritisks → **kritiskan** | `("<kritisks>" "kritiskur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-431` | kropsligs → **kropsligt** | `("<kropsligs>" "kropsligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-432` | kropsligs → **kropsligt** | `("<kropsligs>" "kropsligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-433` | kurdiskum → **kurdiskan** | `("<kurdiskum>" "kurdiskur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-434` | kvinnuligum → **kvinnuligir** | `("<kvinnuligum>" "kvinnuligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-435` | kvinnuligs → **kvinnuligur** | `("<kvinnuligs>" "kvinnuligur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-436` | kynsligum → **kynslig** | `("<kynsligum>" "kynsligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-437` | kynsligum → **kynslig** | `("<kynsligum>" "kynsligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-438` | kynsligum → **kynsligan** | `("<kynsligum>" "kynsligur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-439` | kynsligum → **kynsligt** | `("<kynsligum>" "kynsligur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-440` | kynsligum → **kynsligt** | `("<kynsligum>" "kynsligur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-441` | longum → **langan** | `("<longum>" "langur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-442` | langrar → **langari** | `("<langrar>" "langur" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-443` | lang → **langari** | `("<lang>" "langur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-444` | leikum → **leikar** | `("<leikum>" "leikur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-445` | leikum → **leikar** | `("<leikum>" "leikur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-446` | leikum → **leikar** | `("<leikum>" "leikur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-447` | likamligum → **likamlig** | `("<likamligum>" "likamligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-448` | likamligum → **likamlig** | `("<likamligum>" "likamligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-449` | longum → **long** | `("<longum>" "langur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-450` | langara → **long** | `("<langara>" "langur" A Neu Pl Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-451` | longum → **long** | `("<longum>" "langur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-452` | langara → **long** | `("<langara>" "langur" A Neu Pl Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-453` | lítlum → **lítil** | `("<lítlum>" "lítil" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-454` | lítlum → **lítil** | `("<lítlum>" "lítil" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-455` | lítlum → **lítil** | `("<lítlum>" "lítil" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-456` | lítlum → **lítið** | `("<lítlum>" "lítil" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-457` | lítils → **lítið** | `("<lítils>" "lítil" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-458` | lítlum → **lítið** | `("<lítlum>" "lítil" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-459` | lítils → **lítið** | `("<lítils>" "lítil" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-460` | lítils → **lítlan** | `("<lítils>" "lítil" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-461` | lítlar → **lítlari** | `("<lítlar>" "lítil" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-462` | lívlangum → **lívlangt** | `("<lívlangum>" "lívlangur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-463` | lívlangum → **lívlangt** | `("<lívlangum>" "lívlangur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-464` | løgins → **løgnan** | `("<løgins>" "løgin" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-465` | lýtaleysum → **lýtaleysan** | `("<lýtaleysum>" "lýtaleysur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-466` | mongum → **mangur** | `("<mongum>" "mangur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-467` | mannligs → **mannligur** | `("<mannligs>" "mannligur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-468` | margháttligum → **margháttligur** | `("<margháttligum>" "margháttligur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-469` | munnligum → **munnligir** | `("<munnligum>" "munnligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-470` | málsligum → **málsligan** | `("<málsligum>" "málsligur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-471` | málsligur → **málsligan** | `("<málsligur>" "málsligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-472` | málsligum → **málsligir** | `("<málsligum>" "málsligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-473` | møguligum → **møgulig** | `("<møguligum>" "møguligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-474` | møguligum → **møgulig** | `("<møguligum>" "møguligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-475` | møguligur → **møguligan** | `("<møguligur>" "møguligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-476` | møguligum → **møguligar** | `("<møguligum>" "møguligur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-477` | møguligum → **møguligar** | `("<møguligum>" "møguligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-478` | møguligum → **møguligar** | `("<møguligum>" "møguligur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-479` | møguligs → **møguligt** | `("<møguligs>" "møguligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-480` | møguligs → **møguligt** | `("<møguligs>" "møguligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-481` | møguligan → **møguligur** | `("<møguligan>" "møguligur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-482` | neiligum → **neilig** | `("<neiligum>" "neiligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-483` | neiligum → **neilig** | `("<neiligum>" "neiligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-484` | neutrals → **neutralan** | `("<neutrals>" "neutralur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-485` | neyðugs → **neyðugan** | `("<neyðugs>" "neyðugur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-486` | neyðugur → **neyðugan** | `("<neyðugur>" "neyðugur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-487` | neyðugum → **neyðugar** | `("<neyðugum>" "neyðugur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-488` | neyðugum → **neyðugar** | `("<neyðugum>" "neyðugur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-489` | neyðugum → **neyðugar** | `("<neyðugum>" "neyðugur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-490` | norskum → **norskan** | `("<norskum>" "norskur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-491` | næstur → **næstan** | `("<næstur>" "næstur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-492` | nýggjum → **nýggir** | `("<nýggjum>" "nýggjur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-493` | nýggjum → **nýggj** | `("<nýggjum>" "nýggjur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-494` | nýggjum → **nýggj** | `("<nýggjum>" "nýggjur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-495` | nýs → **nýggjan** | `("<nýs>" "nýggjur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-496` | nýggjur → **nýggjan** | `("<nýggjur>" "nýggjur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-497` | nýggjum → **nýggjar** | `("<nýggjum>" "nýggjur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-498` | nýggjum → **nýggjar** | `("<nýggjum>" "nýggjur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-499` | nýggjum → **nýggjar** | `("<nýggjum>" "nýggjur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-500` | nýggjar → **nýggjari** | `("<nýggjar>" "nýggjur" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-501` | nýggj → **nýggjari** | `("<nýggj>" "nýggjur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-502` | nýggjan → **nýggjur** | `("<nýggjan>" "nýggjur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-503` | nývaldra → **nývaldir** | `("<nývaldra>" "nývaldur" A Msc Pl Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-504` | peningaligum → **peningalig** | `("<peningaligum>" "peningaligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-505` | peningaligum → **peningalig** | `("<peningaligum>" "peningaligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-506` | politiskum → **politiskan** | `("<politiskum>" "politiskur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-507` | politiskur → **politiskan** | `("<politiskur>" "politiskur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-508` | politiskum → **politiskir** | `("<politiskum>" "politiskur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-509` | politiskum → **politiskt** | `("<politiskum>" "politiskur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-510` | politisks → **politiskt** | `("<politisks>" "politiskur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-511` | politiskum → **politiskt** | `("<politiskum>" "politiskur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-512` | politisks → **politiskt** | `("<politisks>" "politiskur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-513` | politiskum → **politiskur** | `("<politiskum>" "politiskur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-514` | positivum → **positivt** | `("<positivum>" "positivur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-515` | positivum → **positivt** | `("<positivum>" "positivur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-516` | praktiskum → **praktiskan** | `("<praktiskum>" "praktiskur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-517` | regluligum → **regluligar** | `("<regluligum>" "regluligur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-518` | regluligum → **regluligar** | `("<regluligum>" "regluligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-519` | regluligum → **regluligar** | `("<regluligum>" "regluligur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-520` | regluligum → **regluligt** | `("<regluligum>" "regluligur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-521` | regluligs → **regluligt** | `("<regluligs>" "regluligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-522` | regluligum → **regluligt** | `("<regluligum>" "regluligur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-523` | regluligs → **regluligt** | `("<regluligs>" "regluligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-524` | reins → **reinan** | `("<reins>" "reinur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-525` | reiðum → **reiðan** | `("<reiðum>" "reiður" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-526` | reyðum → **reytt** | `("<reyðum>" "reyður" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-527` | reyðum → **reytt** | `("<reyðum>" "reyður" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-528` | roykfrís → **roykfrítt** | `("<roykfrís>" "roykfríur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-529` | roykfrís → **roykfrítt** | `("<roykfrís>" "roykfríur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-530` | rættur → **rættan** | `("<rættur>" "rættur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-531` | rættarligur → **rættarligan** | `("<rættarligur>" "rættarligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-532` | rættiligum → **rættiligur** | `("<rættiligum>" "rættiligur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-533` | ræðuligum → **ræðuligur** | `("<ræðuligum>" "ræðuligur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-534` | samfelagsligum → **samfelagslig** | `("<samfelagsligum>" "samfelagsligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-535` | samfelagsligum → **samfelagslig** | `("<samfelagsligum>" "samfelagsligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-536` | samfelagsligs → **samfelagsligan** | `("<samfelagsligs>" "samfelagsligur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-537` | samfelagsligs → **samfelagsligt** | `("<samfelagsligs>" "samfelagsligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-538` | samfelagsligs → **samfelagsligt** | `("<samfelagsligs>" "samfelagsligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-539` | samhaldsfasts → **samhaldsfast** | `("<samhaldsfasts>" "samhaldsfastur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-540` | samhaldsfasts → **samhaldsfast** | `("<samhaldsfasts>" "samhaldsfastur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-541` | samkyndra → **samkyndir** | `("<samkyndra>" "samkyndur" A Msc Pl Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-542` | samdum → **samt** | `("<samdum>" "samdur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-543` | samds → **samt** | `("<samds>" "samdur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-544` | samdum → **samt** | `("<samdum>" "samdur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-545` | samds → **samt** | `("<samds>" "samdur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-546` | sans → **sannan** | `("<sans>" "sannur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-547` | serligum → **serlig** | `("<serligum>" "serligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-548` | serligum → **serlig** | `("<serligum>" "serligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-549` | serligs → **serligan** | `("<serligs>" "serligur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-550` | serligur → **serligan** | `("<serligur>" "serligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-551` | serligar → **serligari** | `("<serligar>" "serligur" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-552` | serligum → **serligt** | `("<serligum>" "serligur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-553` | serligs → **serligt** | `("<serligs>" "serligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-554` | serligum → **serligt** | `("<serligum>" "serligur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-555` | serligs → **serligt** | `("<serligs>" "serligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-556` | serligum → **serligur** | `("<serligum>" "serligur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-557` | serstaks → **serstakan** | `("<serstaks>" "serstakur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-558` | serstakur → **serstakan** | `("<serstakur>" "serstakur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-559` | serstaks → **serstakt** | `("<serstaks>" "serstakur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-560` | serstaks → **serstakt** | `("<serstaks>" "serstakur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-561` | sjálvlærdan → **sjálvlærdur** | `("<sjálvlærdan>" "sjálvlærdur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-562` | sjálvstøðugum → **sjálvstøðugt** | `("<sjálvstøðugum>" "sjálvstøðugur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-563` | sjálvstøðugum → **sjálvstøðugt** | `("<sjálvstøðugum>" "sjálvstøðugur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-564` | skilagóður → **skilagóðan** | `("<skilagóður>" "skilagóður" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-565` | skilaleysum → **skilaleysar** | `("<skilaleysum>" "skilaleysur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-566` | skilaleysum → **skilaleysar** | `("<skilaleysum>" "skilaleysur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-567` | skilaleysum → **skilaleysar** | `("<skilaleysum>" "skilaleysur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-568` | skilligum → **skilligan** | `("<skilligum>" "skilligur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-569` | skrivligum → **skrivlig** | `("<skrivligum>" "skrivligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-570` | skrivligum → **skrivlig** | `("<skrivligum>" "skrivligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-571` | skrivligum → **skrivligir** | `("<skrivligum>" "skrivligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-572` | skrivligum → **skrivligt** | `("<skrivligum>" "skrivligur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-573` | skrivligum → **skrivligt** | `("<skrivligum>" "skrivligur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-574` | sløkum → **slakan** | `("<sløkum>" "slakur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-575` | slakur → **slakan** | `("<slakur>" "slakur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-576` | slíkar → **slíkari** | `("<slíkar>" "slíkur" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-577` | slíkum → **slíkt** | `("<slíkum>" "slíkur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-578` | slíks → **slíkt** | `("<slíks>" "slíkur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-579` | slíkum → **slíkt** | `("<slíkum>" "slíkur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-580` | slíks → **slíkt** | `("<slíks>" "slíkur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-581` | smurdum → **smurdan** | `("<smurdum>" "smurdur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-582` | sosials → **sosialan** | `("<sosials>" "sosialur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-583` | sosialistiskur → **sosialistiskan** | `("<sosialistiskur>" "sosialistiskur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-584` | sosials → **sosialt** | `("<sosials>" "sosialur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-585` | sosials → **sosialt** | `("<sosials>" "sosialur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-586` | støkum → **stakir** | `("<støkum>" "stakur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-587` | sterkum → **sterk** | `("<sterkum>" "sterkur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-588` | sterkum → **sterk** | `("<sterkum>" "sterkur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-589` | sterkum → **sterkar** | `("<sterkum>" "sterkur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-590` | sterkum → **sterkar** | `("<sterkum>" "sterkur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-591` | sterkum → **sterkar** | `("<sterkum>" "sterkur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-592` | sterks → **sterkt** | `("<sterks>" "sterkur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-593` | sterks → **sterkt** | `("<sterks>" "sterkur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-594` | stovnsligum → **stovnsligir** | `("<stovnsligum>" "stovnsligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-595` | strategiskum → **strategiskan** | `("<strategiskum>" "strategiskur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-596` | strævnum → **strævnan** | `("<strævnum>" "strævin" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-597` | stuttum → **stuttan** | `("<stuttum>" "stuttur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-598` | stuttar → **stuttari** | `("<stuttar>" "stuttur" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-599` | stuttligs → **stuttligt** | `("<stuttligs>" "stuttligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-600` | stuttligs → **stuttligt** | `("<stuttligs>" "stuttligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-601` | stygs → **styggan** | `("<stygs>" "styggur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-602` | stívum → **stívt** | `("<stívum>" "stívur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-603` | stívum → **stívt** | `("<stívum>" "stívur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-604` | stórum → **stór** | `("<stórum>" "stórur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-605` | stórum → **stór** | `("<stórum>" "stórur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-606` | stórum → **stóran** | `("<stórum>" "stórur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-607` | stórur → **stóran** | `("<stórur>" "stórur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-608` | stórum → **stórar** | `("<stórum>" "stórur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-609` | stórum → **stórar** | `("<stórum>" "stórur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-610` | stórum → **stórar** | `("<stórum>" "stórur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-611` | stórar → **stórari** | `("<stórar>" "stórur" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-612` | stór → **stórari** | `("<stór>" "stórur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-613` | stórbærum → **stórbært** | `("<stórbærum>" "stórbærur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-614` | stórbærum → **stórbært** | `("<stórbærum>" "stórbærur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-615` | stórum → **stórir** | `("<stórum>" "stórur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-616` | stórum → **stórt** | `("<stórum>" "stórur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-617` | stórs → **stórt** | `("<stórs>" "stórur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-618` | stórum → **stórt** | `("<stórum>" "stórur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-619` | stórs → **stórt** | `("<stórs>" "stórur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-620` | stóran → **stórur** | `("<stóran>" "stórur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-621` | stórum → **stórur** | `("<stórum>" "stórur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-622` | størsts → **størstan** | `("<størsts>" "størstur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-623` | størstur → **størstan** | `("<størstur>" "størstur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-624` | støðugum → **støðugan** | `("<støðugum>" "støðugur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-625` | støðugum → **støðugt** | `("<støðugum>" "støðugur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-626` | støðugs → **støðugt** | `("<støðugs>" "støðugur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-627` | støðugum → **støðugt** | `("<støðugum>" "støðugur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-628` | støðugs → **støðugt** | `("<støðugs>" "støðugur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-629` | støðugan → **støðugur** | `("<støðugan>" "støðugur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-630` | suns → **sunnur** | `("<suns>" "sunnur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-631` | svensks → **svenskur** | `("<svensks>" "svenskur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-632` | sálarligur → **sálarligan** | `("<sálarligur>" "sálarligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-633` | søguligum → **søgulig** | `("<søguligum>" "søguligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-634` | søguligum → **søgulig** | `("<søguligum>" "søguligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-635` | teknisks → **tekniskur** | `("<teknisks>" "tekniskur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-636` | tilvildarligum → **tilvildarlig** | `("<tilvildarligum>" "tilvildarligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-637` | tilvildarligum → **tilvildarlig** | `("<tilvildarligum>" "tilvildarligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-638` | treytaleysum → **treytaleysan** | `("<treytaleysum>" "treytaleysur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-639` | tropisks → **tropiskt** | `("<tropisks>" "tropiskur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-640` | tropisks → **tropiskt** | `("<tropisks>" "tropiskur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-641` | trøllvaksnum → **trøllvaksnir** | `("<trøllvaksnum>" "trøllvaksin" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-642` | trúfasts → **trúfastur** | `("<trúfasts>" "trúfastur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-643` | tungur → **tungan** | `("<tungur>" "tungur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-644` | turrum → **turt** | `("<turrum>" "turrur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-645` | turrum → **turt** | `("<turrum>" "turrur" A Neu Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-646` | tvíkyndum → **tvíkynd** | `("<tvíkyndum>" "tvíkyndur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-647` | tvíkyndum → **tvíkynd** | `("<tvíkyndum>" "tvíkyndur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-648` | tøkiligum → **tøkilig** | `("<tøkiligum>" "tøkiligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-649` | tøkiligum → **tøkilig** | `("<tøkiligum>" "tøkiligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-650` | tøkiligum → **tøkiligar** | `("<tøkiligum>" "tøkiligur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-651` | tøkiligum → **tøkiligar** | `("<tøkiligum>" "tøkiligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-652` | tøkiligum → **tøkiligar** | `("<tøkiligum>" "tøkiligur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-653` | tøkiligs → **tøkiligt** | `("<tøkiligs>" "tøkiligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-654` | tøkiligs → **tøkiligt** | `("<tøkiligs>" "tøkiligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-655` | umsitingarligur → **umsitingarligan** | `("<umsitingarligur>" "umsitingarligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-656` | vanligum → **vanlig** | `("<vanligum>" "vanligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-657` | vanligum → **vanlig** | `("<vanligum>" "vanligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-658` | vanligs → **vanligan** | `("<vanligs>" "vanligur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-659` | vanligar → **vanligari** | `("<vanligar>" "vanligur" A Fem Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-660` | vanlig → **vanligari** | `("<vanlig>" "vanligur" A Fem Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Sg Dat Indef)) (1C (N Fem Sg Dat)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-661` | vanligs → **vanligt** | `("<vanligs>" "vanligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-662` | vanligs → **vanligt** | `("<vanligs>" "vanligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-663` | vanligs → **vanligur** | `("<vanligs>" "vanligur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-664` | veldigs → **veldigan** | `("<veldigs>" "veldigur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-665` | veruligur → **veruligan** | `("<veruligur>" "veruligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-666` | veruligs → **veruligt** | `("<veruligs>" "veruligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-667` | veruligs → **veruligt** | `("<veruligs>" "veruligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-668` | veruligs → **veruligur** | `("<veruligs>" "veruligur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-669` | viktigur → **viktigan** | `("<viktigur>" "viktigur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-670` | vils → **villur** | `("<vils>" "villur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-671` | vinnuligum → **vinnuligar** | `("<vinnuligum>" "vinnuligur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-672` | vinnuligum → **vinnuligar** | `("<vinnuligum>" "vinnuligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-673` | vinnuligum → **vinnuligar** | `("<vinnuligum>" "vinnuligur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-674` | vinnuligs → **vinnuligt** | `("<vinnuligs>" "vinnuligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-675` | vinnuligs → **vinnuligt** | `("<vinnuligs>" "vinnuligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-676` | virðiligs → **virðiligt** | `("<virðiligs>" "virðiligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-677` | virðiligs → **virðiligt** | `("<virðiligs>" "virðiligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-678` | vánaligs → **vánaligt** | `("<vánaligs>" "vánaligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-679` | vánaligs → **vánaligt** | `("<vánaligs>" "vánaligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-680` | vápnaleysum → **vápnaleysir** | `("<vápnaleysum>" "vápnaleysur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-681` | vísindaligum → **vísindaligar** | `("<vísindaligum>" "vísindaligur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Acc Indef)) (1C (N Fem Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-682` | vísindaligum → **vísindaligar** | `("<vísindaligum>" "vísindaligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Acc Indef)) (1C (N Msc Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-683` | vísindaligum → **vísindaligar** | `("<vísindaligum>" "vísindaligur" A Fem Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Fem Pl Nom Indef)) (1C (N Fem Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-684` | ymisks → **ymiskan** | `("<ymisks>" "ymiskur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-685` | ymissum → **ymissan** | `("<ymissum>" "ymissur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-686` | álvarsams → **álvarsamt** | `("<álvarsams>" "álvarsamur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-687` | álvarsams → **álvarsamt** | `("<álvarsams>" "álvarsamur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-688` | álvarsligum → **álvarslig** | `("<álvarsligum>" "álvarsligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-689` | álvarsligum → **álvarslig** | `("<álvarsligum>" "álvarsligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-690` | ávísur → **ávísan** | `("<ávísur>" "ávísur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-691` | ávísum → **ávísir** | `("<ávísum>" "ávísur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-692` | ævigur → **ævigan** | `("<ævigur>" "ævigur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-693` | írskur → **írskan** | `("<írskur>" "írskur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-694` | óbótaligur → **óbótaligan** | `("<óbótaligur>" "óbótaligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-695` | ódámligur → **ódámligan** | `("<ódámligur>" "ódámligur" A Msc Sg Nom Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-696` | ógvisligum → **ógvisligir** | `("<ógvisligum>" "ógvisligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-697` | ógvuligs → **ógvuligt** | `("<ógvuligs>" "ógvuligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-698` | ógvuligs → **ógvuligt** | `("<ógvuligs>" "ógvuligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-699` | ógvusligum → **ógvuslig** | `("<ógvusligum>" "ógvusligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-700` | ógvusligum → **ógvuslig** | `("<ógvusligum>" "ógvusligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-701` | ógvusligum → **ógvusligir** | `("<ógvusligum>" "ógvusligur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-702` | ógvusligs → **ógvusligt** | `("<ógvusligs>" "ógvusligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-703` | ógvusligs → **ógvusligt** | `("<ógvusligs>" "ógvusligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-704` | óheftra → **óheftir** | `("<óheftra>" "óheftur" A Msc Pl Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-705` | ókends → **ókendan** | `("<ókends>" "ókendur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-706` | ólógligum → **ólóglig** | `("<ólógligum>" "ólógligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-707` | ólógligum → **ólóglig** | `("<ólógligum>" "ólógligur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-708` | ólógligum → **ólógligan** | `("<ólógligum>" "ólógligur" A Msc Sg Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Acc Indef)) (1C (N Msc Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-709` | ólønts → **óløntur** | `("<ólønts>" "óløntur" A Msc Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-710` | órættvísan → **órættvísur** | `("<órættvísan>" "órættvísur" A Msc Sg Acc Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Sg Nom Indef)) (1C (N Msc Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-711` | ósjónligs → **ósjónligt** | `("<ósjónligs>" "ósjónligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-712` | ósjónligs → **ósjónligt** | `("<ósjónligs>" "ósjónligur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-713` | óstøðugs → **óstøðugt** | `("<óstøðugs>" "óstøðugur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Acc Indef)) (1C (N Neu Sg Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-714` | óstøðugs → **óstøðugt** | `("<óstøðugs>" "óstøðugur" A Neu Sg Gen Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Sg Nom Indef)) (1C (N Neu Sg Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-715` | ótroyttum → **ótroyttir** | `("<ótroyttum>" "ótroyttur" A Msc Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Msc Pl Nom Indef)) (1C (N Msc Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-716` | útlendskum → **útlendsk** | `("<útlendskum>" "útlendskur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Acc Indef)) (1C (N Neu Pl Acc)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |
| `local-dala-adjective_case-717` | útlendskum → **útlendsk** | `("<útlendskum>" "útlendskur" A Neu Pl Dat Indef) IF (0C A) (NOT 0 Prop) (NOT 0 (A Neu Pl Nom Indef)) (1C (N Neu Pl Nom)) (NOT 1 Prop) (NOT -1 CC) (NOT 2 CC)` |

### Preposition case (1267 patterns)

| Rule ID | Flagged form → suggestion | Target reading and required context (CG3) |
|---|---|---|
| `local-dala-preposition_case-718` | advokatin → **advokatinum** | `("<advokatin>" "advokatur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-719` | afturpartsins → **afturpartinum** | `("<afturpartsins>" "afturpartur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-720` | akfør → **akførum** | `("<akfør>" "akfar" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-721` | akfør → **akførum** | `("<akfør>" "akfar" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-722` | aktingarmannin → **aktingarmanninum** | `("<aktingarmannin>" "aktingarmaður" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-723` | aktørarnar → **aktørunum** | `("<aktørarnar>" "aktørur" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-724` | alibrúkið → **alibrúkinum** | `("<alibrúkið>" "alibrúk" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-725` | alibrúkið → **alibrúkinum** | `("<alibrúkið>" "alibrúk" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-726` | alivinnunnar → **alivinnuni** | `("<alivinnunnar>" "alivinna" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-727` | almannastovuna → **almannastovuni** | `("<almannastovuna>" "almannastova" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-728` | almenningin → **almenninginum** | `("<almenningin>" "almenningur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-729` | altarið → **altarinum** | `("<altarið>" "altar" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-730` | altarið → **altarinum** | `("<altarið>" "altar" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-731` | andstøðufloksins → **andstøðuflokkinum** | `("<andstøðufloksins>" "andstøðuflokkur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-732` | andstøðuflokkarnir → **andstøðuflokkunum** | `("<andstøðuflokkarnir>" "andstøðuflokkur" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-733` | andstøðan → **andstøðuni** | `("<andstøðan>" "andstøða" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-734` | apoteks → **apoteki** | `("<apoteks>" "apotek" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-735` | arbeiðarar → **arbeiðarum** | `("<arbeiðarar>" "arbeiðari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-736` | arbeiðarar → **arbeiðarum** | `("<arbeiðarar>" "arbeiðari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-737` | arbeiðararnar → **arbeiðarunum** | `("<arbeiðararnar>" "arbeiðari" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-738` | arbeiðsbólkur → **arbeiðsbólki** | `("<arbeiðsbólkur>" "arbeiðsbólkur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-739` | arbeiðsbólkurin → **arbeiðsbólkinum** | `("<arbeiðsbólkurin>" "arbeiðsbólkur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-740` | arbeiðsfólks → **arbeiðsfólki** | `("<arbeiðsfólks>" "arbeiðsfólk" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-741` | arbeiðsfólkið → **arbeiðsfólkinum** | `("<arbeiðsfólkið>" "arbeiðsfólk" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-742` | arbeiðsfólkið → **arbeiðsfólkinum** | `("<arbeiðsfólkið>" "arbeiðsfólk" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-743` | arbeiðsgevarin → **arbeiðsgevaranum** | `("<arbeiðsgevarin>" "arbeiðsgevari" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-744` | arbeiðsgevarar → **arbeiðsgevarum** | `("<arbeiðsgevarar>" "arbeiðsgevari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-745` | arbeiðsgevarar → **arbeiðsgevarum** | `("<arbeiðsgevarar>" "arbeiðsgevari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-746` | arbeiðsgevararnar → **arbeiðsgevarunum** | `("<arbeiðsgevararnar>" "arbeiðsgevari" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-747` | arbeiðsplássins → **arbeiðsplássinum** | `("<arbeiðsplássins>" "arbeiðspláss" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-748` | arbeiðssteðg → **arbeiðssteðgi** | `("<arbeiðssteðg>" "arbeiðssteðgur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-749` | arbeiðstakaran → **arbeiðstakaranum** | `("<arbeiðstakaran>" "arbeiðstakari" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-750` | arbeiðstøkanna → **arbeiðstøkunum** | `("<arbeiðstøkanna>" "arbeiðstøka" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-751` | arkitekturin → **arkitektinum** | `("<arkitekturin>" "arkitektur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-752` | arkitekta → **arkitektum** | `("<arkitekta>" "arkitektur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-753` | atgerðanna → **atgerðunum** | `("<atgerðanna>" "atgerð" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-754` | avbjóðinganna → **avbjóðingunum** | `("<avbjóðinganna>" "avbjóðing" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-755` | avgerðin → **avgerðini** | `("<avgerðin>" "avgerð" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-756` | avgjaldsins → **avgjaldinum** | `("<avgjaldsins>" "avgjald" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-757` | avrik → **avriki** | `("<avrik>" "avrik" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-758` | avrik → **avriki** | `("<avrik>" "avrik" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-759` | avtalunnar → **avtaluni** | `("<avtalunnar>" "avtala" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-760` | aðalfundur → **aðalfundi** | `("<aðalfundur>" "aðalfundur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-761` | aðalfundin → **aðalfundinum** | `("<aðalfundin>" "aðalfundur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-762` | aðalráða → **aðalráðum** | `("<aðalráða>" "aðalráð" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-763` | aðalskrivaran → **aðalskrivaranum** | `("<aðalskrivaran>" "aðalskrivari" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-764` | aðalverkfals → **aðalverkfalli** | `("<aðalverkfals>" "aðalverkfall" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-765` | bakkans → **bakkanum** | `("<bakkans>" "bakki" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-766` | baklinjan → **baklinjuni** | `("<baklinjan>" "baklinja" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-767` | bankans → **bankanum** | `("<bankans>" "banki" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-768` | barbárar → **barbárum** | `("<barbárar>" "barbárur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-769` | barbárar → **barbárum** | `("<barbárar>" "barbárur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-770` | barnaverndirnar → **barnaverndunum** | `("<barnaverndirnar>" "barnavernd" N Fem Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-771` | barnaverndirnar → **barnaverndunum** | `("<barnaverndirnar>" "barnavernd" N Fem Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-772` | barnaár → **barnaárum** | `("<barnaár>" "barnaár" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-773` | barnaár → **barnaárum** | `("<barnaár>" "barnaár" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-774` | barndóm → **barndómi** | `("<barndóm>" "barndómur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-775` | barndómin → **barndóminum** | `("<barndómin>" "barndómur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-776` | barns → **barni** | `("<barns>" "barn" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-777` | barnsins → **barninum** | `("<barnsins>" "barn" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-778` | barnsbein → **barnsbeini** | `("<barnsbein>" "barnsbein" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-779` | barnsbein → **barnsbeini** | `("<barnsbein>" "barnsbein" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-780` | basarur → **basari** | `("<basarur>" "basarur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-781` | bilføraran → **bilføraranum** | `("<bilføraran>" "bilførari" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-782` | bilførarar → **bilførarum** | `("<bilførarar>" "bilførari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-783` | bilførarar → **bilførarum** | `("<bilførarar>" "bilførari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-784` | biskupur → **biskupi** | `("<biskupur>" "biskupur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-785` | bispurin → **bispinum** | `("<bispurin>" "bispur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-786` | blaðstjórans → **blaðstjóranum** | `("<blaðstjórans>" "blaðstjóri" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-787` | blóðgevar → **blóðgevum** | `("<blóðgevar>" "blóðgevi" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-788` | blóðgevar → **blóðgevum** | `("<blóðgevar>" "blóðgevi" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-789` | blóðs → **blóði** | `("<blóðs>" "blóð" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-790` | blóðsins → **blóðinum** | `("<blóðsins>" "blóð" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-791` | blóðroyndarinnar → **blóðroyndini** | `("<blóðroyndarinnar>" "blóðroynd" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-792` | borgarans → **borgaranum** | `("<borgarans>" "borgari" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-793` | borgarstjóran → **borgarstjóranum** | `("<borgarstjóran>" "borgarstjóri" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-794` | borgarar → **borgarum** | `("<borgarar>" "borgari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-795` | borgarar → **borgarum** | `("<borgarar>" "borgari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-796` | borgararnir → **borgarunum** | `("<borgararnir>" "borgari" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-797` | botnur → **botni** | `("<botnur>" "botnur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-798` | botnurin → **botninum** | `("<botnurin>" "botnur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-799` | boðskaparins → **boðskapinum** | `("<boðskaparins>" "boðskapur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-800` | brennievnis → **brennievni** | `("<brennievnis>" "brennievni" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-801` | brennistøðarinnar → **brennistøðini** | `("<brennistøðarinnar>" "brennistøð" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-802` | bretar → **bretum** | `("<bretar>" "breti" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-803` | bretar → **bretum** | `("<bretar>" "breti" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-804` | brotsgerðir → **brotsgerðum** | `("<brotsgerðir>" "brotsgerð" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-805` | brotsgerðir → **brotsgerðum** | `("<brotsgerðir>" "brotsgerð" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-806` | bríksl → **bríksli** | `("<bríksl>" "bríksl" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-807` | bríksl → **bríksli** | `("<bríksl>" "bríksl" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-808` | bróðir → **bróður** | `("<bróðir>" "bróðir" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-809` | brøðrasamkomuna → **brøðrasamkomuni** | `("<brøðrasamkomuna>" "brøðrasamkoma" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-810` | brúkarin → **brúkaranum** | `("<brúkarin>" "brúkari" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-811` | brúkarar → **brúkarum** | `("<brúkarar>" "brúkari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-812` | brúkarar → **brúkarum** | `("<brúkarar>" "brúkari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-813` | brúkaranna → **brúkarunum** | `("<brúkaranna>" "brúkari" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-814` | bussins → **bussinum** | `("<bussins>" "bussur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-815` | bussleiðina → **bussleiðini** | `("<bussleiðina>" "bussleið" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-816` | bygdarfólkið → **bygdarfólkinum** | `("<bygdarfólkið>" "bygdarfólk" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-817` | bygdarfólkið → **bygdarfólkinum** | `("<bygdarfólkið>" "bygdarfólk" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-818` | bygdin → **bygdini** | `("<bygdin>" "bygd" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-819` | bygda → **bygdum** | `("<bygda>" "bygd" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-820` | bygningin → **bygninginum** | `("<bygningin>" "bygningur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-821` | byrjanar → **byrjan** | `("<byrjanar>" "byrjan" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-822` | byrjanin → **byrjanini** | `("<byrjanin>" "byrjan" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-823` | byrsumúli → **byrsumúla** | `("<byrsumúli>" "byrsumúli" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-824` | byrðina → **byrðini** | `("<byrðina>" "byrði" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-825` | bátsformannin → **bátsformanninum** | `("<bátsformannin>" "bátsformaður" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-826` | bókaforløgini → **bókaforløgunum** | `("<bókaforløgini>" "bókaforlag" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-827` | bókaforløgini → **bókaforløgunum** | `("<bókaforløgini>" "bókaforlag" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-828` | bókhaldsins → **bókhaldinum** | `("<bókhaldsins>" "bókhald" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-829` | bólks → **bólki** | `("<bólks>" "bólkur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-830` | bólkin → **bólkinum** | `("<bólkin>" "bólkur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-831` | bólka → **bólkum** | `("<bólka>" "bólkur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-832` | bóndi → **bónda** | `("<bóndi>" "bóndi" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-833` | bóndan → **bóndanum** | `("<bóndan>" "bóndi" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-834` | bøndur → **bóndum** | `("<bøndur>" "bóndi" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-835` | bøndur → **bóndum** | `("<bøndur>" "bóndi" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-836` | barna → **børnum** | `("<barna>" "barn" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-837` | barnanna → **børnunum** | `("<barnanna>" "barn" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-838` | búfólkanna → **búfólkunum** | `("<búfólkanna>" "búfólk" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-839` | búskaparfrøðings → **búskaparfrøðingi** | `("<búskaparfrøðings>" "búskaparfrøðingur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-840` | búskaparfrøðinganna → **búskaparfrøðingunum** | `("<búskaparfrøðinganna>" "búskaparfrøðingur" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-841` | bústaður → **bústaði** | `("<bústaður>" "bústaður" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-842` | bústovnur → **bústovni** | `("<bústovnur>" "bústovnur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-843` | býlingin → **býlinginum** | `("<býlingin>" "býlingur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-844` | býráðslimirnar → **býráðslimunum** | `("<býráðslimirnar>" "býráðslimur" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-845` | dagrøktarmammurnar → **dagrøktarmammunum** | `("<dagrøktarmammurnar>" "dagrøktarmamma" N Fem Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-846` | dagrøktarmammurnar → **dagrøktarmammunum** | `("<dagrøktarmammurnar>" "dagrøktarmamma" N Fem Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-847` | dagstovns → **dagstovni** | `("<dagstovns>" "dagstovnur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-848` | daman → **damuni** | `("<daman>" "dama" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-849` | dansur → **dansi** | `("<dansur>" "dansur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-850` | dansifeløgini → **dansifeløgunum** | `("<dansifeløgini>" "dansifelag" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-851` | dansifeløgini → **dansifeløgunum** | `("<dansifeløgini>" "dansifelag" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-852` | dansin → **dansinum** | `("<dansin>" "dansur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-853` | dag → **degi** | `("<dag>" "dagur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-854` | deildarinnar → **deildini** | `("<deildarinnar>" "deild" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-855` | deildanna → **deildunum** | `("<deildanna>" "deild" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-856` | demokratarnar → **demokratunum** | `("<demokratarnar>" "demokratur" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-857` | deyðin → **deyðanum** | `("<deyðin>" "deyði" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-858` | deyðaríkið → **deyðaríkinum** | `("<deyðaríkið>" "deyðaríki" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-859` | deyðaríkið → **deyðaríkinum** | `("<deyðaríkið>" "deyðaríki" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-860` | djór → **djórum** | `("<djór>" "djór" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-861` | djór → **djórum** | `("<djór>" "djór" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-862` | djórini → **djórunum** | `("<djórini>" "djór" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-863` | djórini → **djórunum** | `("<djórini>" "djór" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-864` | drongurin → **dreinginum** | `("<drongurin>" "drongur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-865` | dreingja → **dreingjum** | `("<dreingja>" "drongur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-866` | dreingirnir → **dreingjunum** | `("<dreingirnir>" "drongur" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-867` | dyrnar → **durunum** | `("<dyrnar>" "dyr" N Fem Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-868` | dyrnar → **durunum** | `("<dyrnar>" "dyr" N Fem Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-869` | dyst → **dysti** | `("<dyst>" "dystur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-870` | dystin → **dystinum** | `("<dystin>" "dystur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-871` | dómaran → **dómaranum** | `("<dómaran>" "dómari" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-872` | dómsnevndin → **dómsnevndini** | `("<dómsnevndin>" "dómsnevnd" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-873` | dómstólurin → **dómstólinum** | `("<dómstólurin>" "dómstólur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-874` | dómstólarnir → **dómstólunum** | `("<dómstólarnir>" "dómstólur" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-875` | dómsvaldið → **dómsvaldinum** | `("<dómsvaldið>" "dómsvald" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-876` | dómsvaldið → **dómsvaldinum** | `("<dómsvaldið>" "dómsvald" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-877` | dóttirin → **dóttrini** | `("<dóttirin>" "dóttir" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-878` | daga → **døgum** | `("<daga>" "dagur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-879` | dagarnar → **døgunum** | `("<dagarnar>" "dagur" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-880` | danir → **dønum** | `("<danir>" "dani" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-881` | danir → **dønum** | `("<danir>" "dani" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-882` | eftirlitsskylda → **eftirlitsskyldu** | `("<eftirlitsskylda>" "eftirlitsskylda" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-883` | eftirskúli → **eftirskúla** | `("<eftirskúli>" "eftirskúli" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-884` | eggin → **eggini** | `("<eggin>" "egg" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-885` | egyptar → **egyptum** | `("<egyptar>" "egypti" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-886` | egyptar → **egyptum** | `("<egyptar>" "egypti" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-887` | eigarafelaganna → **eigarafeløgunum** | `("<eigarafelaganna>" "eigarafelag" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-888` | eigaranna → **eigarunum** | `("<eigaranna>" "eigari" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-889` | einaveldis → **einaveldi** | `("<einaveldis>" "einaveldi" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-890` | einaveldistíðin → **einaveldistíðini** | `("<einaveldistíðin>" "einaveldistíð" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-891` | eindar → **eind** | `("<eindar>" "eind" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-892` | eindina → **eindini** | `("<eindina>" "eind" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-893` | einkarsøla → **einkarsølum** | `("<einkarsøla>" "einkarsøla" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-894` | einkja → **einkju** | `("<einkja>" "einkja" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-895` | einkjan → **einkjuni** | `("<einkjan>" "einkja" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-896` | einstaklingin → **einstaklinginum** | `("<einstaklingin>" "einstaklingur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-897` | embætisins → **embætinum** | `("<embætisins>" "embæti" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-898` | embætisfólkanna → **embætisfólkunum** | `("<embætisfólkanna>" "embætisfólk" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-899` | evna → **evnum** | `("<evna>" "evni" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-900` | evropearanna → **evropearunum** | `("<evropearanna>" "evropeari" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-901` | eygað → **eyganum** | `("<eygað>" "eyga" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-902` | eygað → **eyganum** | `("<eygað>" "eyga" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-903` | eygleiðaran → **eygleiðaranum** | `("<eygleiðaran>" "eygleiðari" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-904` | eygna → **eygum** | `("<eygna>" "eyga" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-905` | eysturoyingar → **eysturoyingum** | `("<eysturoyingar>" "eysturoyingur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-906` | eysturoyingar → **eysturoyingum** | `("<eysturoyingar>" "eysturoyingur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-907` | fakfelaga → **fakfeløgum** | `("<fakfelaga>" "fakfelag" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-908` | fakfelaganna → **fakfeløgunum** | `("<fakfelaganna>" "fakfelag" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-909` | fals → **falli** | `("<fals>" "fall" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-910` | fallið → **fallinum** | `("<fallið>" "fall" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-911` | fallið → **fallinum** | `("<fallið>" "fall" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-912` | familja → **familju** | `("<familja>" "familja" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-913` | familjuna → **familjuni** | `("<familjuna>" "familja" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-914` | faðirs → **faðir** | `("<faðirs>" "faðir" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-915` | fedra → **fedrum** | `("<fedra>" "faðir" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-916` | felags → **felag** | `("<felags>" "felag" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-917` | felagsskapin → **felagsskapinum** | `("<felagsskapin>" "felagsskapur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-918` | ferðar → **ferð** | `("<ferðar>" "ferð" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-919` | ferðafólks → **ferðafólki** | `("<ferðafólks>" "ferðafólk" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-920` | ferðafólkini → **ferðafólkunum** | `("<ferðafólkini>" "ferðafólk" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-921` | ferðafólkini → **ferðafólkunum** | `("<ferðafólkini>" "ferðafólk" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-922` | ferðaløg → **ferðaløgum** | `("<ferðaløg>" "ferðalag" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-923` | ferðaløg → **ferðaløgum** | `("<ferðaløg>" "ferðalag" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-924` | ferðavinnan → **ferðavinnuni** | `("<ferðavinnan>" "ferðavinna" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-925` | festararnar → **festarunum** | `("<festararnar>" "festari" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-926` | festivalin → **festivalinum** | `("<festivalin>" "festivalur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-927` | filmsins → **filminum** | `("<filmsins>" "filmur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-928` | fiskakeyparar → **fiskakeyparum** | `("<fiskakeyparar>" "fiskakeypari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-929` | fiskakeyparar → **fiskakeyparum** | `("<fiskakeyparar>" "fiskakeypari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-930` | fiskifars → **fiskifari** | `("<fiskifars>" "fiskifar" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-931` | fiskifarsins → **fiskifarinum** | `("<fiskifarsins>" "fiskifar" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-932` | fiskiflotan → **fiskiflotanum** | `("<fiskiflotan>" "fiskifloti" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-933` | fiskifrøðingarnir → **fiskifrøðingunum** | `("<fiskifrøðingarnir>" "fiskifrøðingur" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-934` | fiskimannin → **fiskimanninum** | `("<fiskimannin>" "fiskimaður" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-935` | fiskimanna → **fiskimonnum** | `("<fiskimanna>" "fiskimaður" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-936` | fiskimenninar → **fiskimonnunum** | `("<fiskimenninar>" "fiskimaður" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-937` | fiskimálaráðharrarnar → **fiskimálaráðharrunum** | `("<fiskimálaráðharrarnar>" "fiskimálaráðharri" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-938` | fiskiskaparins → **fiskiskapinum** | `("<fiskiskaparins>" "fiskiskapur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-939` | fiskivinnan → **fiskivinnuni** | `("<fiskivinnan>" "fiskivinna" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-940` | fjøldarinnar → **fjøldini** | `("<fjøldarinnar>" "fjøld" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-941` | fjøllini → **fjøllunum** | `("<fjøllini>" "fjall" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-942` | fjøllini → **fjøllunum** | `("<fjøllini>" "fjall" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-943` | fjølmiðlanna → **fjølmiðlunum** | `("<fjølmiðlanna>" "fjølmiðil" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-944` | fjørugrátítlingurin → **fjørugrátítlinginum** | `("<fjørugrátítlingurin>" "fjørugrátítlingur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-945` | flakatrolarin → **flakatrolaranum** | `("<flakatrolarin>" "flakatrolari" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-946` | flakatrolararnir → **flakatrolarunum** | `("<flakatrolararnir>" "flakatrolari" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-947` | flakavirkini → **flakavirkjunum** | `("<flakavirkini>" "flakavirki" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-948` | flakavirkini → **flakavirkjunum** | `("<flakavirkini>" "flakavirki" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-949` | flogbóltsins → **flogbóltinum** | `("<flogbóltsins>" "flogbóltur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-950` | flogfars → **flogfari** | `("<flogfars>" "flogfar" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-951` | flogfarsins → **flogfarinum** | `("<flogfarsins>" "flogfar" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-952` | flogfelaga → **flogfeløgum** | `("<flogfelaga>" "flogfelag" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-953` | floghavnarinnar → **floghavnini** | `("<floghavnarinnar>" "floghavn" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-954` | flogskipararnir → **flogskiparunum** | `("<flogskipararnir>" "flogskipari" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-955` | flogvallar → **flogvølli** | `("<flogvallar>" "flogvøllur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-956` | flokk → **flokki** | `("<flokk>" "flokkur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-957` | floksins → **flokkinum** | `("<floksins>" "flokkur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-958` | flokkar → **flokkum** | `("<flokkar>" "flokkur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-959` | flokkar → **flokkum** | `("<flokkar>" "flokkur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-960` | flokkanna → **flokkunum** | `("<flokkanna>" "flokkur" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-961` | flotan → **flotanum** | `("<flotan>" "floti" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-962` | flotoyggja → **flotoyggjum** | `("<flotoyggja>" "flotoyggj" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-963` | flóttafólk → **flóttafólkum** | `("<flóttafólk>" "flóttafólk" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-964` | flóttafólk → **flóttafólkum** | `("<flóttafólk>" "flóttafólk" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-965` | flóðin → **flóðini** | `("<flóðin>" "flóð" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-966` | foreldur → **foreldrum** | `("<foreldur>" "foreldur" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-967` | foreldur → **foreldrum** | `("<foreldur>" "foreldur" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-968` | foreldranna → **foreldrunum** | `("<foreldranna>" "foreldur" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-969` | forfedra → **forfedrum** | `("<forfedra>" "forfaðir" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-970` | forkvinnuna → **forkvinnuni** | `("<forkvinnuna>" "forkvinna" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-971` | formaður → **formanni** | `("<formaður>" "formaður" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-972` | formannin → **formanninum** | `("<formannin>" "formaður" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-973` | formansskapin → **formansskapinum** | `("<formansskapin>" "formansskapur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-974` | fornsøgurnar → **fornsøgunum** | `("<fornsøgurnar>" "fornsøga" N Fem Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-975` | fornsøgurnar → **fornsøgunum** | `("<fornsøgurnar>" "fornsøga" N Fem Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-976` | fornøldin → **fornøldini** | `("<fornøldin>" "fornøld" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-977` | forsetin → **forsetanum** | `("<forsetin>" "forseti" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-978` | forskúli → **forskúla** | `("<forskúli>" "forskúli" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-979` | forstjórin → **forstjóranum** | `("<forstjórin>" "forstjóri" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-980` | forsætisráðharran → **forsætisráðharranum** | `("<forsætisráðharran>" "forsætisráðharri" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-981` | fortreytar → **fortreyt** | `("<fortreytar>" "fortreyt" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-982` | fortreyta → **fortreytum** | `("<fortreyta>" "fortreyt" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-983` | fortíðin → **fortíðini** | `("<fortíðin>" "fortíð" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-984` | fosturmóðurina → **fosturmóðurini** | `("<fosturmóðurina>" "fosturmóðir" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-985` | framleiðarar → **framleiðarum** | `("<framleiðarar>" "framleiðari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-986` | framleiðarar → **framleiðarum** | `("<framleiðarar>" "framleiðari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-987` | fregnartænastan → **fregnartænastuni** | `("<fregnartænastan>" "fregnartænasta" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-988` | frágreiðingina → **frágreiðingini** | `("<frágreiðingina>" "frágreiðing" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-989` | frískúlan → **frískúlanum** | `("<frískúlan>" "frískúli" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-990` | fuglabjørg → **fuglabjørgum** | `("<fuglabjørg>" "fuglabjørg" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-991` | fuglabjørg → **fuglabjørgum** | `("<fuglabjørg>" "fuglabjørg" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-992` | fugla → **fuglum** | `("<fugla>" "fuglur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-993` | fulltrúina → **fulltrúini** | `("<fulltrúina>" "fulltrú" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-994` | fundarins → **fundinum** | `("<fundarins>" "fundur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-995` | fylgisveinur → **fylgisveini** | `("<fylgisveinur>" "fylgisveinur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-996` | fylgisveinurin → **fylgisveininum** | `("<fylgisveinurin>" "fylgisveinur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-997` | fyrireikaranna → **fyrireikarunum** | `("<fyrireikaranna>" "fyrireikari" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-998` | fyritíðarpensjónistarnir → **fyritíðarpensjónistunum** | `("<fyritíðarpensjónistarnir>" "fyritíðarpensjónistur" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-999` | fyritøka → **fyritøku** | `("<fyritøka>" "fyritøka" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1000` | fyritøkuna → **fyritøkuni** | `("<fyritøkuna>" "fyritøka" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1001` | fyritøkanna → **fyritøkunum** | `("<fyritøkanna>" "fyritøka" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1002` | fyrndarinnar → **fyrndini** | `("<fyrndarinnar>" "fyrnd" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1003` | fyrningarfreistarinnar → **fyrningarfreistini** | `("<fyrningarfreistarinnar>" "fyrningarfreist" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1004` | fysioterapeut → **fysioterapeuti** | `("<fysioterapeut>" "fysioterapeutur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1005` | fíggjareftirlitsins → **fíggjareftirlitinum** | `("<fíggjareftirlitsins>" "fíggjareftirlit" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1006` | fólkafloksmenn → **fólkafloksmonnum** | `("<fólkafloksmenn>" "fólkafloksmaður" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1007` | fólkafloksmenn → **fólkafloksmonnum** | `("<fólkafloksmenn>" "fólkafloksmaður" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1008` | fólkaskúlans → **fólkaskúlanum** | `("<fólkaskúlans>" "fólkaskúli" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1009` | fólkaslags → **fólkaslagi** | `("<fólkaslags>" "fólkaslag" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1010` | fólkaslaganna → **fólkasløgunum** | `("<fólkaslaganna>" "fólkaslag" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1011` | fólkatalsins → **fólkatalinum** | `("<fólkatalsins>" "fólkatal" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1012` | fólkateljingarinnar → **fólkateljingini** | `("<fólkateljingarinnar>" "fólkateljing" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1013` | fólkatingsins → **fólkatinginum** | `("<fólkatingsins>" "fólkating" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1014` | fólkatingsmaðurin → **fólkatingsmanninum** | `("<fólkatingsmaðurin>" "fólkatingsmaður" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1015` | fólkayvirlitsins → **fólkayvirlitinum** | `("<fólkayvirlitsins>" "fólkayvirlit" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1016` | fólks → **fólki** | `("<fólks>" "fólk" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1017` | fólksins → **fólkinum** | `("<fólksins>" "fólk" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1018` | fólka → **fólkum** | `("<fólka>" "fólk" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1019` | fólkanna → **fólkunum** | `("<fólkanna>" "fólk" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1020` | fótbóltsfeløgini → **fótbóltsfeløgunum** | `("<fótbóltsfeløgini>" "fótbóltsfelag" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1021` | fótbóltsfeløgini → **fótbóltsfeløgunum** | `("<fótbóltsfeløgini>" "fótbóltsfelag" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1022` | fótbóltslandsliðsins → **fótbóltslandsliðnum** | `("<fótbóltslandsliðsins>" "fótbóltslandslið" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1023` | føroyingurin → **føroyinginum** | `("<føroyingurin>" "føroyingur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1024` | fútans → **fútanum** | `("<fútans>" "fúti" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1025` | gassans → **gassanum** | `("<gassans>" "gassi" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1026` | geiri → **geira** | `("<geiri>" "geiri" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1027` | gentur → **gentum** | `("<gentur>" "genta" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1028` | gentur → **gentum** | `("<gentur>" "genta" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1029` | gentuna → **gentuni** | `("<gentuna>" "genta" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1030` | genturnar → **gentunum** | `("<genturnar>" "genta" N Fem Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1031` | genturnar → **gentunum** | `("<genturnar>" "genta" N Fem Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1032` | gerningsmansins → **gerningsmanninum** | `("<gerningsmansins>" "gerningsmaður" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1033` | gerðarrættin → **gerðarrættinum** | `("<gerðarrættin>" "gerðarrættur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1034` | gifta → **giftum** | `("<gifta>" "gifta" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1035` | giftan → **giftuni** | `("<giftan>" "gifta" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1036` | gjaldsins → **gjaldinum** | `("<gjaldsins>" "gjald" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1037` | gongdarinnar → **gongdini** | `("<gongdarinnar>" "gongd" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1038` | goymsla → **goymslum** | `("<goymsla>" "goymsla" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1039` | grammleiki → **grammleika** | `("<grammleiki>" "grammleiki" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1040` | granni → **granna** | `("<granni>" "granni" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1041` | grannans → **grannanum** | `("<grannans>" "granni" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1042` | grannskoðarin → **grannskoðaranum** | `("<grannskoðarin>" "grannskoðari" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1043` | grannskoðararnir → **grannskoðarunum** | `("<grannskoðararnir>" "grannskoðari" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1044` | grannarnar → **grannunum** | `("<grannarnar>" "granni" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1045` | granskarar → **granskarum** | `("<granskarar>" "granskari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1046` | granskarar → **granskarum** | `("<granskarar>" "granskari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1047` | granskingarstovnar → **granskingarstovnum** | `("<granskingarstovnar>" "granskingarstovnur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1048` | granskingarstovnar → **granskingarstovnum** | `("<granskingarstovnar>" "granskingarstovnur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1049` | graslíkisvalla → **graslíkisvøllum** | `("<graslíkisvalla>" "graslíkisvøllur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1050` | grindar → **grind** | `("<grindar>" "grind" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1051` | grundlitanna → **grundlitunum** | `("<grundlitanna>" "grundlitur" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1052` | grundlógina → **grundlógini** | `("<grundlógina>" "grundlóg" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1053` | gráspurva → **gráspurvum** | `("<gráspurva>" "gráspurvur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1054` | grótbrotið → **grótbrotinum** | `("<grótbrotið>" "grótbrot" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1055` | grótbrotið → **grótbrotinum** | `("<grótbrotið>" "grótbrot" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1056` | grønlendinga → **grønlendingum** | `("<grønlendinga>" "grønlendingur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1057` | gravarinnar → **grøvini** | `("<gravarinnar>" "grøv" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1058` | gulløldin → **gulløldini** | `("<gulløldin>" "gulløld" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1059` | garnanna → **gørnunum** | `("<garnanna>" "garn" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1060` | hagstovunnar → **hagstovuni** | `("<hagstovunnar>" "hagstova" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1061` | hagtalanna → **hagtølunum** | `("<hagtalanna>" "hagtal" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1062` | handilin → **handlinum** | `("<handilin>" "handil" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1063` | handilin → **handlinum** | `("<handilin>" "handil" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1064` | handtøkur → **handtøkum** | `("<handtøkur>" "handtøka" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1065` | handtøkur → **handtøkum** | `("<handtøkur>" "handtøka" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1066` | handverkarar → **handverkarum** | `("<handverkarar>" "handverkari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1067` | handverkarar → **handverkarum** | `("<handverkarar>" "handverkari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1068` | harri → **harra** | `("<harri>" "harri" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1069` | harðskapar → **harðskapi** | `("<harðskapar>" "harðskapur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1070` | havnarmanna → **havnarmonnum** | `("<havnarmanna>" "havnarmaður" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1071` | havnarmenninar → **havnarmonnunum** | `("<havnarmenninar>" "havnarmaður" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1072` | havnarøkis → **havnarøki** | `("<havnarøkis>" "havnarøki" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1073` | heildin → **heildini** | `("<heildin>" "heild" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1074` | heilsurøktararnar → **heilsurøktarunum** | `("<heilsurøktararnar>" "heilsurøktari" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1075` | heimaliðið → **heimaliðnum** | `("<heimaliðið>" "heimalið" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1076` | heimaliðið → **heimaliðnum** | `("<heimaliðið>" "heimalið" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1077` | heimasíða → **heimasíðu** | `("<heimasíða>" "heimasíða" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1078` | heimsbardagi → **heimsbardaga** | `("<heimsbardagi>" "heimsbardagi" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1079` | heimsmeistarakappingarinnar → **heimsmeistarakappingini** | `("<heimsmeistarakappingarinnar>" "heimsmeistarakapping" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1080` | heitisins → **heitinum** | `("<heitisins>" "heiti" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1081` | helming → **helmingi** | `("<helming>" "helmingur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1082` | hendingarinnar → **hendingini** | `("<hendingarinnar>" "hending" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1083` | heystsins → **heystinum** | `("<heystsins>" "heyst" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1084` | hindin → **hindini** | `("<hindin>" "hind" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1085` | histolaborantar → **histolaborantum** | `("<histolaborantar>" "histolaborantur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1086` | histolaborantar → **histolaborantum** | `("<histolaborantar>" "histolaborantur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1087` | hjálpin → **hjálpini** | `("<hjálpin>" "hjálp" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1088` | hjúnafelagi → **hjúnafelaga** | `("<hjúnafelagi>" "hjúnafelagi" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1089` | hjúnafelagan → **hjúnafelaganum** | `("<hjúnafelagan>" "hjúnafelagi" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1090` | hjúnanna → **hjúnunum** | `("<hjúnanna>" "hjún" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1091` | handar → **hond** | `("<handar>" "hond" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1092` | handarinnar → **hondini** | `("<handarinnar>" "hond" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1093` | hotelsins → **hotellinum** | `("<hotelsins>" "hotell" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1094` | hoyringina → **hoyringini** | `("<hoyringina>" "hoyring" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1095` | hugburðin → **hugburðinum** | `("<hugburðin>" "hugburður" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1096` | hugsjónar → **hugsjón** | `("<hugsjónar>" "hugsjón" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1097` | hugtaksins → **hugtakinum** | `("<hugtaksins>" "hugtak" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1098` | hyggjarar → **hyggjarum** | `("<hyggjarar>" "hyggjari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1099` | hyggjarar → **hyggjarum** | `("<hyggjarar>" "hyggjari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1100` | hyggjaranna → **hyggjarunum** | `("<hyggjaranna>" "hyggjari" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1101` | hádeildar → **hádeild** | `("<hádeildar>" "hádeild" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1102` | hálendingarnir → **hálendingunum** | `("<hálendingarnir>" "hálendingur" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1103` | hálka → **hálku** | `("<hálka>" "hálka" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1104` | hálvfinaluna → **hálvfinaluni** | `("<hálvfinaluna>" "hálvfinala" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1105` | háttur → **hátti** | `("<háttur>" "háttur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1106` | hønurnar → **hønunum** | `("<hønurnar>" "høna" N Fem Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1107` | hønurnar → **hønunum** | `("<hønurnar>" "høna" N Fem Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1108` | høvuðspersónin → **høvuðspersóninum** | `("<høvuðspersónin>" "høvuðspersónur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1109` | høvuðsprestsins → **høvuðsprestinum** | `("<høvuðsprestsins>" "høvuðsprestur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1110` | høvuðsregluna → **høvuðsregluni** | `("<høvuðsregluna>" "høvuðsregla" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1111` | høvuðsvenjarin → **høvuðsvenjaranum** | `("<høvuðsvenjarin>" "høvuðsvenjari" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1112` | húsagangs → **húsagangi** | `("<húsagangs>" "húsagangur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1113` | húsarhalds → **húsarhaldi** | `("<húsarhalds>" "húsarhald" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1114` | húsarhalda → **húsarhaldum** | `("<húsarhalda>" "húsarhald" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1115` | húsarhaldanna → **húsarhaldunum** | `("<húsarhaldanna>" "húsarhald" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1116` | húskisins → **húskinum** | `("<húskisins>" "húski" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1117` | hýsuna → **hýsuni** | `("<hýsuna>" "hýsa" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1118` | illgerða → **illgerðum** | `("<illgerða>" "illgerð" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1119` | illveðurs → **illveðri** | `("<illveðurs>" "illveður" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1120` | innflytarar → **innflytarum** | `("<innflytarar>" "innflytari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1121` | innflytarar → **innflytarum** | `("<innflytarar>" "innflytari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1122` | innflytararnar → **innflytarunum** | `("<innflytararnar>" "innflytari" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1123` | innihaldsins → **innihaldinum** | `("<innihaldsins>" "innihald" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1124` | innsavningina → **innsavningini** | `("<innsavningina>" "innsavning" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1125` | inntøkutrygdin → **inntøkutrygdini** | `("<inntøkutrygdin>" "inntøkutrygd" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1126` | javnaðarflokkurin → **javnaðarflokkinum** | `("<javnaðarflokkurin>" "javnaðarflokkur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1127` | journalistarnar → **journalistunum** | `("<journalistarnar>" "journalistur" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1128` | jødadómur → **jødadómi** | `("<jødadómur>" "jødadómur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1129` | jødar → **jødum** | `("<jødar>" "jødi" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1130` | jødar → **jødum** | `("<jødar>" "jødi" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1131` | jødanna → **jødunum** | `("<jødanna>" "jødi" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1132` | jørðin → **jørðini** | `("<jørðin>" "jørð" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1133` | kalendarin → **kalendaranum** | `("<kalendarin>" "kalendari" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1134` | kanningar → **kanning** | `("<kanningar>" "kanning" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1135` | kanningin → **kanningini** | `("<kanningin>" "kanning" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1136` | kanningarnar → **kanningunum** | `("<kanningarnar>" "kanning" N Fem Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1137` | kanningarnar → **kanningunum** | `("<kanningarnar>" "kanning" N Fem Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1138` | kavi → **kava** | `("<kavi>" "kavi" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1139` | kelda → **keldum** | `("<kelda>" "kelda" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1140` | kellingin → **kellingini** | `("<kellingin>" "kelling" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1141` | keyparans → **keyparanum** | `("<keyparans>" "keypari" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1142` | keyparar → **keyparum** | `("<keyparar>" "keypari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1143` | keyparar → **keyparum** | `("<keyparar>" "keypari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1144` | kirkja → **kirkju** | `("<kirkja>" "kirkja" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1145` | kirkjubóka → **kirkjubókum** | `("<kirkjubóka>" "kirkjubók" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1146` | kirkja → **kirkjum** | `("<kirkja>" "kirkja" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1147` | kirkjan → **kirkjuni** | `("<kirkjan>" "kirkja" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1148` | kirkjuráðanna → **kirkjuráðunum** | `("<kirkjuráðanna>" "kirkjuráð" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1149` | kjaks → **kjaki** | `("<kjaks>" "kjak" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1150` | kjøtið → **kjøtinum** | `("<kjøtið>" "kjøt" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1151` | kjøtið → **kjøtinum** | `("<kjøtið>" "kjøt" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1152` | klaksvíkingsins → **klaksvíkinginum** | `("<klaksvíkingsins>" "klaksvíkingur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1153` | klaksvíkinganna → **klaksvíkingunum** | `("<klaksvíkinganna>" "klaksvíkingur" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1154` | klassans → **klassanum** | `("<klassans>" "klassi" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1155` | kokkin → **kokkinum** | `("<kokkin>" "kokkur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1156` | kommununnar → **kommununi** | `("<kommununnar>" "kommuna" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1157` | kommunurnar → **kommununum** | `("<kommunurnar>" "kommuna" N Fem Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1158` | kommunurnar → **kommununum** | `("<kommunurnar>" "kommuna" N Fem Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1159` | kongur → **kongi** | `("<kongur>" "kongur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1160` | kongin → **konginum** | `("<kongin>" "kongur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1161` | kongshúsins → **kongshúsinum** | `("<kongshúsins>" "kongshús" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1162` | kongar → **kongum** | `("<kongar>" "kongur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1163` | kongar → **kongum** | `("<kongar>" "kongur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1164` | kongarnir → **kongunum** | `("<kongarnir>" "kongur" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1165` | konsertir → **konsertum** | `("<konsertir>" "konsert" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1166` | konsertir → **konsertum** | `("<konsertir>" "konsert" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1167` | kona → **konu** | `("<kona>" "kona" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1168` | konufólk → **konufólki** | `("<konufólk>" "konufólk" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1169` | konufólk → **konufólki** | `("<konufólk>" "konufólk" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1170` | konufólkanna → **konufólkunum** | `("<konufólkanna>" "konufólk" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1171` | konuna → **konuni** | `("<konuna>" "kona" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1172` | konanna → **konunum** | `("<konanna>" "kona" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1173` | kostnaðurin → **kostnaðinum** | `("<kostnaðurin>" "kostnaður" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1174` | koyristólur → **koyristóli** | `("<koyristólur>" "koyristólur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1175` | koyrilin → **koyrlinum** | `("<koyrilin>" "koyril" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1176` | koyrilin → **koyrlinum** | `("<koyrilin>" "koyril" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1177` | kravsins → **kravinum** | `("<kravsins>" "krav" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1178` | kreppan → **kreppuni** | `("<kreppan>" "kreppa" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1179` | kriminalforsorgarinnar → **kriminalforsorgini** | `("<kriminalforsorgarinnar>" "kriminalforsorg" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1180` | kringvarpið → **kringvarpinum** | `("<kringvarpið>" "kringvarp" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1181` | kringvarpið → **kringvarpinum** | `("<kringvarpið>" "kringvarp" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1182` | kristindómurin → **kristindóminum** | `("<kristindómurin>" "kristindómur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1183` | kríatúrini → **kríatúrunum** | `("<kríatúrini>" "kríatúr" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1184` | kríatúrini → **kríatúrunum** | `("<kríatúrini>" "kríatúr" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1185` | króna → **krónu** | `("<króna>" "króna" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1186` | krøvini → **krøvunum** | `("<krøvini>" "krav" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1187` | krøvini → **krøvunum** | `("<krøvini>" "krav" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1188` | kuldi → **kulda** | `("<kuldi>" "kuldi" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1189` | kundar → **kundum** | `("<kundar>" "kundi" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1190` | kundar → **kundum** | `("<kundar>" "kundi" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1191` | kundanna → **kundunum** | `("<kundanna>" "kundi" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1192` | kunningartøknis → **kunningartøkni** | `("<kunningartøknis>" "kunningartøkni" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1193` | kvinna → **kvinnum** | `("<kvinna>" "kvinna" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1194` | kvinnuna → **kvinnuni** | `("<kvinnuna>" "kvinna" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1195` | kvinnurnar → **kvinnunum** | `("<kvinnurnar>" "kvinna" N Fem Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1196` | kvinnurnar → **kvinnunum** | `("<kvinnurnar>" "kvinna" N Fem Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1197` | kvæðis → **kvæði** | `("<kvæðis>" "kvæði" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1198` | kvæðanna → **kvæðunum** | `("<kvæðanna>" "kvæði" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1199` | kvøldanna → **kvøldunum** | `("<kvøldanna>" "kvøld" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1200` | lands → **landi** | `("<lands>" "land" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1201` | landsins → **landinum** | `("<landsins>" "land" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1202` | landnámsins → **landnáminum** | `("<landnámsins>" "landnám" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1203` | landnámstíðar → **landnámstíð** | `("<landnámstíðar>" "landnámstíð" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1204` | landsgrannskoðarans → **landsgrannskoðaranum** | `("<landsgrannskoðarans>" "landsgrannskoðari" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1205` | landskassin → **landskassanum** | `("<landskassin>" "landskassi" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1206` | landsliðið → **landsliðnum** | `("<landsliðið>" "landslið" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1207` | landsliðið → **landsliðnum** | `("<landsliðið>" "landslið" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1208` | landsliðsvenjarans → **landsliðsvenjaranum** | `("<landsliðsvenjarans>" "landsliðsvenjari" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1209` | landsliðsvenjaranna → **landsliðsvenjarunum** | `("<landsliðsvenjaranna>" "landsliðsvenjari" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1210` | landsliðini → **landsliðunum** | `("<landsliðini>" "landslið" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1211` | landsliðini → **landsliðunum** | `("<landsliðini>" "landslið" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1212` | leguhúsið → **leguhúsinum** | `("<leguhúsið>" "leguhús" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1213` | leguhúsið → **leguhúsinum** | `("<leguhúsið>" "leguhús" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1214` | leikararnar → **leikarunum** | `("<leikararnar>" "leikari" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1215` | leikurin → **leikinum** | `("<leikurin>" "leikur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1216` | leiklutar → **leikluti** | `("<leiklutar>" "leiklutur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1217` | leiðar → **leið** | `("<leiðar>" "leið" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1218` | leiðari → **leiðara** | `("<leiðari>" "leiðari" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1219` | leiðaran → **leiðaranum** | `("<leiðaran>" "leiðari" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1220` | leiðsla → **leiðslu** | `("<leiðsla>" "leiðsla" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1221` | leiðslur → **leiðslum** | `("<leiðslur>" "leiðsla" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1222` | leiðslur → **leiðslum** | `("<leiðslur>" "leiðsla" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1223` | leiðslan → **leiðsluni** | `("<leiðslan>" "leiðsla" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1224` | lendanna → **lendunum** | `("<lendanna>" "lendi" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1225` | lesarar → **lesarum** | `("<lesarar>" "lesari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1226` | lesarar → **lesarum** | `("<lesarar>" "lesari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1227` | limalondini → **limalondunum** | `("<limalondini>" "limaland" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1228` | limalondini → **limalondunum** | `("<limalondini>" "limaland" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1229` | listamannanna → **listamonnunum** | `("<listamannanna>" "listamaður" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1230` | ljómborðið → **ljómborðinum** | `("<ljómborðið>" "ljómborð" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1231` | ljómborðið → **ljómborðinum** | `("<ljómborðið>" "ljómborð" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1232` | ljósmóðurina → **ljósmóðurini** | `("<ljósmóðurina>" "ljósmóðir" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1233` | ljósmøðurnar → **ljósmøðrunum** | `("<ljósmøðurnar>" "ljósmóðir" N Fem Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1234` | ljósmøðurnar → **ljósmøðrunum** | `("<ljósmøðurnar>" "ljósmóðir" N Fem Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1235` | lokalpolitikari → **lokalpolitikara** | `("<lokalpolitikari>" "lokalpolitikari" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1236` | lokalir → **lokalum** | `("<lokalir>" "lokali" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1237` | lokalir → **lokalum** | `("<lokalir>" "lokali" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1238` | landa → **londum** | `("<landa>" "land" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1239` | landanna → **londunum** | `("<landanna>" "land" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1240` | loynidómarnir → **loynidómunum** | `("<loynidómarnir>" "loynidómur" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1241` | loysingarmanna → **loysingarmonnum** | `("<loysingarmanna>" "loysingarmaður" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1242` | loðsur → **loðsi** | `("<loðsur>" "loðsur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1243` | lurtarar → **lurtarum** | `("<lurtarar>" "lurtari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1244` | lurtarar → **lurtarum** | `("<lurtarar>" "lurtari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1245` | luttakarar → **luttakarum** | `("<luttakarar>" "luttakari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1246` | luttakarar → **luttakarum** | `("<luttakarar>" "luttakari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1247` | luttøka → **luttøku** | `("<luttøka>" "luttøka" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1248` | luta → **lutum** | `("<luta>" "lutur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1249` | láglønarlondini → **láglønarlondunum** | `("<láglønarlondini>" "láglønarland" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1250` | láglønarlondini → **láglønarlondunum** | `("<láglønarlondini>" "láglønarland" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1251` | lánveitarin → **lánveitaranum** | `("<lánveitarin>" "lánveitari" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1252` | lækni → **lækna** | `("<lækni>" "lækni" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1253` | læknan → **læknanum** | `("<læknan>" "lækni" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1254` | læknar → **læknum** | `("<læknar>" "lækni" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1255` | læknar → **læknum** | `("<læknar>" "lækni" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1256` | lærari → **lærara** | `("<lærari>" "lærari" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1257` | lærarar → **lærarum** | `("<lærarar>" "lærari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1258` | lærarar → **lærarum** | `("<lærarar>" "lærari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1259` | lærararnar → **lærarunum** | `("<lærararnar>" "lærari" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1260` | lærlingar → **lærlingum** | `("<lærlingar>" "lærlingur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1261` | lærlingar → **lærlingum** | `("<lærlingar>" "lærlingur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1262` | lærugreinir → **lærugreinum** | `("<lærugreinir>" "lærugrein" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1263` | lærugreinir → **lærugreinum** | `("<lærugreinir>" "lærugrein" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1264` | líkisins → **líkinum** | `("<líkisins>" "líki" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1265` | línuskips → **línuskipi** | `("<línuskips>" "línuskip" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1266` | línuskipanna → **línuskipunum** | `("<línuskipanna>" "línuskip" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1267` | lóggáva → **lóggávu** | `("<lóggáva>" "lóggáva" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1268` | løgmans → **løgmanni** | `("<løgmans>" "løgmaður" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1269` | løgregla → **løgreglu** | `("<løgregla>" "løgregla" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1270` | løgregluna → **løgregluni** | `("<løgregluna>" "løgregla" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1271` | løgreglanna → **løgreglunum** | `("<løgreglanna>" "løgregla" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1272` | løgtingsins → **løgtinginum** | `("<løgtingsins>" "løgting" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1273` | løgtingsformaðurin → **løgtingsformanninum** | `("<løgtingsformaðurin>" "løgtingsformaður" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1274` | løgtingsgrannskoðararnir → **løgtingsgrannskoðarunum** | `("<løgtingsgrannskoðararnir>" "løgtingsgrannskoðari" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1275` | løgtingslimirnir → **løgtingslimunum** | `("<løgtingslimirnir>" "løgtingslimur" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1276` | løgtingslógina → **løgtingslógini** | `("<løgtingslógina>" "løgtingslóg" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1277` | løgtingsskrivstovuna → **løgtingsskrivstovuni** | `("<løgtingsskrivstovuna>" "løgtingsskrivstova" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1278` | løgtingsvalið → **løgtingsvalinum** | `("<løgtingsvalið>" "løgtingsval" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1279` | løgtingsvalið → **løgtingsvalinum** | `("<løgtingsvalið>" "løgtingsval" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1280` | løgunnar → **løguni** | `("<løgunnar>" "løga" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1281` | lønardeildin → **lønardeildini** | `("<lønardeildin>" "lønardeild" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1282` | løntakarar → **løntakarum** | `("<løntakarar>" "løntakari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1283` | løntakarar → **løntakarum** | `("<løntakarar>" "løntakari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1284` | løta → **løtu** | `("<løta>" "løta" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1285` | makin → **makanum** | `("<makin>" "maki" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1286` | makrel → **makreli** | `("<makrel>" "makrelur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1287` | maktina → **maktini** | `("<maktina>" "makt" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1288` | mamma → **mammu** | `("<mamma>" "mamma" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1289` | mamman → **mammuni** | `("<mamman>" "mamma" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1290` | mannagongdin → **mannagongdini** | `("<mannagongdin>" "mannagongd" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1291` | mannagongdir → **mannagongdum** | `("<mannagongdir>" "mannagongd" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1292` | mannagongdir → **mannagongdum** | `("<mannagongdir>" "mannagongd" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1293` | mannfólks → **mannfólki** | `("<mannfólks>" "mannfólk" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1294` | mann → **manni** | `("<mann>" "maður" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1295` | manningarinnar → **manningini** | `("<manningarinnar>" "manning" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1296` | manninganna → **manningunum** | `("<manninganna>" "manning" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1297` | mansins → **manninum** | `("<mansins>" "maður" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1298` | maskinmeistaranna → **maskinmeistarunum** | `("<maskinmeistaranna>" "maskinmeistari" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1299` | maskinrúmsins → **maskinrúminum** | `("<maskinrúmsins>" "maskinrúm" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1300` | medmenniskjur → **medmenniskjum** | `("<medmenniskjur>" "medmenniskja" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1301` | medmenniskjur → **medmenniskjum** | `("<medmenniskjur>" "medmenniskja" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1302` | meginlandsins → **meginlandinum** | `("<meginlandsins>" "meginland" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1303` | meginregla → **meginreglu** | `("<meginregla>" "meginregla" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1304` | meiriluti → **meiriluta** | `("<meiriluti>" "meiriluti" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1305` | meirvirðisgjalds → **meirvirðisgjaldi** | `("<meirvirðisgjalds>" "meirvirðisgjald" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1306` | meirvirðisgjaldsins → **meirvirðisgjaldinum** | `("<meirvirðisgjaldsins>" "meirvirðisgjald" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1307` | menningarlanda → **menningarlondum** | `("<menningarlanda>" "menningarland" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1308` | menningarlondini → **menningarlondunum** | `("<menningarlondini>" "menningarland" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1309` | menningarlondini → **menningarlondunum** | `("<menningarlondini>" "menningarland" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1310` | menniskjað → **menniskjanum** | `("<menniskjað>" "menniskja" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1311` | menniskjað → **menniskjanum** | `("<menniskjað>" "menniskja" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1312` | minnilutar → **minnilutum** | `("<minnilutar>" "minniluti" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1313` | minnilutar → **minnilutum** | `("<minnilutar>" "minniluti" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1314` | minnið → **minninum** | `("<minnið>" "minni" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1315` | minnið → **minninum** | `("<minnið>" "minni" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1316` | misskiljinga → **misskiljingum** | `("<misskiljinga>" "misskiljing" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1317` | miðdepilsins → **miðdeplinum** | `("<miðdepilsins>" "miðdepil" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1318` | miðjan → **miðjuni** | `("<miðjan>" "miðja" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1319` | miðilin → **miðlinum** | `("<miðilin>" "miðil" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1320` | miðilin → **miðlinum** | `("<miðilin>" "miðil" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1321` | miðlarnir → **miðlunum** | `("<miðlarnir>" "miðil" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1322` | miðvingar → **miðvingum** | `("<miðvingar>" "miðvingur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1323` | miðvingar → **miðvingum** | `("<miðvingar>" "miðvingur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1324` | miðøldin → **miðøldini** | `("<miðøldin>" "miðøld" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1325` | mjólkarvirkið → **mjólkarvirkinum** | `("<mjólkarvirkið>" "mjólkarvirki" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1326` | mjólkarvirkið → **mjólkarvirkinum** | `("<mjólkarvirkið>" "mjólkarvirki" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1327` | mongdin → **mongdini** | `("<mongdin>" "mongd" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1328` | menn → **monnum** | `("<menn>" "maður" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1329` | menn → **monnum** | `("<menn>" "maður" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1330` | menninir → **monnunum** | `("<menninir>" "maður" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1331` | morgunstundarinnar → **morgunstundini** | `("<morgunstundarinnar>" "morgunstund" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1332` | morðroyndar → **morðroynd** | `("<morðroyndar>" "morðroynd" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1333` | mosturinnar → **mostrini** | `("<mosturinnar>" "mostir" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1334` | munnan → **munnanum** | `("<munnan>" "munni" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1335` | munnin → **munninum** | `("<munnin>" "munnur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1336` | musikkskúlarnar → **musikkskúlunum** | `("<musikkskúlarnar>" "musikkskúli" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1337` | myndugleikarnar → **myndugleikunum** | `("<myndugleikarnar>" "myndugleiki" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1338` | myrkrið → **myrkrinum** | `("<myrkrið>" "myrkur" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1339` | myrkrið → **myrkrinum** | `("<myrkrið>" "myrkur" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1340` | málnevndina → **málnevndini** | `("<málnevndina>" "málnevnd" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1341` | málninga → **málningum** | `("<málninga>" "málningur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1342` | mánaferðanna → **mánaferðunum** | `("<mánaferðanna>" "mánaferð" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1343` | mánakvøldið → **mánakvøldinum** | `("<mánakvøldið>" "mánakvøld" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1344` | mánakvøldið → **mánakvøldinum** | `("<mánakvøldið>" "mánakvøld" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1345` | mótspælarar → **mótspælarum** | `("<mótspælarar>" "mótspælari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1346` | mótspælarar → **mótspælarum** | `("<mótspælarar>" "mótspælari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1347` | mótstøðuliðsins → **mótstøðuliðinum** | `("<mótstøðuliðsins>" "mótstøðulið" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1348` | mótstøðuliðsins → **mótstøðuliðnum** | `("<mótstøðuliðsins>" "mótstøðulið" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1349` | mótstøðurørslanna → **mótstøðurørslunum** | `("<mótstøðurørslanna>" "mótstøðurørsla" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1350` | móðurinnar → **móðurini** | `("<móðurinnar>" "móðir" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1351` | nevndar → **nevnd** | `("<nevndar>" "nevnd" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1352` | nevndarlimar → **nevndarlimi** | `("<nevndarlimar>" "nevndarlimur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1353` | nevndina → **nevndini** | `("<nevndina>" "nevnd" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1354` | nevndir → **nevndum** | `("<nevndir>" "nevnd" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1355` | nevndir → **nevndum** | `("<nevndir>" "nevnd" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1356` | nevndanna → **nevndunum** | `("<nevndanna>" "nevnd" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1357` | nevningatingsins → **nevningatinginum** | `("<nevningatingsins>" "nevningating" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1358` | niðurstøðurnar → **niðurstøðunum** | `("<niðurstøðurnar>" "niðurstøða" N Fem Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1359` | niðurstøðurnar → **niðurstøðunum** | `("<niðurstøðurnar>" "niðurstøða" N Fem Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1360` | norðmenn → **norðmonnum** | `("<norðmenn>" "norðmaður" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1361` | norðmenn → **norðmonnum** | `("<norðmenn>" "norðmaður" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1362` | norðoyinga → **norðoyingum** | `("<norðoyinga>" "norðoyingur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1363` | nábúgvin → **nábúgvanum** | `("<nábúgvin>" "nábúgvi" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1364` | námsfrøðingurin → **námsfrøðinginum** | `("<námsfrøðingurin>" "námsfrøðingur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1365` | námsfrøðinga → **námsfrøðingum** | `("<námsfrøðinga>" "námsfrøðingur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1366` | námsfrøðingarnar → **námsfrøðingunum** | `("<námsfrøðingarnar>" "námsfrøðingur" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1367` | næmingin → **næminginum** | `("<næmingin>" "næmingur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1368` | nólsoyingsins → **nólsoyinginum** | `("<nólsoyingsins>" "nólsoyingur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1369` | nólsoyingar → **nólsoyingum** | `("<nólsoyingar>" "nólsoyingur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1370` | nólsoyingar → **nólsoyingum** | `("<nólsoyingar>" "nólsoyingur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1371` | nøgdar → **nøgd** | `("<nøgdar>" "nøgd" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1372` | navna → **nøvnum** | `("<navna>" "navn" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1373` | nøvnini → **nøvnunum** | `("<nøvnini>" "navn" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1374` | nøvnini → **nøvnunum** | `("<nøvnini>" "navn" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1375` | nýføðingin → **nýføðinginum** | `("<nýføðingin>" "nýføðingur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1376` | nýggjársdags → **nýggjársdegi** | `("<nýggjársdags>" "nýggjársdagur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1377` | oddaliðsins → **oddaliðnum** | `("<oddaliðsins>" "oddalið" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1378` | oddamenn → **oddamonnum** | `("<oddamenn>" "oddamaður" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1379` | oddamenn → **oddamonnum** | `("<oddamenn>" "oddamaður" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1380` | olja → **olju** | `("<olja>" "olja" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1381` | oljufeløgini → **oljufeløgunum** | `("<oljufeløgini>" "oljufelag" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1382` | oljufeløgini → **oljufeløgunum** | `("<oljufeløgini>" "oljufelag" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1383` | oljuvinnan → **oljuvinnuni** | `("<oljuvinnan>" "oljuvinna" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1384` | omma → **ommu** | `("<omma>" "omma" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1385` | operan → **operuni** | `("<operan>" "opera" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1386` | orkestrið → **orkestrinum** | `("<orkestrið>" "orkestur" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1387` | orkestrið → **orkestrinum** | `("<orkestrið>" "orkestur" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1388` | orka → **orku** | `("<orka>" "orka" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1389` | orðið → **orðinum** | `("<orðið>" "orð" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1390` | orðið → **orðinum** | `("<orðið>" "orð" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1391` | oyggjar → **oyggj** | `("<oyggjar>" "oyggj" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1392` | oyggjalanda → **oyggjalondum** | `("<oyggjalanda>" "oyggjaland" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1393` | pantifútarnar → **pantifútunum** | `("<pantifútarnar>" "pantifúti" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1394` | parløg → **parløgum** | `("<parløg>" "parlag" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1395` | parløg → **parløgum** | `("<parløg>" "parlag" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1396` | parteigarar → **parteigarum** | `("<parteigarar>" "parteigari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1397` | parteigarar → **parteigarum** | `("<parteigarar>" "parteigari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1398` | part → **parti** | `("<part>" "partur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1399` | partsins → **partinum** | `("<partsins>" "partur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1400` | pedagogarnar → **pedagogunum** | `("<pedagogarnar>" "pedagogur" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1401` | peningastovnarnir → **peningastovnunum** | `("<peningastovnarnir>" "peningastovnur" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1402` | pensjonist → **pensjonisti** | `("<pensjonist>" "pensjonistur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1403` | pensjonistsins → **pensjonistinum** | `("<pensjonistsins>" "pensjonistur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1404` | pensjonistarnir → **pensjonistunum** | `("<pensjonistarnir>" "pensjonistur" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1405` | persón → **persóni** | `("<persón>" "persónur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1406` | persónsins → **persóninum** | `("<persónsins>" "persónur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1407` | persónar → **persónum** | `("<persónar>" "persónur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1408` | persónar → **persónum** | `("<persónar>" "persónur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1409` | plássanna → **plássunum** | `("<plássanna>" "pláss" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1410` | politikarar → **politikarum** | `("<politikarar>" "politikari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1411` | politikarar → **politikarum** | `("<politikarar>" "politikari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1412` | politikararnir → **politikarunum** | `("<politikararnir>" "politikari" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1413` | politikkaran → **politikkaranum** | `("<politikkaran>" "politikkari" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1414` | politikkarar → **politikkarum** | `("<politikkarar>" "politikkari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1415` | politikkarar → **politikkarum** | `("<politikkarar>" "politikkari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1416` | politisins → **politinum** | `("<politisins>" "politi" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1417` | posabandið → **posabandinum** | `("<posabandið>" "posaband" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1418` | posabandið → **posabandinum** | `("<posabandið>" "posaband" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1419` | posthúsins → **posthúsinum** | `("<posthúsins>" "posthús" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1420` | postverksins → **postverkinum** | `("<postverksins>" "postverk" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1421` | prestur → **presti** | `("<prestur>" "prestur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1422` | presturin → **prestinum** | `("<presturin>" "prestur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1423` | prestanna → **prestunum** | `("<prestanna>" "prestur" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1424` | privatlívsins → **privatlívinum** | `("<privatlívsins>" "privatlív" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1425` | profetar → **profetum** | `("<profetar>" "profetur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1426` | profetar → **profetum** | `("<profetar>" "profetur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1427` | prosenta → **prosentum** | `("<prosenta>" "prosent" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1428` | prósturin → **próstinum** | `("<prósturin>" "próstur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1429` | próvdómararnir → **próvdómarunum** | `("<próvdómararnir>" "próvdómari" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1430` | pápi → **pápa** | `("<pápi>" "pápi" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1431` | partar → **pørtum** | `("<partar>" "partur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1432` | partar → **pørtum** | `("<partar>" "partur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1433` | rakst → **rakstri** | `("<rakst>" "rakstur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1434` | rakst → **rakstri** | `("<rakst>" "rakstur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1435` | rannsóknar → **rannsókn** | `("<rannsóknar>" "rannsókn" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1436` | regla → **reglu** | `("<regla>" "regla" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1437` | reiðaríið → **reiðarínum** | `("<reiðaríið>" "reiðarí" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1438` | reiðaríið → **reiðarínum** | `("<reiðaríið>" "reiðarí" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1439` | reiðaría → **reiðaríum** | `("<reiðaría>" "reiðarí" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1440` | reiðrið → **reiðrinum** | `("<reiðrið>" "reiður" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1441` | reiðrið → **reiðrinum** | `("<reiðrið>" "reiður" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1442` | rektarin → **rektaranum** | `("<rektarin>" "rektari" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1443` | republikanararnar → **republikanarunum** | `("<republikanararnar>" "republikanari" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1444` | rossið → **rossinum** | `("<rossið>" "ross" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1445` | rossið → **rossinum** | `("<rossið>" "ross" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1446` | royndin → **royndini** | `("<royndin>" "roynd" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1447` | roynda → **royndum** | `("<roynda>" "roynd" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1448` | rundkoyringina → **rundkoyringini** | `("<rundkoyringina>" "rundkoyring" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1449` | ryggfjøðurina → **ryggfjøðurini** | `("<ryggfjøðurina>" "ryggfjøður" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1450` | ráðstovur → **ráðstovum** | `("<ráðstovur>" "ráðstova" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1451` | ráðstovur → **ráðstovum** | `("<ráðstovur>" "ráðstova" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1452` | rætt → **rætti** | `("<rætt>" "rættur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1453` | rættin → **rættinum** | `("<rættin>" "rættur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1454` | ríkis → **ríki** | `("<ríkis>" "ríki" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1455` | ríkið → **ríkinum** | `("<ríkið>" "ríki" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1456` | ríkið → **ríkinum** | `("<ríkið>" "ríki" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1457` | ríkisfelagsskapin → **ríkisfelagsskapinum** | `("<ríkisfelagsskapin>" "ríkisfelagsskapur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1458` | sakarmálsins → **sakarmálinum** | `("<sakarmálsins>" "sakarmál" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1459` | sakns → **sakni** | `("<sakns>" "saknur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1460` | samfelags → **samfelagi** | `("<samfelags>" "samfelag" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1461` | samgonga → **samgongu** | `("<samgonga>" "samgonga" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1462` | samgongufelagi → **samgongufelaga** | `("<samgongufelagi>" "samgongufelagi" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1463` | samgongufloks → **samgonguflokki** | `("<samgongufloks>" "samgonguflokkur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1464` | samgonguflokkurin → **samgonguflokkinum** | `("<samgonguflokkurin>" "samgonguflokkur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1465` | samgonguflokkanna → **samgonguflokkunum** | `("<samgonguflokkanna>" "samgonguflokkur" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1466` | samgonguna → **samgonguni** | `("<samgonguna>" "samgonga" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1467` | samtaksins → **samtakinum** | `("<samtaksins>" "samtak" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1468` | samtyktarinnar → **samtyktini** | `("<samtyktarinnar>" "samtykt" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1469` | samtíðina → **samtíðini** | `("<samtíðina>" "samtíð" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1470` | sangsins → **sanginum** | `("<sangsins>" "sangur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1471` | savnsins → **savninum** | `("<savnsins>" "savn" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1472` | seljarans → **seljaranum** | `("<seljarans>" "seljari" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1473` | semingsmaðurin → **semingsmanninum** | `("<semingsmaðurin>" "semingsmaður" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1474` | semingsmenninir → **semingsmonnunum** | `("<semingsmenninir>" "semingsmaður" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1475` | semja → **semju** | `("<semja>" "semja" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1476` | semjur → **semjum** | `("<semjur>" "semja" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1477` | semjur → **semjum** | `("<semjur>" "semja" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1478` | semjuna → **semjuni** | `("<semjuna>" "semja" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1479` | senatið → **senatinum** | `("<senatið>" "senat" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1480` | senatið → **senatinum** | `("<senatið>" "senat" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1481` | sendimansins → **sendimanninum** | `("<sendimansins>" "sendimaður" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1482` | sendinevndin → **sendinevndini** | `("<sendinevndin>" "sendinevnd" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1483` | sendistova → **sendistovum** | `("<sendistova>" "sendistova" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1484` | sendistovunnar → **sendistovuni** | `("<sendistovunnar>" "sendistova" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1485` | sensururin → **sensurinum** | `("<sensururin>" "sensurur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1486` | serfrøðinga → **serfrøðingum** | `("<serfrøðinga>" "serfrøðingur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1487` | serfrøðingarnar → **serfrøðingunum** | `("<serfrøðingarnar>" "serfrøðingur" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1488` | serlæknar → **serlæknum** | `("<serlæknar>" "serlækni" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1489` | serlæknar → **serlæknum** | `("<serlæknar>" "serlækni" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1490` | serlæknarnir → **serlæknunum** | `("<serlæknarnir>" "serlækni" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1491` | sersambondini → **sersambondunum** | `("<sersambondini>" "sersamband" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1492` | sersambondini → **sersambondunum** | `("<sersambondini>" "sersamband" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1493` | serskúlar → **serskúlum** | `("<serskúlar>" "serskúli" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1494` | serskúlar → **serskúlum** | `("<serskúlar>" "serskúli" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1495` | seyðahús → **seyðahúsi** | `("<seyðahús>" "seyðahús" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1496` | seyðahús → **seyðahúsi** | `("<seyðahús>" "seyðahús" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1497` | seyðahús → **seyðahúsi** | `("<seyðahús>" "seyðahús" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1498` | seyðurin → **seyðinum** | `("<seyðurin>" "seyður" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1499` | siglingarinnar → **siglingini** | `("<siglingarinnar>" "sigling" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1500` | silkis → **silki** | `("<silkis>" "silki" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1501` | sirkul → **sirkli** | `("<sirkul>" "sirkul" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1502` | sirkul → **sirkli** | `("<sirkul>" "sirkul" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1503` | siðloysis → **siðloysi** | `("<siðloysis>" "siðloysi" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1504` | siðmenningar → **siðmenningum** | `("<siðmenningar>" "siðmenning" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1505` | siðmenningar → **siðmenningum** | `("<siðmenningar>" "siðmenning" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1506` | siðvenja → **siðvenju** | `("<siðvenja>" "siðvenja" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1507` | sjaførarnar → **sjaførunum** | `("<sjaførarnar>" "sjaførur" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1508` | sjálvsognarstovnarnar → **sjálvsognarstovnunum** | `("<sjálvsognarstovnarnar>" "sjálvsognarstovnur" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1509` | sjálvstýris → **sjálvstýri** | `("<sjálvstýris>" "sjálvstýri" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1510` | sjálvstýrismanna → **sjálvstýrismonnum** | `("<sjálvstýrismanna>" "sjálvstýrismaður" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1511` | sjófuglin → **sjófuglinum** | `("<sjófuglin>" "sjófuglur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1512` | sjófólks → **sjófólki** | `("<sjófólks>" "sjófólk" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1513` | sjómann → **sjómanni** | `("<sjómann>" "sjómaður" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1514` | sjónarhorn → **sjónarhorni** | `("<sjónarhorn>" "sjónarhorn" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1515` | sjónarhorn → **sjónarhorni** | `("<sjónarhorn>" "sjónarhorn" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1516` | sjónarhorna → **sjónarhornum** | `("<sjónarhorna>" "sjónarhorn" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1517` | sjónarmið → **sjónarmiði** | `("<sjónarmið>" "sjónarmið" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1518` | sjónarmið → **sjónarmiði** | `("<sjónarmið>" "sjónarmið" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1519` | sjónleikaranna → **sjónleikarunum** | `("<sjónleikaranna>" "sjónleikari" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1520` | sjónvarpsins → **sjónvarpinum** | `("<sjónvarpsins>" "sjónvarp" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1521` | sjótrøllið → **sjótrøllinum** | `("<sjótrøllið>" "sjótrøll" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1522` | sjótrøllið → **sjótrøllinum** | `("<sjótrøllið>" "sjótrøll" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1523` | sjúklingurin → **sjúklinginum** | `("<sjúklingurin>" "sjúklingur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1524` | sjúklingarnar → **sjúklingunum** | `("<sjúklingarnar>" "sjúklingur" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1525` | sjúkrahúsins → **sjúkrahúsinum** | `("<sjúkrahúsins>" "sjúkrahús" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1526` | sjúkrahúsanna → **sjúkrahúsunum** | `("<sjúkrahúsanna>" "sjúkrahús" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1527` | sjúkrahúsverkið → **sjúkrahúsverkinum** | `("<sjúkrahúsverkið>" "sjúkrahúsverk" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1528` | sjúkrahúsverkið → **sjúkrahúsverkinum** | `("<sjúkrahúsverkið>" "sjúkrahúsverk" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1529` | sjúkrakassin → **sjúkrakassanum** | `("<sjúkrakassin>" "sjúkrakassi" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1530` | sjúkrasystranna → **sjúkrasystrunum** | `("<sjúkrasystranna>" "sjúkrasystir" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1531` | skaldsins → **skaldinum** | `("<skaldsins>" "skald" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1532` | skalda → **skaldum** | `("<skalda>" "skald" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1533` | skattaborgararnir → **skattaborgarunum** | `("<skattaborgararnir>" "skattaborgari" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1534` | skattavaldsins → **skattavaldinum** | `("<skattavaldsins>" "skattavald" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1535` | skattgjaldaran → **skattgjaldaranum** | `("<skattgjaldaran>" "skattgjaldari" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1536` | skattgjaldararnar → **skattgjaldarunum** | `("<skattgjaldararnar>" "skattgjaldari" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1537` | skattir → **skattum** | `("<skattir>" "skattur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1538` | skattir → **skattum** | `("<skattir>" "skattur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1539` | skaði → **skaða** | `("<skaði>" "skaði" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1540` | skaðanevndarinnar → **skaðanevndini** | `("<skaðanevndarinnar>" "skaðanevnd" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1541` | skaðar → **skaðum** | `("<skaðar>" "skaði" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1542` | skaðar → **skaðum** | `("<skaðar>" "skaði" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1543` | skipanina → **skipanini** | `("<skipanina>" "skipan" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1544` | skipari → **skipara** | `("<skipari>" "skipari" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1545` | skiparans → **skiparanum** | `("<skiparans>" "skipari" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1546` | skipararnir → **skiparunum** | `("<skipararnir>" "skipari" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1547` | skipasmiðjunnar → **skipasmiðjuni** | `("<skipasmiðjunnar>" "skipasmiðja" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1548` | skips → **skipi** | `("<skips>" "skip" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1549` | skipsins → **skipinum** | `("<skipsins>" "skip" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1550` | skrivstovan → **skrivstovuni** | `("<skrivstovan>" "skrivstova" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1551` | skriðsólja → **skriðsólju** | `("<skriðsólja>" "skriðsólja" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1552` | skrásetingar → **skrásetingum** | `("<skrásetingar>" "skráseting" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1553` | skrásetingar → **skrásetingum** | `("<skrásetingar>" "skráseting" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1554` | skurðfjallanna → **skurðfjøllunum** | `("<skurðfjallanna>" "skurðfjall" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1555` | skyldfólks → **skyldfólki** | `("<skyldfólks>" "skyldfólk" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1556` | skótarnir → **skótunum** | `("<skótarnir>" "skóti" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1557` | skúlan → **skúlanum** | `("<skúlan>" "skúli" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1558` | skúlanæmingurin → **skúlanæminginum** | `("<skúlanæmingurin>" "skúlanæmingur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1559` | skúlastjórans → **skúlastjóranum** | `("<skúlastjórans>" "skúlastjóri" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1560` | skúlatíðarinnar → **skúlatíðini** | `("<skúlatíðarinnar>" "skúlatíð" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1561` | skúlaárs → **skúlaári** | `("<skúlaárs>" "skúlaár" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1562` | skúlar → **skúlum** | `("<skúlar>" "skúli" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1563` | skúlar → **skúlum** | `("<skúlar>" "skúli" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1564` | skúlarnar → **skúlunum** | `("<skúlarnar>" "skúli" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1565` | slektirnar → **slektunum** | `("<slektirnar>" "slekt" N Fem Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1566` | slektirnar → **slektunum** | `("<slektirnar>" "slekt" N Fem Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1567` | sluppir → **sluppum** | `("<sluppir>" "slupp" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1568` | sluppir → **sluppum** | `("<sluppir>" "slupp" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1569` | sløkkiliðið → **sløkkiliðnum** | `("<sløkkiliðið>" "sløkkilið" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1570` | sløkkiliðið → **sløkkiliðnum** | `("<sløkkiliðið>" "sløkkilið" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1571` | smittan → **smittuni** | `("<smittan>" "smitta" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1572` | smoltsins → **smoltinum** | `("<smoltsins>" "smolt" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1573` | smoltstøðir → **smoltstøðum** | `("<smoltstøðir>" "smoltstøð" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1574` | smoltstøðir → **smoltstøðum** | `("<smoltstøðir>" "smoltstøð" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1575` | smágentur → **smágentum** | `("<smágentur>" "smágenta" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1576` | smágentur → **smágentum** | `("<smágentur>" "smágenta" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1577` | smátjóðir → **smátjóðum** | `("<smátjóðir>" "smátjóð" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1578` | smátjóðir → **smátjóðum** | `("<smátjóðir>" "smátjóð" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1579` | smør → **smøri** | `("<smør>" "smør" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1580` | smør → **smøri** | `("<smør>" "smør" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1581` | songarkona → **songarkonu** | `("<songarkona>" "songarkona" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1582` | sorinskrivarans → **sorinskrivaranum** | `("<sorinskrivarans>" "sorinskrivari" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1583` | sosialisma → **sosialismu** | `("<sosialisma>" "sosialisma" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1584` | spaniamenn → **spaniamonnum** | `("<spaniamenn>" "spaniamaður" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1585` | spaniamenn → **spaniamonnum** | `("<spaniamenn>" "spaniamaður" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1586` | spanióli → **spanióla** | `("<spanióli>" "spanióli" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1587` | sparikassin → **sparikassanum** | `("<sparikassin>" "sparikassi" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1588` | sparikassarnir → **sparikassunum** | `("<sparikassarnir>" "sparikassi" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1589` | spekulanta → **spekulantum** | `("<spekulanta>" "spekulantur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1590` | spitalskunnar → **spitalskuni** | `("<spitalskunnar>" "spitalska" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1591` | starvsfelagar → **starvsfeløgum** | `("<starvsfelagar>" "starvsfelagi" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1592` | starvsfelagar → **starvsfeløgum** | `("<starvsfelagar>" "starvsfelagi" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1593` | starvsfólks → **starvsfólki** | `("<starvsfólks>" "starvsfólk" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1594` | starvsfólksins → **starvsfólkinum** | `("<starvsfólksins>" "starvsfólk" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1595` | starvsfólk → **starvsfólkum** | `("<starvsfólk>" "starvsfólk" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1596` | starvsfólk → **starvsfólkum** | `("<starvsfólk>" "starvsfólk" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1597` | starvsfólkini → **starvsfólkunum** | `("<starvsfólkini>" "starvsfólk" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1598` | starvsfólkini → **starvsfólkunum** | `("<starvsfólkini>" "starvsfólk" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1599` | starvsnevndarinnar → **starvsnevndini** | `("<starvsnevndarinnar>" "starvsnevnd" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1600` | starvsstovan → **starvsstovuni** | `("<starvsstovan>" "starvsstova" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1601` | staturin → **statinum** | `("<staturin>" "statur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1602` | statanna → **statunum** | `("<statanna>" "statur" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1603` | steinsins → **steininum** | `("<steinsins>" "steinur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1604` | stigtakarar → **stigtakarum** | `("<stigtakarar>" "stigtakari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1605` | stigtakarar → **stigtakarum** | `("<stigtakarar>" "stigtakari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1606` | stjóri → **stjóra** | `("<stjóri>" "stjóri" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1607` | stjórans → **stjóranum** | `("<stjórans>" "stjóri" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1608` | stjórnardeildanna → **stjórnardeildunum** | `("<stjórnardeildanna>" "stjórnardeild" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1609` | stjórnarráðs → **stjórnarráði** | `("<stjórnarráðs>" "stjórnarráð" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1610` | stjórnin → **stjórnini** | `("<stjórnin>" "stjórn" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1611` | stovnanin → **stovnanini** | `("<stovnanin>" "stovnan" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1612` | stovn → **stovni** | `("<stovn>" "stovnur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1613` | stovnsins → **stovninum** | `("<stovnsins>" "stovnur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1614` | strandarlond → **strandarlondum** | `("<strandarlond>" "strandarland" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1615` | strandarlond → **strandarlondum** | `("<strandarlond>" "strandarland" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1616` | strandarlondini → **strandarlondunum** | `("<strandarlondini>" "strandarland" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1617` | strandarlondini → **strandarlondunum** | `("<strandarlondini>" "strandarland" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1618` | strandfaraskipini → **strandfaraskipunum** | `("<strandfaraskipini>" "strandfaraskip" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1619` | strandfaraskipini → **strandfaraskipunum** | `("<strandfaraskipini>" "strandfaraskip" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1620` | strondin → **strondini** | `("<strondin>" "strond" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1621` | stílurin → **stílinum** | `("<stílurin>" "stílur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1622` | støða → **støðu** | `("<støða>" "støða" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1623` | støðan → **støðuni** | `("<støðan>" "støða" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1624` | stýrhúsins → **stýrhúsinum** | `("<stýrhúsins>" "stýrhús" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1625` | stýris → **stýri** | `("<stýris>" "stýri" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1626` | stýrimannin → **stýrimanninum** | `("<stýrimannin>" "stýrimaður" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1627` | stýrimenn → **stýrimonnum** | `("<stýrimenn>" "stýrimaður" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1628` | stýrimenn → **stýrimonnum** | `("<stýrimenn>" "stýrimaður" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1629` | stýrið → **stýrinum** | `("<stýrið>" "stýri" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1630` | stýrið → **stýrinum** | `("<stýrið>" "stýri" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1631` | sultánin → **sultáninum** | `("<sultánin>" "sultánur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1632` | sumbinga → **sumbingum** | `("<sumbinga>" "sumbingur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1633` | summargrátítlingsins → **summargrátítlinginum** | `("<summargrátítlingsins>" "summargrátítlingur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1634` | sunnumorgunin → **sunnumorgninum** | `("<sunnumorgunin>" "sunnumorgun" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1635` | sunnumorgunin → **sunnumorgninum** | `("<sunnumorgunin>" "sunnumorgun" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1636` | svians → **svianum** | `("<svians>" "svii" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1637` | svimjihøllin → **svimjihøllini** | `("<svimjihøllin>" "svimjihøll" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1638` | syndar → **synd** | `("<syndar>" "synd" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1639` | syndina → **syndini** | `("<syndina>" "synd" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1640` | synda → **syndum** | `("<synda>" "synd" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1641` | systrina → **systrini** | `("<systrina>" "systir" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1642` | systrar → **systrum** | `("<systrar>" "systir" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1643` | systrar → **systrum** | `("<systrar>" "systir" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1644` | systranna → **systrunum** | `("<systranna>" "systir" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1645` | systurfelaga → **systurfeløgum** | `("<systurfelaga>" "systurfelag" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1646` | sálarfrøðings → **sálarfrøðingi** | `("<sálarfrøðings>" "sálarfrøðingur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1647` | sálarfrøðingar → **sálarfrøðingum** | `("<sálarfrøðingar>" "sálarfrøðingur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1648` | sálarfrøðingar → **sálarfrøðingum** | `("<sálarfrøðingar>" "sálarfrøðingur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1649` | sáttmálabrotið → **sáttmálabrotinum** | `("<sáttmálabrotið>" "sáttmálabrot" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1650` | sáttmálabrotið → **sáttmálabrotinum** | `("<sáttmálabrotið>" "sáttmálabrot" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1651` | sáðmannin → **sáðmanninum** | `("<sáðmannin>" "sáðmaður" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1652` | síða → **síðu** | `("<síða>" "síða" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1653` | síða → **síðum** | `("<síða>" "síða" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1654` | sóknarpresturin → **sóknarprestinum** | `("<sóknarpresturin>" "sóknarprestur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1655` | sagnarinnar → **søgnini** | `("<sagnarinnar>" "søgn" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1656` | søga → **søgu** | `("<søga>" "søga" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1657` | søgunnar → **søguni** | `("<søgunnar>" "søga" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1658` | súrevnis → **súrevni** | `("<súrevnis>" "súrevni" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1659` | sýslumansins → **sýslumanninum** | `("<sýslumansins>" "sýslumaður" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1660` | tals → **tali** | `("<tals>" "tal" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1661` | tala → **talu** | `("<tala>" "tala" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1662` | talupedagogs → **talupedagogi** | `("<talupedagogs>" "talupedagogur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1663` | talvfelaga → **talvfeløgum** | `("<talvfelaga>" "talvfelag" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1664` | tannlæknans → **tannlæknanum** | `("<tannlæknans>" "tannlækni" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1665` | tannlæknarnar → **tannlæknunum** | `("<tannlæknarnar>" "tannlækni" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1666` | taralongan → **taralonguni** | `("<taralongan>" "taralonga" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1667` | teknmáls → **teknmáli** | `("<teknmáls>" "teknmál" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1668` | teldlanna → **teldlunum** | `("<teldlanna>" "teldil" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1669` | teldan → **telduni** | `("<teldan>" "telda" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1670` | telefonnummar → **telefonnumrum** | `("<telefonnummar>" "telefonnummar" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1671` | telefonnummar → **telefonnumrum** | `("<telefonnummar>" "telefonnummar" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1672` | telefonsteyrarnir → **telefonsteyrunum** | `("<telefonsteyrarnir>" "telefonsteyri" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1673` | tilburðurin → **tilburðinum** | `("<tilburðurin>" "tilburður" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1674` | tilfar → **tilfari** | `("<tilfar>" "tilfar" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1675` | tilfar → **tilfari** | `("<tilfar>" "tilfar" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1676` | tilflytarar → **tilflytarum** | `("<tilflytarar>" "tilflytari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1677` | tilflytarar → **tilflytarum** | `("<tilflytarar>" "tilflytari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1678` | tilgongdarinnar → **tilgongdini** | `("<tilgongdarinnar>" "tilgongd" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1679` | tilhaldsins → **tilhaldinum** | `("<tilhaldsins>" "tilhald" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1680` | tilmælis → **tilmæli** | `("<tilmælis>" "tilmæli" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1681` | tiltak → **tiltaki** | `("<tiltak>" "tiltak" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1682` | tiltak → **tiltaki** | `("<tiltak>" "tiltak" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1683` | tiltaksins → **tiltakinum** | `("<tiltaksins>" "tiltak" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1684` | tilverunnar → **tilveruni** | `("<tilverunnar>" "tilvera" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1685` | tinghúsins → **tinghúsinum** | `("<tinghúsins>" "tinghús" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1686` | tingsins → **tinginum** | `("<tingsins>" "ting" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1687` | tinglýsingina → **tinglýsingini** | `("<tinglýsingina>" "tinglýsing" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1688` | tingmannin → **tingmanninum** | `("<tingmannin>" "tingmaður" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1689` | tingmenn → **tingmonnum** | `("<tingmenn>" "tingmaður" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1690` | tingmenn → **tingmonnum** | `("<tingmenn>" "tingmaður" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1691` | tjóðarinnar → **tjóðini** | `("<tjóðarinnar>" "tjóð" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1692` | tjóðveldisins → **tjóðveldinum** | `("<tjóðveldisins>" "tjóðveldi" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1693` | toftamenn → **toftamonnum** | `("<toftamenn>" "toftamaður" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1694` | toftamenn → **toftamonnum** | `("<toftamenn>" "toftamaður" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1695` | tolks → **tolki** | `("<tolks>" "tolkur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1696` | tollaranna → **tollarunum** | `("<tollaranna>" "tollari" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1697` | toskur → **toski** | `("<toskur>" "toskur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1698` | trupulleikan → **trupulleikanum** | `("<trupulleikan>" "trupulleiki" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1699` | tryggingarfelaganna → **tryggingarfeløgunum** | `("<tryggingarfelaganna>" "tryggingarfelag" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1700` | tryggingina → **tryggingini** | `("<tryggingina>" "trygging" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1701` | træta → **trætu** | `("<træta>" "træta" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1702` | trónuna → **trónuni** | `("<trónuna>" "tróna" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1703` | trølsins → **trøllinum** | `("<trølsins>" "trøll" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1704` | trøllantar → **trøllont** | `("<trøllantar>" "trøllont" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1705` | tungutala → **tungutalu** | `("<tungutala>" "tungutala" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1706` | turka → **turkum** | `("<turka>" "turkur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1707` | tænari → **tænara** | `("<tænari>" "tænari" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1708` | tænastumanna → **tænastumonnum** | `("<tænastumanna>" "tænastumaður" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1709` | tænastuvinnuna → **tænastuvinnuni** | `("<tænastuvinnuna>" "tænastuvinna" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1710` | tíðar → **tíð** | `("<tíðar>" "tíð" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1711` | tíðarfreistir → **tíðarfreistum** | `("<tíðarfreistir>" "tíðarfreist" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1712` | tíðarfreistir → **tíðarfreistum** | `("<tíðarfreistir>" "tíðarfreist" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1713` | tíðarskeiðs → **tíðarskeiði** | `("<tíðarskeiðs>" "tíðarskeið" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1714` | tíðindastovuna → **tíðindastovuni** | `("<tíðindastovuna>" "tíðindastova" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1715` | tíðin → **tíðini** | `("<tíðin>" "tíð" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1716` | tíða → **tíðum** | `("<tíða>" "tíð" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1717` | tónaskaldsins → **tónaskaldinum** | `("<tónaskaldsins>" "tónaskald" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1718` | tørvin → **tørvinum** | `("<tørvin>" "tørvur" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1719` | týdningurin → **týdninginum** | `("<týdningurin>" "týdningur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1720` | týsmorgun → **týsmorgni** | `("<týsmorgun>" "týsmorgun" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1721` | týsmorgun → **týsmorgni** | `("<týsmorgun>" "týsmorgun" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1722` | týðingina → **týðingini** | `("<týðingina>" "týðing" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1723` | uglubóndin → **uglubóndanum** | `("<uglubóndin>" "uglubóndi" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1724` | umboðsins → **umboðinum** | `("<umboðsins>" "umboð" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1725` | umboðsmann → **umboðsmanni** | `("<umboðsmann>" "umboðsmaður" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1726` | umboðsmansins → **umboðsmanninum** | `("<umboðsmansins>" "umboðsmaður" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1727` | umboðsnevndin → **umboðsnevndini** | `("<umboðsnevndin>" "umboðsnevnd" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1728` | umboða → **umboðum** | `("<umboða>" "umboð" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1729` | umheimsins → **umheiminum** | `("<umheimsins>" "umheimur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1730` | ummælararnar → **ummælarunum** | `("<ummælararnar>" "ummælari" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1731` | umsitingar → **umsiting** | `("<umsitingar>" "umsiting" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1732` | umsitingin → **umsitingini** | `("<umsitingin>" "umsiting" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1733` | umsjónarmansins → **umsjónarmanninum** | `("<umsjónarmansins>" "umsjónarmaður" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1734` | umstøðanna → **umstøðunum** | `("<umstøðanna>" "umstøður" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1735` | umsøkjari → **umsøkjara** | `("<umsøkjari>" "umsøkjari" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1736` | umsøkjaran → **umsøkjaranum** | `("<umsøkjaran>" "umsøkjari" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1737` | umsøkjararnir → **umsøkjarunum** | `("<umsøkjararnir>" "umsøkjari" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1738` | undirhaldsins → **undirhaldinum** | `("<undirhaldsins>" "undirhald" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1739` | undirveitarar → **undirveitarum** | `("<undirveitarar>" "undirveitari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1740` | undirveitarar → **undirveitarum** | `("<undirveitarar>" "undirveitari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1741` | undurverk → **undurverkum** | `("<undurverk>" "undurverk" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1742` | undurverk → **undurverkum** | `("<undurverk>" "undurverk" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1743` | ungdómur → **ungdómi** | `("<ungdómur>" "ungdómur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1744` | ungdómurin → **ungdóminum** | `("<ungdómurin>" "ungdómur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1745` | uppboðssøla → **uppboðssølu** | `("<uppboðssøla>" "uppboðssøla" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1746` | uppgávuna → **uppgávuni** | `("<uppgávuna>" "uppgáva" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1747` | upphavs → **upphavi** | `("<upphavs>" "upphav" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1748` | upphæddar → **upphædd** | `("<upphæddar>" "upphædd" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1749` | upplivingar → **upplivingum** | `("<upplivingar>" "uppliving" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1750` | upplivingar → **upplivingum** | `("<upplivingar>" "uppliving" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1751` | upplivinganna → **upplivingunum** | `("<upplivinganna>" "uppliving" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1752` | upprunafólkið → **upprunafólkinum** | `("<upprunafólkið>" "upprunafólk" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1753` | upprunafólkið → **upprunafólkinum** | `("<upprunafólkið>" "upprunafólk" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1754` | upprunafólkini → **upprunafólkunum** | `("<upprunafólkini>" "upprunafólk" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1755` | upprunafólkini → **upprunafólkunum** | `("<upprunafólkini>" "upprunafólk" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1756` | uppskota → **uppskotum** | `("<uppskota>" "uppskot" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1757` | uppvakstrarins → **uppvøkstrinum** | `("<uppvakstrarins>" "uppvøkstur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1758` | uppáhaldið → **uppáhaldinum** | `("<uppáhaldið>" "uppáhald" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1759` | uppáhaldið → **uppáhaldinum** | `("<uppáhaldið>" "uppáhald" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1760` | upsastovnurin → **upsastovninum** | `("<upsastovnurin>" "upsastovnur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1761` | valdsharrarnir → **valdsharrunum** | `("<valdsharrarnir>" "valdsharri" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1762` | valevnis → **valevni** | `("<valevnis>" "valevni" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1763` | valnevndina → **valnevndini** | `("<valnevndina>" "valnevnd" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1764` | valstýrið → **valstýrinum** | `("<valstýrið>" "valstýri" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1765` | valstýrið → **valstýrinum** | `("<valstýrið>" "valstýri" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1766` | vandarnir → **vandunum** | `("<vandarnir>" "vandi" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1767` | vangamyndarinnar → **vangamyndini** | `("<vangamyndarinnar>" "vangamynd" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1768` | vanlukkuna → **vanlukkuni** | `("<vanlukkuna>" "vanlukka" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1769` | varamaður → **varamanni** | `("<varamaður>" "varamaður" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1770` | vatnið → **vatninum** | `("<vatnið>" "vatn" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1771` | vatnið → **vatninum** | `("<vatnið>" "vatn" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1772` | vatnorka → **vatnorku** | `("<vatnorka>" "vatnorka" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1773` | vatnorkuverksins → **vatnorkuverkinum** | `("<vatnorkuverksins>" "vatnorkuverk" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1774` | veganetsins → **veganetinum** | `("<veganetsins>" "veganet" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1775` | veggjanna → **veggjunum** | `("<veggjanna>" "veggur" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1776` | veitararnir → **veitarunum** | `("<veitararnir>" "veitari" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1777` | veiðimanna → **veiðimonnum** | `("<veiðimanna>" "veiðimaður" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1778` | veljarakanningina → **veljarakanningini** | `("<veljarakanningina>" "veljarakanning" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1779` | veljarans → **veljaranum** | `("<veljarans>" "veljari" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1780` | veljararnar → **veljarunum** | `("<veljararnar>" "veljari" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1781` | venjaran → **venjaranum** | `("<venjaran>" "venjari" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1782` | verjan → **verjanum** | `("<verjan>" "verji" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1783` | verjumaðurin → **verjumanninum** | `("<verjumaðurin>" "verjumaður" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1784` | verjuna → **verjuni** | `("<verjuna>" "verja" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1785` | verkfals → **verkfalli** | `("<verkfals>" "verkfall" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1786` | verkfallið → **verkfallinum** | `("<verkfallið>" "verkfall" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1787` | verkfallið → **verkfallinum** | `("<verkfallið>" "verkfall" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1788` | verkini → **verkunum** | `("<verkini>" "verk" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1789` | verkini → **verkunum** | `("<verkini>" "verk" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1790` | vertsfólk → **vertsfólkum** | `("<vertsfólk>" "vertsfólk" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1791` | vertsfólk → **vertsfólkum** | `("<vertsfólk>" "vertsfólk" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1792` | veruleikan → **veruleikanum** | `("<veruleikan>" "veruleiki" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1793` | vestanveldini → **vestanveldunum** | `("<vestanveldini>" "vestanveldi" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1794` | vestanveldini → **vestanveldunum** | `("<vestanveldini>" "vestanveldi" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1795` | vestmenninga → **vestmenningum** | `("<vestmenninga>" "vestmenningur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1796` | vestmenninganna → **vestmenningunum** | `("<vestmenninganna>" "vestmenningur" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1797` | vestur → **vestri** | `("<vestur>" "vestur" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1798` | vestur → **vestri** | `("<vestur>" "vestur" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1799` | veðurlagsbroytingar → **veðurlagsbroytingum** | `("<veðurlagsbroytingar>" "veðurlagsbroyting" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1800` | veðurlagsbroytingar → **veðurlagsbroytingum** | `("<veðurlagsbroytingar>" "veðurlagsbroyting" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1801` | vikuskiftisins → **vikuskiftinum** | `("<vikuskiftisins>" "vikuskifti" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1802` | vinds → **vindi** | `("<vinds>" "vindur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1803` | vinfólka → **vinfólkum** | `("<vinfólka>" "vinfólk" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1804` | vinkona → **vinkonu** | `("<vinkona>" "vinkona" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1805` | vinna → **vinnu** | `("<vinna>" "vinna" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1806` | vinnufelaganna → **vinnufeløgunum** | `("<vinnufelaganna>" "vinnufelag" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1807` | vinnulívið → **vinnulívinum** | `("<vinnulívið>" "vinnulív" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1808` | vinnulívið → **vinnulívinum** | `("<vinnulívið>" "vinnulív" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1809` | vinnumálaráðharrans → **vinnumálaráðharranum** | `("<vinnumálaráðharrans>" "vinnumálaráðharri" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1810` | vinnunevndin → **vinnunevndini** | `("<vinnunevndin>" "vinnunevnd" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1811` | vinnuna → **vinnuni** | `("<vinnuna>" "vinna" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1812` | vinstravongsins → **vinstravonginum** | `("<vinstravongsins>" "vinstravongur" N Msc Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1813` | virkis → **virki** | `("<virkis>" "virki" N Neu Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1814` | virkið → **virkinum** | `("<virkið>" "virki" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1815` | virkið → **virkinum** | `("<virkið>" "virki" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1816` | virkja → **virkjum** | `("<virkja>" "virki" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1817` | virkini → **virkjunum** | `("<virkini>" "virki" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1818` | virkini → **virkjunum** | `("<virkini>" "virki" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1819` | virksemið → **virkseminum** | `("<virksemið>" "virksemi" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1820` | virksemið → **virkseminum** | `("<virksemið>" "virksemi" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1821` | visións → **visión** | `("<visións>" "visión" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1822` | vitatorn → **vitatorni** | `("<vitatorn>" "vitatorn" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1823` | vitatorn → **vitatorni** | `("<vitatorn>" "vitatorn" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1824` | viðhaldsfólk → **viðhaldsfólki** | `("<viðhaldsfólk>" "viðhaldsfólk" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1825` | viðhaldsfólk → **viðhaldsfólki** | `("<viðhaldsfólk>" "viðhaldsfólk" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1826` | viðhaldsfólkini → **viðhaldsfólkunum** | `("<viðhaldsfólkini>" "viðhaldsfólk" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1827` | viðhaldsfólkini → **viðhaldsfólkunum** | `("<viðhaldsfólkini>" "viðhaldsfólk" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1828` | viðinga → **viðingum** | `("<viðinga>" "viðing" N Fem Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1829` | viðskiftafólkanna → **viðskiftafólkunum** | `("<viðskiftafólkanna>" "viðskiftafólk" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1830` | viðurskifta → **viðurskiftum** | `("<viðurskifta>" "viðurskifti" N Neu Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1831` | viðurskiftanna → **viðurskiftunum** | `("<viðurskiftanna>" "viðurskifti" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1832` | vreiðis → **vreiði** | `("<vreiðis>" "vreiði" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1833` | vágamenninir → **vágamonnunum** | `("<vágamenninir>" "vágamaður" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1834` | vápnahvíldar → **vápnahvíld** | `("<vápnahvíldar>" "vápnahvíld" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1835` | vøggustovunnar → **vøggustovuni** | `("<vøggustovunnar>" "vøggustova" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1836` | ynskjanna → **ynskjunum** | `("<ynskjanna>" "ynski" N Neu Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1837` | yvirlækni → **yvirlækna** | `("<yvirlækni>" "yvirlækni" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1838` | yvirstættina → **yvirstættini** | `("<yvirstættina>" "yvirstætt" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1839` | áhoyraranna → **áhoyrarunum** | `("<áhoyraranna>" "áhoyrari" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1840` | áhugi → **áhuga** | `("<áhugi>" "áhugi" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1841` | áhugamál → **áhugamálum** | `("<áhugamál>" "áhugamál" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1842` | áhugamál → **áhugamálum** | `("<áhugamál>" "áhugamál" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1843` | ákæruvaldsins → **ákæruvaldinum** | `("<ákæruvaldsins>" "ákæruvald" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1844` | álendinga → **álendingum** | `("<álendinga>" "álendingur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1845` | álitisfólk → **álitisfólki** | `("<álitisfólk>" "álitisfólk" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1846` | álitisfólk → **álitisfólki** | `("<álitisfólk>" "álitisfólk" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1847` | álopsins → **álopinum** | `("<álopsins>" "álop" N Neu Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1848` | álíkningina → **álíkningini** | `("<álíkningina>" "álíkning" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1849` | ánaranna → **ánarunum** | `("<ánaranna>" "ánari" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1850` | árgang → **árgangi** | `("<árgang>" "árgangur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1851` | ársbyrjanar → **ársbyrjan** | `("<ársbyrjanar>" "ársbyrjan" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1852` | ársskiftið → **ársskiftinum** | `("<ársskiftið>" "ársskifti" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1853` | ársskiftið → **ársskiftinum** | `("<ársskiftið>" "ársskifti" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1854` | ásetingar → **ásetingum** | `("<ásetingar>" "áseting" N Fem Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1855` | ásetingar → **ásetingum** | `("<ásetingar>" "áseting" N Fem Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1856` | ásetinganna → **ásetingunum** | `("<ásetinganna>" "áseting" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1857` | ásjónar → **ásjón** | `("<ásjónar>" "ásjón" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1858` | áskoðaranna → **áskoðarunum** | `("<áskoðaranna>" "áskoðari" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1859` | átrúnaðir → **átrúnaðum** | `("<átrúnaðir>" "átrúnaður" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1860` | átrúnaðir → **átrúnaðum** | `("<átrúnaðir>" "átrúnaður" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1861` | ætlanarinnar → **ætlanini** | `("<ætlanarinnar>" "ætlan" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1862` | íbúgvarnar → **íbúgvunum** | `("<íbúgvarnar>" "íbúgvi" N Msc Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1863` | ídnaðarlondini → **ídnaðarlondunum** | `("<ídnaðarlondini>" "ídnaðarland" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1864` | ídnaðarlondini → **ídnaðarlondunum** | `("<ídnaðarlondini>" "ídnaðarland" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1865` | ídnaðarskipini → **ídnaðarskipunum** | `("<ídnaðarskipini>" "ídnaðarskip" N Neu Pl Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1866` | ídnaðarskipini → **ídnaðarskipunum** | `("<ídnaðarskipini>" "ídnaðarskip" N Neu Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1867` | íleggjarar → **íleggjarum** | `("<íleggjarar>" "íleggjari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1868` | íleggjarar → **íleggjarum** | `("<íleggjarar>" "íleggjari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1869` | íslendinga → **íslendingum** | `("<íslendinga>" "íslendingur" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1870` | ítróttur → **ítrótti** | `("<ítróttur>" "ítróttur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1871` | íverksetarar → **íverksetarum** | `("<íverksetarar>" "íverksetari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1872` | íverksetarar → **íverksetarum** | `("<íverksetarar>" "íverksetari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1873` | ófriðurin → **ófriðinum** | `("<ófriðurin>" "ófriður" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1874` | óhappið → **óhappinum** | `("<óhappið>" "óhapp" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1875` | óhappið → **óhappinum** | `("<óhappið>" "óhapp" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1876` | ólavsøka → **ólavsøku** | `("<ólavsøka>" "ólavsøka" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1877` | ómaksgjøld → **ómaksgjøldum** | `("<ómaksgjøld>" "ómaksgjald" N Neu Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1878` | ómaksgjøld → **ómaksgjøldum** | `("<ómaksgjøld>" "ómaksgjald" N Neu Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1879` | øldina → **øldini** | `("<øldina>" "øld" N Fem Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1880` | útbúgvingar → **útbúgving** | `("<útbúgvingar>" "útbúgving" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1881` | útflytarar → **útflytarum** | `("<útflytarar>" "útflytari" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1882` | útflytarar → **útflytarum** | `("<útflytarar>" "útflytari" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1883` | útgevaran → **útgevaranum** | `("<útgevaran>" "útgevari" N Msc Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1884` | útgrevstrar → **útgrevstri** | `("<útgrevstrar>" "útgrevstur" N Msc Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1885` | útgáttar → **útgátt** | `("<útgáttar>" "útgátt" N Fem Sg Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1886` | útgávunnar → **útgávuni** | `("<útgávunnar>" "útgáva" N Fem Sg Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1887` | úthurðin → **úthurðini** | `("<úthurðin>" "úthurð" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1888` | útidysturin → **útidystinum** | `("<útidysturin>" "útidystur" N Msc Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1889` | útlendingar → **útlendingum** | `("<útlendingar>" "útlendingur" N Msc Pl Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1890` | útlendingar → **útlendingum** | `("<útlendingar>" "útlendingur" N Msc Pl Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1891` | útlendingarnir → **útlendingunum** | `("<útlendingarnir>" "útlendingur" N Msc Pl Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1892` | útreiðslanna → **útreiðslunum** | `("<útreiðslanna>" "útreiðsla" N Fem Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1893` | útróðrarbátanna → **útróðrarbátunum** | `("<útróðrarbátanna>" "útróðrarbátur" N Msc Pl Gen Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1894` | útróðrarmanna → **útróðrarmonnum** | `("<útróðrarmanna>" "útróðrarmaður" N Msc Pl Gen Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1895` | útvarpið → **útvarpinum** | `("<útvarpið>" "útvarp" N Neu Sg Acc Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1896` | útvarpið → **útvarpinum** | `("<útvarpið>" "útvarp" N Neu Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1897` | útvarpsstøðin → **útvarpsstøðini** | `("<útvarpsstøðin>" "útvarpsstøð" N Fem Sg Nom Def) IF (0C N) (NOT 0 Prop) (NOT 0 (N Dat)) (-1 ("frá" Pr) OR ("hjá" Pr))` |
| `local-dala-preposition_case-1898` | arbeiði → **arbeiðis** | `("<arbeiði>" "arbeiði" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1899` | arbeiði → **arbeiðis** | `("<arbeiði>" "arbeiði" N Neu Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1900` | arbeiði → **arbeiðis** | `("<arbeiði>" "arbeiði" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1901` | bein → **beins** | `("<bein>" "bein" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1902` | bein → **beins** | `("<bein>" "bein" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1903` | borgarstjóri → **borgarstjóra** | `("<borgarstjóri>" "borgarstjóri" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1904` | botnur → **botns** | `("<botnur>" "botnur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1905` | brot → **brots** | `("<brot>" "brot" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1906` | brot → **brots** | `("<brot>" "brot" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1907` | deyði → **deyða** | `("<deyði>" "deyði" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1908` | deyðadag → **deyðadags** | `("<deyðadag>" "deyðadagur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1909` | dømi → **dømis** | `("<dømi>" "dømi" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1910` | dømi → **dømis** | `("<dømi>" "dømi" N Neu Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1911` | dømi → **dømis** | `("<dømi>" "dømi" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1912` | felagi → **felags** | `("<felagi>" "felag" N Neu Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1913` | fostur → **fosturs** | `("<fostur>" "fostur" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1914` | fostur → **fosturs** | `("<fostur>" "fostur" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1915` | fundi → **fundar** | `("<fundi>" "fundur" N Msc Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1916` | fánýti → **fánýtis** | `("<fánýti>" "fánýti" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1917` | fánýti → **fánýtis** | `("<fánýti>" "fánýti" N Neu Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1918` | fánýti → **fánýtis** | `("<fánýti>" "fánýti" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1919` | gagni → **gagns** | `("<gagni>" "gagn" N Neu Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1920` | grund → **grundar** | `("<grund>" "grund" N Fem Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1921` | grund → **grundar** | `("<grund>" "grund" N Fem Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1922` | grund → **grundar** | `("<grund>" "grund" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1923` | heiðri → **heiðurs** | `("<heiðri>" "heiður" N Msc Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1924` | heiðursborgari → **heiðursborgara** | `("<heiðursborgari>" "heiðursborgari" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1925` | himli → **himmals** | `("<himli>" "himmal" N Msc Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1926` | hindur → **hindurs** | `("<hindur>" "hindur" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1927` | hindur → **hindurs** | `("<hindur>" "hindur" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1928` | hjálp → **hjálpar** | `("<hjálp>" "hjálp" N Fem Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1929` | hjálp → **hjálpar** | `("<hjálp>" "hjálp" N Fem Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1930` | hjálp → **hjálpar** | `("<hjálp>" "hjálp" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1931` | hálsur → **háls** | `("<hálsur>" "hálsur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1932` | hædd → **hæddar** | `("<hædd>" "hædd" N Fem Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1933` | hædd → **hæddar** | `("<hædd>" "hædd" N Fem Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1934` | hædd → **hæddar** | `("<hædd>" "hædd" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1935` | kurv → **kurvar** | `("<kurv>" "kurv" N Fem Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1936` | kurv → **kurvar** | `("<kurv>" "kurv" N Fem Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1937` | kurv → **kurvar** | `("<kurv>" "kurv" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1938` | landi → **lands** | `("<landi>" "land" N Neu Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1939` | leikari → **leikara** | `("<leikari>" "leikari" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1940` | liðskipari → **liðskipara** | `("<liðskipari>" "liðskipari" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1941` | lækni → **lækna** | `("<lækni>" "lækni" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1942` | lærari → **lærara** | `("<lærari>" "lærari" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1943` | merki → **merkis** | `("<merki>" "merki" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1944` | merki → **merkis** | `("<merki>" "merki" N Neu Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1945` | merki → **merkis** | `("<merki>" "merki" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1946` | minni → **minnis** | `("<minni>" "minni" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1947` | minni → **minnis** | `("<minni>" "minni" N Neu Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1948` | minni → **minnis** | `("<minni>" "minni" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1949` | myrkur → **myrkurs** | `("<myrkur>" "myrkur" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1950` | myrkur → **myrkurs** | `("<myrkur>" "myrkur" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1951` | málari → **málara** | `("<málari>" "málari" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1952` | prýði → **prýðis** | `("<prýði>" "prýði" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1953` | prýði → **prýðis** | `("<prýði>" "prýði" N Neu Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1954` | prýði → **prýðis** | `("<prýði>" "prýði" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1955` | riddari → **riddara** | `("<riddari>" "riddari" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1956` | ráðgevi → **ráðgeva** | `("<ráðgevi>" "ráðgevi" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1957` | sjónd → **sjóndar** | `("<sjónd>" "sjónd" N Fem Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1958` | sjónd → **sjóndar** | `("<sjónd>" "sjónd" N Fem Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1959` | sjónd → **sjóndar** | `("<sjónd>" "sjónd" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1960` | sjógv → **sjós** | `("<sjógv>" "sjógvur" N Msc Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1961` | skaði → **skaða** | `("<skaði>" "skaði" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1962` | skip → **skips** | `("<skip>" "skip" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1963` | skip → **skips** | `("<skip>" "skip" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1964` | skómakari → **skómakara** | `("<skómakari>" "skómakari" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1965` | snapsur → **snaps** | `("<snapsur>" "snapsur" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1966` | stødd → **støddar** | `("<stødd>" "stødd" N Fem Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1967` | stødd → **støddar** | `("<stødd>" "stødd" N Fem Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1968` | stødd → **støddar** | `("<stødd>" "stødd" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1969` | tak → **taks** | `("<tak>" "tak" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1970` | tak → **taks** | `("<tak>" "tak" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1971` | teiti → **teitis** | `("<teiti>" "teiti" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1972` | teiti → **teitis** | `("<teiti>" "teiti" N Neu Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1973` | teiti → **teitis** | `("<teiti>" "teiti" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1974` | tingi → **tings** | `("<tingi>" "ting" N Neu Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1975` | ummæli → **ummælis** | `("<ummæli>" "ummæli" N Neu Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1976` | ummæli → **ummælis** | `("<ummæli>" "ummæli" N Neu Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1977` | ummæli → **ummælis** | `("<ummæli>" "ummæli" N Neu Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1978` | veruleiki → **veruleika** | `("<veruleiki>" "veruleiki" N Msc Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1979` | viðgerð → **viðgerðar** | `("<viðgerð>" "viðgerð" N Fem Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1980` | viðgerð → **viðgerðar** | `("<viðgerð>" "viðgerð" N Fem Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1981` | viðgerð → **viðgerðar** | `("<viðgerð>" "viðgerð" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1982` | vídd → **víddar** | `("<vídd>" "vídd" N Fem Sg Acc Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1983` | vídd → **víddar** | `("<vídd>" "vídd" N Fem Sg Dat Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |
| `local-dala-preposition_case-1984` | vídd → **víddar** | `("<vídd>" "vídd" N Fem Sg Nom Indef) IF (0C N) (NOT 0 Prop) (NOT 0 (N Gen)) (-1 ("til" Pr))` |

## Rollout constructions in fo-full-v5

The [29 constructions with examples and suggested repairs](rollout-constructions-v5.tsv)
extend v4. Each entry has a named span for the correction. The four English
connector rules also require Faroese context in the paragraph.

## Contextual spelling in fo-full-v6

The [263 new spelling rules](../../../logs/analysis/faroese-grpo-pilot-v1/divvun-inclusion-v6/spelling-pairs.json)
list the exact faulty form, correction and accepted adjacent words. Each
requires the corresponding suggestion from the native checker.
