"""Additional verified errors identified by inspecting surrounding solution steps."""

import asyncio
import math

from dfm12.io import rows
from scripts.dfm16_ten.solutions import (
    PROMPT,
    ROOT,
    answers,
    c,
    immutable_rows,
    inputs,
    packet,
    review,
)

EXTRA = [
    1,
    35,
    49,
    52,
    63,
    76,
    110,
    114,
    122,
    129,
    132,
    137,
    155,
    164,
    166,
    180,
    181,
    186,
    190,
    357,
    358,
    359,
]


def more():
    common = "The greatest common divisor uses the smaller shared exponents, giving 2² × 3² = 36. The least common multiple uses the larger exponents, giving 2⁴ × 3² × 11 × 13 = 20592. Multiplying gives 36 × 20592 = 741312."
    return {
        110: (
            math.comb(20, 15) * 2**15 * 3**5,
            "Choose 15 of the 20 factors to contribute 2x and take 3 from the remaining five. The coefficient is C(20,15) × 2¹⁵ × 3⁵ = 15504 × 32768 × 243 = 123452522496.",
        ),
        122: (
            1600 * 625,
            "The product must be less than 10000 × 1000 = 10000000, so it has at most seven digits. This is possible because 1600 × 625 = 1000000 = 1000². The maximum is seven digits.",
        ),
        132: (
            15 * 27 * 23 * 11,
            "First multiply 15 × 27 = 405. Then 405 × 23 = 9315 and 9315 × 11 = 102465.",
        ),
        155: (
            sum(n * n for n in range(1, 51)) * sum(n**3 for n in range(1, 51)) % 100,
            "The sum of squares is 50 × 51 × 101 / 6 = 42925. The sum of cubes is (50 × 51 / 2)² = 1625625. Both end in 25, so the last two digits of the product are those of 25 × 25 = 625, namely 25.",
        ),
        180: (
            f"{0xA23B * 0xB3A2:X}",
            "In decimal the factors are 41531 and 45986. The product is 1909844566, which in hexadecimal is 71D5EA56. Padded to 16 hexadecimal digits, it is 0000000071D5EA56.",
        ),
        186: (36 * 20592, common),
        190: (
            round(
                math.comb(13, 2)
                * math.comb(39, 3)
                / (math.comb(52, 5) - math.comb(39, 5)),
                3,
            ),
            "Exclude the hands with no hearts. There are C(52,5) − C(39,5) = 2023203 remaining hands, of which C(13,2) × C(39,3) = 78 × 9139 = 712842 contain exactly two hearts. The conditional probability is 712842 / 2023203, or 0.352 to the nearest thousandth.",
        ),
        359: (36 * 20592, common + "\n\nANSWER: 741312"),
    }


async def main():
    list(inputs())
    a = list(rows(ROOT / "check-math/input.jsonl"))
    data = []
    for i, (expected, answer) in more().items():
        if str(expected) not in answer:
            raise ValueError(i)
        p = a[i]
        data.append(
            packet(
                p, p["question"].split("<|turn>user\n")[-1].split("<turn|>")[0], answer
            )
        )
    votes = await review(ROOT / "more-math", c.batch(data), PROMPT)
    keep = [p for p in data if votes[p["id"]] == ["accept"] * 2]
    print(len(keep))
    immutable_rows(ROOT / "more-math/kept.jsonl", keep)
    immutable_rows(ROOT / "math-holds.jsonl", [a[i] for i in [*answers(), *EXTRA]])


if __name__ == "__main__":
    asyncio.run(main())
