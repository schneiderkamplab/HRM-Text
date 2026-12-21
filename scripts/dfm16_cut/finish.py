from collections import Counter
from pathlib import Path

from dfm12.io import file_hash
from scripts.dfm16_continue import finish as old
from scripts.dfm16_cut.run import (
    HERE,
    PREV,
    ROOT,
    candidates,
    read,
    write,
)


def verify():
    manifest = PREV / "manifest.jsonl"
    if (
        file_hash(manifest)
        != "8d5928411982c4b8ba0774d13968c48d8cfde7fa5d0d712f8a446559b122080c"
    ):
        raise ValueError("parent")
    for r in read(manifest):
        if file_hash(Path(r["path"])) != r["sha256"]:
            raise ValueError(r)
    old.build.check_manifest()


def main():
    verify()
    data = list(candidates())
    seen = old.blocked()
    for p in read(PREV / "selected/edition-packets.jsonl"):
        seen.update(old.marks(p))
    ledger = list(old.reconcile(ROOT, data, (HERE / "labels.txt").resolve()))
    selected = []
    for p, r in zip(data, ledger, strict=True):
        r["action"] = old.select(r, p, seen)
        if r["action"] == "selected":
            selected.append(p)
    print(Counter(r["action"] for r in ledger), flush=True)
    write(ROOT / "ledger.jsonl", ledger)
    old.export(selected, ROOT / "selected")
    manifest = ROOT / "manifest.jsonl"
    paths = [
        PREV / "manifest.jsonl",
        *HERE.glob("*.py"),
        HERE / "labels.txt",
        *(p for p in ROOT.rglob("*") if p.is_file() and p != manifest),
    ]
    write(manifest, [{"path": str(p), "sha256": file_hash(p)} for p in sorted(paths)])


if __name__ == "__main__":
    main()
