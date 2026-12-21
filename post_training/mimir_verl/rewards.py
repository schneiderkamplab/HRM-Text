"""Narrow, deterministic rewards for reviewed EN/DA instruction tasks.

No judge verdicts, benchmark answers, executable code, or inferred semantics.
Unsupported task contracts raise rather than silently awarding a reward.
"""
import json
import re
import unicodedata


def _text(value):
    return unicodedata.normalize('NFC', value).strip()


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key] = value
    return result


def _no_constant(value):
    raise ValueError('Non-finite JSON constant: ' + value)


def _equal(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_equal(x, y) for x, y in zip(a, b))
    return a == b


def validate_contract(contract):
    if contract.get('version') != 1 or contract.get('review_status') != 'accepted':
        raise ValueError('Reviewed v1 reward contract required')
    kind = contract.get('kind')
    if kind == 'exact_text':
        values = contract.get('accepted_answers')
        if not isinstance(values, list) or not values or any(not isinstance(v, str) or not v.strip() for v in values):
            raise ValueError('Non-empty reviewed accepted_answers required')
    elif kind == 'json_object':
        if not isinstance(contract.get('expected'), dict):
            raise ValueError('Expected full JSON object required')
        json.dumps(contract['expected'], allow_nan=False)
    else:
        raise ValueError('Unsupported reward kind: ' + str(kind))
    for constraint in contract.get('constraints', []):
        if constraint.get('kind') not in {'word_count', 'lowercase', 'required_word', 'forbidden_word'}:
            raise ValueError('Unsupported constraint')
        if constraint['kind'] == 'word_count':
            lo, hi = constraint.get('min', 0), constraint.get('max', 4096)
            if type(lo) is not int or type(hi) is not int or not 0 <= lo <= hi:
                raise ValueError('Invalid word count')
        if constraint['kind'] in {'required_word', 'forbidden_word'}:
            if not isinstance(constraint.get('word'), str) or not constraint['word'].strip():
                raise ValueError('Constraint word required')


def compute_score(data_source, solution_str, ground_truth, extra_info=None, **kwargs):
    """veRL custom-reward API. Return a scalar plus separately logged components."""
    if data_source != 'mimir_instruction_v1':
        raise ValueError('Unqualified reward data source')
    contract = json.loads(ground_truth) if isinstance(ground_truth, str) else ground_truth
    validate_contract(contract)
    if not isinstance(solution_str, str):
        raise ValueError('Text response required')
    text = _text(solution_str)
    valid = bool(text)
    if contract['kind'] == 'json_object':
        try:
            parsed = json.loads(text, object_pairs_hook=_unique_object, parse_constant=_no_constant)
            valid = isinstance(parsed, dict)
            content = valid and _equal(parsed, contract['expected'])
        except (ValueError, RecursionError):
            valid = content = False
    else:
        content = text in {_text(v) for v in contract['accepted_answers']}
    checks = []
    for constraint in contract.get('constraints', []):
        kind = constraint['kind']
        if kind == 'word_count':
            checks.append(constraint.get('min', 0) <= len(text.split()) <= constraint.get('max', 4096))
        elif kind == 'lowercase':
            checks.append(text == text.lower())
        else:
            found = bool(re.search(r'(?<!\w)' + re.escape(_text(constraint['word'])) + r'(?!\w)', text))
            checks.append(found if kind == 'required_word' else not found)
    constraints = all(checks)
    # Multiplicative gate: format/keywords cannot compensate for false content.
    return dict(score=float(content and valid and constraints), content_correct=float(content),
                constraints_pass=float(constraints), whole_output_valid=float(valid),
                constraint_fraction=sum(checks) / len(checks) if checks else 1.0)
