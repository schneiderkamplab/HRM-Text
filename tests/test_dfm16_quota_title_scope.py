from scripts.dfm16_quota.title_scope import scope


def test_title_only_preserves_other_turns():
    original = [
        {"content": s} for s in ("Write “Stars”", "Look up.", "Repeat it", "Look up.")
    ]
    for prefix in ("Stars. ", "Stars — ", "Stars\n\n"):
        edited = [original[0], {"content": prefix + "Look up."}, *original[2:]]
        assert scope(original, edited) == "title_only"
        assert scope(original, edited[:-1] + [{"content": "Look!"}]) == "other"
    for story in ("Stars — Look up!", "Star. Look up.", "Look up."):
        assert (
            scope(original, [original[0], {"content": story}, *original[2:]]) == "other"
        )
