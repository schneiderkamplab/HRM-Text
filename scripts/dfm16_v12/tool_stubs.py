"""Flag fabricated deliverables, preserving user-supplied example domains."""

import re
from collections import Counter

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.tool_deliverables import BASE, ROOT

DOMAIN = re.compile(r"(?<![\w-])example\.(?:com|org|net)\b", re.IGNORECASE)
STUB = re.compile(r"\b(?:url|web-link)\d+\b", re.IGNORECASE)
VIDEO = re.compile(r"\byoutube\.com/watch\?v=[\w-]{1,10}(?![\w-])", re.IGNORECASE)
PNG = re.compile(r"data:image/png;base64,(?!iVBORw0KGgo)[^\s\x22]*")
HASH = re.compile(r"(?:skráar[- ]?)?kjötkáss", re.IGNORECASE)


def issues(messages):
    supplied = set()
    for i, message in enumerate(messages):
        text = message.get("content") or ""
        role = message["role"]
        if role == "user":
            supplied.update(m.group().lower() for m in DOMAIN.finditer(text))
        if role == "assistant" and HASH.search(text) and "digest" in text.lower():
            yield i, "digest_translation"
        if role != "tool":
            continue
        if any(m.group().lower() not in supplied for m in DOMAIN.finditer(text)):
            yield i, "example_domain"
        for label, pattern in (
            ("link_stub", STUB),
            ("short_video_id", VIDEO),
            ("png_signature", PNG),
        ):
            if pattern.search(text):
                yield i, label


SQFT = re.compile(r'"(?:sqft|square_feet)"\s*:\s*"?(\d+)(?=["\s,}])')
METRIC = re.compile(
    r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+|\d+)\s*(?:fermetr\w*|m²)", re.IGNORECASE
)
TEAM = re.compile(r"\bTeam [A-Z]\b")
MEDIA = re.compile(
    r"\b(?:Sample Album|Album (?:US|UK)|Single |Artist |Track |Song )\s*(?:[A-Z]|\d{1,2})\b"
)


def presentation(messages):
    areas = set()
    user_text = ""
    for i, m in enumerate(messages):
        text = m.get("content") or ""
        if m["role"] == "user":
            areas.clear()
            user_text += " " + text
        elif m["role"] == "tool":
            areas.update(SQFT.findall(text))
            if re.search(r"\bbase64string\d*\b", text, re.IGNORECASE):
                yield i, "numbered_image"
            if len(set(TEAM.findall(text)) - set(TEAM.findall(user_text))) >= 2:
                yield i, "paired_team_names"
            if len(set(MEDIA.findall(text)) - set(MEDIA.findall(user_text))) >= 2:
                yield i, "numbered_media"
        elif (
            m["role"] == "assistant"
            and areas
            and any(x.replace(".", "") in areas for x in METRIC.findall(text))
        ):
            yield i, "square_feet_as_metres"


RESERVED = re.compile(
    r"(?<![\w.-])(?:[\w-]+\.)*example(?:\.(?:com|org|net))?(?![\w.-])",
    re.IGNORECASE,
)


def reserved_links(messages):
    supplied = set()
    for i, message in enumerate(messages):
        text = message.get("content") or ""
        hosts = {h.lower() for h in RESERVED.findall(text) if "." in h}
        if message["role"] == "user":
            supplied.update(hosts)
        elif message["role"] == "tool":
            if hosts - supplied:
                yield i, "reserved_host"
            if re.search(r"\bimage_url_\d+\.(?:jpe?g|png)\b", text, re.IGNORECASE):
                yield i, "image_filename_stub"


TRUNCATED_IMAGE = re.compile(r"(?:iVBORw0KGgo|/9j/)[A-Za-z0-9+/=]*(?:\.{3}|…|\\u2026)")
NUMBERED_ENTITY = re.compile(
    r"\b(?:Movie|Player|Trainer|Dog|Hospital) (?:[A-Z]|[0-9]{1,2})\b"
)


def incomplete_results(messages):
    supplied = set()
    for i, message in enumerate(messages):
        text = message.get("content") or ""
        if message["role"] == "user":
            supplied.update(NUMBERED_ENTITY.findall(text))
        elif message["role"] == "tool":
            if TRUNCATED_IMAGE.search(text):
                yield i, "truncated_image"
            if len(set(NUMBERED_ENTITY.findall(text)) - supplied) >= 2:
                yield i, "numbered_entities"


def screen(ids, numeric=False, units=False, version=1):
    if version not in range(1, 13):
        raise ValueError("screen version")
    version = max(version, 3 if units else 2 if numeric else 1)
    units = version >= 3
    numeric = version >= 2
    folder = ROOT / "delivery-screened-01"
    selected = ROOT / "selected.jsonl"
    pin = load(BASE / "continuity.json")["sha256"][selected.name]
    if file_hash(selected) != pin:
        raise ValueError("selected drift")
    pending = set(ids)
    findings = []
    counts = Counter()
    for r in rows(selected):
        if r[4] not in pending:
            continue
        pending.remove(r[4])
        messages = r[8]
        if not any(m.get("tool_calls") for m in messages) or not any(
            m["role"] == "tool" for m in messages
        ):
            raise ValueError("missing normalized interaction")
        flags = list(issues(messages))
        if units or numeric:
            from scripts.dfm16_v12.tool_numeric_results import issues as numerical

            flags.extend(
                numerical(
                    messages,
                    units,
                    stats=version >= 5,
                    fields=version >= 6,
                    discrete=version >= 7,
                    colors=version >= 8,
                    clocks=version >= 9,
                    chi=version >= 10,
                    extra=version >= 11,
                    extended=version >= 12,
                )
            )
        if units:
            for i, m in enumerate(messages):
                if m["role"] == "tool" and re.search(
                    r"<[^<>]{0,80}base64[^<>]{0,80}>",
                    m.get("content") or "",
                    re.IGNORECASE,
                ):
                    flags.append((i, "base64_stub"))
        if version >= 4:
            flags.extend(presentation(messages))
        if version >= 6:
            flags.extend(reserved_links(messages))
        if version >= 9:
            flags.extend(incomplete_results(messages))
        if version >= 10:
            for i, message in enumerate(messages):
                if message["role"] == "tool" and re.search(
                    r"<svg(?:\s[^<>]*)?>[^<>]*</svg>",
                    message.get("content") or "",
                    re.IGNORECASE,
                ):
                    flags.append((i, "empty_svg"))
        if flags:
            findings.append({"id": r[4], "issues": [list(flag) for flag in flags]})
            counts.update({reason for _, reason in flags})
    if pending or len(ids) != len(set(ids)):
        raise ValueError("stub coverage")
    path = folder / f"stubs-{version:02}.jsonl"
    immutable_rows(path, findings)
    report = path.with_suffix(".json")
    immutable(
        report,
        {
            "training_ready": False,
            "selected": pin,
            "parent": file_hash(folder / "checked.json"),
            "findings": file_hash(path),
            "checked": len(ids),
            "held": len(findings),
            "counts": counts,
        },
    )
    print(len(findings), counts)
    return {f["id"] for f in findings}, file_hash(report)
