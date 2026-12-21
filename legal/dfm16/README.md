# December 5 DFM16 stored-token rights inventory

[Profile totals and largest holds](inventory/report.md) · [Source inventory](inventory/source-inventory.tsv) · [Backing and evidence receipt](inventory/receipt.json) · [Use profiles](profiles.json)

Each profile accounts for every position in the December 5 backing in zero-based, half-open token offsets. The source inventory sorts components by physical tokens within each profile. The largest held entries identify the reviews with the greatest potential impact. Each may require several independent findings before its disposition changes.

## Questions identified in the AoPS notice

The January 2025 AoPS notice identifies two MATH problems and their reference solutions. In UltraData, both problem statements appear in the frozen token backing. The [passage index](ultradata-aops-notice-question-tokens.json) records all eleven verified occurrences found by the UltraData scan, their message roles and token boundaries. The [example inventory](ultradata-aops-notice-examples.json) records the disposition of the ten surrounding examples. The [Terminal comparison](terminal-math-aops-claim-scope.json) separately identifies overlap with the larger disputed collection. It distinguishes a collection match from a match to a problem specifically identified by the claimant. [Platform-published notice](https://huggingface.co/datasets/huggingface-legal/takedown-notices/blob/399e51cfd9018041a006cf6477e661191074c6e4/2025/2025-01-02-AoPS.md)

## Lookups and reproduction

Run from the repository root with the project Python environment.

```bash
python legal/dfm16/lookup.py --offset 0 --profile internal-research
python legal/dfm16/lookup.py --offset 285858364573 --profile opendfm16-candidate
python legal/dfm16/lookup.py --source no_robots --profile commercial-training
python legal/dfm16/check_inventory.py
python legal/dfm16/test_policy.py
python legal/dfm16/build.py --output /var/tmp/dfm16-rights-rebuild
diff -qr legal/dfm16/inventory /var/tmp/dfm16-rights-rebuild
```

The build uses the pinned full-file fingerprint and checks file size and modification time. Recompute the fingerprint when validating a copy. The algorithm hashes ordered 64 MiB leaves including the NPY header and hashes the concatenated binary digests. The payload verifier compares decoded token values across dtype conversions against the inherited DFM15 file and both waves of appended shards.

```bash
python legal/dfm16/hash_backing.py data/sampled_dfm16_release_v1_20261205/tokens.npy
python legal/dfm16/verify_payload.py
```

[Native example joins](example-receipt.json) verify row IDs, target positions, row counts and native token lengths for 1,513,357 records across 818 release shards. The joined inputs account for 898,268,319 tokens. At offset 285,858,364,573, the lookup returns a Faroese example ID, source row, message hashes, GPT-SW3 teacher record and redistribution hold. The original source row provides the retained conversation and tools. Rebuild the receipt with `python legal/dfm16/example_lineage.py`.

The indexed reservoir payloads contain 156,248,544 tokens outside their retained row indices. Offset 275,484,341,120 is one example. For UltraData, the offset lookup uses the original target indices to recover the input and publisher record even when the reservoir omitted the target. At this example offset, the retained messages exactly match row 5,983 of the pinned publisher file. The result also reports the upstream query label, target assistant turn and whether the acquisition converter was required.

For Folketinget, the offset lookup can return the original document ID and window number for every candidate whose acquired prompt and answer match. A reverse lookup accepts a JSON array of registered document IDs and writes the union of their native ranges. Ranges shared by multiple documents retain all candidate coordinates. The output also identifies how many results have a candidate outside the requested documents.

```bash
python legal/dfm16/folketing_document_lookup.py legal/dfm16/folketing-contact-document-ids.json /var/tmp/folketing-contact-document-scope.json.gz
```

The example input contains the 62 source documents associated with the privacy review. It returns 118,749 examples across those documents. The content finding applies to 365 examples. [Verified contact examples](folketing-original-contacts.json) · [Document receipts](folketing-acquired-document-coverage.json)

## Reading the ledger

* `inventory/ranges.jsonl.gz` gives the physical owner, stage, source locator and decision group. Conditioning variants link to rows of the transformation map. A shard start can precede the range when retained and omitted reservoir rows share a payload.
* `inventory/components.jsonl.gz` contains repository candidates, known acquisition revisions, retained card evidence, origins and earlier review leads. An acquisition commit, a digest of a controlled or local artifact, or a revision from a matched reconstruction can identify the physical material. The origins field identifies reconstruction evidence where applicable. A null revision is an outstanding provenance question. The DFM9 register and graph are keyed to earlier acquisitions. Their findings require a match to the retained material and use context.
* `inventory/decisions.jsonl.gz` records the action, context, evidence locator, reviewer, rationale, conditions and notices. Empty context applies to the named action generally. Private agreement findings expose the project owner's summary and record the actor and acquisition checks.
* Each profile manifest starts with the backing, evidence revision and profile definition. Join each range's component key to its decision record in the same manifest to recover the result, reason codes, notices and decision IDs. The source catalogue profiles source credit and acquisition only. The downloadable profile is a candidate.
* Each receipt pins the inputs and output digests. Older decisions can be retained in `reviews.json` and superseded by ID. Archive each released inventory and its inputs before changing policy. The TSV is an internal review inventory.

## Extending the review

Add profiles with an actor, jurisdiction, purpose, required actions, verified obligations and version. Actions cover original text, transformed rows, tokens, synthetic examples and derived models independently. Supply new findings through `reviews.json`. Use exact component IDs, action, actor or purpose restrictions, a clause locator, disposition, rationale, reviewer and review date. Keep restricted evidence in controlled storage and record its reference. Replace a prior finding only in its applicable context.

Use `range_dependencies` to attach reviewed example lineage. Each entry supplies start, end, owner, example ID, evidence and parts containing component IDs and roles such as quoted prompt, prior assistant turn, tool output, target or teacher. Include repeated content wherever it occurs. Align each entry within an existing interval. Record new components in the same format as the component ledger. Their evidence must cover each applicable action for the requested profile. Catalogue credit uses the physical source identity. Content uses evaluate all attached components.

## Review limits

The physical source map and a complete example-level rights review have different completion criteria. Many inherited rows still need document, teacher and quotation lineage. Some records identify several candidate repositories. Even with a matched source card, repository terms only establish the grant at the layer that issued it. Unknown independent controls keep the corresponding content on hold. The internal training profile assesses a proposed use and does not adjudicate past training. Existing quality exclusions stay attached to their defective conversions. The Faroese synthetic package retains its redistribution hold.

[Action-level totals](action-totals.tsv) show how many stored tokens meet each individual requirement under the named profile. An individual action can be permitted while other requirements hold the same physical range. Regenerate with `python legal/dfm16/action_report.py > legal/dfm16/action-totals.tsv`.
