"""Look for original and edited Faroese passages in the pre-existing suffix."""

from multiprocessing import get_context

from dfm12.io import load, rows
from scripts.dfm16_final.overlap import FO, PRIOR, ROOT, array, norm, patterns
from scripts.dfm16_scale.backing import TOKENIZER, Tokenizer
from scripts.dfm16_story_calibration import immutable

CHUNK = 65536


def matches(i):
    s = tok.decode(tokens[i : i + CHUNK + 4096].tolist(), skip_special_tokens=False)
    return {k for _, keys in machine.iter(norm(s)) for k in keys}


def main():
    global tok, tokens, machine
    tok = Tokenizer.from_file(str(TOKENIZER))
    tokens = array(PRIOR, "tokens.suffix")
    ids = {r["id"] for r in rows(ROOT / "choices.jsonl") if r["action"] == "swap"}
    machine = patterns([r for r in rows(FO) if r["id"] in ids])
    if len(ids) != 1467:
        raise ValueError("coverage")
    hits = set()
    with get_context("fork").Pool(12) as pool:
        for batch in pool.imap_unordered(
            matches, range(0, len(tokens), CHUNK), chunksize=8
        ):
            hits.update(batch)
    print(len(hits), sorted(hits)[:4])
    if hits:
        raise ValueError("inherited suffix")
    immutable(
        ROOT / "suffix.json",
        {
            "hits": 0,
            "passages": len(ids),
            "tokens": len(tokens),
            "prior": load(PRIOR / "tokens.parts.json")["suffix_sha256"],
        },
    )


if __name__ == "__main__":
    main()
