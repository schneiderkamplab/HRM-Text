"""Replace only the earlier v13 writing slice and withdraw evidence-bound defective draws."""

import csv

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_scale.inventory import BASE, OUT, T, array, arrays
from scripts.dfm16_story_calibration import immutable, immutable_rows

AUDIT = BASE / "scale-trial-01"
DEST = BASE / "sampled_dfm16_scale_trial01"
WRITING = BASE / "v13/writing-03"
PARENT = BASE / "v13/trial-02"


def preflight():
    receipt = load(OUT / "exclusions.json")
    if receipt["trial"] != file_hash(PARENT / "checked.json") or receipt[
        "ledger"
    ] != file_hash(OUT / "exclusions.jsonl"):
        raise ValueError("parent")
    if file_hash(PARENT / "trial.json") != load(PARENT / "checked.json")["trial"]:
        raise ValueError("trial")
    rows0 = list(rows(OUT / "exclusions.jsonl"))
    details = load(WRITING / "bilingual-02-render.json")["targets"]
    parts = load(T / "tokens.parts.json")
    old = array(WRITING, "tokens.suffix")
    cut = parts["base_length"] + parts["suffix_length"] - len(old)
    if not np.array_equal(old, array(T, "tokens.suffix")[-len(old) :]):
        raise ValueError("writing")
    for e in range(3):
        path = T / f"epoch_{e}"
        report = load(path / "review.json")
        fields = arrays(e)
        positions = np.flatnonzero(fields[0] >= cut)
        order = positions[np.argsort(fields[0][positions])]
        expected = np.array([[cut + a, b, cut + a + b, y] for _, _, a, b, y in details])
        if not np.array_equal(expected, np.column_stack([f[order] for f in fields])):
            raise ValueError("prior")
        excluded = array(OUT, f"excluded-{e}")
        if file_hash(OUT / f"excluded-{e}.npy") != receipt["epochs"][e]["ranks"]:
            raise ValueError("ranks")
        remove = np.sort(np.r_[excluded, positions])
        if (
            np.any(np.diff(remove) <= 0)
            or np.intersect1d(array(path, "insertions")[:, 0], remove).size
        ):
            raise ValueError("overlap")
        ledger = sorted((i, r) for r in rows0 for i in r["epochs"][e])
        if not np.array_equal(excluded, [i for i, r in ledger]) or not np.array_equal(
            np.column_stack([f[excluded] for f in fields]),
            [r["coord"] for i, r in ledger],
        ):
            raise ValueError("source binding")
        with (path / "inventory.csv").open() as f:
            reader = csv.reader(f)
            header = next(reader)
            inventory = {(r[0], r[1]): r for r in reader if r[0] != "v13-editorial"}
        for _, r in ledger:
            row = inventory[r["stage"], r["source"]]
            _, b, _, y = r["coord"]
            for j, n in enumerate([1, b + y, y], 2):
                count = int(row[j]) - n
                if count < 0:
                    raise ValueError(row)
                row[j] = str(count)
        totals = [sum(int(r[i]) for r in inventory.values()) for i in (2, 3, 4)]
        b, y = [int(fields[i][remove].sum()) for i in (1, 3)]
        if totals != [
            report["rows"] - len(remove),
            report["tokens"] - b - y,
            report["response_tokens"] - y,
        ]:
            raise ValueError("inventory")
        p = OUT / f"removed-{e}.npy"
        if not p.exists():
            np.save(p, remove)
        if not np.array_equal(np.load(p), remove):
            raise ValueError("changed")
        immutable_rows(OUT / f"remaining-{e}.jsonl", [header, *inventory.values()])
        print(e, len(remove), totals)
    immutable(
        OUT / "preflight.json",
        {
            "training_ready": False,
            "trial": receipt["trial"],
            "cut": cut,
            "ledger": receipt["ledger"],
            "pins": {
                p.name: file_hash(p)
                for e in range(3)
                for p in (OUT / f"remaining-{e}.jsonl", OUT / f"removed-{e}.npy")
            },
        },
    )


if __name__ == "__main__":
    preflight()
