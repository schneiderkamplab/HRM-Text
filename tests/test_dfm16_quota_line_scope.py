import pytest

from scripts.dfm16_quota.line_scope import findings


@pytest.mark.parametrize(
    "reply",
    ["»Chokolade,« sagde krymmelstykkerne.", "“No,” he said.", '"Yes," she said.'],
)
def test_attribution_even_when_verbatim(reply):
    assert list(findings(reply, reply)) == ["text after quote"]


def test_repaired_reply():
    assert not list(findings("Han sagde »Chokolade!«", "»Chokolade!«"))


def test_advisory_for_free_or_repunctuated_reply():
    assert list(findings('"My turn," it said.', '"My turn."')) == ["nonliteral"]


@pytest.mark.parametrize("reply", ["““Hello!””", "»»Hej!«", '""Hello!"', "»Hej!««"])
def test_doubled_quotes_even_when_stripped_content_matches(reply):
    assert list(findings("Hello! Hej!", reply)) == ["doubled quote"]
