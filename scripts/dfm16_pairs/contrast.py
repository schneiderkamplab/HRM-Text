"""Probe the conversation rubric with matched translations, drift and word corruption."""

from scripts.dfm16_pairs.controls import pairs
from scripts.dfm16_pairs.review import conversations, run


def contrasts():
    langs = {r["language"]: r["provenance"]["language"] for r in conversations()}
    for _, lang, clean, broken in pairs():
        if lang not in langs:
            continue
        for kind, s in [
            ("clean", clean),
            ("corruption", broken),
            ("intrusion", clean + " I am reading a book."),
            ("drift", clean),
        ]:
            source = (
                "I am buying a book." if kind == "drift" else "I am reading a book."
            )
            yield (
                lang + "-" + kind,
                lang + "/" + kind,
                {
                    "language": langs[lang],
                    "messages": [
                        {
                            "role": "user",
                            "content": "Translate into "
                            + langs[lang]
                            + " only: "
                            + source,
                        },
                        {"role": "assistant", "content": s},
                    ],
                },
            )


if __name__ == "__main__":
    run(contrasts, "contrast")
