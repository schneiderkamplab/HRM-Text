"""Run v5's exact CPU packing and loader checks in the isolated v6 directory."""

import json
import shutil
import sys

import numpy as np

from scripts.dfm16_qualify import pack
from scripts.dfm16_v6.compact import OUT, V5, V, digest, guard, load, policy


def storage():
    from split_tokens import SplitTokens

    receipt = json.loads((OUT / "token-blocks.json").read_text())
    if receipt["retained_tokens"] != 296679337414 - int(
        np.diff(policy()).sum()
    ) or not np.array_equal(load(OUT, "removal-intervals"), policy()):
        raise ValueError("compaction")
    if (OUT / "tokens.npy").exists():
        if (OUT / "tokens.base.npy").exists():
            raise ValueError("ambiguous backing")
        (OUT / "tokens.npy").rename(OUT / "tokens.base.npy")
    if not (OUT / "chat_template.jinja").exists():
        shutil.copyfile(V5 / "chat_template.jinja", OUT / "chat_template.jinja")
    if digest(OUT / "chat_template.jinja") != digest(V5 / "chat_template.jinja"):
        raise ValueError("template")
    t = SplitTokens(OUT)
    if not np.array_equal(
        t.suffix[: len(load(V5, "tokens.suffix"))], load(V5, "tokens.suffix")
    ):
        raise ValueError("v5 suffix")


if __name__ == "__main__":
    guard()
    if sys.argv[1] == "loader":
        from scripts.dfm16_qualify import loader

        storage()
        loader.OUT = OUT
        loader.Q = V
        loader.main()
    else:
        e = int(sys.argv[1])
        if not (OUT / f"epoch_{e}" / "review.json").exists():
            raise ValueError("epoch incomplete")
        pack.OUT = OUT
        pack.Q = V
        pack.main(e)
