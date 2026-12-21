import json

import numpy as np

from scripts.dfm15_audit import scan
from scripts.dfm15_audit.report import epoch_join


class Decoder:
    def decode(self, ids, skip_special_tokens=False):
        return "".join(chr(i) for i in ids)


def test_matching_across_partitions_and_resuming(tmp_path, monkeypatch):
    fields = [
        ("exam", "What is the largest planet?"),
        ("context", "En lille ø ved Århus."),
        ("sentence", "Det er ikke så svært!"),
        ("boundary", "across examples"),
    ]
    text = (
        "user\nWhat is the largest planet?\nB. Mars\nA. Jupiter|"
        "model\nEn lille ø ved A\u030arhus.|user\nDet er så svært!|"
        "user\nDet er ikke  så svært!|user\nacross |examples"
    )
    rows = [
        {
            "id": field,
            "task": "fixture",
            "suite": "test",
            "use": "scored",
            "fields": {field: value},
            "choices": ["Jupiter", "Mars"] if field == "exam" else [],
        }
        for field, value in fields
    ]
    attrs = {
        "rows": rows,
        "machine": scan.build_index(rows),
        "near": None,
        "backing": np.array(list(map(ord, text))),
        "pieces": {ord(c): c.encode() for c in text},
        "tokenizer": Decoder(),
        "out": tmp_path,
        "ranges": [{"source": "fixture", "start": 0, "end": len(text)}],
        "range_starts": [0],
        "total": len(text),
        "halo": 64,
        "delimiters": [ord("|")],
        "identity": "fixture",
    }
    for key, value in attrs.items():
        monkeypatch.setattr(scan, key, value, raising=False)

    def hits(first, last):
        scan.partition((first, last))
        return [
            json.loads(line) for line in (tmp_path / f"{first}-{last}.jsonl").open()
        ]

    expected = hits(0, len(text))
    assert [r["field"] for r in expected] == ["exam", "context", "sentence"]
    assert [r["method"] for r in expected] == ["verbatim", "normalized", "normalized"]
    assert expected[0]["all_choices_visible"]
    assert expected[1]["role"] == "model"
    assert text[expected[1]["token_start"] : expected[1]["token_end"]].endswith(
        "A\u030arhus."
    )
    split = 17
    first = hits(0, split)
    (tmp_path / f"0-{split}.jsonl").write_text("interrupted")
    assert hits(0, split) == first
    assert first + hits(split, len(text)) == expected


def test_epoch_intersections(tmp_path, monkeypatch):
    from scripts.dfm15_audit import report

    monkeypatch.setattr(report, "CORPUS", tmp_path)
    epoch = tmp_path / "epoch_0"
    epoch.mkdir()
    for key, values in {
        "inst_start": [10, 10],
        "inst_len": [5, 5],
        "resp_start": [20, 22],
        "resp_len": [4, 5],
    }.items():
        np.save(epoch / f"{key}.npy", values)
    spans = [(11, 14), (21, 24), (90, 94)]
    result = epoch_join(
        [{"token_start": x, "token_end": y} for x, y in spans], tmp_path / "join.csv"
    )
    assert result[spans[0]] == {"epoch_0/inst/full": 2}
    assert result[spans[1]] == {"epoch_0/resp/full": 1, "epoch_0/resp/partial": 1}
    assert not result[spans[2]]


def test_reordered_choice_target_and_passage_only():
    from scripts.dfm15_audit.review import assess

    item = {
        "task": "MMLU",
        "fields": {"question": "Which planet is largest?"},
        "choices": ["Mars", "Earth", "Venus", "Jupiter"],
        "answers": ["Jupiter"],
    }
    prompt = "Which planet is largest?\nA. Venus\nB. Jupiter\nC. Earth\nD. Mars"
    assert assess(item, prompt, "B<turn|>") == (["question"], True, True)
    assert not assess(item, prompt, "D")[2]
    assert not assess(item, "Which planet is largest?", "B")[2]
    qa = {
        "task": "multi_wiki_qa",
        "fields": {
            "context": "Byen ligger i Danmark.",
            "question": "Hvor ligger byen?",
        },
        "answers": ["Danmark"],
    }
    assert assess(qa, "Byen ligger i Danmark.", "Danmark") == (["context"], None, False)


def test_near_candidates_are_separate_and_include_whole_field(monkeypatch):
    pattern = "Dette eksempel viser hvordan et spørgsmål kan ændres ganske lidt."
    rows = [{"fields": {"sentence": pattern}}]
    monkeypatch.setattr(scan, "machine", scan.build_index(rows), raising=False)
    monkeypatch.setattr(scan, "near", scan.near_index(rows), raising=False)
    actual = pattern.replace("ganske", "meget")
    matches = list(scan.candidates(actual))
    assert any(
        similar and actual[left:right] == actual for left, right, _, similar in matches
    )
    assert not any(similar for _, _, _, similar in scan.candidates(pattern))


def test_inline_reordered_natural_instructions_choices():
    from scripts.dfm15_audit.review import assess

    item = {
        "task": "MMLU",
        "fields": {"question": "Which planet is largest?"},
        "choices": ["Mars", "Earth", "Venus", "Jupiter"],
        "answers": ["Jupiter"],
    }
    prompt = "<bos><|turn>user\nWhich planet is largest?\n(A)Venus (B)Jupiter (C)Earth (D)Mars<turn|>\n<|turn>model\n"
    assert assess(item, prompt, "B<turn|>") == (["question"], True, True)


def test_invalid_byte_fallback_preserves_token_offsets(monkeypatch):
    from tokenizers import Tokenizer

    from scripts.dfm15_audit.manifest import TOKENIZER

    if not TOKENIZER.exists():
        import pytest

        pytest.skip("pinned Gemma tokenizer unavailable")
    tokenizer = Tokenizer.from_file(str(TOKENIZER))
    bad = tokenizer.token_to_id("<0xFF>")
    end = tokenizer.token_to_id("test")
    monkeypatch.setattr(scan, "tokenizer", tokenizer, raising=False)
    monkeypatch.setattr(scan, "byte_tokens", {bad}, raising=False)
    monkeypatch.setattr(scan, "pieces", {bad: b"\xff", end: b"test"}, raising=False)
    text, tokens, chars = scan.coordinates([bad, end])
    assert text == "�test"
    assert tokens == [0, 3, 7]
    assert chars == [0, 3, 4, 5, 6, 7]


def test_compact_evidence_store_preserves_associations(tmp_path):
    import hashlib
    import sqlite3

    from scripts.dfm15_audit import store
    from scripts.dfm15_audit.manifest import digest

    row = {
        "suite": "test",
        "task": "qa",
        "use": "scored",
        "id": "one",
        "language": "da",
        "split": "test",
        "fields": {"question": "Hvor ligger byen?"},
        "answers": ["Danmark"],
    }
    sibling = dict(row, id="two", fields={"question": "Hvor  ligger byen?"})
    manifest = tmp_path / "items.jsonl"
    manifest.write_text("".join(json.dumps(x) + "\n" for x in (row, sibling)))
    (tmp_path / "coverage.json").write_text(
        json.dumps({"test/qa": {"gaps": [], "loaded": 2}})
    )
    folder = tmp_path / "parts"
    folder.mkdir()
    path = folder / "0-10.jsonl"
    key = scan.field_group(row, "question")
    path.write_text(
        json.dumps(
            {
                "group_key": key,
                "token_start": 2,
                "token_end": 5,
                "role": "user",
                "source": "fixture",
                "method": "text",
                "raw_sha256": hashlib.sha256(
                    row["fields"]["question"].encode()
                ).hexdigest(),
            }
        )
        + "\n"
    )
    path.with_suffix(".json").write_text(
        json.dumps(
            {
                "identity": "fixture",
                "start": 0,
                "end": 10,
                "hits": 1,
                "sha256": digest(path),
            }
        )
    )
    epoch = tmp_path / "epoch_0"
    epoch.mkdir()
    for name, value in {
        "inst_start": [0, 0],
        "inst_len": [5, 5],
        "resp_start": [5, 5],
        "resp_len": [2, 2],
    }.items():
        np.save(epoch / f"{name}.npy", value)
    db = sqlite3.connect(":memory:")
    db.executescript(store.SCHEMA)
    store.load_manifest(db, manifest)
    assert store.ingest(db, folder, "fixture", 10) == []
    store.join_epochs(db, tmp_path)
    store.publish(db, tmp_path, 10, [], "fixture")
    result = db.execute(
        "SELECT benchmark_id,method,selection_count FROM matches ORDER BY benchmark_id"
    ).fetchall()
    assert result == [("one", "verbatim", 2), ("two", "normalized", 2)]
    assert db.execute("SELECT count(*) FROM span").fetchone() == (1,)
    assert store.ingest(db, folder, "fixture", 10) == []
    store.join_epochs(db, tmp_path)
    assert db.execute("SELECT count(*) FROM selection").fetchone() == (2,)
    db.close()


def test_complete_choice_set_retrieved_without_stem():
    from scripts.dfm15_audit.choices import choice_block

    for text in (
        "unrelated wording\n(A)Venus (B)Jupiter (C)Earth (D)Mars",
        "unrelated wording\nA. Venus\nB. Jupiter\nC. Earth\nD. Mars",
    ):
        start, stop, choices = next(choice_block(text))
        assert "unrelated" not in text[start:stop]
        assert choices == {"A": "Venus", "B": "Jupiter", "C": "Earth", "D": "Mars"}


def test_normalized_ranges_replay_at_token_boundaries():
    values = [
        "  før\r\n\t  efter  ",
        " f\u00f8r  A\u030arhus ",
        "user\n \nDansk sætning.",
    ]
    for value in values:
        normalized = scan.normalize(value)
        for word in normalized.split():
            start = normalized.index(word)
            ((raw_start, raw_end, _, _),) = scan.raw_offsets(
                value, normalized, [(start, start + len(word), [], False)]
            )
            assert scan.normalize(value[raw_start:raw_end]) == word


def test_short_choice_prompt_needs_the_actual_options():
    from scripts.dfm15_audit.review import assess

    item = {
        "task": "piqa_en",
        "fields": {"prompt": "television"},
        "choices": ["first option", "second option"],
        "answers": ["A"],
    }
    assert not assess(item, "A story about a television. (A)yes (B)no", "A")[2]
    question = "television\n(A)second option (B)first option"
    assert assess(item, question, "B")[2]
    assert not assess(item, question, "A")[2]


def test_parallel_ranges_cover_dense_and_sparse_items_once():
    import sqlite3

    from scripts.dfm15_audit.parallel_verify import ranges
    from scripts.dfm15_audit.store import SCHEMA

    db = sqlite3.connect(":memory:")
    db.executescript(SCHEMA)
    db.execute("CREATE INDEX occurrence_group ON occurrence(group_id,span_id)")
    db.executemany("INSERT INTO item(id,data) VALUES (?,?)", [(i, "{}") for i in range(5)])
    db.execute("INSERT INTO span VALUES (200000,1,2)")
    db.executemany("INSERT INTO field VALUES (?,?,'prompt',NULL,1)", [(1, 0), (1, 3), (2, 4)])
    db.executemany("INSERT INTO occurrence(span_id,group_id) VALUES (?,1)",
                   ((i,) for i in range(17000)))
    work = ranges(db)
    for item in range(5):
        spans = sorted((low, high) for start, stop, low, high in work if start <= item < stop)
        assert spans[0][0] == 0 and spans[-1][1] == 200001
        assert all(left[1] == right[0] for left, right in zip(spans, spans[1:]))


def test_compact_coordinates_preserve_the_complement(tmp_path):
    from scripts.dfm15_audit.build_decontaminated import Coordinates

    path = tmp_path / "cuts.npy"
    np.save(path, np.array([[0, 3], [7, 9], [14, 16]], dtype=np.uint64))
    coords = Coordinates(path)
    original = np.arange(16)
    keep = ~np.isin(original, [0, 1, 2, 7, 8, 14, 15])
    for start in range(17):
        for stop in range(start, 17):
            left, right = map(int, coords.project([start, stop]))
            expected = original[start:stop][keep[start:stop]]
            assert np.array_equal(original[keep][left:right], expected)
            parts = [original[a:b] for a, b in coords.kept_parts(start, stop)]
            assert np.array_equal(np.concatenate(parts) if parts else [], expected)


def test_dfm15_agreement_scope_uses_source_family():
    from scripts.dfm15_audit.agreement_free import classify

    assert classify("lexdk__lexdk_articles.parquet") == "Lex.dk"
    assert classify("dbc__dbc-reviews.parquet") == "DBC"
    assert classify("dbc_repaired__abstracts.parquet") == "DBC"
    assert classify("flan__flan_fsopt_data__newsroom_1.0.0.parquet") is None
