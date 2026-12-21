"""Measure remaining registered DaLA sentence matches beyond the inherited removal policy."""

import sqlite3

import numpy as np

from scripts.dfm15_audit.removal_impact import AUDIT
from scripts.dfm16_quality_candidate import intersects
from scripts.dfm16_v6.compact import V, guard, policy


def main():
    db = sqlite3.connect(
        (AUDIT / "evidence.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )
    records = list(
        db.execute(
            """select distinct s.start,s.stop from field f join item i on i.id=f.item_id cross join occurrence o indexed by occurrence_group on o.group_id=f.group_id join span s on s.id=o.span_id where i.task like '%dala%' and o.method in ('text','token')"""
        )
    )
    if not records:
        raise ValueError("no registry spans")
    a = np.array(sorted(records), dtype=np.uint64)
    keep = ~intersects(a[:, 0], a[:, 1] - a[:, 0], policy().T.copy())
    print(len(a), keep.sum(), flush=True)
    np.save(V / "extra-dala.npy", a[keep])


if __name__ == "__main__":
    guard()
    main()
