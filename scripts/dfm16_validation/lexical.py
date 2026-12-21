"""Lexical evidence is directional and never licenses a grammar judgment."""

import ctypes as c
import difflib
import json
import re
import unicodedata
from collections import Counter
from functools import lru_cache

from scripts.dfm16_pairs.controls import pairs
from scripts.dfm16_pairs.policy import read
from scripts.dfm16_pairs.review import conversations
from scripts.dfm16_validation.resources import DIR, OUT


class Dictionary:
    def __init__(self, lang):
        self.lib = c.CDLL(str(DIR / "usr/lib/x86_64-linux-gnu/libhunspell-1.7.so.0"))
        create = self.lib.Hunspell_create
        create.argtypes = [c.c_char_p, c.c_char_p]
        create.restype = c.c_void_p
        self.ptr = create(
            *(str(DIR / (lang + "." + ext)).encode() for ext in ["aff", "dic"])
        )
        if not self.ptr:
            raise ValueError(lang)
        self.lib.Hunspell_spell.argtypes = [c.c_void_p, c.c_char_p]
        self.lib.Hunspell_destroy.argtypes = [c.c_void_p]
        self.lib.Hunspell_destroy.restype = None
        self.check = lru_cache(120000)(self.spell)

    def spell(self, word):
        return bool(self.lib.Hunspell_spell(self.ptr, word.encode()))

    def close(self):
        self.check.cache_clear()
        self.lib.Hunspell_destroy(self.ptr)


def words(text):
    return re.findall(r"[^\W\d_]+", unicodedata.normalize("NFC", text))


def edits(r, d):
    a = words(r["text"])
    b = words(r["correction"])
    changes = []
    for op, i, j, k, l in difflib.SequenceMatcher(
        None, a, b, autojunk=False
    ).get_opcodes():
        if op == "equal":
            continue
        changes.append(
            [[w, d.check(w)] for w in a[i:j]]
            + [["→", None]]
            + [[w, d.check(w)] for w in b[k:l]]
        )
    return changes


def main():
    samples = list(read("samples"))
    chats = list(conversations())
    results = {}
    with (OUT / "edits.jsonl").open("w") as f, (OUT / "spell.jsonl").open("w") as g:
        for _, lang, clean, broken in pairs():
            if not (DIR / (lang + ".dic")).exists():
                continue
            d = Dictionary(lang)
            stats = Counter()
            stats["clean_covered"] = int(all(map(d.check, words(clean))))
            stats["corruption_detected"] = int(not all(map(d.check, words(broken))))
            for r in samples:
                if r["language"] != lang:
                    continue
                if r["correction"] and r["text"] != r["correction"]:
                    changes = edits(r, d)
                    if (
                        len(changes) == 1
                        and len(changes[0]) == 3
                        and changes[0][1][0] == "→"
                    ):
                        a, _, b = changes[0]
                        stats[f"{int(a[1])}_to_{int(b[1])}"] += 1
                    print(
                        json.dumps(
                            {"id": r["id"], "changes": changes}, ensure_ascii=False
                        ),
                        file=f,
                    )
            for r in chats:
                if r["language"] != lang:
                    continue
                turns = []
                for m in r["messages"]:
                    if m["role"] not in ["user", "assistant"]:
                        continue
                    s = re.sub(
                        r"```.*?```|`[^`]*`|https?://\S+",
                        " ",
                        m.get("content") or "",
                        flags=re.DOTALL,
                    )
                    ws = [w for w in words(s) if w.islower() and len(w) > 2]
                    unknown = [w for w in ws if not d.check(w)]
                    turns.append(
                        {"role": m["role"], "count": len(ws), "unknown": unknown}
                    )
                print(
                    json.dumps(
                        {"id": r["id"], "language": lang, "turns": turns},
                        ensure_ascii=False,
                    ),
                    file=g,
                )
            results[lang] = stats
            print(lang, stats, flush=True)
            d.close()
    (OUT / "dictionary.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
