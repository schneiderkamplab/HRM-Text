"""Keep cross-language QA isolated and use only the sentence-first condition."""

from dfm12.io import file_hash, load, rows
from scripts.dfm16_v12 import story_crosscheck, story_loader
from scripts.dfm16_v12.story_crossreading import NAME, ROOT
from scripts.dfm16_v12.story_edition import package
from scripts.dfm16_v12.story_gate import collision_index, repeated_requests
from scripts.dfm16_v12.story_names import audit


def main():
    selected = []
    pins = {}
    for fresh in (False, True):
        story_crosscheck.main(fresh)
        stem = NAME + ("-fresh" if fresh else "-sentence")
        proof = ROOT / ((stem if fresh else NAME) + "-comparison.json")
        pins[proof.name] = file_hash(proof)
        keys = load(proof)["results"][stem]["remaining"]
        packets = list(rows(ROOT / f"{stem}-unwrapped-packets.jsonl"))
        group = [p for p in packets if p["id"] in keys]
        if [p["id"] for p in group] != keys:
            raise ValueError("coverage")
        selected.extend(group)
    parent = list(rows(ROOT / "bilingual-screen-15-packets.jsonl"))
    combined = parent + selected
    if (
        audit(combined, parent)["recurring"]
        or collision_index(combined)
        or repeated_requests(combined)
    ):
        raise ValueError("cross-edition collision")
    name = NAME + "-screen"
    package(name, selected, {"pins": pins})
    story_loader.main(name)


if __name__ == "__main__":
    main()
