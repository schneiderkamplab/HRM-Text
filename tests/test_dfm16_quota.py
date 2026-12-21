import pytest

from scripts.dfm16_cut.run import candidates, flags
from scripts.dfm16_quota.screen import ordered
from scripts.dfm16_quota.status import count


def packet(key, lang="da", n=4):
    return {
        "id": key,
        "family": key,
        "task": "title",
        "language": lang,
        "messages": [
            {"role": ("user", "assistant")[i % 2], "content": "Et lille hus"}
            for i in range(n)
        ],
    }


def test_only_count_dialogues_once():
    assert count([packet("a"), packet("b", "en", 2), packet("c", "en", 6)]) == {
        "da": 1,
        "en": 1,
    }
    with pytest.raises(ValueError):
        count([packet("a"), {**packet("b"), "family": "a"}])
    with pytest.raises(ValueError):
        count([packet("a", n=5)])


def test_interleave():
    rows = [
        packet("a"),
        packet("b"),
        packet("c", "en"),
        {**packet("d"), "task": "cause"},
    ]
    assert [p["id"] for p in ordered(rows, "da")] == ["a", "d", "b"]


def test_cut_exactness():
    batch = list(candidates())
    assert len(batch) == 16
    for p in batch:
        assert not set(flags(p)) & {"hint", "follow"}
        p["messages"][3]["content"] += "."
        assert "follow" in flags(p)


def test_rolling_out_of_order(tmp_path, monkeypatch):
    from scripts.dfm16_quota import rolling as r

    monkeypatch.setattr(r.judges, "OUT", tmp_path)
    monkeypatch.setattr(r.verify, "ROOT", tmp_path)
    jobs = [
        (tmp_path / tag, [("one", None, ["data"]), ("two", None, ["data"])], tag)
        for tag in ("reader", "logic")
    ]
    monkeypatch.setattr(r, "work", lambda: iter(jobs))
    for model in r.MODELS:
        w = r.Rolling(model)
        w.initialize()
        pending = list(iter(w.next_item, None))
        assert len(pending) == 4
        for a, row in reversed(pending):
            a.commit(
                {
                    "id": row[0],
                    "expected": None,
                    "model": model,
                    "decision": "accept",
                    "attempt": 1,
                }
            )
            w.finish_item((a, row))
        assert not w.active
        w.close()
    for j in jobs:
        assert r.s.old.build.verify_votes(*j) == {
            "one": ["accept", "accept"],
            "two": ["accept", "accept"],
        }
    w = r.Rolling(r.MODELS[0])
    w.initialize()
    assert w.next_item() is None


def test_danish_line_edits_match_review_and_hints():
    from scripts.dfm16_quota import admit, fourth

    labels = admit.notes(admit.HERE / "patch04.txt")
    originals = fourth.s.read(fourth.s.ROOT / "da.jsonl")
    rows = list(fourth.data())
    assert len(rows) == len(labels) == 42
    changed_hints = set()
    for p in rows:
        i = p["review_index"]
        original = originals[i]
        assert ("da", i) in labels
        assert p["parent"] == original["id"]
        assert p["family"] == original["family"]
        assert p["messages"] != original["messages"]
        assert not set(fourth.s.flags(p)) & {"hint", "follow"}
        if p["messages"][2] != original["messages"][2]:
            changed_hints.add(i)
            p["messages"][2] = original["messages"][2]
            assert set(fourth.s.flags(p)) & {"hint", "follow"}
    assert changed_hints == {576, 740}


def test_repair_diagnostic_blinds_final_decision_and_checks_echo():
    import json

    from scripts.dfm16_quota import admit, contrast

    drafts = contrast.s.read(contrast.c.ROOT / "da/drafts.jsonl")
    labels = admit.notes(admit.HERE / "copy-da.txt")
    items = list(contrast.build(drafts))
    assert len(items) == len(drafts) == len(labels) == 101
    echoes = []
    for i, (p, (key, expected, raw)) in enumerate(zip(drafts, items, strict=True)):
        payload = json.loads(raw)
        assert set(payload) == {"original", "finding", "revision"}
        assert key == p["id"] and expected is None
        assert payload["revision"] == [m["content"] for m in p["messages"]]
        if contrast.echo(p):
            echoes.append(i)
            assert labels["da", i][0] != "pass"
    assert len(echoes) == 10


def test_patch05_replay_and_parentage():
    from scripts.dfm16_quota import linebatch as b

    lang, folder, batch = b.build("patch05")
    labels = b.admit.notes(b.HERE / "patch05.txt")
    assert lang == "da"
    assert batch == b.s.read(folder / "drafts.jsonl")
    assert len({p["parent"] for p in batch}) == len(labels) == 60
    assert {(lang, p["review_index"]) for p in batch} == set(labels)
    for p in batch:
        assert not set(b.s.flags(p)) & {"hint", "follow"}


def test_recent_edited_shards_retain_reader_followup_and_parent():
    from scripts.dfm16_quota import linebatch as b

    seen = set()
    for tag, size in (("patch06", 26), ("patch07", 42), ("patch08", 56)):
        lang, folder, batch = b.build(tag)
        labels = b.admit.notes(b.HERE / f"{tag}.txt")
        source = b.s.read(b.s.ROOT / f"{lang}.jsonl")
        assert len(batch) == len(labels) == size
        assert batch == b.s.read(folder / "drafts.jsonl")
        for p in batch:
            i = p["review_index"]
            assert (lang, i) in labels
            assert p["parent"] == source[i]["id"]
            assert p["family"] == source[i]["family"]
            assert p["family"] not in seen
            seen.add(p["family"])
            assert p["messages"][2] == source[i]["messages"][2]
            assert not set(b.s.flags(p)) & {"hint", "follow"}


def test_paired_blind_coverage_and_distinct_repairs():
    from scripts.dfm16_quota import paired_repair as r

    decisions = r.admit.notes(r.HERE / "paired-edited.txt")
    families = set()
    for lang, size in (("da", 30), ("en", 22)):
        folder = r.test.OUT / lang
        blind = r.s.read(folder / "blind.jsonl")
        labels = r.admit.notes(r.HERE / f"paired-{lang}.txt")
        assert len(blind) == len(labels) == size
        assert set(labels) == {(lang, i) for i in range(size)}
        assert [p["id"] for p in blind] == sorted(
            {
                q["id"]
                for arm in ("plain", "examples")
                for q in r.s.read(folder / arm / "drafts.jsonl")
            }
        )
        for p in r.drafts(lang):
            i = p["review_index"]
            assert p["parent"] == blind[i]["id"]
            assert p["family"] == blind[i]["family"]
            assert p["family"] not in families
            families.add(p["family"])
            decisions.pop((lang, i))
    assert not decisions
    assert len(families) == 25


def test_fixed_requests_and_no_source_overlap():
    from scripts.dfm16_quota import anchored as a

    seeds = a.seeds()
    labels = a.s.read(a.test.OUT / "seeds.jsonl")
    assert not {p["family"] for p in seeds} & {p["family"] for p in labels}
    for lang in a.BASE:
        rows = [p for p in seeds if p["language"] == lang]
        assert len(rows) == 16
        assert a.prompt(lang).count("###") == 5
        requests = {p["id"]: p["request"] for p in rows}
        assert len({tuple(v.lower().split()[:3]) for v in requests.values()}) >= 14
        for p in a.s.read(a.OUT / lang / "write/drafts.jsonl"):
            assert p["messages"][0]["content"] == requests[p["seed_id"]]
