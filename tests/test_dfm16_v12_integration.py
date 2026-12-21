import pytest

from dfm12.io import digest
from scripts.dfm16_v12.math_output import flags
from scripts.dfm16_v12.residual_notes import reconcile
from scripts.dfm16_v12.residual_packets import select
from scripts.dfm16_v12.story_names import audit


def test_names_all_turns():
    a = {
        "id": "da-fresh-01-020",
        "messages": [{"content": "Adas stribe"}, {"content": "Luna"}],
    }
    b = {"id": "other", "messages": [{"content": "ADA and Stribe"}]}
    result = audit([a, b], [a])
    assert result["recurring"] == {
        "ada": [a["id"], "other"],
        "stribe": [a["id"], "other"],
    }
    assert "luna" not in result["inspect"]
    assert "luna" in audit([dict(a, messages=a["messages"][1:])], [a])["inspect"]


def test_code_flags():
    code = "```python\ndef solve(values):\n    return values\n```"
    assert not flags(code)
    assert flags("The user asks for sorting.\ndef solve(values): ...\n" + code) == [
        "draft",
        "duplicate",
    ]


def test_blind_selection():
    groups = {i: "fresh/a/b" for i in range(8)}
    votes = {i: "accept" if i < 4 else "reject" for i in groups}
    assert sorted(select(groups, [votes, votes])) == list(groups)
    with pytest.raises(ValueError):
        select(groups, [votes, votes], 5)


def test_note_identity():
    packet = {"messages": []}
    key = {
        "index": 0,
        "id": "a",
        "group": "fresh",
        "sha256": digest(packet),
        "votes": ["accept"] * 2,
    }
    note = {
        "index": "0",
        "sha256": digest(packet),
        "decision": "defect",
        "evidence": "wrong sum",
    }
    assert reconcile([packet], [key], [note])["counts"] == {"accept/defect": 1}
    with pytest.raises(ValueError):
        reconcile([{}], [key], [note])


def test_redundant_code_requires_visible_duplicate():
    from scripts.dfm16_v12.residual_holds import reason

    code = "def solve(values):\n    return sorted(values)"
    final = f"```python\n{code}\n```<turn|>\n"
    assert reason("Intro\n" + code + "\n\n" + final) == "raw_duplicate"
    assert reason("The user asks for sorting.\n" + final) == "english_draft"
    assert reason("An alternative:\n" + code + "[::-1]\n" + final) is None
    assert reason(final) is None


def test_english_editorial_examples():
    from scripts.dfm16_v12.en_authored import EXAMPLES, build

    packets = build(
        [
            {
                "id": f"fresh-03-{i:03}",
                "task": "creative",
                "language": "en",
                "family": digest(str(i)),
                "text": str(i),
            }
            for i in EXAMPLES
        ]
    )
    assert len(packets) == 5
    assert len(packets[3]["messages"][1]["content"].splitlines()) == 6


def test_literal_output_guard():
    from scripts.dfm16_v12.silo_literals import END, classify

    def request(text):
        return "<bos><|turn>user\n" + text + END + "\n"

    boolean = request("Vastaa tiukasti joko sanalla 'True' tai 'False'.")
    assert classify(boolean, "False<channel|>Totta<turn|>\n") == "translated_bool"
    assert classify(boolean, "True<turn|>\n") == "literal_bool"
    assert classify(boolean + boolean, "Tosi") is None
    assert (
        classify(request("Käyttäjä: Vastaa tiukasti joko 'True' tai 'False'."), "Tosi")
        is None
    )
    ending = request('päätä teksti täsmälleen seuraavaan lauseeseen: "The end."')
    assert classify(ending, "The end.<channel|>Loppu.") == "missing_sentence"
    assert classify(ending, "The end.") == "has_sentence"
    choice = request(
        "Älä vastaa muilla sanoilla kuin kahdella annetulla vaihtoehdolla. Option1: the couple Option2: the cat A:"
    )
    assert classify(choice, "The cat") == "literal_option"
    assert classify(choice, "Kissa") == "translated_option"
    action = request(
        "Tarkastele toimenpiteenä vain seuraavia termejä: Nomeado, Vacância, Reverter ja Posse. Älä tarkastele muita, jos mikään termi ei vastaa listan kriteereitä, jätä kenttä tyhjäksi."
    )
    assert classify(action, '[{"ação":"Vakanssi"}]') == "invalid_action"
    assert classify(action, '[{"ação":"Vacância"}]') == "literal_action"
    assert classify(action, "broken") == "inspect_action"


def test_last_options_ignore_demonstrations():
    from scripts.dfm16_v12.silo_literals import END, classify

    text = (
        "<|turn>userÄlä vastaa muilla sanoilla kuin kahdella annetulla vaihtoehdolla. Option1: a Option2: b A: a\nVaihtoehto1: c Vaihtoehto2: d Vastaus:"
        + END
    )
    assert classify(text, "a") == "translated_option"
    assert classify(text, "c") == "literal_option"


def test_repeated_box_only_in_visible_answer():
    from scripts.dfm16_v12.boxed_endings import classify

    q = r"<|turn>userReturn your final response within \boxed{}."
    answer = r"\boxed{\frac{3}{2}}"
    assert classify(q, answer + "\n\n" + answer + "<turn|>\n") == "duplicate_box"
    assert classify(q, answer + "<channel|>" + answer) is None
    assert classify(q, answer + "\n" + r"\boxed{2}") is None
    assert classify(q, r"\boxed{}") == "empty_box"
    assert classify(q, "$" + answer + "$") is None
    assert classify(q + q, r"\boxed{}") is None


def test_source_delta_guard(tmp_path, monkeypatch):
    from scripts.dfm16_v12 import residual_inventory as mod

    monkeypatch.setattr(mod, "BASE", tmp_path / "base")
    monkeypatch.setattr(mod, "expected", lambda proof: {"a": [1, 9, 3]})

    def fake(path):
        result = {str(i): [1, 2, 1] for i in range(113)}
        result["a"] = [2, 18, 6] if mod.BASE in path.parents else [1, 9, 3]
        return result

    monkeypatch.setattr(mod, "inventory", fake)
    assert mod.verify(tmp_path, {}) == {"a": [1, 9, 3]}
    monkeypatch.setattr(mod, "expected", lambda proof: {"a": [1, 9, 4]})
    with pytest.raises(ValueError, match="inventory drift"):
        mod.verify(tmp_path, {})


def test_dala_rotation_is_relative_to_epoch_zero():
    from scripts.dfm16_v12.dala_positions import expected

    assert expected(0, False, False)
    assert not expected(0, True, False)
    assert not expected(1, False, False)
    assert expected(1, False, True)
    with pytest.raises(ValueError):
        expected(0, True, True)


def test_dala_controls_match_within_family_edit_and_first_epoch():
    from scripts.dfm16_v12.dala_diagnostic import controls

    row = {
        "family": "a",
        "first": 1,
        "edit": "case",
        "id": "r",
        "votes": ["reject"] * 2,
    }
    positive = row | {"id": "a", "votes": ["accept"] * 2}
    for change in [
        {"first": 2},
        {"family": "b"},
        {"edit": "copy"},
        {"votes": ["accept", "reject"]},
    ]:
        assert controls([row, positive | change]) == []
    assert set(controls([row, positive])) == {"a", "r"}
    assert controls([row, positive]) == controls([positive, row])


def test_length_diagnostic_uses_visible_response_only():
    from scripts.dfm16_v12.silo_literals import END, classify
    from scripts.dfm16_v12.silo_sentiment import classify as sentiment

    prompt = "<|turn>userKirjoita 1000 sanan artikkeli ruoasta." + END
    assert (
        classify(prompt, "thought " * 500 + "<channel|>" + "a " * 699)
        == "short_article"
    )
    assert classify(prompt, "a " * 700) == "within_floor"
    assert classify(prompt.replace("1000", "400"), "a") is None
    assert sentiment("<|turn>usertyytyväinen vai tyytymätön?", "täytetty") == "filled"
    assert (
        sentiment(
            "<|turn>usertyytyväinen vai tyytymätön?", "täytetty<channel|>Tyytyväinen."
        )
        == "literal"
    )


def test_boolean_marker_with_merged_closing_punctuation():
    import numpy as np
    from tokenizers import Tokenizer

    from scripts.dfm16_v12.silo_literals import (
        END,
        MARKERS,
        TOKENIZER,
        classify,
        markers,
    )

    tok = Tokenizer.from_file(str(TOKENIZER))
    prompt = "<|turn>userVastaa vain 'True' tai 'False'. Käyttäjä: Test" + END
    tokens = np.asarray(tok.encode(prompt, add_special_tokens=False).ids)
    patterns = [tok.encode(m, add_special_tokens=False).ids for m in MARKERS]
    assert len(markers(tokens, 0, len(tokens), patterns)) > 0
    assert classify(prompt, "Epätosi") == "translated_bool"


def test_missing_conditions_require_repeated_placeholders_and_empty_bullet():
    from scripts.dfm16_v12.missing_figures import classify

    user = "<|turn>user\n"
    assert classify(user + "Given <image>\n- <image>.\n", "") == "missing_conditions"
    assert classify(user + "- <image>", "") == "inspect_image"
    assert classify(user + "<image>\n- read <image>", "") == "inspect_image"
    assert classify(user + "<image>\n- <image>" + user, "") is None
    assert classify(user + "Given an image", "") is None


def test_tool_packet_dispositions():
    from scripts.dfm16_v12.tool_readback import disposition

    assert disposition("supported", None, None) == "history_hold"
    assert disposition("supported", True, None) == "duplicate"
    assert disposition("supported", False, "both") == "argument_both"
    assert disposition("supported", False, "unflagged") == "retained"
    assert disposition("prior_wire_hold", None, None) == "prior_wire_hold"
    with pytest.raises(ValueError):
        disposition("held", False, "unflagged")
    with pytest.raises(ValueError):
        disposition("supported", True, "history")
    with pytest.raises(ValueError):
        disposition("supported", False, None)


def test_tool_packet_readback_checks_boundary_and_identity():
    from scripts.dfm16_v12.tool_readback import check_span

    record = [1, 2, 3, "ok", 4, 5, [20, 21], [22]]
    coord = [4, 1, 5, 2, 3, 1, 2, 1]
    tokens = [19, 20, 21, 22]
    check_span(record, coord, tokens)
    for wrong in ([6] + coord[1:], coord[:6] + [1, 2], coord[:5] + [0, 2, 1]):
        with pytest.raises(ValueError):
            check_span(record, wrong, tokens)
    with pytest.raises(ValueError):
        check_span(record, coord, tokens[:-1] + [23])


def test_tool_math_history_and_contract_ambiguity():
    from collections import Counter

    from scripts.dfm16_v12.tool_math import discrepancies, expected
    from scripts.dfm16_v12.tool_math_holds import CONTRACTS, decision

    assert expected("find_equilibrium_index", {"arr": [3, 1, 5, 2, 2, -1, 8]}) == [3, 4]
    assert expected("calculate_median", {"numbers": [12, 5, 17, 23, 9, 30]}) == [14.5]
    assert expected("is_armstrong_number", {"num": 9474}) == [True]
    assert expected("binary_addition", {"a": "101101", "b": "11011"}) == ["1001000"]
    assert expected("is_prime", {"num": True}) == []
    assert expected("factorial", {"n": 10000000}) == []
    name = "find_max_subarray_sum"
    args = {"nums": [1, -2, 3, 4, -1, 2, 1, -5, 4]}
    call = {"id": "a", "function": {"name": name, "arguments": args}}
    ms = [
        {"role": "assistant", "tool_calls": [call]},
        {"role": "tool", "content": '{"results":{"sum":8}}', "tool_call_id": "a"},
        {"role": "assistant", "content": "8"},
    ]
    (issue,) = discrepancies(ms, Counter())
    assert issue[4] == 8 and set(issue[5]) == {9}
    assert decision(issue, CONTRACTS[name]) == "hold"
    assert decision(issue, "Find the largest element.") == "inspect"
    assert decision([0, 0, "fibonacci", {"n": 10}, 34, [55]], "") == "inspect"
    ms[1]["tool_call_id"] = "b"
    with pytest.raises(ValueError):
        list(discrepancies(ms, Counter()))


def test_math_patch_quarantines_ambiguous_results():
    from scripts.dfm16_v12.tool_math_patch import select

    findings = [{"id": 2, "status": "inspect"}, {"id": 3, "status": "hold"}]
    assert select([4, 3, 2, 1], findings) == [0, 3]
    with pytest.raises(ValueError):
        select([1, 2], findings)
    with pytest.raises(ValueError):
        select([1, 2, 3], findings * 2)


def test_math_trial_isolation_and_repacked_coordinates():
    import numpy as np

    from scripts.dfm16_v12.trial_inputs import variant, verify_subset

    assert variant("initial", False) == ("screened", "initial")
    assert variant("combined", True) == ("math-screened-01", "combined_math01")
    with pytest.raises(ValueError):
        variant("other", True)
    data = np.array([[10, 4, 5, 6, 7, 0, 1, 1], [20, 4, 5, 6, 9, 2, 1, 2]])
    selected = data[1:].copy()
    selected[0, 5] = 0
    tokens = np.arange(5)
    verify_subset(data, tokens, selected, tokens[2:], [1])
    for changed in (tokens[1:], tokens[1:4], tokens[2:4]):
        with pytest.raises(ValueError):
            verify_subset(data, tokens, selected, changed, [1])
    with pytest.raises(ValueError):
        verify_subset(data, tokens, data[1:], tokens[2:], [1])
    with pytest.raises(ValueError):
        verify_subset(data, tokens, selected, tokens[2:], [0])


def test_story_reuse_distinguishes_restoration_and_cross_story_copy():
    from scripts.dfm16_v12.story_reuse import audit

    def packet(k, answers):
        return {
            "id": k,
            "family": k,
            "source": "",
            "language": "en",
            "messages": [
                {"role": role, "content": content}
                for i, answer in enumerate(answers)
                for role, content in (
                    ("user", f"Request {k} {i}"),
                    ("assistant", answer),
                )
            ],
        }

    text = "The cat slept on a mat."
    first = packet("one", [text, "The cat slept on a chair.", text])
    result = audit([first])
    assert result["within_answers"] == [[["one", 0], ["one", 2]]]
    assert not result["shared_phrases"]
    assert result["totals"]["en"]["unchanged_words"] == 10
    second = packet("two", [text.upper()])
    result = audit([first, second])
    assert result["cross_answers"] and not result["within_answers"]
    assert result["shared_phrases"]["the cat slept on a"] == ["one", "two"]
    with pytest.raises(ValueError):
        audit([first, first])


def test_story_editorial_journal_retries_and_coverage():
    from scripts.dfm16_v12.story_editorial_proof import read_votes

    first = {"id": "p", "attempt": 1, "expected": None, "model": "m", "decision": None}
    second = first | {"attempt": 2, "decision": "accept"}
    assert read_votes([first, second], "m", {"p"}) == {"p": second}
    for invalid in (
        [],
        [second],
        [first, first],
        [first | {"decision": "reject"}, second],
        [first | {"model": "other"}],
        [first, second, second],
    ):
        with pytest.raises(ValueError):
            read_votes(invalid, "m", {"p"})


def test_dala_rotation_balance_uses_each_epochs_observed_sample():
    from scripts.dfm16_v12.dala_balance import summarize

    def pair(label, outcome, draws):
        return {
            "acceptable": label,
            "family": "test",
            "votes": [outcome, outcome],
            "positions": draws,
        }

    samples = [
        pair(True, "reject", [[0, 1], [4, 5], []]),
        pair(False, "accept", [[2, 3], [0, 1], []]),
        pair(False, "accept", [[], [2, 3], []]),
    ]
    first, rotated = summarize(samples)
    assert first["baseline_copy_surplus"] == 0
    assert rotated["baseline_copy_surplus"] == -1
    assert rotated["copy_surplus_after_rejects"] == -2
    assert rotated["copy_surplus_accept_only"] == -2
    with pytest.raises(ValueError, match="collision"):
        summarize(samples + samples[:1])


def test_schema_screen_blocks_rejected_prefix_even_out_of_order():
    from scripts.dfm16_v12.schema_screen import screen

    history = [{"role": "user", "content": "A"}, {"role": "assistant", "content": "B"}]
    later = history + [
        {"role": "user", "content": "C"},
        {"role": "assistant", "content": "D"},
    ]
    records = [
        [5532, 0, 3, "ok", 11, 0, [1, 2], [3], later, []],
        [5532, 0, 1, "ok", 10, 0, [1], [2], history, []],
    ]
    checks = [
        {"10": {"decision": decision}, "11": {"decision": "accept"}}
        for decision in ("accept", "reject")
    ]
    result = screen(records, checks, set())
    assert [r["reasons"] for r in result] == [["rejected_prefix"], ["review"]]


def test_tool_continuity_compares_assistant_history_and_actual_targets():
    from scripts.dfm16_v12.tool_continuity import relation

    a = {
        "prompt": "a",
        "target": "t",
        "is_call": True,
        "calls": ["x"],
        "source": [0, 1],
    }
    b = {
        "prompt": "b",
        "target": "y",
        "is_call": False,
        "calls": ["x", "z"],
        "source": [0, 2],
    }
    assert relation(a, b) == relation(b, a) == "continuation"
    assert relation(a, b | {"calls": ["w", "z"]}) == "different_history"
    assert relation(a, a | {"target": "other"}) == "conflicting_targets"
    assert relation(a, a) == "duplicate"


def test_completed_model_verification_isolates_live_stream():
    import hashlib

    from scripts.dfm16_v12.quality_verify import collect

    row = b'[[1,2,3],"a","quality","h","transport_error"]\n'
    other = b'[[1,2,3],"b","quality","i","accept"]\n'
    assert collect([row, other, b"["], "a") == (
        {(1, 2, 3): ("h", "transport_error")},
        hashlib.sha256(row).hexdigest(),
    )
    with pytest.raises(ValueError):
        collect([row, row], "a")
    with pytest.raises(ValueError):
        collect([row.replace(b"quality", b"unrelated")], "a")


def test_shared_backing_block_projection():
    import hashlib
    from itertools import pairwise

    import numpy as np

    from scripts.dfm16_v12.lineage import check_blocks

    data = np.arange(6, dtype="<i4")
    positions = np.array([0, 3, 3, 6])
    hashes = [hashlib.sha256(data[i:j]).hexdigest() for i, j in pairwise(positions)]
    check_blocks(data, positions, hashes)
    with pytest.raises(ValueError, match="coverage"):
        check_blocks(data, np.array([0, 3, 2, 6]), hashes)
    data[-1] += 1
    with pytest.raises(ValueError, match="token block"):
        check_blocks(data, positions, hashes)


def test_danish_copydesk_requires_two_completed_votes():
    from scripts.dfm16_v12.da_copydesk import summarize

    labels = {"a": "clear", "b": "defective", "c": "borderline"}
    checks = {
        "prose": dict.fromkeys(labels, "accept"),
        "story": {"a": "accept", "b": "reject", "c": None},
    }
    assert summarize(labels, checks) == {
        "clear/accept": 1,
        "defective/reject": 1,
        "borderline/unresolved": 1,
    }
    with pytest.raises(ValueError):
        summarize(labels, {"prose": checks["prose"]})


def test_revised_story_cannot_revert_to_prior_approval():
    from scripts.dfm16_v12.story_select15 import MODELS, PROMPTS, select

    packet = {"id": "p", "messages": [], "language": "da", "task": "creative"}
    decision = {"id": "p", "replacement": digest(packet), "review_flags": []}
    checks = {f"{kind}-{m}": {"p": "accept"} for kind in PROMPTS for m in MODELS}
    assert select([packet], [decision], checks)[0] == [packet]
    checks[next(iter(checks))]["p"] = "reject"
    assert not select([packet], [decision], checks)[0]
    with pytest.raises(ValueError, match="replacement"):
        select([packet | {"language": "en"}], [decision], checks)
    with pytest.raises(ValueError, match="coverage"):
        select([packet], [decision], {})
