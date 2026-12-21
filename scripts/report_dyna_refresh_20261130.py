"""Reconcile frozen Dyna inventory and bounded samples into review artifacts."""
import json,re,hashlib
from pathlib import Path
from collections import Counter
ROOT=Path('docs/reports/dyna-source-scan-20261130')
DA_NEW={'civil-comments-da','da-human-instruct','eac-translation-da','euromultisynth-da','icl-schema-format-da','lcc-sentiment-da','live-linguist-da','massive-da','ovos-intents-da','ovos-yes-no-da'}
TEST_ONLY={'flores200-translation','ntrex-translation','belebele-qa','multilingual-gsm-symbolic','foblimp-correction'}
SPLIT_FILTER={'farpahc-parsing','greynir-parsing','iceec-correction','icelandic-arc-challenge','massive','multi-zebra-logic','sib200-topic'}
NOTES={
 'koolbardi-da':'All 32 inherited shard hashes match the manifest pinned by the new converter; all 535,930 inherited rows counted and ten full repackaged sample conversations match. Exclude this composite copy; keep existing direct DFM11 route. See koolbardi-overlap-verification.json.',
 'nynorsk-dpo':'414 expert-preferred translations packaged as SFT; inspect original chosen/rejected provenance; do not infer a DPO pair from the SFT table.',
 'muri-it-wikipedia':'Source-excerpt answers: Norwegian sample retains raw infobox markup; Icelandic sample has malformed instruction language. Clean/render and audit before adding.',
 'gatitos-translation':'Lexical translation candidate. Prompt requests all released alternatives in source order although the alternatives are not supplied; review instruction contract.',
 'fone-ner':'Published train-named file underlies ten-fold evaluation. Check EuroEval/evaluation overlap at document level before admission.',
 'icelandic-winogrande':'Upstream train-named translation of benchmark material; check original English qID/family against held-out evaluation.',
 'openeurollm-model-identity':'179 rows teach another model/project identity. Consider only after explicit model-identity policy/adaptation.',
 'ipa-pronunciation':'60,646 lexical pronunciation pairs; English request text appears in the Icelandic-labeled component. Control weight and verify pronunciation format.',
 'hass-intent-templates':'Grammar templates and expansions, not natural utterances; treat as structured parsing/classification.',
 'da-human-instruct':'Card includes ComparIA and WildChat lineage; sampled first request is English. Check existing WildChat source policy, overlap and actual language.',
 'ovos-intents-da':'291,481 template-heavy intent rows; grouped template split/dedup and sampling weight needed.',
 'civil-comments-da':'Toxicity-score supervision; retained as a candidate under the full-DFM15 baseline decision, not excluded by helpful policy.',
 'live-linguist-da':'Easy-to-read Danish transcript rewriting; preserve system/user distinction; inspect factual and numeric preservation.',
 'icl-schema-format-da':'Format/schema following candidate; verify requested structures and exact instruction compliance.',
}
def main():
 assert (ROOT/'sample-summary.json').exists(),'sampling not complete'
 inv=json.loads((ROOT/'inventory.json').read_text());samples=[json.loads(p.read_text()) for p in sorted((ROOT/'samples').glob('*.json'))];by={(x['repo'],x['file']):x for x in samples};jobs=json.loads((ROOT/'sample-jobs.json').read_text());assert len(samples)==len(jobs)==len(by)
 prior={x['repo']:x for x in json.loads(Path('docs/reports/dyna-source-scan-20261027/inventory.json').read_text())}
 names=sorted({x['name'] for x in json.loads(Path('data/dfm15-daen/v1/sources.json').read_text())['entries']})
 norm=lambda x:re.sub('[^a-z0-9]','',x.lower())
 normalized=[norm(n) for n in names]
 repo_records=[];components=[];new_sft=[]
 for r in inv:
  rs=[x for x in samples if x['repo']==r['repo']]
  payload=lambda f:f.endswith('.parquet') and 'metadata' not in f
  record=dict(repo=r['repo'],revision=r.get('revision'),new_repository_since_oct27=r['repo'] not in prior,added_parquet_payloads=[p for p in r.get('added',[]) if payload(p)],changed_parquet_payloads=[p for p in r.get('changed',[]) if payload(p)],metadata_only_change=bool(r.get('changed')) and not any(payload(p) for p in r['changed']) and not any(payload(p) for p in r.get('added',[])),sampled_components=sum(x['status']=='sampled' for x in rs),sampled_rows=sum(len(x.get('samples',[])) for x in rs),sample_limitations=[dict(component=x['component'],status=x['status'],error=x.get('error_type')) for x in rs if x['status']!='sampled'],no_payload_sample_reason=None if rs else 'No Parquet sampling job; unchanged exports/staging assessed from pinned inventory/cards, not fresh row audit.',admitted=False)
  repo_records.append(record)
  for x in rs:
   comp=x['component'];folder=ROOT/r['repo'].replace('/','__')/'source_cards/data'/comp;cards=sorted(folder.glob('*.md'));card='\n'.join(p.read_text() for p in cards)
   upstream=sorted(set(re.findall(r'https://huggingface.co/datasets/([\w.-]+/[\w.-]+)',card)))
   hits={u:[n for n,nn in zip(names,normalized) if norm(u.split('/')[-1]) in nn] for u in upstream if len(norm(u.split('/')[-1]))>=8};hits={u:v for u,v in hits.items() if v}
   novelty='added_since_oct27' if x['file'] in r['added'] else ('changed_since_oct27' if x['file'] in r['changed'] else 'unchanged_since_oct27')
   d=dict(repo=r['repo'],revision=r['revision'],component=comp,file=x['file'],file_rows=x.get('rows'),novelty=novelty,sample_status=x['status'],sampled_rows=len(x.get('samples',[])),columns=x.get('columns',[]),upstream_repos=upstream,inherited_name_matches={u:v[:5] for u,v in hits.items()},inherited_match_scope='name/declared lineage only; not full row-level deduplication',admitted=False)
   sft='dyna-instruct' in r['repo']
   if sft and novelty=='added_since_oct27':
    if r['repo'].endswith('danish-dyna-instruct') and comp=='koolbardi-da':action='exclude_repackaged_duplicate_keep_inherited_direct_route'
    elif r['repo'].endswith('danish-dyna-instruct') and comp not in DA_NEW:action='existing_lineage_compare_before_readding'
    elif comp in TEST_ONLY:action='hold_evaluation_material'
    elif comp in SPLIT_FILTER:action='train_split_only_candidate'
    elif comp in {'fone-ner','icelandic-winogrande'}:action='evaluation_overlap_check'
    elif comp=='openeurollm-model-identity':action='model_identity_policy_review'
    elif comp=='muri-it-wikipedia':action='clean_and_audit_source_excerpt_answers'
    else:action='sft_candidate_dedup_and_audit'
    d.update(recommendation=action,note=NOTES.get(comp,'Verify native conversion, full-conversation quality and inherited overlap; sample review is not admission.'))
    if comp in SPLIT_FILTER:d['note']='Upstream train/dev/test material is combined. Filter by original split/IDs; do not rely on outer train label. '+d['note']
    if comp in TEST_ONLY:d['note']='Source card explicitly identifies evaluation-origin material. '+d['note']
    new_sft.append(d)
   elif 'text' in x.get('columns',[]):
    d.update(recommendation='document_transform_candidate_after_lineage_and_quality_checks',note='Preserve document IDs, source terms and splits. Strip attribution/front matter from training windows without losing provenance; select coherent complete sentences/paragraphs. Never use evaluation-derived text as a workaround via transformations.')
    if comp in {'gsm8k','aya_original'} and r['repo'].endswith('english-dynaword'):d.update(recommendation='split_filter_and_existing_sft_overlap',note='Samples explicitly contain original test-file URLs mixed with training material; recover original split before any conversion.')
    if r['repo'].endswith('polish-dynaword-pretraining-mix'):d['note']='Derived from Polish DynaWord: use as an alternative document selection, not an additive independent corpus; stage maps repeat the same documents.'
   else:d.update(recommendation='schema_specific_review_not_generic_prose',note='Metadata, annotations, maps, structured chat or non-text schema; no automatic span-filling conversion.')
   components.append(d)
 for filename,rows in [('repositories.jsonl',repo_records),('components.jsonl',components),('new-sft-candidates.jsonl',new_sft)]:
  (ROOT/filename).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in sorted(rows,key=lambda x:(x['repo'],x.get('component','')))))
 totals=Counter()
 for x in new_sft:totals[x['repo']]+=x['file_rows'] or 0
 counts=Counter(x['repo'] for x in new_sft)
 stats=dict(repositories=len(inv),sample_jobs=len(jobs),sampled_components=sum(x['status']=='sampled' for x in samples),sampled_rows=sum(len(x.get('samples',[])) for x in samples),sample_status=dict(Counter(x['status'] for x in samples)),new_sft_component_count=len(new_sft),new_sft_packaged_rows=dict(totals),new_sft_component_counts=dict(counts),danish_novelty_candidate_rows=sum(x['file_rows'] for x in new_sft if x['repo'].endswith('danish-dyna-instruct') and x['component'] in DA_NEW),method='Pinned Parquet metadata plus at most ten first/middle/last row-group examples per component; previews clipped at 20k characters/string and 40 list items. Not random population sampling, not a complete manual or model audit.',source_cards=len(json.loads((ROOT/'source-card-receipts.json').read_text())),admitted_rows=0)
 (ROOT/'summary.json').write_text(json.dumps(stats,indent=2)+'\n')
 tables='| Collection | Newly packaged components | Packaged rows before any filtering |\n| --- | ---: | ---: |\n'
 for repo in sorted(totals):tables+=f'| [{repo.split("/")[-1]}](https://huggingface.co/datasets/{repo}) | {counts[repo]} | {totals[repo]:,} |\n'
 da='| Danish novelty candidate | Packaged rows |\n| --- | ---: |\n'
 for x in sorted(new_sft,key=lambda x:x['component']):
  if x['repo'].endswith('danish-dyna-instruct') and x['component'] in DA_NEW:da+=f"| {x['component']} | {x['file_rows']:,} |\n"
 report=f'''# DFM16 Dyna refresh review — 2026-11-30

## Scope and evidence

Scanned all {len(inv)} discoverable DynaWord/DynaInstruct repositories from four
Hub name searches plus the October 27 inventory; pinned commits and file identities
are in `inventory.json`. This includes unchanged sources and prepared export mirrors.
A broad `dyna` search cross-check returned 1,195 repositories; normalized family
matching found the same 43 across all owners/languages, with no extra repositories.
Compared against October 27, and checked source cards and the full DFM15 source-name
inventory for inherited lineage. No private/undiscoverable-repository completeness
claim is made. No dataset, sampling policy, tokenizer or training run was changed.
Full DFM15 remains the DFM16 baseline: helpful exclusions do not carry forward.

Saved {stats['source_cards']} component source cards. Completed {stats['sample_jobs']}
component Parquet inspections: {stats['sampled_components']} yielded samples, totaling
{stats['sampled_rows']} rows. Exact limitations are in `sample-summary.json`: five oversized-row-group skips
and three gated payloads (Laya ctx1024/ctx16k and Danish extractions).
At most ten rows per component, from first/middle/last row groups. These are bounded
schema/quality previews, not a representative statistical or complete manual audit.
Long strings/lists are clipped in saved previews; large row groups above 160 MiB
compressed are skipped. Cards/inventory cover unchanged JSONL-only exports; those
are not claimed freshly row-audited. Counts below are conversations/records from
Parquet metadata, not supervised targets or Mimir token counts.

## New SFT packaging

{tables}
The Danish repository is newly packaged, not 4.49M net-new training conversations.
Twenty-one of its 31 components have recognizable inherited DFM/source lineages,
including DFM11 Koolbardi (535,930 rows), parliamentary correction (2,485,847),
DFM10 lexical/NER/medical/historical tasks, Danish QA and statistics routes, and the
four existing DynaWord transformations. Some inherited routes are repaired versions;
do not replace them with upstream originals automatically. Name/lineage matching is
not a full exact content deduplication proof.

Koolbardi was additionally verified directly: all 32 local inherited shard SHA256s
match the source manifest pinned by the new converter; 535,930 inherited rows were
counted, and ten complete sampled repackaged conversations match exactly. Its
DynaInstruct copy is explicitly excluded from proposed additions. See
`koolbardi-overlap-verification.json`. The full new 4GB Parquet was not exhaustively
compared; exclusion of the whole duplicate lineage avoids relying on sample-only
admission. The existing direct DFM11 route stays.

The following ten Danish components are useful novelty candidates, totaling
**545,412 packaged rows** before inherited-content deduplication, split checks,
quality assessment and context admission:

{da}
Prioritize EuroMultiSynth, schema/format following, easy-language rewriting,
MASSIVE train and useful intent supervision. OVOS intents are template-heavy and
should not dominate by volume. Civil Comments is toxicity-score supervision and
is not rejected by the user's full-baseline decision. `da-human-instruct` has
ComparIA/WildChat provenance and an English sampled request despite Danish labels;
retain the prior separate WildChat policy until this subset's lineage is reconciled.

Icelandic candidates include EuroMultiSynth (102,362), IceEC correction (63,505
combined train/test; 58,239 declared train), IPA pronunciation (60,646), text
normalization (4,416), intent/schema tasks, and translation/glossary data. Pronunciation
samples use English instructions; language labels do not imply every turn is Icelandic.
MASSIVE and Greynir combine splits and require original train-only selection.
Home Assistant examples classify grammar templates, not natural spoken commands.

Norwegian adds MURI Wikipedia (6,863) and preferred Bokmål–Nynorsk translations
(414). MURI samples retain raw infobox markup and should be cleaned/audited before
use; the Nynorsk component is already preferred-response SFT, not a complete DPO
pair table. Faroese adds MURI, parsing, lexical translation and evaluation-derived
components. MURI instructions/answers need language and fidelity review; Icelandic
sampled wording is visibly malformed. Gatitos prompts ask for all alternative
translations in source order without supplying them; review that output contract.

## Evaluation material: do not bulk-import outer train splits

Component cards explicitly document evaluation data inside the published train
configuration:

- Faroese/Icelandic FLORES-200 dev/devtest and NTREX WMT19 test material.
- Icelandic Belebele: 900 test examples; multilingual GSM-Symbolic: **2,100 test
  examples**, including synthetic variants of the same 100 original problems.
- Faroese FoBLiMP: benchmark-derived correction pairs; FoNE's train-named file
  underlies cross-validated evaluation.
- Both SIB-200 components mix train/dev/test on FLORES sentences. Train-only labels
  alone do not establish independence from FLORES evaluation.
- Faroese FarPaHC and Icelandic Greynir, IceEC, ARC-Challenge, MASSIVE and both
  MultiZebra components combine original splits; preserve IDs and filter explicitly.
- Icelandic WinoGrande's train-named localized release still needs original English
  question-family overlap checks.

The machine-readable `new-sft-candidates.jsonl` lists every one of the 65 newly
packaged components with a separate recommended disposition. These are review
recommendations, not removal/admission actions. OpenEuroLLM model-identity examples
(179) also require a deliberate identity decision before reuse for Mimir.

## Convertible pre-training data

New English DynaWord has **75 components**, German **53**. These are major new
source inventories, not independent net-new content counts: many original corpora
already exist elsewhere in DFM. Prefer complete prose windows for span filling,
denoising, prefix continuation and paragraph reordering; only genuine multi-paragraph
windows support the last task. Keep source/document IDs and related variants together.
Do not crop answers or invent missing source meaning. Generated QA/summaries would
be a separate verified-answer workflow, not deterministic reconstruction.

Promising English areas include textbooks/educational prose (LibreTexts, Wikibooks,
Computer Networks, selected OER), coherent encyclopedic material, and parliamentary
or administrative prose. The raw collection also flattens SFT/benchmark sources:
GSM8K samples contain **both train and test URLs**, and Aya samples explicitly contain
test-file URLs. Dolly, MultiWOZ and similar sources should retain/recover their native
chat lineage where useful, rather than be counted again as novel raw prose.

German candidates include modern parliamentary/legal prose and suitable encyclopedic
or instructional text. Inspect PDF/table/front-matter windows before selection.
A sampled `germanpd` opening is heavily OCR-corrupted, and English British Library
samples include essentially page labels/front matter. Open Logic samples contain
unresolved TeX-style fragments. Metadata or source reputation alone cannot certify
usable text; these observations concern sampled excerpts, not whole-source rejection.

Polish has a new pretraining mix derived from existing Polish DynaWord: use it as
an alternative selection, not an additive independent corpus. Its A–D stage maps
are repeated sequence references, not four new datasets. The current Polish source
also changed parliamentary and Sejm payloads. The changelog reports withdrawal of
286,135 parliamentary documents concerning named-person cases and retention of 11
extra speeches after deduplication changed. Treat this as replacement/removal lineage,
not a new-content-only delta; do not automatically revive withdrawn snapshots.

Danish and Norwegian changes since October 27 are metadata-only in the compared
payloads. Previously discovered but not yet broadly converted material remains:
Danish historical/CELLAR/ComparIA, Norwegian NVA and lexical/news/legal sources,
and Swedish government reports and other sources from the October expansion.
Swedish had no new payload changes since October 27; its many newspaper decades,
forums, OCR archives and already packaged sources should not be counted as new
simply because sampled again. Faroese, Icelandic and Dutch raw collections likewise
have no new payload delta in this comparison; use existing prepared lineages first.
Only Danish raw continuation is currently authorized by repository policy; the
non-Danish opportunities here are proposed supervised transformations, not raw
continuation admission.

## Existing accepted Dyna batch and access

The earlier accepted batch remains **17,532 examples / 24,479,634 Mimir tokens**,
repeat 1, prepared but unsampled. Inherited exact overlap remains open.
The supplied HF token authenticates successfully, but Laya's pinned ctx1024 payload
still returns 403: access request awaiting author review. No payload/conversion is
claimed. Metadata/index/annotation repositories and unchanged training export mirrors
are not new SFT simply because they appear in discovery.

## Suggested grooming order

1. Finish inherited overlap for the already audited 24.48M-token Dyna batch.
2. Reconcile and audit the ten Danish novelty candidates and preferred Nynorsk SFT.
3. Prepare train-only Icelandic/Faroese increments, preserving benchmark-family
   exclusions and reviewing MURI quality separately.
4. Build a document-level novelty inventory for English/German and remaining Nordic
   sources, then select clean windows for deterministic transformations.
5. Review Polish replacement/removal lineage and use the new mix only as an
   alternative view of its parent sources.

MultiSynt/MT is separately queued as consideration-only in
`data/dfm16/grooming-queue-20261130.json`: MT-Nemotron-CC, MT-HPLT2c,
MT-Reasoning-Prompts and MT-Reasoning. It is distinct from EuroMultiSynth-Instruct.

Artifacts: `repositories.jsonl`, `components.jsonl`, `new-sft-candidates.jsonl`,
`inventory.json`, pinned README/source cards, `samples/`, `summary.json`, and
`review-receipt.json`. No net-new token total or quality certification is claimed.
'''
 (ROOT/'report.md').write_text(report)
 receipt=dict(stats=stats,sha256={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ['inventory.json','sample-jobs.json','sample-summary.json','source-card-receipts.json','repositories.jsonl','components.jsonl','new-sft-candidates.jsonl','summary.json','report.md','koolbardi-overlap-verification.json','broad-discovery-crosscheck.json','dedup-policy.json']},all_jobs_have_sample_receipts=True)
 (ROOT/'review-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(stats,indent=2))
if __name__=='__main__':main()
