"""Reconstruct selected training rows and distinguish visible targets from input text."""

import argparse
import collections
import csv
import json
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from .manifest import CORPUS, TOKENIZER
from .scan import normalize


def assess(item, instruction, target):
    instruction = instruction.rsplit("<|turn>user\n", 1)[-1].split("<turn|>", 1)[0]
    text = normalize(instruction)
    fields = item["fields"]
    visible = sorted(k for k, v in fields.items() if normalize(v) in text)
    target = re.sub(r"<turn\|>|<eos>|<bos>", "", target).strip()
    if "<channel|>" in target:
        target = target.rsplit("<channel|>", 1)[1].strip()
    target = normalize(target)
    answers = {
        normalize(str(x))
        for x in item["answers"]
        if isinstance(x, (int, str)) and str(x).strip()
    }
    if item["task"] == "MMLU":
        # Recover an explicit four-line choice mapping in the training prompt.
        choices = re.findall(
            r"^\s*\(?([A-D])\s*[.)\]:]\s*(.+?)\s*$", instruction, re.MULTILINE
        )
        if len(choices) != 4:
            # Natural Instructions renders all four options inline as (A)text (B)text.
            markers = list(re.finditer(r"(?<!\S)\(([A-D])\)", instruction))
            if len(markers) == 4:
                choices = [
                    (
                        m[1],
                        instruction[
                            m.end() : (
                                markers[i + 1].start()
                                if i + 1 < 4
                                else len(instruction)
                            )
                        ],
                    )
                    for i, m in enumerate(markers)
                ]
        ordered = {letter: normalize(value) for letter, value in choices}
        complete = (
            len(choices) == 4
            and len(ordered) == 4
            and sorted(ordered.values()) == sorted(map(normalize, item["choices"]))
        )
        answer = "question" in visible and (
            (target in answers and not re.fullmatch(r"[A-D]", target))
            or (complete and ordered.get(target) in answers)
        )
        return visible, complete, answer
    if item.get("choices"):
        from .choice_targets import matches_choice_target

        correct = matches_choice_target(item, instruction, target)
        return visible, correct, bool(visible) and correct
    if item["task"] == "dala":
        answers.update(
            {"incorrect": "nej", "correct": "ja"}.get(a, a) for a in tuple(answers)
        )
    required = next(
        (k for k in ("question", "sentence", "prompt", "text") if k in fields), None
    )
    return visible, None, required in visible and target in answers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    args = parser.parse_args()
    with (args.audit / "items.jsonl").open() as stream:
        items = {
            (r["suite"], r["task"], r["use"], r["id"]): r
            for r in map(json.loads, stream)
        }
    paired = collections.defaultdict(set)
    for r in items.values():
        if r.get("pair_id") and "sentence" in r["fields"]:
            paired[r["pair_id"]].add(normalize(r["fields"]["sentence"]))
    with (args.audit / "matches.jsonl").open() as stream:
        hits = list(map(json.loads, stream))
    by_span = defaultdict(list)
    for h in hits:
        by_span[h["token_start"], h["token_end"]].append(h)
    data = np.load(CORPUS / "tokens.npy", mmap_mode="r")
    tokenizer = Tokenizer.from_file(str(TOKENIZER))

    @lru_cache(maxsize=256)
    def decode(start, length):
        return tokenizer.decode(
            data[start : start + length].tolist(), skip_special_tokens=False
        )

    arrays = {
        p.name: {
            f.stem: np.load(f, mmap_mode="r")
            for f in p.glob("*.npy")
            if f.stem in ("inst_start", "inst_len", "resp_start", "resp_len")
        }
        for p in CORPUS.glob("epoch_*")
    }
    with (args.audit / "epoch-occurrences.csv").open() as stream:
        for record in csv.DictReader(stream):
            if record["overlap"] != "full":
                continue
            epoch, idx = record["epoch"], int(record["row"])
            group = arrays[epoch]
            inst, resp = [
                decode(int(group[f"{seg}_start"][idx]), int(group[f"{seg}_len"][idx]))
                for seg in ("inst", "resp")
            ]
            for hit in by_span[int(record["token_start"]), int(record["token_end"])]:
                item = items[hit["suite"], hit["task"], hit["use"], hit["item"]]
                fields, choices, answer = assess(item, inst, resp)
                summary = {
                    "fields_in_instruction": fields,
                    "choices_recovered": choices,
                    "target_matches_expected": answer,
                    "segment": record["segment"],
                }
                roles = hit.setdefault("roles_in_selection", [])
                role = (
                    "target"
                    if record["segment"] == "resp"
                    else (
                        "assistant_history"
                        if hit["role"] in ("model", "assistant")
                        else hit["role"]
                    )
                )
                if role not in roles:
                    roles.append(role)
                if item.get("pair_id"):
                    variants = paired[item["pair_id"]]
                    summary["both_variants_visible"] = len(variants) > 1 and all(
                        v in normalize(inst + " " + resp) for v in variants
                    )
                evidence = hit.setdefault("selected_row_evidence", [])
                if summary not in evidence:
                    evidence.append(summary)
                if answer:
                    hit["answer_evidence"] = "expected answer in selected target"
                    # Preserve one replayable witness per physical hit and benchmark item.
                    if "answer_witness" not in hit:
                        hit["answer_witness"] = {
                            "epoch": epoch,
                            "row": idx,
                            "inst_start": int(group["inst_start"][idx]),
                            "inst_len": int(group["inst_len"][idx]),
                            "resp_start": int(group["resp_start"][idx]),
                            "resp_len": int(group["resp_len"][idx]),
                            "target": resp,
                        }
                    required_fields = set(item["fields"]) - {
                        "paired_variant",
                        "correction",
                    }
                    if (
                        hit["method"] != "near"
                        and required_fields.issubset(fields)
                        and (item["task"] != "MMLU" or choices)
                    ):
                        hit["review_status"] = "verified selected answer"
    report = json.loads((args.audit / "report.json").read_text())
    complete = not report["missing_token_ranges"]
    summary = collections.defaultdict(lambda: collections.defaultdict(set))
    for suite, task, use, identity in items:
        summary[suite, task, use]["loaded"].add(identity)
    with (args.audit / "evidence.jsonl").open("w") as stream:
        for h in hits:
            item = items[h["suite"], h["task"], h["use"], h["item"]]
            counts = summary[h["suite"], h["task"], h["use"]]
            counts["candidate_items"].add(h["item"])
            counts["occurrences"].add((h["token_start"], h["token_end"]))
            field_group = (
                "context"
                if h["field"] in ("passage", "context")
                else (
                    "auxiliary"
                    if h["field"] in ("paired_variant", "correction", "choices")
                    else "query"
                )
            )
            counts[field_group].add(h["item"])
            if "answer_witness" in h:
                counts["target_candidates"].add(h["item"])
            if h["review_status"] == "verified selected answer":
                counts["verified"].add(h["item"])
            memberships = h["epoch_selections"]
            selected = any(key.endswith("/full") for key in memberships)
            status = (
                "fully selected"
                if selected
                else "partially selected" if memberships else "backing only"
            )
            if selected:
                counts["selected"].add(h["item"])
            print(
                json.dumps(
                    dict(
                        h,
                        split=item["split"],
                        language=item["language"],
                        exposure=status,
                        benchmark_fields=item["fields"],
                        expected_answers=item["answers"],
                        jobs=item["jobs"],
                    ),
                    ensure_ascii=False,
                ),
                file=stream,
            )
    columns = [
        "suite",
        "task",
        "use",
        "expected",
        "loaded",
        "searched",
        "candidate_items",
        "occurrences",
        "query",
        "context_only",
        "selected",
        "target_candidates",
        "verified_selected_answer_items",
        "verified_selected_answer_fraction",
        "question_overlap_fraction",
        "context_only_fraction",
        "unresolved_items",
        "stored_fraction_searched",
        "coverage",
        "gaps",
    ]
    with (args.audit / "coverage.csv").open("w") as stream:
        writer = csv.DictWriter(stream, columns)
        writer.writeheader()
        for name, info in report["tasks"].items():
            suite, task = name.split("/", 1)
            for use in ("scored", "demonstration"):
                counts = summary[suite, task, use]
                loaded = len(counts["loaded"])
                if use == "demonstration" and not loaded:
                    continue
                item_gaps = [
                    g for g in info["gaps"] if "has empty or unverified prompt" in g
                ]
                unresolved = (
                    len(item_gaps) if len(item_gaps) == len(info["gaps"]) else None
                )
                expected = loaded + unresolved if unresolved is not None else None
                writer.writerow(
                    {
                        "suite": suite,
                        "task": task,
                        "use": use,
                        "expected": expected,
                        "loaded": loaded,
                        "searched": loaded if complete else None,
                        "candidate_items": len(counts["candidate_items"]),
                        "occurrences": len(counts["occurrences"]),
                        "query": len(counts["query"]),
                        "context_only": len(counts["context"] - counts["query"]),
                        "selected": len(counts["selected"]),
                        "target_candidates": len(counts["target_candidates"]),
                        "unresolved_items": unresolved,
                        "stored_fraction_searched": report["scanned_tokens"]
                        / report["stored_tokens"],
                        "question_overlap_fraction": (
                            len(counts["query"]) / expected
                            if complete and expected
                            else None
                        ),
                        "context_only_fraction": (
                            len(counts["context"] - counts["query"]) / expected
                            if complete and expected
                            else None
                        ),
                        "verified_selected_answer_items": len(counts["verified"]),
                        "verified_selected_answer_fraction": (
                            len(counts["verified"]) / loaded
                            if complete and loaded and not info["gaps"]
                            else None
                        ),
                        "coverage": (
                            "complete"
                            if complete and not info["gaps"]
                            else "partial" if loaded else "unresolved"
                        ),
                        "gaps": " | ".join(info["gaps"]),
                    }
                )


if __name__ == "__main__":
    main()
