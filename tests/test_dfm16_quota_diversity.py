from scripts.dfm16_quota.diversity import summary


def test_name_counts_are_per_dialogue_and_ignore_followup():
    def row(*turns):
        return {"language": "da", "messages": [{"content": s} for s in turns]}

    data = [
        row("Mads’ cykel", "Ida så Mads og Mads så Ida.", "Alma", "Alma"),
        row("Madsen", "Idas hus", "Elias", "Lukas"),
        row("Mads", "Ida"),
    ]
    result = summary(data, "da")
    assert result["rows"] == 2
    assert result["any_tracked_name"] == 1
    assert result["name_mentions"] == {
        "Mads": 1,
        "Ida": 1,
        "Alma": 0,
        "Elias": 0,
        "Lukas": 0,
    }
    assert summary(data, "en")["any_tracked_name"] == 0
