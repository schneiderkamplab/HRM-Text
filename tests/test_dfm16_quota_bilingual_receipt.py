import pytest

from scripts.dfm16_quota import bilingual_receipt as pair


def test_both_streams_preserve_votes_and_inputs(monkeypatch, tmp_path):
    monkeypatch.setattr(pair.supplement, "BOOK", tmp_path)

    def stream(lang):
        def reconcile(paths, start):
            paths.append(lang)
            yield start, lang

        return reconcile

    monkeypatch.setattr(pair.source_repair, "reconcile", stream("da"))
    monkeypatch.setattr(pair.english_revision, "reconcile", stream("en"))

    def register(tag, checked):
        paths = []
        assert tag == "revised_pair_31240"
        assert list(checked(paths)) == [(31240, "da"), (31240, "en")]
        assert paths[0].name == "bilingual_receipt.py"
        assert paths[1:] == ["da", "en"]

    monkeypatch.setattr(pair.supplement, "register", register)
    pair.main(31240)


@pytest.mark.parametrize("prefix", ["revised", "english_revision"])
def test_blocks_partial_registration(monkeypatch, tmp_path, prefix):
    monkeypatch.setattr(pair.supplement, "BOOK", tmp_path)
    (tmp_path / f"{prefix}_31240").mkdir()
    monkeypatch.setattr(pair.supplement, "register", lambda tag, fn: list(fn([])))
    with pytest.raises(ValueError, match="already registered"):
        pair.main(31240)
