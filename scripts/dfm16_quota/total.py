"""Cross-check disjoint local supplements against v2 and each other."""

from scripts.dfm16_quota import account as a
from scripts.dfm16_quota.screen import old

PINS = {
    "00000-da+editorial-01": "c06fd2bed2ebdf721d11016d7b4eb524be41f0889770447b0ec3633987d6202d",
    "00000-en": "44e9ff78a5ac120d097f4a88b97195f94cc51698eddf48d65555994f1aa76998",
}


def current():
    data = a.current()
    seen = old.blocked()
    for p in data:
        seen.update(old.marks(p))
    for folder, pin in PINS.items():
        path = a.ROOT / "admitted" / folder
        packets = a.checked(path, pin)
        if [
            r["id"] for r in a.read(path / "ledger.jsonl") if r["action"] == "selected"
        ] != [p["id"] for p in packets]:
            raise ValueError("ledger")
        for p in packets:
            marks = old.marks(p)
            if marks & seen:
                raise ValueError(p["id"])
            data.append(p)
            seen.update(marks)
    a.count(data)
    return data


if __name__ == "__main__":
    data = current()
    for lang, n in a.count(data).items():
        print(lang, n, "remaining", a.TARGET - n)
