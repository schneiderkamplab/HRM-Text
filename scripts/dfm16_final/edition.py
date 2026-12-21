"""Combine frozen non-story changes with independently reviewed Faroese replacements."""

from dfm12.io import file_hash, load, rows
from scripts.dfm16_final.overlap import BASE, FO, ROOT
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_ten.edition import ROOT as TEN
from scripts.dfm16_ten.edition import export, normalized

FOLDER = ROOT / "candidate"
PINS = {
    BASE
    / "ten-trial-01/manifest.json": "f790935ef23aa0f7aa95504f8e01787e3173d07d66389408cb035e25f2211f7a",
    BASE
    / "fo-editorial-01/summary.json": "f48196614935bbb3adb1d9ccf306f88d10794cbccbc8a5c34fa33e2956a574d6",
}


def unique(data):
    for keys in (
        [p["id"] for p in data],
        [p["family"] for p in data],
        [normalized(p["messages"][0]["content"]) for p in data],
    ):
        if len(set(keys)) != len(data):
            raise ValueError("duplicate")
    if any(p["group"] == "story" for p in data):
        raise ValueError("story quarantine")


def combine():
    if any(file_hash(k) != v for k, v in PINS.items()):
        raise ValueError("parent")
    old = TEN / "candidate/edition-packets.jsonl"
    for f in (old, FO):
        if file_hash(f) != load(f.with_name("edition-render.json"))["packets_sha256"]:
            raise ValueError(f)
    prior = list(rows(old))
    replacements = list(rows(FO))
    holds = {
        tuple(p["coord"]): p
        for p in rows(TEN / "holds.jsonl")
        if "dynaword-fo" in p["source"] or "fo-en-synthetic" in p["source"]
    }
    if (
        len(prior) != 1482
        or len(holds) != 1940
        or len(replacements) != 1940
        or {tuple(p["replaces"]["coord"]): p["replaces"] for p in replacements} != holds
    ):
        raise ValueError("ledger")
    data = prior + replacements
    unique(data)
    return data


def main():
    data = combine()
    export(data, FOLDER)
    immutable(
        ROOT / "sources.json",
        {
            "parents": {str(k): v for k, v in PINS.items()},
            "scope": "Internal research only. No redistribution.",
            "credits": [
                "Jonhard Mikkelsen (2021), Sprotin sentences, https://github.com/Sprotin/translations. MIT per source card.",
                "Barbara Scalvini and Iben Nyholm Debess (2024). Only the Faroese side of fo_en_synthetic is adapted. Upstream GPT-SW3 research-use caveat retained. AI Sweden, RISE and WASP.",
            ],
        },
    )


if __name__ == "__main__":
    main()
