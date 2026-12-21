from collections import Counter

import pytest

from scripts.dfm16_jury.rules import flags
from scripts.dfm16_rescue import build, delta, quality, seal


def test_missing_or_dissent():
    for votes in ([], [["accept", None]], [["reject", "accept"]]):
        assert build.eligible({}, votes) == "review-disagreement"


def test_rescue_coverage():
    if not (build.ROOT / "ledger.jsonl").exists():
        pytest.skip("local review required")
    source = build.read(build.audit.D / "selection.jsonl")
    ledger = build.read(build.ROOT / "ledger.jsonl")
    assert [r["id"] for r in ledger] == [p["id"] for p in source]
    assert len({r["family"] for r in ledger}) == 20000
    pool = {p["id"]: p for p in quality.candidates()}
    assert len(pool) == 360
    accepted = build.read(build.ROOT / "selected/edition-packets.jsonl")
    assert {p["id"] for p in accepted} == {
        r["candidate"] for r in ledger if r["action"] in ("intact", "edited")
    }
    assert Counter(p["language"] for p in accepted) == {"da": 108, "en": 193}
    assert sum("parent" in p for p in accepted) == 43
    held = {r["family"] for r in ledger if r["action"] in ("prior-hold", "evaluation")}
    assert len(held) == 608
    for p in accepted:
        assert p == pool[p["id"]]
        assert p["family"] not in held
        assert not set(flags(p)) & {"follow", "hint"}
    for lang in ("da", "en"):
        assert build.read(build.ROOT / f"stories-{lang}.jsonl") == [
            {"messages": p["messages"]} for p in accepted if p["language"] == lang
        ]


def test_no_overwrite():
    assert seal.FINAL != seal.prior.DEST
    assert delta.DEST != seal.prior.DEST
    assert seal.FINAL.name == "sampled_dfm16_quality_v2_20261217"


def test_final_edits():
    from scripts.dfm16_rescue import variety

    if not (variety.FOLDER / "ledger.jsonl").exists():
        pytest.skip("local review required")
    rows = build.read(variety.FOLDER / "ledger.jsonl")
    samples = build.read(variety.FOLDER / "selected/edition-packets.jsonl")
    assert len(rows) == len({r["family"] for r in rows}) == 20000
    assert {p["id"] for p in samples} == {
        r["candidate"] for r in rows if r["action"] in ("intact", "edited")
    }
    assert sum("revision_of" in p for p in samples) == 13
    assert sum("regnbuens farver" in p["messages"][1]["content"] for p in samples) == 3
    assert all(not set(flags(p)) & {"follow", "hint"} for p in samples)
    for lang in ("da", "en"):
        assert build.read(variety.FOLDER / f"stories-{lang}.jsonl") == [
            {"messages": p["messages"]} for p in samples if p["language"] == lang
        ]
    if (seal.ROOT / "selection.json").exists():
        seal.check_selection()


def test_development_only():
    from scripts.dfm16_rescue import japanese

    if not (japanese.DIR / "examples.jsonl").exists():
        pytest.skip("local review required")
    examples = build.read(japanese.DIR / "examples.jsonl")
    assert len(examples) == len({p["family"] for p in examples}) == 20
    assert all(r["development_only"] for r in examples)
    stories = build.read(seal.variety.FOLDER / "selected/edition-packets.jsonl")
    assert not {p["family"] for p in examples} & {p["family"] for p in stories}
