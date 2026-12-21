from scripts.dfm16_v12.tool_collections import correct


def test_pairs_with_repeats_and_unknown_elements():
    args = {"nums": [4, 4, 5, 1, 9, 8], "target": 9}
    for pairs in ([[4, 5], [1, 8]], [[5, 4], [4, 5], [8, 1]]):
        assert correct("find_pairs_with_sum", args, pairs)
    for pairs in ([[4, 5], [9, 0], [8, 1]], [[4, 5]], [[4, 5]] * 3 + [[1, 8]]):
        assert not correct("find_pairs_with_sum", args, pairs)
    assert not correct("find_pairs_with_sum", {"nums": [1], "target": 2}, [[1, 1]])


def test_ties_and_overlap():
    for rooms in (1, 2):
        assert correct("min_meeting_rooms", {"intervals": [[0, 2], [2, 4]]}, rooms)
    assert not correct("can_attend_all_meetings", {"intervals": [[0, 3], [2, 4]]}, True)


def test_full_inputs():
    assert not correct(
        "longest_common_prefix", {"strs": ["apple", "apricot", "banana"]}, "ap"
    )
    assert correct(
        "matrix_multiply", {"matrix_a": [[2, 3]], "matrix_b": [[0], [7]]}, [[21]]
    )
    assert not correct("prime_factorization", {"number": 12}, [2, 6])
    assert correct("count_occurrences", {"lst": [1, 1]}, {"1": 2})
    assert correct("remove_duplicates", {"lst": [2, 1, 2]}, [2, 1])
    assert correct("fibonacci_numbers", {"n": 3}, [1, 1, 2])
    assert correct(
        "merge_dictionaries", {"dict1": {"x": 1}, "dict2": {"x": 2}}, {"x": 2}
    )


def test_key_collision():
    from scripts.dfm16_v12.tool_collection_review import alternative

    args = {"lst": [4, 4, 4, "4", "four"]}
    assert (
        alternative(0, "count_occurrences", args, {"4": 3, '"4"': 1, "four": 1})
        == "typed_keys"
    )
    assert (
        alternative(0, "count_occurrences", args, {"4": 2, '"4"': 1, "four": 1})
        == "hold"
    )


def test_editorial_holds_propagate_only_forward():
    from scripts.dfm16_v12.tool_editorial_patch import reasons

    data = [[1, 4, 0, 9, 1], [2, 4, 0, 9, 3], [3, 4, 0, 9, 6], [4, 4, 0, 10, 5]]
    notes = [([4, 9, 5], "inspect"), ([4, 9, 3], "hold"), ([4, 10, 3], "clear")]
    assert reasons(data, notes, {3, 4}) == [
        [],
        ["inspection"],
        ["collections", "inspection"],
        ["collections"],
    ]
