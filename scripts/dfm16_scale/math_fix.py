"""Replace verified bad workings as well as false conclusions on pinned sampled math prompts."""

import asyncio
import math
import sys
from fractions import Fraction
from unittest.mock import patch

import numpy as np

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_scale.inventory import arrays
from scripts.dfm16_scale.repairs import (
    MODELS,
    OUT,
    PROMPT,
    c,
    export,
    immutable_rows,
    verify,
    w,
)
from scripts.dfm16_scale.sentinel import text

DEST = OUT / "math-repair"


def factor(n):
    return next((i for i in range(2, math.isqrt(n) + 1) if n % i == 0), n)


def answers():
    values = [i for i in range(64, 128) if "11" not in bin(i)]
    amount = 150 * Fraction(127, 100) ** 5
    return {
        5: (
            sum(values),
            "Seven binary digits put the number between 64 and 127. Its first two bits must be 10. Listing the possibilities for the last five bits without adjacent ones gives these decimal numbers: "
            + ", ".join(map(str, values))
            + ". Their sum is 963.",
        ),
        12: (
            (-907223) % 577,
            "The consecutive multiples of 577 around 907223 are 1572 × 577 = 907044 and 1573 × 577 = 907621. Add 907621 − 907223 = 398.",
        ),
        16: (
            75 * 1313 - 25 * 1313,
            "Factor out 1313 to get (75 − 25) × 1313 = 50 × 1313 = 65650.",
        ),
        17: (
            len(range(12, 100, 6)),
            "The two-digit multiples run from 12 to 96 in steps of 6, giving (96 − 12)/6 + 1 = 15 numbers. The stated difference is inconsistent. The two averages are (12 + 96)/2 = 54 and (102 + 996)/2 = 549, so they differ by 495, not 83.",
        ),
        22: (
            sum(sum(map(int, str(i))) % 5 == 0 for i in range(100, 1000)),
            "There are 9 × 10 = 90 choices for the first two digits. Their sum determines the required remainder of the last digit modulo 5. Each remainder occurs twice among 0 through 9, so there are 90 × 2 = 180 numbers.",
        ),
        24: (
            factor(3137),
            "Since 56² = 3136, a composite 3137 would have a prime factor at most 56. Trial division by 2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47 and 53 gives no zero remainder. Thus 3137 is prime and its smallest prime factor is 3137.",
        ),
        32: (
            10,
            "Dividing every side by the positive number 3ˣ gives lengths 1, 3 and 9. These cannot form a triangle since 1 + 3 < 9. Equivalently, the Pythagorean theorem would require 1 + 9 = 81, but the left side is 10. No real x satisfies the premise, so the expression has no such value.",
        ),
        37: (
            2 + 3 + factor(945678 // 6),
            "Dividing 945678 by 2 and then 3 leaves 157613. Trial division by primes in increasing order gives 277 as the first divisor of 157613, with quotient 569. The three smallest prime factors therefore sum to 2 + 3 + 277 = 282.",
        ),
        39: (
            round(amount),
            "Each month multiplies the volume by 1.27. After five months the volume is 150 × 1.27⁵ = 495.575541105 cubic centimeters, which rounds to 496 cubic centimeters.",
        ),
        73: (
            math.prod(range(1, 20, 2)),
            "The product through 15 is 2027025. Multiply by 17 to get 34459425. For the last factor, multiply by 20 and subtract one copy: 689188500 − 34459425 = 654729075.\n\nANSWER: 654729075",
        ),
    }


def build():
    if (
        file_hash(OUT / "math-sample.jsonl")
        != "c6e03e80ff5bbfe9aeb61dd9c7c5a5c9c685a9196554ecde87ec5427893255a0"
    ):
        raise ValueError("pin")
    sample = list(rows(OUT / "math-sample.jsonl"))
    decode = text()
    data = []
    for i, (expected, answer) in answers().items():
        r = sample[i]
        a, b, x, y = r["coord"]
        q, s = decode(a, b), decode(x, y)
        if (
            digest([q, s]) != r["sha"]
            or str(expected) not in answer
            or r["issues"][0][1] not in s
        ):
            raise ValueError(i)
        q = q.split("<|turn>user\n")[1].split("<turn|>")[0]
        data.append(
            {
                "id": digest([q, answer]),
                "language": "en",
                "group": "math",
                "family": digest(q),
                "source": r["source"],
                "coord": r["coord"],
                "messages": [
                    {"role": "user", "content": q},
                    {"role": "assistant", "content": answer},
                ],
            }
        )
    return data


async def run(data):
    w.exp.ROOT = DEST
    w.exp.setup()
    immutable_rows(DEST / "inputs.jsonl", data)
    await asyncio.gather(*(w.exp.run("math", m, PROMPT, c.batch(data)) for m in MODELS))


def main():
    data = build()
    if "offline" not in sys.argv:
        asyncio.run(run(data))
    pins = {}
    with patch.object(verify, "ROOT", DEST):
        votes = {
            m: verify.verify_batch("math", m, PROMPT, c.batch(data), pins)
            for m in MODELS
        }
    keep = [p for p in data if all(votes[m][p["id"], m] == "accept" for m in MODELS)]
    print(len(keep), [i for i, p in enumerate(data) if p not in keep])
    export(keep, DEST, "math", {"pins": pins})
    sample = list(rows(OUT / "math-sample.jsonl"))
    ledger = []
    for i, p in zip(answers(), data, strict=True):
        r = sample[i]
        epochs = []
        for e in range(3):
            fields = arrays(e)
            ix = np.flatnonzero(fields[2] == r["coord"][2])
            epochs.append([int(k) for k in ix if [v[k] for v in fields] == r["coord"]])
        if r["row"] not in epochs[0]:
            raise ValueError("draw")
        ledger.append(
            {
                "coord": r["coord"],
                "source": r["source"],
                "stage": r["stage"],
                "epochs": epochs,
                "evidence": r["issues"],
                "replacement": p["id"] if p in keep else None,
            }
        )
    immutable_rows(DEST / "exclusions.jsonl", ledger)


if __name__ == "__main__":
    main()
