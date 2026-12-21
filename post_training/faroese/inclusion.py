"""Reward eligibility for the audited Faroese grammar profile."""
import json
import re
from functools import lru_cache
from pathlib import Path

from .checker import FULL_RUN_CODES, PROTECTED, utf16_offset
from .reward import REWARD_CODES

AUDITED_PROFILE = "fo-full-v6"
AUDITED_PROFILES = ("fo-full-v3", "fo-full-v4", "fo-full-v5", AUDITED_PROFILE)
# Also protect simple English-style quotations when an apostrophe is not inside a word.
SINGLE_QUOTE = re.compile(r"(?<!\w)'[^'\n]+'(?!\w)")


@lru_cache(maxsize=2)
def audited_policy(profile=AUDITED_PROFILE):
    if profile not in AUDITED_PROFILES:
        raise ValueError(f"Unknown Faroese inclusion profile {profile}")
    path = Path(__file__).with_name("rules") / f"{profile}.json"
    data = json.loads(path.read_text())
    if data["profile"] != profile:
        raise ValueError(f"Unexpected Faroese inclusion policy in {path}")
    return REWARD_CODES | FULL_RUN_CODES | frozenset(data["additional_codes"]), data


def eligible_groups(text, groups, profile=AUDITED_PROFILE):
    """Preserve raw checker reports elsewhere; return one item per chargeable span."""
    codes, policy = audited_policy(profile)
    protected = [
        (utf16_offset(text, m.start()), utf16_offset(text, m.end()))
        for pattern in (PROTECTED, SINGLE_QUOTE) for m in pattern.finditer(text)
    ]
    encoded = text.encode("utf-16-le")
    eligible = []
    for group in groups:
        kept = []
        for finding in group["findings"]:
            word, start, end, code, _, suggestions, _ = finding["error"]
            if code not in codes or not suggestions or any(start < b and end > a for a, b in protected):
                continue
            if code == "typo" and policy["spelling_pairs"].get(word) != suggestions[0]:
                rule = policy.get("contextual_typos", {}).get(word)
                if not rule or rule["replacement"] != suggestions[0]:
                    continue
                left = re.search(r"([^\W\d_]+)[ \t]+$", encoded[:2*start].decode("utf-16-le"))
                right = re.match(r"[ \t]+([^\W\d_]+)", encoded[2*end:].decode("utf-16-le"))
                if not any(match and [side, match[1].casefold()] in rule["neighbors"]
                           for side, match in (("left", left), ("right", right))):
                    continue
                finding = dict(finding, error=[word, start, end, "local-fo-spelling-" + word,
                                              *finding["error"][4:]])
            if code in {"msyn-inf-sup", "msyn-sup-inf", "msyn-sup-prspl"}:
                before = encoded[:2 * start].decode("utf-16-le")
                previous = re.search(r"(\w+)\s+$", before)
                if not previous or [code, previous[1].lower(), word.lower(), suggestions[0].lower()] not in policy["context_pairs"]:
                    continue
            if code.startswith("local-dala-eg-") or code == "msyn-imppl-sg1":
                before = encoded[:2 * start].decode("utf-16-le")
                if not re.search(r"(?:^|[.!?]\s+)eg\s+$", before, re.I):
                    continue
                if code == "msyn-imppl-sg1" and policy["first_person_pairs"].get(word.lower()) != suggestions[0].lower():
                    continue
            kept.append(finding)
        if kept and len({(f["error"][1], f["error"][2], f["error"][5][0].casefold()) for f in kept}) == 1:
            eligible.append(dict(group, findings=kept))
    return eligible
