from scripts.dfm16_quota.diversity import name_sources


def test_name_sources():
    rows = [
        {"messages": [{"content": turn} for turn in turns]}
        for turns in [
            ("Om Mads", "Mads og Mads' hund", "Mads", "Mads"),
            ("Om Madsen", "Mads gik hjem."),
            ("En hund", "Madsen gik hjem.", "Mads"),
            ("Mads", "Han gik hjem."),
        ]
    ]
    assert name_sources(rows, "Mads") == {"rows": 4, "prompt": 1, "incidental": 1}
