import numpy as np
import pytest

from scripts.dfm16_v12.retained_positions import checked, sample


class Decoder:
    def decode(self, ids, skip_special_tokens):
        assert not skip_special_tokens
        return bytes(ids).decode()


def test_retained_exact_render():
    args = ([[0], [1], [1], [2]], np.array([65, 66, 67]), Decoder())
    packet = {"id": "v11/0/0", "prompt": "A", "response": "BC"}
    assert checked(packet, *args) == (0, 1, 1, 2)
    for field in packet:
        with pytest.raises(ValueError):
            checked(packet | {field: "v11/1/0"}, *args)


def test_retained_sampling_stable_across_order_and_strata():
    data = [
        {"id": f"{s}/{o}/{t}/{i}", "source": s, "outcome": o, "thinking": t}
        for s in ("silo", "ultra")
        for o in ("accept/accept", "reject/unresolved")
        for t in (True, False)
        for i in range(3)
    ]
    chosen = sample(data, 1)
    assert chosen == sample(data[::-1], 1)
    assert len({r["id"].rsplit("/", 1)[0] for r in chosen}) == len(chosen) == 8


def test_blind_notes_cannot_override_or_swap_target_identity():
    from dfm12.io import digest
    from scripts.dfm16_v12.retained_inspection import reconcile

    positions = {
        i: {"id": i, "source": "silo", "thinking": False, "outcome": "reject/accept"}
        for i in ("a", "b")
    }
    packets = [{"prompt": i} for i in ("first", "second")]
    keys = [
        {"index": i, "id": r["id"], "sha256": digest(packets[i])}
        for i, r in enumerate(sample(positions.values()))
    ]
    note = {
        "index": "0",
        "decision": "defect",
        "evidence": "missing first word",
        "sha256": digest(packets[0]),
    }
    assert reconcile(packets, keys, positions, [note])["pending"] == [1]
    for invalid in ([note, note], [note | {"id": "other"}], [note | {"index": "1"}]):
        with pytest.raises(ValueError):
            reconcile(packets, keys, positions, invalid)
    keys[0]["id"], keys[1]["id"] = keys[1]["id"], keys[0]["id"]
    with pytest.raises(ValueError, match="selection"):
        reconcile(packets, keys, positions, [note])


def test_span_intersections_include_history_and_exclude_touching_boundaries():
    from scripts.dfm16_v12.retained_holds import overlaps

    offset = 290_000_000_000
    starts = np.array([0, 3, 5, 6, 8, 1, 4], dtype=np.uint64) + offset
    lengths = np.array([3, 2, 1, 2, 3, 8, 0])
    left = np.array([3, 6], dtype=np.uint64) + offset
    right = left + 2
    assert list(overlaps(starts, lengths, left, right)) == [
        (1, 0),
        (3, 1),
        (5, 0),
        (5, 1),
    ]


def test_silo_labels_only_check_explicit_contract_and_visible_answer():
    from scripts.dfm16_v12.silo_labels import verdict

    prompt = 'Vastaa joko "RESPOND", jos sopiva, tai "SKIP", jos ei.'
    assert verdict(prompt, "SKIP<channel|>Ohita<turn|>\n") == "translated"
    assert verdict(prompt, "OHITA<channel|>SKIP<turn|>\n") == "literal"
    assert verdict(prompt, "SKIP because") == "inspect"
    assert verdict("RESPOND", "Ohita") is None


def test_union_keeps_both_reasons_but_only_one_draw():
    from scripts.dfm16_v12.exclusions import union

    coord = [10, 2, 12, 3]
    labels = [
        {"coord": coord, "epoch": e, "index": e + 10, "status": "translated"}
        for e in range(3)
    ]
    inspected = {"decision": "defect", "coord": coord, "epochs": [[10], [11], [12]]}
    (combined,) = union([inspected], labels)
    assert combined["epochs"] == inspected["epochs"]
    assert combined["reasons"] == ["translated", "inspection"]
    with pytest.raises(ValueError, match="epoch coverage"):
        union([], labels[:-1])
    assert union([inspected | {"decision": "uncertain"}], []) == []


def test_edit_strata_preserve_vowel_marks():
    from scripts.dfm16_v12.dala_edits import kind

    assert kind("लीया", "लिया") == "single_substitution"
    assert kind("idag", "i dag") == "spacing"
    assert kind("DFs", "DF's") == "punctuation_or_spacing"
    assert kind("a b a", "a a b") == "word_order"
    assert kind("å", "a\u030a") == "normalization"


def test_silo_verbatim_check_ignores_demonstration_and_thought():
    from scripts.dfm16_v12.silo_extractive import verdict

    p = "Tulosteen on oltava peräisin itse twiitistä. Ongelma: old Ratkaisu: old Ongelma: new phrase Ratkaisu:<turn|>\n<|turn>model\n"
    assert verdict(p,"new<channel|>old<turn|>\n") == "absent"
    assert verdict(p,"old<channel|>new<turn|>\n") == "verbatim"
    assert verdict(p,"New<turn|>\n") == "format"
    assert verdict(p,"<turn|>\n") == "inspect"
    assert verdict("unrelated", "new") is None


def test_silo_quoted_ending_requires_visible_text():
    from scripts.dfm16_v12.silo_ending import verdict

    prompt = '<|turn>user\nPäätä ilmaisu sanoihin "making my commute better."'
    assert verdict(prompt, "making my commute better.<channel|>paremman.") == "missing_ending"
    assert verdict(prompt, 'It is making my commute better."') == "present"
    assert verdict(prompt + prompt, "paremman.") is None
    assert verdict(prompt, "<channel|>") == "inspect"


def test_ultra_format_excludes_thought_and_quoted_demonstrations():
    from scripts.dfm16_v12.ultra_format import REQUEST, classify

    prompt = "<|turn>user\nSolve x.\n" + REQUEST + "<turn|>\n<|turn>model\n"
    assert classify(prompt, r"Final Answer: 3<channel|>\boxed{3}") == "missing_prefix"
    assert classify(prompt, r"Final Answer: \boxed{3}") == "present"
    assert classify(prompt + prompt, "3") is None
    assert classify(prompt.replace(REQUEST, REQUEST + " Or just reply."), "3") is None


def test_silo_english_only_flags_for_inspection():
    from scripts.dfm16_v12.silo_english import verdict

    p = "<|turn>user\nKäännä englanniksi tämä lause."
    assert verdict(p, "the answer<channel|>vastaus") == "inspect"
    assert verdict(p, "Yes.") == "inspect"
    assert verdict(p, "the answer") == "english_cue"
    assert verdict(p + p, "vastaus") is None


def test_translation_holds_bind_visible_output():
    from dfm12.io import digest
    from scripts.dfm16_v12.english_holds import verified

    packet = {"id": "p", "prompt": "Käännä englanniksi", "answer": "suomeksi"}
    note = {"id": "p", "sha256": digest(packet), "evidence": "wrong language"}
    assert verified([packet], [note]) == {"p": packet}
    with pytest.raises(ValueError):
        verified([packet], [note, note])
    with pytest.raises(ValueError):
        verified([packet | {"answer": "English"}], [note])


def test_silo_boxed_edits_only_final_label():
    from scripts.dfm16_v12.silo_boxed import CONTRACTS, propose

    mc = "<|turn>user\n" + CONTRACTS[0][1]
    answer = "Vastaus: \\boxed{A}<channel|>Vastaus: \\boxed{B}<turn|>\n"
    assert propose(mc, answer) == (
        "mc",
        "translated",
        "Vastaus: \\boxed{A}<channel|>Answer: \\boxed{B}<turn|>\n",
    )
    assert propose(mc, answer.replace("{B}", "{E}"))[2] is None
    assert propose(mc, answer.replace("<turn|>", " test<turn|>"))[2] is None
    assert propose(mc + mc, answer) is None
    assert propose("nothing", answer) is None
    final = "<|turn>user\n" + CONTRACTS[1][1]
    value = r" \boxed{\frac{3}{2}}<turn|>" + "\n"
    assert propose(final, "Lopullinen vastaus:" + value)[2] == "Final Answer:" + value


def test_boxed_patch_requires_unique_epoch_and_honors_exclusions():
    from dfm12.io import digest
    from scripts.dfm16_v12.boxed_patch import select

    data = [
        {"epoch": e, "coord": [i, 1, i + 1, 2], "index": e + i,
         "status": "translated", "delta": -1, "sha256": "proof"}
        for i in (0, 5) for e in range(3)
    ]
    (selected,) = select(data, {digest(data[0]["coord"])})
    assert selected["epochs"] == [[5], [6], [7]]
    for invalid in (data[:-1], data + data[:1], data[:-1] + [data[-1] | {"delta": 2}]):
        with pytest.raises(ValueError):
            select(invalid, set())


def test_boxed_readback_rejects_answer_and_reasoning_drift():
    from scripts.dfm16_v12.boxed_readback import exact_change
    from scripts.dfm16_v12.silo_boxed import CONTRACTS

    cue = CONTRACTS[0][1]
    old = "reason<channel|>Vastaus: \\boxed{A}<turn|>\n"
    new = old.replace("Vastaus:", "Answer:")
    exact_change(cue, old, new)
    for changed in (new.replace("{A}", "{B}"), new.replace("reason", "changed")):
        with pytest.raises(ValueError):
            exact_change(cue, old, changed)


def test_alternate_label_only_reprocesses_unresolved_form():
    from scripts.dfm16_v12.boxed_readback import exact_change
    from scripts.dfm16_v12.silo_boxed import CONTRACTS, propose

    prompt = "<|turn>user\n" + CONTRACTS[1][1]
    old = "Loppuvastaus: \\boxed{123}<turn|>\n"
    assert propose(prompt, old)[1] == "inspect"
    _, status, new = propose(prompt, old, alternate=True)
    assert status == "translated"
    assert new == "Final Answer: \\boxed{123}<turn|>\n"
    exact_change(prompt, old, new)


def test_expanded_label_variant_and_ambiguous_tail():
    from scripts.dfm16_v12.boxed_readback import exact_change
    from scripts.dfm16_v12.silo_boxed import CONTRACTS, propose

    prompt = "<|turn>user\n" + CONTRACTS[1][1]
    old = "Lopputulos: \\boxed{123}<turn|>\n"
    assert propose(prompt, old, alternate=True)[1] == "inspect"
    _, status, new = propose(prompt, old, expanded=True)
    assert status == "translated"
    exact_change(prompt, old, new)
    assert propose(prompt, old.replace("}<", "} (123)<"), expanded=True)[2] is None


def test_silo_contract_detects_answer_in_question_not_instruction():
    from scripts.dfm16_v12.silo_contracts import CONTRACTS, PLAIN, REQUEST, classify

    prompt = "<|turn>user\n" + CONTRACTS[0][1] + r" (esim. 'Answer: \boxed{A}'). Question?"
    answer = r"Vastaus: \boxed{D}"
    assert classify(prompt, answer) == "boxed_no_leak"
    supplied = prompt + "\n" + r"Answer: \boxed{A}"
    assert classify(supplied, answer) == "embedded_conflict"
    assert classify(supplied, "Answer: A<turn|>\n") == "embedded_same"
    assert classify(supplied, "Answer: A<channel|>unresolved") == "embedded_unknown"
    assert classify("<|turn>user\n" + PLAIN, "Vastaus: C") == "plain_translated"
    assert classify("<|turn>user\n" + REQUEST, "Lopullinen vastaus: \\boxed{3}") == "mixed_translated"


def test_longer_choice_contract_and_mixed_label_repair():
    from scripts.dfm16_v12.boxed_readback import exact_change
    from scripts.dfm16_v12.label_contracts import propose
    from scripts.dfm16_v12.silo_contracts import PLAIN, REQUEST, classify

    prompt = "<|turn>user\n" + PLAIN.replace("A/B/C/D", "A/B/C/D/E/F/G/H/I/J")
    old = "analysis<channel|>Vastaus: J<turn|>\n"
    assert classify(prompt + "\nAnswer: H", old) == "embedded_conflict"
    with pytest.raises(ValueError):
        propose(prompt + "\nAnswer: H", old)
    _, _, new = propose(prompt, old)
    assert new == "analysis<channel|>Answer: J<turn|>\n"
    exact_change(prompt, old, new)
    mixed = "<|turn>user\n" + REQUEST
    answer = "Lopullinen vastaus: \\boxed{3}<turn|>\n"
    exact_change(mixed, answer, propose(mixed, answer)[2])
    with pytest.raises(ValueError):
        exact_change(mixed, answer, "Final Answer: \\boxed{4}<turn|>\n")
