---
type: Knowledge Collection
collection_type: Plan
title: OpenDFM16 release plan
description: Source admissibility, release packaging and epoch verification for an open derivative of DFM16.
tags: [dfm16, data, release]
status: draft
last_updated: 2026-12-06
confidence: medium
---

# OpenDFM16 release plan

Prepare downloadable row packages and three training epochs from the completed December 5 DFM16 release. Use the same rights decisions for both outputs. [Parent release record](dfm16-release-preparation.md)

## Rights audit status, December 6

**The audit deliverable is a filterable rights record for each set of stored rows that shares the same evidence.** A user should be able to select public-domain or CC0 material, select material that permits commercial use subject to attribution, identify share-alike obligations, or exclude benchmark overlaps independently. Record the source and revision, the scope of the declared license, the uses it supports, the conditions attached, and the evidence or open question. Keep quality, benchmark, privacy and deletion findings available as separate filters. The release profiles combine those fields for particular uses. The final public package policy remains pending.

**Superseded, December 6.** The earlier status described the physical inventory as “100% complete” and used the excluded share as a measure of audit progress. All 286,443,517,900 stored token positions have been mapped to 4,598,739 intervals with a versioned source shard, conversion or reconstruction input. Document-level provenance and applicable rights may still be unresolved within a mapped interval. There is no verified percentage for overall rights-audit completion. [Inventory and coverage](../../legal/dfm16/inventory/report.md)

At published revision `ee38d37f`, the worldwide commercial-download candidate excludes 47,456,233,144 tokens (16.57%), holds 238,987,284,756 (83.43%) and includes zero. Its configuration requires all 12 checks to pass together and records no fulfilled obligations. Generic findings such as “gated access review” and “declared license; verify scope” can therefore keep a range on hold even when its constituent license is already documented. Use the underlying findings to answer a license question. Use the combined disposition to answer whether the range qualified for that particular package. [Profile definitions](../../legal/dfm16/profiles.json) · [Evaluation rules](../../legal/dfm16/policy.py)

### Findings for the three source families discussed

**DFM Dyna-Instruct.** Matching the acquired publisher card's ten constituent names to 106 stored intervals gives the following usable license filter. The counts cover this particular DFM Dyna-Instruct collection. [Filterable token ranges and subset names](../../legal/dfm16/dfm-dyna-instruct-subset-licenses.tsv) · [Acquired source table](../../data/downloads/datasets/dfm_dyna_instruct/README.md)

| Publisher-declared constituent license | Stored tokens |
|---|---:|
| ODC-By, Apertus SFT mixture | 3,683,310,696 |
| CC BY 4.0, six subsets | 301,767,231 |
| CC BY-SA 4.0, translation-100k | 106,008,384 |
| Unknown, wiki-instruct-da and ifbench-train | 183,974,932 |
| **Total** | **4,275,061,243** |

The card names a constituent license for 95.7% of these tokens. It separately assigns CC BY 4.0 to collection metadata and curation. For Apertus, the remaining question is which rights the database license establishes for individual contents. For the CC subsets, retain the applicable credit and share-alike conditions alongside the declared license. The two unknown subsets remain identifiable for users who wish to omit them.

**Danish DynaWord.** The acquired source table identifies CC0 material such as Grundtvig, CC BY 4.0 material such as historical Danish handwriting, and CC BY-SA 4.0 material such as Memo. It also distinguishes other terms according to whether attribution is required. Source Parquet records carry an ID and source field. The remaining coverage question is which transformed intervals inherit each constituent's terms across denoising, continuation, span filling and paragraph reordering. The transformation package's license and the passage's license need separate fields. [Acquired DynaWord license table](../../data/downloads/datasets/danish_dynaword/README.md)

**Common Pile.** Four explicitly named Common Pile transformations cover 1,008,998,758 stored tokens. For example, the half-open interval `[36,529,212,775, 36,536,198,471)` maps to `common-pile-prefix-continuation__data__train-00000.jsonl.gz`. That identifies the stored shard. Common Pile documents its public-domain and open-license collection policy, and a checked local Stack Exchange record carries a provenance locator and CC BY-SA 3.0 in its license metadata. Whether that particular record contributed to the example shard is unverified. [Physical ranges](../../legal/dfm16/inventory/ranges.jsonl.gz) · [Common Pile publisher announcement](https://huggingface.co/blog/common-pile/common-pile-v0p1-announcement)

For Common Pile, first inspect the existing conversion records to determine the level at which they preserve source and license. A verified shard or source group with uniform terms can be labeled in one operation. Use finer mappings where terms vary or where individual credits require them. The discussion established neither that the conversion discarded the mapping nor that every row requires reconstruction. The corresponding transformed-range license filters for Common Pile and Danish DynaWord remain unfinished. The audit jobs remain paused as of this update.

## Open question: What should inclusion promise?

**Decision pending.** Should every downloadable example support redistribution, modification and commercial as well as noncommercial LLM training? Or should OpenDFM16 follow the broader OpenEuroLLM catalogue criteria and describe a mixture that users may need to reconstruct under source-specific terms?

OpenEuroLLM considers general accessibility, clarity of terms, and explicit restrictions on modification or LLM training. Catalogue inclusion leaves suitability for a particular release to the user. For example, No Robots has a noncommercial license. It could be documented as a research-use source, but including it would prevent a promise that companies can train on the whole release. The Faroese synthetic package already has a redistribution hold covering its inclusion in downloadable artifacts. [OpenEuroLLM criteria](https://github.com/OpenEuroLLM/training-data-catalogue#licensing-information) · [No Robots card](https://huggingface.co/datasets/HuggingFaceH4/no_robots)

**Recommendation awaiting approval.** Apply the stronger commercial-use and redistribution standard to released rows and tokens. Maintain a broader catalogue crediting all reviewed sources and documenting exclusions. Accept compatible attribution and share-alike obligations where the release can fulfill them. Review a gate against its actual access terms. Under the alternative, give any separately reconstructed mixture its own name and receipt. Inventory work can begin before the decision; final selection depends on it.

## Build and verification

1. **Freeze the parent.** Pin the ready receipt for `data/sampled_dfm16_release_v1_20261205`, all three epoch manifests, tokenizer, template, package revisions and hashes. Reconcile inherited DFM15 ranges and both waves of DFM16 additions against sampled membership. Use the [DFM15 audit](../../logs/analysis/dfm15-openeurollm-20261205/report.md) to prioritize review.
2. **Record rights at the narrowest supported level.** Give each source, subdataset, document or row an evidence-backed disposition of `include`, `exclude` or `hold`. Record revision, access conditions, rights for the intended uses, attribution and reason. Apply specific restrictions even when a wrapper declares a permissive license. Retain independently cleared components of mixed datasets. Hold conflicting or missing evidence.
3. **Trace the complete example.** Check prompts, quotations, assistant history, tool outputs and targets. Trace translated and synthetic material to its source and applicable teacher terms. Propagate exclusions through repeated occurrences and later turns that carry the content. Preserve existing quality, benchmark and overlap exclusions.
4. **Build isolated outputs.** Write included examples to new Parquet packages with stable provenance IDs and notices. Write fresh token backing and indices containing only admitted spans. Preserve retained examples’ relative order, multiplicities, reasoning modes and supervision boundaries across the three epochs. Leave removed allocations unfilled. Publish omission reasons without excluded text.
5. **Verify and reconcile.** Count parent, included, excluded and held rows and tokens by epoch, source, subsource and reason. Match retained tokens and loss boundaries to the parent and load every epoch through the normal trainer on CPU. Test a mixed-license package, a restricted prompt passage, a repeated multi-turn example and the Faroese hold.
6. **Prepare the release record.** Produce dataset cards, attribution, rights ledger, checksums and a reproducible build receipt. Cross-check package membership against sampled targets, accounting for repeats. Record the approved policy and verified totals in the wiki. Hub upload is a separate action.

**Acceptance criterion.** Every distributed example and token span traces to an inclusion decision under the approved policy. Each epoch reconciles to the frozen parent, and every omission has a recorded reason.

## Physical rights inventory, December 5

The [published inventory](../../legal/dfm16/inventory/report.md) records physical token totals by use profile. The audit evidence below preserves the sequence of source findings and superseding decisions.

- [Physical inventory and initial source reviews](opendfm16-release-plan/physical-inventory.md)
- [Natural Instructions, article sources and DuoRC plots](opendfm16-release-plan/task-and-plot-origins.md)
- [SYNTH retrieval and Nemotron Terminal provenance](opendfm16-release-plan/synth-and-terminal.md)
- [Plot attribution and retrieval verification](opendfm16-release-plan/plot-and-retrieval-verification.md)
- [DBpedia, WikiHop, Quoref and QuAIL](opendfm16-release-plan/dbpedia-wikihop-quoref-quail.md)
- [AdversarialQA, WIQA and Social IQa](opendfm16-release-plan/adversarial-wiqa-social-iqa.md)
- [WikiQA, science and commonsense sources](opendfm16-release-plan/science-and-commonsense.md)
- [UltraData publisher and benchmark reconciliation](opendfm16-release-plan/ultradata.md)
- [Natural Instructions exclusions and WikiHop attribution](opendfm16-release-plan/natural-instructions-and-wikihop.md)
- [Parliamentary documents and epoch verification](opendfm16-release-plan/parliamentary-documents.md)

### DuoRC plot provenance, 2026-12-05

[Natural Instructions, article sources and DuoRC plots](opendfm16-release-plan/task-and-plot-origins.md)

### PleIAs SYNTH seed recovery, 2026-12-05

[SYNTH retrieval and Nemotron Terminal provenance](opendfm16-release-plan/synth-and-terminal.md)
