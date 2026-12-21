"""Individually adjudicated false conclusions. Model votes are diagnostic only."""

import math
from fractions import Fraction as F
from itertools import permutations

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v13.expansion import scan
from scripts.dfm16_v13.expansion.index import OUT
from scripts.dfm16_v13.locate import arrays


def adjudicated():
    def g(x):
        return x * x + x * x / (1 - x * x)

    return {
        "families": {
            0: ("76335360", math.comb(50, 5) * 36, "lottery choices"),
            1: (
                "66600",
                sum(100 * a + 10 * b + c for a, b, c in permutations(range(1, 6), 3)),
                "distinct digits",
            ),
            2: ("179", F(29940, 145), "false premise, quotient"),
            3: (
                "268",
                F(19732, 74),
                "conflicting premise, claimed factor fails substitution",
            ),
            4: ("29.94", F("17.9") * F("1.45"), "false premise, dividend"),
            7: (
                "3392",
                31**3 - 28 * 31**2 + 13 * 31 + 116,
                "sum of squares is 49 minus 18",
            ),
            18: ("1.9732", F("2.68") * F(".74"), "Thai scaled product"),
            19: ("1.9732", F("2.68") * F(".74"), "Vietnamese scaled product"),
            20: (
                "32292",
                sum(math.comb(15, n) for n in range(4, 16)),
                "convex polygons",
            ),
            21: ("9,451,825", math.prod(range(21, 30, 2)), "odd factors"),
            22: ("46289", 11 * 13 * 17 * 19, "factors coprime to six"),
            23: (
                "32292",
                32768 - 576,
                "incorrect stated subtraction regardless of geometry",
            ),
            24: (
                "2994",
                179 * F("14.5"),
                "false premise, first equation fixes dividend",
            ),
            28: ("1.9732", F("2.68") * F(".74"), "Finnish scaled product"),
            29: ("17.9", F("29.94") / F("1.45"), "false premise, quotient"),
            31: ("0.179", F("29.94") * F("1.45"), "false premise, product"),
            32: ("1.45", F("29.94") / F("17.9"), "false premise, divisor"),
            33: ("29.94", F("17.9") * F("1.45"), "false premise, dividend"),
            34: ("179", F(29940, 145), "false premise, quotient"),
        },
        "packets": {
            3: ("140", math.comb(10, 4) - math.comb(8, 2), "forbidden pair"),
            96: ("36", 52 * 10 - 42 * 12, "annual parking savings"),
            837: ("504", 1000 - 9 * 8 * 7, "complement of distinct digits"),
            2628: ("5400", 300 * 18 * 2, "two charges each month"),
            2835: (
                r"\frac{761035289}{380151520}",
                g(g(F(3, 4))),
                "composition with incorrect numerator and denominator",
            ),
            2844: (
                "4432387114525328",
                math.lcm(123456, 654321, 987654),
                "wrong least common multiple",
            ),
            2863: (
                "17.063232421875",
                F(559130, 32768),
                "incorrect evaluation of the stated final ratio",
            ),
        },
    }


def expanded():
    notes = adjudicated()
    notes["packets"].update(
        {
            210: ("100", 12 * 95 - 4 * 160, "calories per hour"),
            715: ("70,574", sum(range(7, 1000, 7)), "sum of multiples"),
            1410: (
                "201,599,999,744,000",
                45 * math.factorial(8) * 111111111,
                "digit permutations",
            ),
            2649: ("109610147", math.lcm(10201, 10747), "least common multiple"),
            2651: ("17180702705", 17**4 + 4**17, "nested operation"),
            2657: ("3280472195", 45 * 9**4 * 11111, "sum without zero digits"),
            2660: (
                "1120",
                550 + 670,
                "incorrect final addition even taking fractional songs literally",
            ),
            2677: (
                "10444",
                sum(i * i for i in range(1, 32)) + 4 * 32,
                "500 sequence terms",
            ),
            2727: (
                r"-\frac{3949}{30}",
                F(5040 - (24 * 6) ** 2, 120),
                "factorial expression",
            ),
            2741: (
                "32200",
                sum(math.comb(15, k) for k in range(4, 16)),
                "convex polygons",
            ),
            2787: (
                "27196",
                9 * 9 * 8 * 7 * 6 - 120,
                "distinct digits with an even digit",
            ),
            2819: (
                "3065086194031",
                (9**3 + 3 * 9 * 10**2) * 19**7,
                "even final triple",
            ),
        }
    )
    return notes


def build(decisions=adjudicated):
    pins = {
        "families": "a5c58fe496a22d6d856d63f88f0651792494e7fff59010db174e743e34033069",
        "packets": "f707c50faa0c4e804d32f17026ae24bf89d22c2c211c0f624fb289d34bd0537a",
    }
    for k, h in pins.items():
        if file_hash(OUT / f"{k}.jsonl") != h:
            raise ValueError("review drift")
    scan.setup()
    epochs = [arrays(12, e) for e in range(3)]
    problems = list(rows(OUT / "findings.jsonl"))
    selected = []
    for group, notes in decisions().items():
        for i, p in enumerate(rows(OUT / f"{group}.jsonl")):
            if i not in notes:
                continue
            bad, expected, reason = notes[i]
            actual = (
                F(761035289, 380151520)
                if bad.startswith("\\")
                else F(-3949, 30)
                if bad == r"-\frac{3949}{30}"
                else F(bad.replace(",", ""))
            )
            if (
                actual == expected
                or bad not in p["response"].rpartition("<channel|>")[2][-180:]
            ):
                raise ValueError((group, i))
            r = problems[i] if group == "packets" else p
            a, b, x, y = r["coord"]
            if p["question"] != scan.decode(a, b) or p["response"] != scan.decode(x, y):
                raise ValueError("decode")
            j = r["part"]
            slot = scan.tables[j][:, 2].searchsorted(x)
            if list(scan.tables[j][slot]) != r["coord"]:
                raise ValueError("index")
            for e, pos in enumerate(r["epochs"]):
                if [v[pos] for v in epochs[e]] != r["coord"] or scan.positions[j][e][
                    slot
                ] != pos:
                    raise ValueError("epoch")
            selected.append(
                {
                    "id": digest(r["coord"]),
                    "coord": r["coord"],
                    "epochs": r["epochs"],
                    "source": load(OUT / "index.json")["ranges"][j][0],
                    "evidence": [group, i],
                    "claim": bad,
                    "expected_rational": str(expected),
                    "issue": reason,
                }
            )
    if len({r["id"] for r in selected}) != sum(map(len, decisions().values())):
        raise ValueError("coverage")
    return selected


def main(decisions=adjudicated, name="exclusions"):
    data = build(decisions)
    immutable_rows(OUT / f"{name}.jsonl", data)
    report = {
        "training_ready": False,
        "rows": len(data),
        "tokens": sum(r["coord"][1] + r["coord"][3] for r in data),
        "labels": sum(r["coord"][3] for r in data),
        "exclusions": file_hash(OUT / f"{name}.jsonl"),
    }
    print(report)
    immutable(OUT / f"{name}.json", report)


if __name__ == "__main__":
    main()
