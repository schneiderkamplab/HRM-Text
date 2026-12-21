"""Generate restricted replacements using pinned arithmetic, never the quarantined prose."""

import ast
import gzip
import json
import re
from collections import Counter
from fractions import Fraction

from scripts.dfm16_pairs.arithmetic import compute
from scripts.dfm16_qualify.build import ROOT, D
from scripts.dfm16_v6.compact import Q, V, guard, load
from scripts.dfm16_v6.generate import SYN

TEXT = """ca|Calcula|Troba el valor de x
cs|Vypočítej|Urči hodnotu x
de|Berechne|Bestimme den Wert von x
el|Υπολόγισε|Βρες την τιμή του x
es|Calcula|Halla el valor de x
et|Arvuta|Leia x-i väärtus
fi|Laske|Ratkaise x
fo|Rokna|Finn virðið á x
fr|Calcule|Trouve la valeur de x
is|Reiknaðu|Finndu gildið á x
it|Calcola|Trova il valore di x
nb|Regn ut|Finn verdien av x
nl|Bereken|Bepaal de waarde van x
nn|Rekn ut|Finn verdien av x
pl|Oblicz|Wyznacz wartość x
pt_pt|Calcula|Determina o valor de x
ro|Calculează|Determină valoarea lui x
sv|Beräkna|Bestäm värdet på x
uk|Обчисли|Знайди значення x"""
WORDS = {k: (a, b) for k, a, b in (s.split("|") for s in TEXT.splitlines())}


def replacement(lang, ref):
    a, b = WORDS[lang]
    expression = ref["expression"]
    if not re.fullmatch(r"[0-9 ()+*/-]+", expression):
        raise ValueError(expression)
    val = compute(ast.parse(expression, mode="eval").body)
    if val != Fraction(ref["answer"]):
        raise ValueError("bad reference")
    if ref.get("type") == "linear_equation":
        p = ref["parameters"]
        if not p["coefficient"] or val * p["coefficient"] + p["offset"] != p["rhs"]:
            raise ValueError("equation")
        return f"{b}: {p['coefficient']}x + {p['offset']} = {p['rhs']}", f"x = {val}"
    return a + ": " + expression.replace("*", "×"), str(val)


def main():
    overlap = load(V, "overlap")
    m = load(D, "policy")
    w = load(Q, "withdraw")
    shards = json.loads((ROOT / "shards.json").read_text())
    seen = set()
    stats = Counter()
    with (V / "math.jsonl").open("x") as out:
        for path in sorted(SYN.glob("*.math-code.json")):
            lang = path.name.split(".")[0]
            s = next(
                s
                for s in shards
                if s["name"]
                == f"dfm12-multilingual-synthetic-{lang}__train-math-code.jsonl.gz"
            )
            card = json.loads(path.read_text())
            with gzip.open(card["metadata"]) as f, gzip.open(card["train"]) as data:
                for i, (r, original) in enumerate(
                    zip(map(json.loads, f), map(json.loads, data), strict=True)
                ):
                    j = s["left"] + i
                    if r["id"] != original["id"] or len(original["messages"]) != 2:
                        raise ValueError(j)
                    ref = r["provenance"]["reference"]
                    if not (m[j] or w[j]) or "expression" not in ref:
                        continue
                    if overlap[j]:
                        stats["overlap"] += 1
                        continue
                    prompt, answer = replacement(lang, ref)
                    key = "".join(prompt.casefold().split())
                    if key in seen:
                        stats["duplicate"] += 1
                        continue
                    seen.add(key)
                    stats[lang] += 1
                    print(
                        json.dumps(
                            {
                                "id": r["id"],
                                "start": j,
                                "end": j + 1,
                                "language": lang,
                                "kind": "math",
                                "prompt": prompt,
                                "answer": answer,
                                "expression": ref["expression"],
                                "sha": r["training_row_sha256"],
                            },
                            ensure_ascii=False,
                        ),
                        file=out,
                    )
            if j + 1 != s["right"]:
                raise ValueError(s)
    print(stats)


if __name__ == "__main__":
    guard()
    main()
