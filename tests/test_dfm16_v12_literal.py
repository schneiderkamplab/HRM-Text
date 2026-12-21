import uuid

from scripts.dfm16_v12.tool_literal_checks import STUB, inspect, mismatch


def test_projection_units():
    desc = "Projects the population size after a specified number of years."
    args = {"current_pop": 974447, "num_years": 10, "annual_growth": 1.8}
    assert mismatch("project_population", args, 1167779, desc) == "projection"
    for rate in (1.8, 0.018):
        assert not mismatch(
            "project_population", args | {"annual_growth": rate}, 1164759, desc
        )


def test_literal():
    args = {"namespace": "nil", "name": "name"}
    key = str(uuid.uuid3(uuid.UUID(int=0), "name"))
    assert not mismatch("uuidv3_generator", args, key, "")
    assert mismatch("uuidv3_generator", args, "different", "") == "uuidv3"
    assert STUB.fullmatch("Tech Article 1")
    assert not STUB.fullmatch("Article 1 of the constitution")


def test_no_values_disclosed():
    f = {"name": "example", "arguments": {"api_key": "opaque", "keyword": "test"}}
    ms = [{"role": "assistant", "tool_calls": [{"function": f}]}]
    assert list(inspect(ms, [{"function": {"name": "example"}}])) == [
        [0, 0, "credential_field", "api_key"]
    ]


def test_token_semantics():
    from scripts.dfm16_v12.tool_literal_review import exempt

    assert exempt(
        "api.playlist", {"description": "Pagination token for additional results."}
    )
    assert exempt(
        "get_balance",
        {"description": "The token for which the balance is to be retrieved."},
    )
    assert not exempt("get_balance", {"description": "API token"})
    assert not exempt("other", {"description": ""})
