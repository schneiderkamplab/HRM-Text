from scripts.dfm16_quota import reserve_screen as screen


def test_reserve_covers_both_axes_and_partial_batches(tmp_path, monkeypatch):
    monkeypatch.setattr(screen, "ROOT", tmp_path)
    decks = {
        lang: [
            {"id": f"{lang}-{i}", "messages": [{"content": str(i)}] * 4}
            for i in range(size)
        ]
        for lang, size in (("da", 257), ("en", 2))
    }
    streams = []
    for model in screen.r.MODELS:
        worker = screen.ReserveScreen(model, decks)
        worker.initialize()
        streams.append(list(worker.axes))
    assert streams[0] == streams[1]
    result = {
        str(axis.relative_to(tmp_path)): [k for k, _, _ in items]
        for axis, items, _ in streams[0]
    }
    assert len(result) == 6
    for lang, deck in decks.items():
        for axis in ("logic", "idiom" if lang == "da" else "reader"):
            assert [
                key
                for path, ids in result.items()
                if path.endswith(f"-{lang}/{axis}")
                for key in ids
            ] == [item["id"] for item in deck]
