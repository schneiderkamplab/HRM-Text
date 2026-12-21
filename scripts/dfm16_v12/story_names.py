"""Audit character reuse across languages and all visible turns of an edition."""

import argparse
import unicodedata
from collections import defaultdict

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_gate import TOKEN
from scripts.dfm16_v12.story_sources import ROOT

# Reviewed names and named speakers from screen 09. Generic words need context.
CAST = set(
    "Ada Alex Alice Alma Anne Anton Asger Bell Ebbe Emmanuel Jose Kim Kit Lena Leo Lily Maria Mia Peter Prik Rita Samuel Signe Stribe Viggo Viola".casefold().split()
)
BASELINE = "50dc8354cc1a6973e37fdfeea39f4ae96d1673645d379c0442773efcd8bf88ee"


COMMON = {
    (
        "native-da-01-17",
        "prik",
        "70507ef1e47526247eeb46effa70cc6e14e2c00e26d4520db2c68d0b0cc42f3b",
    ),
    (
        "da-fresh-01-020",
        "stribe",
        "92cc8cafd0101ff6c2e7b2d92ff110d32e131af6dac02d165e30307315e768a4",
    ),
}


def index(packets):
    names = defaultdict(set)
    capitals = defaultdict(set)
    for p in packets:
        for m in p["messages"]:
            for word in TOKEN.findall(unicodedata.normalize("NFC", m["content"])):
                key = word.casefold()
                if key not in CAST and key.endswith("s") and key[:-1] in CAST:
                    key = key[:-1]
                if key in CAST:
                    if (p["id"], word, digest(m)) not in COMMON:
                        names[key].add(p["id"])
                elif word[0].isupper() and len(word) > 1:
                    capitals[key].add(p["id"])
    return names, capitals


def audit(packets, baseline):
    packets = list(packets)
    names, capitals = index(packets)
    identities = {digest(p) for p in packets}
    _, known = index(p for p in baseline if digest(p) in identities)
    return {
        "cast": {k: sorted(v) for k, v in names.items()},
        "recurring": {k: sorted(v) for k, v in names.items() if len(v) > 1},
        "inspect": {
            k: sorted(v) for k, v in capitals.items() if v - known.get(k, set())
        },
    }


def main(name):
    path = ROOT / f"{name}-packets.jsonl"
    base = ROOT / "bilingual-screen-09-packets.jsonl"
    if (
        file_hash(base) != BASELINE
        or file_hash(path) != load(ROOT / f"{name}-render.json")["packets_sha256"]
    ):
        raise ValueError("edition changed")
    result = audit(rows(path), rows(base))
    immutable(
        ROOT / f"{name}-names-02.json",
        dict(
            training_ready=False, baseline=BASELINE, packets=file_hash(path), **result
        ),
    )
    print(len(result["cast"]), result["recurring"], len(result["inspect"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    main(parser.parse_args().name)
