import json

import numpy as np
import pytest

from scripts.dfm16_v12.dala import sample
from scripts.dfm16_v12.story_compare import assemble
from scripts.dfm16_v12.story_review import parse
from scripts.dfm16_v12.story_sources import normalized


def test_family():
    assert normalized("En blå sø!") == normalized("EN BLÅ SØ")
    assert normalized("En blå sø!") != normalized("En blå ø!")


def test_grounding():
    raw = json.dumps({"user": "Who?", "answer": "Bo", "evidence": "Bo ran."})
    assert parse("```json\n" + raw + "\n```", "qa", "Bo ran.", 0)["fenced"]
    with pytest.raises(ValueError):
        assemble(raw, "qa", "Bo walked.", 0)
    with pytest.raises(ValueError):
        parse(raw + raw, "qa", "Bo ran.", 0)


def test_revisions():
    obj = {
        "user": "Story",
        "answer": "Snow fell. A fox ran.",
        "edits": [
            {"user": "Add colour", "old": "A fox", "new": "A red fox"},
            {"user": "Make it grey", "old": "red", "new": "grey"},
        ],
    }
    result = assemble(json.dumps(obj), "revision", "", 2)
    assert [r["content"] for r in result[1::2]] == [
        "Snow fell. A fox ran.",
        "Snow fell. A red fox ran.",
        "Snow fell. A grey fox ran.",
    ]
    for old in ("A fox", "", " "):
        obj["edits"][1]["old"] = old
        with pytest.raises(ValueError):
            assemble(json.dumps(obj), "revision", "", 2)


def test_edit_strata():
    ids = np.arange(201)
    chosen = list(sample(ids, np.sign(ids - 1), np.random.default_rng(42)))
    assert len(set(chosen)) == 100
    assert {0, 1} <= set(chosen)


def test_revised_undo_keeps_unrelated_edits():
    from scripts.dfm16_v12.story_development import revise

    first = json.dumps(
        {"user": "Write about a ship.", "answer": "A ship sailed. It docked."}
    )
    edits = [
        {"user": "Add colour", "old": "A ship", "new": "A blue ship"},
        {"user": "Darken it", "old": "A blue ship", "new": "A navy ship"},
        {"user": "Add time", "old": "It docked.", "new": "It docked at noon."},
    ]
    packets = revise(first, json.dumps({"edits": edits}), 4)
    assert (
        packets["messages"][-1]["content"] == "A blue ship sailed. It docked at noon."
    )
    edits[1]["old"] = "It docked."
    with pytest.raises(ValueError, match="dependency"):
        revise(first, json.dumps({"edits": edits}), 4)


def test_control_counts_and_uncertainty():
    from scripts.dfm16_v12.story_controls import controls, rates

    for lang in ("da", "en"):
        items = controls(lang)
        assert len({key for key, _, _ in items}) == 80
        result = rates(items, {key: label for key, label, _ in items})
        assert result["reject"]["total"] == 40
        assert result["reject"]["ci95"][1] > 0.05
        for (_, _, clean), (_, _, bad) in zip(items[::2], items[1::2], strict=True):
            assert clean["messages"][:-1] == bad["messages"][:-1]
            assert clean["messages"][-1] != bad["messages"][-1]


def test_schema_guard():
    from scripts.dfm16_v12.schema_repair import fix

    schema = {
        "type": "object",
        "properties": {"itemCount": {"type": "integer", "minimum": 1}},
    }
    assert fix({"item_count": "12"}, schema) == {"itemCount": 12}
    for args in (
        {"item_count": "01"},
        {"item_count": 0},
        {"itemCount": 2, "item_count": 3},
        {"items": 1},
    ):
        with pytest.raises(ValueError):
            fix(args, schema)


def test_only_gemma_reviewers():
    from scripts.dfm16_v12.story_sources import MODELS

    assert MODELS == ("gemma-4-31b", "gemma-4-26b-a4b")


def test_single_source():
    from scripts.dfm16_v12.story_repair import append_once

    source = "Et hus.\nEn sø."
    expected = "Fortæl.\n\n" + source
    assert append_once("Fortæl.", source) == expected
    assert append_once("Fortæl. Seed: Et hus. En sø.", source) == expected
    for bad in (source, source + " Forklar.", expected + source):
        with pytest.raises(ValueError):
            append_once(bad, source)


def test_distribution_counts_documents():
    from scripts.dfm16_v12.story_diversity import distribution

    phrase = "på tur med en ø"
    counts = distribution([phrase + " " + phrase, phrase.upper()])
    assert dict(counts["five_word_document_counts"])[phrase] == 2


def test_schema_proposal():
    from scripts.dfm16_v12.schema_repair import fix

    schema = {"properties": {"a_b": {"type": "integer"}}}
    assert fix({"a-b": "7"}, schema) == {"a_b": 7}
    for bad in ({"ab": "07"}, {"a_b": 1, "ab": 2}, {"ab": True}):
        with pytest.raises(ValueError):
            fix(bad, schema)


def test_review_coverage(tmp_path):
    from scripts.dfm16_v12.audit_results import votes

    path = tmp_path / "reviews.jsonl"
    row = json.dumps({"id": "a", "model": "m", "attempt": 2, "decision": None}) + "\n"
    path.write_text(row)
    assert votes(path, "m", {"a"}) == {"a": "unresolved"}
    with pytest.raises(ValueError):
        votes(path, "m", {"a", "b"})
    path.write_text(row * 2)
    with pytest.raises(ValueError):
        votes(path, "m", {"a"})


def test_voice_grades_independent():
    from scripts.dfm16_v12.voice_report import summarize

    labels = {"a": {"task": "clear", "naturalness": "borderline", "evidence": "calque"}}
    result = summarize([{"id": "a", "decision": "A story."}], labels)
    assert result["clear_both_within_length"] == 0
    assert result["task"]["clear"] == 1
    assert result["naturalness"]["borderline"] == 1


def test_shared_details_exclude_prompt():
    from scripts.dfm16_v12.voice_overlap import shared

    text = "Lise tog på tur med Søren."
    flags = shared(text, text, "Lise tog på tur")
    assert flags["capitalized"] == ["søren"]
    assert "lise tog på tur" not in flags["phrases"]
    assert "på tur med søren" in flags["phrases"]


def test_argument_evidence_prior_only():
    from scripts.dfm16_v12.argument_evidence import flags

    schema = {"properties": {"limit": {"default": 20}}}
    tools = [{"function": {"name": "find", "parameters": schema}}]
    args = {"limit": 20, "pairs": [[1, 2]], "pts": "30", "ast": "5"}
    call = {"function": {"name": "find", "arguments": args}}
    dialogue = [
        {"role": "user", "content": "Look up [1,2] and filter by points and assists."},
        {"role": "assistant", "tool_calls": [call]},
        {"role": "tool", "content": "30 and 5"},
    ]
    assert [r[3] for r in flags(dialogue, tools)] == ["pts", "ast"]


def test_contrast_exposes_only_selected_examples():
    from scripts.dfm16_v12.story_contrast import EXPOSED, prompt

    texts = {k: "example " + k for k in (*EXPOSED, "en-131")}
    content = prompt(texts)
    assert all(texts[k] in content for k in EXPOSED)
    assert "example en-131" not in content


def test_contrast_distinguishes_unseen_requests():
    from scripts.dfm16_v12.contrast_report import measure

    batch = [
        {"id": "en-120", "decision": "Martha sat."},
        {"id": "en-131", "decision": "Pip ran."},
    ]
    baseline = {"en-120": "Martha stood.", "en-131": "Pip slept."}
    counts, _ = measure(batch, baseline, dict.fromkeys(baseline, "Tell me a story."))
    assert counts["exposed_with_repeat"] == 1
    assert counts["other_with_repeat"] == 0


def test_story_collection_repeated_characters_and_passages():
    from scripts.dfm16_v12.story_editor import dialogue
    from scripts.dfm16_v12.story_gate import collision_index

    phrase = "a crooked trail led out of the woods"
    data = [
        {
            "id": k,
            "family": k,
            "language": "en",
            "task": "creative",
            "messages": dialogue(k, f"{k} saw Pip when {phrase}.", []),
        }
        for k in ("One", "Two")
    ]
    flags = collision_index(data, [phrase])
    for key in ("One", "Two"):
        assert "name pip" in flags[key]
        assert "demonstration" in flags[key]
        assert any(t.startswith("passage ") for t in flags[key])
    assert not collision_index(data[:1])


def test_story_revision_retains_selective_changes():
    from scripts.dfm16_v12.story_editor import ANSWERS, EDITS, dialogue
    from scripts.dfm16_v12.story_gate import validate

    ms = dialogue("Two speakers", ANSWERS["en-151"], EDITS["en-151"])
    p = {
        "messages": ms,
        "task": "revision",
        "speakers": ["Rabbit", "Squirrel"],
        "source": "",
    }
    validate(p)
    assert ms[-1]["content"].startswith("Rabbit: Give me back my lunch!")
    assert "cheese tree" in ms[-1]["content"]
    assert "cheese sandwich" in ms[-1]["content"]
    ms[3]["content"] += "\nThey leave."
    with pytest.raises(ValueError, match="dialogue only"):
        validate(p)


def test_story_quote_and_append_guards():
    from scripts.dfm16_v12.story_editor import dialogue
    from scripts.dfm16_v12.story_gate import validate

    source = "Hun begyndte at lægge planer."
    p = {
        "source": source,
        "evidence": source,
        "task": "qa",
        "messages": dialogue("Hvad?\n" + source, "»lægge planer«", []),
    }
    validate(p)
    p["messages"][1]["content"] = "»lagde planer«"
    with pytest.raises(ValueError, match="quotation"):
        validate(p)
    p["messages"][0]["content"] += "\n" + source
    with pytest.raises(ValueError, match="visible source"):
        validate(p)


def test_story_eligibility_excludes_self_and_requires_fidelity():
    from scripts.dfm16_v12.story_candidates import eligible
    from scripts.dfm16_v12.story_sources import MODELS

    writer, judge = MODELS
    p = {"draft": writer, "language": "da", "source": "Original"}
    checks = {
        f"{kind}/{m}": "accept" for kind in ("source", "fidelity") for m in MODELS
    }
    assert not eligible(p, {**checks, "by/" + writer: "accept"})
    checks["by/" + judge] = "accept"
    assert eligible(p, checks)
    for k in checks:
        assert not eligible(p, {**checks, k: "reject"})
        assert not eligible(p, {a: b for a, b in checks.items() if a != k})


def test_repeated_requests_distinct_families():
    from scripts.dfm16_v12.story_editor import dialogue
    from scripts.dfm16_v12.story_gate import repeated_requests

    data = [
        {
            "id": str(i),
            "source": "",
            "language": "en",
            "messages": dialogue(f"Can you give me a recap of {i}?", "A", []),
        }
        for i in range(3)
    ]
    assert not repeated_requests(data[:2])
    assert repeated_requests(data)[0]["ids"] == ["0", "1", "2"]


def test_reconciled_match_retains_changed_prompt(tmp_path):
    from scripts.dfm16_v12.residual_positions import FIELDS, match
    from scripts.dfm16_v12.residual_reconcile import locate

    actual = np.array([[22, 4, 50, 5], [90, 4, 60, 8]], dtype=np.uint64)
    for k, v in zip(FIELDS, actual.T, strict=True):
        np.save(tmp_path / f"{k}.npy", v)
    old = actual.copy()
    old[0, 0] = 11
    assert list(match(tmp_path, old)) == [(1, 1)]
    assert list(locate(tmp_path, old)) == [(0, 0, 22, 4), (1, 1, 90, 4)]
    old[0, 3] = 6
    with pytest.raises(ValueError, match="length"):
        list(locate(tmp_path, old))


def test_cast_covers_sources_and_dialogue_without_counting_same_story_twice():
    from scripts.dfm16_v12.story_cast import cast, select

    a = {"id": "a", "messages": [{"content": "Samuel's hat."}, {"content": "Samuel!"}]}
    b = {"id": "b", "messages": [{"content": "Hi"}, {"content": "SAMUEL."}]}
    assert cast([a, b]) == {"samuel": ["a", "b"]}
    assert select([a, b], {"b": "repeat"}) == [a]
    with pytest.raises(ValueError, match="recurring"):
        select([a, b], {})
    with pytest.raises(ValueError, match="unknown"):
        select([a, b], {"c": "repeat"})


def test_rotation_only_at_first_appearance():
    from scripts.dfm16_v12.dala import novel

    seen = np.zeros(9, dtype=bool)
    assert novel(np.array([1, 2]), seen).tolist() == [1, 2]
    assert novel(np.array([2, 4]), seen).tolist() == [4]
    assert novel(np.array([1, 4, 6]), seen).tolist() == [6]


def test_danish_reading_constraints():
    from scripts.dfm16_v12.story_danish_reading import TEXTS

    for source, task, _, answer, *evidence in TEXTS.values():
        assert bool(evidence) == (task == "qa")
        if evidence:
            assert source.count(evidence[0]) == 1
        assert answer != source
    assert len(TEXTS[22521][3].split()) <= 30
    assert TEXTS[80537][3].count(".") == 1
    assert TEXTS[38274][3].count(".") == 2
    for i in (23800, 105838):
        quote = TEXTS[i][0].split("»")[1].split("«")[0]
        assert "»" + quote + "«" in TEXTS[i][3]


def test_revision_undo_and_retained_constraints():
    from scripts.dfm16_v12.story_danish_revisions import DIALOGUES, replay

    answers = {
        i: [m["content"] for m in replay(*d)[1::2]] for i, d in DIALOGUES.items()
    }
    invitation = answers[221]
    assert invitation[-1] == invitation[0].replace("i aften.", "i aften klokken syv.")
    assert "stå på mål" in answers[223][-1] and "hviskede" not in answers[223][-1]
    assert answers[224][-1] == answers[224][-2].replace(
        " med begge hænder for munden", ""
    )
    assert all(len(s.splitlines()) == 4 for s in answers[226])
    assert all(
        s.endswith("Hvad sker der, hvis hun bladrer?") and "tommelfinger" in s
        for s in answers[230]
    )
    assert "bøgetræer med blade af guld" in answers[230][-1]
    with pytest.raises(ValueError, match="ambiguous"):
        replay("start", "a a", [("change", "a", "b")])


def test_story_loader_rejects_future_context(monkeypatch):
    from types import SimpleNamespace

    from scripts.dfm16_v12 import story_loader

    ms = [{"content": s} for s in ("ask", "answer", "edit", "edited")]
    renderer = SimpleNamespace(tokenizer=None, template=None)

    def leaking(messages, tools):
        for m in messages[1::2]:
            yield SimpleNamespace(response=m["content"], count=len(messages))

    monkeypatch.setattr(story_loader, "examples_from_messages", leaking)
    monkeypatch.setattr(
        story_loader, "tokenize_example", lambda t, c, ex, b: ([ex.count], [1])
    )
    with pytest.raises(ValueError, match="prefix mismatch"):
        list(story_loader.verify_turns(ms, renderer))


def test_danish_pilot_qa_evidence_and_revision_dependency():
    from scripts.dfm16_v12.story_danish_pilot import extract

    p = {"task": "qa", "source": "Det var en ræv."}
    answer = {"user": "Hvad var det?", "answer": "En ræv.", "evidence": "en ræv"}
    extract(p, json.dumps(answer), None, 4)
    assert p["messages"][0]["content"] == "Hvad var det?\n\nDet var en ræv."
    with pytest.raises(ValueError, match="evidence"):
        extract(p, json.dumps(answer | {"evidence": "en kat"}), None, 4)
    r = {"task": "revision", "source": ""}
    draft = json.dumps({"user": "Fortæl om Viggo.", "answer": "Viggo løber."})
    edits = [
        {"user": "Lad ham gå.", "old": "løber", "new": "går"},
        {"user": "Gør det langsomt.", "old": "går", "new": "går langsomt"},
    ]
    extract(r, draft, json.dumps({"edits": edits}), 1)
    assert r["messages"][-1]["content"] == "Viggo går langsomt."
    edits[1]["old"] = "løber"
    with pytest.raises(ValueError, match="dependency"):
        extract(r, draft, json.dumps({"edits": edits}), 1)


def test_danish_spelling_preserves_source_names_and_deduplicates_flags():
    from scripts.dfm16_v12.story_spelling import unknown

    assert unknown(
        "Rita came home.",
        "Rita gik hjem. Fundt fundt fundt.",
        {"gik", "hjem"}.__contains__,
    ) == ["Fundt", "fundt"]


def test_fidelity_notes_pin_both_texts():
    from dfm12.io import digest
    from scripts.dfm16_v12.da_fidelity import WRITER, verify

    original = {"a": "a dog"}
    translations = [{"id": "a", "model": WRITER, "attempt": 1, "decision": "en hund"}]
    notes = [
        {
            "id": "a",
            "sha256": digest(["a dog", "en hund"]),
            "decision": "clear",
            "evidence": "same animal",
        }
    ]
    assert verify(original, translations, notes)[1] == {"a": "clear"}
    with pytest.raises(ValueError, match="note"):
        verify({"a": "a cat"}, translations, notes)
    with pytest.raises(ValueError, match="note"):
        verify(original, [translations[0] | {"decision": "en kat"}], notes)


def test_danish_source_gate_never_overrides_editorial_hold():
    from scripts.dfm16_v12.da_screen import reasons

    yes = {"id": "accept"}
    for manual in ({}, {"id": "borderline"}, {"id": "defective"}):
        assert reasons("id", [yes, yes], manual, yes, True) == ["editorial"]
    assert reasons("id", [yes, yes], {"id": "clear"}, {}, True) == ["fidelity"]
    assert reasons("id", [yes, yes], {}, {}, False) == []
    assert reasons("id", [yes, {"id": "reject"}], {}, {}, False) == ["original"]


def test_draft_notes_require_first_attempt_and_exact_request():
    from dfm12.io import digest
    from scripts.dfm16_v12.da_draft import WRITER, bind

    inputs = {"k": ["brief", "request"], "held": None}
    r = {
        "id": "k",
        "model": WRITER,
        "attempt": 1,
        "decision": "story",
        "raw": "story",
        "finish": "stop",
    }
    held = dict(r, id="held")
    note = {
        "id": "k",
        "sha256": digest(["brief", "request", "story"]),
        "decision": "clear",
        "evidence": "voice",
    }
    assert bind(inputs, [r, held], [note]) == {"k": "clear"}
    for rows in (
        [r],
        [held, r, r],
        [held, dict(r, attempt=2)],
        [held, dict(r, raw="change")],
    ):
        with pytest.raises(ValueError):
            bind(inputs, rows, [note])
    with pytest.raises(ValueError):
        bind(dict(inputs, k=["brief", "other"]), [r, held], [note])
    with pytest.raises(ValueError):
        bind(inputs, [r, held], [note, dict(note, id="held")])


def test_diary_heading_is_not_mid_sentence():
    from scripts.dfm16_v12.story_gate import proper

    assert proper("Tirsdag aften\n\nJeg så Else i dag.") == {"else"}


def test_authored_chains_preserve_full_revision_history():
    from scripts.dfm16_v12.da_chains import CHAINS
    from scripts.dfm16_v12.story_editor import dialogue
    from scripts.dfm16_v12.story_gate import validate

    for request, answer, edits in CHAINS.values():
        turns = dialogue(request, answer, edits)
        validate({"messages": turns, "task": "revision", "source": ""})
        for i, (ask, old, new) in enumerate(edits):
            previous = turns[2 * i + 1]["content"]
            assert previous.count(old) == 1
            assert turns[2 * i + 2]["content"] == ask
            assert turns[2 * i + 3]["content"] == previous.replace(old, new)
