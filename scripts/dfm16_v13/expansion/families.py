"""Look for translated variants of confirmed arithmetic errors across both source groups."""

import multiprocessing as mp
import re

from dfm12.io import digest
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v13.expansion import scan
from scripts.dfm16_v13.expansion.index import OUT


def family(text):
    folded = re.sub(r"[,\s.]", "", text)
    if "268" in folded and "74" in folded and "19732" in folded:
        return "268x74"
    if "2994" in folded and "145" in folded and "179" in folded:
        return "179x145"
    if "2118760" in folded and "76335360" in folded:
        return "lottery"
    if "1332" in folded and "66600" in folded and "15" in folded:
        return "digits"
    if "32768" in folded and "32292" in folded and "576" in folded:
        return "polygons"
    if "2431" in folded and "46289" in folded:
        return "product"
    if "325925" in folded and "12075" in folded:
        return "odd"
    if "3286" in folded and "3392" in folded and "116" in folded:
        return "cubic"
    return None


def search(job):
    j, start = job
    found = []
    for i, (a, b, x, y) in enumerate(
        scan.tables[j][start : start + 20000].tolist(), start
    ):
        q = scan.decode(a, b)
        ans = scan.decode(x, y)
        groups = [family(t) for t in (q, ans.rpartition("<channel|>")[2])]
        if any(groups):
            found.append(
                {
                    "key": digest([a, b, x, y]),
                    "part": j,
                    "coord": [a, b, x, y],
                    "epochs": [int(v[i]) for v in scan.positions[j]],
                    "groups": groups,
                    "question": q,
                    "response": ans,
                }
            )
    return found


def main():
    scan.setup()
    jobs = [
        (j, start)
        for j, t in enumerate(scan.tables)
        for start in range(0, len(t), 20000)
    ]
    with mp.get_context("fork").Pool(64) as pool:
        results = []
        for i, batch in enumerate(pool.imap(search, jobs)):
            results.extend(batch)
            if i % 100 == 0:
                print(i, len(results), flush=True)
    immutable_rows(OUT / "families.jsonl", results)
    print(len(results))


if __name__ == "__main__":
    main()
