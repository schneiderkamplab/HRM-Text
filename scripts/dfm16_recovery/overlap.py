"""Locate every packet intersecting a benchmark match in the failed preview."""

from unittest.mock import patch

import numpy as np

from dfm12.io import load, rows
from scripts.dfm16_recovery.fo import OUT
from scripts.dfm16_ten.edition import edition, immutable


def main():
    second = (OUT / "fo/overlap.json").exists()
    folder = OUT / ("fo/verified" if second else "fo/candidate")
    ex = edition.ex
    info = load(ex.DEST / "metadata.json")["tokenizer_info"].copy()
    info["chat_template_path"] = str(ex.DEST / "chat_template.jinja")
    renderer = ex.Renderer(info)
    with patch.object(ex.admit, "OUT", folder):
        hits = ex.admit.scan()
    buf = []
    bad = []
    for p in rows(folder / "edition-packets.jsonl"):
        start = len(buf)
        for q, a in ex.story_loader.verify_turns(p["messages"], renderer):
            buf.extend(q + a)
        if any(start <= r and len(buf) > l for l, r in hits):
            print(p["id"], p["reference"])
            bad.append(p["id"])
    assert np.array_equal(buf, np.load(folder / "tokens.suffix.npy"))
    immutable(
        OUT / ("fo/overlap2.json" if second else "fo/overlap.json"),
        {"hits": hits, "bad": bad},
    )


if __name__ == "__main__":
    main()
