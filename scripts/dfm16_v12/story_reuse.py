"""Measure reused wording across conversations separately from revision carryover."""

import argparse
from collections import Counter, defaultdict
from difflib import SequenceMatcher

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_diversity import words
from scripts.dfm16_v12.story_gate import grams
from scripts.dfm16_v12.story_sources import ROOT, normalized


def audit(data):
    ids = set()
    families = set()
    requests = defaultdict(list)
    answers = defaultdict(list)
    passages = defaultdict(set)
    totals = defaultdict(Counter)
    for p in data:
        k = p["id"]
        if k in ids or p["family"] in families:
            raise ValueError("identity")
        ids.add(k)
        families.add(p["family"])
        lang = p["language"]
        tally = totals[lang]
        tally["conversations"] += 1
        ms = p["messages"]
        prior = None
        for i, (prompt, response) in enumerate(zip(ms[::2], ms[1::2], strict=True)):
            if (prompt["role"], response["role"]) != ("user", "assistant"):
                raise ValueError("roles")
            ask = prompt["content"]
            if not i and p["source"]:
                ask = ask.removesuffix(p["source"])
            text = response["content"]
            requests[normalized(ask)].append([k, i])
            answers[normalized(text)].append([k, i])
            for phrase in grams(text, 5):
                passages[phrase].add(k)
            current = words(text)
            tally["answer_words"] += len(current)
            tally["targets"] += 1
            if prior is not None:
                tally["revision_words"] += len(current)
                tally["followups"] += 1
                tally["unchanged_words"] += sum(
                    m.size
                    for m in SequenceMatcher(
                        None, prior, current, autojunk=False
                    ).get_matching_blocks()
                )
            prior = current
    return {
        "totals": dict(totals),
        "repeated_requests": [v for v in requests.values() if len(v) > 1],
        "cross_answers": [v for v in answers.values() if len({k for k, i in v}) > 1],
        "within_answers": [
            v for v in answers.values() if len(v) > 1 and len({k for k, i in v}) == 1
        ],
        "shared_phrases": {
            " ".join(g): sorted(keys)
            for g, keys in sorted(passages.items())
            if len(keys) > 1
        },
    }


def main(name):
    packets = ROOT / f"{name}-packets.jsonl"
    loader = ROOT / f"{name}-loader.json"
    receipt = ROOT / f"{name}-receipt.json"
    cast = ROOT / f"{name}-names-02.json"
    report = load(receipt)
    proof = load(loader)
    names = load(cast)
    if (
        file_hash(packets) != report["render"]["packets_sha256"]
        or names["packets"] != file_hash(packets)
        or names["recurring"]
        or proof["messages_sha256"] != report["messages_sha256"]
        or proof["tokens_sha256"] != report["render"]["tokens_sha256"]
    ):
        raise ValueError("edition drift")
    result = audit(rows(packets))
    if sum(c["targets"] for c in result["totals"].values()) != proof["checked"]:
        raise ValueError("loader coverage")
    immutable(
        ROOT / f"{name}-reuse.json",
        {
            "training_ready": False,
            "hashes": {f.name: file_hash(f) for f in (packets, loader, receipt, cast)},
            **result,
        },
    )
    print(result["totals"], len(result["shared_phrases"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("edition")
    main(parser.parse_args().edition)
