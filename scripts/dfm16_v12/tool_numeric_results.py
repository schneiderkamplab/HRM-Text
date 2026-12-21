"""Screen numerical histograms and final balances against their source calls."""

import colorsys
import json
import math
import re
from itertools import pairwise

import numpy as np


def numbers(values):
    return isinstance(values, list) and all(
        type(x) in (float, int) and abs(x) <= 1e15 for x in values
    )


def histogram(args, result):
    data = args.get("data")
    bins = args.get("bins", 10)
    counts = result.get("histogram")
    edges = result.get("bin_edges")
    if not (numbers(data) and data and type(bins) is int and 1 <= bins <= 1000):
        return None
    if not numbers(counts):
        return None
    if len(counts) != bins or sum(counts) != len(data):
        return "histogram_total"
    if numbers(edges) and (
        len(edges) != bins + 1
        or min(data) < edges[0]
        or max(data) > edges[-1]
        or any(a >= b for a, b in pairwise(edges))
    ):
        return "histogram_edges"
    if min(data) == max(data):
        return None
    # Allow either endpoint convention for interior boundaries.
    left = np.histogram(data, bins=bins)[0].tolist()
    right = np.histogram([-x for x in data], bins=bins)[0].tolist()[::-1]
    if counts not in (left, right):
        return "histogram_counts"
    return None


def balance(args, result):
    p, extra, years, rate = (
        args.get(k) for k in ("principal", "annual_addition", "years", "return_rate")
    )
    adjusted = args.get("inflation_adjusted", True)
    rates = args.get("inflation")
    final = result.get("final_value")
    if not (
        numbers([p, extra, rate, final])
        and type(years) is int
        and 1 <= years <= 100
        and min(p, extra) >= 0
        and -1 < rate <= 1
        and type(adjusted) is bool
    ):
        return None
    factor = 1
    if adjusted:
        if not (
            numbers(rates) and len(rates) == years and all(-0.5 < x <= 1 for x in rates)
        ):
            return None
        factor = math.prod(1 + x for x in rates)
    end = p
    start = p
    for _ in range(years):
        end = end * (1 + rate) + extra
        start = (start + extra) * (1 + rate)
    low, high = sorted([end / factor, start / factor])
    tolerance = max(1, high * 0.001)
    if final < low - tolerance or final > high + tolerance:
        return "investment_projection"
    return None


def unit_error(name, args, result):
    if name == "wire_resistance":
        length = args.get("length_m")
        area = args.get("area_sq_m")
        material = str(args.get("material", "copper")).lower()
        if (
            material not in ("copper", "aluminum", "aluminium")
            or not numbers([length, area])
            or min(length, area) <= 0
        ):
            return None
        ohms = result.get("resistance_ohms", result.get("result"))
        if numbers([ohms]) and ohms > 0:
            # Broad envelope for both conductors. Catch order-of-magnitude errors.
            implied = ohms * area / length
            if not 1e-9 <= implied <= 3e-7:
                return "resistance_scale"
    elif name == "light_travel_time":
        distance = args.get("distance_in_light_years")
        if (
            not numbers([distance])
            or distance <= 0
            or args.get("speed_of_light", 299792458) != 299792458
        ):
            return None
        for key, value in result.items():
            if (
                key.endswith("_seconds")
                and numbers([value])
                and not math.isclose(
                    value, distance * 31557600, rel_tol=0.01, abs_tol=1
                )
            ):
                return "light_time_scale"
    return None


STATS = {"linear_regression_prediction", "independent_samples_t_test", "circle_area"}


def stats_error(name, args, result):
    if not isinstance(result, dict):
        result = {"result": result}
    if name == "independent_samples_t_test":
        a, b = args.get("sample1"), args.get("sample2")
        t = result.get("t_statistic", result.get("t_stat"))
        p = result.get("p_value")
        if not (
            numbers(a) and numbers(b) and min(len(a), len(b)) >= 2 and numbers([t, p])
        ):
            return None
        if len(set(a)) == len(set(b)) == 1:
            return None
        from scipy.stats import ttest_ind

        for pooled in (True, False):
            expected = ttest_ind(a, b, equal_var=pooled)
            if not math.isfinite(expected.statistic):
                return None
            if (
                math.isclose(t, expected.statistic, abs_tol=0.01, rel_tol=0.001)
                and abs(p - expected.pvalue) <= 0.01
            ):
                return None
        return "independent_t_test"
    if name == "linear_regression_prediction":
        x, y, target = args.get("x_values"), args.get("y_values"), args.get("target_x")
        value = next(
            (
                result[k]
                for k in (
                    "predicted_y",
                    "prediction",
                    "y_pred",
                    "predicted_y_value",
                    "result",
                )
                if k in result
            ),
            None,
        )
        if not (
            numbers(x)
            and numbers(y)
            and len(x) == len(y)
            and len(set(x)) >= 2
            and numbers([target, value])
        ):
            return None
        from scipy.stats import linregress

        slope, intercept, *_ = linregress(x, y)
        expected = intercept + slope * target
        if math.isfinite(expected) and not math.isclose(
            value, expected, abs_tol=0.01, rel_tol=0.0001
        ):
            return "regression_prediction"
    if name == "circle_area":
        radius = args.get("radius")
        value = result.get("area", result.get("result"))
        if (
            numbers([radius, value])
            and radius > 0
            and not math.isclose(
                value, math.pi * radius**2, abs_tol=0.01, rel_tol=0.0001
            )
        ):
            return "circle_area"
    return None


def field_error(args, result):
    charge = args.get("charge")
    distance = args.get("distance")
    epsilon = args.get("permitivity", args.get("permittivity", 8.854e-12))
    value = result.get("electric_field") if isinstance(result, dict) else result
    if not numbers([charge, distance, epsilon, value]) or distance <= 0 or epsilon <= 0:
        return False
    denominator = 4 * math.pi * epsilon * distance**2
    return denominator > 0 and not math.isclose(
        abs(value), abs(charge / denominator), rel_tol=0.01, abs_tol=1e-12
    )


def discrete_error(name, args, result):
    if name == "find_majority_element":
        xs = args.get("nums")
        value = (
            result.get("majority_element", result.get("result"))
            if isinstance(result, dict)
            else result
        )
        if (
            isinstance(xs, list)
            and xs
            and all(type(x) is int for x in xs)
            and type(value) is int
            and value in xs
            and 2 * xs.count(value) <= len(xs)
        ):
            return "no_strict_majority"
    if name == "build_word_ladders":
        ladder = result.get("ladder") if isinstance(result, dict) else result
        if (
            not isinstance(ladder, list)
            or not ladder
            or not all(isinstance(w, str) and w.isalpha() for w in ladder)
        ):
            return None
        first, last = args.get("startword"), args.get("endword")
        if (
            not isinstance(first, str)
            or not isinstance(last, str)
            or len(first) != len(last)
        ):
            return None
        words = [w.lower() for w in ladder]
        if (
            words[0] != first.lower()
            or words[-1] != last.lower()
            or any(
                len(a) != len(b) or sum(x != y for x, y in zip(a, b, strict=True)) != 1
                for a, b in pairwise(words)
            )
        ):
            return "invalid_ladder"
    return None


def hsv_error(args, result):
    code = args.get("hex")
    if (
        not isinstance(code, str)
        or not re.fullmatch(r"#?[0-9a-fA-F]{6}", code)
        or not isinstance(result, dict)
    ):
        return False
    h, s, v = (result.get(key) for key in "hsv")
    if not numbers([h, s, v]) or max(s, v) <= 1:
        return False
    rgb = bytes.fromhex(code.lstrip("#"))
    hue, sat, val = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    return (
        abs(s - 100 * sat) > 1
        or abs(v - 100 * val) > 1
        or (sat > 0 and abs((h - 360 * hue + 180) % 360 - 180) > 1)
    )


def clock_error(args, result):
    hour, minute = args.get("hour"), args.get("minute")
    angle = (
        result.get("angle", result.get("result"))
        if isinstance(result, dict)
        else result
    )
    if not numbers([hour, minute, angle]) or not (0 <= hour <= 23 and 0 <= minute < 60):
        return False
    difference = abs((30 * hour - 5.5 * minute + 180) % 360 - 180)
    return min(abs(angle - difference), abs(angle - (360 - difference))) > 0.5


def chi_square_error(args, result):
    table = args.get("contingency_table")
    if not isinstance(result, dict) or not isinstance(table, list) or len(table) < 2:
        return False
    statistic = result.get("chi2", result.get("chi_square_statistic"))
    pvalue = result.get("p_value")
    if not numbers([statistic, pvalue]) or not all(
        numbers(row) and len(row) == len(table[0]) and len(row) >= 2 and min(row) >= 0
        for row in table
    ):
        return False
    observed = np.asarray(table, dtype=float)
    if any((observed.sum(axis=axis) == 0).any() for axis in (0, 1)):
        return False
    from scipy.stats import chi2_contingency

    for correction in (False, True):
        expected = chi2_contingency(observed, correction=correction)
        if (
            math.isclose(statistic, expected.statistic, abs_tol=0.01, rel_tol=0.001)
            and abs(pvalue - expected.pvalue) <= 0.005
        ):
            return False
    return True


def profit_error(args, result):
    amount, rate, years = (args.get(k) for k in ("amount", "rate", "years"))
    value = (
        result.get("profit", result.get("result"))
        if isinstance(result, dict)
        else result
    )
    if not (
        numbers([amount, rate, years, value])
        and amount > 0
        and -1 < rate <= 1
        and type(years) is int
        and 0 <= years <= 100
    ):
        return False
    return not any(
        math.isclose(value, expected, abs_tol=0.01, rel_tol=0.001)
        for expected in (amount * rate * years, amount * ((1 + rate) ** years - 1))
    )


LINE = re.compile(
    r"([+-]?)(?:(\d{1,8}(?:\.\d{1,8})?)\*?)?x([+-]\d{1,8}(?:\.\d{1,8})?)?"
)


def linear_area_error(args, result):
    # Both numerical methods are exact for affine functions. Never execute source text.
    expression = args.get("function")
    if not isinstance(expression, str) or args.get("method") not in (
        "simpson",
        "trapezoid",
    ):
        return False
    match = LINE.fullmatch(expression.replace(" ", ""))
    a, b = args.get("start_x"), args.get("end_x")
    value = (
        result.get("area", result.get("result")) if isinstance(result, dict) else result
    )
    if not match or not numbers([a, b, value]) or b <= a:
        return False
    slope = float(match[1] + (match[2] or "1"))
    intercept = float(match[3] or "0")
    left, right = slope * a + intercept, slope * b + intercept
    if min(left, right) < 0:
        return False
    return not math.isclose(
        value, (b - a) * (left + right) / 2, abs_tol=0.01, rel_tol=0.0001
    )


def extended_chi_error(args, result):
    if (
        isinstance(result, dict)
        and "chi_square_stat" in result
        and "chi_square_statistic" not in result
    ):
        result = dict(result, chi_square_statistic=result["chi_square_stat"])
    return chi_square_error(args, result)


def equilibrium_error(args, result):
    values = args.get("arr")
    index = (
        result.get("equilibrium_index", result.get("index", result.get("result")))
        if isinstance(result, dict)
        else result
    )
    if (
        not isinstance(values, list)
        or not values
        or not all(type(v) is int for v in values)
        or type(index) is not int
    ):
        return False
    # Admit zero-based and one-based answers where the contract does not specify indexing.
    remaining = sum(values)
    left = 0
    for i, value in enumerate(values):
        remaining -= value
        if remaining == left and (index == -1 or index in (i, i + 1)):
            return index == -1
        left += value
    return index != -1


def issues(
    messages,
    units=False,
    stats=False,
    fields=False,
    discrete=False,
    colors=False,
    clocks=False,
    chi=False,
    extra=False,
    extended=False,
):
    checks = {}
    if colors:
        checks["hex_to_hsv"] = (hsv_error, "hex_to_hsv")
    if clocks:
        checks["calculate_angle"] = (clock_error, "clock_angle")
    if chi:
        checks["chi_square_independence_test"] = (chi_square_error, "chi_square")
    if extra:
        checks["investment_profit"] = (profit_error, "investment_profit")
        checks["integrate"] = (linear_area_error, "linear_integral")
    if extended:
        checks["chi_square_independence_test"] = (extended_chi_error, "chi_square")
        checks["find_equilibrium_index"] = (equilibrium_error, "equilibrium_index")
    for i, m in enumerate(messages[:-1]):
        for j, c in enumerate(m.get("tool_calls") or []):
            f = c["function"]
            name = f["name"].split(".")[-1]
            physical = units and name in ("wire_resistance", "light_travel_time")
            field = fields and f["name"] == "physics.calculate_electric_field"
            sequence = discrete and name in (
                "find_majority_element",
                "build_word_ladders",
            )
            if (
                name not in checks
                and not sequence
                and not field
                and not physical
                and not (stats and name in STATS)
                and name
                not in (
                    "create_histogram",
                    "project_investment_growth",
                )
            ):
                continue
            reply = messages[i + 1 + j]
            if reply["role"] != "tool" or (
                reply.get("tool_call_id") and reply["tool_call_id"] != c.get("id")
            ):
                raise ValueError("tool order")
            try:
                result = json.loads(reply["content"])
            except (TypeError, ValueError):
                continue
            if isinstance(result, dict):
                result = result.get("results", result)
            if name in checks:
                test, label = checks[name]
                if test(f["arguments"], result):
                    yield i + j + 1, label
                continue
            if sequence:
                reason = discrete_error(name, f["arguments"], result)
                if reason:
                    yield i + j + 1, reason
                continue
            if field:
                if field_error(f["arguments"], result):
                    yield i + j + 1, "electric_field"
                continue
            if stats and name in STATS:
                reason = stats_error(name, f["arguments"], result)
                if reason:
                    yield i + j + 1, reason
                continue
            if isinstance(result, dict):
                if physical:
                    reason = unit_error(name, f["arguments"], result)
                    if reason:
                        yield i + j + 1, reason
                    continue
                check = histogram if name == "create_histogram" else balance
                reason = check(f["arguments"], result)
                if reason:
                    yield i + j + 1, reason
