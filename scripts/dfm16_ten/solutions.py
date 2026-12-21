"""Reviewed arithmetic leads with independent answer keys. Indices pin the complete input."""

import asyncio
import math

import numpy as np

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_scale.repairs import PROMPT, c
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_ten.judge import ROOT, review


def answers():
    return {
        0: (
            math.prod([11, 101, 1001, 10001, 100001, 1000001, 111]) % 10**8,
            "The product is 123458023456654319754321. Taking its remainder modulo 100000000 gives the last eight digits, 19754321.",
        ),
        4: (
            sum(i * i - i + 3 for i in range(5, 79)),
            "The sum of the squares from 5 through 78 is 78 × 79 × 157 / 6 − 30 = 161209. The linear terms sum to 74 × (5 + 78) / 2 = 3071. Including the constant gives 161209 − 3071 + 3 × 74 = 158360.",
        ),
        14: (
            sum(2018 - 6 * k for k in range(1, 337)),
            "Since 10 and 1001 are coprime, the condition is that 10 raised to the power i − j is 1 modulo 1001. Now 10³ ≡ −1, so the order divides 6. The powers with exponents 1, 2 and 3 are not 1 modulo 1001, so the order is 6. For a gap of 6k there are 2018 − 6k pairs. Different pairs give different numbers because the trailing zeros determine j. Summing for k from 1 through 336 gives 336 × 2018 − 3 × 336 × 337 = 338352.",
        ),
        20: (
            1 + sum(range(1, 2021)),
            "Start with R(0) = 1. The nth line meets at most n − 1 earlier lines, so it can add at most n regions. This is attainable by arranging all pairwise crossings inside the square with no three lines concurrent. Thus R(n) = R(n − 1) + n and R(2020) = 1 + 2020 × 2021 / 2 = 2041211.",
        ),
        26: (
            math.comb(18, 9),
            "Pad each number with leading zeros to make ten digits. The digits must be nonnegative and sum to 9, so no digit can exceed 9. Arranging nine units and nine separators gives C(18, 9) = 48620 possibilities.",
        ),
        31: (
            101000 / (101 * 100**2),
            "Factor the left side as x(x − 1)²y. Substituting x = 101 gives 1010000y = 101000, so y = 0.1.",
        ),
        100: (
            (6**3 + 4**2) * 7**5,
            "The parentheses give 216 + 16 = 232. Since 7⁵ = 16807, the result is 232 × 16807 = 3899224.",
        ),
        103: (
            12**3 * 6**4 // 5184,
            "Multiplying both sides by the unknown divisor gives 5184y = 12³ × 6⁴ = 2239488. Hence y = 2239488 / 5184 = 432.",
        ),
        104: (
            474 * 537,
            "Write 215/474 = 537/x. Cross-multiplication gives 215x = 474 × 537 = 254538, so x = 254538/215.",
        ),
        108: (
            53 * 59 * 61,
            "The three smallest primes greater than 50 are 53, 59 and 61. Their product is 3127 × 61 = 190747. Any other distinct triple would increase at least one factor.",
        ),
        121: (
            99999 // 385 * 385,
            "The least common multiple is 5 × 7 × 11 = 385. Since 385 × 259 = 99715 and 385 × 260 = 100100, the largest five-digit multiple is 99715.",
        ),
        138: (
            2**8 * 3**12,
            "Collect the powers of each base. The exponent of 2 is 12 + 4 − 8 = 8, and the exponent of 3 is 16 − 4 = 12. This gives 2⁸ × 3¹² = 256 × 531441 = 136048896.",
        ),
        141: (
            2**10 * 3**9,
            "Multiply the exponents within each power to get 2¹⁰ × 3⁹ = 1024 × 19683 = 20155392.",
        ),
        152: (
            (2**9 + 4**5) * 11**8,
            "The first factor is 512 + 1024 = 1536. The second is (9 − (−2))⁸ = 11⁸ = 214358881. Their product is 329255241216.",
        ),
        163: (
            math.comb(16, 6) * math.comb(10, 5) // 2,
            "Choose six people in C(16, 6) = 8008 ways. Split the remaining ten into two groups of five in C(10, 5) / 2 = 126 ways, since swapping the two equal-sized groups gives the same division. This gives 1009008 divisions. If the two groups of five are separately labelled, the count doubles to 2018016.",
        ),
        170: (
            3**15 * 2**10,
            "The product is 14348907 × 1024 = 14693280768, which has 11 digits.",
        ),
        179: (
            np.base_repr(int("54321", 7) * int("1234", 7), 7),
            "In decimal the factors are 13539 and 466. Multiplying gives 6309174. Repeated division by 7 gives remainders 4, 4, 0, 5, 2, 4, 4, 0, 1. Reading them in reverse gives 104425044 in base 7.",
        ),
        194: (
            528**2 // 48,
            "Take 528. It lies strictly between 8³ = 512 and 8.1³ = 531.441, so its cube root is in the required interval. Also 528² = 278784 = 48 × 5808.",
        ),
        199: (
            9999 // 17 * 17,
            "The largest four-digit multiple of 17 is 17 × 588 = 9996, since 17 × 589 = 10013. It already has exactly two distinct digits, 9 and 6.",
        ),
        207: (
            2022 * 10005,
            "For zero through three appended digits, 2022 times the corresponding power of ten lies just below the block beginning with 2023. The next multiple is already beyond the block, since the block ends at most 1999 above that lower multiple. With four appended digits, the block starts at 20230000. The adjacent multiples are 2022 × 10004 = 20228088 and 2022 × 10005 = 20230110. The smallest qualifying number is 20230110.",
        ),
    }


def packet(p, q, a, l="en", t="math"):
    return {
        "id": digest([q, a]),
        "family": digest(q),
        "coord": p["coord"],
        "source": p["source"],
        "group": t,
        "language": l,
        "messages": [
            {"role": "user", "content": q},
            {"role": "assistant", "content": a},
        ],
    }


def inputs():
    path = ROOT / "check-math/input.jsonl"
    if (
        file_hash(path)
        != "d1540209fbbd9dbc98dd2497edef5fd31f409f53a4a71ae22c89e44c0e35ef8a"
    ):
        raise ValueError("input")
    data = list(rows(path))
    for i, (expected, answer) in answers().items():
        if str(expected) not in answer:
            raise ValueError(i)
        p = data[i]
        yield packet(
            p, p["question"].split("<|turn>user\n")[-1].split("<turn|>")[0], answer
        )


async def run():
    data = list(inputs())
    votes = await review(ROOT / "math-fix", c.batch(data), PROMPT)
    keep = [p for p in data if votes[p["id"]] == ["accept"] * 2]
    print(len(keep))
    immutable_rows(ROOT / "math-fix/kept.jsonl", keep)


if __name__ == "__main__":
    asyncio.run(run())
