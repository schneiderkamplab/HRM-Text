from scripts.dfm16_quota.source_preflight import conflicts


def test_source_overlap_scope_and_threshold():
    span = "turned the map over and began to draw the"

    def row(i, text):
        return {
            "seed_id": str(i),
            "family": str(i),
            "messages": [{"content": f"prompt {i}"}, {"content": text}],
        }

    seen = {("span", tuple(span.split()))}
    assert list(conflicts([row(0, span[:-4])], seen)) == []
    assert list(conflicts([row(1, span), row(2, span)], seen)) == [
        ("1", "registry", "span", span),
        ("2", "registry", "span", span),
        ("2", "batch", "span", span),
    ]
    assert len(seen) == 1
