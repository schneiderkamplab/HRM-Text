---
type: Reference
title: Danish and English changes from DFM11 through DFM15
description: Additions, repairs, exclusions and sampling changes with non-DA/EN translation excluded.
tags: [dfm11, dfm12, dfm13, dfm14, dfm15, danish, english]
status: draft
last_updated: 2026-11-24
confidence: high
---
# DFM11 baseline to DFM15: Danish and English

User scope: monolingual Danish/English plus DA↔EN translation only. Exclude
EN↔XYZ and DA↔XYZ for all other XYZ. A multilingual source can contribute an
explicitly identified Danish/English slice; its full package is never counted
as Danish/English. Treat DFM11 as the baseline, not itself a new addition.

This is a source/change inventory, not a reconstructed row-exact net delta.
Counts below distinguish sampled training targets, prepared task views and
registered package rows. They must not be summed as unique conversations.

## DFM12 additions

The selected-epoch composition in
`docs/reports/dfm12_training_composition.json` identifies these monolingual
DFM12 additions, aggregating its `source_rows` by source with `component ==
dfm12_additions` and language/source-language scope contained in DA/EN:

| Source | Language | Selected training rows/targets |
| --- | --- | ---: |
| dfm12-dala-en | EN | 1,402,300 |
| dfm12-scandi-included-da | DA | 152,168 |
| dfm12-smoltalk2-chat-en | EN | 101,071 |
| dfm12-trustllm-da | DA | 835 |
| dfm12-trustllm-en | EN | 877 |

DaLA provides acceptability and grammatical correction. SmolTalk2 at this
boundary is everyday/system chat, not the later tool-trace increment. Scandi
is the Danish-only accepted package; its source was translated into Danish,
but it is not a bilingual EN↔third-language translation task. TrustLLM consists
of generated/audited responses to the native prompts. See
[status](dfm12-status.md) and [European source scope](dfm12-european-expansion.md).

No new DA↔EN pair package was identified in this scoped DFM12 composition or
by DA/EN pair names in DFM13/14 registries. This is not a claim that inherited
DA↔EN translation is absent. DFM14's aggregate `en-translation` package is not
an English-only source and is excluded from this inventory.

## DFM13 additions

- DaLA v2 EN: 845,781 acceptability + 845,781 correction task rows.
- DaLA v2 DA: 1,333,702 acceptability + 1,333,702 correction task rows.
  These are incremental accepted task views, not independent sentence counts
  or blanket replacements. Prior clean controls/pairs are excluded. Evidence:
  `data/dfm13/dala-v2-compact-finalized-20261004-v1/groups/en-baseline/integration.json`
  and `data/dfm13/dala-remaining21-finalized-20261004-v1/groups/da-baseline/integration.json`.
  Some historical paths point to the retired mimir machine; these receipts
  establish the historical build, not current availability of every backing array.
- `EleutherAI/hendrycks_math`: 7,496 original worked solutions, repeat 5.
  This supplements inherited short-answer/RLVR MATH supervision; it does not
  replace that source. Full worked solution and canonical final box retained.
- `jjzha/skillspan`: 3,713 English skills/knowledge extraction rows.
- `jjzha/green`: 7,612 English job-entity extraction rows.
- `jjzha/kompetencer`: 740 Danish skills/knowledge extraction rows.
- Danish AI Arenaen preferred-answer SFT: 2,328 audited registered rows;
  earlier pre-audit publication counts are superseded for this accounting.

Evidence: `config/dfm13_sources.json`, [MATH and source decisions](dfm13-plan.md),
[jjzha conversion](dfm13-jjzha-native-additions.md),
[DaLA inheritance/deduplication](dfm13-inherited-base-readiness.md).

Other preference/edit sources include HelpSteer3 edit/preference, Arena
140K/100K/55K and Expert5K; CroCo contributes translated instruction data.
Only verified EN/DA rows belong in the requested slice. Do not count their
full registered packages as English: Arena retains all languages and its
55K source lacks row-level language labels. CroCo's tool-bearing rows were
held rather than silently flattened into prose; prohibited FLAN/Tasksource
translations were excluded. No exact EN/DA subtotal is established here.

## DFM14 additions

The English-only instruction packages in `config/dfm14_sources.json` contain
1,077,985 repeat-1 and 131,332 repeat-2 registered rows. The documented inputs
include Smol Magpie Ultra; Smol constraints, rewriting and summarization;
SmolTalk2 multi-turn reasoning/instruction following and native tool traces;
OpenCoder educational/package code; UltraChat train SFT; Nemotron Science
instruction/tool traces; and Swallow English math QA. Individual preparation
candidate counts are not accepted per-source counts. See
[English/enrichment preparation](dfm14-additions-audit-expansion.md).

English synthetic registered rows:

| Family | Rows |
| --- | ---: |
| Commonsense | 99,967 |
| Evidence | 24,746 |
| Explanatory QA | 72,122 |
| Science | 99,305 |
| Textbook-grounded tasks | 142,628 |
| Total | 438,768 |

This is registered package accounting before later sampled length/overlap
selection, not net unique growth over DFM11. The distinct synthetic-math pilot
produced zero accepted rows and must not be counted as delivered. Exact inherited
prompt/response duplicates were filtered during assembly; the published global
removal count spans languages and is not an EN/DA-only count. See
[release and exclusions](dfm14-cpu-release.md).

Danish ADL extraction repair was documented as a replacement *candidate* in
[the potential-additions scan](dfm14-potential-additions.md); this review found
no evidence sufficient to call it an executed DFM14 replacement.

## DFM15 replacements, removals and additions

DFM15 replaces the rendering of five inherited English reasoning/agent sources:
`allenai/big-reasoning-traces`, `allenai/open_math_2_50k_r1-original`,
`allenai/verifiable-reasoning-filtered-gpt-41`,
`allenai/verifiable-reasoning-filtered-o4-mini`, and
`nvidia/Nemotron-Terminal-Corpus`.

Repairs move well-formed thought/final-answer content into native Gemma channels,
repair unambiguous boundaries, strip previous assistant thoughts from history,
and recover terminal action JSON incorrectly embedded in thought text when the
complete expected schema parses. Unrecoverable thoughts with an intact answer
become direct-answer examples; missing/overlength complete answers are quarantined.
This is formatting/structural repair, not a new semantic correctness certification.

`data/dfm15/native-reasoning-v2/repairs.json`, excluding Norwegian parts, records
2,919,889 retained thinking targets, 70,677 quarantined source targets,
266,831 length-driven reasoning strips and 223 other reasoning strips across
those five source groups. These are prepared source-array counts, not net sampled
per-epoch removals. Existing canonical Nemotron Agentic tool-call examples were
not the target of this scoped repair.

New EN/DA additions: 3,799 English synthetic GSM-Symbolic rows and 615 Danish
linguistic-quality correction pairs. GSM-Symbolic omits its 191 GSM8k-derived
original rows, removes 21 internal duplicates, and preserves native thought plus
boxed final answers. Source provenance: [DFM15 plan](dfm15-plan.md) and
[native-thinking inventory](../../docs/reports/native-thinking-inventory-20261028.md).

## Weight changes and things not to count as new

Dedicated Mimir identity releases were replaced and reweighted; selected DFM12
no-identity and XXL-wide routes give them repeat 0, while a documented DFM13 XL
policy selects identity21 at repeat 10. Do not turn this profile-dependent policy
into a universal inclusion/removal claim. MATH worked solutions use repeat 5;
DFM14's selected Smol instruction sources use repeat 2, other cited additions 1.

Already DFM11: repaired Glaive call IDs, ToolACE parallel-result pairing,
Nemotron Agentic validation/repair, canonicalized synthetic native tool calls,
and Mathagentic tool families. See [DFM11 tool receipts](dfm11-mathagentic-exports.md).
Repaired OpenHermes EN/DA and model-charter supervision are also inherited,
not new DFM12–15 additions. Raw OpenHermes remains excluded. RepoChat,
SearchArena and Mimir Search were excluded candidates, not confirmed removals
from a DFM11 source that had been admitted. DFM16 OpenScienceReasoning-2 and
AgentTraj-L are beyond this version boundary.
