"""Combine separately inspected candidates for development, without publishing any training data."""

from collections import Counter

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.audit_results import votes
from scripts.dfm16_v12.story_candidates import NAME as PARENT
from scripts.dfm16_v12.story_gate import collision_index, repeated_requests
from scripts.dfm16_v12.story_polish import MODELS, NAME, ROOT, VERSION, select
from scripts.dfm16_v12.story_render import render

ENGLISH = "english-screen-01"


def baseline():
    receipt = load(ROOT / (PARENT + "-receipt.json"))
    path = ROOT / (PARENT + "-packets.jsonl")
    data = list(rows(path))
    expected = {r["id"]: r["sha256"] for r in receipt["reviews"] if r["passed"]}
    if (
        file_hash(path) != receipt["render"]["packets_sha256"]
        or {p["id"]: digest(p) for p in data} != expected
    ):
        raise ValueError("parent")
    return data


def english():
    data, manual, notes = select()
    proof = load(ROOT / (NAME + "-inspection.json"))
    if (
        file_hash(notes) != proof["manual_sha256"]
        or file_hash(ROOT / (NAME + "-packets.jsonl")) != proof["packets_sha256"]
    ):
        raise ValueError("inspection changed")
    path = ROOT / (VERSION + "-packets.jsonl")
    if list(rows(path)) != data:
        raise ValueError("selected packets changed")
    keys = {p["id"] for p in data}
    checks = {}
    pins = {path.name: file_hash(path), notes.name: file_hash(notes)}
    for kind, model in [("source", m) for m in MODELS] + [("by", MODELS[0])]:
        path = ROOT / f"{VERSION}-{kind}-{model}.jsonl"
        checks[path.name] = votes(path, model, keys)
        pins[path.name] = file_hash(path)
    path = ROOT / f"{NAME}-by-{MODELS[0]}.jsonl"
    checks[path.name] = votes(path, MODELS[0], {NAME + f"-{i:03}" for i in manual})
    pins[path.name] = file_hash(path)
    passed = [p for p in data if all(v[p["id"]] == "accept" for v in checks.values())]
    return passed, {
        "hashes": pins,
        "checks": checks,
        "held": sorted(keys - {p["id"] for p in passed}),
    }


def package(name, data, proof):
    if not data or len({p["id"] for p in data}) != len(data):
        raise ValueError("coverage")
    collisions = collision_index(data)
    repeated = repeated_requests(data)
    if collisions or repeated:
        raise ValueError((collisions, repeated))
    immutable_rows(ROOT / (name + "-packets.jsonl"), data)
    result = render(name, data)
    if result["review"]:
        raise ValueError("example leakage")
    path = ROOT / (name + "-messages.jsonl")
    clean = [{"messages": p["messages"]} for p in data]
    immutable_rows(path, clean)
    if list(rows(path)) != clean:
        raise ValueError("readback")
    counts = Counter(p["language"] + "/" + p["task"] for p in data)
    immutable(
        ROOT / (name + "-receipt.json"),
        {
            "training_ready": False,
            "status": "development_only",
            "counts": counts,
            "proof": proof,
            "render": result,
            "messages_sha256": file_hash(path),
        },
    )
    print(name, counts)


if __name__ == "__main__":
    passed, proof = english()
    package(ENGLISH, baseline() + passed, proof)
