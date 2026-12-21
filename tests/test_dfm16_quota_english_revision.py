import pytest

from dfm12.io import digest
from scripts.dfm16_quota.english_revision import check_seed
from scripts.dfm16_ten.source import unpack


def example():
    story = "The king and queen played cards in the garden all afternoon. When the sun went down, their little dog took the last card and hid it under the kitchen table."
    seed = {
        "language": "en",
        "id": "en-30152",
        "family": digest(story),
        "source": "test",
        "task": "detail",
        "seed": story,
    }
    row = unpack(
        seed,
        "edit",
        f"Tell me a story about a dog.\n###\n{story}\n###\nWhere did the card go?\n###\nUnder the kitchen table.",
        "assistant-editor",
    )
    return seed, row


def test_recheck_original_english_source():
    seed, row = example()
    check_seed(seed, row)
    row["messages"][1]["content"] = "Seven sparrows hopped between bushes. " * 9
    with pytest.raises(ValueError, match="source or format"):
        check_seed(seed, row)


@pytest.mark.parametrize("field", ["id", "language", "family", "seed"])
def test_changed_source(field):
    seed, row = example()
    with pytest.raises(ValueError, match="seed mismatch"):
        check_seed({**seed, field: "different"}, row)
