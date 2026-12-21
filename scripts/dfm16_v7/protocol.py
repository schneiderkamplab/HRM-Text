"""Conservative source-only Gemma tool normalization. Never execute source arguments."""

import ast
import json
import re

from jsonschema import Draft7Validator

from scripts.tokenize_chat_template import Example, normalize_message, tokenize_example


def obj(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate_argument")
    return result


def literal(n):
    if isinstance(n, ast.Constant) and type(n.value) in (
        str,
        int,
        float,
        bool,
        type(None),
    ):
        return n.value
    if isinstance(n, ast.Name) and n.id in {"true", "false", "null"}:
        return json.loads(n.id)
    if (
        isinstance(n, ast.UnaryOp)
        and isinstance(n.op, ast.USub)
        and isinstance(n.operand, ast.Constant)
        and type(n.operand.value) in (int, float)
    ):
        return -n.operand.value
    if isinstance(n, ast.List):
        return [literal(x) for x in n.elts]
    if isinstance(n, ast.Dict):
        if not all(
            isinstance(k, ast.Constant) and type(k.value) is str for k in n.keys
        ):
            raise ValueError("invalid_key")
        return obj(
            [(k.value, literal(v)) for k, v in zip(n.keys, n.values, strict=True)]
        )
    raise ValueError("nonliteral")


def typed(value):
    if isinstance(value, str):
        try:
            value = json.loads(value, object_pairs_hook=obj)
        except json.JSONDecodeError:
            node = ast.parse("f(" + value + ")", mode="eval").body
            if (
                not isinstance(node, ast.Call)
                or not isinstance(node.func, ast.Name)
                or node.func.id != "f"
                or node.args
                or any(k.arg is None for k in node.keywords)
            ):
                raise ValueError("positional_or_malformed")
            value = obj([(k.arg, literal(k.value)) for k in node.keywords])
    if not isinstance(value, dict):
        raise ValueError("arguments_object")  # noqa: TRY004
    json.dumps(value, allow_nan=False)
    return value


def parse_calls(text, names):
    """Split only at balanced outer parentheses. Resolve braces from the schema."""
    result = []
    while text:
        name = next(
            (
                k
                for k in sorted(names, key=len, reverse=True)
                if text.startswith(k + "(")
            ),
            None,
        )
        if not name:
            raise ValueError("undeclared_call")
        depth = 0
        quote = None
        escaped = False
        for i, c in enumerate(text[len(name) :], len(name)):
            if escaped:
                escaped = False
            elif quote:
                if c == "\\":
                    escaped = True
                elif c == quote:
                    quote = None
            elif c in ['"', "'"]:
                quote = c
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if not depth:
                    break
        else:
            raise ValueError("unterminated")
        result.append((name, typed(text[len(name) + 1 : i])))
        rest = text[i + 1 :]
        if not rest.strip():
            break
        sep = re.match(r"(?:[ \t]*\|[ \t]*|[ \t]*\n\s*)", rest)
        if not sep or not rest[sep.end() :]:
            raise ValueError("ambiguous_separator")
        text = rest[sep.end() :]
    return result


def safe_schema(schema):
    if isinstance(schema, dict):
        if any(k in schema for k in ("$ref", "$dynamicRef", "$recursiveRef")):
            raise ValueError("reference")
        for v in schema.values():
            safe_schema(v)
    elif isinstance(schema, list):
        for v in schema:
            safe_schema(v)


def normalize(r, *, strict_order=True):
    raw = r["messages"]
    tools = r.get("tools") or next(
        (m.get("functions") for m in raw if m.get("functions")), []
    )
    if isinstance(tools, str):
        tools = json.loads(tools, object_pairs_hook=obj)
    schemas = {}
    for t in tools:
        fn = t["function"]
        name = fn["name"]
        if not name or name in schemas or "<|" in name:
            raise ValueError("function_name")
        schema = fn.get("parameters", {"type": "object", "properties": {}})
        if not isinstance(schema, dict) or not isinstance(
            schema.get("properties", {}), dict
        ):
            raise ValueError("schema")  # noqa: TRY004
        safe_schema(schema)
        schemas[name] = schema
    pending = {}
    seen_user = False
    output = []
    for index, m in enumerate(raw):
        role = m.get("role")
        if role == "environment":
            role = "tool"
        if role not in ("user", "assistant", "system", "tool"):
            raise ValueError("role")
        if pending and role != "tool":
            raise ValueError("missing_result")
        if role == "user":
            seen_user = True
        if role == "assistant" and not seen_user:
            raise ValueError("missing_user")
        if role == "tool":
            key = m.get("tool_call_id")
            if not key or key not in pending:
                raise ValueError("orphan_result")
            if strict_order and key != next(iter(pending)):
                raise ValueError("result_order")
            name = pending.pop(key)
            if m.get("name") and m["name"] != name:
                raise ValueError("result_name")
        message = normalize_message(m)
        calls = m.get("tool_calls") or m.get("function_calls")
        if calls:
            if role != "assistant":
                raise ValueError("wrong_role")
            if isinstance(calls, str):
                if calls.lstrip().startswith("["):
                    calls = json.loads(calls, object_pairs_hook=obj)
                else:
                    parsed = parse_calls(calls, schemas)
                    if index + 1 < len(raw):
                        raise ValueError("missing_call_ids")
                    calls = [
                        {"function": {"name": name, "arguments": args}}
                        for name, args in parsed
                    ]
            clean = []
            for c in calls:
                fn = c["function"]
                name = fn["name"]
                if name not in schemas:
                    raise ValueError("undeclared_call")
                args = typed(fn["arguments"])
                schema = schemas[name]
                if set(args) - schema.get(
                    "properties", {}
                ).keys() or not Draft7Validator(schema).is_valid(args):
                    raise ValueError("schema_mismatch")
                key = c.get("id")
                if index + 1 < len(raw) and not key:
                    raise ValueError("missing_call_ids")
                if key and key in pending:
                    raise ValueError("duplicate_call_id")
                if key:
                    pending[key] = name
                clean.append({**c, "function": {**fn, "arguments": args}})
            message["tool_calls"] = clean
        output.append(message)
    if pending and output[-1]["role"] != "assistant":
        raise ValueError("missing_result")
    return output, tools


def encode(messages, tools, j, tok, template):
    ex = Example(messages[:j], messages[j], tools, "direct", "", "")
    pair = tokenize_example(tok, template, ex, False)
    if not pair:
        raise ValueError("prefix")
    x, y = pair
    if len(x) + len(y) > 4097:
        raise ValueError("length")
    target = tok.decode(y, skip_special_tokens=False)
    calls = messages[j].get("tool_calls") or []
    if target.count("<|tool_call>") != len(calls) or target.count(
        "<tool_call|>"
    ) != len(calls):
        raise ValueError("boundary")
    if "<tool_response|>" in target or "<|tool_response>response:" in target:
        raise ValueError("observation_in_loss")
    if calls and not target.endswith("<tool_call|><|tool_response>"):
        raise ValueError("call_end")
    if not calls and not target.endswith("<turn|>\n"):
        raise ValueError("answer_end")
    return x, y


def native(v):
    """Independent expected Gemma wire representation, excluding ambiguous literals."""
    if isinstance(v, str):
        if "<|" in v or "|>" in v:
            raise ValueError("reserved")
        return '<|"|>' + v + '<|"|>'
    if isinstance(v, list):
        return "[" + ",".join(map(native, v)) + "]"
    if isinstance(v, dict):
        if any(not re.fullmatch(r"[\w.-]+", k) for k in v):
            raise ValueError("key")
        return (
            "{"
            + ",".join(k + ":" + native(v[k]) for k in sorted(v, key=str.lower))
            + "}"
        )
    if v is None:
        raise ValueError("null_wire")
    return json.dumps(v, allow_nan=False)


def expected(calls):
    return (
        "".join(
            "<|tool_call>call:"
            + c["function"]["name"]
            + native(c["function"]["arguments"])
            + "<tool_call|>"
            for c in calls
        )
        + "<|tool_response>"
    )
