import json
from hashlib import sha256

import pytest

from scripts.dfm16_v12.tool_inspection import PIN, reconcile, verify_prefixes


def test_inspection_append_only(tmp_path):
    packets = [{"id": i, "source": [0, 1, i, i]} for i in range(2)]
    first = b"0\tclear\tchecked\n"
    raw = first + b"1\thold\tmissing result\n"
    notes = reconcile(packets, raw.decode().splitlines())
    prior = {
        "checked": 1,
        "input": PIN,
        "notes": sha256(first).hexdigest(),
        "decisions": notes[:1],
    }
    path = tmp_path / "inspection-001.json"
    path.write_text(json.dumps(prior))
    verify_prefixes(tmp_path, raw, notes)
    for data, changed in [
        (raw, []),
        (raw.replace(b"checked", b"modified"), notes),
        (raw, [dict(notes[0], decision="hold"), notes[1]]),
    ]:
        with pytest.raises(ValueError, match="prefix drift"):
            verify_prefixes(tmp_path, data, changed)


def test_tool_stubs_respect_source_and_history():
    from scripts.dfm16_v12.tool_stubs import issues

    messages = [
        {"role": "user", "content": "Look up EXAMPLE.com"},
        {"role": "tool", "content": "https://example.com/a https://not-example.org"},
        {"role": "tool", "content": "https://foo.example.org/b"},
        {"role": "user", "content": "example.org"},
        {"role": "tool", "content": "https://youtube.com/watch?v=abcdefghijk"},
        {"role": "tool", "content": "https://youtube.com/watch?v=abc123"},
        {"role": "tool", "content": "url1 web-link2"},
        {"role": "tool", "content": "data:image/png;base64,ABC123"},
        {"role": "tool", "content": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUg"},
        {"role": "assistant", "content": "Skráar-kjötkássinn (e. file digest)"},
        {"role": "assistant", "content": "kjötkássa"},
    ]
    assert list(issues(messages)) == [
        (2, "example_domain"),
        (5, "short_video_id"),
        (6, "link_stub"),
        (7, "png_signature"),
        (9, "digest_translation"),
    ]


def test_histogram_counts_and_edges():
    from scripts.dfm16_v12.tool_numeric_results import histogram

    a = {"bins": 2, "data": [0, 1, 2]}
    for counts in ([1, 2], [2, 1]):
        assert histogram(a, {"histogram": counts}) is None
    assert histogram(a, {"histogram": [3, 0]}) == "histogram_counts"
    assert histogram(a, {"histogram": [1, 1]}) == "histogram_total"
    assert (
        histogram(a, {"histogram": [1, 2], "bin_edges": [0, 0.5, 1]})
        == "histogram_edges"
    )
    assert histogram(a, {"histogram": "plot.png"}) is None


def test_investment_timing_and_inflation():
    from scripts.dfm16_v12.tool_numeric_results import balance

    args = {
        "principal": 1000,
        "annual_addition": 100,
        "return_rate": 0.1,
        "years": 1,
        "inflation": [0.05],
    }
    for final in [1200 / 1.05, 1210 / 1.05]:
        assert balance(args, {"final_value": final}) is None
    assert balance(args, {"final_value": 1200}) == "investment_projection"
    assert balance({**args, "inflation_adjusted": False}, {"final_value": 1200}) is None
    assert balance({**args, "inflation": []}, {"final_value": 1200}) is None


def test_unit_checks_preserve_unknowns_and_prior_screen():
    from scripts.dfm16_v12.tool_numeric_results import issues, unit_error

    wire = {"length_m": 3, "area_sq_m": 0.0005, "material": "copper"}
    assert unit_error("wire_resistance", wire, {"resistance_ohms": 0.0001028}) is None
    assert (
        unit_error("wire_resistance", wire, {"resistance_ohms": 0.1028})
        == "resistance_scale"
    )
    assert (
        unit_error(
            "wire_resistance", {**wire, "material": "carbon"}, {"result": 0.1028}
        )
        is None
    )
    light = {"distance_in_light_years": 2}
    assert (
        unit_error("light_travel_time", light, {"travel_time_seconds": 63072000})
        is None
    )
    assert unit_error("light_travel_time", light, {"result": 2}) is None
    assert (
        unit_error(
            "light_travel_time",
            {**light, "speed_of_light": 100},
            {"travel_time_seconds": 5},
        )
        is None
    )
    msgs = [
        {
            "role": "assistant",
            "tool_calls": [
                {"function": {"name": "physics.light_travel_time", "arguments": light}}
            ],
        },
        {"role": "tool", "content": '{"results":{"travel_time_seconds":63115200000}}'},
    ]
    assert list(issues(msgs)) == []
    assert list(issues(msgs, units=True)) == [(1, "light_time_scale")]


def test_presentation_flags_require_context():
    from scripts.dfm16_v12.tool_stubs import presentation

    messages = [
        {"role": "user", "content": "Compare Team A and Team B"},
        {"role": "tool", "content": '{"sqft": 2800, "teams":["Team A","Team B"]}'},
        {"role": "assistant", "content": "260,13 fermetrar"},
        {"role": "assistant", "content": "2.800 fermetrar"},
        {"role": "user", "content": "another question"},
        {"role": "assistant", "content": "2800 m²"},
        {"role": "tool", "content": "Team X vs Team Y"},
        {"role": "tool", "content": "Album US1, Album US2"},
        {"role": "tool", "content": "base64string4"},
        {"role": "tool", "content": "Team Z"},
    ]
    assert list(presentation(messages)) == [
        (3, "square_feet_as_metres"),
        (6, "paired_team_names"),
        (7, "numbered_media"),
        (8, "numbered_image"),
    ]


def test_statistical_result_checks():
    from scripts.dfm16_v12.tool_numeric_results import stats_error

    test = "independent_samples_t_test"
    a = {"sample1": [2.3, 2.9, 3.1, 2.8, 2.7], "sample2": [2.5, 2.6, 3, 3.2, 3.1]}
    assert stats_error(test, a, {"t_stat": -0.624, "p_value": 0.55}) is None
    assert (
        stats_error(test, a, {"t_statistic": -0.7953, "p_value": 0.4448})
        == "independent_t_test"
    )
    assert (
        stats_error(test, a, {"t_statistic": -0.624, "p_value": 0.04})
        == "independent_t_test"
    )
    regression = "linear_regression_prediction"
    b = {"x_values": [1, 2, 3, 4], "y_values": [2, 3, 5, 7], "target_x": 5}
    assert stats_error(regression, b, 8.5) is None
    assert stats_error(regression, b, {"predicted_y": 8.4}) == "regression_prediction"
    assert stats_error(regression, {**b, "x_values": [1] * 4}, 8) is None
    assert (
        stats_error("circle_area", {"radius": 8.1}, {"area": 206.07}) == "circle_area"
    )
    assert stats_error("circle_area", {"radius": 8.1}, 206.12) is None


def test_reserved_links_compare_full_hosts():
    from scripts.dfm16_v12.tool_stubs import reserved_links

    messages = [
        {"role": "user", "content": "https://Example.com/cat.jpg"},
        {"role": "tool", "content": "https://example.com/pic.jpg"},
        {"role": "tool", "content": "https://rapidapi.example.com/pic.jpg"},
        {"role": "tool", "content": "https://photos.example/image_url_3.jpg"},
        {"role": "tool", "content": "example https://notexample.com/"},
    ]
    assert list(reserved_links(messages)) == [
        (2, "reserved_host"),
        (3, "reserved_host"),
        (3, "image_filename_stub"),
    ]


def test_electric_field_is_opt_in():
    from scripts.dfm16_v12.tool_numeric_results import field_error, issues

    args = {"charge": 10, "distance": 5}
    function = {"name": "physics.calculate_electric_field", "arguments": args}
    messages = [
        {"role": "assistant", "tool_calls": [{"function": function}]},
        {"role": "tool", "content": '{"results":{"electric_field":1.44e-9}}'},
    ]
    assert not list(issues(messages, units=True, stats=True))
    assert list(issues(messages, fields=True)) == [(1, "electric_field")]
    assert not field_error(args, 3.6e9)
    assert not field_error(dict(args, charge=-10, permitivity=1.7708e-11), 1.8e9)
    assert not field_error(dict(args, distance=0), 0)
    assert not field_error(args, {"unknown": 10})


def test_editorial_trial_replays_downstream_holds():
    import numpy as np

    from scripts.dfm16_v12 import editorial_inputs as editorial

    data = np.array([[i, 1, 0, 3, i] for i in range(4)])
    notes = [({"id": 2, "source": [1, 3, 2]}, {"id": 2, "decision": "inspect"})]
    groups = {"stubs": {3}, "literal": {2}}
    excluded = [
        {"id": 2, "reasons": ["literal", "inspection"]},
        {"id": 3, "reasons": ["inspection", "stubs"]},
    ]
    assert editorial.reconcile(data, excluded, notes, groups) == [0, 1]
    with pytest.raises(ValueError, match="exclusion drift"):
        editorial.reconcile(data, excluded[:1], notes, groups)
    with pytest.raises(ValueError, match="parent coverage"):
        editorial.reconcile(data, excluded, notes, {"stubs": {42}})


def test_editorial_identity():
    from scripts.dfm16_v12.trial_inputs import variant

    name = "editorial-400-stubs06"
    assert variant("combined", False, name) == (name, "combined_editorial_400_stubs06")
    for args in [
        ("initial", False, name),
        ("combined", True, name),
        ("combined", False, "../"),
    ]:
        with pytest.raises(ValueError, match="editorial variant"):
            variant(*args)


def test_strict_majority_and_ladder_results():
    from scripts.dfm16_v12.tool_numeric_results import discrete_error

    name = "find_majority_element"
    assert discrete_error(name, {"nums": [1, 2, 1, 3]}, {"majority_element": 1})
    assert not discrete_error(name, {"nums": [1, 2, 1]}, 1)
    assert not discrete_error(name, {"nums": [1, 2]}, -1)
    name = "build_word_ladders"
    args = {"startword": "clod", "endword": "COLD"}
    assert discrete_error(name, args, {"ladder": ["clod", "cold"]})
    assert not discrete_error(name, args, ["clod", "clad", "coad", "cold"])
    assert discrete_error(name, args, ["clod", "cod", "cold"])
    assert not discrete_error(name, args, [])


def test_hex_color_units():
    from scripts.dfm16_v12.tool_numeric_results import hsv_error

    assert hsv_error({"hex": "#ff5733"}, {"h": 14, "s": 80, "v": 100})
    assert not hsv_error({"hex": "#ff5733"}, {"h": 11, "s": 80, "v": 100})
    assert not hsv_error({"hex": "ff0000"}, {"h": 360, "s": 100, "v": 100})
    assert not hsv_error({"hex": "808080"}, {"h": 240, "s": 0, "v": 50})
    assert not hsv_error({"hex": "ff0000"}, {"h": 0, "s": 1, "v": 1})


def test_clock_hand_positions_and_reflex_angles():
    from scripts.dfm16_v12.tool_numeric_results import clock_error

    args = {"hour": 3, "minute": 20}
    assert clock_error(args, {"angle": 50})
    assert not clock_error(args, {"angle": 20})
    assert not clock_error(args, 340)
    assert not clock_error({"hour": 13, "minute": 5}, 2.5)
    assert not clock_error({"hour": 1, "minute": 60}, 100)


def test_incomplete_images_and_numbered_entities():
    from scripts.dfm16_v12.tool_stubs import incomplete_results

    messages = [
        {"role": "user", "content": "Player A and Player B"},
        {"role": "tool", "content": "Player A, Player B"},
        {"role": "tool", "content": "Sfax Hospital 1, Sfax Hospital 2"},
        {"role": "tool", "content": "iVBORw0KGgoApple..."},
        {"role": "tool", "content": "iVBORw0KGgoAbc=="},
        {"role": "tool", "content": r"/9j/AAA\u2026"},
    ]
    assert list(incomplete_results(messages)) == [
        (2, "numbered_entities"),
        (3, "truncated_image"),
        (5, "truncated_image"),
    ]


def test_contingency_tables_allow_both_corrections():
    from scripts.dfm16_v12.tool_numeric_results import chi_square_error

    args = {"contingency_table": [[16, 24], [12, 28]]}
    assert chi_square_error(args, {"chi2": 1.2777, "p_value": 0.258})
    assert not chi_square_error(args, {"chi2": 0.879, "p_value": 0.348})
    assert not chi_square_error(args, {"chi2": 0.4945, "p_value": 0.482})
    for table in ([[0, 0], [1, 2]], [[1, 2], [2]], [None, []]):
        assert not chi_square_error(
            {"contingency_table": table}, {"chi2": 1, "p_value": 0.05}
        )


def test_profit_excludes_principal_and_allows_simple_and_compound():
    from scripts.dfm16_v12.tool_numeric_results import profit_error

    args = {"amount": 5000, "rate": 0.08, "years": 12}
    assert profit_error(args, {"profit": 12586.69})
    assert not profit_error(args, {"profit": 7590.85})
    assert not profit_error(args, 4800)
    assert not profit_error(dict(args, rate=8), 12586.69)


def test_integral_screen_only_for_nonnegative_lines():
    from scripts.dfm16_v12.tool_numeric_results import linear_area_error

    args = {"start_x": 2, "end_x": 6, "function": "3x + 1", "method": "simpson"}
    assert linear_area_error(args, {"area": 56})
    assert not linear_area_error(args, 52)
    assert not linear_area_error(dict(args, function="-x+2"), 100)
    assert not linear_area_error(dict(args, function="x^2"), 56)
    assert not linear_area_error(dict(args, function="3*x+1", method="trapezoid"), 52)


def test_equilibrium_conventions_and_missing_sentinel():
    from scripts.dfm16_v12.tool_numeric_results import equilibrium_error

    args = {"arr": [1, 3, 5, 2, 2]}
    assert not equilibrium_error(args, 2)
    assert not equilibrium_error(args, {"index": 3})
    assert equilibrium_error(args, -1)
    assert equilibrium_error({"arr": [12, 4, 5, 3, 8, 7]}, 3)
    assert not equilibrium_error({"arr": [1, 2]}, -1)


def test_alternate_chi_statistic_field_is_opt_in():
    from scripts.dfm16_v12.tool_numeric_results import (
        chi_square_error,
        extended_chi_error,
    )

    args = {"contingency_table": [[15, 5], [10, 20]]}
    result = {"chi_square_stat": 6.25, "p_value": 0.0124}
    assert not chi_square_error(args, result)
    assert extended_chi_error(args, result)


def test_stub_screen_replays_serialized_findings(tmp_path, monkeypatch):
    from scripts.dfm16_v12 import tool_stubs as screen

    monkeypatch.setattr(screen, "ROOT", tmp_path)
    monkeypatch.setattr(screen, "BASE", tmp_path)
    folder = tmp_path / "delivery-screened-01"
    folder.mkdir()
    (folder / "checked.json").write_text("{}")
    selected = tmp_path / "selected.jsonl"
    messages = [
        {"role": "assistant", "tool_calls": [{}]},
        {"role": "tool", "content": "https://example.com/image.jpg"},
    ]
    selected.write_text(json.dumps([0] * 8 + [messages]) + "\n")
    (tmp_path / "continuity.json").write_text(
        json.dumps({"sha256": {selected.name: screen.file_hash(selected)}})
    )
    first = screen.screen([0])
    assert first[0] == {0}
    assert screen.screen([0]) == first
