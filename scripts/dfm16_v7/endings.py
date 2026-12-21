"""Decode tokenization-dependent call prefixes and count retained native endings."""

import json
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_v7.census import BASE, LOG, V, load


def main():
    t = load(V, "targets")
    b = load(V, "boundary")
    m = (b != 0) & ~np.isin(
        t[:, 0], np.r_[load(V, "holds")["k"], load(V, "changes")[:, 0]]
    )
    base = load(BASE, "tokens.base")
    keys = load(LOG / "eligibility", "keys")[t[m, 0]]
    flags = b[m]
    x, y = keys[:, 2:].T
    ends = base[x + y - 1]
    result = Counter(zip(flags.tolist(), ends.tolist()))
    print(result, flush=True)
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    invalid = []
    for (_, _, x, y), k in zip(keys[flags == 2], t[m, 0][flags == 2], strict=True):
        text = tok.decode(base[x : x + y].tolist(), skip_special_tokens=False)
        if (
            text.count("<|tool_call>") != text.count("<|tool_call>call:")
            or text.count("<|tool_call>") != text.count("<tool_call|>")
            or not text.endswith("<tool_call|><|tool_response>")
        ):
            invalid.append(int(k))
    print(len(invalid))
    (V / "endings.json").write_text(
        json.dumps(
            {
                "prefix_exceptions": invalid,
                "counts": [[i, j, n] for (i, j), n in result.items()],
            }
        )
    )


if __name__ == "__main__":
    main()
