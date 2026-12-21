import pytest

from scripts.dfm16_validation.blind import MODELS
from scripts.dfm16_validation.nordic import items
from scripts.dfm16_validation.phrases import scan
from scripts.dfm16_validation.report import decision


def test_source_and_code_excluded():
    assert not list(scan("nn", "Ei bok.\n---\nJeg har ei bok."))
    assert not list(scan("fo", "```\nEg vil gerne\n```"))
    assert not list(scan("nn", "Eg har ei bestilling og ei skål til rådvelde."))


def test_candidates_preserve_context():
    assert [
        s for s, _ in scan("nn", "Eg har ein stor bestilling og ein skål til rådighet.")
    ] == ["ein stor bestilling", "ein skål", "til rådighet"]
    assert list(scan("fo", "Eg vil gerne lesa.")) == [
        ("vil gerne", "Eg vil gerne lesa.")
    ]
    assert not list(scan("fo", "Eg vil fegin lesa."))


def test_abstention_and_judge_identity():
    assert decision({"model": MODELS[2], "decision": None, "attempt": 2}) == "abstain"
    for model, attempt in [(MODELS[0], 1), (MODELS[2], 3)]:
        with pytest.raises(ValueError):
            decision({"model": model, "decision": "accept", "attempt": attempt})


def test_minimal_pairs_are_blind():
    controls = items()
    assert len({k for k, _, _ in controls}) == 60
    assert len({p["sentence"] for _, _, p in controls}) == 60
    assert sum(k.endswith("/accept") for _, k, _ in controls) == 30
    assert all(set(p) == {"sentence", "language"} for _, _, p in controls)
