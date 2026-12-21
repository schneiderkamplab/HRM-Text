import json

from scripts.dfm16_v12.tool_placeholders import findings


def test_missing_deliverables_and_turn_boundaries():
    url = "https://example.com/tile.png"
    tile = {"role": "tool", "content": json.dumps({"results": {"tile_url": url}})}
    reply = {"role": "assistant", "content": "Here it is"}
    assert not list(findings([tile]))
    assert not list(findings([tile, reply | {"content": url}]))
    assert not list(findings([tile, {"role": "user"}, reply]))
    assert next(findings([tile, reply]))[1] == "tile_not_returned"


def test_placeholder_types():
    data = {
        "boundary": "Houston city boundary coordinates...",
        "image": "data:image/png;base64,...",
        "excerpt": "Once upon a time...",
        "url": "https://example.com/…",
    }
    flags = list(findings([{"role": "tool", "content": json.dumps(data)}]))
    assert [r[1] for r in flags] == [
        "boundary_placeholder",
        "truncated_data_uri",
        "elliptical_url",
    ]
