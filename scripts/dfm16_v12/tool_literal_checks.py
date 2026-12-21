"""Flag unverified credential fields, placeholders and reproducible calculation failures."""

import argparse
import json
import re
import uuid
from collections import Counter

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.tool_deliverables import BASE, ROOT
from scripts.dfm16_v12.tool_placeholders import strings

CREDENTIAL = re.compile(
    r"api_?key|keyapi|authorization|authoriza|(?:session|authentication|access|auth|app)_?token|secret(?:_?key)?|x_(?:funtranslations_api|rapidapi_proxy)_secret|creds_(?:string|uuid|checksum)|password",
    re.IGNORECASE,
)
STUB = re.compile(
    r"(?:\w+[ -]){0,4}(?:article|headline|news item) #?\d{1,2}|(?:latest |global |us )?[^.]{0,40}news highlights\.\.\.",
    re.IGNORECASE,
)
NAMESPACE = {
    "nil": uuid.UUID(int=0),
    "dns": uuid.NAMESPACE_DNS,
    "url": uuid.NAMESPACE_URL,
    "oid": uuid.NAMESPACE_OID,
    "x500": uuid.NAMESPACE_X500,
}


def mismatch(name, args, value, description):
    if (
        name == "project_population"
        and description
        == "Projects the population size after a specified number of years."
    ):
        p, y, g = (args.get(k) for k in ("current_pop", "num_years", "annual_growth"))
        if (
            type(p) is int
            and p > 0
            and type(y) is int
            and 1 <= y <= 100
            and type(g) in (float, int)
            and -1 < g < 10
            and type(value) in (float, int)
        ):
            choices = [p * (1 + rate) ** y for rate in (g / 100, g)]
            if all(abs(value - n) > max(y + 1, n * 1e-5) for n in choices):
                return "projection"
    if name == "uuidv3_generator" and isinstance(value, str):
        namespace = NAMESPACE.get(str(args.get("namespace")).lower())
        if (
            namespace
            and isinstance(args.get("name"), str)
            and str(uuid.uuid3(namespace, args["name"])) != value.lower()
        ):
            return "uuidv3"
    return None


def inspect(ms, tools, extended=False):
    specs = {t["function"]["name"]: t["function"] for t in tools}
    for i, m in enumerate(ms):
        for j, c in enumerate(m.get("tool_calls") or []):
            f = c["function"]
            a = f["arguments"]
            spec = specs[f["name"]]
            for key, v in a.items():
                if (
                    extended
                    and key.casefold()
                    in {"connection_string", "token", "streamkey", "encryption_key"}
                    and v is not None
                    and str(v).strip()
                ):
                    yield [i, j, "sensitive_parameter", key]
                if CREDENTIAL.fullmatch(key) and v is not None and str(v).strip():
                    yield [i, j, "credential_field", key]
            if i == len(ms) - 1:
                continue
            reply = ms[i + j + 1]
            if reply["role"] != "tool" or (
                reply.get("tool_call_id") and reply["tool_call_id"] != c.get("id")
            ):
                raise ValueError("tool order")
            try:
                value = json.loads(reply["content"])
            except (TypeError, ValueError):
                continue
            flags = set()
            for _, s in strings(value):
                if "LINK_TO_" in s:
                    flags.add("link_stub")
                if STUB.fullmatch(s.strip()):
                    flags.add("article_stub")
            while isinstance(value, dict) and len(value) == 1:
                value = next(iter(value.values()))
            reason = mismatch(
                f["name"].split(".")[-1], a, value, spec.get("description")
            )
            if reason:
                flags.add(reason)
            for reason in sorted(flags):
                yield [i, j, reason, None]


def main(extended=False):
    folder = ROOT / "delivery-screened-01"
    src = folder / "patch-493980"
    selected = ROOT / "selected.jsonl"
    pins = {
        folder / "receipt.json": load(folder / "checked.json")["receipt"],
        src / "loader.json": load(folder / "receipt.json")["loader"],
        src / "rows.npy": load(src / "loader.json")["indices_sha256"],
        selected: load(BASE / "continuity.json")["sha256"][selected.name],
    }
    if any(file_hash(f) != h for f, h in pins.items()):
        raise ValueError("input drift")
    keep = set(np.load(src / "rows.npy", "r")[:, 0].tolist())
    if len(keep) != load(folder / "checked.json")["rows"]:
        raise ValueError("coverage")
    results = []
    counts = Counter()
    for r in rows(selected):
        if r[4] in keep:
            keep.remove(r[4])
            issues = list(inspect(r[8], r[9], extended))
            if issues:
                counts.update({x[2] for x in issues})
                results.append({"id": r[4], "source": r[:3], "issues": issues})
    if keep:
        raise ValueError("missing")
    path = folder / ("literal-02.jsonl" if extended else "literal-01.jsonl")
    immutable_rows(path, results)
    immutable(
        path.with_suffix(".json"),
        {
            "training_ready": False,
            "targets": len(results),
            "counts": counts,
            "findings": file_hash(path),
            "pins": {str(p): h for p, h in pins.items()},
        },
    )
    print(len(results), counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--extended", action="store_true")
    main(parser.parse_args().extended)
