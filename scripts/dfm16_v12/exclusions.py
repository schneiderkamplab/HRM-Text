"""Union verified retained defects and Finnish contract failures before insertion."""

import argparse
from collections import Counter
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12 import (
    boxed_endings,
    english_holds,
    missing_figures,
    silo_literals,
    silo_sentiment,
)
from scripts.dfm16_v12.retained_holds import BASE, FIELDS, OUT, scan
from scripts.dfm16_v12.silo_boxed import propose
from scripts.dfm16_v12.silo_contracts import classify as contract
from scripts.dfm16_v12.silo_ending import verdict as ending
from scripts.dfm16_v12.silo_extractive import verdict as extraction
from scripts.dfm16_v12.silo_labels import TOKENIZER, verdict
from scripts.dfm16_v12.ultra_format import classify as prefix

RESIDUAL_HOLDS = {"residual_inspection", "raw_duplicate", "english_draft"}
CONTRACT_HOLDS = {
    "embedded_same",
    "embedded_conflict",
    "embedded_unknown",
    "mixed_inspect",
    "plain_inspect",
}


def union(audit, labels):
    selected = {}

    def add(coord, e, j, reason):
        key = tuple(coord)
        if not 0 <= e < 3 or j < 0:
            raise ValueError("position")
        row = selected.setdefault(
            key,
            {
                "id": digest(coord),
                "coord": coord,
                "epochs": [[], [], []],
                "reasons": [],
            },
        )
        if j not in row["epochs"][e]:
            row["epochs"][e].append(j)
        if reason not in row["reasons"]:
            row["reasons"].append(reason)

    for r in labels:
        if r["status"] not in (
            "translated",
            "translation_request",
            "absent",
            "missing_ending",
            "missing_prefix",
            "english_inspection",
            "boxed_format",
            *CONTRACT_HOLDS,
            *silo_literals.DEFECTS,
            "short_article",
            "filled",
            "missing_conditions",
            *boxed_endings.DEFECTS,
            *RESIDUAL_HOLDS,
        ):
            raise ValueError("wrong status")
        add(r["coord"], r["epoch"], r["index"], r["status"])
    for r in audit:
        if r["decision"] == "defect":
            for e, indices in enumerate(r["epochs"]):
                for i in indices:
                    add(r["coord"], e, i, "inspection")
    if any(not all(r["epochs"]) for r in selected.values()):
        raise ValueError("epoch coverage")
    return list(selected.values())


def main(
    residual=False,
    literals=False,
    endings=False,
    expanded=False,
    literal_version=None,
    sentiment=False,
    figures=False,
):
    notes = Path(__file__).with_name("retained_inspection.tsv")
    receipt = OUT / f"retained-inspection-{file_hash(notes)[:16]}.json"
    audit = load(receipt)
    if audit["map_sha256"] != file_hash(OUT / "retained-map.json") or audit[
        "notes_sha256"
    ] != file_hash(notes):
        raise ValueError("inspection changed")
    path = OUT / "silo-label-holds.jsonl"
    labels = list(rows(path))
    if (
        labels
        != [
            r
            for r in rows(OUT / "silo-labels-v2.jsonl")
            if r["status"] in ("translated", "translation_request")
        ]
        or len(labels) != 798
    ):
        raise ValueError("label coverage")
    tokens = np.load(BASE / "tokens.base.npy", "r")
    tok = Tokenizer.from_file(str(TOKENIZER))

    def decode(start, n):
        return tok.decode(tokens[start : start + n].tolist(), skip_special_tokens=False)

    extra = OUT / "silo-extractive-v2.jsonl"
    if not extra.exists():
        extra = OUT / "silo-extractive.jsonl"
    candidates = list(rows(extra))
    if len(candidates) != 27:
        raise ValueError("extraction coverage")
    for r in candidates:
        a, b, x, y = r["coord"]
        r["status"] = extraction(decode(a, b), decode(x, y))
        if r["status"] == "absent":
            labels.append(r)
    immutable_rows(OUT / "silo-extractive-v2.jsonl", candidates)
    ending_path = OUT / "silo-ending-01.jsonl"
    quoted_endings = list(rows(ending_path))
    for e in range(3):
        subset = [r for r in quoted_endings if r["epoch"] == e]
        if len(subset) != 122 or len({tuple(r["coord"]) for r in subset}) != 122:
            raise ValueError("ending coverage")
    for r in quoted_endings:
        a, b, x, y = r["coord"]
        if ending(decode(a, b), decode(x, y)) != r["status"]:
            raise ValueError("ending drift")
        if r["status"] == "missing_ending":
            labels.append(r)
    prefixes = OUT / "ultra-prefix-01.jsonl"
    counts = load(OUT / "ultra-prefix-01.json")["counts_per_epoch"]
    missing = list(rows(prefixes))
    if (
        counts != {"present": 209285, "missing_prefix": 540}
        or len(missing) != 3 * counts["missing_prefix"]
    ):
        raise ValueError("prefix coverage")
    for e in range(3):
        if (
            len(
                {
                    tuple(r["coord"])
                    for r in missing
                    if r["epoch"] == e and r["status"] == "missing_prefix"
                }
            )
            != counts["missing_prefix"]
        ):
            raise ValueError("prefix positions")
    labels.extend(missing)
    labels.extend(english_holds.proposals(decode))
    boxes = OUT / "silo-boxed-01-expanded.jsonl"
    unresolved = [r for r in rows(boxes) if r["status"] == "inspect"]
    if len(unresolved) != 108:
        raise ValueError("unresolved labels")
    for r in unresolved:
        a, b, x, y = r["coord"]
        prompt = decode(a, b)
        answer = decode(x, y)
        task, status, _ = propose(prompt, answer, expanded=True)
        visible = (
            answer.rsplit("<channel|>", 1)[-1]
            .removesuffix("<turn|>\n")
            .strip()
            .split("\n")[-1]
        )
        if (
            status != "inspect"
            or task != r["task"]
            or not visible.startswith(("Vastaus:", "Lopullinen vastaus:"))
        ):
            raise ValueError("boxed format drift")
        labels.append(r | {"status": "boxed_format"})
    contracts = OUT / "silo-contracts-02.jsonl"
    contract_rows = [r for r in rows(contracts) if r["status"] in CONTRACT_HOLDS]
    if len(contract_rows) != 3 * 53739 or any(
        len({tuple(r["coord"]) for r in contract_rows if r["epoch"] == e}) != 53739
        for e in range(3)
    ):
        raise ValueError("embedded answer coverage")
    labels.extend(contract_rows)
    extra_pins = {}
    if sum((expanded, literals, literal_version is not None)) > 1:
        raise ValueError("choose one literal scan")
    version = literal_version or (4 if expanded else 3 if literals else 0)
    if version not in (0, 3, 4, 6):
        raise ValueError("unsupported literal scan")
    for enabled, stem, defects, pin in (
        (
            version,
            f"silo-literals-{version:02}",
            silo_literals.DEFECTS | ({"short_article"} if version >= 4 else set()),
            "literals_sha256",
        ),
        (sentiment, "silo-sentiment-01", {"filled"}, "sentiment_sha256"),
        (figures, "missing-figures-01", {"missing_conditions"}, "figures_sha256"),
        (endings, "boxed-endings-01", boxed_endings.DEFECTS, "endings_sha256"),
    ):
        if not enabled:
            continue
        ledger = OUT / f"{stem}.jsonl"
        report = OUT / f"{stem}.json"
        receipt_lit = load(report)
        if file_hash(ledger) != receipt_lit["sha256"]:
            raise ValueError("literal ledger drift")
        candidates = list(rows(ledger))
        groups = []
        for e in range(3):
            group = [r for r in candidates if r["epoch"] == e]
            group_set = {(tuple(r["coord"]), r["status"]) for r in group}
            if (
                len(group_set) != len(group)
                or Counter(r["status"] for r in group) != receipt_lit["counts"]
            ):
                raise ValueError("literal coverage")
            groups.append(group_set)
        if not groups[0] or groups[0] != groups[1] or groups[0] != groups[2]:
            raise ValueError("literal epoch identity")
        labels.extend(r for r in candidates if r["status"] in defects)
        extra_pins[pin] = file_hash(report)
    if residual:
        from scripts.dfm16_v12 import residual_holds

        residual_holds.main()
        path_holds = OUT / "residual-holds-01.jsonl"
        extra_pins["residual_sha256"] = file_hash(OUT / "residual-holds-01.json")
        for r in rows(path_holds):
            if r["status"] not in RESIDUAL_HOLDS:
                raise ValueError("residual status")
            for e, (j,) in enumerate(r["epochs"]):
                labels.append(
                    {"coord": r["coord"], "epoch": e, "index": j, "status": r["status"]}
                )
    selected = union(audit["reviewed"], labels)
    for r in selected:
        a, b, x, y = r["coord"]
        for reason in r["reasons"]:
            classify = {
                **dict.fromkeys(
                    silo_literals.DEFECTS | {"short_article"}, silo_literals.classify
                ),
                **dict.fromkeys(boxed_endings.DEFECTS, boxed_endings.classify),
                "filled": silo_sentiment.classify,
                "missing_conditions": missing_figures.classify,
                "absent": extraction,
                "missing_ending": ending,
                "missing_prefix": prefix,
            }.get(reason, contract if reason in CONTRACT_HOLDS else verdict)
            if (
                reason
                not in (
                    "inspection",
                    "english_inspection",
                    "boxed_format",
                    *RESIDUAL_HOLDS,
                )
                and classify(decode(a, b), decode(x, y)) != reason
            ):
                raise ValueError("contract changed")
    hits = scan(selected)
    epochs = []
    for e in range(3):
        folder = BASE / f"epoch_{e}"
        arrays = [np.load(folder / (k + ".npy"), "r") for k in FIELDS]
        affected = {}
        for r in selected:
            for j in r["epochs"][e]:
                if [int(v[j]) for v in arrays] != r["coord"]:
                    raise ValueError("coordinate drift")
            for j, role in hits[r["id"]][e]:
                affected.setdefault(j, []).append([r["id"], role])
        indices = sorted(affected)
        epochs.append(
            {
                "indices": indices,
                "evidence": [affected[j] for j in indices],
                "labels": int(arrays[3][indices].sum()),
                "tokens": sum(int(v[indices].sum()) for v in arrays[1::2]),
            }
        )
        print(e, len(indices), epochs[-1]["labels"], epochs[-1]["tokens"], flush=True)
    result = {
        "training_ready": False,
        "pending": len(audit["pending"]),
        "inspection": file_hash(receipt),
        "labels_sha256": file_hash(path),
        "extraction_sha256": file_hash(OUT / "silo-extractive-v2.jsonl"),
        "ending_sha256": file_hash(ending_path),
        "prefix_sha256": file_hash(prefixes),
        "english_notes_sha256": file_hash(english_holds.NOTES),
        "boxes_sha256": file_hash(boxes),
        "contracts_sha256": file_hash(contracts),
        **extra_pins,
        "targets": selected,
        "epochs": epochs,
    }
    immutable(OUT / f"exclusions-{digest(result)[:16]}.json", result)

    print("exclusion version", digest(result)[:16], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--residual", action="store_true")
    parser.add_argument("--literals", action="store_true")
    parser.add_argument("--endings", action="store_true")
    parser.add_argument("--expanded", action="store_true")
    parser.add_argument("--literal-version", type=int, choices=(3, 4, 6))
    parser.add_argument("--sentiment", action="store_true")
    parser.add_argument("--figures", action="store_true")
    main(**vars(parser.parse_args()))
